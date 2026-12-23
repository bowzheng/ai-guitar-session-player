"""Generate a fresh take from chords or a JSON score."""

import argparse
import json
from pathlib import Path

from performance import PROFILES
from player import arrange, main
from vg_paths import SCORES
from voicing import MODES

prefs = json.loads(Path(__file__).with_name("preferences.json").read_text())
p = argparse.ArgumentParser()
p.add_argument("output", type=Path)
p.add_argument("chords", nargs="*")
p.add_argument("--bpm", type=float, default=prefs["bpm"])
p.add_argument("--seed", type=int, default=prefs["seed"])
p.add_argument("--style", choices=["rock", "verse", "chorus", "funk"], default=prefs["style"])
p.add_argument("--pattern", help="one 16-slot bar, applied to each chord")
p.add_argument("--feel", choices=["legacy", *PROFILES])
p.add_argument("--humanize", type=float, help="performance strength 0..1")
p.add_argument("--timing-ms", type=float, help="extra timing variation 0..30 ms")
p.add_argument("--voicing", choices=MODES)
p.add_argument("--position", type=int, help="preferred fret for compact/full")
a = p.parse_args()
if not a.chords:
    p.error("supply at least one chord")
template = json.loads((SCORES / "rock.json").read_text())["bars"]
patterns = {
    "verse": template[:4],
    "chorus": template[4:],
    "funk": json.loads((SCORES / "funk.json").read_text())["bars"],
}
doc = {"bpm": a.bpm, "seed": a.seed, "bars": [], "spreadMs": prefs["spreadMs"]}
for name in ["feel", "humanize", "timing_ms", "voicing", "position"]:
    value = getattr(a, name)
    if value is not None:
        doc["timingMs" if name == "timing_ms" else name] = value
if a.feel == "legacy":
    doc.pop("feel")
    if a.humanize is not None or a.timing_ms is not None:
        p.error("legacy feel does not accept --humanize or --timing-ms")
else:
    # Verse and chorus are sections of the rock rhythm template.
    style = "funk" if a.style == "funk" else "rock"
    defaults = prefs[style + "Defaults"]
    if a.feel in (None, defaults["feel"]):
        doc.setdefault("feel", defaults["feel"])
        doc.setdefault("humanize", defaults["humanize"])
        if doc["humanize"] and "voicing" in defaults:
            doc.setdefault("voicing", defaults["voicing"])
            if doc["voicing"] == "compact":
                doc.setdefault("position", defaults["position"])
for section in ["verse", "chorus"] if a.style == "rock" and not a.pattern else [a.style]:
    for i, chord in enumerate(a.chords):
        pat = a.pattern or patterns[section][i % len(patterns[section])]["pattern"]
        doc["bars"].append({"chord": chord, "pattern": pat})
if a.style == "funk":
    doc["gateMs"] = prefs["funkGateMs"]
arrange(doc, a.seed)
a.output.mkdir(parents=True, exist_ok=False)
src = a.output / "score.json"
src.write_text(json.dumps(doc, indent=2))
main(src, a.output)
