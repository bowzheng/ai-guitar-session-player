"""Constrained performance directions for a pair of contrasting guitarists.

The AI writes a short brief. Only harmony, feel words, tempo and a seed
cross this boundary. No score reader, string numbers, or tab input.
"""

import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase1"))
from player import arrange, options
from voicing import choose, parse, TONES
from vg_midi import OPEN, midi


# Older briefs use these literal commands. Keep their seeded output reproducible.
LEGACY_DIRECTIONS = {
    "dense": "加密",
    "sparse": "留白",
    "high": "高音",
    "offbeat": "反拍",
    "ninth": "九度",
    "legato": "连奏",
}


def directions(text):
    words = set(re.findall(r"[a-z]+", text.casefold()))
    return {key for key, alias in LEGACY_DIRECTIONS.items() if key in words or alias in text}


def write_part(root, name, doc):
    shapes, events = arrange(doc, doc["seed"])
    midi(root / (name + ".mid"), doc["bpm"], events, len(doc["bars"]), doc["seed"])
    (root / (name + ".json")).write_text(json.dumps(doc, ensure_ascii=False, indent=2))


def compose(request, root):
    if set(request) != {"bpm", "seed", "sections"}:
        raise ValueError("expected bpm, seed, sections")
    lead = dict(bpm=request["bpm"], seed=request["seed"], feel="blues", humanize=0.47, bars=[])
    comp = dict(bpm=request["bpm"], seed=request["seed"] + 1, feel="funk", humanize=0.65, bars=[])
    rng = random.Random(request["seed"])
    previous = 70
    for part in request["sections"]:
        if set(part) != {"chords", "direction"} or not isinstance(part["direction"], str):
            raise ValueError("expected chords and direction")
        flags = directions(part["direction"])
        dense = "dense" in flags
        sparse = "sparse" in flags
        high = "high" in flags
        sync = "offbeat" in flags
        bars = [dict(chord=c, pattern="-" * 16) for c in part["chords"].split()]
        if not bars:
            raise ValueError("empty section")
        shapes = choose(bars, "compact" if sparse else "full", 7, options)
        for j, (bar, shape) in enumerate(zip(bars, shapes)):
            root_pc, q = parse(bar["chord"])
            tones = {(root_pc + n) % 12 for n in TONES[q]} | {(root_pc + 7) % 12}
            if "ninth" in flags:
                tones.add((root_pc + 2) % 12)
            # Select chord tones by register, alternately reaching upwards and
            # answering below. Work in sounding pitch, then choose a string.
            center = (71 if high else 66) + (1 if j % 2 == 0 else -1)
            pool = [pitch for pitch in range(center - 5, center + 6) if pitch % 12 in tones]

            def fingering(pitch):
                return min(
                    ((6 - i, pitch - o) for i, o in enumerate(OPEN) if 0 <= pitch - o <= 19),
                    key=lambda pair: abs(pair[1] - 8),
                )

            grid = list(range(0 if dense else 2, 16, 2))
            if not dense:
                grid = [t for t in grid if t % 4 or rng.random() > 0.55]
            if dense:
                grid = sorted(grid + rng.sample(range(1, 16, 2), 3))
            notes = []
            for n, t in enumerate(grid):
                target = center + (-1 if n % 2 else 1) * (2 + rng.random())
                pitch = min(
                    pool,
                    key=lambda x: abs(x - target)
                    + 0.25 * abs(x - previous)
                    + (3 if x == previous else 0)
                    + rng.random() * 1.5,
                )
                string, fret = fingering(pitch)
                length = (grid + [16])[n + 1] - t
                gesture = "pick"
                if (
                    "legato" in flags
                    and notes
                    and notes[-1][0] == string
                    and abs(notes[-1][1] - fret) in (1, 2)
                ):
                    gesture = "hammer" if pitch > previous else "pull"
                notes.append([string, fret, t, length, gesture])
                previous = pitch
            lead["bars"].append(dict(bar, notes=notes))
            # Keep the rhythm out of the melody's register when it thickens.
            sounding = [i for i, f in enumerate(shape) if f is not None]
            keep = sounding[-3:-1] if sparse else sounding[:3]
            chord = [f if i in keep else None for i, f in enumerate(shape)]
            strokes = ["-"] * 16
            for t in range(0, 16, 2 if dense else 4):
                start = t + (2 if sync and not dense else 0)
                strokes[start] = "D" if t % 8 == 0 else "u" if start % 4 else "d"
            if dense:
                for t in rng.sample(range(1, 16, 2), 2):
                    strokes[t] = "u"
            comp["bars"].append(
                dict(
                    bar,
                    pattern="".join(strokes),
                    fretsLowToHigh=chord,
                    gateMs=80 if sparse else 109,
                    spreadMs=9,
                )
            )
    root.mkdir()
    (root / "brief.json").write_text(json.dumps(request, ensure_ascii=False, indent=2))
    write_part(root, "Lead", lead)
    write_part(root, "Rhythm", comp)
    with (root / "locked.sha256").open("x") as f:
        for path in sorted(root.iterdir()):
            if path.name.startswith(".") or path.suffix not in (".mid", ".json"):
                continue
            print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name, sep="  ", file=f)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("brief", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    compose(json.loads(args.brief.read_text()), args.output)
