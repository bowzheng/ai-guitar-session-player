"""List or change one VG-MIDI note without losing per-string articulation data."""

import argparse
from pathlib import Path
import struct
from check import decode, messages
from vg_midi import OPEN, vlq


def edit(data, index, pitch=None, velocity=None, length=None, choke=None):
    info = decode(data)
    if not 1 <= index <= len(info["notes"]):
        raise ValueError("note number outside take")
    note = info["notes"][index - 1]
    channel = note["channel"] - 1
    old = OPEN[channel] + note["fret"]
    if pitch is None:
        pitch = old
    if not OPEN[channel] <= pitch <= OPEN[channel] + 19:
        raise ValueError("outside fret range on this string")
    if velocity is None:
        velocity = note["velocity"]
    if not 1 <= velocity <= 127:
        raise ValueError("velocity must be 1–127")
    new_end = note["end"]
    if length is not None:
        if note["curve"] or length < 1:
            raise ValueError("use the score to retime bends, or supply a positive tick length")
        new_end = note["start"] + length
        if new_end > info["bars"] * 4 * info["ppq"]:
            raise ValueError("note crosses end of take")
    stream = messages(data)
    next(stream)
    output = []
    cc = None
    for t, status, key, value in stream:
        if status == 255:
            msg = bytes([255, key]) + vlq(len(value)) + value
        else:
            if status == 176 + channel and key == 72:
                cc = value
            if status & 15 == channel and key == old:
                if status >> 4 == 9 and value and t == note["start"]:
                    key, value = pitch, velocity
                    if choke is not None:
                        output.append((t, bytes([176 + channel, 72, 0 if choke else 64])))
                elif (status >> 4 == 8 or (status >> 4 == 9 and not value)) and t == note["end"]:
                    key, t = pitch, new_end
                    if choke is not None:
                        status, value = 128 + channel, 120 if choke else 0
            msg = bytes([status, key, value])
        output.append((t, msg))
        if (
            choke is not None
            and status == 144 + channel
            and key == pitch
            and value
            and t == note["start"]
        ):
            output.append((t, bytes([176 + channel, 72, 64 if cc is None else cc])))
    buf = bytearray()
    prev = 0
    for t, msg in sorted(output, key=lambda pair: pair[0]):
        buf.extend(vlq(t - prev) + msg)
        prev = t
    result = data[:18] + struct.pack(">I", len(buf)) + buf
    decoded = decode(result)
    if len(decoded["notes"]) != len(info["notes"]):
        raise ValueError("note count changed")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--note", type=int, help="1-based index from the list")
    parser.add_argument("--pitch", type=int, help="absolute MIDI key, same string")
    parser.add_argument("--velocity", type=int)
    parser.add_argument("--length", type=int, help="duration in ticks")
    parser.add_argument("--choke", choices=["on", "off"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    raw = args.source.read_bytes()
    if (
        args.note is None
        and args.out is None
        and args.velocity is args.pitch is args.length is args.choke is None
    ):
        doc = decode(raw)
        print("index bar beat string key velocity ticks articulation choke")
        for i, n in enumerate(doc["notes"], 1):
            bar, beat = divmod(n["start"] / doc["ppq"], 4)
            print(
                i,
                int(bar) + 1,
                round(beat + 1, 3),
                7 - n["channel"],
                OPEN[n["channel"] - 1] + n["fret"],
                n["velocity"],
                n["end"] - n["start"],
                n["kind"],
                n.get("choke", False),
            )
    elif (
        args.note is not None
        and args.out
        and any(x is not None for x in (args.pitch, args.velocity, args.length, args.choke))
    ):
        changed = edit(
            raw,
            args.note,
            args.pitch,
            args.velocity,
            args.length,
            None if args.choke is None else args.choke == "on",
        )
        with args.out.open("xb") as file:
            file.write(changed)
    else:
        parser.error(
            "provide --note, --out and at least one new value, or list notes with source only"
        )
