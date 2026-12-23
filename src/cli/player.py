"""Virtual Guitar • 4/4 performance compiler. String indices run low to high."""

import json
import math
import random
import re
import subprocess
import wave
from array import array
from pathlib import Path

import voicing
from performance import Performance
from vg_midi import OPEN, engine_row, midi
from vg_paths import executable

# Movable barre shapes on E and A strings, playable above the nut.
SHAPES = {
    "": ("022100", "x02220"),
    "m": ("022000", "x02210"),
    "5": ("022xxx", "x022xx"),
    "7": ("020100", "x02020"),
    "m7": ("020000", "x02010"),
    "maj7": ("0x110x", "x02120"),
    "sus4": ("022200", "x02230"),
    "9": ("0x0102", "x21222"),
    "m9": ("0x0002", "x20222"),
    "13": ("0x0122", "x21224"),
}


def options(bar):
    if "fretsLowToHigh" in bar:
        f = bar["fretsLowToHigh"]
        if (
            len(f) != 6
            or not any(v is not None for v in f)
            or any(v is not None and (type(v) is not int or not 0 <= v <= 19) for v in f)
        ):
            raise ValueError("invalid fingering")
        return [f]
    m = re.fullmatch("([A-G])([#b]?)(.*)", bar["chord"])
    if not m or m[3] not in SHAPES:
        raise ValueError("unsupported chord " + bar["chord"])
    root = "C D EF G A B".index(m[1]) + {"": 0, "b": -1, "#": 1}[m[2]]
    choices = []
    for s, pattern in enumerate(SHAPES[m[3]]):
        for pos in range((root - OPEN[s]) % 12, 16, 12):
            offset = pos - int(pattern[s])
            v = [None if a == "x" else int(a) + offset for a in pattern]
            if all(x is None or 0 <= x <= 19 for x in v):
                choices.append(v)
    return choices


def finger(bars):
    paths = [(0, [], None)]
    for bar in bars:
        new = []
        for v in options(bar):
            p = next(x for x in v if x is not None)

            def cost(item):
                score, h, last = item
                return score + 0.35 * p + (abs(p - last) if last is not None else 0)

            best = min(paths, key=cost)
            new.append((cost(best), best[1] + [v], p))
        paths = new
    return min(paths, key=lambda a: a[0])[1]


