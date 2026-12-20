#!/usr/bin/env python3
"""Write three more main-rotation songs in the Red Line retro rig.

Overpass is C major and opens on bass and snare.
Night Shift is F-sharp minor and opens on a pulsing organ.
Porch Light is D major and opens on lazy backbeat guitar.
"""

import itertools
import struct
import sys
from pathlib import Path

PPQ = 480
LOGIC = Path.home() / "Music/Logic"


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


def tempo_track(title, bpm):
    tempo = int(round(60_000_000 / bpm))
    name = title.encode("ascii")
    events = [
        bytes([0xFF, 0x03, len(name)]) + name,
        bytes([0xFF, 0x51, 0x03, (tempo >> 16) & 255, (tempo >> 8) & 255, tempo & 255]),
        bytes([0xFF, 0x58, 0x04, 4, 2, 24, 8]),
    ]
    data = b"".join(varlen(0) + payload for payload in events)
    data += varlen(0) + bytes([0xFF, 0x2F, 0x00])
    return b"MTrk" + struct.pack(">I", len(data)) + data


def write_song(title, bpm, drums, bass, guitar, lead, organ):
    tracks = [
        tempo_track(title, bpm),
        track("Drums", 9, drums),
        track("Bass", 1, bass, 33),
        track("Guitar", 2, guitar, 29),
        track("Lead", 3, lead, 30),
        track("Organ", 4, organ, 18),
    ]
    path = LOGIC / f"{title}.mid"
    path.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ) + b"".join(tracks))
    print(f"wrote {path}")


def kit(start, busy, hat=48):
    drums = []
    add(drums, start, 0.16, 36, 112 if busy else 96)
    add(drums, start + 2.0, 0.14, 36, 104 if busy else 88)
    if busy:
        add(drums, start + 2.5, 0.1, 36, 80)
    add(drums, start + 1.0, 0.14, 38, 112 if busy else 98)
    add(drums, start + 3.0, 0.14, 38, 108 if busy else 94)
    for step in range(8 if busy else 4):
        beat = step * (0.5 if busy else 1.0)
        add(drums, start + beat, 0.05, 42, hat if step % 2 == 0 else hat - 14)
    return drums


def overpass():
    cycle = ["C", "C", "G", "G", "Am", "Am", "F", "F"]
    bars = ["C", "C"] + cycle * 3 + cycle[:4] + ["C", "C"]
    assert len(bars) == 32
    chords = {
        "C": (48, 52, 55),
        "G": (43, 47, 50),
        "Am": (45, 48, 52),
        "F": (41, 45, 48),
    }
    power = {"C": (48, 55), "G": (43, 50), "Am": (45, 52), "F": (41, 48)}
    bass_root = {"C": 36, "G": 31, "Am": 33, "F": 29}
    riff = ((0.0, 60), (0.5, 64), (1.0, 67), (1.5, 64), (2.0, 60), (2.5, 64), (3.0, 67), (3.5, 72))
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(bars):
        start = bar * 4
        naked = bar < 2 or bar >= 30
        chorus = 10 <= bar < 18
        if not naked and bar % 2 == 0:
            jump = 12 if chorus else 0
            for beat, pitch in riff:
                add(lead, start + beat, 0.42, pitch + jump, 108 if chorus else 96)
                add(lead, start + 4 + beat, 0.42, pitch + jump, 104 if chorus else 92)
        if naked:
            add(bass, start, 0.8, bass_root["C"], 110)
            add(bass, start + 2, 0.8, bass_root["C"] + 7, 96)
            add(drums, start + 1, 0.12, 38, 108)
            add(drums, start + 3, 0.12, 38, 104)
            continue
        for tone in chords[chord]:
            add(organ, start, 1.8, tone, 62 if chorus else 48)
            add(organ, start + 2, 1.7, tone, 58 if chorus else 44)
        root = bass_root[chord]
        add(bass, start, 0.4, root, 108)
        add(bass, start + 1, 0.35, root + 7, 92)
        add(bass, start + 2, 0.4, root, 104)
        add(bass, start + 3, 0.35, root + 7, 90)
        low, high = power[chord]
        for step in range(8):
            beat = step * 0.5
            vel = 100 if step % 2 == 0 else 82
            add(guitar, start + beat, 0.3, low, vel)
            add(guitar, start + beat, 0.3, high, vel - 8)
        drums.extend(kit(start, chorus, 58 if chorus else 40))
    write_song("Overpass", 108, drums, bass, guitar, lead, organ)


def night_shift():
    cycle = ["F#m", "F#m", "D", "D", "A", "A", "C#m", "C#m"]
    bars = ["F#m", "F#m"] + cycle * 3 + cycle[:4] + ["F#m", "F#m"]
    assert len(bars) == 32
    chords = {
        "F#m": (54, 57, 61),
        "D": (50, 54, 57),
        "A": (57, 61, 64),
        "C#m": (49, 52, 56),
    }
    power = {"F#m": (42, 49), "D": (50, 57), "A": (45, 52), "C#m": (49, 56)}
    bass_root = {"F#m": 30, "D": 38, "A": 33, "C#m": 37}
    motif = (
        (0.0, 73, 1.4, 100),
        (1.5, 71, 0.7, 94),
        (2.3, 69, 0.7, 96),
        (3.1, 66, 0.8, 90),
        (4.0, 73, 1.0, 104),
        (5.1, 71, 0.5, 92),
        (5.7, 69, 0.6, 96),
        (6.4, 66, 0.5, 90),
        (7.0, 61, 0.8, 98),
    )
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(bars):
        start = bar * 4
        naked = bar < 2 or bar >= 30
        chorus = 10 <= bar < 18
        if naked:
            for step in range(8):
                beat = step * 0.5
                for tone in chords["F#m"]:
                    add(organ, start + beat, 0.42, tone, 70 if step % 2 == 0 else 48)
                add(drums, start + beat, 0.05, 42, 52 if step % 2 == 0 else 34)
            continue
        if bar % 2 == 0:
            jump = 12 if chorus else 0
            for beat, pitch, dur, vel in motif:
                add(lead, start + beat, dur, pitch + jump, vel + (8 if chorus else 0))
        for tone in chords[chord]:
            add(organ, start, 1.9, tone, 64 if chorus else 50)
            add(organ, start + 2, 1.8, tone, 60 if chorus else 46)
        root = bass_root[chord]
        add(bass, start, 1.4, root, 106)
        add(bass, start + 2, 0.4, root + 7, 92)
        add(bass, start + 2.5, 1.2, root, 100)
        low, high = power[chord]
        for step in range(8 if chorus else 4):
            beat = step * (0.5 if chorus else 1)
            vel = 98 if chorus else 80
            add(guitar, start + beat, 0.32 if chorus else 0.7, low, vel)
            add(guitar, start + beat, 0.32 if chorus else 0.7, high, vel - 8)
        drums.extend(kit(start, chorus, 60 if chorus else 42))
    write_song("Night Shift", 100, drums, bass, guitar, lead, organ)


