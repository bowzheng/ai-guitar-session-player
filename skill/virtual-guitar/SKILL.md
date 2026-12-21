---
name: virtual-guitar
description: Generate physical-model electric guitar DI, string-channel MIDI and Logic Pro guitar parts from chords, rhythm or a score. Use for 虚拟吉他, funk 切音, palm mute, rock double tracking or an explicit $virtual-guitar request.
---

# Virtual Guitar

Use the installed skill folder as VG. In a shell use `VG="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar"`. Read `$VG/scripts/preferences.json` for defaults. User choices override the profile. The installed renderer runs without the source checkout. If engine is missing or incompatible, run bash install.sh in the source checkout on this Mac.

Write takes into a fresh folder in the requested project or workspace. Keep outputs out of the code repo. Example commands:

```bash
python3 "$VG/scripts/play.py" "Takes/Verse01" Em9 A13 --bpm 100 --style funk
python3 "$VG/scripts/play.py" "Takes/Rock01" C G Am F --bpm 135 --style rock
```

Rock repeats the progression twice, muted verse then open chorus. Use verse or chorus alone for one pass. One chord per 4/4 bar. A --pattern string supplies 16 slots per bar. D/d and U/u are down and up, capitals accent. M/m palm-mute the lowest sounding string. x is a left-hand dead stroke. Hyphens leave space for decay. Read scripts/FORMAT.md before authoring a custom JSON arrangement or single-string lead. Render custom scores with python3 "$VG/scripts/player.py" score.json NEW_DIRECTORY, retaining the score with the take. Never overwrite an existing take.

Check sample rate, length (one extra bar for decay), non-silence and distinct channels. Keep both mono WAVs, MIDI and JSON for edits. MIDI CC interpretation needs a compatible instrument. Use the rendered WAVs for the modeled sound.

For requested Logic work, inspect the actual project and unsaved changes. Use a separate project or an authorized target. Import Left.wav and Right.wav at the same bar on separate mono tracks for rock. Use one take for a single guitar. Disable input monitoring, apply the chosen patch on each channel, set pan from the profile, verify region starts and tempo and bounce 48 kHz 24-bit WAV. Copy audio into the saved project and keep score/MIDI alongside it. Verify the bounce, restore temporary preference changes and report missing patches or blocked UI. Only claim Logic processing after a real bounce. The CLI emits dry audio.

For MIDI exchange read scripts/MIDI.md. Default to CC mode, or add --keyswitch to player.py for switch notes. Keep channels 1–6 together. Validate and replay a single take with python3 "$VG/scripts/vg_midi.py" take.mid --render NEW_DIRECTORY. Use Replay.wav for Logic. This is an offline SMF 0 reader, not a live AU.

For graded palm mute, bendUp, bendRelease, prebendRelease or harmonic partials, use scripts/expression.json and consult FORMAT.md. Mid-depth palm or explicit partials require the VG-MIDI/1.1 offline reader. Keep binary palm and default harmonics for 1.0-only projects.
