#!/usr/bin/env python3
"""Render Logic MIDI beds with the Red Line retro rig.

Red Line, Kitchen Window, and Blue Hour keep their own notes. All three
are played by the same kit: rock drums, round bass, overdriven guitar,
distorted lead, and organ.
"""

import argparse
import struct
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100
LOGIC = Path.home() / "Music/Logic"
# Channel maps send each song's parts through the Red Line rig.
SONGS = {
    "red-line": {
        "mid": LOGIC / "Red Line.mid",
        "m4a": LOGIC / "Red Line Background.m4a",
        "title": "Red Line",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "kitchen-window": {
        "mid": LOGIC / "Kitchen Window.mid",
        "m4a": LOGIC / "Kitchen Window Background.m4a",
        "title": "Kitchen Window",
        "voices": {1: "bass", 2: "gtr", 3: "organ", 4: "gtr", 5: "lead"},
    },
    "blue-hour": {
        "mid": LOGIC / "Blue Hour.mid",
        "m4a": LOGIC / "Blue Hour Background.m4a",
        "title": "Blue Hour",
        "voices": {1: "bass", 2: "gtr", 3: "organ", 4: "organ", 5: "lead", 6: "lead"},
    },
    "jackpot": {
        "mid": LOGIC / "Jackpot.mid",
        "m4a": LOGIC / "Jackpot Background.m4a",
        "title": "Jackpot",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "wild-card": {
        "mid": LOGIC / "Wild Card.mid",
        "m4a": LOGIC / "Wild Card Background.m4a",
        "title": "Wild Card",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "royal": {
        "mid": LOGIC / "Royal.mid",
        "m4a": LOGIC / "Royal Background.m4a",
        "title": "Royal",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "overpass": {
        "mid": LOGIC / "Overpass.mid",
        "m4a": LOGIC / "Overpass Background.m4a",
        "title": "Overpass",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "night-shift": {
        "mid": LOGIC / "Night Shift.mid",
        "m4a": LOGIC / "Night Shift Background.m4a",
        "title": "Night Shift",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "porch-light": {
        "mid": LOGIC / "Porch Light.mid",
        "m4a": LOGIC / "Porch Light Background.m4a",
        "title": "Porch Light",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "tail-lights": {
        "mid": LOGIC / "Tail Lights.mid",
        "m4a": LOGIC / "Tail Lights Background.m4a",
        "title": "Tail Lights",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "diner": {
        "mid": LOGIC / "Diner.mid",
        "m4a": LOGIC / "Diner Background.m4a",
        "title": "Diner",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "gravel": {
        "mid": LOGIC / "Gravel.mid",
        "m4a": LOGIC / "Gravel Background.m4a",
        "title": "Gravel",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "ideas": {
        "mid": LOGIC / "Ideas.mid",
        "m4a": LOGIC / "Ideas Background.m4a",
        "title": "Ideas",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "showroom": {
        "mid": LOGIC / "Showroom.mid",
        "m4a": LOGIC / "Showroom Background.m4a",
        "title": "Showroom",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "atrium": {
        "mid": LOGIC / "Atrium.mid",
        "m4a": LOGIC / "Atrium Background.m4a",
        "title": "Atrium",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "hark": {
        "mid": LOGIC / "Hark the Herald Angels Sing.mid",
        "m4a": LOGIC / "Hark the Herald Angels Sing Background.m4a",
        "title": "Hark the Herald Angels Sing",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
    },
    "attck": {
        "mid": LOGIC / "Attack Upon The Internet.mid",
        "m4a": LOGIC / "Attack Upon The Internet Background.m4a",
        "title": "Attack Upon The Internet",
        "voices": {1: "bass", 2: "gtr", 3: "lead", 4: "organ"},
        "decorate": "attck",
    },
}


def read_varlen(data, i):
    value = 0
    while True:
        byte = data[i]
        i += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, i


def parse_midi(path):
    data = Path(path).read_bytes()
    if data[:4] != b"MThd":
        raise SystemExit(f"not a MIDI file: {path}")
    header_len = struct.unpack(">I", data[4:8])[0]
    _fmt, ntrks, division = struct.unpack(">HHH", data[8:14])
    if division & 0x8000:
        raise SystemExit("SMPTE MIDI is not supported")
    pos = 8 + header_len
    notes = []
    tempo = 454545
    for _track in range(ntrks):
        if data[pos : pos + 4] != b"MTrk":
            raise SystemExit("bad MIDI track")
        length = struct.unpack(">I", data[pos + 4 : pos + 8])[0]
        pos += 8
        end = pos + length
        tick = 0
        running = None
        bends = [0.0] * 16
        held = {}
        while pos < end:
            delta, pos = read_varlen(data, pos)
            tick += delta
            status = data[pos]
            if status & 0x80:
                pos += 1
                running = status
            else:
                status = running
            kind = status & 0xF0
            channel = status & 0x0F
            if kind in (0x80, 0x90, 0xA0, 0xB0, 0xE0):
                d1 = data[pos]
                d2 = data[pos + 1]
                pos += 2
                if kind == 0xE0:
                    bends[channel] = ((d2 << 7 | d1) - 8192) / 8192.0 * 2.0
                elif kind in (0x80, 0x90):
                    key = (channel, d1)
                    if kind == 0x90 and d2 > 0:
                        held.setdefault(key, []).append((tick, d2, bends[channel]))
                    else:
                        stack = held.get(key)
                        if stack:
                            start, vel, bend = stack.pop()
                            notes.append(
                                {
                                    "ch": channel,
                                    "pitch": d1,
                                    "vel": vel,
                                    "bend": bend,
                                    "start": start,
                                    "end": tick,
                                }
                            )
            elif kind in (0xC0, 0xD0):
                pos += 1
            elif status == 0xFF:
                meta = data[pos]
                pos += 1
                ln, pos = read_varlen(data, pos)
                payload = data[pos : pos + ln]
                pos += ln
                if meta == 0x51 and ln == 3:
                    tempo = (payload[0] << 16) | (payload[1] << 8) | payload[2]
                elif meta == 0x2F:
                    break
            elif status in (0xF0, 0xF7):
                ln, pos = read_varlen(data, pos)
                pos += ln
            else:
                raise SystemExit(f"bad MIDI status {status:#x}")
        pos = end
        for (channel, pitch), stack in held.items():
            for start, vel, bend in stack:
                notes.append(
                    {
                        "ch": channel,
                        "pitch": pitch,
                        "vel": vel,
                        "bend": bend,
                        "start": start,
                        "end": max(tick, start + division // 4),
                    }
                )
    sec_per_tick = (tempo / 1_000_000.0) / division
    for note in notes:
        note["t0"] = note["start"] * sec_per_tick
        note["dur"] = max(0.03, (note["end"] - note["start"]) * sec_per_tick)
        hz = 440.0 * 2 ** ((note["pitch"] + note["bend"] - 69) / 12.0)
        note["hz"] = hz
    return notes, tempo


def env_curve(n, sr, attack, release, decay):
    curve = np.ones(n, dtype=np.float32)
    a = min(n - 1, max(1, int(attack * sr)))
    r = min(n - a, max(1, int(release * sr)))
    curve[:a] = np.linspace(0, 1, a, dtype=np.float32)
    hold = n - r
    if hold > a:
        t = np.arange(hold - a, dtype=np.float32) / sr
        curve[a:hold] = (0.58 + 0.42 * np.exp(-t * decay)).astype(np.float32)
    if r:
        curve[hold:] = np.linspace(curve[hold - 1], 0, r, dtype=np.float32)
    return curve


def tone(freq, dur, sr, harmonics, color, attack, release, decay):
    n = max(8, int((dur + release) * sr))
    t = np.arange(n, dtype=np.float64) / sr
    y = np.zeros(n, dtype=np.float64)
    for k, amp in enumerate(harmonics, start=1):
        f = freq * k * (1 + 0.00012 * k * k)
        if f >= sr * 0.45:
            break
        y += np.sin(2 * np.pi * f * t) * (amp / (k**color))
    peak = np.max(np.abs(y)) or 1.0
    y *= 0.45 / peak
    return (y * env_curve(n, sr, attack, release, decay)).astype(np.float32)


def make_kick(sr):
    n = int(0.38 * sr)
    t = np.arange(n) / sr
    freq = 165 * np.exp(-t * 26) + 46
    phase = 2 * np.pi * np.cumsum(freq) / sr
    body = np.sin(phase) * np.exp(-t * 9.5)
    click_n = int(0.006 * sr)
    click = np.random.default_rng(3).uniform(-1, 1, click_n)
    click *= np.linspace(1, 0, click_n) ** 2
    body[:click_n] += click * 0.55
    return body.astype(np.float32)


def make_snare(sr):
    rng = np.random.default_rng(11)
    n = int(0.22 * sr)
    t = np.arange(n) / sr
    noise = rng.normal(0, 1, n)
    noise = np.diff(noise, prepend=noise[0])
    noise *= np.exp(-t * 16)
    body = np.sin(2 * np.pi * 188 * t) * np.exp(-t * 20)
    y = 0.72 * noise + 0.45 * body
    # Short room slap so the backbeat sits in a small space.
    delay = int(0.026 * sr)
    y[delay:] += y[:-delay] * 0.22
    peak = np.max(np.abs(y)) or 1.0
    return (y / peak).astype(np.float32)


def make_hat(sr, decay):
    rng = np.random.default_rng(20 + int(decay))
    n = int(0.055 * sr)
    t = np.arange(n) / sr
    noise = rng.normal(0, 1, n)
    bright = np.diff(noise, prepend=0)
    y = bright * np.exp(-t * decay)
    peak = np.max(np.abs(y)) or 1.0
    return (0.8 * y / peak).astype(np.float32)


def make_tom(sr, f0):
    n = int(0.26 * sr)
    t = np.arange(n) / sr
    freq = f0 * np.exp(-t * 7) + f0 * 0.72
    phase = 2 * np.pi * np.cumsum(freq) / sr
    y = np.sin(phase) * np.exp(-t * 6.5)
    return y.astype(np.float32)


def make_cowbell(sr):
    n = int(0.16 * sr)
    t = np.arange(n) / sr
    y = np.sin(2 * np.pi * 587 * t) * 0.75
    y += np.sin(2 * np.pi * 845 * t) * 0.5
    y *= np.exp(-t * 16)
    peak = np.max(np.abs(y)) or 1.0
    return (y / peak).astype(np.float32)


def make_stick(sr):
    rng = np.random.default_rng(8)
    n = int(0.07 * sr)
    t = np.arange(n) / sr
    y = rng.normal(0, 1, n) * np.exp(-t * 48)
    y += np.sin(2 * np.pi * 420 * t) * np.exp(-t * 40) * 0.4
    peak = np.max(np.abs(y)) or 1.0
    return (y / peak).astype(np.float32)


def highpass(x, k):
    kernel = np.ones(k, dtype=np.float32) / k
    return x - np.convolve(x, kernel, mode="same")


def lowpass(x, k):
    kernel = np.ones(k, dtype=np.float32) / k
    return np.convolve(x, kernel, mode="same").astype(np.float32)


def mix_at(bus, start, clip):
    if start >= len(bus) or len(clip) == 0:
        return
    if start < 0:
        clip = clip[-start:]
        start = 0
    end = min(len(bus), start + len(clip))
    bus[start:end] += clip[: end - start]


def widen(mono, sr, delay_ms, side):
    delay = int(sr * delay_ms / 1000)
    left = mono.copy()
    right = mono * 0.35
    if delay < len(mono):
        right[delay:] += mono[:-delay] * side
        left[delay:] += mono[:-delay] * 0.18
    return left, right


def render(notes, voices):
    rng = np.random.default_rng(7)
    last = max(n["t0"] + n["dur"] for n in notes) + 1.6
    n = int(last * SR)
    drums_l = np.zeros(n, dtype=np.float32)
    drums_r = np.zeros(n, dtype=np.float32)
    buses = {name: np.zeros(n, dtype=np.float32) for name in ("bass", "gtr", "lead", "organ")}

    kick = make_kick(SR)
    snare = make_snare(SR)
    stick = make_stick(SR)
    cowbell = make_cowbell(SR)
    hats = [make_hat(SR, d) for d in (48, 64, 80, 96)]
    tom_lo = make_tom(SR, 140)
    tom_mid = make_tom(SR, 196)

    presets = {
        "bass": dict(
            harmonics=(1, 0.72, 0.38, 0.16, 0.06),
            color=1.15,
            attack=0.008,
            release=0.045,
            decay=1.6,
        ),
        "gtr": dict(
            harmonics=(1, 0.85, 0.7, 0.55, 0.4, 0.28, 0.18, 0.1),
            color=0.72,
            attack=0.004,
            release=0.07,
            decay=3.4,
        ),
        "lead": dict(
            harmonics=(1, 0.8, 0.55, 0.35, 0.2, 0.1),
            color=0.8,
            attack=0.01,
            release=0.09,
            decay=1.4,
        ),
        "organ": dict(
            harmonics=(1, 0.62, 0.48, 0.22, 0.18, 0.1),
            color=0.35,
            attack=0.03,
            release=0.12,
            decay=0.25,
        ),
    }

    def voice_for(note):
        if note["ch"] == 9:
            return "drum"
        return voices.get(note["ch"], "organ")

    for index, note in enumerate(notes):
        if index and index % 250 == 0:
            print(f"  notes {index}/{len(notes)}", flush=True)
        voice = voice_for(note)
        start = int(note["t0"] * SR)
        vel = (note["vel"] / 127.0) ** 1.15
        if voice == "drum":
            pitch = note["pitch"]
            if pitch <= 36:
                clip, gain, pan = kick, 0.85, 0.0
            elif pitch == 37:
                clip, gain, pan = stick, 0.6, 0.05
            elif pitch <= 40:
                clip, gain, pan = snare, 1.05, 0.02
            elif pitch in (41, 43, 45):
                clip, gain, pan = tom_lo, 0.75, -0.25
            elif pitch in (47, 48, 50):
                clip, gain, pan = tom_mid, 0.7, 0.28
            elif pitch == 56:
                clip, gain, pan = cowbell, 0.85, 0.35
            else:
                clip, gain, pan = hats[min(3, note["vel"] * 4 // 128)], 1.15, 0.22
            scaled = clip * (gain * vel)
            # pan -1 is left, +1 is right. Center stays full on both sides.
            left = 1.0 if pan < 0 else 1.0 - pan
            right = 1.0 if pan > 0 else 1.0 + pan
            mix_at(drums_l, start, scaled * left)
            mix_at(drums_r, start, scaled * right)
            continue
        preset = presets[voice]
        # A few cents of detune keeps doubled strings from phasing flat.
        detune = 1 + float(rng.uniform(-0.004, 0.004))
        clip = tone(note["hz"] * detune, note["dur"], SR, **preset)
        mix_at(buses[voice], start, clip * vel)

    # Keep the bass round, but leave the guitar fundamentals (E2 and up)
    # in the mix. A tighter highpass was deleting the power chords.
    bass = lowpass(buses["bass"], 28)
    bass = np.tanh(bass * 2.2).astype(np.float32)

    gtr = highpass(buses["gtr"], 220)
    gtr = np.tanh(gtr * 3.6).astype(np.float32)
    gtr_l, gtr_r = widen(gtr, SR, 12, 0.72)

    lead = highpass(buses["lead"], 140)
    lead = np.tanh(lead * 2.8).astype(np.float32)
    slap = int(0.155 * SR)
    lead_l = lead * 0.55
    lead_r = lead.copy()
    if slap < n:
        lead_l[slap:] += lead[:-slap] * 0.32

    organ = buses["organ"]
    t = np.arange(n, dtype=np.float32) / SR
    organ_l = organ * (0.9 + 0.1 * np.sin(2 * np.pi * 5.5 * t))
    organ_r = organ * (0.9 + 0.1 * np.sin(2 * np.pi * 5.5 * t + 2.2))

    left = (
        drums_l * 0.78
        + bass * 0.5
        + gtr_l * 0.9
        + lead_l * 0.72
        + organ_l * 0.58
    )
    right = (
        drums_r * 0.78
        + bass * 0.5
        + gtr_r * 0.9
        + lead_r * 0.72
        + organ_r * 0.58
    )
    for name, bus in (
        ("drums", (drums_l + drums_r) * 0.5),
        ("bass", bass),
        ("gtr", gtr),
        ("lead", lead),
        ("organ", organ),
    ):
        print(f"  bus {name} rms {float(np.sqrt(np.mean(bus**2))):.4f}", flush=True)
    stereo = np.column_stack((left, right)).astype(np.float32)
    # Trim the long silence after the last hit, then fade the loop edges.
    energy = np.max(np.abs(stereo), axis=1)
    alive = np.where(energy > 0.004)[0]
    if len(alive):
        end = min(len(stereo), int(alive[-1]) + int(0.35 * SR))
        stereo = stereo[:end]
    fade = int(0.03 * SR)
    if len(stereo) > fade * 2:
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        stereo[:fade] *= ramp[:, None]
        stereo[-fade:] *= ramp[::-1, None]
    rms = float(np.sqrt(np.mean(stereo**2)))
    if rms > 1e-6:
        stereo *= np.float32(0.11 / rms)
    peak = float(np.max(np.abs(stereo)))
    if peak > 0.89:
        stereo *= np.float32(0.89 / peak)
    return np.clip(stereo, -1, 1)


def fade_edges(mono, sr, ms=8):
    fade = max(1, int(sr * ms / 1000))
    if len(mono) <= fade * 2:
        return mono
    ramp = np.linspace(0, 1, fade, dtype=np.float32)
    out = mono.astype(np.float32, copy=True)
    out[:fade] *= ramp
    out[-fade:] *= ramp[::-1]
    return out


def tv_static(sr, seconds, seed, kind="bright"):
    """NTSC-ish snow. kind is bright, dark, or crackle."""
    rng = np.random.default_rng(seed)
    n = max(8, int(seconds * sr))
    white = rng.normal(0, 1, n).astype(np.float64)
    spectrum = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    pink_scale = np.ones_like(spectrum.real)
    pink_scale[1:] = 1.0 / np.sqrt(np.maximum(freqs[1:], 1.0))
    pink = np.fft.irfft(spectrum * pink_scale, n=n)
    t = np.arange(n, dtype=np.float64) / sr
    if kind == "dark":
        hiss = 0.28 * white + 0.72 * pink
        hum = np.sin(2 * np.pi * 60 * t) * 0.14
        whistle = np.sin(2 * np.pi * 15734.264 * t) * 0.004
        burst = rng.random(n) > 0.12
        mix = hiss * (0.7 + 0.3 * burst) + hum + whistle
        mix = lowpass(mix.astype(np.float32), 18)
    elif kind == "crackle":
        hiss = 0.9 * white + 0.1 * pink
        hum = np.sin(2 * np.pi * 60 * t) * 0.03
        whistle = np.sin(2 * np.pi * 15734.264 * t) * 0.008
        burst = rng.random(n) > 0.78
        clicks = rng.normal(0, 1, n) * burst
        mix = hiss * (0.25 + 0.75 * burst) + hum + whistle + clicks * 0.55
        mix = highpass(mix.astype(np.float32), 24)
    else:
        hiss = 0.82 * white + 0.18 * pink
        hum = np.sin(2 * np.pi * 60 * t) * 0.07
        whistle = np.sin(2 * np.pi * 15734.264 * t) * 0.012
        burst = rng.random(n) > 0.04
        mix = hiss * (0.55 + 0.45 * burst) + hum + whistle
        mix = mix.astype(np.float32)
    peak = np.max(np.abs(mix)) or 1.0
    return fade_edges((mix / peak).astype(np.float32), sr, 18)


def fsk_bits(sr, seconds, mark, space, seed, baud=300):
    rng = np.random.default_rng(seed)
    n = max(8, int(seconds * sr))
    nbits = max(1, int(seconds * baud) + 1)
    bits = rng.integers(0, 2, nbits)
    samples_per_bit = sr / baud
    freqs = np.empty(n, dtype=np.float64)
    for i in range(n):
        freqs[i] = mark if bits[min(nbits - 1, int(i / samples_per_bit))] else space
    phase = np.cumsum(2 * np.pi * freqs / sr)
    return np.sin(phase).astype(np.float32)


def v34_probe(sr, seconds, quieter=False):
    n = max(8, int(seconds * sr))
    t = np.arange(n, dtype=np.float64) / sr
    skip = {900, 1200, 1800, 2400}
    y = np.zeros(n, dtype=np.float64)
    for i, freq in enumerate(range(150, 3751, 150)):
        if freq in skip or freq >= sr * 0.45:
            continue
        phase = 0.0 if i % 2 == 0 else np.pi
        y += np.cos(2 * np.pi * freq * t + phase)
    y /= np.max(np.abs(y)) or 1.0
    if quieter:
        y *= 0.5
    return y.astype(np.float32)


def modem_handshake(sr, seed, kind="ans"):
    """Short V.8/V.21/V.34 montage, not a full connect sequence."""
    parts = []
    if kind == "probe":
        parts.append(fade_edges(fsk_bits(sr, 0.55, 980, 1180, seed, 300), sr, 8))
        parts.append(fade_edges(v34_probe(sr, 0.22), sr, 5))
        parts.append(fade_edges(v34_probe(sr, 0.40, quieter=True), sr, 6))
        parts.append(fade_edges(fsk_bits(sr, 0.38, 1650, 1850, seed + 3, 300), sr, 8))
    else:
        n_ans = int(1.05 * sr)
        t = np.arange(n_ans, dtype=np.float64) / sr
        am = 1.0 + 0.2 * np.sin(2 * np.pi * 15 * t)
        phase = np.pi * np.floor(t / 0.45)
        ans = (am * np.sin(2 * np.pi * 2100 * t + phase)).astype(np.float32)
        parts.append(fade_edges(ans, sr, 10))
        parts.append(fade_edges(fsk_bits(sr, 0.28, 980, 1180, seed, 300), sr, 8))
    clip = np.concatenate(parts)
    clip = lowpass(highpass(clip, 48), 14)
    peak = np.max(np.abs(clip)) or 1.0
    return (clip / peak * 0.9).astype(np.float32)


def mix_mono(stereo, start, clip, left_gain, right_gain):
    if start >= len(stereo) or len(clip) == 0:
        return
    if start < 0:
        clip = clip[-start:]
        start = 0
    end = min(len(stereo), start + len(clip))
    width = end - start
    stereo[start:end, 0] += clip[:width] * left_gain
    stereo[start:end, 1] += clip[:width] * right_gain


def follow_envelope(sl, sr):
    """Slow mix envelope so a clip sits in the band instead of on top."""
    mag = np.max(np.abs(sl), axis=1)
    k = max(3, int(0.04 * sr) | 1)
    c = np.concatenate(([0.0], np.cumsum(np.pad(mag.astype(np.float64), k // 2))))
    smooth = (c[k:] - c[:-k]) / k
    peak = float(np.max(smooth)) or 1.0
    return (0.42 + 0.58 * (smooth / peak)).astype(np.float32)


def embed_clip(stereo, start, clip, left_gain, right_gain, sr):
    if start < 0:
        clip = clip[-start:]
        start = 0
    width = min(len(stereo) - start, len(clip))
    if width <= 0:
        return
    env = follow_envelope(stereo[start : start + width], sr)
    mix_mono(stereo, start, clip[:width] * env, left_gain, right_gain)


def crunch_mix(stereo):
    driven = np.tanh(stereo * 1.55)
    steps = 512.0
    crushed = np.round(driven * steps) / steps
    return (0.62 * crushed + 0.38 * stereo).astype(np.float32)


def xp_error_ding(sr):
    """Short dry XP-error-style alert. Original synth, not Microsoft's WAV."""
    n = int(0.99 * sr)
    t = np.arange(n, dtype=np.float64) / sr
    y = np.zeros(n, dtype=np.float64)
    # Public 4-note XP Error phrase, as a PC cue, not a concert xylophone.
    hits = (
        (0.00, 523.25, 1.00),  # C5
        (0.13, 587.33, 0.95),  # D5
        (0.27, 493.88, 0.90),  # B4
        (0.40, 523.25, 0.98),  # C5
    )
    for start_s, hz, amp in hits:
        dt = np.maximum(0.0, t - start_s)
        attack = np.clip(dt / 0.003, 0, 1)
        env = attack * np.exp(-dt * 24.0)
        bar = np.sin(2 * np.pi * hz * t)
        bar += 0.16 * np.sin(2 * np.pi * hz * 2.004 * t) * np.exp(-dt * 30)
        bar += 0.05 * np.sin(2 * np.pi * hz * 3.01 * t) * np.exp(-dt * 40)
        y += amp * bar * env
    lo_sr = 22050
    n_lo = max(8, int(round(n * lo_sr / sr)))
    lo = np.interp(np.linspace(0, n - 1, n_lo), np.arange(n), y)
    lo = lo / (np.max(np.abs(lo)) or 1.0)
    lo = np.round(lo * 2047.0) / 2047.0
    y = np.interp(np.arange(n), np.linspace(0, n - 1, n_lo), lo)
    y = fade_edges(y.astype(np.float32), sr, 4)
    peak = np.max(np.abs(y)) or 1.0
    return (y / peak).astype(np.float32)


def mac_startup_chime(sr):
    """1998-2016 Mac-style F# major bong. Original synth, not Apple's recording."""
    n = int(2.85 * sr)
    t = np.arange(n, dtype=np.float64) / sr
    # Public description: F# major, about 30 cents flat; F#2 C#3 F#3 A#3 F#4 A#4 C#5 (root-5th-oct-10th, doubled above).
    flat = 2 ** (-30.0 / 1200.0)
    hz = np.array([92.50, 138.59, 185.00, 233.08, 370.00, 466.16, 554.37]) * flat
    amps = [0.62, 0.70, 0.85, 1.00, 0.78, 0.55, 0.42]
    attack = np.clip(t / 0.018, 0, 1) ** 0.6
    decay = np.exp(-t * 1.05)
    env = attack * decay
    y = np.zeros(n, dtype=np.float64)
    det = 1.0024
    for f0, amp in zip(hz, amps):
        tone = np.sin(2 * np.pi * f0 * t)
        tone += 0.55 * np.sin(2 * np.pi * f0 * det * t)
        tone += 0.22 * np.sin(2 * np.pi * f0 * 2.0 * t) * np.exp(-t * 2.4)
        tone += 0.08 * np.sin(2 * np.pi * f0 * 3.0 * t) * np.exp(-t * 3.5)
        y += amp * tone
    y *= env
    # Chorus/room like a fat pad-bell, not a dry organ hit.
    d1 = int(0.021 * sr)
    d2 = int(0.037 * sr)
    y[d1:] += y[:-d1] * 0.28
    y[d2:] += y[:-d2] * 0.16
    y = fade_edges(y.astype(np.float32), sr, 16)
    peak = np.max(np.abs(y)) or 1.0
    return (y / peak).astype(np.float32)


def decorate_attck(stereo):
    """Weave static/modem under the bed. XP ding before drop 1, Mac chime at drop 2."""
    sr = SR
    extra = int(0.6 * sr)
    if extra:
        stereo = np.vstack((stereo, np.zeros((extra, 2), dtype=np.float32)))
    static_open = tv_static(sr, 1.55, 21, "bright")
    static_mid = tv_static(sr, 1.70, 37, "dark")
    static_close = tv_static(sr, 1.85, 53, "crackle")
    modem_verse = modem_handshake(sr, 11, "ans")
    modem_later = modem_handshake(sr, 29, "probe")
    error_ding = xp_error_ding(sr)
    chime = mac_startup_chime(sr)
    bar = 60.0 / 112.0 * 4.0
    embed_clip(stereo, int(0.35 * bar * sr), static_open, 0.11, 0.09, sr)
    embed_clip(stereo, int(6.10 * bar * sr), modem_verse, 0.10, 0.10, sr)
    embed_clip(stereo, int(20.40 * bar * sr), static_mid, 0.09, 0.12, sr)
    embed_clip(stereo, int(26.30 * bar * sr), modem_later, 0.10, 0.09, sr)
    embed_clip(stereo, int(52.40 * bar * sr), static_close, 0.11, 0.08, sr)
    stereo = crunch_mix(stereo)
    # Stings sit on top after crunch so they stay recognizable.
    mix_mono(stereo, int(11.15 * bar * sr), error_ding, 0.34, 0.32)
    mix_mono(stereo, int(31.20 * bar * sr), chime, 0.30, 0.28)
    peak = float(np.max(np.abs(stereo)))
    if peak > 0.89:
        stereo *= np.float32(0.89 / peak)
    return np.clip(stereo, -1, 1)


def write_wav(path, stereo):
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(str(path), "w") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(SR)
        handle.writeframes(pcm.tobytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--song", choices=sorted(SONGS), default="red-line")
    parser.add_argument("--mid", default=None)
    parser.add_argument("--wav", default=None)
    parser.add_argument("--m4a", default=None)
    args = parser.parse_args()
    song = SONGS[args.song]
    mid = args.mid or song["mid"]
    m4a_path = Path(args.m4a) if args.m4a else song["m4a"]
    wav = args.wav or f"/tmp/{args.song}-bg.wav"
    print("parsing", mid, flush=True)
    notes, tempo = parse_midi(mid)
    print(f"notes {len(notes)} tempo_us {tempo} voices {song['voices']}", flush=True)
    stereo = render(notes, song["voices"])
    if song.get("decorate") == "attck":
        stereo = decorate_attck(stereo)
        print("decorated attck sfx", flush=True)
    print(f"samples {len(stereo)} seconds {len(stereo) / SR:.2f}", flush=True)
    write_wav(wav, stereo)
    m4a_path.parent.mkdir(parents=True, exist_ok=True)
    title = song["title"]
    subprocess.run(
        [
            "/usr/local/bin/ffmpeg",
            "-y",
            "-i",
            wav,
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-metadata",
            f"title={title}",
            "-metadata",
            "album=Terminal background",
            "-metadata",
            f"comment=Background bed of {title} played with the Red Line retro rig.",
            str(m4a_path),
        ],
        check=True,
    )
    print("wrote", m4a_path, flush=True)


if __name__ == "__main__":
    main()
