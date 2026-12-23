"""Verify that English directions reproduce the earlier bilingual demo briefs."""

from pathlib import Path
from tempfile import TemporaryDirectory

from describe import LEGACY_DIRECTIONS, compose, directions


def main():
    assert directions("High, Offbeat + LEGATO") == {"high", "offbeat", "legato"}
    assert not directions("highlight condensed passages")
    for keyword, alias in LEGACY_DIRECTIONS.items():
        assert directions(keyword) == directions(alias) == {keyword}
    with TemporaryDirectory() as folder:
        base = Path(folder)
        for language in ("english", "legacy"):
            sections = []
            for tokens in (("high", "ninth", "legato", "dense"), ("sparse", "offbeat")):
                text = " ".join(
                    tokens if language == "english" else [LEGACY_DIRECTIONS[t] for t in tokens]
                )
                sections.append({"chords": "Em9 A13", "direction": text})
            compose({"bpm": 100, "seed": 310, "sections": sections}, base / language)
        for stem in ("Lead", "Rhythm"):
            for suffix in (".mid", ".json"):
                name = stem + suffix
                assert (base / "english" / name).read_bytes() == (
                    base / "legacy" / name
                ).read_bytes()
    print("Direction vocabulary and MIDI parity passed")


if __name__ == "__main__":
    main()
