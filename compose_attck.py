#!/usr/bin/env python3
"""Write Attack Upon The Internet.mid, the LAN-only one-in-a-hundred song.

B minor, 112 BPM, about 2:00. Three different choruses. Opens and
closes naked. No cowbell, no Royal fanfare, no Wild Card descending
riff.
"""

import struct
from pathlib import Path

PPQ = 480
BPM = 112
OUT = Path.home() / "Music/Logic/Attack Upon The Internet.mid"
TITLE = "Attack Upon The Internet"

# Two bars. Jagged B-minor run, not a major triad fanfare.
HOOK = (
    (0.00, 71, 0.38, 112),
    (0.50, 74, 0.32, 108),
    (0.90, 69, 0.38, 104),
    (1.40, 66, 0.42, 110),
    (2.00, 67, 0.32, 102),
    (2.40, 66, 0.28, 98),
    (2.80, 64, 0.32, 100),
    (3.20, 62, 0.55, 106),
    (4.00, 74, 0.38, 114),
    (4.50, 71, 0.32, 108),
    (4.90, 69, 0.28, 102),
    (5.30, 66, 0.42, 110),
    (5.90, 64, 0.28, 96),
    (6.30, 62, 0.38, 100),
    (6.80, 59, 0.85, 108),
)
# Chorus 2: leaps up to F#, then falls back to D. Not the first hook.
HOOK2 = (
    (0.00, 66, 0.28, 114),
    (0.40, 71, 0.28, 110),
    (0.80, 74, 0.42, 116),
    (1.40, 78, 0.65, 118),
    (2.20, 74, 0.32, 108),
    (2.65, 71, 0.32, 104),
    (3.10, 69, 0.60, 110),
    (4.00, 67, 0.38, 108),
    (4.50, 71, 0.38, 114),
    (5.00, 74, 0.38, 110),
    (5.50, 71, 0.32, 106),
    (6.00, 66, 0.38, 102),
    (6.50, 62, 1.10, 108),
)
# Chorus 3: longer held notes, different contour.
HOOK3 = (
    (0.00, 62, 0.85, 108),
    (1.00, 66, 0.70, 110),
    (2.00, 71, 1.35, 116),
    (3.50, 69, 0.40, 102),
    (4.00, 67, 0.90, 112),
    (5.10, 66, 0.65, 108),
    (5.90, 62, 0.45, 104),
    (6.50, 59, 1.15, 110),
)
# Two bars, lower and tighter.
VERSE = (
    (0.00, 59, 0.70, 90),
    (0.85, 62, 0.40, 86),
    (1.40, 64, 0.70, 92),
    (2.30, 66, 0.50, 88),
    (3.00, 62, 0.70, 90),
    (4.00, 64, 0.55, 94),
    (4.70, 66, 0.45, 90),
    (5.30, 67, 0.70, 96),
    (6.20, 66, 0.40, 90),
    (6.80, 62, 0.90, 94),
)
# Four bars, thin middle.
BREAK = (
    (0.00, 59, 2.8, 84),
    (4.00, 62, 2.6, 88),
    (8.00, 64, 1.6, 92),
    (10.00, 66, 1.4, 96),
    (12.00, 59, 3.2, 90),
)
CHORDS = {
    "Bm": (59, 62, 66),
    "F#m": (54, 57, 61),
    "G": (55, 59, 62),
    "D": (50, 54, 57),
    "A": (57, 61, 64),
    "Em": (52, 55, 59),
}
POWER = {
    "Bm": (47, 54),
    "F#m": (42, 49),
    "G": (43, 50),
    "D": (38, 45),
    "A": (45, 52),
    "Em": (40, 47),
}
BASS = {
    "Bm": 35,
    "F#m": 30,
    "G": 31,
    "D": 26,
    "A": 33,
    "Em": 28,
}
# 56 bars: naked, verse, chorus1, verse, break, chorus2, chorus3, naked.
BARS = (
    ["Bm"] * 4
    + ["Bm", "Bm", "F#m", "F#m", "G", "G", "D", "D"]
    + ["Bm", "G", "D", "F#m", "Bm", "G", "A", "F#m"]
    + ["Bm", "Bm", "F#m", "F#m", "G", "G", "D", "D"]
    + ["Bm", "Em", "G", "Bm"]
    + ["Bm", "G", "D", "F#m", "Bm", "G", "A", "F#m"]
    + ["Em", "G", "D", "A", "Bm", "G", "A", "Bm", "G", "D", "A", "Bm"]
    + ["Bm"] * 4
)
NAKED = set(range(4)) | set(range(52, 56))
VERSE_AT = {4, 6, 8, 10, 20, 22, 24, 26}
CHORUS1 = set(range(12, 20))
CHORUS2 = set(range(32, 40))
CHORUS3 = set(range(40, 52))
CHORUS_AT = CHORUS1 | CHORUS2 | CHORUS3
BREAK_AT = 28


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