def porch_light():
    cycle = ["D", "D", "A", "A", "Bm", "Bm", "G", "G"]
    bars = ["D", "D"] + cycle * 3 + ["D", "D"]
    assert len(bars) == 28
    chords = {
        "D": (50, 54, 57),
        "A": (57, 61, 64),
        "Bm": (47, 50, 54),
        "G": (55, 59, 62),
    }
    power = {"D": (50, 57), "A": (45, 52), "Bm": (47, 54), "G": (43, 50)}
    bass_root = {"D": 38, "A": 33, "Bm": 35, "G": 31}
    hook = (
        (0.0, 66, 0.7, 96),
        (1.0, 69, 0.7, 100),
        (2.0, 74, 1.3, 108),
        (3.5, 73, 0.4, 92),
        (4.0, 74, 0.6, 104),
        (4.8, 69, 0.5, 94),
        (5.5, 66, 0.8, 98),
        (6.5, 62, 1.2, 90),
    )
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(bars):
        start = bar * 4
        naked = bar < 2 or bar >= 26
        chorus = 10 <= bar < 18
        if naked:
            low, high = power["D"]
            add(guitar, start + 1, 0.7, low, 100)
            add(guitar, start + 1, 0.7, high, 92)
            add(guitar, start + 3, 0.7, low, 96)
            add(guitar, start + 3, 0.7, high, 88)
            continue
        if bar % 2 == 0:
            for beat, pitch, dur, vel in hook:
                add(lead, start + beat, dur, pitch + (12 if chorus else 0), vel + (6 if chorus else 0))
        for tone in chords[chord]:
            add(organ, start, 1.9, tone, 58 if chorus else 44)
            add(organ, start + 2, 1.8, tone, 54 if chorus else 40)
        root = bass_root[chord]
        add(bass, start, 1.5, root, 102)
        add(bass, start + 2, 1.4, root, 96)
        low, high = power[chord]
        if chorus:
            for step in range(8):
                beat = step * 0.5
                vel = 96 if step % 2 == 0 else 78
                add(guitar, start + beat, 0.3, low, vel)
                add(guitar, start + beat, 0.3, high, vel - 8)
            drums.extend(kit(start, True, 54))
        else:
            add(guitar, start + 1, 0.55, low, 90)
            add(guitar, start + 1, 0.55, high, 82)
            add(guitar, start + 3, 0.55, low, 88)
            add(guitar, start + 3, 0.55, high, 80)
            add(drums, start, 0.16, 36, 90)
            add(drums, start + 1, 0.12, 38, 100)
            add(drums, start + 3, 0.12, 38, 96)
            add(drums, start + 0, 0.05, 42, 36)
            add(drums, start + 2, 0.05, 42, 32)
    write_song("Porch Light", 90, drums, bass, guitar, lead, organ)


def tail_lights():
    cycle = ["Am", "Am", "F", "F", "C", "C", "G", "G"]
    bars = ["Am", "Am"] + cycle * 4 + ["Am", "Am"]
    assert len(bars) == 36
    chords = {
        "Am": (57, 60, 64),
        "F": (53, 57, 60),
        "C": (48, 52, 55),
        "G": (43, 47, 50),
    }
    power = {"Am": (45, 52), "F": (41, 48), "C": (36, 43), "G": (43, 50)}
    bass_root = {"Am": 33, "F": 29, "C": 36, "G": 31}
    hook = (
        (0.0, 69, 0.4, 100),
        (0.5, 72, 0.4, 102),
        (1.0, 76, 0.4, 106),
        (1.5, 81, 0.8, 110),
        (3.0, 79, 0.35, 98),
        (3.5, 76, 0.35, 96),
        (4.0, 74, 0.45, 94),
        (5.0, 72, 0.7, 92),
        (6.0, 69, 1.2, 96),
    )
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(bars):
        start = bar * 4
        naked = bar < 2 or bar >= 34
        chorus = 10 <= bar < 18
        if naked:
            root = bass_root["Am"]
            add(bass, start, 0.4, root, 108)
            add(bass, start + 1, 0.3, root, 90)
            add(bass, start + 2, 0.4, root + 7, 100)
            add(bass, start + 3, 0.3, root, 88)
            for step in range(8):
                add(drums, start + step * 0.5, 0.05, 42, 46 if step % 2 == 0 else 30)
            add(drums, start + 1, 0.12, 38, 96)
            add(drums, start + 3, 0.12, 38, 90)
            continue
        if bar % 2 == 0:
            jump = 12 if chorus else 0
            for beat, pitch, dur, vel in hook:
                add(lead, start + beat, dur, pitch + jump, vel + (6 if chorus else 0))
        for tone in chords[chord]:
            add(organ, start, 1.8, tone, 60 if chorus else 46)
            add(organ, start + 2, 1.7, tone, 56 if chorus else 42)
        root = bass_root[chord]
        add(bass, start, 0.35, root, 108)
        add(bass, start + 1, 0.3, root + 3, 92)
        add(bass, start + 2, 0.35, root + 7, 100)
        add(bass, start + 3, 0.3, root, 90)
        low, high = power[chord]
        for step in range(8 if chorus else 4):
            beat = step * (0.5 if chorus else 1.0)
            vel = 98 if step % 2 == 0 else 80
            add(guitar, start + beat, 0.28 if chorus else 0.45, low, vel)
            add(guitar, start + beat, 0.28 if chorus else 0.45, high, vel - 8)
        drums.extend(kit(start, chorus, 56 if chorus else 40))
    write_song("Tail Lights", 122, drums, bass, guitar, lead, organ)


