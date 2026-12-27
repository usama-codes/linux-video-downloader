#!/bin/sh
set -eu
data=${XDG_DATA_HOME:-$HOME/.local/share}
rm -f "$HOME/.local/bin/linux-video-downloader" \
    "$data/applications/linux-video-downloader.desktop" \
    "$data/icons/hicolor/scalable/apps/linux-video-downloader.svg"
echo "Removed. Your downloads and settings were kept."
