# Playing Virtual Guitar 0.5.3 in Logic Pro

## Install on a Mac

Use macOS 14 or later, Python 3.9 or later and Xcode Command Line Tools with a C++23 compiler. Save open projects and quit Logic before upgrading. Run these commands from the repository root. Replace the example drive name with yours.

```bash
export BUILD="/Volumes/Your SSD/Virtual Guitar/AU-build"
mkdir -p "$BUILD"
export TMPDIR="$BUILD"
bash phase4/au/build.sh "$BUILD" --install
auval -v aumu Vg04 BwZg
bash phase5/test.sh "$BUILD" --host
```

The build targets the current Mac. It downloads Apple's AudioUnitSDK 1.4.0 at a pinned commit. For an offline build, place the verified `AudioUnitSDK.tar.gz` in the empty build directory first. The installer signs the component locally. The manufacturer is **Bowen Zheng**. The AU identifiers remain `aumu / Vg04 / BwZg` so existing projects can find it.

The optional starter pack contains AU presets and Logic channel strips. Set `PACK` to its extracted directory. Both installers preserve existing files with the same names.

```bash
bash phase5/install-presets.sh "$PACK/Presets"
bash phase5/install-patches.sh "$PACK/Patches"
```

The four AU presets live under `~/Library/Audio/Presets/Bowen Zheng/Virtual Guitar`. Logic patches include the effects chain. If the instrument is missing after a restart, check the Plug-in Manager and look for Bowen Zheng. For a missing user patch, check the four `.patch` packages and the local Logic sound library.

## Create a track

- For a complete channel strip, open **Library → User Patches → Virtual Guitar**. Choose **New Track with Patch** or **Replace Patch**. Replacing a patch keeps the MIDI and changes the instrument and effects.
- For a dry guitar, create a software instrument track. In the Instrument slot, select **AU Instruments → Bowen Zheng → Virtual Guitar → Mono**. Add processing under Audio FX. If the old piano name or icon remains, check the Instrument slot. Click the center of that slot and choose **View → Editor** to open the panel.

Each panel voice loads guitar parameters. Select the voice before adjusting the input and release controls. The final column describes the additional processing in the corresponding Logic patch.

| Voice | Pickup | Tone | Output | Palm mute | Logic chain |
| --- | --- | ---: | ---: | ---: | --- |
| Clean | Neck | 8.6 | 1 | 0 | Brit and Clean |
| Funk | Classic | 10 | 1 | 0 | Brit and Clean |
| British | Bridge | 7.8 | 0.82 | 0 | British Invasion |
| Hard Rock | Bridge | 9.6 | 0.76 | 68% | US Metal |

## Play and edit one guitar per track

**Live techniques.** Each active string shows its fret and an English technique label at the right edge of the fretboard. The arrows ↓ and ↑ show pick direction. Hammer-ons, pull-offs and slides follow the actual transition between notes. A disconnected legato note displays the pick stroke the engine played. A bend updates as the pitch wheel moves. Palm muting, vibrato and a scheduled choke can appear together. Long combinations use PM for palm mute and Vib for vibrato. A string clears when the note ends, including after a sustain pedal release.

**Keyboard.** Use Auto or Keyboard for a controller or ordinary piano roll. The instrument assigns notes 40–83 to six strings in standard tuning, frets 0–19. The fretboard shows active notes. Unplayable notes may be omitted. Stagger chord onsets to create a strum. CC64 sustains notes, CC1 adds vibrato to the next note and the pitch wheel bends up by two semitones. Moving it back releases the bend.

**VG-MIDI.** Keep MIDI Out Channel on All and retain channels 1–6 with their controllers. Auto switches to per-string playback when it detects CC20–23 or keys 24–32 on these channels. It stays there until a reset or mode change. If a low keyboard note triggers that behavior, select Keyboard. To reproduce the original dry signal, choose Classic pickup, tone 10, output 1, palm 0, Articulation and Release As played. Retain the original track effects and output gain. See the [MIDI reference](../phase1/MIDI.md).

**Release and muting.** For a short stop, shorten the note to the stop point and select Choke before its onset. Restore As played before the next ordinary attack. Use [CC72 and note-off velocity](../phase4/README.md) for individual strings. Palm mute controls hand damping at the attack. A value of zero follows the MIDI performance. Dead produces a percussive left-hand mute.

**Articulation.** For keyboard legato or slides, slightly overlap consecutive single notes. The instrument also offers Tap, Harmonic and Pinch. As played follows the score. Press A to access track automation and choose a Virtual Guitar parameter. Panel controls update once per audio block. For precise note timing use the per-string MIDI controllers.

## Verify playback

The sample project `Virtual Guitar Keys.logicx` uses channel 1 at 112 BPM in 4/4. Its four phrases start at bars 1, 5, 9 and 13. Select a region and press P to edit pitch, duration or velocity. Copy the phrases to a single track to compare them through one patch.

Use 44.1 or 48 kHz. Stereo output duplicates the mono pickup signal. The test script checks string assignment and real-time allocations, then generates four MIDI phrases, four AU presets and a level-matched preview in a new SSD directory. The `--host` option adds auval, registered component state restoration, chord playback, fretboard state and panel loading. Logic project editing, a second physical Mac and hardware keyboard testing require separate checks.
