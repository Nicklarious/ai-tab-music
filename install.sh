#!/bin/sh
set -e
HERE="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
UID_NOW="$(id -u)"
SUPPORT="${HOME}/Library/Application Support/AITabMusic"
LOGIC="${HOME}/Music/Logic"
PLIST="${HOME}/Library/LaunchAgents/com.nicklarious.ai-tab-music.plist"
BIN="/usr/local/bin"

mkdir -p "$SUPPORT" "$LOGIC" "$HOME/Library/LaunchAgents"

for song in "$HERE/Music/"*" Background.m4a"; do
  [ -f "$song" ] || continue
  cp "$song" "$LOGIC/"
done

for chime in "$HERE/Music/"Ready*.m4a; do
  [ -f "$chime" ] || continue
  cp "$chime" "$LOGIC/"
done

cp "$HERE/ai-tab-music-play.swift" \
   "$HERE/compose_mains.py" "$HERE/compose_hark.py" \
   "$HERE/compose_jackpot.py" "$HERE/compose_wild_card.py" \
   "$HERE/compose_royal.py" "$HERE/compose_attck.py" \
   "$HERE/compose_ready.py" \
   "$HERE/render_red_line.py" "$SUPPORT/"

if [ ! -w "$BIN" ]; then
  echo "Need write access to $BIN (try sudo ./install.sh)." >&2
  exit 1
fi

cp "$HERE/ai-tab-music" "$BIN/ai-tab-music"
chmod +x "$BIN/ai-tab-music"

swiftc -O -o "$BIN/ai-tab-music-play" "$HERE/ai-tab-music-play.swift" \
  -framework AVFoundation -framework Foundation
chmod +x "$BIN/ai-tab-music-play"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key>
	<string>com.nicklarious.ai-tab-music</string>
	<key>ProgramArguments</key>
	<array>
		<string>/usr/local/bin/ai-tab-music</string>
		<string>watch</string>
	</array>
	<key>RunAtLoad</key>
	<true/>
	<key>KeepAlive</key>
	<dict>
		<key>SuccessfulExit</key>
		<false/>
	</dict>
	<key>ThrottleInterval</key>
	<integer>10</integer>
	<key>LimitLoadToSessionType</key>
	<string>Aqua</string>
	<key>ProcessType</key>
	<string>Interactive</string>
	<key>StandardOutPath</key>
	<string>${SUPPORT}/watch.log</string>
	<key>StandardErrorPath</key>
	<string>${SUPPORT}/watch.err</string>
</dict>
</plist>
EOF

echo "Songs copied to $LOGIC"
echo "Installed $BIN/ai-tab-music and $BIN/ai-tab-music-play"
echo "Wrote $PLIST"
echo "Load with:"
echo "  launchctl bootstrap gui/${UID_NOW} $PLIST"
echo "  ai-tab-music on"
