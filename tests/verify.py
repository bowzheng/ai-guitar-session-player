import json
import struct
import wave
from pathlib import Path

from player import OPEN, SHAPES, arrange, options

for root in range(12):
    for quality, expected in zip(
        SHAPES,
        [
            [0, 4, 7],
            [0, 3, 7],
            [0, 7],
            [0, 4, 7, 10],
            [0, 3, 7, 10],
            [0, 4, 7, 11],
            [0, 5, 7],
            [0, 2, 4, 10],
            [0, 2, 3, 10],
            [0, 2, 4, 9, 10],
        ],
    ):
        chord = "C C# D Eb E F F# G Ab A Bb B".split()[root] + quality
        shapes = options({"chord": chord})
        assert shapes
        for f in shapes:
            tones = {(k + n - root) % 12 for k, n in zip(OPEN, f) if n is not None}
            assert set(expected) <= tones <= set(expected + [7]), (chord, f, tones)
print("120 root/quality sets verified")


def readmidi(p):
    s = p.open("rb")
    assert s.read(14) == b"MThd" + struct.pack(">IHHH", 6, 0, 1, 960)
    assert s.read(4) == b"MTrk" and int.from_bytes(s.read(4), "big") == p.stat().st_size - 22

    def var():
        v = 0
        while True:
            b = s.read(1)[0]
            v = 128 * v + (b & 127)
            if b < 128:
                return v

    t = 0
    active = {}
    bend = {}
    notes = []
    while True:
        t += var()
        b = s.read(1)[0]
        if b == 255:
            m = s.read(1)[0]
            s.read(var())
            if m == 47:
                break
            continue
        ch = b & 15
        op = b >> 4
        key, v = s.read(2)
        assert ch < 6 and max(key, v) < 128
        if op == 9:
            assert ch not in active
            active[ch] = key
            notes.append((t, ch, key))
        if op == 8:
            assert active.pop(ch) == key
        if op == 14:
            bend[ch] = key + 128 * v
    assert not active and all(x == 8192 for x in bend.values()) and not s.read()
    return notes, t


for folder in ["Rock", "Funk", "Lead"]:
    doc = json.load(open(folder.lower() + ".json"))
    for i, name in enumerate(["Left", "Right"]):
        p = Path(folder) / name
        shapes, ev = arrange(doc, doc.get("seed", 42) + 719 * i)
        assert ev == json.loads(p.with_suffix(".json").read_text())["events"]
        notes, t = readmidi(p.with_suffix(".mid"))
        assert t == len(doc["bars"]) * 3840
        assert notes == sorted((round(e[2] * 960), e[0], OPEN[e[0]] + e[1]) for e in ev)
        with wave.open(str(p) + ".wav") as w:
            assert w.getsampwidth() == 3 and w.getframerate() == 48000
            assert (
                abs(w.getnframes() - round(48000 * 240 * (len(doc["bars"]) + 1) / doc["bpm"])) <= 1
            )
        print(folder, name, len(notes), "OK")
