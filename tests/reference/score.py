import json
from pathlib import Path

f = json.loads((Path(__file__).resolve().parents[2] / "examples/scores/funk.json").read_text())
notes = []


def n(s, p, t, duration=0.4, v=0.78, m=0, x=0, a=0, b=0):
    notes.append((s, p, t, duration, v, int(m), int(x), a, b))


def end(name, mode="clean"):
    print(name, mode, len(notes))
    for row in notes:
        print(*row)
    notes.clear()


for i, s in enumerate([0, 1, 2, 3, 4, 5, 5, 5]):
    n(s, 0, i, 0.84, [0.55, 0.8, 0.7, 0.85, 0.68, 0.4, 0.7, 1][i])
end("01_Single")


def chord(shape, t, duration, v=0.8, x=False, up=False, spread=0.04):
    pairs = [(s, p) for s, p in enumerate(shape) if p is not None]
    for j, (s, p) in enumerate(pairs[::-1] if up else pairs):
        n(s, p, t + j * spread / (len(pairs) - 1), duration, v, x=x)


for i, c in enumerate(
    [[0, 2, 2, 0, 0, 0], [3, 2, 0, 0, 0, 3], [None, 3, 2, 0, 1, 0], [None, None, 0, 2, 3, 2]]
):
    chord(c, i * 2, 1.88)
end("02_Open")
for j, bar in enumerate(f["bars"]):
    for i, c in enumerate(bar["pattern"].replace(" ", "")):
        if c != "-":
            chord(
                bar["fretsLowToHigh"],
                4 * j + i / 4,
                f["gateMs"] / 600,
                0.9 if c.isupper() else 0.53 if c == "x" else 0.69,
                c == "x",
                i % 2,
                f["spreadMs"] / 600,
            )
end("03_Funk")
for i in range(16):
    n(0, [0, 0, 0, 3, 0, 0, 5, 3][i % 8], i * 0.5, 0.43, 0.88, m=i >= 8)
end("04_Palm", "crunch")
for i in range(4):
    for j, p in enumerate([5, 7, 8, 7]):
        n(2 + i % 2, p, i * 2 + j * 0.5, 0.5, 0.8, a=int(j != 0))
end("05_Legato")
for t in [0, 4]:
    n(4, 8, t, 1.9, b=1)
    n(3, 5, t + 2, 0.5)
    n(3, 9, t + 2.5, 0.8, a=2)
    n(3, 7, t + 3.3, 0.6, a=2)
end("06_BendSlide", "lead")
for i, p in enumerate([0, 0, 3, 5, 0, 0, 7, 5]):
    for s in range(3):
        n(s, p + (2 if s else 0), i + s * 0.012, 0.48 if p == 0 else 0.88, 0.89, p == 0)
end("07_Rock", "metal")
