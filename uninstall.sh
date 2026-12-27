#!/bin/sh
set -eu
data=${XDG_DATA_HOME:-$HOME/.local/share}
rm -f "$HOME/.local/bin/grabjar" \
    "$data/applications/grabjar.desktop" \
    "$data/icons/hicolor/scalable/apps/grabjar.svg"
echo "Removed. Your downloads and settings were kept."
