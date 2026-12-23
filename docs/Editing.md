# Real-time guitar and editable MIDI

## Play a per-string performance

Install the [Virtual Guitar AU](Logic.md) and select **AU Instruments → Bowen Zheng → Virtual Guitar → Mono**. Use one instance per guitar. Set MIDI Out Channel to All, choose VG-MIDI and keep all six channels and their controller events in one region. Set Release and Articulation to As played. Add Logic effects after the instrument.

The real-time processor produces mono floating-point pickup audio at sample offsets within each block. The AU supports 44.1 and 48 kHz and can duplicate the mono output to stereo. The keyboard mode assigns notes to strings automatically.

## Edit a note or release

Build the host from the repository root. Set `TAKES` to your media folder and `SOURCE` to a VG-MIDI file. The example lists notes, shortens the second note to 240 ticks, adds a stop and renders the result.

```bash
export TMPDIR="$TAKES"
bash scripts/build-tools.sh
python3 src/cli/edit_midi.py "$SOURCE"
python3 src/cli/edit_midi.py "$SOURCE" --note 2 --choke on --length 240 --out "$TAKES/Short.mid"
python3 src/cli/edit_midi.py "$TAKES/Short.mid" --note 2 --choke off --out "$TAKES/Natural.mid"
python3 src/cli/render_midi.py "$TAKES/Short.mid" "$TAKES/Short.wav"
```

Note numbers in the editor begin at 1. Use `--velocity 72` to adjust an attack or `--pitch` to change its pitch within the current string's fret range. Keep linked notes adjacent. Edit bend duration in the source score. Turning off a choke leaves the current length unchanged.

In a bar, `"chokeSteps": [5, 11]` stops only the notes starting on the sixth and twelfth steps. Set their lengths to reach the intended release point. Leave the list empty to let other notes ring. Use the AU or `render_midi.py` to hear the stops. The earlier offline score renderer keeps its original release behavior. See the [controller and release rules](MIDI.md).

## Generate and compare two parts

`describe.py` reads a constrained JSON brief. Its English direction keywords are `dense`, `sparse`, `high`, `offbeat`, `ninth` and `legato`. Previous Chinese briefs remain compatible. The generator takes chord symbols and performance cues and uses a seed to produce a reproducible pair of parts.

```json
{
  "bpm": 100,
  "seed": 310,
  "sections": [
    {"chords": "Em9 A13", "direction": "sparse offbeat high ninth"},
    {"chords": "Dmaj7 B7", "direction": "dense legato"}
  ]
}
```

Save the example as `brief.json` in the media folder. Use a fresh output directory. The generator records hashes for the sources and MIDI. The separate comparison command expects two takes under `Comparison/A/Verse` and `Comparison/B/Verse`, each containing `Lead.mid` and `Rhythm.mid`.

```bash
python3 -B src/cli/describe.py "$TAKES/brief.json" "$TAKES/NewPair"
python3 -B src/cli/compare.py "$TAKES/Comparison" Verse
```

## Processor and tests

Construct `VGProcessor` outside the audio thread. The callback handles MIDI at sample offsets without reading files, building models or parsing SMF data. GRM grants the processor friend access to apply per-string actions. The live model interpolates preallocated modal damping and frequency ratios for intermediate pressure. Slides follow GRM's real-time path. These details can produce differences from offline score rendering.

Invalid timestamps silence and reset the processor. Reset on stop and reposition. Starting halfway through a held note requires the host to chase that note.

```bash
export TMPDIR="$TAKES"
python3 -B tests/check_realtime.py "$TAKES/LiveCheck" --stress
```

The standard run compares six scores with their keyswitch versions. Stress mode adds 38 rock passes per configuration, resetting for each pass. It measures processing time against the block deadline and monitors ordinary C++ allocations. Device scheduling and other system allocations fall outside the measurement.

The original test run covered 44.1 and 48 kHz with 128- and 256-frame buffers. CC and keyswitch output matched sample for sample within a configuration. The long rock run averaged 2.78–3.03% of the block deadline with no overruns in that run. An earlier run had one overrun. Buffer size can affect the signal. Direct AU tests covered reset, parameters and repeated playback. Apple auval passed on the development Mac.

See the [listening study](Listening.md) for the original comparisons.
