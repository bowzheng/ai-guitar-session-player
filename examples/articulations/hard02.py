"""Render the 132 BPM single-guitar alternate via VG-MIDI/1.1."""

import json
import sys
from pathlib import Path

from render import pcm, player, vg_midi
from scores import hard


def phrase():
    score = hard()
    # Keep the tapping run, the high bends, and the original chords.
    # Use the low open string under the fretting hand at XII.
    edits = {
        0: [
            [3, 12, 2, 1, "pick"],
            [3, 14, 3, 1, "hammer"],
            [2, 12, 4, 1, "pick"],
            [2, 15, 6, 6, "bendUp", 2],
            [1, 12, 6, 6, "pick"],
            [1, 12, 13, 1, "pick"],
        ],
        1: [
            [1, 15, 0, 2, "pick"],
            [1, 12, 2, 1, "pull"],
            [2, 15, 4, 2, "pick"],
            [2, 13, 6, 1, "pull"],
            [3, 12, 8, 4, "pinch", 3],
            [3, 14, 15, 1, "pick"],
        ],
        2: [
            [2, 15, 0, 5, "prebendRelease", 2],
            [2, 12, 5, 1, "pull"],
            [3, 14, 8, 2, "pick"],
            [3, 11, 10, 1, "slide"],
            [4, 12, 12, 2, "vibrato", 0.28],
        ],
        4: [
            [2, 13, 2, 1, "pick"],
            [2, 15, 3, 1, "hammer"],
            [2, 17, 4, 3, "slide"],
            [1, 15, 8, 1, "pick"],
            [2, 13, 10, 4, "pinch", 3],
        ],
        7: [[2, 15, 0, 4, "bendUp", 2], [1, 12, 0, 4, "pick"], [1, 12, 6, 9, "vibrato", 0.33]],
    }
    for i, notes in edits.items():
        score["bars"][i]["notes"] = notes
    for i, slots in {0: [0, 1, 15], 3: [15], 4: [0, 1], 7: [5]}.items():
        bar = score["bars"][i]
        bar.update(
            fretsLowToHigh=[0, None, None, None, None, None],
            pattern="".join("M" if j in slots else "-" for j in range(16)),
            gateMs=69,
            palmDepth=117,
        )
    return score


def run(folder):
    folder.mkdir()
    score = phrase()
    shapes, events = player.arrange(score, score["seed"])
    for e in events:
        step = round(e[2] * 4) % 16
        if e[5]:
            v = 126 if step == 0 else 100
        elif e[7] in [1, 2]:
            v = 75 if step % 2 else 86
        elif e[7] == 3:
            v = 112
        elif e[7] == 5 or e[8] or e[10]:
            v = 127
        elif e[0] == 5 and step in (0, 6) and e[3] >= 1:
            v = 97
        else:
            v = 124 if step % 4 == 0 else (103 if step % 2 == 0 else 88)
        e[4] = v / 127
        e[9] = int(step % 2 and not e[5] and not e[7] and not e[8] and not e[10])
    (folder / "base.json").write_text(json.dumps(score, indent=2))
    (folder / "performance.json").write_text(
        json.dumps(dict(shapes=shapes, events=events), indent=2)
    )
    takes = []
    for key, name in [(False, "Lead.mid"), (True, "Lead_KS.mid")]:
        path = folder / name
        vg_midi.midi(path, 132, events, 8, 204, key)
        takes.append(vg_midi.decode(path.read_bytes()))
    a, b = takes
    assert a == b and len(a["notes"]) == len(events)
    vg_midi.render(a, folder / "DI")
    pcm(folder / "DI" / "Replay.wav", a["bpm"])
    print("Verified", len(events), a["version"])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
