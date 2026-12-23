"""Eight-bar musical checks for the existing GRM engine, standard tuning."""


def funk():
    # Shell voicings, high strings. D G B E = G D F# B, G C# F# B, etc.
    shapes = {
        "Em9": [None, 7, 5, 7, 7, 7],
        "A13": [None, None, 5, 6, 7, 7],
        "Dmaj7": [None, 5, 7, 6, 7, 5],
        "B7": [None, None, 7, 8, 7, 7],
    }
    parts = [
        ("Em9", "D-xu -U-x d-xu --xU", 71),
        ("A13", "-uDx x--U -uxu D-x-", 62),
        ("Dmaj7", "D--u xUx- --Du x--u", 89),
        ("B7", "x-Du -uxU D--- x-xu", 73),
        ("Em9", "D-xu --Dx -Uxu -uxU", 67),
        ("A13", "-uxU x-xu D--u x-D-", 64),
        ("Dmaj7", "D--- xU-u --Du xU--", 108),
        ("B7", "x-xu D-xU D--- ----", 135),
    ]
    return dict(
        bpm=100,
        seed=201,
        spreadMs=11,
        bars=[dict(chord=c, fretsLowToHigh=shapes[c], pattern=p, gateMs=g) for c, p, g in parts],
    )


def rock():
    shapes = {"E5": [0, 2, 2], "C5": [None, 3, 5, 5], "G5": [3, 5, 5], "D5": [None, 5, 7, 7]}
    bars = []
    for c, p, depth in [
        ("E5", "M-mm D-m- M-mM D---", 124),
        ("C5", "M-m- M-mm D--u M-m-", 112),
        ("G5", "D-m- M-m- D-mm M-m-", 105),
        (
            "D5",
            "M-mm M-mm M-m- D---",
            [127, 120, 119, 112, 105, 98, 92, 85, 72, 64, 44, 22, 0, 0, 0, 0],
        ),
        ("E5", "D--- --Du -uD- M-m-", 96),
        ("C5", "D--- D--u --Du D---", 90),
        ("G5", "D--u --D- M-m- D--u", 72),
        ("D5", "D--- M-mm D--- ----", 120),
    ]:
        f = shapes[c]
        bars.append(
            dict(chord=c, fretsLowToHigh=f + [None] * (6 - len(f)), pattern=p, palmDepth=depth)
        )
    return dict(bpm=135, seed=202, spreadMs=16, bars=bars)


def lead(chords, lines, bpm, seed):
    def note(token):
        s, p, t, n, k, *amt = token.split("/")
        return [int(s), int(p), int(t), int(n), k] + [float(a) if "." in a else int(a) for a in amt]

    return dict(
        bpm=bpm,
        seed=seed,
        bars=[
            dict(chord=c, pattern="-" * 16, notes=[note(t) for t in line.split()])
            for c, line in zip(chords.split(), lines)
        ],
    )


def blues():
    return lead(
        "A7 D7 A7 A7 D7 D7 E7 A7",
        [
            "3/5/2/1/pick 3/6/3/2/hammer 2/5/5/2/pick 1/5/7/1/pick 2/8/8/6/bendRelease/2",
            "2/8/0/2/pick 2/5/2/2/pull 3/7/5/2/pick 3/5/7/1/slide 4/7/8/2/pick 3/7/11/4/vibrato/0.24",
            "3/5/2/1/pick 3/6/3/2/hammer 2/5/5/2/pick 1/5/7/1/pick 1/8/8/3/bendUp/1 1/5/12/3/vibrato/0.19",
            "4/5/0/2/pick 4/7/2/3/slide 3/5/6/1/pick 3/6/7/2/hammer 2/5/7/2/pick 1/5/11/2/pick 2/5/11/2/pick",
            "3/7/0/5/prebendRelease/2 3/5/5/2/pull 4/7/8/2/pick 3/5/11/1/pick 3/7/12/3/hammer",
            "2/6/1/1/pick 2/7/2/3/slide 1/5/5/2/pick 2/8/7/2/pick 2/7/9/2/pull 3/7/12/3/vibrato/0.22",
            "2/8/0/6/bendRelease/2 1/7/0/6/pick 2/5/7/2/pick 3/7/10/1/pick 3/8/11/1/hammer 3/9/12/3/slide",
            "3/7/0/2/pick 3/5/2/1/pull 3/6/3/1/hammer 4/7/4/10/vibrato/0.25",
        ],
        100,
        203,
    )


def hard():
    return lead(
        "Em C D Em C D B7 Em",
        [
            "3/12/0/2/pick 3/14/2/2/hammer 2/12/4/2/pick 2/15/6/6/bendUp/2 1/12/12/3/pick",
            "1/15/0/2/pick 1/12/2/2/pull 2/15/4/2/pick 2/13/6/2/pull 3/12/8/5/pinch/3 3/14/14/2/pick",
            "2/15/0/6/prebendRelease/2 2/12/6/2/pull 3/14/8/2/pick 3/11/10/2/slide 4/12/12/3/vibrato/0.28",
            "1/12/0/1/pick 1/15/1/1/hammer 1/19/2/1/tap 1/15/3/1/pull 1/12/4/1/pull 1/15/5/1/hammer 1/19/6/1/tap 1/15/7/1/pull 1/12/8/7/vibrato/0.26",
            "2/13/0/3/pick 2/15/3/1/hammer 2/17/4/4/slide 1/15/8/2/pick 2/13/11/4/pinch/4",
            "3/14/0/2/pick 2/15/2/2/pick 1/14/4/2/pick 1/17/6/6/bendRelease/2 1/14/12/2/pick 2/15/14/2/pick",
            "3/11/0/2/pick 3/14/2/2/hammer 2/12/4/2/pick 2/16/6/2/slide 1/14/8/2/pick 1/17/10/2/hammer 1/19/12/3/tap",
            "2/15/0/5/bendUp/2 1/12/5/10/vibrato/0.33",
        ],
        132,
        204,
    )
