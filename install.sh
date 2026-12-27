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

install -Dm755 "$src/linux_video_downloader.py" "$bin/linux-video-downloader"
install -Dm644 "$src/data/linux-video-downloader.svg" \
    "$data/icons/hicolor/scalable/apps/linux-video-downloader.svg"
mkdir -p "$data/applications"
sed "s|@BIN@|$bin/linux-video-downloader|" "$src/data/linux-video-downloader.desktop" \
    > "$data/applications/linux-video-downloader.desktop"
command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true
echo "Installed. Open Linux Video Downloader from your app menu."