def tempo_track():
    tempo = int(round(60_000_000 / BPM))
    name = TITLE.encode("ascii")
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
        verse = bar in VERSE_AT
        bridge = BREAK_AT <= bar < BREAK_AT + 4
        if bar in NAKED:
            for tone in CHORDS["Bm"]:
                add(organ, start, 3.6, tone, 58)
            if bar in (0, 52):
                add(lead, start + 1.0, 1.4, 71, 92)
                add(lead, start + 2.6, 1.0, 66, 88)
            continue
        if verse and bar % 2 == 0:
            for beat, pitch, dur, vel in VERSE:
                add(lead, start + beat, dur, pitch, vel)
        elif chorus and bar % 2 == 0:
            if bar in CHORUS2:
                line, extra = HOOK2, 4
            elif bar in CHORUS3:
                line, extra = HOOK3, 8
            else:
                line, extra = HOOK, 0
            for beat, pitch, dur, vel in line:
                add(lead, start + beat, dur, pitch, vel + extra)
        elif bar == BREAK_AT:
            for beat, pitch, dur, vel in BREAK:
                add(lead, start + beat, dur, pitch, vel)
        if bridge:
            for tone in CHORDS[chord]:
                add(organ, start, 3.5, tone, 62)
            add(bass, start, 3.2, BASS[chord], 88)
            add(drums, start, 0.16, 36, 86)
            add(drums, start + 2.0, 0.08, 42, 32)
            continue
        organ_vel = 70 if chorus else 48
        for tone in CHORDS[chord]:
            add(organ, start, 1.7, tone, organ_vel)
            add(organ, start + 2, 1.6, tone, organ_vel - 6)
        root = BASS[chord]
        if chorus:
            add(bass, start, 0.38, root, 114)
            add(bass, start + 1.0, 0.32, root + 7, 98)
            add(bass, start + 2.0, 0.32, root, 110)
            add(bass, start + 2.5, 0.28, root + 12, 92)
            add(bass, start + 3.0, 0.32, root + 7, 102)
        else:
            add(bass, start, 1.5, root, 102)
            add(bass, start + 2.0, 1.4, root, 96)
        low, high = POWER[chord]
        steps = 8 if chorus else 4
        for step in range(steps):
            beat = step * (0.5 if chorus else 1.0)
            vel = (108 if step % 2 == 0 else 90) if chorus else 84
            add(guitar, start + beat, 0.24 if chorus else 0.65, low, vel)
            add(guitar, start + beat, 0.24 if chorus else 0.65, high, vel - 8)
        add(drums, start, 0.16, 36, 118 if chorus else 100)
        add(drums, start + 2.0, 0.14, 36, 110 if chorus else 92)
        if chorus:
            add(drums, start + 2.5, 0.1, 36, 86)
        add(drums, start + 1.0, 0.14, 38, 116 if chorus else 96)
        add(drums, start + 3.0, 0.14, 38, 114 if chorus else 94)
        hat = 68 if chorus else 40
        for step in range(8 if chorus else 4):
            beat = step * (0.5 if chorus else 1.0)
            add(drums, start + beat, 0.05, 42, hat if step % 2 == 0 else hat - 16)
        if chorus and bar % 8 == 6:
            add(drums, start + 3.5, 0.08, 38, 82)
            add(drums, start + 3.75, 0.08, 47, 92)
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
