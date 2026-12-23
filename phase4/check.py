"""Exercise live VG-MIDI at host block boundaries. Keep every render on the take drive."""

from array import array
from pathlib import Path
import argparse
import json
import math
import subprocess
import sys
import wave

base = Path(__file__).resolve().parent
source = base.parent / "phase1"
sys.path.insert(0, str(source))
from player import arrange
from vg_midi import decode, messages, midi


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


def write(path):
    data = array("f")
    data.frombytes(path.read_bytes())
    peak = max(map(abs, data))
    assert all(map(math.isfinite, data)) and peak > 0
    # Listening copy only. Host measurements are on the unnormalised signal.
    with wave.open(str(path.with_suffix(".wav")), "wb") as w:
        w.setparams((1, 3, 48000, 0, "NONE", "NONE"))
        w.writeframes(
            b"".join(
                round(f * 0.68 * 8388607 / peak).to_bytes(3, "little", signed=True) for f in data
            )
        )


def run(root, stress):
    root.mkdir(parents=True)
    host = root / "host"
    subprocess.run(["bash", str(base / "build.sh"), str(host)], check=True)
    paths = []
    for name in ["demo", "expression", "rock_b", "blues_b", "hard_b", "funk"]:
        doc = json.loads((source / (name + ".json")).read_text())
        if name == "funk":
            doc.update(json.loads((source / "preferences.json").read_text())["funkDefaults"])
            for bar in doc["bars"]:
                bar.pop("fretsLowToHigh", None)
        seed = doc.get("seed", 42)
        _, events = arrange(doc, seed)
        for keys in [False, True]:
            p = root / (name + ("_ks" if keys else "") + ".mid")
            midi(p, doc["bpm"], events, len(doc["bars"]), seed, keys)
            paths.append(p)
    for rate in [48000, 44100]:
        for block in [128, 256]:
            dest = root / f"{rate}-{block}"
            dest.mkdir()
            jobs = "".join(job(p, rate, 38 if stress and p.stem == "rock_b" else 1) for p in paths)
            with (dest / "report.txt").open("w") as report:
                subprocess.run(
                    [host, str(rate), str(block)],
                    input=jobs,
                    text=True,
                    check=True,
                    cwd=dest,
                    stdout=report,
                )
            for p in paths[::2]:
                audio = dest / p.with_suffix(".raw").name
                ks = dest / (p.stem + "_ks.raw")
                assert audio.read_bytes() == ks.read_bytes(), (audio, "keyswitch mismatch")
                if rate == 48000 and block == 128:
                    write(audio)
            print(rate, block, "passed", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--stress", action="store_true")
    args = cli.parse_args()
    run(args.output.resolve(), args.stress)
