from pathlib import Path
from tempfile import TemporaryDirectory

from edit_midi import edit
from player import arrange
from vg_midi import decode, midi


def rejected(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("expected invalid edit")


def test_edit():
    bar = dict(
        chord="D",
        pattern="-" * 16,
        notes=[
            [2, 10, 2, 2, "pick"],
            [1, 9, 2, 2, "pick"],
            [3, 7, 8, 2, "pick"],
            [3, 11, 10, 2, "slide"],
        ],
        velocities=[87, 100, 92, 76],
    )
    bar["chokeSteps"] = [2]
    doc = dict(bpm=118, feel="funk", bars=[bar])
    for bad in ([10], [1, 2, 3, 0], [1, 2, 3, 128], [1, 2, 3, True]):
        rejected(arrange, dict(doc, bars=[dict(bar, velocities=bad)]), 10)
    _, events = arrange(doc, 10)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "edit.mid"
        for ks in (False, True):
            midi(path, 118, events, 1, 10, ks)
            raw = path.read_bytes()
            a = decode(raw)
            assert [n["velocity"] for n in a["notes"]] == bar["velocities"]
            assert [n.get("choke", False) for n in a["notes"]] == [True, True, False, False]
            assert edit(raw, 2) == raw
            off = edit(raw, 2, choke=False)
            assert [bool(n.get("choke")) for n in decode(off)["notes"]] == [
                True,
                False,
                False,
                False,
            ]
            assert decode(edit(off, 2, choke=True)) == a
            assert [bool(n.get("choke")) for n in decode(edit(raw, 3, choke=True))["notes"]] == [
                True,
                True,
                True,
                False,
            ]
            b = decode(edit(raw, 2, pitch=74, velocity=73, length=210))
            n = a["notes"][1]
            n.update(fret=10, velocity=73, end=n["start"] + 210)
            assert a == b
            rejected(edit, raw, 2, pitch=54)
            rejected(edit, raw, 1, velocity=0)
            rejected(edit, raw, 3, length=50)
            rejected(edit, raw, 2, length=3840)


if __name__ == "__main__":
    test_edit()
    print("VG-MIDI edit tests passed")
