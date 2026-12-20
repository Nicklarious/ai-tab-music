#!/usr/bin/env python3
"""Write Jackpot.mid, the rare retro song for the terminal playlist.

A major, 116 BPM, about 66 seconds. The lead hook is the thing to
recognize. It opens and closes with that hook on organ, with no drums.
Cowbell marks the hook once the band is in.
"""

import struct
from pathlib import Path

PPQ = 480
BPM = 116
OUT = Path.home() / "Music/Logic/Jackpot.mid"

# A major. Lead hook: A A C# E, E D C# A.
HOOK = (
    (0.00, 69, 0.42, 104),
    (0.50, 69, 0.42, 96),
    (1.00, 73, 0.42, 108),
    (1.50, 76, 0.48, 112),
    (2.05, 76, 0.62, 110),
    (2.75, 74, 0.42, 100),
    (3.25, 73, 0.40, 98),
    (3.70, 69, 0.26, 94),
)
PHRASE_A = (
    (0.00, 73, 0.90, 96),
    (1.00, 71, 0.90, 94),
    (2.00, 69, 0.90, 98),
    (3.00, 68, 0.70, 90),
    (4.00, 69, 1.10, 100),
    (5.50, 71, 0.45, 92),
    (6.00, 73, 0.45, 96),
    (6.50, 76, 0.80, 104),
    (7.40, 73, 0.40, 90),
)
PHRASE_B = (
    (0.00, 76, 0.70, 100),
    (1.00, 73, 0.50, 94),
    (1.50, 74, 0.40, 92),
    (2.00, 73, 0.80, 98),
    (3.00, 71, 0.70, 90),
    (4.00, 69, 0.80, 96),
    (5.00, 68, 0.50, 88),
    (5.50, 69, 0.90, 100),
    (6.50, 73, 0.70, 102),
    (7.40, 69, 0.40, 90),
)
CHORDS = {
    "A": (57, 61, 64),
    "D": (50, 54, 57),
    "E": (52, 56, 59),
}
POWER = {
    "A": (45, 52),
    "D": (50, 57),
    "E": (40, 47),
}
BASS = {
    "A": (33, 40),
    "D": (26, 33),
    "E": (28, 35),
}
BARS = (
    ["A"] * 4
    + ["D"] * 2
    + ["A"] * 2
    + ["E"] * 2
    + ["A"] * 2
    + ["D"] * 2
    + ["E"] * 2
    + ["A"] * 2
    + ["A"] * 2
    + ["D"] * 2
    + ["A"] * 2
    + ["E"] * 2
    + ["A"] * 2
    + ["D", "E"]
    + ["A"] * 2
)
HOOK_BARS = {0, 1, 2, 3, 10, 11, 26, 27, 30, 31}
NAKED = {0, 1, 30, 31}
PHRASES = {
    4: PHRASE_A,
    6: PHRASE_B,
    8: PHRASE_A,
    12: PHRASE_B,
    14: PHRASE_A,
    16: PHRASE_B,
    18: PHRASE_A,
    20: PHRASE_B,
    22: PHRASE_A,
    24: PHRASE_B,
    28: PHRASE_A,
}


def varlen(value):
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def ticks(beats):
    return int(round(beats * PPQ))


def add(bucket, start_beat, dur_beats, pitch, vel):
    bucket.append((ticks(start_beat), ticks(dur_beats), pitch, vel))


def track(name, channel, notes, program=None):
    events = [(0, bytes([0xFF, 0x03, len(name)]) + name.encode("ascii"))]
    if program is not None:
        events.append((0, bytes([0xC0 | channel, program])))
    for start, dur, pitch, vel in notes:
        events.append((start, bytes([0x90 | channel, pitch, vel])))
        events.append((start + max(1, dur), bytes([0x80 | channel, pitch, 0])))
    rank = {0xF0: 0, 0xC0: 0, 0x80: 1, 0x90: 2}
    events.sort(key=lambda item: (item[0], rank[item[1][0] & 0xF0]))
    data = b""
    last = 0
    for tick, payload in events:
        data += varlen(tick - last) + payload
        last = tick
    data += varlen(0) + bytes([0xFF, 0x2F, 0x00])
    return b"MTrk" + struct.pack(">I", len(data)) + data


def tempo_track():
    tempo = int(round(60_000_000 / BPM))
    name = b"Jackpot"
    events = [
        bytes([0xFF, 0x03, len(name)]) + name,
        bytes([0xFF, 0x51, 0x03, (tempo >> 16) & 255, (tempo >> 8) & 255, tempo & 255]),
        bytes([0xFF, 0x58, 0x04, 4, 2, 24, 8]),
    ]
    data = b""
    for payload in events:
        data += varlen(0) + payload
    data += varlen(0) + bytes([0xFF, 0x2F, 0x00])
    return b"MTrk" + struct.pack(">I", len(data)) + data


def build():
    assert len(BARS) == 32, len(BARS)
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(BARS):
        start = bar * 4
        if bar in HOOK_BARS:
            for beat, pitch, dur, vel in HOOK:
                add(lead, start + beat, dur, pitch, vel)
                for tone in CHORDS[chord]:
                    add(organ, start + beat, 0.22, tone, 92 if bar in NAKED else 74)
            if bar not in NAKED:
                add(drums, start, 0.12, 56, 100)
                add(drums, start + 2, 0.12, 56, 92)
        elif bar in PHRASES:
            for beat, pitch, dur, vel in PHRASES[bar]:
                add(lead, start + beat, dur, pitch, vel)
        if bar in NAKED:
            continue
        if bar not in HOOK_BARS:
            for tone in CHORDS[chord]:
                add(organ, start, 1.8, tone, 58)
                add(organ, start + 2, 1.7, tone, 54)
        root, fifth = BASS[chord]
        for beat, pitch, vel in (
            (0.00, root, 104),
            (1.00, fifth, 90),
            (2.00, root, 100),
            (2.50, root + 12, 86),
            (3.00, fifth, 92),
        ):
            add(bass, start + beat, 0.42, pitch, vel)
        low, high = POWER[chord]
        for step in range(8):
            beat = step * 0.5
            vel = 102 if step % 2 == 0 else 84
            add(guitar, start + beat, 0.32, low, vel)
            add(guitar, start + beat, 0.32, high, vel - 6)
        add(drums, start, 0.18, 36, 112)
        add(drums, start + 2.0, 0.16, 36, 104)
        add(drums, start + 2.5, 0.12, 36, 88)
        add(drums, start + 1.0, 0.16, 38, 110)
        add(drums, start + 3.0, 0.16, 38, 108)
        if bar % 8 == 7:
            add(drums, start + 3.5, 0.08, 38, 90)
            add(drums, start + 3.75, 0.08, 38, 100)
        for step in range(8):
            beat = step * 0.5
            add(drums, start + beat, 0.08, 42, 70 if step % 2 == 0 else 46)
    tracks = [
        tempo_track(),
        track("Drums", 9, drums),
        track("Bass", 1, bass, 33),
        track("Rhythm Gtr", 2, guitar, 29),
        track("Lead", 3, lead, 30),
        track("Organ", 4, organ, 18),
    ]
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ)
    OUT.write_bytes(header + b"".join(tracks))
    print(f"wrote {OUT} bars {len(BARS)} bpm {BPM}")


if __name__ == "__main__":
    build()
