#!/usr/bin/env python3
"""Retro arrangement of Hark the Herald Angels Sing.

The melody is the public-domain Mendelssohn tune as set by
William H. Cummings (1857), in F major. The band around it is
the same retro rig as the other terminal songs.
"""

import struct
from pathlib import Path

PPQ = 480
BPM = 108
OUT = Path.home() / "Music/Logic/Hark the Herald Angels Sing.mid"

# Beats are quarter notes. MIDI pitches are in F major.
PHRASE_A = (
    (0.0, 60, 1.0, 104),
    (1.0, 65, 1.0, 100),
    (2.0, 65, 1.5, 108),
    (3.5, 64, 0.5, 96),
    (4.0, 65, 1.0, 102),
    (5.0, 69, 1.0, 106),
    (6.0, 69, 1.0, 100),
    (7.0, 67, 1.0, 96),
    (8.0, 72, 1.0, 108),
    (9.0, 72, 1.0, 104),
    (10.0, 72, 1.5, 110),
    (11.5, 71, 0.5, 98),
    (12.0, 69, 1.0, 102),
    (13.0, 67, 1.0, 96),
    (14.0, 69, 2.0, 108),
)
PHRASE_B = (
    (0.0, 60, 1.0, 102),
    (1.0, 65, 1.0, 98),
    (2.0, 65, 1.5, 106),
    (3.5, 64, 0.5, 94),
    (4.0, 65, 1.0, 100),
    (5.0, 69, 1.0, 104),
    (6.0, 69, 1.0, 98),
    (7.0, 67, 1.0, 94),
    (8.0, 72, 1.0, 108),
    (9.0, 67, 1.0, 100),
    (10.0, 67, 1.5, 106),
    (11.5, 64, 0.5, 94),
    (12.0, 64, 1.0, 100),
    (13.0, 62, 1.0, 96),
    (14.0, 60, 2.0, 104),
)
PHRASE_C = (
    (0.0, 72, 1.0, 110),
    (1.0, 72, 1.0, 104),
    (2.0, 72, 1.0, 108),
    (3.0, 65, 1.0, 100),
    (4.0, 71, 1.0, 106),
    (5.0, 69, 1.0, 100),
    (6.0, 69, 1.0, 104),
    (7.0, 67, 1.0, 98),
    (8.0, 72, 1.0, 112),
    (9.0, 72, 1.0, 106),
    (10.0, 72, 1.0, 110),
    (11.0, 65, 1.0, 102),
    (12.0, 71, 1.0, 108),
    (13.0, 69, 1.0, 102),
    (14.0, 69, 1.0, 106),
    (15.0, 67, 1.0, 100),
)
PHRASE_D = (
    (0.0, 74, 1.0, 112),
    (1.0, 74, 1.0, 106),
    (2.0, 74, 1.0, 110),
    (3.0, 72, 1.0, 102),
    (4.0, 71, 1.0, 108),
    (5.0, 69, 1.0, 100),
    (6.0, 71, 2.0, 110),
    (8.0, 67, 0.5, 98),
    (8.5, 69, 0.5, 100),
    (9.0, 72, 1.5, 108),
    (10.5, 65, 0.5, 96),
    (12.0, 65, 1.0, 102),
    (13.0, 67, 1.0, 98),
    (14.0, 69, 2.0, 110),
)
CHORDS = {
    "F": (53, 57, 60),
    "C": (48, 52, 55),
    "Bb": (46, 50, 53),
}
POWER = {"F": (53, 60), "C": (48, 55), "Bb": (46, 53)}
BASS = {"F": 41, "C": 36, "Bb": 46}
# 2-bar intro, then the carol once through, a bigger joyful section, and the refrain.
SECTIONS = (
    ("intro", None),
    ("A", ("F", "F", "C", "F")),
    ("B", ("F", "F", "C", "C")),
    ("C", ("F", "C", "F", "C")),
    ("D", ("Bb", "F", "F", "F")),
    ("A", ("F", "F", "C", "F")),
    ("C", ("F", "C", "F", "C")),
    ("D", ("Bb", "F", "F", "F")),
    ("A", ("F", "F", "C", "F")),
)
PHRASES = {"A": PHRASE_A, "B": PHRASE_B, "C": PHRASE_C, "D": PHRASE_D}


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
    bucket.append(
        (
            ticks(start_beat),
            ticks(max(0.05, dur_beats)),
            max(0, min(127, pitch)),
            max(1, min(127, vel)),
        )
    )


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


