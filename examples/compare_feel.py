"""Generate baseline and expressive performances of the same rock and blues scores."""

import argparse
import json
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/cli"))
import player
from articulations.scores import blues, rock
from vg_midi import SPEC, decode


def notes(folder, side):
    take = decode((folder / (side + ".mid")).read_bytes())
    assert take["bars"] == 8
    with wave.open(str(folder / (side + ".wav"))) as audio:
        assert audio.getparams()[:3] == (1, 3, 48000)
        assert abs(audio.getnframes() - round(48000 * 2160 / take["bpm"])) <= 1
        for _ in range(8):
            assert any(audio.readframes(round(48000 * 240 / take["bpm"])))
    return take["notes"]


def identity(note):
    return tuple(note.get(k) for k in ("channel", "fret", "kind", "palm", "partial", "vibrato")) + (
        bool(note["curve"]),
    )


def pair(root, style, score):
    folder = root / style.title()
    folder.mkdir()
    for label, doc in [("A", score), ("B", dict(score, feel=style))]:
        dest = folder / label
        dest.mkdir()
        src = dest / "score.json"
        src.write_text(json.dumps(doc, indent=2))
        player.main(src, dest)

    for side in ("Left", "Right"):
        a, b = [notes(folder / label, side) for label in "AB"]
        assert list(map(identity, a)) == list(map(identity, b))
        assert any(x["velocity"] != y["velocity"] for x, y in zip(a, b))
        ms = [
            (y["start"] - x["start"]) * 60000 / (SPEC["ppq"] * score["bpm"]) for x, y in zip(a, b)
        ]
        assert min(ms) >= 0 and max(ms) > 0
        print(style, side, len(a), "notes, maximum delay (ms)", round(max(ms), 2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    output = cli.parse_args().output
    output.mkdir(parents=True)
    pair(output, "rock", rock())
    pair(output, "blues", blues())