def diner():
    cycle = ["G", "G", "Em", "Em", "C", "C", "D", "D"]
    bars = ["G", "G"] + cycle * 3 + ["G", "G"]
    assert len(bars) == 28
    chords = {
        "G": (55, 59, 62),
        "Em": (52, 55, 59),
        "C": (48, 52, 55),
        "D": (50, 54, 57),
    }
    power = {"G": (43, 50), "Em": (40, 47), "C": (36, 43), "D": (38, 45)}
    bass_root = {"G": 31, "Em": 40, "C": 36, "D": 38}
    hook = (
        (0.0, 67, 0.35, 100),
        (0.5, 71, 0.35, 104),
        (1.0, 74, 0.6, 108),
        (2.0, 71, 0.35, 98),
        (2.5, 67, 0.7, 96),
        (4.0, 69, 0.35, 100),
        (4.5, 71, 0.35, 102),
        (5.0, 74, 1.0, 106),
        (6.5, 71, 0.9, 94),
    )
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(bars):
        start = bar * 4
        naked = bar < 2 or bar >= 26
        chorus = 10 <= bar < 18
        if naked:
            for stab, vel in ((0.0, 78), (2.0, 70)):
                for tone in chords["G"]:
                    add(organ, start + stab, 0.7, tone, vel)
            add(bass, start, 0.9, bass_root["G"], 104)
            add(bass, start + 1.5, 0.4, bass_root["G"] + 4, 90)
            add(bass, start + 2, 0.9, bass_root["G"] + 7, 98)
            add(bass, start + 3.5, 0.3, bass_root["G"], 86)
            continue
        if bar % 2 == 0:
            jump = 12 if chorus else 0
            for beat, pitch, dur, vel in hook:
                add(lead, start + beat, dur, pitch + jump, vel + (6 if chorus else 0))
        for tone in chords[chord]:
            add(organ, start + 1, 0.55, tone, 64 if chorus else 50)
            add(organ, start + 3, 0.55, tone, 60 if chorus else 46)
        root = bass_root[chord]
        add(bass, start, 0.7, root, 106)
        add(bass, start + 1.5, 0.4, root + 4, 92)
        add(bass, start + 2.5, 0.8, root + 7, 100)
        low, high = power[chord]
        if chorus:
            for step in range(8):
                beat = step * 0.5
                vel = 96 if step % 2 == 0 else 78
                add(guitar, start + beat, 0.28, low, vel)
                add(guitar, start + beat, 0.28, high, vel - 8)
            drums.extend(kit(start, True, 52))
        else:
            add(guitar, start, 0.6, low, 88)
            add(guitar, start, 0.6, high, 80)
            add(guitar, start + 2.5, 0.4, low, 82)
            add(guitar, start + 2.5, 0.4, high, 74)
            add(drums, start, 0.14, 36, 96)
            add(drums, start + 1, 0.12, 38, 102)
            add(drums, start + 2, 0.12, 36, 84)
            add(drums, start + 3, 0.12, 38, 98)
            add(drums, start + 0.5, 0.04, 42, 34)
            add(drums, start + 2.5, 0.04, 42, 30)
    write_song("Diner", 96, drums, bass, guitar, lead, organ)


def gravel():
    cycle = ["E", "E", "A", "A", "C#m", "C#m", "B", "B"]
    bars = ["E", "E"] + cycle * 3 + cycle[:4] + ["E", "E"]
    assert len(bars) == 32
    chords = {
        "E": (52, 56, 59),
        "A": (57, 61, 64),
        "C#m": (49, 52, 56),
        "B": (47, 51, 54),
    }
    power = {"E": (40, 47), "A": (45, 52), "C#m": (37, 44), "B": (47, 54)}
    bass_root = {"E": 40, "A": 33, "C#m": 37, "B": 35}
    hook = (
        (0.0, 64, 0.35, 102),
        (0.5, 68, 0.35, 104),
        (1.0, 71, 0.7, 108),
        (2.0, 73, 0.35, 100),
        (2.5, 71, 0.35, 96),
        (3.0, 68, 0.7, 94),
        (4.0, 64, 0.45, 100),
        (5.0, 68, 0.45, 98),
        (6.0, 71, 1.3, 106),
    )
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(bars):
        start = bar * 4
        naked = bar < 2 or bar >= 30
        chorus = 10 <= bar < 18
        if naked:
            add(bass, start, 1.2, bass_root["E"], 108)
            add(bass, start + 2, 1.2, bass_root["E"] + 7, 96)
            add(drums, start, 0.16, 36, 110)
            add(drums, start + 1, 0.12, 38, 104)
            add(drums, start + 2, 0.14, 36, 96)
            add(drums, start + 3, 0.12, 38, 100)
            add(drums, start + 3.5, 0.1, 45, 90)
            continue
        if bar % 2 == 0:
            jump = 12 if chorus else 0
            for beat, pitch, dur, vel in hook:
                add(lead, start + beat, dur, pitch + jump, vel + (6 if chorus else 0))
        for tone in chords[chord]:
            add(organ, start, 1.8, tone, 58 if chorus else 44)
            add(organ, start + 2, 1.7, tone, 54 if chorus else 40)
        root = bass_root[chord]
        add(bass, start, 0.9, root, 106)
        add(bass, start + 2, 0.4, root + 7, 94)
        add(bass, start + 2.5, 1.0, root, 100)
        low, high = power[chord]
        if chorus:
            for step in range(8):
                beat = step * 0.5
                vel = 100 if step % 2 == 0 else 82
                add(guitar, start + beat, 0.28, low, vel)
                add(guitar, start + beat, 0.28, high, vel - 8)
            drums.extend(kit(start, True, 58))
            if bar == 16:
                add(drums, start + 3.0, 0.12, 45, 96)
                add(drums, start + 3.5, 0.12, 47, 100)
        else:
            add(guitar, start, 0.7, low, 92)
            add(guitar, start, 0.7, high, 84)
            add(drums, start, 0.16, 36, 100)
            add(drums, start + 1, 0.12, 38, 104)
            add(drums, start + 2.5, 0.1, 36, 84)
            add(drums, start + 3, 0.12, 38, 98)
            add(drums, start, 0.05, 42, 36)
            add(drums, start + 2, 0.05, 42, 32)
    write_song("Gravel", 110, drums, bass, guitar, lead, organ)


