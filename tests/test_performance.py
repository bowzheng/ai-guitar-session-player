"""Check performance timing and fingering in the scratch directory from tests/run.sh."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from player import OPEN, arrange
from vg_midi import decode, midi
from vg_paths import HERE, SCORES
from voicing import TONES, anchor, fingers, movement, shapes


def material(name):
    return json.loads((SCORES / (name + ".json")).read_text())


def exchange(doc):
    seed = doc.get("seed", 42)
    fingering, events = arrange(doc, seed)
    takes = []
    for ks in (False, True):
        path = Path("performance-ks.mid" if ks else "performance.mid")
        midi(path, doc["bpm"], events, len(doc["bars"]), seed, ks)
        takes.append(decode(path.read_bytes()))
    assert takes[0] == takes[1]
    return fingering, takes[0]["notes"]


for root, name in enumerate("C C# D Eb E F F# G Ab A Bb B".split()):
    for quality, tones in TONES.items():
        for mode in ["compact", "full"]:
            for palm in [False, True]:
                choices = shapes(name + quality, mode, palm)
                assert choices
                for f in choices:
                    frets = [v for v in f if v is not None]
                    notes = [(v + o - root) % 12 for v, o in zip(f, OPEN) if v is not None]
                    required = set(tones)
                    if quality == "13" and mode == "compact" and not palm:
                        required.remove(0)
                    assert required <= set(notes) <= set(tones) | {7}
                    assert not (mode == "full" or palm) or notes[0] == 0
                    assert max(frets) - min(frets) <= 3 and fingers(frets) <= 4
print("120 chords, both voicing modes with and without muted bass passed")

bars = [dict(chord=c, pattern="A-xa -A-- x-aa -a-x") for c in "Em9 A13 Dmaj7 B7".split()]
funk = dict(bpm=100, bars=bars, feel="funk")


def cost(path):
    return sum(movement(a, b) for a, b in zip(path, path[1:]))


new, notes = exchange(funk)
old = arrange(dict(funk, feel=None), 42)[0]
assert cost(new) < cost(old)
assert {n["stroke"] for n in notes if n["start"] // 240 == 5} == {127}
assert {n["stroke"] for n in notes if n["start"] // 240 == 10} == {0}
assert max(n["velocity"] for n in notes if n["kind"] == "dead") < min(
    n["velocity"] for n in notes if n["kind"] == "pick"
)
for i in range(4):
    assert max(n["end"] for n in notes if n["start"] // 3840 == i) <= (i + 1) * 3840
assert arrange(funk, 42) == arrange(funk, 42) != arrange(funk, 43)


def one(p):
    return dict(bpm=132, feel="rock", bars=[dict(chord="E5", pattern=p)])


assert anchor(arrange(dict(one("D---" * 4), position=12), 1)[0][0]) == 12
assert max(e[2] + e[3] for e in arrange(one("D-!-" + "-" * 12), 2)[1]) < 0.5
assert min(e[3] for e in arrange(one("D---" + "-" * 12), 2)[1]) > 3
for name in ["rock", "funk", "lead", "expression", "demo"]:
    doc = material(name)
    assert arrange(doc, 43) == arrange(dict(doc, feel="funk", humanize=0), 43)
    for style in ["funk", "rock", "blues", "hard"]:
        for bpm in (40, 240):
            exchange(dict(doc, feel=style, bpm=bpm, timingMs=30))
explicit = material("funk")
assert exchange(dict(explicit, feel="funk"))[0] == [b["fretsLowToHigh"] for b in explicit["bars"]]
bridge = dict(
    bpm=135,
    feel="blues",
    bars=[
        dict(chord="A", pattern="-" * 16, notes=[[2, 5, 14, 2, "pick"]]),
        dict(chord="D", pattern="-" * 16, notes=[[2, 7, 0, 3, "hammer"], [2, 5, 3, 3, "pull"]]),
    ],
)
seq = exchange(bridge)[1]
assert seq[0]["end"] == seq[1]["start"] and seq[1]["end"] == seq[2]["start"]
for bad in [
    dict(feel="jazz"),
    dict(position=-1),
    dict(position=12, voicing="legacy"),
    dict(timingMs=31),
    dict(humanize=1.5),
    dict(humanize=True),
    dict(voicing="tiny"),
]:
    try:
        arrange(dict(funk, **bad), 1)
    except ValueError:
        continue
    raise AssertionError(bad)
exchange(material("hard_b"))
assert (
    hashlib.sha256(Path("performance.mid").read_bytes()).hexdigest()
    == "bc48d1d583d5f44ed13362f8d670084208ecb76da71a5dc2f38b493ac09430f1"
)
# Reference MIDI from the artist's original Phase 3 A and C listening tests.
for output, flags, digest in [
    ("FunkC", [], "d508e3b86f41297dbd56f81a7f1b13e3318212a36c2db882f7eb924073d88a89"),
    (
        "FunkA",
        ["--feel", "legacy"],
        "c0c86d5e943509426be0cbe472403cea89fea78d669ecac5ed29588d49c38dc3",
    ),
]:
    subprocess.run(
        [
            sys.executable,
            str(HERE / "play.py"),
            output,
            "Em9",
            "A13",
            "Dmaj7",
            "B7",
            "--style",
            "funk",
            "--seed",
            "310",
            "--bpm",
            "100",
            *flags,
        ],
        check=True,
    )
    assert hashlib.sha256((Path(output) / "Left.mid").read_bytes()).hexdigest() == digest
# Phase 3 B references contain the auditioned notes as well as the feel.
prefs = json.loads((HERE / "preferences.json").read_text())
for style, digest in [
    ("rock", "0c4889768555b96b2915b337989085226fee31143032a1723ba9ac233f4f079b"),
    ("blues", "44f0aad586ec32a1f00ed3023c940f27825347ae5134a3b71a9e4077aae9a5b0"),
]:
    ref = material(style + "_b")
    assert ref["feel"] == prefs[style + "Defaults"]["feel"] == style
    exchange(dict(ref, **prefs[style + "Defaults"]))
    assert hashlib.sha256(Path("performance.mid").read_bytes()).hexdigest() == digest
print("Timing, stroke, intensity and reference take checks passed")
