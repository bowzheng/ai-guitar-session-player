"""Render a VG-MIDI take using the same block processor as the real-time tests."""

import argparse
import math
import subprocess
import wave
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory

from vg_midi import decode, messages
from vg_paths import executable


def job(path, rate, repeats=1):
    raw = path.read_bytes()
    info = decode(raw)
    stream = messages(raw)
    ppq = next(stream)
    samples = 60 * rate / (ppq * info["bpm"])
    events = []
    for t, status, key, value in stream:
        if status != 255:
            events.append(f"{round(t * samples)} {status} {key} {value}")
    frames = round((info["bars"] + 1) * 4 * ppq * samples)
    return "\n".join([f"{path.stem}.raw {frames} {len(events)} {repeats}", *events]) + "\n"


def render(source, target, host=None):
    target = target.resolve()
    if target.suffix.lower() != ".wav" or target.exists():
        raise ValueError("Choose a new WAV output path")
    with TemporaryDirectory(dir=target.parent) as folder:
        work = Path(folder)
        # The host reads whitespace-delimited names. Keep user paths outside its job stream.
        take = work / "take.mid"
        take.write_bytes(source.read_bytes())
        commands = job(take, 48000)
        if host is None:
            host = executable("host")
        subprocess.run(
            [host.resolve(), "48000", "128"], cwd=work, input=commands, text=True, check=True
        )
        data = array("f")
        data.frombytes((work / "take.raw").read_bytes())
        if not all(math.isfinite(x) and abs(x) <= 1 for x in data) or not any(data):
            raise ValueError("Silent, non-finite or clipped DI")
        # Fixed gain is essential for velocity edits and matching successive bounces.
        with wave.open(str(work / "take.wav"), "wb") as wav:
            wav.setparams((1, 3, 48000, 0, "NONE", "NONE"))
            for i in range(0, len(data), 32768):
                wav.writeframesraw(
                    b"".join(
                        round(x * 8388607).to_bytes(3, "little", signed=True)
                        for x in data[i : i + 32768]
                    )
                )
        (work / "take.wav").rename(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--host", type=Path)
    args = parser.parse_args()
    render(args.source, args.target, args.host)
