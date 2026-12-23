"""Run in a disposable directory after building the engine."""

import json
import wave
from pathlib import Path
from player import arrange
from vg_midi import decode, midi, render, VERSION

src = Path(__file__).resolve().parent


def reject(raw, reason):
    try:
        decode(raw)
    except ValueError as exc:
        assert reason in str(exc), str(exc)
    else:
        raise AssertionError("accepted invalid " + reason)


for folder in ["Rock", "Funk", "Lead", "Demo"]:
    score = json.loads((src / (folder.lower() + ".json")).read_text())
    for i, name in enumerate(["Left", "Right"]):
        seed = score.get("seed", 42) + 719 * i
        _, events = arrange(score, seed)
        cc = Path(folder, name + ".mid")
        raw = cc.read_bytes()
        doc = decode(raw)
        assert doc["version"] == VERSION and doc["seed"] == seed
        ks = Path(folder, name + "-KS.mid")
        midi(ks, score["bpm"], events, len(score["bars"]), seed, keyswitch=True)
        assert decode(ks.read_bytes()) == doc
        assert len(events) == len(doc["notes"])
        for original, n in zip(events, doc["notes"]):
            s, p, t, d, v, m, x, a, b, u, w = original
            assert (n["channel"], n["fret"]) == (s + 1, p)
            assert (n["start"], n["end"]) == (round(t * 960), round((t + d) * 960))
            assert (n["velocity"], n["palm"], n["stroke"], n["vibrato"]) == (
                round(v * 127),
                127 * m,
                127 * u,
                round(w * 32),
            )
            assert (n["kind"] == "dead") == bool(x)
            assert bool(n["curve"]) == bool(b)
            if b:
                assert abs(max(z[1] - 8192 for z in n["curve"]) * 12 / 8191 - b) < 0.002
        reject(raw[:-1], "size mismatch")
        reject(raw.replace(b"VG-MIDI/1", b"VG-MIDI/2"), "version")
    print(folder, "CC and KS agree")
raw = Path("Demo/Left.mid").read_bytes()
doc = decode(raw)
assert {n["kind"] for n in doc["notes"]} == {
    "pick",
    "hammer",
    "pull",
    "dead",
    "slide",
    "tap",
    "touch",
    "pinch",
}
pair = {n["channel"]: n for n in doc["notes"] if n["start"] == 7680}
assert pair[5]["curve"] and not pair[6]["curve"]
assert any(n["palm"] for n in doc["notes"])
reject(raw.replace(bytes([176, 6, 12]), bytes([176, 6, 2]), 1), "expected RPN")
reject(raw.replace(bytes([176, 21, 127]), bytes([176, 21, 55]), 1), "invalid CC")
reject(raw.replace(bytes([144, 40]), bytes([144, 39]), 1), "outside string")
reject(raw.replace(bytes([144, 40]), bytes([150, 40]), 1), "channels")
reject(raw.replace(bytes([128, 40, 0]), bytes([144, 40, 80]), 1), "overlap")
idx = raw.rindex(bytes([228, 0, 64]))
reject(raw[:idx] + bytes([228, 1, 64]) + raw[idx + 3 :], "outside note")
assert decode(raw.replace(bytes([128, 40, 0]), bytes([144, 40, 0]), 1)) == doc
render(doc, Path("ReplayCC"))
render(decode(Path("Demo/Left-KS.mid").read_bytes()), Path("ReplayKS"))
assert Path("ReplayCC/Replay.wav").read_bytes() == Path("ReplayKS/Replay.wav").read_bytes()
with wave.open("ReplayCC/Replay.wav") as f:
    assert f.getnframes() == 576000 and f.getsampwidth() == 3
    for _ in range(4):
        assert any(f.readframes(115200))
print("Protocol smoke tests passed, including independent bend and PCM equality.")
