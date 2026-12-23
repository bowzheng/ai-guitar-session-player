# Virtual Guitar

**AI-assisted guitar performance for Logic Pro**

Bowen Zheng · Audio Unit 0.5.4 for macOS

**[Download for Apple silicon](https://github.com/bowzheng/ai-guitar-session-player/releases/download/v0.5.4/Virtual-Guitar-0.5.4-arm64.zip)** · [Release notes](https://github.com/bowzheng/ai-guitar-session-player/releases/tag/v0.5.4) · [Install or update](#install-or-update)

On macOS 14 or later, quit Logic Pro, unzip the installer and double-click **Install.command**. Use the same steps to upgrade. The package is locally signed and has no Apple notarization. Intel users can build from source.

## Logic Pro demo · 54 seconds

Unmute the video to hear Virtual Guitar play an excerpt from “Summer Limited Girlfriend” by Chinese Football. Watch the rhythm guitar on the left and the lead on the right as Logic Pro plays both MIDI tracks.

https://github.com/user-attachments/assets/a5630933-ea7f-4ae6-995f-b71d1f596f92

## How it works

**A physically modeled electric guitar.** The GRM engine simulates how each of the six strings vibrates and decays. Pick harder, ease off a palm mute or let one string ring through a bend, and the model responds to those changes for a more lifelike sound.

**Direct AI control.** Give Codex chords, a rhythm and playing instructions. With the Virtual Guitar skill, Codex chooses strings and frets, shapes each attack and release, and generates editable MIDI and dry guitar audio.

**Play directly in Logic Pro.** Load **AU Instruments → Bowen Zheng → Virtual Guitar → Mono** on a software instrument track. Use one track per guitar for all techniques. Play from a MIDI keyboard or import the generated performance, then add Logic’s amps, cabinets and pedals.

**Edit the MIDI.** Change pitch, timing, length and velocity in the Piano Roll. Use [MIDI controllers and pitch bend](docs/MIDI.md) to adjust articulations, mute depth, releases and bends. In generated parts, each string uses its own MIDI channel (1–6). When moving a note, move its controller and bend events with it.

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

![Virtual Guitar showing the active fret and playing technique on each string](docs/virtual-guitar.png)

## Install or update

Save your projects and quit Logic Pro with **Command-Q** first. The plug-in requires macOS 14 or later. Leave Logic closed until the installer finishes.

| What you have | Install | Upgrade |
| --- | --- | --- |
| Mac installer ZIP | Unzip and double-click **Install.command** | Repeat with the new package |
| Git checkout on main | `bash install.sh` | `bash update.sh` |
| Source ZIP | Run `bash install.sh` in the extracted folder | Repeat in the new source folder |

The installer checks for a running Logic process and validates the registered AU version after installation. It restores the previous component if validation fails. Double-click **Check.command** in the extracted installer or run `bash install.sh --check` from source to check your installation without replacing files. See [troubleshooting](docs/Install.md#if-a-guitar-is-silent-or-unavailable) if Logic still reports a missing instrument.

The installer sets up the Audio Unit and the Codex skill together. Add `--plugin` or `--tools` to install just one. Source builds need Apple Command Line Tools. Generating takes with Codex requires Python 3.9 or later. See [installation and upgrades](docs/Install.md) for prerequisites and settings.

In Logic, create a software instrument track, choose **AU Instruments → Bowen Zheng → Virtual Guitar → Mono** and play a chord. Use **Auto** for ordinary MIDI. For per-string parts, choose **VG-MIDI**, set **MIDI Out Channel** to **All**, and leave Articulation and Release on **As played**.

## Generate a take

Open a new Codex session and describe a part, or try the installed player in Terminal. Set `TAKES` to a folder on your media drive.

```bash
export TAKES="/Volumes/Your SSD/Virtual Guitar/Takes"
mkdir -p "$TAKES"
VG="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar/scripts"
python3 "$VG/play.py" "$TAKES/Funk01" Em9 A13 --bpm 100 --style funk
```

Each take includes two independent performances, a stereo preview, per-string MIDI, dry guitar audio and performance data. Import one side for a single guitarist. For double tracking, align the two takes on separate tracks and pan them apart. Leave the last bar for decay.

## Guides

- [Play in Logic Pro](docs/Logic.md) covers the fretboard, presets, patches and effects.
- [Write a score](docs/FORMAT.md) covers chords, picking patterns and fingering.
- [Edit MIDI](docs/Editing.md) covers individual notes, releases and linked gestures. The [controller reference](docs/MIDI.md) lists all per-string controls.
- [Run examples](examples/README.md) to compare funk, rock, blues and lead performances.
- [Build, package and test](docs/Development.md) explains the repository layout and offline build options.

## License and upstream code

Virtual Guitar is distributed under [AGPL-3.0-or-later](LICENSE). The repository includes the required upstream headers and attribution.

- [GRM Guitar at 63ea7aca](https://github.com/innermost47/grm-guitar-vst/tree/63ea7aca608fb39ff428171a35c2d0a17b5d99d1) · [license](vendor/grm/LICENSE)
- [cppgrm at 385ae0d5](https://github.com/innermost47/cppgrm/tree/385ae0d51170c29705c078cb91f15f8aae4e6093) · [license](vendor/cppgrm/LICENSE)
