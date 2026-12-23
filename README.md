# Virtual Guitar

**AI-assisted guitar performance for Logic Pro**

Bowen Zheng · Audio Unit 0.5.2 for macOS

## Logic Pro demo · 54 seconds

Unmute the video to hear Virtual Guitar play an excerpt from “Summer Limited Girlfriend” by Chinese Football. Watch the rhythm guitar on the left and the lead on the right as Logic Pro plays both MIDI tracks.

https://github.com/user-attachments/assets/a5630933-ea7f-4ae6-995f-b71d1f596f92

## How it works

**A physically modeled electric guitar.** The GRM engine simulates how each of the six strings vibrates and decays. Pick harder, ease off a palm mute or let one string ring through a bend, and the model responds to those changes for a more lifelike sound.

**Direct AI control.** Give Codex chords, a rhythm and playing instructions. With the Virtual Guitar skill, Codex chooses strings and frets, shapes each attack and release, and generates editable MIDI and dry guitar audio.

**Play directly in Logic Pro.** Load **AU Instruments → Bowen Zheng → Virtual Guitar → Mono** on a software instrument track. Use one track per guitar for all techniques. Play from a MIDI keyboard or import the generated performance, then add Logic’s amps, cabinets and pedals.

**Edit the MIDI.** Change pitch, timing, length and velocity in the Piano Roll. Use [MIDI controllers and pitch bend](phase1/MIDI.md) to adjust articulations, mute depth, releases and bends. In generated parts, each string uses its own MIDI channel (1–6). When moving a note, move its controller and bend events with it.

## Guitar techniques you can ask Codex to play

> $virtual-guitar Play Em9 and A13 at 100 BPM. Alternate downstrokes and upstrokes in sixteenths. Mix tight dead strokes with ringing chords, accent beats two and four, and mute the last chord just before the next bar.

| What the AI can control | Playing techniques and choices |
| --- | --- |
| Picking and strumming | Single notes, downstrokes, upstrokes, alternate picking, strum direction and speed, accents and syncopated funk chops |
| Chords and fingerings | Double stops, power chords, arpeggios, inversions, compact or full voicings, and exact string and fret choices |
| Muting and release | Open ringing notes, variable palm muting, left-hand dead notes and muted strums, staccato and fast stops on selected notes |
| Legato and tapping | Hammer-ons, pull-offs, slides up and down, and tapping |
| Bends and vibrato | Bend and hold, bend and release, pre-bend and release, bending one string while another rings, and adjustable vibrato depth |
| Harmonics | Touch and pinch harmonics with a choice of partials |
| Feel and dynamics | Note timing, duration, attack strength, humanized timing and velocity, and two independent takes for double tracking |

![Virtual Guitar showing the six strings, input mode, pickup and articulation controls](docs/virtual-guitar.png)

## Choose a workflow