def ideas():
    """Bb major, four sections. Drums enter on beat 2, guitar steps by 8, organ holds four notes."""
    chords = {
        "Bb": (58, 62, 65, 69),
        "Gm": (55, 58, 62, 65),
        "Eb": (63, 67, 70, 74),
        "F": (53, 57, 60, 65),
        "Cm": (60, 63, 67, 70),
        "Fm": (53, 56, 60, 65),
    }
    power = {
        "Bb": (46, 53),
        "Gm": (43, 50),
        "Eb": (39, 46),
        "F": (41, 48),
        "Cm": (48, 55),
        "Fm": (41, 48),
    }
    bass_root = {"Bb": 46, "Gm": 43, "Eb": 39, "F": 41, "Cm": 48, "Fm": 41}
    walks = {
        "Bb": (46, 50, 53, 48),
        "Gm": (43, 46, 50, 48),
        "Eb": (39, 46, 43, 41),
        "F": (41, 48, 45, 43),
        "Cm": (48, 51, 55, 53),
        "Fm": (41, 48, 44, 46),
    }
    bars = (
        ["Bb", "Gm", "Eb", "F", "Bb", "Cm", "Eb", "F"]
        + ["Eb", "Bb", "F", "Gm", "Eb", "Bb", "Cm", "F"]
        + ["Fm", "Bb", "Eb", "Cm", "Gm", "Eb", "F", "Bb"]
        + ["Bb", "Gm", "Cm", "F", "Eb", "Bb", "F", "Bb"]
    )
    assert len(bars) == 32
    sections = ((0, "verse"), (8, "chorus"), (16, "bridge"), (24, "return"), (30, "close"))
    organ_hits = {
        "verse": ((0.0, 3.4, 52),),
        "chorus": ((0.0, 1.5, 66), (2.5, 1.2, 60)),
        "bridge": ((1.0, 2.6, 58),),
        "return": ((0.0, 1.1, 62), (3.0, 0.8, 54)),
        "close": ((0.0, 3.5, 48),),
    }
    strikes = {
        "verse": ((0.0, 0.26), (2.5, 0.22)),
        "chorus": ((1.0, 0.9), (3.0, 0.7)),
        "bridge": ((0.0, 1.7),),
        "return": ((0.5, 0.2), (1.5, 0.2), (2.5, 0.2)),
        "close": (),
    }
    lead_line = {
        4: ((0.5, 65, 0.45, 98), (1.5, 69, 0.5, 102), (2.5, 72, 0.8, 104)),
        5: ((0.0, 72, 0.45, 100), (1.0, 70, 0.4, 96), (2.0, 67, 0.9, 102), (3.25, 65, 0.5, 94)),
        6: ((0.0, 67, 1.1, 100), (2.0, 70, 0.4, 98), (2.75, 74, 0.9, 104)),
        7: ((0.5, 72, 0.35, 100), (1.0, 69, 0.35, 96), (1.5, 65, 1.6, 102)),
        8: ((0.0, 70, 1.4, 106), (2.0, 67, 1.5, 100)),
        9: ((0.0, 74, 0.7, 108), (1.0, 72, 0.7, 102), (2.0, 69, 1.6, 104)),
        10: ((0.5, 65, 0.9, 98), (2.0, 69, 0.45, 100), (3.0, 72, 0.7, 104)),
        11: ((0.0, 67, 3.2, 106),),
        12: ((1.0, 74, 0.4, 104), (1.5, 72, 0.4, 100), (2.25, 70, 1.3, 102)),
        13: ((0.0, 65, 0.55, 98), (1.0, 69, 0.55, 100), (2.5, 74, 1.1, 106)),
        14: ((0.0, 72, 0.8, 104), (1.5, 67, 0.45, 96), (2.5, 70, 1.0, 100)),
        15: ((0.0, 69, 0.4, 100), (0.75, 65, 0.4, 96), (2.0, 62, 1.5, 102)),
        16: ((0.0, 65, 2.0, 96), (2.5, 70, 1.2, 92)),
        17: ((0.0, 70, 1.5, 100), (2.0, 74, 1.6, 104)),
        18: ((0.5, 75, 1.2, 100), (2.0, 72, 1.5, 96)),
        19: ((0.0, 72, 3.0, 102),),
        20: ((1.0, 67, 2.4, 98),),
        21: ((0.0, 70, 1.0, 100), (1.5, 67, 0.8, 96), (3.0, 63, 0.8, 92)),
        22: ((0.5, 65, 1.2, 98), (2.0, 69, 1.5, 102)),
        23: ((0.0, 70, 3.2, 104),),
        24: ((0.0, 74, 0.4, 104), (0.75, 72, 0.35, 100), (1.5, 69, 0.5, 98), (2.5, 65, 1.0, 102)),
        25: ((0.0, 67, 0.8, 100), (1.5, 62, 0.4, 94), (2.25, 65, 1.2, 98)),
        26: ((1.0, 72, 0.5, 102), (2.0, 70, 0.4, 98), (2.75, 67, 0.9, 96)),
        27: ((0.0, 65, 0.4, 100), (0.75, 69, 0.4, 102), (1.5, 72, 0.5, 104), (2.5, 69, 1.2, 100)),
        28: ((0.5, 67, 1.4, 98), (2.5, 70, 1.0, 102)),
    }
    drums, bass, guitar, lead, organ = [], [], [], [], []
    guitar_vel = itertools.cycle(list(range(64, 121, 8)) + list(range(112, 64, -8)))

    def strike(start, beat, dur, low, high):
        vel = next(guitar_vel)
        add(guitar, start + beat, dur, low, vel)
        add(guitar, start + beat, dur, high, max(1, vel - 6))

    for bar, chord in enumerate(bars):
        start = bar * 4
        section = next(name for edge, name in reversed(sections) if bar >= edge)
        tones = chords[chord]
        for beat, dur, vel in organ_hits[section]:
            for tone in tones:
                add(organ, start + beat, dur, tone, vel)
        root = bass_root[chord]
        if bar == 0 or section == "close":
            add(bass, start, 3.4, root, 100)
        elif section == "verse":
            third = root + (3 if chord in ("Gm", "Cm", "Fm") else 4)
            add(bass, start, 1.15, root, 106)
            add(bass, start + 2.75, 0.45, root + 7, 92)
            add(bass, start + 3.4, 0.45, third, 88)
        elif section == "chorus":
            for step, pitch in enumerate(walks[chord]):
                add(bass, start + step, 0.85, pitch, 104 if step % 2 == 0 else 92)
        elif section == "bridge":
            add(bass, start, 1.8, root, 98)
            add(bass, start + 2, 1.6, root + 7, 90)
        else:
            add(bass, start, 0.55, root, 104)
            add(bass, start + 2, 0.4, root + 12, 90)
            add(bass, start + 3, 0.8, root + 7, 96)
        if bar == 0:
            add(drums, start + 2, 0.16, 36, 100)
            add(drums, start + 3, 0.12, 38, 96)
            add(drums, start + 2, 0.05, 42, 38)
            add(drums, start + 3, 0.05, 42, 32)
            continue
        for beat, pitch, dur, vel in lead_line.get(bar, ()):
            add(lead, start + beat, dur, pitch, vel)
        low, high = power[chord]
        pattern = ((0.0, 1.1),) if bar == 30 else strikes[section]
        for beat, dur in pattern:
            strike(start, beat, dur, low, high)
        if section == "verse":
            if bar % 2 == 1:
                drums.extend(kit(start, False, 40))
            else:
                add(drums, start + 1, 0.12, 38, 90)
                add(drums, start + 3, 0.1, 38, 84)
                add(drums, start + 2, 0.05, 42, 34)
                add(drums, start + 3, 0.05, 42, 28)
        elif section == "chorus":
            drums.extend(kit(start, True, 52))
        elif section == "bridge":
            if bar % 2 == 0:
                drums.extend(kit(start, False, 34))
            else:
                add(drums, start + 2, 0.05, 42, 30)
                add(drums, start + 3, 0.12, 38, 88)
        else:
            drums.extend(kit(start, False, 28 if section == "close" else 36))
    first = min(hit[0] for hit in drums)
    assert first == ticks(2)
    write_song("Ideas", 104, drums, bass, guitar, lead, organ)