def build():
    drums, bass, guitar, lead, organ = [], [], [], [], []
    bar = 0
    for name, changes in SECTIONS:
        if name == "intro":
            start = bar * 4
            for beat, pitch, dur, vel in PHRASE_A[:4]:
                add(lead, start + beat, dur, pitch, vel)
                add(lead, start + 4 + beat, dur, pitch, vel - 4)
            for step in range(4):
                for tone in CHORDS["F"]:
                    add(organ, start + step, 0.8, tone, 62)
                    add(organ, start + 4 + step, 0.8, tone, 58)
            bar += 2
            continue
        phrase = PHRASES[name]
        loud = name in {"C", "D"}
        start = bar * 4
        for beat, pitch, dur, vel in phrase:
            add(lead, start + beat, dur, pitch, vel + (8 if loud else 0))
        for offset, chord in enumerate(changes):
            beat0 = start + offset * 4
            for tone in CHORDS[chord]:
                add(organ, beat0, 1.8, tone, 66 if loud else 50)
                add(organ, beat0 + 2, 1.7, tone, 60 if loud else 46)
            root = BASS[chord]
            add(bass, beat0, 0.45, root, 110 if loud else 100)
            add(bass, beat0 + 1.0, 0.4, root + 7, 94)
            add(bass, beat0 + 2.0, 0.45, root, 106 if loud else 96)
            add(bass, beat0 + 3.0, 0.4, root + 7, 90)
            low, high = POWER[chord]
            steps = 8 if loud else 4
            for step in range(steps):
                beat = step * (0.5 if loud else 1.0)
                vel = (102 if step % 2 == 0 else 84) if loud else 86
                add(guitar, beat0 + beat, 0.28 if loud else 0.7, low, vel)
                add(guitar, beat0 + beat, 0.28 if loud else 0.7, high, vel - 8)
            add(drums, beat0, 0.16, 36, 114 if loud else 100)
            add(drums, beat0 + 2.0, 0.14, 36, 106 if loud else 92)
            if loud:
                add(drums, beat0 + 2.5, 0.1, 36, 82)
            add(drums, beat0 + 1.0, 0.14, 38, 112 if loud else 98)
            add(drums, beat0 + 3.0, 0.14, 38, 110 if loud else 94)
            for step in range(8 if loud else 4):
                hat_beat = step * (0.5 if loud else 1.0)
                add(drums, beat0 + hat_beat, 0.05, 42, 60 if loud else 40)
        bar += len(changes)
    tempo = int(round(60_000_000 / BPM))
    title = b"Hark the Herald Angels Sing"
    tempo_events = [
        bytes([0xFF, 0x03, len(title)]) + title,
        bytes([0xFF, 0x51, 0x03, (tempo >> 16) & 255, (tempo >> 8) & 255, tempo & 255]),
        bytes([0xFF, 0x58, 0x04, 4, 2, 24, 8]),
    ]
    tempo_data = b"".join(varlen(0) + payload for payload in tempo_events)
    tempo_data += varlen(0) + bytes([0xFF, 0x2F, 0x00])
    tracks = [
        b"MTrk" + struct.pack(">I", len(tempo_data)) + tempo_data,
        track("Drums", 9, drums),
        track("Bass", 1, bass, 33),
        track("Guitar", 2, guitar, 29),
        track("Lead", 3, lead, 30),
        track("Organ", 4, organ, 18),
    ]
    OUT.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ) + b"".join(tracks))
    print(f"wrote {OUT} bars {bar} bpm {BPM}")


if __name__ == "__main__":
    build()
