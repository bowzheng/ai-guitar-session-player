"""Four original 4-bar keyboard phrases. Channel 1 only, no VG controllers."""

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/cli"))
from vg_midi import vlq


def track(name, events):
    data = bytearray()
    last = 0
    for tick, msg in sorted(
        [(0, b"\xff\x03" + vlq(len(name)) + name.encode()), *events, (61440, b"\xff\x2f\0")]
    ):
        data.extend(vlq(tick - last) + msg)
        last = tick
    return b"MTrk" + struct.pack(">I", len(data)) + data


def demo():
    meta = [
        (0, b"\xff\x51\x03" + round(60000000 / 112).to_bytes(3, "big")),
        (0, b"\xff\x58\x04\x04\x02\x18\x08"),
    ]
    parts = []
    for i, label in enumerate(["Clean", "Funk", "British", "Hard Rock"]):
        start = i * 15360
        events = []
        meta.append((start, b"\xff\x06" + vlq(len(label)) + label.encode()))
        for bar, chord in enumerate(
            [
                [40, 47, 52, 55, 59, 64],
                [48, 52, 55, 59, 64],
                [43, 47, 50, 55, 59, 67],
                [50, 57, 62, 66],
            ]
        ):

            def note(t, key, velocity, length):
                at = start + bar * 3840 + round(240 * t)
                events.extend(
                    [
                        (at, bytes([144, key, velocity])),
                        (at + round(length * 240), bytes([128, key, 0])),
                    ]
                )

            if i == 0:
                for k in chord:
                    note(0, k, 83, 6.9)
                for j, k in enumerate(chord[-4:]):
                    note(8 + j * 2, k, 85 - 4 * j, 7.8 - j * 2)
            if i == 1:
                for t, v in [(0, 108), (3, 76), (5, 92), (7, 68), (8, 103), (11, 92), (14, 84)]:
                    for k in chord[-3:]:
                        note(t, k, v, 0.7 if t % 2 else 1.25)
            if i == 2:
                for t, k in zip(
                    [0, 2, 5, 8, 10, 13],
                    [chord[0], chord[-3], chord[-2], chord[-1], chord[-2], chord[-3]],
                ):
                    note(t, k, 97 if t % 4 == 0 else 82, 2.6 if t % 2 else 1.92)
            if i == 3:
                root = chord[0]
                for t in (0, 2, 3, 6, 8, 10, 11, 14):
                    note(t, root, 112 if t % 2 == 0 else 88, 0.86 if t not in (6, 14) else 1.76)
                    if t in (0, 6, 8, 14):
                        note(t, root + 7, 104, 1.72)
        parts.append(track("VG " + label, events))
    return (
        b"MThd"
        + struct.pack(">IHHH", 6, 1, 5, 960)
        + track("Virtual Guitar", meta)
        + b"".join(parts)
    )


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as f:
        f.write(demo())
