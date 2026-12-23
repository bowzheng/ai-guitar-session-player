# Guitar examples

Run commands at the repository root. Set `TAKES` to an existing media directory. Use a fresh output folder for every command.

```bash
bash scripts/build-tools.sh
python3 -B src/cli/play.py "$TAKES/Rock01" C G Am F --bpm 135 --style rock
python3 -B src/cli/play.py "$TAKES/Funk01" Em9 A13 --style funk --bpm 100 --seed 310
python3 -B src/cli/player.py examples/scores/lead.json "$TAKES/Lead01"
python3 -B src/cli/player.py examples/scores/expression.json "$TAKES/Expression01"
```

The [scores](scores) include the rock and funk rhythm templates, a lead, a four-bar controller demo, expressive techniques and three reference performances. See the [score format](../docs/FORMAT.md) and [MIDI guide](../docs/MIDI.md) for editing instructions.

Rock plays a muted verse followed by open chords. For double tracking, align the left and right performances at the same bar on separate tracks and pan them apart. Use one side for a single guitarist. The rendered WAVs are dry. Add effects in Logic.

## Compare performances

```bash
python3 -B examples/compare_funk.py "$TAKES/FunkComparison"
python3 -B examples/compare_feel.py "$TAKES/FeelComparison"
python3 -B examples/articulations/render.py "$TAKES/Articulations"
```

The funk preview compares four voicing and timing choices. The rock and blues pairs preserve the notes and change the timing and dynamics. The [articulation studies](articulations/README.md) cover funk, rock, blues and hard rock.
