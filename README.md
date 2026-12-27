# GrabJar

A small Linux window for [yt-dlp](https://github.com/yt-dlp/yt-dlp). Paste a link,
pick Video or MP3, press Download.

![GrabJar](docs/screenshot.png)

## Features

- MP4 video from 360p to 4K, or MP3 from 128 to 320 kbps
- Whole playlists, or selected items such as `1-5,8`
- Queue several links; paste or drag them in
- Subtitles, title and cover picture, sponsor segment removal
- Optional browser sign-in for sites that ask for one
- Choose the save folder; your choices are remembered

## Requirements

Python 3, PyQt5, ffmpeg and a recent yt-dlp. YouTube also needs a JavaScript
runtime (Deno, Node or Bun).

| Distro | Command |
|---|---|
| Fedora | `sudo dnf install python3-qt5 ffmpeg-free yt-dlp` |
| Debian, Ubuntu | `sudo apt install python3-pyqt5 ffmpeg yt-dlp` |
| Arch | `sudo pacman -S python-pyqt5 ffmpeg yt-dlp deno` |

Distro copies of yt-dlp can be old and stop working with some sites. If so, use the
[latest release](https://github.com/yt-dlp/yt-dlp#installation).

Tested on Fedora with KDE. The Debian, Ubuntu and Arch commands are untested.

## Install

```sh
git clone https://github.com/usama-codes/grabjar.git
cd grabjar
./install.sh
```

To remove it, run `./uninstall.sh`. To run without installing:
`python3 grabjar.py`.

## Problems

- **"Sign in to confirm you're not a bot"**: wait a minute and retry, or choose a
  browser under *More options*. The site then sees your account and may restrict
  it for heavy downloading.
- **A site stopped working**: update yt-dlp first.

## Tests

```sh
python3 -m unittest discover -s tests
```

## Legal

Download only what you have the right to save, and follow each site's terms.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
