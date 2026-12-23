# Four articulation studies

Build the engine from the repository root. Use Python 3.9 or later with assertions enabled. Choose a new output directory on the media drive.

```bash
export TMPDIR="/Volumes/Your SSD/Virtual Guitar/Takes"
bash scripts/build-tools.sh
python3 -B examples/articulations/render.py "$TMPDIR/Articulations01"
```

Each study contains eight bars and one bar of decay. Each guitar has its own six-channel MIDI file. The script saves the score, string events, dry audio, controller and keyswitch MIDI, and an offline replay of the left part. It checks stereo interleaving, signal in every bar and equivalent decoding. Replay length uses the MIDI tempo in integer microseconds per quarter note.

| Study | BPM | Logic setup | Listen for |
| --- | ---: | --- | --- |
| Funk | 100 | Left through Brit and Clean | Compare bars 1 and 5 for dead strokes and short stops |
| Rock | 135 | Two US Metal tracks, pan −64 and +63 | Palm pressure eases in bar 4 before the open strum in bar 5. Check the mono sum. |
| Blues | 100 | Left through Warm British Combo | Prebend release in bar 5 and an independent B-string bend in bar 7 |
| Hard | 132 | Left through US Metal | Pinch harmonics in bars 2 and 5, tapping in bar 4 and the ending in bar 8 |

For a Logic comparison, align the tracks at bar 1 and turn off input monitoring. Bounce through the start of bar 10 as stereo 48 kHz, 24-bit WAV with normalization off. The script generates the sources and leaves the Logic session under manual control.