def showroom():
    """F major daytime piece. Organ-forward, light backbeat, one theme with new layers."""
    chords = {
        "F": (65, 69, 72),
        "Dm": (62, 65, 69),
        "Bb": (58, 62, 65),
        "C": (60, 64, 67),
        "Gm": (55, 58, 62),
    }
    power = {
        "F": (41, 48),
        "Dm": (38, 45),
        "Bb": (46, 53),
        "C": (48, 55),
        "Gm": (43, 50),
    }
    bass_root = {"F": 41, "Dm": 38, "Bb": 46, "C": 48, "Gm": 43}
    walks = {
        "F": (41, 48, 45, 43),
        "Dm": (38, 45, 41, 43),
        "Bb": (46, 50, 53, 48),
        "C": (48, 52, 55, 50),
        "Gm": (43, 46, 50, 45),
    }
    bars = (
        ["F", "Dm", "Bb", "C", "F", "Gm", "Bb", "C"]
        + ["F", "Dm", "Bb", "C", "Gm", "Bb", "F", "C"]
        + ["Dm", "Gm", "C", "F", "Bb", "F", "Dm", "C"]
        + ["F", "Bb", "C", "F", "Dm", "C", "F", "F"]
    )
    assert len(bars) == 32
    theme = {
        0: ((0.0, 69, 1.0, 100), (1.5, 67, 0.4, 94), (2.0, 65, 0.4, 96), (3.0, 69, 0.7, 100)),
        1: ((0.0, 74, 0.8, 104), (1.5, 72, 0.5, 98), (2.5, 69, 1.0, 96)),
        2: ((0.5, 70, 1.2, 100), (2.0, 69, 0.4, 94), (3.0, 67, 0.6, 92)),
        3: ((0.0, 67, 0.5, 98), (1.0, 64, 0.5, 94), (2.0, 62, 1.4, 96)),
        4: ((0.0, 72, 0.7, 102), (1.0, 69, 0.4, 96), (1.75, 67, 0.4, 94), (2.5, 65, 1.1, 100)),
        5: ((0.5, 67, 0.8, 98), (1.75, 62, 0.45, 92), (2.5, 67, 1.0, 96)),
        6: ((0.0, 70, 1.3, 100), (2.0, 65, 0.5, 94), (3.0, 69, 0.7, 98)),
        7: ((0.5, 72, 0.4, 100), (1.25, 67, 0.4, 94), (2.0, 64, 1.5, 96)),
    }
    lift = {
        8: ((1.0, 69, 0.7, 102), (2.0, 72, 0.35, 98), (2.5, 69, 0.35, 96), (3.25, 67, 0.5, 94)),
        9: ((0.0, 74, 0.45, 104), (0.75, 76, 0.35, 100), (1.5, 74, 0.6, 102), (2.5, 69, 1.0, 96)),
        10: ((0.0, 70, 0.8, 100), (1.5, 74, 0.4, 98), (2.25, 72, 0.4, 94), (3.0, 69, 0.7, 96)),
        11: ((0.5, 67, 0.4, 98), (1.25, 64, 0.4, 92), (2.0, 67, 0.5, 96), (3.0, 72, 0.7, 100)),
        12: ((0.0, 74, 1.2, 104), (2.0, 70, 0.4, 96), (2.75, 69, 0.9, 100)),
        13: ((0.5, 70, 0.6, 100), (1.5, 67, 0.5, 94), (2.5, 65, 1.1, 98)),
        14: ((0.0, 69, 0.5, 102), (1.0, 72, 0.5, 100), (2.0, 76, 0.8, 106), (3.0, 72, 0.7, 98)),
        15: ((0.0, 67, 0.6, 96), (1.0, 64, 0.5, 92), (2.0, 60, 1.5, 98)),
    }
    bridge = {
        16: ((0.0, 65, 2.0, 96), (2.5, 69, 1.2, 100)),
        17: ((0.0, 67, 1.4, 98), (2.0, 62, 1.6, 94)),
        18: ((0.5, 64, 1.0, 96), (2.0, 67, 1.5, 100)),
        19: ((0.0, 69, 1.5, 102), (2.0, 72, 1.6, 104)),
        20: ((0.0, 70, 2.2, 100), (2.5, 67, 1.2, 94)),
        21: ((1.0, 65, 2.4, 98),),
        22: ((0.0, 62, 1.0, 94), (1.5, 65, 0.8, 96), (3.0, 69, 0.8, 100)),
        23: ((0.0, 67, 1.2, 98), (1.5, 64, 0.6, 94), (2.5, 60, 1.2, 96)),
    }
    last = {
        24: ((0.0, 69, 1.2, 100), (2.0, 72, 0.5, 98), (3.0, 69, 0.7, 96)),
        25: ((0.5, 70, 1.4, 100), (2.5, 67, 1.0, 94)),
        26: ((0.0, 72, 0.6, 102), (1.0, 67, 0.5, 96), (2.0, 64, 1.4, 98)),
        27: ((0.0, 65, 3.0, 100),),
    }
    counter = {
        8: ((0.0, 76, 3.4, 70),),
        9: ((0.0, 74, 3.4, 68),),
        10: ((0.0, 70, 3.4, 66),),
        11: ((0.0, 72, 1.6, 68), (2.0, 74, 1.6, 66)),
        12: ((0.0, 74, 3.4, 70),),
        13: ((0.0, 70, 3.4, 66),),
        14: ((0.0, 69, 3.4, 68),),
        15: ((0.0, 67, 3.4, 64),),
        16: ((1.0, 74, 2.6, 60),),
        17: ((1.0, 70, 2.6, 58),),
        18: ((1.0, 72, 2.6, 60),),
        19: ((1.0, 76, 2.6, 62),),
        20: ((0.0, 70, 3.2, 58),),
        21: ((0.0, 69, 3.2, 56),),
        22: ((0.0, 65, 3.2, 56),),
        23: ((0.0, 64, 3.2, 54),),
    }
    drums, bass, guitar, lead, organ = [], [], [], [], []
    phrases = {**theme, **lift, **bridge, **last}
    for bar, chord in enumerate(bars):
        start = bar * 4
        tones = chords[chord]
        if bar >= 30:
            for tone in tones:
                add(organ, start, 3.6, tone, 70 if bar == 30 else 58)
        elif bar < 8 or bar >= 24:
            for beat, dur, vel in ((0.0, 1.7, 78), (2.0, 1.6, 72)):
                for tone in tones:
                    add(organ, start + beat, dur, tone, vel)
        else:
            for step in range(8):
                level = 74 if step % 2 == 0 else 62
                if bar >= 16:
                    level -= 8
                for tone in tones:
                    add(organ, start + step * 0.5, 0.26, tone, level)
        for beat, pitch, dur, vel in counter.get(bar, ()):
            add(organ, start + beat, dur, pitch, vel)
        root = bass_root[chord]
        if bar >= 30:
            add(bass, start, 3.5, root, 96)
        elif 8 <= bar < 16:
            for step, pitch in enumerate(walks[chord]):
                add(bass, start + step, 0.8, pitch, 102 if step == 0 else 90)
        elif 16 <= bar < 24:
            add(bass, start, 1.9, root, 96)
            add(bass, start + 2, 1.6, root + 7, 88)
        else:
            add(bass, start, 1.4, root, 104)
            add(bass, start + 2.5, 1.1, root + 7, 92)
        for beat, pitch, dur, vel in phrases.get(bar, ()):
            add(lead, start + beat, dur, pitch, vel)
        if 2 <= bar < 8:
            guitar_hits = ((1.0, 0.2, 78), (3.0, 0.18, 70))
        elif 8 <= bar < 16:
            guitar_hits = ((0.0, 1.35, 86), (2.5, 0.85, 78))
        elif 16 <= bar < 24:
            guitar_hits = ((0.5, 0.22, 74), (2.0, 1.15, 82))
        elif 24 <= bar < 29:
            guitar_hits = ((2.0, 0.28, 72),)
        else:
            guitar_hits = ()
        low, high = power[chord]
        for beat, dur, vel in guitar_hits:
            add(guitar, start + beat, dur, low, vel)
            add(guitar, start + beat, dur, high, vel - 8)
        if bar >= 31:
            continue
        if 16 <= bar < 24:
            add(drums, start + 1, 0.1, 36, 76)
            add(drums, start + 1, 0.12, 38, 86)
            add(drums, start + 3, 0.12, 38, 82)
            for step in range(4):
                add(drums, start + step, 0.04, 42, 36 if step % 2 == 0 else 26)
        else:
            add(drums, start, 0.14, 36, 90 if bar < 28 else 72)
            add(drums, start + 2.5, 0.08, 36, 64)
            add(drums, start + 1, 0.12, 38, 98 if bar < 16 else 88)
            add(drums, start + 3, 0.12, 38, 94 if bar < 16 else 84)
            hat = 40 if bar < 24 else 30
            for step in range(4):
                add(drums, start + step, 0.04, 42, hat if step % 2 == 0 else hat - 12)
        if bar == 23:
            add(drums, start + 3.0, 0.1, 45, 84)
            add(drums, start + 3.5, 0.1, 47, 80)
    write_song("Showroom", 94, drums, bass, guitar, lead, organ)