def arrange(doc, seed):
    bpm = doc["bpm"]
    bars = doc["bars"]
    rng = random.Random(seed)
    if (
        not 40 <= bpm <= 240
        or not 1 <= len(bars) <= 256
        or doc.get("meter", "4/4") != "4/4"
        or doc.get("grid", "1/16") != "1/16"
        or doc.get("tuningLowToHigh", OPEN) != OPEN
    ):
        raise ValueError("unsupported tempo, length, tuning or meter")
    feel = Performance(doc, seed)
    feel.prepare(bars)
    shapes = (
        finger(bars)
        if feel.voicing == "legacy"
        else voicing.choose(bars, feel.voicing, feel.position, options)
    )
    events = []
    ms = bpm / 60000
    for j, (bar, f) in enumerate(zip(bars, shapes)):
        first_event = len(events)
        pat = "".join(bar["pattern"].split())
        if len(pat) != 16 or set(pat) - set("mMDduUx-Aa!"):
            raise ValueError(f"bar {j + 1}: expected 16 slots")
        palm = bar.get("palmDepth", 127)
        if type(palm) is int:
            palm = [palm] * 16
        if (
            not isinstance(palm, list)
            or len(palm) != 16
            or any(type(x) is not int or not 0 <= x <= 127 for x in palm)
        ):
            raise ValueError(f"bar {j + 1}: palmDepth needs a CC value or 16 CC values")
        for k, c in enumerate(pat):
            if c in "-!":
                continue
            if c in "Aa":
                # Count empty swings as well as played strokes.
                c = ("DU" if c == "A" else "du")[k % 2]
            until = next((i for i in range(k + 1, 16) if pat[i] != "-"), 16)
            t = 4 * j + k / 4 + rng.uniform(0, 9) * ms
            up = c in "Uu" or (c == "x" and k % 2)
            strings = [s for s, p in enumerate(f) if p is not None]
            if c in "mM":
                strings = strings[:1]
            if up:
                strings.reverse()
            spread = bar.get("spreadMs", doc.get("spreadMs", 14)) * ms * rng.uniform(0.82, 1.18)
            end = 4 * j + until / 4
            gate = bar.get("gateMs", doc.get("gateMs"))
            dur = min((end - t) * (0.77 if c in "mM" else 0.93), gate * ms if gate else 99)
            if c == "x":
                dur = min(dur, 0.065 * bpm / 60)
            if feel.mix and until == 16 and j + 1 < len(bars) and shapes[j + 1] != f:
                # Release before a real shift, allowing more travel time for larger jumps.
                travel = abs(voicing.anchor(shapes[j + 1]) - voicing.anchor(f))
                reserve = min((end - t) * 0.28, ms * (12 + 6 * travel)) * feel.mix
                dur = min(dur, end - t - reserve)
            for i, s in enumerate(strings):
                delta = spread * i / max(1, len(strings) - 1)
                vel = {"D": 0.94, "U": 0.87, "d": 0.78, "u": 0.69, "m": 0.73, "M": 0.92, "x": 0.54}[
                    c
                ] + rng.uniform(-0.048, 0.048)
                vel, length = feel.strum(j, k, c, vel, dur)
                events.append(
                    [
                        s,
                        f[s],
                        t + delta,
                        length - delta,
                        vel,
                        int(c in "mM" and palm[k] > 0),
                        int(c == "x"),
                        0,
                        0,
                        int(bool(up)),
                        0,
                    ]
                )
                if c in "mM" and 0 < palm[k] < 127:
                    events[-1].append({"depth": palm[k]})
        notes = bar.get("notes", [])
        velocities = bar.get("velocities")
        if velocities is not None and (
            not isinstance(velocities, list)
            or len(velocities) != len(notes)
            or any(type(v) is not int or not 1 <= v <= 127 for v in velocities)
        ):
            raise ValueError(f"bar {j + 1}: expected one MIDI velocity (1–127) per explicit note")
        for index, g in enumerate(notes):
            s, p, step, length, kind = g[:5]
            amt = g[5] if len(g) > 5 else 0
            extra = {}
            if kind in ("bendUp", "bendRelease", "prebendRelease"):
                extra["shape"] = kind
                kind = "bend"
            if kind in ("touch", "pinch") and amt:
                if type(amt) is not int or not 2 <= amt <= (12 if kind == "touch" else 8):
                    raise ValueError(g)
                extra["partial"] = amt
                amt = 0
            a = {
                "palm": 0,
                "dead": 0,
                "pick": 0,
                "hammer": 1,
                "pull": 1,
                "slide": 2,
                "bend": 0,
                "vibrato": 0,
                "tap": 3,
                "touch": 4,
                "pinch": 5,
            }[kind]
            if not (
                0 <= step < 16
                and 0 < length <= 16 * (len(bars) - j) - step
                and 1 <= s <= 6
                and 0 <= p <= 19
                and 0 <= amt <= 3
            ):
                raise ValueError(g)
            if (
                not all(type(i) is int for i in [s, p])
                or (kind in ("bend", "vibrato") and (not p or not amt))
                or (kind in ("tap", "pinch") and not p)
            ):
                raise ValueError(g)
            start = 4 * j + step / 4
            if a in (1, 2):
                prev = [e for e in events if e[0] == 6 - s and abs(e[2] + e[3] - start) < 1e-6]
                if (
                    not prev
                    or p == prev[-1][1]
                    or (kind == "hammer" and p <= prev[-1][1])
                    or (kind == "pull" and p >= prev[-1][1])
                ):
                    raise ValueError("invalid legato " + str(g))
            events.append(
                [
                    6 - s,
                    p,
                    start,
                    length / 4,
                    rng.uniform(0.76, 0.86),
                    int(kind == "palm"),
                    int(kind == "dead"),
                    a,
                    amt if kind == "bend" else 0,
                    0,
                    amt if kind == "vibrato" else 0,
                ]
            )
            if extra:
                events[-1].append(extra)
            feel.note(events[-1], int(step), kind)
            if velocities is not None:
                events[-1][4] = velocities[index] / 127
        # Only explicitly marked strokes get a fast fretting-hand release.
        steps = bar.get("chokeSteps", [])
        if not isinstance(steps, list) or any(type(k) is not int or not 0 <= k < 16 for k in steps):
            raise ValueError(f"bar {j + 1}: chokeSteps must contain sixteenth indices 0–15")
        for event in events[first_event:]:
            if int((event[2] - 4 * j) * 4 + 1e-7) in steps:
                if len(event) == 11:
                    event.append({})
                event[11]["choke"] = True
    feel.warp(events, bars)
    events.sort(key=lambda e: e[2])
    last = [0] * 6
    for s, p, t, d, *rest in events:
        if d <= 0 or t < last[s] - 1e-8:
            raise ValueError("overlap or impossible gate on string " + str(6 - s))
        last[s] = t + d
    if not events:
        raise ValueError("empty")
    return shapes, events