| Goal | Start here |
| --- | --- |
| Play a MIDI keyboard or draw notes | [Install the Audio Unit and choose a Logic patch](phase5/README.md) |
| Generate a part from chords | [Install the command-line tools](#generate-a-take) |
| Write a specific riff or lead | [Score format, fingerings and articulation](phase1/README.md) |
| Edit individual strings and bends | [VG-MIDI event reference](phase1/MIDI.md) |
| Change the release of selected notes | [Real-time playback and MIDI editing](phase4/README.md) |

## Play in Logic Pro

Use macOS 14 or later with Xcode Command Line Tools and a C++23 compiler. Build on each Mac for its own CPU architecture. Run the following commands at the repository root. Set `TAKES` to a writable media folder, preferably on your external drive.

```bash
export TAKES="/Volumes/Your SSD/Virtual Guitar/Takes"
mkdir -p "$TAKES"
export TMPDIR="$TAKES"
bash phase4/au/build.sh "$TAKES/AU-build" --install
auval -v aumu Vg04 BwZg
```

Create a software instrument track and select **AU Instruments → Bowen Zheng → Virtual Guitar → Mono**. Start in **Auto** for ordinary MIDI. For an existing per-string performance, select **VG-MIDI**, set **MIDI Out Channel** to **All**, and keep both Articulation and Release on **As played**. Keep all six MIDI channels together. The instrument reads the controllers directly without Scripter.

The plug-in and the command-line skill install separately. [The Logic guide](phase5/README.md) covers offline builds, presets, effects and validation.

## Generate a take

Use Python 3.9 or later and a C++20 compiler. On macOS, run `xcode-select --install` if the compiler is missing. With `TAKES` and `TMPDIR` set as above, run the installer at the repository root. It builds the engine and real-time host, runs the regression suite and installs the skill for the current user. Generation uses the Python standard library and works offline.

```bash
bash install.sh
VG="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar"
python3 "$VG/scripts/play.py" "$TAKES/Rock01" C G Am F --bpm 135 --style rock
python3 "$VG/scripts/play.py" "$TAKES/Funk01" Em9 A13 --bpm 100 --style funk
python3 "$VG/scripts/player.py" "$VG/scripts/lead.json" "$TAKES/Lead01"
```

In a new Codex session, try this request.

> $virtual-guitar Make a two-bar funk loop with Em9 and A13 at 100 BPM. Keep the MIDI and dry guitar tracks.

Use a new directory for every take. `play.py` refuses to overwrite a take. The lower-level `player.py` can replace files. Each run produces independent left and right performances, a stereo DI preview, MIDI, and performance data. Use one side for a single guitarist. For double tracking, place the two mono files at the same start position and pan them apart. Leave the final bar for decay.

For the rock example, the open chords start at bar 5. The audio lasts 16 seconds and ends at the start of bar 10. Check the stereo image and the mono sum. The default Logic chains are Brit and Clean for funk, US Metal for rock rhythm and Warm British Combo for blues leads.

## Reproduce and compare performances

Edit `phase1/preferences.json` to set defaults, then reinstall. The rhythm template comes from `--style`. The performance comes from `--feel`. New funk takes use the C performance and rock, verse and chorus use Rock B. Use `--feel legacy` for the original timing and dynamics.

```bash
python3 "$VG/scripts/play.py" "$TAKES/Funk03" Em9 A13 Dmaj7 B7 --bpm 100 --style funk --seed 310
python3 "$VG/scripts/player.py" "$VG/scripts/rock_b.json" "$TAKES/RockB"
python3 "$VG/scripts/player.py" "$VG/scripts/blues_b.json" "$TAKES/BluesB"
python3 -B phase1/phase3_demo.py "$TAKES/Phase3-Funk"
python3 -B phase1/phase3_pairs.py "$TAKES/Phase3-Pairs"
```

The funk preview switches every 12 seconds between the original, compact voicings, the funk performance and a 12th-fret preference. Compare all four through the same clean channel strip. The paired rock and blues demos check that the notes, strings, frets, gestures and palm depths match across versions. Use two US Metal tracks at 135 BPM for rock and the left take at 100 BPM for blues. Match loudness before comparing.

See the [articulation demos](phase1/phase2_demos/README.md) for the four eight-bar test pieces. The earlier `bash phase0/check.sh` comparison requires NumPy and regenerates seven sets of DI, amp and room examples.

## Maintenance

- On a clean `main` checkout, `bash update.sh` fetches a fast-forward update and reinstalls the skill. On `phase5/playable`, use `git pull --ff-only` followed by `bash install.sh`. Rebuild the AU separately after plug-in changes.
- Run `bash test.sh` after building the engine. It checks voicings, MIDI events, pitch resets, performance expression, note editing, bilingual directions and deterministic audio. PCM hashes can differ between CPU architectures.
- Keep songs, recordings and Logic projects on the media drive. To move between Macs, consolidate project audio, keep scores and MIDI beside the project and wait for the transfer to finish before editing on the second Mac.

## License and upstream code

Virtual Guitar is distributed under [AGPL-3.0-or-later](LICENSE). The repository includes the required upstream headers and attribution.

- [GRM Guitar at 63ea7aca](https://github.com/innermost47/grm-guitar-vst/tree/63ea7aca608fb39ff428171a35c2d0a17b5d99d1) · [license](phase0/grm/LICENSE)
- [cppgrm at 385ae0d5](https://github.com/innermost47/cppgrm/tree/385ae0d51170c29705c078cb91f15f8aae4e6093) · [license](phase0/cppgrm/LICENSE)
