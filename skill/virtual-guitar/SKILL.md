---
name: virtual-guitar
description: Generate physical-model electric guitar DI, string-channel MIDI and Logic Pro guitar parts from chords, rhythm or a score. Use for electric guitar, funk chops, palm mute, rock double tracking or an explicit $virtual-guitar request.
---

# Virtual Guitar

Use the installed skill folder as VG. In a shell use `VG="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar"`. Read `$VG/scripts/preferences.json` for defaults. User choices override the profile. The installed renderer runs without the source checkout. If engine is missing or incompatible, run bash install.sh in the source checkout on this Mac.

If a local file named takes-root.txt exists in VG, read the absolute path from it. On that Mac, use a fresh subfolder there for every take, custom score, temporary render, MIDI file and bounce unless the user requests a different location. Set TMPDIR to the same media root. If that drive is disconnected, ask for reconnection. On other Macs use a fresh folder in the requested project or workspace. Keep outputs out of the code repo. Example commands:

```bash
TAKES="Takes"
if test -f "$VG/takes-root.txt"; then
  TAKES="$(cat "$VG/takes-root.txt")"
  test -d "$TAKES" || exit 1
  export TMPDIR="$TAKES"
fi
python3 "$VG/scripts/play.py" "$TAKES/Verse01" Em9 A13 --bpm 100 --style funk --feel funk
python3 "$VG/scripts/play.py" "$TAKES/Rock01" C G Am F --bpm 135 --style rock --feel rock
```

Rock repeats the progression twice, muted verse then open chorus. Use verse or chorus alone for one pass. One chord per 4/4 bar. A --pattern string supplies 16 slots per bar. D/d and U/u are down and up, capitals accent. M/m palm-mute the lowest sounding string. x is a left-hand dead stroke. Hyphens leave space for decay. Read scripts/FORMAT.md before authoring a custom JSON arrangement or single-string lead. Render custom scores with python3 "$VG/scripts/player.py" score.json NEW_DIRECTORY, retaining the score with the take. Never overwrite an existing take.

Check sample rate, length (one extra bar for decay), non-silence and distinct channels. Keep both mono WAVs, MIDI and JSON for edits. MIDI CC interpretation needs a compatible instrument. Use the rendered WAVs for the modeled sound.

For requested Logic work, inspect the actual project and unsaved changes. Use a separate project or an authorized target. Import Left.wav and Right.wav at the same bar on separate mono tracks for rock. Use one take for a single guitar. Disable input monitoring, apply the chosen patch on each channel, set pan from the profile, verify region starts and tempo and bounce 48 kHz 24-bit WAV. Copy audio into the saved project and keep score/MIDI alongside it. Verify the bounce, restore temporary preference changes and report missing patches or blocked UI. Only claim Logic processing after a real bounce. The CLI emits dry audio.

For MIDI exchange read scripts/MIDI.md. Default to CC mode, or add --keyswitch to player.py for switch notes. Keep channels 1–6 together. Validate and replay a single take with python3 "$VG/scripts/vg_midi.py" take.mid --render NEW_DIRECTORY. Use Replay.wav for Logic. This command runs the offline SMF 0 reader. For real-time playback, use the AU.

For graded palm mute, bendUp, bendRelease, prebendRelease or harmonic partials, use scripts/expression.json and consult FORMAT.md. Mid-depth palm or explicit partials require the VG-MIDI/1.1 offline reader. Keep binary palm and default harmonics for 1.0-only projects.

For new takes, --style funk uses the preferred C performance (compact, position 7, humanize 1) with Brit and Clean in Logic. Use --feel legacy for the old A take. New --style rock, verse and chorus takes default to the preferred Rock B feel. Use US Metal on both sides and consult rock_b.json for the graded palm mutes. For new blues solos apply bluesDefaults from preferences.json to the custom score unless overridden. Use blues_b.json as a phrasing reference and Left.wav alone through Warm British Combo. To replay either Phase 3 B example, render its JSON directly with player.py. Preserve saved scores for exact recreations. For hard rock leads use feel "hard" and the user's preferred hard_b.json as a phrasing reference. Keep the lead single, with rests, low-string answers and unison bends where appropriate. No extra transient shaping. To reproduce B exactly, render hard_b.json and replay Left.mid via vg_midi.py. Read scripts/FORMAT.md for --position, --voicing, --humanize, --timing-ms, A/a and !.

Phase 4 supports the Virtual Guitar AU instrument on Mac. Keep one instance and one multi-channel MIDI region per guitar. Preserve original MIDI channels 1–6 and all CC messages. Only add chokeSteps at specifically requested stops. Entries count sixteenths from 0 to 15 within each bar. Set the actual gate to the desired stop time. Keep ringing chords, palm mute and dead strokes independent. For these stops use the AU or python3 "$VG/scripts/render_midi.py" Left.mid NEW.wav. The legacy offline player does not model this release. To change one string note run scripts/edit_midi.py INPUT.mid --note N --choke on --out NEW.mid or --choke off. For the Summer selections prefer British Invasion, Punchy Bottom and SoCal. Keep all media on SSD.

Phase 5 AU 0.5.2 supports ordinary MIDI and VG performances in one instrument. Select AU Instruments > Bowen Zheng > Virtual Guitar > Mono for a dry instrument. To use a Logic user patch, choose Library > User Patches > Virtual Guitar and use New Track with Patch or Replace Patch on the target. Clean and Funk use Brit and Clean, British uses British Invasion, Hard Rock uses US Metal. Patches include Logic FX. The AU's own four voicings supply dry guitar only. For a saved VG score use VG-MIDI or Auto, MIDI Out Channel All, Classic pickup, palm 0, tone 10, output 1, As played for articulation and release to preserve the original dry signal. For a plain piano roll or controller use Keyboard (MIDI 40–83, six strings, CC64, CC1, two semitones up). Auto detects VG CC20–23 or switch notes 24–32 on channels 1–6. Leave release As played unless specifically asked. For isolated stops prefer MIDI choke events. Never assume Logic FX are available from the standalone script.
