"""Render the four untagged keyboard lines through the installed Audio Unit."""

import math
import plistlib
import struct
import subprocess
import sys
import wave
from array import array
from pathlib import Path

from demo import demo
from vg_midi import messages


def run(path):
    root = Path(__file__).resolve().parents[2]
    path.mkdir(parents=True, exist_ok=False)
    plugin = (
        Path.home()
        / "Library/Audio/Plug-Ins/Components/Virtual Guitar.component/Contents/MacOS/VirtualGuitar"
    )
    subprocess.run(
        [
            "clang++",
            "-O2",
            "-std=c++20",
            root / "tests/au/probe.cpp",
            "-framework",
            "AudioToolbox",
            "-framework",
            "CoreFoundation",
            "-o",
            path / "probe",
        ],
        check=True,
    )
    score = demo()
    (path / "Keyboard.mid").write_bytes(score)
    at = 14
    tracks = []
    for i in range(5):
        size = 8 + int.from_bytes(score[at + 4 : at + 8], "big")
        tracks.append(score[at : at + size])
        at += size
    assert at == len(score)
    duration = round(16 * 60 / 112 * 48000)
    jobs = []
    for i, track in enumerate(tracks[1:]):
        stream = messages(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 960) + track)
        assert next(stream) == 960
        notes = []
        for t, s, k, v in stream:
            if s == 255:
                continue
            assert s in (128, 144)
            offset = round((t - i * 15360) * 60 / 112 * 50)
            notes.append(f"{offset} {s} {k} {v}")
        jobs.extend([f"P{i}.raw {duration + 24000} {len(notes)} 2", *notes])
    subprocess.run(
        [path / "probe", plugin, "48000", "128"],
        cwd=path,
        check=True,
        text=True,
        input="\n".join(jobs) + "\n",
    )
    mix = array("f", [0]) * (4 * duration + 24000)
    manifest = plistlib.loads((root / "src/au/Info.plist").read_bytes())["AudioComponents"][0]
    for i, name in enumerate(["Clean", "Funk", "British", "Hard Rock"]):
        patch = path / f"P{i}.aupreset"
        preset = plistlib.loads(patch.read_bytes())
        # A direct factory probe has no registry entry. Supply the AU identity
        # from the build manifest before exporting a host-loadable preset.
        for key in ["type", "subtype", "manufacturer"]:
            preset[key] = int.from_bytes(manifest[key].encode("ascii"), "big")
        preset["name"] = "Virtual Guitar " + name
        (path / (preset["name"] + ".aupreset")).write_bytes(plistlib.dumps(preset))
        patch.unlink()
        x = array("f")
        x.frombytes((path / f"P{i}.raw").read_bytes())
        assert all(map(math.isfinite, x))
        rms = math.sqrt(sum(v * v for v in x) / len(x))
        assert rms > 1e-4
        gain = min(0.65 / max(map(abs, x)), 0.072 / rms)
        for j, v in enumerate(x):
            mix[i * duration + j] += v * gain
    assert max(map(abs, mix)) < 1.0
    with wave.open(str(path / "Keyboard-DI.wav"), "wb") as w:
        w.setparams((1, 3, 48000, 0, "NONE", "NONE"))
        for offset in range(0, len(mix), 16384):
            w.writeframesraw(
                b"".join(
                    round(x * 8388607).to_bytes(3, "little", signed=True)
                    for x in mix[offset : offset + 16384]
                )
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
