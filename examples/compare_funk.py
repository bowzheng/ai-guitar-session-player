"""Render four comparison takes through the installed skill or source scripts."""

import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path


def make(root, scripts):
    root.mkdir(exist_ok=False)
    sys.path.insert(0, str(scripts))
    from vg_midi import decode

    takes = []
    # Same rhythm and RNG seed. Compare the two compact takes to isolate feel.
    common = ["Em9", "A13", "Dmaj7", "B7", "--bpm", "100", "--style", "funk", "--seed", "310"]
    for name, options in [
        ("A", ["--feel", "legacy"]),
        ("B", ["--feel", "legacy", "--voicing", "compact", "--position", "7"]),
        ("C", []),
        ("D", ["--feel", "funk", "--position", "12"]),
    ]:
        path = root / name
        subprocess.run(
            [sys.executable, str(scripts / "play.py"), str(path), *common, *options], check=True
        )
        for side in ("Left", "Right"):
            perf = json.loads((path / (side + ".json")).read_text())
            notes = decode((path / (side + ".mid")).read_bytes())["notes"]
            assert len(notes) == len(perf["events"])
        with wave.open(str(path / "Left.wav")) as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 3, 48000)
            audio = w.readframes(w.getnframes())
            assert abs(len(audio) - 576000 * 3) <= 3
            takes.append(audio[: 576000 * 3].ljust(576000 * 3, b"\0"))
        if name == "B":
            locked = perf["shapes"]
        if name == "C":
            assert locked == perf["shapes"]
    assert len(set(takes)) == 4
    with wave.open(str(root / "Compare_DI.wav"), "wb") as w:
        w.setparams((1, 3, 48000, 0, "NONE", "NONE"))
        w.writeframes(b"".join(takes))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--scripts", type=Path, default=Path(__file__).resolve().parents[1] / "src/cli"
    )
    args = cli.parse_args()
    make(args.output, args.scripts)
