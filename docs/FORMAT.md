# Guitar scores and performance controls

A score uses standard tuning, 4/4 time and a fixed tempo of 40–240 BPM. Each bar has sixteen steps. Run these commands from the installed skill's `scripts` directory. In a source checkout, run the scripts from `src/cli` and use scores from `examples/scores`. Set `TAKES` to your media directory first.

```bash
python3 play.py "$TAKES/Chops" Em9 A13 --style funk --bpm 100 --seed 310
python3 player.py expression.json "$TAKES/Expression"
python3 player.py lead.json "$TAKES/Lead"
```

## Chords and strumming

Supply one chord per bar. The pattern accepts optional spaces for readability.

| Symbol | Action |
| --- | --- |
| `D d` | Downstroke, accented or normal |
| `U u` | Upstroke, accented or normal |
| `A a` | Alternate down and up by step parity, including rests |
| `M m` | Palm-mute the lowest sounding string only |
| `x` | Left-hand dead stroke |
| `-` | Leave space for natural decay |
| `!` | Cut the previous strum or palm-muted stroke in this bar without a new attack |

Use `gateMs` to limit duration and `spreadMs` to set the nominal sweep across strings. Attacks can otherwise ring until the next action. A bar's `palmDepth` accepts an integer from 0 to 127 or sixteen integers. It affects M and m. Zero plays the lowest string openly. Omitting it gives full damping.

Automatic voicings cover major, minor, power, dominant seventh, m7, maj7, sus4, 9, m9 and 13 chords. Legacy shapes use fifth- or sixth-string roots. Compact and full voicings consider adjacent string groups, a three-fret span and a simplified finger count. The search keeps up to 24 candidates per bar and favors small position changes and shared fingerings. Compact voicings may omit the root of a 13th chord. Automatic palm-muted shapes put the root on the lowest sounding string.

For inversions or exact shapes, set `fretsLowToHigh` from low E to high E, using `null` to skip a string. The model does not check individual hand size.

## Single notes and expression

Each `notes` entry contains the guitar string number (1 is high E), fret, zero-based start step, duration in steps, gesture and optional amount. Set `velocities` in the same order to specify individual attack strengths from 1 to 127. Notes may cross bar lines within the score. Avoid overlapping notes on one string.

| Example | Result |
| --- | --- |
| `[2,10,0,7,"prebendRelease",2]` | Start a whole step above the fretted pitch and release it |
| `[3,0,0,5,"touch",3]` | Touch the third partial of the open G string |
| `[3,7,5,5,"pinch",5]` | Request a fifth-partial pinch harmonic |

Other gestures include `pick`, `palm`, `dead`, `hammer`, `pull`, `slide`, `tap`, `vibrato`, `bend`, `bendUp` and `bendRelease`. Hammer-ons, pull-offs and slides start exactly when the preceding note on the same string ends. See [MIDI.md](MIDI.md) for curve timing and partial ranges.

Use `"chokeSteps": [5, 11]` to damp only notes starting on the sixth and twelfth steps at note-off. The compiler rounds the onset down to its step, including small strum offsets. Set the length to the desired stop. An empty or omitted list leaves the natural release intact. Use the AU or `render_midi.py` for this feature. The original offline engine renders its usual release.

## Feel and fingering

| CLI | JSON field | Effect |
| --- | --- | --- |
| `--feel` | `feel` | Funk emphasizes beats 2 and 4. Rock emphasizes strong beats and damping. Blues delays weak beats slightly. Hard uses the Hard Rock B picking rules. |
| `--humanize` | `humanize` | 0–1, default 1 with a feel. Zero restores the original timing and velocity. An explicit voicing still applies. |
| `--timing-ms` | `timingMs` | Additional delay limit, 0–30 ms. Zero keeps seeded variation and the basic strum spread. |
| `--voicing` | `voicing` | Legacy shapes, compact upper strings or full shapes with a low root |
| `--position` | `position` | Preferred fret from 0 to 19 for compact or full shapes |

New funk takes default to compact voicings around fret 7 with full humanization. Rock, verse and chorus use the Rock B feel. Use `--feel legacy` to omit the feel field. Existing JSON scores keep their saved behavior. Humanization adjusts gates, releases before large shifts and moves linked onsets and endings together.

See `preferences.json` for blues defaults and `rock_b.json` and `blues_b.json` for reference performances. To reproduce Hard Rock B, render `hard_b.json` with `player.py` and replay `Left.mid` with `vg_midi.py`. Use `Replay.wav` for comparison. The score supplies the low-string responses and double-stop bends.

## Files and Logic playback

Each take contains two independently seeded performances. The left and right WAV files are 48 kHz, 24-bit mono DI. Align them on separate mono tracks and add Logic effects as desired. `Stereo_DI.wav` interleaves the takes. Set the project tempo to match the score and keep the last bar for decay.

The event JSON stores the zero-based string index from low to high, fret, beat position, duration in beats, velocity, palm mute, dead stroke, attack type, bend in semitones, upstroke and vibrato in semitones. Extended events can append `depth`, `partial` or `shape` in an object. The `.grm` files use the upstream Song format. See [MIDI.md](MIDI.md) for the per-string data. Preserve the score and seed to regenerate a take.

The performance compiler and wrappers are licensed under AGPL-3.0-or-later. The source distribution includes the GRM Guitar and cppgrm licenses.
