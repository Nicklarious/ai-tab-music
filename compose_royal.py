#!/usr/bin/env python3
"""Write Royal.mid, the one-in-a-hundred song.

B major, 118 BPM, about 1:54. A long fanfare opens and closes it with
the band silent. Verses stay lean, choruses open up, and the bridge
drops to organ and bass before the last chorus.
"""

import struct
from pathlib import Path

PPQ = 480
BPM = 118
OUT = Path.home() / "Music/Logic/Royal.mid"

# Two bars. B, D#, F#, then a long high B.
FANFARE = (
    (0.00, 71, 1.35, 102),
    (1.45, 75, 1.25, 106),
    (2.85, 78, 0.95, 110),
    (4.00, 83, 2.50, 114),
    (6.70, 78, 0.45, 98),
    (7.25, 75, 0.45, 94),
)
# Two bars, the chorus people can sing.
HOOK = (
    (0.00, 78, 0.42, 112),
    (0.50, 78, 0.38, 104),
    (1.00, 75, 0.42, 108),
    (1.50, 71, 0.42, 100),
    (2.00, 75, 0.38, 106),
    (2.50, 78, 0.38, 110),
    (3.00, 83, 0.85, 116),
    (4.00, 82, 0.38, 102),
    (4.50, 78, 0.38, 106),
    (5.00, 75, 0.48, 110),
    (5.50, 71, 0.38, 98),
    (6.00, 78, 0.70, 114),
    (6.80, 75, 0.45, 102),
    (7.35, 71, 0.45, 106),
)
# Two bars, lower and quieter.
VERSE = (
    (0.00, 75, 0.70, 92),
    (0.80, 73, 0.45, 86),
    (1.40, 71, 0.80, 90),
    (2.40, 66, 0.55, 84),
    (3.10, 71, 0.55, 88),
    (4.00, 73, 0.55, 92),
    (4.70, 75, 0.50, 94),
    (5.40, 78, 0.75, 100),
    (6.30, 75, 0.40, 90),
    (6.90, 71, 0.90, 96),
)
# Eight bars, the slow middle.
BRIDGE = (
    (0.00, 71, 3.2, 86),
    (4.00, 75, 3.2, 90),
    (8.00, 78, 3.4, 96),
    (12.00, 80, 1.8, 100),
    (14.20, 78, 1.4, 102),
    (16.00, 75, 3.2, 94),
    (20.00, 71, 1.8, 98),
    (22.20, 78, 0.9, 106),
    (24.00, 83, 3.4, 112),
    (28.00, 80, 1.2, 104),
    (30.00, 78, 1.6, 100),
)
CHORDS = {
    "B": (59, 63, 66),
    "F#": (54, 58, 61),
    "G#m": (56, 59, 63),
    "E": (52, 56, 59),
    "C#m": (49, 52, 56),
}
POWER = {
    "B": (47, 54),
    "F#": (42, 49),
    "G#m": (44, 51),
    "E": (40, 47),
    "C#m": (49, 56),
}
BASS = {
    "B": 35,
    "F#": 30,
    "G#m": 32,
    "E": 28,
    "C#m": 37,
}
# 56 bars: fanfare, verse, chorus, verse, chorus, bridge, chorus, fanfare.
BARS = (
    ["B"] * 4
    + ["B", "B", "F#", "F#", "G#m", "G#m", "E", "E"]
    + ["E", "E", "B", "B", "F#", "F#", "B", "B"]
    + ["B", "B", "F#", "F#", "G#m", "G#m", "E", "E"]
    + ["E", "E", "B", "B", "F#", "F#", "B", "B"]
    + ["C#m", "C#m", "G#m", "G#m", "F#", "F#", "E", "B"]
    + ["E", "E", "B", "B", "F#", "F#", "B", "B"]
    + ["B"] * 4
)
NAKED = set(range(4)) | set(range(52, 56))
FANFARE_AT = {0, 2, 52, 54}
VERSE_AT = {4, 6, 8, 10, 20, 22, 24, 26}
CHORUS_AT = {12, 14, 16, 18, 28, 30, 32, 34, 44, 46, 48, 50}
FINAL = {44, 46, 48, 50}
BRIDGE_AT = 36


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
    bucket.append((ticks(start_beat), ticks(max(0.05, dur_beats)), max(0, min(127, pitch)), max(1, min(127, vel))))


def third_below(pitch):
    # Stay inside B major: B C# D# E F# G# A#.
    scale = [59, 61, 63, 64, 66, 68, 70, 71, 73, 75, 76, 78, 80, 82, 83, 85]
    if pitch not in scale:
        return pitch - 4
    return scale[scale.index(pitch) - 2]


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
        data += varlen(max(0, tick - last)) + payload
        last = tick
    data += varlen(0) + bytes([0xFF, 0x2F, 0x00])
    return b"MTrk" + struct.pack(">I", len(data)) + data