def main(src, out, keyswitch=False):
    doc = json.loads(Path(src).read_text())
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    bpm = doc["bpm"]
    bars = len(doc["bars"])
    lines = []
    for idx, name in enumerate(["Left", "Right"]):
        seed = doc.get("seed", 42) + idx * 719
        shapes, events = arrange(doc, seed)
        (out / (name + ".json")).write_text(
            json.dumps(dict(shapes=shapes, events=events), indent=1)
        )
        midi(out / (name + ".mid"), bpm, events, bars, seed, keyswitch)
        lines.append(f"{name} {bpm} {bars} {seed} {len(events)}")
        lines.extend(engine_row(e) for e in events)
    subprocess.run(
        [executable("engine")],
        cwd=out,
        input="\n".join(lines) + "\n",
        text=True,
        check=True,
    )
    tracks = []
    for name in ["Left", "Right"]:
        f = out / (name + ".raw")
        x = array("d")
        with f.open("rb") as raw:
            x.fromfile(raw, f.stat().st_size // 8)
        if (
            not all(map(math.isfinite, x))
            or not any(x)
            or abs(len(x) - round((bars + 1) * 240 * 48000 / bpm)) > 1
        ):
            raise ValueError("invalid engine output")
        for i in range(960):
            x[i - 960] *= i / 959
        tracks.append(x)
        f.unlink()
    gain = 0.68 / max(max(map(abs, x)) for x in tracks)
    with (
        wave.open(str(out / "Left.wav"), "wb") as left,
        wave.open(str(out / "Right.wav"), "wb") as right,
        wave.open(str(out / "Stereo_DI.wav"), "wb") as stereo,
    ):
        for w in (left, right, stereo):
            w.setparams((2 if w is stereo else 1, 3, 48000, 0, "NONE", "NONE"))
        for start in range(0, len(tracks[0]), 32768):
            pair = []
            for w, x in zip((left, right), tracks):
                pcm = b"".join(
                    round((v * gain) * 8388607).to_bytes(3, "little", signed=True)
                    for v in x[start : start + 32768]
                )
                w.writeframesraw(pcm)
                pair.append(pcm)
            inter = bytearray(len(pair[0]) * 2)
            for i in range(6):
                inter[i::6] = pair[i // 3][i % 3 :: 3]
            stereo.writeframesraw(inter)
    print(shapes)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("src")
    parser.add_argument("out")
    parser.add_argument("--keyswitch", action="store_true")
    args = parser.parse_args()
    main(args.src, args.out, args.keyswitch)
