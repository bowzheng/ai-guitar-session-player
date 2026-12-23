"""Render a VG-MIDI take using the same block processor as the real-time tests."""

from array import array
import argparse
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

from check import job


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
        if (
            host is None
            and Path(__file__).with_name("host").is_file()
            and not Path(__file__).with_name("build.sh").exists()
        ):
            host = Path(__file__).with_name("host")
        if host is None:
            host = work / "host"
            subprocess.run(["bash", Path(__file__).with_name("build.sh"), host], check=True)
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