def atrium():
    """Eb major. Royal's long shape, Showroom's organ and light backbeat."""
    chords = {
        "Eb": (63, 67, 70),
        "Cm": (60, 63, 67),
        "Ab": (56, 60, 63),
        "Bb": (58, 62, 65),
        "Gm": (55, 58, 62),
        "Fm": (53, 56, 60),
    }
    walks = {
        "Eb": (39, 46, 43, 41),
        "Cm": (36, 43, 39, 41),
        "Ab": (44, 51, 48, 46),
        "Bb": (46, 53, 50, 48),
        "Gm": (43, 50, 46, 41),
        "Fm": (41, 48, 44, 46),
    }
    bars = (
        ["Eb", "Ab", "Bb", "Eb"]
        + ["Eb", "Cm", "Ab", "Bb", "Eb", "Gm", "Ab", "Bb"]
        + ["Ab", "Eb", "Bb", "Cm", "Ab", "Eb", "Gm", "Bb"]
        + ["Eb", "Cm", "Fm", "Bb", "Ab", "Eb", "Bb", "Eb"]
        + ["Cm", "Ab", "Bb", "Eb", "Gm", "Cm", "Ab", "Eb"]
        + ["Ab", "Eb", "Bb", "Eb", "Gm", "Bb"]
        + ["Eb", "Eb"]
    )
    assert len(bars) == 44
    lead_line = {
        0: ((1.0, 70, 1.3, 100), (2.6, 72, 1.0, 104)),
        1: ((0.0, 68, 1.1, 102), (1.5, 67, 0.55, 96), (2.4, 70, 1.2, 104)),
        2: ((0.5, 72, 2.0, 106), (3.0, 70, 0.7, 98)),
        3: ((0.0, 67, 3.2, 108),),
        4: ((0.5, 63, 0.8, 92), (1.75, 65, 0.4, 88), (2.5, 67, 1.0, 94)),
        5: ((0.0, 67, 0.7, 92), (1.0, 65, 0.5, 88), (2.0, 63, 1.4, 90)),
        6: ((0.5, 68, 1.2, 94), (2.0, 67, 0.5, 88), (3.0, 65, 0.7, 86)),
        7: ((0.0, 67, 0.55, 92), (1.0, 63, 0.5, 86), (2.0, 58, 1.4, 90)),
        8: ((0.0, 70, 0.75, 96), (1.25, 67, 0.45, 90), (2.0, 65, 0.5, 88), (3.0, 63, 0.8, 92)),
        9: ((0.5, 62, 0.8, 90), (1.75, 65, 0.45, 88), (2.5, 67, 1.0, 94)),
        10: ((0.0, 68, 1.2, 94), (2.0, 63, 0.55, 88), (3.0, 67, 0.7, 92)),
        11: ((0.5, 70, 0.45, 96), (1.25, 67, 0.4, 90), (2.0, 65, 1.4, 94)),
        12: ((0.0, 72, 0.7, 104), (1.0, 70, 0.4, 98), (1.75, 68, 0.5, 96), (2.5, 67, 1.1, 102)),
        13: ((0.0, 70, 0.8, 104), (1.25, 67, 0.5, 96), (2.0, 63, 1.4, 100)),
        14: ((0.5, 70, 0.55, 102), (1.5, 74, 0.4, 100), (2.25, 72, 0.4, 96), (3.0, 70, 0.7, 102)),
        15: ((0.0, 67, 0.5, 98), (0.75, 65, 0.4, 92), (1.5, 63, 0.55, 96), (2.5, 67, 1.1, 100)),
        16: ((0.0, 68, 1.3, 102), (2.0, 72, 0.5, 100), (2.75, 70, 0.9, 104)),
        17: ((0.0, 67, 0.65, 100), (1.0, 70, 0.5, 102), (2.0, 72, 1.3, 108)),
        18: ((0.5, 70, 0.75, 100), (1.75, 67, 0.45, 94), (2.5, 65, 1.0, 98)),
        19: ((0.0, 67, 0.55, 98), (1.0, 63, 0.5, 92), (2.0, 60, 1.4, 96)),
        20: ((0.0, 67, 1.0, 96), (1.5, 70, 0.5, 98), (2.5, 67, 1.0, 94)),
        21: ((0.5, 65, 0.75, 92), (1.75, 63, 0.45, 88), (2.5, 60, 1.0, 90)),
        22: ((0.0, 65, 1.1, 94), (2.0, 68, 0.5, 92), (3.0, 70, 0.7, 96)),
        23: ((0.0, 70, 0.55, 98), (1.0, 67, 0.45, 92), (2.0, 62, 1.3, 94)),
        24: ((0.5, 68, 1.3, 96), (2.5, 72, 1.0, 100)),
        25: ((0.0, 70, 0.75, 98), (1.25, 67, 0.45, 92), (2.0, 63, 1.3, 96)),
        26: ((0.0, 70, 0.45, 100), (0.75, 74, 0.4, 98), (1.5, 72, 0.45, 96), (2.5, 70, 1.0, 100)),
        27: ((0.0, 67, 2.8, 102),),
        28: ((0.5, 63, 2.6, 90),),
        29: ((0.0, 68, 3.2, 92),),
        30: ((1.0, 70, 2.4, 94),),
        31: ((0.0, 67, 1.5, 96), (2.0, 72, 1.5, 100)),
        32: ((0.0, 70, 3.0, 96),),
        33: ((0.5, 67, 1.3, 94), (2.2, 63, 1.3, 90)),
        34: ((0.0, 65, 2.8, 88),),
        35: ((0.0, 63, 1.4, 94), (2.0, 67, 1.5, 100)),
        36: ((0.0, 72, 0.65, 106), (1.0, 70, 0.4, 100), (1.75, 68, 0.45, 98), (2.5, 67, 1.0, 104)),
        37: ((0.0, 70, 0.75, 106), (1.25, 67, 0.45, 98), (2.0, 63, 1.4, 104)),
        38: ((0.0, 74, 0.7, 108), (1.25, 72, 0.45, 102), (2.0, 70, 1.3, 106)),
        39: ((0.0, 67, 0.65, 102), (1.0, 70, 0.5, 104), (2.0, 72, 1.4, 110)),
        40: ((0.5, 70, 0.7, 102), (1.75, 67, 0.45, 96), (2.5, 65, 1.0, 100)),
        41: ((0.0, 70, 0.55, 102), (1.0, 67, 0.45, 96), (2.0, 63, 1.5, 104)),
        42: ((0.0, 70, 1.5, 104), (2.0, 67, 1.5, 100)),
        43: ((0.0, 63, 3.4, 108),),
    }
    counter = {
        12: ((0.0, 70, 3.4, 64),),
        13: ((0.0, 72, 3.4, 66),),
        14: ((0.0, 70, 3.4, 64),),
        15: ((0.0, 68, 3.4, 62),),
        16: ((0.0, 72, 3.4, 66),),
        17: ((0.0, 68, 3.4, 64),),
        18: ((0.0, 67, 3.4, 62),),
        19: ((0.0, 63, 3.4, 60),),
        36: ((0.0, 70, 3.4, 68),),
        37: ((0.0, 72, 3.4, 70),),
        38: ((0.0, 67, 3.4, 66),),
        39: ((0.0, 68, 3.4, 68),),
        40: ((0.0, 70, 3.4, 64),),
        41: ((0.0, 63, 3.4, 66),),
    }
    drums, bass, guitar, lead, organ = [], [], [], [], []
    for bar, chord in enumerate(bars):
        start = bar * 4
        tones = chords[chord]
        naked = bar < 4 or bar >= 42
        chorus = 12 <= bar < 20 or 36 <= bar < 42
        bridge = 28 <= bar < 36
        if naked or bridge:
            for tone in tones:
                add(organ, start, 3.5, tone, 78 if naked else 64)
        elif chorus:
            for step in range(8):
                level = 76 if step % 2 == 0 else 64
                for tone in tones:
                    add(organ, start + step * 0.5, 0.26, tone, level)
        else:
            for beat, dur, vel in ((0.0, 1.7, 74), (2.0, 1.6, 68)):
                for tone in tones:
                    add(organ, start + beat, dur, tone, vel)
        for beat, pitch, dur, vel in counter.get(bar, ()):
            add(organ, start + beat, dur, pitch, vel)
        for beat, pitch, dur, vel in lead_line.get(bar, ()):
            add(lead, start + beat, dur, pitch, vel)
        if naked or (bridge and bar < 30):
            continue
        root = walks[chord][0]
        if bridge:
            add(bass, start, 1.8, root, 90)
            add(bass, start + 2, 1.6, root + 7, 82)
            continue
        if chorus:
            for step, pitch in enumerate(walks[chord]):
                add(bass, start + step, 0.8, pitch, 104 if step == 0 else 90)
        else:
            add(bass, start, 1.4, root, 100)
            add(bass, start + 2.5, 1.1, root + 7, 88)
        low, high = root, root + 7
        if chorus:
            guitar_hits = ((0.0, 1.35, 86), (2.5, 0.9, 78))
        else:
            guitar_hits = ((1.0, 0.2, 76), (3.0, 0.18, 68))
        for beat, dur, vel in guitar_hits:
            add(guitar, start + beat, dur, low, vel)
            add(guitar, start + beat, dur, high, vel - 8)
        if chorus:
            drums.extend(kit(start, True, 50))
        else:
            add(drums, start, 0.14, 36, 88)
            add(drums, start + 2.5, 0.08, 36, 62)
            add(drums, start + 1, 0.12, 38, 96)
            add(drums, start + 3, 0.12, 38, 90)
            for step in range(4):
                add(drums, start + step, 0.04, 42, 36 if step % 2 == 0 else 24)
    assert drums and min(hit[0] for hit in drums) == ticks(16)
    write_song("Atrium", 106, drums, bass, guitar, lead, organ)


if __name__ == "__main__":
    chosen = sys.argv[1:] or ["overpass", "night-shift", "porch-light"]
    songs = {
        "overpass": overpass,
        "night-shift": night_shift,
        "porch-light": porch_light,
        "tail-lights": tail_lights,
        "diner": diner,
        "gravel": gravel,
        "ideas": ideas,
        "showroom": showroom,
        "atrium": atrium,
    }
    for name in chosen:
        songs[name]()
