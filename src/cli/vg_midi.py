"""Virtual Guitar SMF reference encoder, decoder and offline player."""

import argparse
import json
import struct
import subprocess
import wave
from array import array
from io import BytesIO
from pathlib import Path

from vg_paths import executable

SPEC = json.loads(Path(__file__).with_name("protocol.json").read_text())
OPEN = SPEC["openNotes"]
VERSION = SPEC["id"]
ART = SPEC["articulations"]
KEYS = {int(k): v for k, v in SPEC["keySwitches"].items()}


def vlq(v):
    if not 0 <= v < 2**28:
        raise ValueError("bad delta time")
    b = [v & 127]
    v >>= 7
    while v:
        b.append(128 | (v & 127))
        v >>= 7
    return bytes(reversed(b))


EXT = SPEC["extension"]["id"]
# Piecewise linear envelopes per the upstream GRM ArticulationTool.
SHAPES = {
    "bendUp": [(0, 0), (0.25, 1)],
    "bendRelease": [(0, 0), (0.25, 1), (0.6, 1), (0.85, 0)],
    "prebendRelease": [(0, 1), (0.4, 1), (0.75, 0)],
}


def envelope(extra, amount):
    return [(t, v * amount) for t, v in SHAPES[extra["shape"]]]


def engine_row(event):
    row = list(event[:11])
    extra = event[11] if len(event) > 11 else {}
    row[5] = extra.get("depth", 127 * row[5])
    row.append(extra.get("partial", 0))
    if "shape" in extra:
        points = envelope(extra, row[8])
        row[8] = -1
        row.append(len(points))
        row.extend(v for pt in points for v in pt)
    return " ".join(map(str, row))


def wheel_curve(points, duration):
    for tick in sorted(
        {int(i * duration / 32) for i in range(32)}
        | {min(duration - 1, round(t * duration)) for t, _ in points}
    ):
        at = tick / duration
        value = points[-1][1]
        for (t0, v0), (t1, v1) in zip(points, points[1:]):
            if at <= t1:
                value = v0 + (v1 - v0) * (at - t0) / (t1 - t0)
                break
        yield tick, 8192 + round(8191 * value / 12)


