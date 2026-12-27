# Linux Video Downloader: a simple yt-dlp GUI

A free, open source video downloader for Linux. Paste a link, pick MP4 video or MP3
audio, and press Download. It is a small desktop app for
[yt-dlp](https://github.com/yt-dlp/yt-dlp), so it works with YouTube and the many other
sites yt-dlp supports, with no terminal commands.

![Linux Video Downloader](docs/screenshot.png)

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
git clone https://github.com/usama-codes/linux-video-downloader.git
cd linux-video-downloader
./install.sh
```

To remove it, run `./uninstall.sh`. To run without installing:
`python3 linux_video_downloader.py`.

## How to

**Download a YouTube video on Linux:** paste the link, choose *Video (MP4)* and a
quality, then press *Download*.

**Save a video as MP3 on Linux:** paste the link, choose *Audio (MP3)* and a
quality, then press *Download*.

**Download a whole playlist:** paste the playlist link and tick *Whole playlist*. To get
only some of it, type the items you want, such as `1-5,8`.

**Download a video with subtitles:** open *More options* and tick *Add subtitles to
videos*.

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
