# AI Tab Music

Shared background playlist while any Terminal tab is running `grok` or `claude`. Extra tabs do not start extra copies. Playback stops when the last of those tabs exits, or when `ai-tab-music off` is set.

The main list is shuffled and the same song never follows itself. **Jackpot** and **Wild Card** share about one play in ten. **Royal** is about one in a hundred. **Attack Upon The Internet** is also about one in a hundred, and only while the Mac has a LAN address.

These are original retro synth-rock sketches in the Red Line kit (rock drums, bass, overdriven guitar, distorted lead, organ). Hark the Herald Angels Sing uses the public-domain Mendelssohn/Cummings melody. Attack's TV-static and dial-up clips are synthesized; they are not Microsoft, Apple, or AOL recordings.

## Needs

- macOS
- Python 3.10+
- Swift (Xcode Command Line Tools) to compile the player
- `ffmpeg` and `numpy` only if you re-render from MIDI

## Install

```bash
./install.sh
```

That copies the songs into `~/Music/Logic`, installs `ai-tab-music` and `ai-tab-music-play` into `/usr/local/bin` (needs write access there), and writes a LaunchAgent plist. It does **not** load the agent. When you want it:

```bash
launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.nicklarious.ai-tab-music.plist
ai-tab-music on
```

## Commands

```bash
ai-tab-music status
ai-tab-music on
ai-tab-music off
ai-tab-music volume 0.28
ai-tab-music music
ai-tab-music music set "Red Line" Royal
ai-tab-music music clear
```

Default volume is 0.28 because system output is often at 100.

## Playlist

Regulars: Red Line, Kitchen Window, Blue Hour, Overpass, Night Shift, Porch Light, Hark the Herald Angels Sing, Tail Lights, Diner, Gravel, Ideas, Showroom, Atrium.

Specials: Jackpot, Wild Card. Rare: Royal. LAN rare: Attack Upon The Internet.

`Music/` in this repo has the live `* Background.m4a` files only.

## License

MIT. Copyright (c) 2026 Nicklarious. See [LICENSE](LICENSE).

## See also

- [Offline Standby](https://github.com/Nicklarious/offline-standby) — local Ollama fallback when the internet drops
- [FitSend](https://github.com/Nicklarious/fitsend)
- [DiscFill](https://github.com/Nicklarious/discfill)
- [SpaceMove](https://github.com/Nicklarious/spacemove)
- [FrameLock](https://github.com/Nicklarious/framelock)
