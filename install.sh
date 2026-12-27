#!/bin/sh
# Install for the current user only. No root needed.
set -eu
src=$(cd "$(dirname "$0")" && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}
bin=$HOME/.local/bin

/usr/bin/env python3 -c 'import PyQt5.QtWidgets' 2>/dev/null ||
    { echo "Missing PyQt5. See the README for your distro's package."; exit 1; }
for tool in yt-dlp ffmpeg setsid; do
    command -v "$tool" >/dev/null || echo "Warning: $tool is not installed."
done

install -Dm755 "$src/grabjar.py" "$bin/grabjar"
install -Dm644 "$src/data/grabjar.svg" \
    "$data/icons/hicolor/scalable/apps/grabjar.svg"
mkdir -p "$data/applications"
sed "s|@BIN@|$bin/grabjar|" "$src/data/grabjar.desktop" \
    > "$data/applications/grabjar.desktop"
command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true
echo "Installed. Open GrabJar from your app menu."
