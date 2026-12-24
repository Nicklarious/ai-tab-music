#!/usr/bin/env python3
"""Write original Ready <Name>.m4a one-shots for the Grok CLI open sting.

Same Red Line voices as the playlist (bass, guitar, lead, organ). Each
file is about 1.2 seconds. No Background suffix. Not a catalog track.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

SUPPORT = Path.home() / "Library/Application Support/AITabMusic"
LOGIC = Path.home() / "Music/Logic"
TRACK_DIR = SUPPORT / "tracks"
sys.path.insert(0, str(SUPPORT))
import render_red_line as rr  # noqa: E402

BASS, GTR, LEAD, ORGAN = 1, 2, 3, 4
VOICES = {1: "bass", 2: "gtr", 3: "lead", 4: "organ"}
SECONDS = 1.22
FFMPEG = Path("/usr/local/bin/ffmpeg")

MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
RARES = (
    "Halloween",
    "Christmas",
    "Fourth",
    "New Year",
    "Thanksgiving",
    "Easter",
    "Valentine",
    "Patrick",
)


def midi_hz(pitch):
    return 440.0 * 2 ** ((pitch - 69) / 12.0)


def n(ch, t0, pitch, dur, vel=100):
    return {
        "ch": ch,
        "pitch": pitch,
        "vel": vel,
        "bend": 0,
        "t0": t0,
        "dur": dur,
        "hz": midi_hz(pitch),
    }


# Distinct short phrases. Not XP C5-D5-B4-C5, not Mac F# bong, not Hark
# in F, not Royal B-D#-F#, not Wild Card D-C-Bb-A, not Showroom A-G-F.
STINGS = {
    "January": (
        n(ORGAN, 0.00, 64, 1.05, 86),  # E4
        n(ORGAN, 0.00, 71, 1.05, 70),  # B4
        n(LEAD, 0.08, 76, 0.22, 108),  # E5
        n(LEAD, 0.34, 79, 0.20, 100),  # G5
        n(LEAD, 0.58, 71, 0.42, 96),  # B4
        n(BASS, 0.00, 40, 0.90, 78),  # E2
    ),
    "February": (
        n(ORGAN, 0.00, 65, 1.05, 84),  # F4
        n(ORGAN, 0.00, 69, 1.05, 72),  # A4
        n(LEAD, 0.10, 72, 0.28, 104),  # C5
        n(LEAD, 0.44, 69, 0.50, 96),  # A4
        n(GTR, 0.08, 60, 0.55, 70),  # C4
    ),
    "March": (
        n(BASS, 0.00, 43, 0.85, 80),  # G2
        n(ORGAN, 0.00, 67, 1.00, 78),  # G4
        n(LEAD, 0.06, 74, 0.16, 102),  # D5
        n(LEAD, 0.24, 72, 0.14, 96),  # C5
        n(LEAD, 0.40, 71, 0.14, 94),  # B4
        n(LEAD, 0.56, 74, 0.38, 108),  # D5
    ),
    "April": (
        n(ORGAN, 0.00, 60, 1.08, 82),  # C4
        n(ORGAN, 0.00, 64, 1.08, 70),  # E4
        n(LEAD, 0.06, 64, 0.20, 96),  # E4
        n(LEAD, 0.28, 67, 0.20, 100),  # G4
        n(LEAD, 0.50, 72, 0.48, 110),  # C5
        n(BASS, 0.00, 36, 0.80, 76),  # C2
    ),
    "May": (
        n(ORGAN, 0.00, 60, 1.10, 80),
        n(ORGAN, 0.00, 64, 1.10, 86),
        n(ORGAN, 0.00, 67, 1.10, 78),
        n(LEAD, 0.18, 76, 0.55, 108),  # E5
        n(GTR, 0.12, 52, 0.70, 66),  # E3
    ),
    "June": (
        n(BASS, 0.00, 38, 0.95, 82),  # D2
        n(ORGAN, 0.00, 62, 1.08, 84),  # D4
        n(ORGAN, 0.00, 69, 1.08, 74),  # A4
        n(LEAD, 0.16, 78, 0.55, 106),  # F#5
        n(LEAD, 0.72, 74, 0.28, 90),  # D5
    ),
    "July": (
        n(BASS, 0.00, 40, 0.70, 90),  # E2
        n(GTR, 0.00, 52, 0.85, 88),  # E3
        n(GTR, 0.00, 59, 0.85, 80),  # B3
        n(LEAD, 0.10, 68, 0.22, 104),  # G#4
        n(LEAD, 0.36, 71, 0.50, 110),  # B4
        n(ORGAN, 0.00, 64, 1.00, 62),
    ),
    "August": (
        n(ORGAN, 0.00, 66, 1.12, 88),  # F#4
        n(ORGAN, 0.00, 73, 1.12, 70),  # C#5
        n(LEAD, 0.14, 69, 0.28, 96),  # A4
        n(LEAD, 0.44, 73, 0.24, 100),  # C#5
        n(LEAD, 0.70, 69, 0.34, 92),  # A4
        n(BASS, 0.00, 42, 1.00, 70),  # F#2
    ),
    "September": (
        n(ORGAN, 0.00, 62, 1.08, 84),  # D4
        n(LEAD, 0.08, 69, 0.24, 102),  # A4
        n(LEAD, 0.34, 65, 0.22, 96),  # F4
        n(LEAD, 0.58, 62, 0.42, 92),  # D4
        n(BASS, 0.00, 38, 0.90, 74),
        n(GTR, 0.20, 53, 0.55, 60),  # F3
    ),
    "October": (
        n(ORGAN, 0.00, 57, 1.10, 86),  # A3
        n(ORGAN, 0.00, 60, 1.10, 68),  # C4
        n(LEAD, 0.10, 72, 0.22, 100),  # C5
        n(LEAD, 0.36, 64, 0.22, 94),  # E4
        n(LEAD, 0.60, 69, 0.40, 98),  # A4
        n(BASS, 0.00, 33, 0.95, 76),  # A1
    ),
    "November": (
        n(ORGAN, 0.00, 58, 1.10, 84),  # Bb3
        n(ORGAN, 0.00, 65, 1.10, 72),  # F4
        n(LEAD, 0.12, 62, 0.30, 98),  # D4
        n(LEAD, 0.48, 65, 0.48, 100),  # F4
        n(BASS, 0.00, 34, 0.90, 74),  # Bb1
    ),
    "December": (
        n(ORGAN, 0.00, 61, 1.10, 82),  # C#4
        n(ORGAN, 0.00, 68, 1.10, 70),  # G#4
        n(LEAD, 0.10, 73, 0.22, 102),  # C#5
        n(LEAD, 0.36, 76, 0.20, 96),  # E5
        n(LEAD, 0.58, 68, 0.42, 94),  # G#4
        n(BASS, 0.00, 37, 0.90, 72),  # C#2
    ),
    "Halloween": (
        n(BASS, 0.00, 38, 1.00, 88),  # D2
        n(ORGAN, 0.00, 50, 1.10, 80),  # D3
        n(ORGAN, 0.00, 56, 1.10, 86),  # Ab3 tritone
        n(LEAD, 0.08, 65, 0.20, 100),  # F4
        n(LEAD, 0.32, 74, 0.22, 108),  # D5
        n(LEAD, 0.58, 56, 0.42, 96),  # Ab3
    ),
    "Christmas": (
        n(ORGAN, 0.00, 57, 1.10, 80),  # A3
        n(ORGAN, 0.00, 64, 1.10, 78),  # E4
        n(LEAD, 0.10, 73, 0.22, 108),  # C#5
        n(LEAD, 0.36, 76, 0.22, 104),  # E5
        n(LEAD, 0.60, 73, 0.40, 100),  # C#5
        n(BASS, 0.00, 45, 0.85, 70),  # A2
    ),
    "Fourth": (
        n(ORGAN, 0.00, 60, 1.05, 84),  # C4
        n(ORGAN, 0.00, 64, 1.05, 80),  # E4
        n(ORGAN, 0.00, 67, 1.05, 76),  # G4
        n(LEAD, 0.06, 72, 0.16, 108),  # C5
        n(LEAD, 0.24, 76, 0.16, 110),  # E5
        n(LEAD, 0.42, 79, 0.48, 114),  # G5
        n(BASS, 0.00, 36, 0.70, 86),
        n(GTR, 0.00, 48, 0.80, 74),  # C3
    ),
    "New Year": (
        n(ORGAN, 0.00, 67, 1.08, 78),  # G4
        n(LEAD, 0.06, 74, 0.20, 104),  # D5
        n(LEAD, 0.28, 79, 0.22, 110),  # G5
        n(LEAD, 0.52, 76, 0.48, 108),  # E5
        n(BASS, 0.00, 43, 0.80, 80),  # G2
        n(GTR, 0.18, 59, 0.50, 66),  # B3
    ),
    "Thanksgiving": (
        n(BASS, 0.00, 43, 1.00, 84),  # G2
        n(ORGAN, 0.00, 55, 1.10, 82),  # G3
        n(ORGAN, 0.00, 62, 1.10, 74),  # D4
        n(LEAD, 0.12, 71, 0.28, 104),  # B4
        n(LEAD, 0.46, 67, 0.50, 98),  # G4
        n(GTR, 0.08, 50, 0.70, 64),  # D3
    ),
    "Easter": (
        n(ORGAN, 0.00, 65, 1.10, 80),  # F4
        n(ORGAN, 0.00, 69, 1.10, 72),  # A4
        n(LEAD, 0.08, 69, 0.22, 100),  # A4
        n(LEAD, 0.32, 72, 0.22, 104),  # C5
        n(LEAD, 0.56, 77, 0.46, 110),  # F5
        n(BASS, 0.00, 41, 0.85, 74),  # F2
    ),
    "Valentine": (
        n(ORGAN, 0.00, 57, 1.10, 82),  # A3
        n(ORGAN, 0.00, 61, 1.10, 76),  # C#4
        n(LEAD, 0.12, 73, 0.30, 108),  # C#5
        n(LEAD, 0.48, 69, 0.50, 100),  # A4
        n(BASS, 0.00, 45, 0.90, 70),
    ),
    "Patrick": (
        n(ORGAN, 0.00, 55, 1.08, 80),  # G3
        n(ORGAN, 0.00, 59, 1.08, 72),  # B3
        n(LEAD, 0.08, 71, 0.16, 104),  # B4
        n(LEAD, 0.26, 74, 0.16, 108),  # D5
        n(LEAD, 0.44, 67, 0.48, 100),  # G4
        n(BASS, 0.00, 43, 0.80, 78),
        n(GTR, 0.10, 50, 0.45, 62),  # D3
    ),
}


def trim_sting(stereo):
    n = int(SECONDS * rr.SR)
    if len(stereo) < n:
        pad = np.zeros((n - len(stereo), 2), dtype=np.float32)
        stereo = np.vstack((stereo, pad))
    stereo = stereo[:n].copy()
    fade = max(1, int(rr.SR * 0.04))
    ramp = np.linspace(1, 0, fade, dtype=np.float32)
    stereo[-fade:, 0] *= ramp
    stereo[-fade:, 1] *= ramp
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo *= np.float32(0.86 / peak)
    return np.clip(stereo, -1, 1)


def encode(wav, m4a, title):
    subprocess.run(
        [
            str(FFMPEG),
            "-y",
            "-i",
            str(wav),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-metadata",
            f"title={title}",
            "-metadata",
            "album=Terminal ready",
            "-metadata",
            f"comment=Grok open sting {title}. Red Line kit. Not a playlist track.",
            str(m4a),
        ],
        check=True,
        cwd="/tmp",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def write_sting(name, wav):
    title = f"Ready {name}"
    notes = list(STINGS[name])
    stereo = trim_sting(rr.render(notes, VOICES))
    rr.write_wav(wav, stereo)
    logic = LOGIC / f"{title}.m4a"
    tracks = TRACK_DIR / f"{title}.m4a"
    LOGIC.mkdir(parents=True, exist_ok=True)
    TRACK_DIR.mkdir(parents=True, exist_ok=True)
    encode(wav, logic, title)
    shutil.copyfile(logic, tracks)
    subprocess.run(
        ["/usr/bin/xattr", "-c", str(logic), str(tracks)],
        cwd="/tmp",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"wrote {logic} {len(stereo) / rr.SR:.2f}s", flush=True)
    return logic


def main():
    names = list(MONTHS + RARES)
    if len(sys.argv) > 1:
        names = [" ".join(sys.argv[1:]).strip()]
        if names[0] not in STINGS:
            raise SystemExit("unknown ready name: " + names[0])
    wav = Path("/tmp/ready-nick.wav")
    for name in names:
        write_sting(name, wav)


if __name__ == "__main__":
    main()
