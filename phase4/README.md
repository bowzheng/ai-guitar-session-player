# Real-time guitar and editable MIDI

## Play a per-string performance

Install the [Virtual Guitar AU](../phase5/README.md) and select **AU Instruments → Bowen Zheng → Virtual Guitar → Mono**. Use one instance per guitar. Set MIDI Out Channel to All, choose VG-MIDI and keep all six channels and their controller events in one region. Set Release and Articulation to As played. Add Logic effects after the instrument.

The real-time processor produces mono floating-point pickup audio at sample offsets within each block. The AU supports 44.1 and 48 kHz and can duplicate the mono output to stereo. The original Phase 4 build exposed only pickup gain. The current build includes a keyboard mode and panel.

## Edit a note or release

Build the host from the repository root. Set `TAKES` to your media folder and `SOURCE` to a VG-MIDI file. The example lists notes, shortens the second note to 240 ticks, adds a stop and renders the result.

```bash
export TMPDIR="$TAKES"
bash phase4/build.sh "$PWD/phase4/host"
python3 phase4/edit_midi.py "$SOURCE"
python3 phase4/edit_midi.py "$SOURCE" --note 2 --choke on --length 240 --out "$TAKES/Short.mid"
python3 phase4/edit_midi.py "$TAKES/Short.mid" --note 2 --choke off --out "$TAKES/Natural.mid"
python3 phase4/render_midi.py "$TAKES/Short.mid" "$TAKES/Short.wav"
python3 -B phase4/test_edit.py
```

Note numbers in the editor begin at 1. Use `--velocity 72` to adjust an attack or `--pitch` to change its pitch within the current string's fret range. Keep linked notes adjacent. Edit bend duration in the source score. Turning off a choke leaves the current length unchanged.

In a bar, `"chokeSteps": [5, 11]` stops only the notes starting on the sixth and twelfth steps. Set their lengths to reach the intended release point. Leave the list empty to let other notes ring. Use the AU or `render_midi.py` to hear the stops. The earlier offline score renderer keeps its original release behavior. See the [controller and release rules](../phase1/MIDI.md).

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

Save the example as `brief.json` in the media folder. Use a fresh output directory. The generator records hashes for the sources and MIDI. The comparison command expects matching A and B directories for the named section.

```bash
python3 -B phase4/describe.py "$TAKES/brief.json" "$TAKES/NewPair"
python3 -B phase4/compare.py "$TAKES/Phase4-01/Summer" 18-25
```

## Processor and tests

Construct `VGProcessor` outside the audio thread. The callback handles MIDI at sample offsets without reading files, building models or parsing SMF data. GRM grants the processor friend access to apply per-string actions. The live model interpolates preallocated modal damping and frequency ratios for intermediate pressure. Slides follow GRM's real-time path. These details can produce differences from offline score rendering.

Invalid timestamps silence and reset the processor. Reset on stop and reposition. Starting halfway through a held note requires the host to chase that note.

```bash
export TMPDIR="$TAKES"
python3 -B phase4/check.py "$TAKES/LiveCheck" --stress
```

The standard run compares six scores with their keyswitch versions. Stress mode adds 38 rock passes per configuration, resetting for each pass. It measures processing time against the block deadline and monitors ordinary C++ allocations. Device scheduling and other system allocations fall outside the measurement.

The Phase 4 test run covered 44.1 and 48 kHz with 128- and 256-frame buffers. CC and keyswitch output matched sample for sample within a configuration. The long rock run averaged 2.78–3.03% of the block deadline with no overruns in that run. An earlier run had one overrun. Buffer size can affect the signal. Direct AU tests covered reset, parameters and repeated playback. Apple auval passed on the development Mac.

## Listening study

The local study used three supplied score images and [Chinese Football's recording of Summer Limited Girlfriend](https://chinesefootball.bandcamp.com/track/summer-limited-girlfriend). The 118 BPM, 4/4 excerpt project spans 65 bars, about 132.2 seconds. Timing, fills, bass movement, velocity, string spacing and bend curves were estimated from the score and stereo mix. Song assets stay on the media drive.

| Section | Source bars | Excerpt project |
| --- | --- | --- |
| Intro | 1–17 | 1–17 |
| Verse | 18–33 | 18–33 |
| Chorus | 34–49 | 34–49 |
| Instrumental solo | 76–91 | 50–65 |

The `Phase4-03/Summer` folder contains a combined arrangement and individual sections. `Summer-VG.mid` retains per-string controllers, bends and velocities. `Summer-Edit.mid` uses conventional channels for note editing. `Band.mid` contains bass and drums. `Lead.mid` and `Rhythm.mid` each carry one guitar. Rendering sections separately can change humanization slightly.

### First comparison

For bars 18–25, the description-driven version used Dmaj7 and Gmaj7 as a working hypothesis. The generator took only the brief. Its hashes were saved before the chart version was built. The score images had already appeared in the conversation, so this was an informed comparison. The simplified instrumental backing omitted vocals.

In `Shared/SummerAB.logicx`, A occupies bars 1–8 and B occupies 9–16. Simple Foundation and SoCal provide MIDI backing. Two processed guitars use Brit and Clean. The stereo 48 kHz, 24-bit comparison lasts 32.542 seconds and switches at about 16.27 seconds. Both halves measured about −20.6 LUFS. The final bounce excludes the metronome.

The comparison pairs onsets one-to-one within an eighth of a beat and checks exact pitch. Each lead had 63 notes. Of 38 onset pairs, 2 also matched pitch. The rhythm parts had 152 and 192 string notes, with 96 onset pairs and 52 pitch matches. Matching density alone left substantial melodic differences.

### Second comparison

The local `Phase4-02` study kept the lead's final A4 in bars 18 and 19 and changed the rhythm ending to A4 and C♯5 after checking a peak near 556 Hz. The second dyad in bar 20 returned to D4 in the lower voice. The endings in bars 22–24 moved one sixteenth later. The selective release pass changed 66 string notes in 27 rhythm strokes, leaving 126 lengths intact. The solo accompaniment kept natural release.

`B2Drive.logicx` compares Brit and Clean with British Invasion over two eight-bar passes. Lead and rhythm were matched to −26 and −27 LUFS before mixing with Punchy Bottom and SoCal. Each full mix measured −19.2 LUFS. The project retains MIDI drums and bass with processed guitar audio. The four-track `Summer-B2.mid` omits per-string controls for easier conventional note editing.
