# VG-MIDI reference

One guitar uses one MIDI region with a channel per string. A double-tracked part uses two performances and two files. The Virtual Guitar AU and the offline GRM adapter interpret these events. In Logic select **VG-MIDI** and set **MIDI Out Channel** to **All**. Keep the controllers and note channels together. No MPE setup or Scripter instance is required.

## Try the encoder and decoder

Run these commands from `phase1` or the installed skill's `scripts` directory after setting `TAKES` to your media folder. Choose fresh directories.

```bash
python3 player.py demo.json "$TAKES/TakeCC"
python3 player.py demo.json "$TAKES/TakeKS" --keyswitch
python3 vg_midi.py "$TAKES/TakeCC/Left.mid" --render "$TAKES/FromMidi"
python3 vg_midi.py "$TAKES/TakeKS/Left.mid" --render "$TAKES/FromKeys"
cmp "$TAKES/FromMidi/Replay.wav" "$TAKES/FromKeys/Replay.wav"
```

Omit `--render` to validate a file alone. Rendering writes `decoded.json`, `Replay.grm` and mono 48 kHz, 24-bit `Replay.wav`. The four-bar demo at 100 BPM covers strums and mutes, linked notes and tapping, a B-string bend within a double stop, vibrato and harmonics. It lasts 9.6 seconds plus 2.4 seconds of decay. MIDI quantizes timing and velocity, so a replay can differ slightly from the source score render.

## String channels

| Channel | Guitar string | Open key | MIDI range |
| ---: | --- | ---: | --- |
| 1 | 6 · low E | 40 | 40–59 |
| 2 | 5 · A | 45 | 45–64 |
| 3 | 4 · D | 50 | 50–69 |
| 4 | 3 · G | 55 | 55–74 |
| 5 | 2 · B | 59 | 59–78 |
| 6 | 1 · high E | 64 | 64–83 |

Subtract the open key from the note number to find the fret, from 0 to 19. Each channel supports one sounding note at a time. Keyswitches have separate lifetimes. Channels 7–16 are reserved. Note-on velocity ranges from 1 to 127. Use the fretted base pitch for harmonics and a valid string pitch for dead strokes.

## Articulation at note-on

The default encoder sends CC20–23 before each note. Keyswitch mode replaces CC20 and the basic CC21 values with silent, latched notes on the same channel. Releasing a switch leaves its selection active. Use MIDI numbers to avoid octave naming differences between hosts.

| Gesture | CC20 | CC21 | Switch |
| --- | ---: | ---: | ---: |
| Pick | 0 | 0 | 24 |
| Palm mute | 0 | 127 | 25 |
| Dead stroke | 1 | 0 | 26 |
| Hammer-on | 2 | 0 | 27 |
| Pull-off | 2 | 0 | 28 |
| Slide | 3 | 0 | 29 |
| Touch harmonic | 5 | 0 | 30 |
| Tap | 4 | 0 | 31 |
| Pinch harmonic | 6 | 0 | 32 |

A linked note starts at the preceding note's end tick on the same string and changes fret. A dead stroke cannot start the link. CC20 value 2 uses pitch direction to distinguish hammer-ons and pull-offs. Keyswitches also validate the direction. Taps and pinch harmonics need a fretted note. The internal attack codes for `tap`, `touch` and `pinch` are 3, 4 and 5 respectively.

| Control | Meaning |
| --- | --- |
| CC21 | Palm depth, 0 open and 127 fully muted. Intermediate values require 1.1. |
| CC22 | 0 downstroke, 127 upstroke |
| CC23 | Vibrato depth from 0 to 96, divided by 32 to get semitones. Use fretted notes. |
| CC24–26 | Reserved for pick position, pickup and fretting pressure |
| CC27 | Harmonic partial in 1.1. Zero restores the default. |
| CC72 | AU release control. Zero requests a fast stop and 64 restores natural release. |

Controls are per string. CC20–23 start at zero. The engine samples their state at note-on. Later values affect the next attack. At a shared tick, file order determines which value wins.

### Selective stops

CC72 is independent of palm damping and dead strokes. A note-off velocity of 100 or higher also requests a fast stop. When selective release is enabled, the encoder sets CC72 at each attack and uses release velocity 120 for a stop. To remove it, restore CC72 to 64 and reset the release velocity to zero, or use `edit_midi.py --choke off` with the target note. Unmarked notes release naturally.

### Bends

Send RPN 0 on each string in this controller/value order, `(101,0) (100,0) (6,12) (38,0) (101,127) (100,127)`. Legacy files may omit the entire sequence. The wheel is centered at 8192, least significant seven bits first. The declared range is ±12 semitones. The GRM path supports fretted upward bends of 0–3 semitones and their release, subject to the physical model. Convert wheel position with `(value - 8192) * 12 / 8191`.

The original bend uses 32 points. Custom curves interpolate between points and hold the final point until note-off. For the first point of a prebend, send the wheel value immediately after note-on at the same tick. The offline renderer applies the initial offset at the attack.

| Score gesture | Timing as a fraction of note duration |
| --- | --- |
| `bendUp` | Reach the target at 25% and hold |
| `bendRelease` | Reach it at 25%, release from 60% and return by 85% |
| `prebendRelease` | Start at the target, release from 40% and return by 75% |

At a shared tick, end the previous note and switches, center the old bend, set switches or CC values, send the new note-on and then its bend points. End every note and return every active bend to center.

## File format and versions

The writer produces a single-track SMF 0 file at 960 PPQ, fixed 4/4, 40–240 BPM and 1–256 whole bars. Tick zero carries an FF 01 text marker such as `VG-MIDI/1.0 seed=42`, per-string RPN setup, one FF 51 tempo and FF 58 meter. Seeds range from 0 to 2147483647. FF 2F marks the score end, excluding the audio tail.

The decoder accepts positive PPQ, running status and zero-velocity note-on as note-off. Unmarked legacy files default to seed 42, which can change the right take or a custom performance. Unknown protocol versions, uncleared bends, overlapping string notes, out-of-range values, truncated events and unsupported messages fail validation.

**VG-MIDI/1.1** adds graded palm pressure and explicit harmonic partials. Scores that use neither extension still write 1.0. The 1.1 reader accepts both versions. Keep the marker when exporting from a DAW.

- CC21 values 1–126 are normalized by 127. The offline renderer shares pressure within a sixteenth step and rejects conflicting intermediate depths. The model interpolates pressure in sixteenth increments. In keyswitch mode, send key 25 followed by the desired CC21 value.
- Send CC27 before each note, resetting it to zero for ordinary notes. Touch harmonics accept partials 2–12 and default to 2. Pinch harmonics accept 2–8 and otherwise follow pick position. String and pick geometry determine the resulting strength.

Try `expression.json` in place of `demo.json` to hear the extensions. Keep the two encodings on separate instruments when comparing them. Other synthesizers may play keyswitches as bass notes. Avoid destructive quantization, channel remapping and transposition. Revalidate exports because SMF 1, tempo changes, metadata loss and reordered events can prevent exact replay.