def midi(path, bpm, ev, bars, seed=42, keyswitch=False):
    q = SPEC["ppq"]
    msgs = []

    def put(t, priority, *data):
        msgs.append((t, priority, bytes(data)))

    if not 0 <= seed <= 2147483647:
        raise ValueError("seed out of range")
    version = (
        EXT
        if any(len(e) > 11 and ("depth" in e[11] or "partial" in e[11]) for e in ev)
        else VERSION
    )
    label = f"{version} seed={seed}".encode()
    put(0, -12, 255, 1, len(label), *label)
    put(0, -2, 255, 81, 3, *round(6e7 / bpm).to_bytes(3, "big"))
    put(0, -1, 255, 88, 4, 4, 2, 24, 8)
    for ch in range(6):
        # Declare pitch bend range as +/- 12 semitones via RPN 0.
        for i, (cc, value) in enumerate(
            [(101, 0), (100, 0), (6, 12), (38, 0), (101, 127), (100, 127)]
        ):
            put(0, -10 + i, 176 + ch, cc, value)
    selective = any(len(e) > 11 and e[11].get("choke") for e in ev)
    last_pitch = {}
    for e in ev:
        s, p, t, d, v, m, x, a, b, u, w = e[:11]
        extra = e[11] if len(e) > 11 else {}
        depth = extra.get("depth", 127 * m)
        on = round(t * q)
        off = round((t + d) * q)
        key = OPEN[s] + p
        if off <= on or off > bars * 4 * q or on < 0:
            raise ValueError("invalid quantized duration")
        if a > 5 or not 0 <= p <= 19 or not 0 <= s < 6 or not 0 <= b <= 3 or not 0 <= w <= 3:
            raise ValueError("invalid gesture")
        code = 1 if x else a + 1 if a else 0
        if keyswitch:
            if m and code:
                raise ValueError("combined palm + articulation needs CC mode")
            switch = 25 if m else [24, 26, 27, 29, 31, 30, 32][code]
            if code == 2 and p < last_pitch.get(s, p):
                switch = 28
            put(on, 2, 144 + s, switch, 100)
            put(min(on + 30, off), 0, 128 + s, switch, 0)
            last_pitch[s] = p
        else:
            put(on, 2, 176 + s, 20, code)
            put(on, 2, 176 + s, 21, depth)
        if keyswitch and depth not in (0, 127):
            put(on, 2, 176 + s, 21, depth)
        if version == EXT:
            put(on, 2, 176 + s, 27, extra.get("partial", 0))
        if selective:
            put(on, 2, 176 + s, 72, 0 if extra.get("choke") else 64)
        put(on, 2, 176 + s, 22, 127 * u)
        put(on, 2, 176 + s, 23, round(w * 32))
        put(on, 3, 144 + s, key, round(127 * v))
        put(off, 0, 128 + s, key, 120 if extra.get("choke") else 0)
        if "shape" in extra:
            for tick, val in wheel_curve(envelope(extra, b), off - on):
                put(on + tick, 4, 224 + s, val & 127, val >> 7)
            put(off, 1, 224 + s, 0, 64)
        elif b:
            for i in range(32):
                val = 8192 + round(8191 * b / 12 * max(0, min(1, i / 11.2, (30.4 - i) / 8.64)))
                put(on + int(i * (off - on) / 32), 4, 224 + s, val & 127, val >> 7)
            put(off, 1, 224 + s, 0, 64)
    put(4 * q * bars, 9, 255, 47, 0)
    buf = bytearray()
    last = 0
    for tick, _, msg in sorted(msgs, key=lambda e: e[:2]):
        buf += vlq(tick - last) + msg
        last = tick
    raw = b"MThd" + struct.pack(">IHHH", 6, 0, 1, q) + b"MTrk" + struct.pack(">I", len(buf)) + buf
    decode(raw)
    path.write_bytes(raw)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def messages(raw):
    """SMF 0, PPQ, one track. Accept running status and note-on velocity zero."""
    require(len(raw) >= 22 and raw[:8] == b"MThd\0\0\0\6", "invalid MIDI header")
    fmt, tracks, ppq = struct.unpack(">HHH", raw[8:14])
    require(fmt == 0 and tracks == 1 and 0 < ppq < 32768, "expected SMF 0 with PPQ")
    require(
        raw[14:18] == b"MTrk" and int.from_bytes(raw[18:22], "big") == len(raw) - 22,
        "track size mismatch",
    )
    stream = BytesIO(raw[22:])

    def get(n=1):
        buf = stream.read(n)
        require(len(buf) == n, "truncated MIDI")
        return buf

    def var():
        v = 0
        for _ in range(4):
            b = get()[0]
            v = v * 128 + (b & 127)
            if b < 128:
                return v
        raise ValueError("oversized VLQ")

    yield ppq
    t = status = 0
    while True:
        t += var()
        b = get()[0]
        if b == 255:
            status = 0
            kind = get()[0]
            data = get(var())
            yield t, 255, kind, data
            if kind == 47:
                require(not data and not stream.read(1), "invalid End of Track")
                return
        else:
            if b >= 128:
                status = b
                b = get()[0]
            require(status >> 4 in (8, 9, 11, 14), "unsupported MIDI status")
            value = get()[0]
            require(b < 128 and value < 128, "invalid data byte")
            yield t, status, b, value


