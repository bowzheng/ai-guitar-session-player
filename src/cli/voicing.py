"""Small, closed-position guitar shapes and phrase-wide hand movement."""

import re
from functools import lru_cache
from itertools import product

from vg_midi import OPEN

# Third, seventh and extensions are mandatory. A fifth is optional for 7/9/13.
TONES = {
    "": (0, 4, 7),
    "m": (0, 3, 7),
    "5": (0, 7),
    "sus4": (0, 5, 7),
    "7": (0, 4, 10),
    "m7": (0, 3, 10),
    "maj7": (0, 4, 11),
    "9": (0, 2, 4, 10),
    "m9": (0, 2, 3, 10),
    "13": (0, 2, 4, 9, 10),
}
MODES = ("legacy", "compact", "full")


def parse(chord):
    m = re.fullmatch(r"([A-G])([#b]?)(.*)", chord)
    if not m or m[3] not in TONES:
        raise ValueError("unsupported chord " + chord)
    return ("C D EF G A B".index(m[1]) + {"": 0, "b": -1, "#": 1}[m[2]]) % 12, m[3]


def anchor(shape):
    return min((x for x in shape if x), default=0)


def fingers(frets):
    # A partial barre may extend over higher frets, never across a lower fret.
    count = 0
    held = set()
    for n in frets:
        held = {f for f in held if f <= n}
        if n and n not in held:
            count += 1
            held.add(n)
    return count


@lru_cache(maxsize=512)
def shapes(chord, mode, root_bass):
    root, quality = parse(chord)
    need = set(TONES[quality])
    allowed = need | {7}
    # The upper four strings can imply the root of a 13 over a separate bass.
    if mode == "compact" and quality == "13" and not root_bass:
        need.remove(0)
    result = {}
    for first in range(4):
        if (mode == "full" or root_bass) and first > 1:
            continue
        for last in range(first + 2, 6):
            count = last - first + 1
            if count < len(need) or (mode == "compact" and count > max(4, len(need))):
                continue
            if quality == "5" and count > 3:
                continue
            if mode == "full" and count < 4 and quality != "5":
                continue
            for low in range(17):
                choices = []
                for s in range(first, last + 1):
                    tones = (
                        {0}
                        if s == first and (mode == "full" or root_bass or quality == "5")
                        else allowed
                    )
                    choices.append(
                        [n for n in range(low, low + 4) if (OPEN[s] + n - root) % 12 in tones]
                    )
                for frets in product(*choices):
                    if min(frets) != low or fingers(frets) > 4:
                        continue
                    pitch = [o + x for o, x in zip(OPEN[first:], frets)]
                    if not need.issubset({(p - root) % 12 for p in pitch}):
                        continue
                    if quality == "5" and pitch[1] - pitch[0] != 7:
                        continue
                    shape = (None,) * first + frets + (None,) * (5 - last)
                    span = max(frets) - min(frets)
                    penalty = 0.32 * span + 0.22 * fingers(frets)
                    if mode == "compact":
                        penalty += 1.4 * (5 - last) + 0.55 * (count - len(need)) + 0.85 * (low == 0)
                    else:
                        penalty += 0.55 * (6 - count) + 0.65 * first
                    result[shape] = penalty
    return result


def movement(a, b):
    common = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    return (
        1.25 * abs(anchor(a) - anchor(b))
        + 0.18 * sum(abs(x - y) for x, y in common)
        + 0.35 * sum((x is None) != (y is None) for x, y in zip(a, b))
        - 0.45 * sum(x == y for x, y in common)
    )


def choose(bars, mode, position, legacy_options):
    layers = []
    for bar in bars:
        has_palm = any(ch in bar["pattern"] for ch in "Mm")
        if "fretsLowToHigh" in bar:
            candidates = {tuple(legacy_options(bar)[0]): 0.0}
        else:
            candidates = shapes(bar["chord"], mode, has_palm)
            if not candidates:
                raise ValueError("no playable shape for " + bar["chord"])

        def cost(f):
            return candidates[f] + (
                0.38 * abs(anchor(f) - position)
                if position is not None
                else 0.13 * abs(anchor(f) - (7 if mode == "compact" else 2))
            )

        # Keep a bounded number of shapes per bar for long repeated scores.
        layer = {}
        for f in sorted(candidates, key=cost)[:24]:
            if not layers:
                layer[f] = (cost(f), None)
            else:
                price, prev = min(
                    ((c + movement(p, f), p) for p, (c, _) in layers[-1].items()),
                    key=lambda pair: pair[0],
                )
                layer[f] = (price + cost(f), prev)
        layers.append(layer)
    best = min(layer, key=lambda f: layer[f][0])
    path = []
    for layer in reversed(layers):
        path.append(list(best))
        best = layer[best][1]
    return path[::-1]
