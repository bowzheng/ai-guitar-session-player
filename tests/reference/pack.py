import wave
from pathlib import Path

import numpy as np


def save(path, x):
    assert np.isfinite(x).all() and abs(x).max() < 1
    with wave.open(str(path) + ".wav", "wb") as w:
        w.setparams((x.shape[1], 3, 48000, 0, "NONE", "NONE"))
        w.writeframes(np.rint(x * 8388607).astype("<i4").view("u1").reshape(-1, 4)[:, :3].tobytes())


alltracks = []
for p in sorted(Path("raw").glob("[0-9]*.di")):

    def get(ext):
        z = np.fromfile(p.with_suffix("." + ext))
        assert len(z) == 345599
        z[-960:] *= np.linspace(1, 0, 960)
        return np.pad(z, (0, 1))

    tracks = [get("di")[:, None], get("amp")[:, None], np.column_stack((get("L"), get("R")))]

    def rms(x):
        return np.sqrt(np.mean(x[:230400] ** 2))

    goal = min([0.075] + [0.76 * rms(x) / abs(x).max() for x in tracks])
    for i, (x, label) in enumerate(zip(tracks, ["DI", "Amp", "Room"])):
        x *= goal / rms(x)
        save("Audio/" + p.stem + "_" + label, x)
        print(p.stem, label, round(20 * np.log10(abs(x).max()), 2), round(20 * np.log10(rms(x)), 2))
    alltracks.append(tracks)
for i, label in enumerate(["DI", "Amp", "Room"]):
    save("Audio/All_" + label, np.concatenate([a[i] for a in alltracks]))
save("Audio/Funk_ABC", np.concatenate([np.broadcast_to(x, (len(x), 2)) for x in alltracks[2]]))
