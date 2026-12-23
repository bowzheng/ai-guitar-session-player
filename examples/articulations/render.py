"""Run with a new output directory on the media drive."""

import json
import sys
import wave
from pathlib import Path

from scores import blues, funk, hard, rock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/cli"))
import player
import vg_midi


def pcm(path, bpm, channels=1):
    with wave.open(str(path)) as w:
        assert (w.getnchannels(), w.getframerate(), w.getsampwidth()) == (channels, 48000, 3)
        bar = round(48000 * 240 / bpm)
        assert abs(w.getnframes() - round(48000 * 2160 / bpm)) <= 1
        data = w.readframes(w.getnframes())
        size = bar * channels * 3
        assert all(any(data[i * size : (i + 1) * size]) for i in range(8))
        return data


def run(root):
    root.mkdir()
    for name, build in [("Funk", funk), ("Rock", rock), ("Blues", blues), ("Hard", hard)]:
        doc = build()
        assert len(doc["bars"]) == 8
        dest = root / name
        dest.mkdir()
        src = dest / "score.json"
        src.write_text(json.dumps(doc, indent=2))
        player.main(src, dest)
        stereo = pcm(dest / "Stereo_DI.wav", doc["bpm"], 2)
        tracks = []
        for i, side in enumerate(["Left", "Right"]):
            raw = pcm(dest / (side + ".wav"), doc["bpm"])
            tracks.append(raw)
            for k in range(3):
                assert stereo[3 * i + k :: 6] == raw[k::3]
            take = vg_midi.decode((dest / (side + ".mid")).read_bytes())
            seed = doc["seed"] + 719 * i
            events = player.arrange(doc, seed)[1]
            assert len(events) == len(take["notes"]) and take["bars"] == 8
            ks = dest / (side + "_KS.mid")
            vg_midi.midi(ks, doc["bpm"], events, 8, seed, True)
            assert take == vg_midi.decode(ks.read_bytes())
            if i == 0:
                vg_midi.render(take, dest / "MidiReplay")
                pcm(dest / "MidiReplay" / "Replay.wav", take["bpm"])
        assert tracks[0] != tracks[1]
        print(name, "PASS", len(events), take["version"], flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
