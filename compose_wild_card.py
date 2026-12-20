#!/usr/bin/env python3
"""Write Wild Card.mid, the second rare song.

D minor, 92 BPM, about 63 seconds. It opens and closes on a descending
guitar riff, D C Bb A, with the band out. No cowbell, so it does not
sound like Jackpot.
"""

import struct
from pathlib import Path

PPQ = 480
BPM = 92
OUT = Path.home() / "Music/Logic/Wild Card.mid"

# One bar. D4 C4 Bb3 A3, then the top three notes again.
RIFF = (
    (0.00, 62, 0.42, 108),
    (0.50, 60, 0.42, 100),
    (1.00, 58, 0.55, 104),
    (1.70, 57, 0.70, 96),
    (2.50, 62, 0.40, 104),
    (3.00, 60, 0.40, 98),
    (3.50, 58, 0.40, 100),
)
ANSWER = (
    (0.00, 65, 0.80, 92),
    (1.00, 67, 0.50, 90),
    (1.50, 69, 0.70, 96),
    (2.50, 70, 0.80, 98),
    (3.50, 69, 0.40, 90),
    (4.00, 67, 0.80, 94),
    (5.00, 65, 0.70, 90),
    (6.00, 62, 1.20, 96),
    (7.40, 58, 0.40, 88),
)
CHORDS = {
    "Dm": (50, 53, 57),
    "Bb": (46, 50, 53),
    "C": (48, 52, 55),
}
POWER = {
    "Dm": (50, 57),
    "Bb": (46, 53),
    "C": (48, 55),
}
BASS = {
    "Dm": 38,
    "Bb": 34,
    "C": 36,
}
BARS = (
    ["Dm"] * 6
    + ["Bb"] * 4
    + ["C"] * 2
    + ["Dm"] * 2
    + ["Dm"] * 4
    + ["Bb"] * 2
    + ["C"] * 2
    + ["Dm"] * 2
)
RIFF_BARS = {0, 1, 2, 3, 12, 13, 22, 23}
NAKED = {0, 1, 22, 23}
ANSWER_BARS = {6, 10, 14, 18}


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
    bucket.append((ticks(start_beat), ticks(max(0.05, dur_beats)), pitch, vel))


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
    name = b"Wild Card"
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
    assert len(BARS) == 24, len(BARS)
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(BARS):
        start = bar * 4
        if bar in RIFF_BARS:
            for beat, pitch, dur, vel in RIFF:
                add(guitar, start + beat, dur, pitch, vel)
                if bar not in NAKED:
                    add(lead, start + beat, dur, pitch + 12, vel - 4)
        elif bar in ANSWER_BARS:
            for beat, pitch, dur, vel in ANSWER:
                add(lead, start + beat, dur, pitch, vel)
        if bar in NAKED:
            continue
        for tone in CHORDS[chord]:
            add(organ, start, 1.9, tone, 52)
            add(organ, start + 2, 1.8, tone, 48)
        if bar not in RIFF_BARS:
            low, high = POWER[chord]
            for step in range(8):
                beat = step * 0.5
                vel = 96 if step % 2 == 0 else 78
                add(guitar, start + beat, 0.28, low, vel)
                add(guitar, start + beat, 0.28, high, vel - 8)
        root = BASS[chord]
        add(bass, start, 0.9, root, 108)
        add(bass, start + 1.5, 0.4, root + 7, 90)
        add(bass, start + 2.0, 0.9, root, 104)
        add(bass, start + 3.5, 0.35, root - 2 if chord != "Dm" else root + 5, 86)
        add(drums, start, 0.2, 36, 116)
        add(drums, start + 0.5, 0.12, 36, 80)
        add(drums, start + 2.0, 0.22, 38, 114)
        add(drums, start + 3.5, 0.16, 45, 96)
        for step in range(4):
            add(drums, start + step, 0.06, 42, 40)
    tracks = [
        tempo_track(),
        track("Drums", 9, drums),
        track("Bass", 1, bass, 33),
        track("Guitar", 2, guitar, 30),
        track("Lead", 3, lead, 30),
        track("Organ", 4, organ, 18),
    ]
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ)
    OUT.write_bytes(header + b"".join(tracks))
    print(f"wrote {OUT} bars {len(BARS)} bpm {BPM}")


if __name__ == "__main__":
    build()
