"""Verify the optional GRM expression profile and physical pressure response."""

import json
import wave
from pathlib import Path
from player import main, arrange
from vg_midi import decode, render, EXT, VERSION

base = Path(__file__).resolve().parent
src = base / "expression.json"
main(src, "Exp")
main(src, "ExpKS", True)
for side in ["Left", "Right"]:
    take = decode(Path("Exp", side + ".mid").read_bytes())
    assert take == decode(Path("ExpKS", side + ".mid").read_bytes())
    assert take["version"] == EXT
    assert [n["palm"] for n in take["notes"][:8]] == [0, 0, 32, 32, 72, 72, 127, 127]
    assert [n["partial"] for n in take["notes"][-6:]] == [2, 3, 4, 3, 5, 0]
    up, release, pre = [n["curve"] for n in take["notes"] if n["curve"]]
    assert up[0][1] == 8192 and up[-1][1] > 9500
    assert release[0][1] == release[-1][1] == 8192 and max(v for _, v in release) > 9500
    assert pre[0][1] > 9500 and pre[-1][1] == 8192
render(take, Path("ExpReplay"))
with wave.open("ExpReplay/Replay.wav") as f:
    assert f.getnframes() == 806400
    for _ in range(6):
        assert any(f.readframes(115200))
pressure = json.loads(src.read_text())
pressure["bars"] = pressure["bars"][:1]


def compare(depth):
    pressure["bars"][0]["palmDepth"] = depth
    target = Path("D" + str(depth))
    target.mkdir()
    score = target / "score.json"
    score.write_text(json.dumps(pressure))
    main(score, target)
    return (target / "Left.wav").read_bytes()


assert compare(32) != compare(96)
assert decode(Path("Demo/Left.mid").read_bytes())["version"] == VERSION
for depth in [-1, 128, [12, 13]]:
    pressure["bars"][0]["palmDepth"] = depth
    try:
        arrange(pressure, 0)
    except ValueError:
        continue
    raise AssertionError("invalid pressure accepted")
print("Expression profile passed")