def decode(raw):
    items = messages(raw)
    q = next(items)
    active = {}
    prev = {}
    ctrl = [dict.fromkeys(range(20, 24), 0) for _ in OPEN]
    release = [64] * 6
    rpn = [[] for _ in OPEN]
    notes = []
    version = "legacy"
    seed = 42
    tempo = None
    centered = [True] * 6
    switches = set()
    direction = {}
    for t, status, k, v in items:
        if status == 255:
            if k == 1 and v.startswith(b"VG-MIDI/"):
                tag, sep, num = v.partition(b" seed=")
                require(
                    t == 0
                    and version == "legacy"
                    and tag in (VERSION.encode(), EXT.encode())
                    and sep
                    and num.isdigit(),
                    "invalid version or seed",
                )
                version = tag.decode()
                seed = int(num)
                require(seed <= 2147483647, "seed out of range")
            if k == 81:
                require(not t and len(v) == 3 and tempo is None, "one constant tempo required")
                tempo = int.from_bytes(v, "big")
            if k == 88:
                require(not t and v[:2] == bytes([4, 2]), "4/4 required")
            continue
        ch = status & 15
        op = status >> 4
        where = f"tick {t}, channel {ch + 1}"
        require(ch < 6, where + ": expected channels 1–6")
        c = ctrl[ch]
        if op == 11:
            if k == 72:
                release[ch] = v
            elif k in (101, 100, 6, 38):
                require(t == 0, where + ": unexpected RPN change")
                rpn[ch].append((k, v))
            else:
                if k == 27 and version == EXT:
                    require(v == 0 or 2 <= v <= 12, where + ": invalid partial")
                    c[k] = v
                    continue
                require(k in c, where + ": unsupported CC " + str(k))
                require(
                    (k == 20 and v < len(ART))
                    or (k == 21 and version == EXT)
                    or (k in (21, 22) and v in (0, 127))
                    or (k == 23 and v <= 96),
                    where + ": invalid CC value",
                )
                if k == 20:
                    direction.pop(ch, None)
                c[k] = v
            continue
        if op == 14:
            wheel = k + 128 * v
            centered[ch] = wheel == 8192
            if ch in active:
                points = active[ch]["curve"]
                if points and points[-1][0] == t:
                    points.pop()
                points.append([t, wheel])
            else:
                require(centered[ch], where + ": bend outside note")
            continue
        on = op == 9 and v > 0
        if k in KEYS:
            if on:
                require((ch, k) not in switches, where + ": duplicate switch")
                switches.add((ch, k))
                action = KEYS[k]
                direction[ch] = action
                c[20] = (
                    2
                    if action in ("hammer", "pull")
                    else 0
                    if action == "palm"
                    else ART.index(action)
                )
                c[21] = 127 if action == "palm" else 0
            else:
                require((ch, k) in switches, where + ": unmatched switch")
                switches.remove((ch, k))
            continue
        fret = k - OPEN[ch]
        require(0 <= fret <= 19, where + ": pitch outside string range")
        if on:
            require(ch not in active and centered[ch], where + ": overlap or bend not reset")
            kind = ART[c[20]]
            if kind in ("legato", "slide"):
                last = prev.get(ch)
                require(
                    last and last["end"] == t and last["fret"] != fret and last["kind"] != "dead",
                    where + ": missing adjacent source",
                )
                if kind == "legato":
                    kind = "hammer" if fret > last["fret"] else "pull"
                    require(
                        direction.get(ch, kind) == kind,
                        where + ": switch and pitch direction disagree",
                    )
            require(
                fret or (kind not in ("pinch", "tap") and not c[23]),
                where + ": fretted note required",
            )
            n = dict(
                channel=ch + 1,
                fret=fret,
                start=t,
                velocity=v,
                kind=kind,
                palm=c[21],
                stroke=c[22],
                vibrato=c[23],
                curve=[],
            )
            if version == EXT:
                n["partial"] = c.get(27, 0)
                require(
                    not n["partial"] or kind == "touch" or (kind == "pinch" and n["partial"] <= 8),
                    where + ": incompatible partial",
                )
            if release[ch] == 0:
                n["choke"] = True
            active[ch] = n
            notes.append(n)
        else:
            n = active.pop(ch, None)
            require(n and n["fret"] == fret and t > n["start"], where + ": invalid note off")
            if op == 8 and v >= 100:
                n["choke"] = True
            n["end"] = t
            prev[ch] = n
    require(
        notes and not active and not switches and all(centered),
        "empty, hanging notes or missing pitch reset",
    )
    require(tempo and 250000 <= tempo <= 1500000, "tempo must be 40–240 BPM")
    require(t % (4 * q) == 0 and 1 <= t // (4 * q) <= 256, "expected 1–256 full bars")
    setup = [(101, 0), (100, 0), (6, 12), (38, 0), (101, 127), (100, 127)]
    require(
        all(r == setup or (not r and version == "legacy") for r in rpn),
        "expected RPN 0 ±12 on all strings",
    )
    if version == EXT:
        groups = {}
        for n in notes:
            groups.setdefault(n["start"] * 4 // q, set()).add(n["palm"])
        for pressures in groups.values():
            require(
                len(pressures) == 1 or pressures <= {0, 127},
                "conflicting hand pressures in one sixteenth",
            )
    return dict(
        version=version, seed=seed, ppq=q, bars=t // (4 * q), bpm=60000000 / tempo, notes=notes
    )


def render(doc, out):
    q = doc["ppq"]
    notes = doc["notes"]
    lines = [f"Replay {doc['bpm']} {doc['bars']} {doc['seed']} {len(notes)}"]
    for n in notes:
        start = n["start"]
        duration = n["end"] - start
        pts = [((t - start) / duration, (wheel - 8192) * 12 / 8191) for t, wheel in n["curve"]]
        if pts and pts[0][0] > 0:
            pts.insert(0, (0, 0))
        require(
            len(pts) <= 65536 and all(0 <= v <= 3.001 for _, v in pts),
            "renderer supports 0–3 semitones",
        )
        require(n["fret"] or not any(v for _, v in pts), "open-string bend unsupported")
        kind = n["kind"]
        attack = {"hammer": 1, "pull": 1, "slide": 2, "tap": 3, "touch": 4, "pinch": 5}.get(kind, 0)
        row = [
            n["channel"] - 1,
            n["fret"],
            start / q,
            duration / q,
            n["velocity"] / 127,
            n["palm"],
            int(kind == "dead"),
            attack,
            -1,
            n["stroke"] // 127,
            n["vibrato"] / 32,
            n.get("partial", 0),
            len(pts),
        ]
        lines.append(" ".join(map(str, row + [v for pt in pts for v in pt])))
    out.mkdir(parents=True, exist_ok=False)
    (out / "decoded.json").write_text(json.dumps(doc, indent=2))
    subprocess.run(
        [executable("engine")],
        cwd=out,
        input="\n".join(lines) + "\n",
        text=True,
        check=True,
    )
    f = out / "Replay.raw"
    x = array("d")
    with f.open("rb") as src:
        x.fromfile(src, f.stat().st_size // 8)
    import math

    require(all(map(math.isfinite, x)) and any(x), "silent or invalid output")
    for i in range(960):
        x[i - 960] *= i / 959
    scale = 0.68 * 8388607 / max(map(abs, x))
    with wave.open(str(out / "Replay.wav"), "wb") as w:
        w.setparams((1, 3, 48000, 0, "NONE", "NONE"))
        for i in range(0, len(x), 32768):
            w.writeframesraw(
                b"".join(
                    round(v * scale).to_bytes(3, "little", signed=True) for v in x[i : i + 32768]
                )
            )
    f.unlink()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("file", type=Path)
    cli.add_argument("--render", type=Path)
    args = cli.parse_args()
    try:
        song = decode(args.file.read_bytes())
        print(
            song["version"],
            song["bars"],
            "bars",
            len(song["notes"]),
            "notes",
            sorted(set(n["kind"] for n in song["notes"])),
        )
        if args.render:
            render(song, args.render)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
