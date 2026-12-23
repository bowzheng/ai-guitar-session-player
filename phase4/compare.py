"""Compare paired VG-MIDI parts in musical time, ignoring which string carries a pitch."""

from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase1"))
from vg_midi import decode, OPEN


def compare(a, b):
    takes = [decode(p.read_bytes()) for p in (a, b)]
    if len({(t["bpm"], t["bars"]) for t in takes}) != 1:
        raise ValueError("tempo or bar count differs")

    def events(t):
        return [(n["start"] / t["ppq"], OPEN[n["channel"] - 1] + n["fret"]) for n in t["notes"]]

    x, y = map(events, takes)

    # Match each attack at most once, earliest first, within one 32nd note.
    def matches(pitched):
        available = list(y)
        count = 0
        for start, pitch in sorted(x):
            for i, (time, tone) in enumerate(available):
                if time > start + 0.125:
                    break
                if abs(time - start) <= 0.125 and (not pitched or pitch == tone):
                    count += 1
                    del available[i]
                    break
        return count

    return dict(
        A=len(x),
        B=len(y),
        onset_pairs=matches(False),
        onset_pitch_pairs=matches(True),
        mean_midi=[round(sum(p for _, p in l) / len(l), 1) for l in (x, y)],
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for name in ["Lead", "Rhythm"]:
        print(name, json.dumps(compare(*(root / k / sys.argv[2] / (name + ".mid") for k in "AB"))))