def tempo_track():
    tempo = int(round(60_000_000 / BPM))
    name = b"Royal"
    events = [
        bytes([0xFF, 0x03, len(name)]) + name,
        bytes([0xFF, 0x51, 0x03, (tempo >> 16) & 255, (tempo >> 8) & 255, tempo & 255]),
        bytes([0xFF, 0x58, 0x04, 4, 2, 24, 8]),
    ]
    data = b"".join(varlen(0) + payload for payload in events)
    data += varlen(0) + bytes([0xFF, 0x2F, 0x00])
    return b"MTrk" + struct.pack(">I", len(data)) + data


def build():
    assert len(BARS) == 56, len(BARS)
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(BARS):
        start = bar * 4
        chorus = bar in CHORUS_AT
        final = bar in FINAL
        verse = bar in VERSE_AT
        bridge = BRIDGE_AT <= bar < BRIDGE_AT + 8
        if bar in FANFARE_AT:
            for beat, pitch, dur, vel in FANFARE:
                add(lead, start + beat, dur, pitch, vel)
                for tone in CHORDS["B"]:
                    add(organ, start + beat, min(dur, 1.1), tone, 64)
        elif verse and bar % 2 == 0:
            for beat, pitch, dur, vel in VERSE:
                add(lead, start + beat, dur, pitch, vel)
        elif chorus and bar % 2 == 0:
            for beat, pitch, dur, vel in HOOK:
                add(lead, start + beat, dur, pitch, vel + (6 if final else 0))
                if final:
                    add(lead, start + beat, dur, third_below(pitch), vel - 16)
        elif bar == BRIDGE_AT:
            for beat, pitch, dur, vel in BRIDGE:
                add(lead, start + beat, dur, pitch, vel)
        if bar in NAKED:
            continue
        if bridge:
            for tone in CHORDS[chord]:
                add(organ, start, 3.6, tone, 74)
            add(bass, start, 3.4, BASS[chord], 96)
            add(drums, start, 0.2, 36, 90)
            add(drums, start + 2.0, 0.08, 42, 36)
            if bar >= 42:
                for step in range(8):
                    add(drums, start + step * 0.5, 0.08, 38, 70 + step * 5)
            continue
        organ_vel = 66 if chorus else 46
        for tone in CHORDS[chord]:
            add(organ, start, 1.85, tone, organ_vel)
            add(organ, start + 2, 1.75, tone, organ_vel - 4)
        root = BASS[chord]
        if chorus:
            add(bass, start, 0.4, root, 112)
            add(bass, start + 1.0, 0.35, root + 7, 96)
            add(bass, start + 2.0, 0.35, root, 108)
            add(bass, start + 2.5, 0.3, root + 12, 90)
            add(bass, start + 3.0, 0.35, root + 7, 100)
        else:
            add(bass, start, 1.6, root, 100)
            add(bass, start + 2.0, 1.5, root, 96)
        low, high = POWER[chord]
        steps = 8 if chorus else 4
        for step in range(steps):
            beat = step * (0.5 if chorus else 1.0)
            vel = (104 if step % 2 == 0 else 86) if chorus else 82
            add(guitar, start + beat, 0.28 if chorus else 0.7, low, vel)
            add(guitar, start + beat, 0.28 if chorus else 0.7, high, vel - 8)
        add(drums, start, 0.16, 36, 116 if chorus else 100)
        add(drums, start + 2.0, 0.14, 36, 108 if chorus else 92)
        if chorus:
            add(drums, start + 2.5, 0.1, 36, 84)
        add(drums, start + 1.0, 0.14, 38, 114 if chorus else 96)
        add(drums, start + 3.0, 0.14, 38, 112 if chorus else 94)
        hat = 64 if chorus else 38
        for step in range(8 if chorus else 4):
            beat = step * (0.5 if chorus else 1.0)
            add(drums, start + beat, 0.05, 42, hat if step % 2 == 0 else hat - 16)
        if chorus and bar % 8 == 4:
            add(drums, start + 3.5, 0.08, 38, 80)
            add(drums, start + 3.75, 0.08, 47, 90)
    tracks = [
        tempo_track(),
        track("Drums", 9, drums),
        track("Bass", 1, bass, 33),
        track("Guitar", 2, guitar, 29),
        track("Lead", 3, lead, 30),
        track("Organ", 4, organ, 18),
    ]
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ)
    OUT.write_bytes(header + b"".join(tracks))
    print(f"wrote {OUT} bars {len(BARS)} bpm {BPM}")


if __name__ == "__main__":
    build()
