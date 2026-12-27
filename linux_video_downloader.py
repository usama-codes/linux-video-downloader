#!/usr/bin/env python3
# Linux Video Downloader - a small window around yt-dlp.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Paste a link, pick Video or MP3, press Download."""
import glob
import os
import re
import shutil
import signal
import subprocess
import sys

from PyQt5.QtCore import (QProcess, QProcessEnvironment, QSettings,
                          QStandardPaths, Qt, QUrl)
from PyQt5.QtGui import QDesktopServices, QIcon
from PyQt5.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog,
                             QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QMessageBox,
                             QProgressBar, QPushButton, QRadioButton,
                             QVBoxLayout, QWidget)

VERSION = "1.0.0"

# (label, value). A value of None means the best available.
VIDEO_QUALITY = [("Best", None), ("2160p (4K)", 2160), ("1440p", 1440),
                 ("1080p", 1080), ("720p", 720), ("480p", 480), ("360p", 360)]
AUDIO_QUALITY = [("Best", None), ("320 kbps", 320), ("256 kbps", 256),
                 ("192 kbps", 192), ("128 kbps", 128)]
BROWSERS = ["brave", "chrome", "chromium", "edge", "firefox", "opera",
            "vivaldi"]


def build_args(url, folder, audio=False, quality=1080, playlist=False,
               items="", subtitles=False, language="en", metadata=False,
               sponsorblock=False, browser=None, js_runtime=None):
    """Return the yt-dlp arguments for one download."""
    args = ["--newline", "--progress", "--no-simulate",
            "--progress-template",
            "download:PCT %(progress._percent_str)s|%(progress._speed_str|)s"
            "|%(progress._eta_str|)s",
            "--print",
            "before_dl:TITLE %(playlist_autonumber|)s/%(n_entries|)s %(title)s",
            "-P", folder]
    # A separate name per type and quality, so nothing replaces or blocks a
    # file you already saved.
    name = "%(title).150B [%(id)s]"
    if playlist:
        args += ["--yes-playlist"]
        name = "%(playlist_title|Playlist).100B/%(playlist_index|0)03d " + name
        if items:
            args += ["-I", items]
    else:
        args += ["--no-playlist", "-I", "1"]
    if audio:
        label = "%dk" % quality if quality else "best"
        args += ["-o", name + " (audio %s).%%(ext)s" % label,
                 "-x", "--audio-format", "mp3",
                 "--audio-quality", "%dK" % quality if quality else "0"]
    else:
        res = "res:%d" % quality if quality else "res"
        args += ["-o", name + "%(height& {}p|)s.%(ext)s",
                 "-S", res + ",vcodec:h264,acodec:aac",
                 "--merge-output-format", "mp4", "--remux-video", "mp4"]
        if subtitles:
            args += ["--write-auto-subs",
                     "--sub-langs", language or "en", "--embed-subs"]
    if metadata:
        args += ["--embed-metadata", "--embed-thumbnail"]
    if sponsorblock:
        args += ["--sponsorblock-remove", "sponsor"]
    if browser:
        args += ["--cookies-from-browser", browser]
    if js_runtime:
        args += ["--js-runtimes", js_runtime]
    return args + ["--", url]


def split_links(text):
    """Return the web links in a piece of text."""
    return [word for word in text.split()
            if re.match(r"https?://", word, re.IGNORECASE)]


def valid_items(items):
    return not items or bool(re.fullmatch(r"[0-9]+([-:][0-9]+)?"
                                          r"(,[0-9]+([-:][0-9]+)?)*", items))


def find_program(name):
    """Look on PATH, then in places an app menu launcher often leaves out."""
    extra = [os.path.expanduser("~/.local/bin"),
             os.path.expanduser("~/.deno/bin"),
             os.path.expanduser("~/.bun/bin")]
    extra += sorted(glob.glob(os.path.expanduser(
        "~/.nvm/versions/node/*/bin")), reverse=True)
    path = os.pathsep.join([os.environ.get("PATH", os.defpath)] + extra)
    return shutil.which(name, path=path)


def find_js_runtime(ytdlp):
    """YouTube needs a JavaScript runtime. Return yt-dlp's name for one."""
    try:
        version = subprocess.run([ytdlp, "--version"], capture_output=True,
                                 text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if version < "2025.11.12":  # older releases do not know --js-runtimes
        return None
    for name in ("deno", "node", "bun"):
        path = find_program(name)
        if path:
            return name + ":" + path
    return None


class Window(QWidget):
    def __init__(self, settings=None):
        super().__init__()
        self.settings = settings or QSettings("linux-video-downloader",
                                              "linux-video-downloader")
        self.ytdlp = find_program("yt-dlp")
        self.js_runtime = find_js_runtime(self.ytdlp) if self.ytdlp else None
        self.queue = []      # jobs waiting: (list row, arguments, folder)
        self.current = None  # the job running now
        self.setWindowTitle("Linux Video Downloader")
        self.setMinimumWidth(520)
        self.setAcceptDrops(True)
        self.build_ui()
        self.restore()

        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONIOENCODING", "utf-8")
        self.proc.setProcessEnvironment(env)
        self.proc.readyRead.connect(self.read)
        self.proc.finished.connect(self.done)

        missing = [n for n, found in (("yt-dlp", self.ytdlp),
                                      ("ffmpeg", find_program("ffmpeg")))
                   if not found]
        if missing:
            self.status.setText("Please install: " + ", ".join(missing))
            self.button.setEnabled(False)

    def build_ui(self):
        self.url = QLineEdit(
            placeholderText="Paste or drop one or more links here")
        self.url.setClearButtonEnabled(True)
        paste = QPushButton("Paste")
        self.video = QRadioButton("Video (MP4)")
        self.audio = QRadioButton("Audio (MP3)")
        self.video.setChecked(True)
        self.quality = QComboBox()
        self.playlist = QCheckBox("Whole playlist")
        self.items = QLineEdit(placeholderText="All, or e.g. 1-5,8")
        self.items.setEnabled(False)
        self.more = QPushButton("More options")
        self.more.setCheckable(True)

        self.subtitles = QCheckBox("Add subtitles to videos")
        self.language = QLineEdit("en")
        self.language.setMaximumWidth(80)
        self.metadata = QCheckBox("Add title, artist and cover picture")
        self.sponsorblock = QCheckBox("Cut out sponsor segments (YouTube)")
        self.browser = QComboBox()
        self.browser.addItem("Don't sign in", None)
        for name in BROWSERS:
            self.browser.addItem("Use my " + name.title() + " sign-in", name)
        self.browser.setToolTip(
            "Helps when a site asks you to sign in. The site sees your "
            "account and may restrict it for heavy downloading.")
        self.folder_label = QLineEdit()
        self.folder_label.setReadOnly(True)
        change = QPushButton("Change...")

        self.options = QWidget()
        form = QFormLayout(self.options)
        form.setContentsMargins(0, 0, 0, 0)
        subs = QHBoxLayout()
        subs.addWidget(self.subtitles)
        subs.addStretch()
        subs.addWidget(QLabel("Language"))
        subs.addWidget(self.language)
        form.addRow(subs)
        form.addRow(self.metadata)
        form.addRow(self.sponsorblock)
        form.addRow("Account", self.browser)
        save = QHBoxLayout()
        save.addWidget(self.folder_label)
        save.addWidget(change)
        form.addRow("Save to", save)
        self.options.hide()

        self.button = QPushButton("Download")
        self.button.setMinimumHeight(40)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setMinimumHeight(40)
        self.stop_button.setEnabled(False)
        self.bar = QProgressBar()
        self.status = QLabel("Ready.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.jobs = QListWidget()
        self.jobs.setMinimumHeight(90)
        self.jobs.hide()
        folder = QPushButton("Open folder")

        link = QHBoxLayout()
        link.addWidget(self.url)
        link.addWidget(paste)
        choice = QHBoxLayout()
        choice.addWidget(self.video)
        choice.addWidget(self.audio)
        choice.addStretch()
        choice.addWidget(QLabel("Quality"))
        choice.addWidget(self.quality)
        playlist = QHBoxLayout()
        playlist.addWidget(self.playlist)
        playlist.addWidget(self.items)
        buttons = QHBoxLayout()
        buttons.addWidget(self.button, 1)
        buttons.addWidget(self.stop_button)
        bottom = QHBoxLayout()
        bottom.addWidget(self.more)
        bottom.addStretch()
        bottom.addWidget(folder)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.addLayout(link)
        layout.addLayout(choice)
        layout.addLayout(playlist)
        layout.addWidget(self.options)
        layout.addLayout(buttons)
        layout.addWidget(self.bar)
        layout.addWidget(self.status)
        layout.addWidget(self.jobs)
        layout.addLayout(bottom)

        self.button.clicked.connect(self.add)
        self.url.returnPressed.connect(self.add)
        self.stop_button.clicked.connect(self.stop)
        self.video.toggled.connect(self.fill_quality)
        self.playlist.toggled.connect(self.items.setEnabled)
        # Tick the box by itself for a link that is clearly a playlist.
        self.url.textChanged.connect(
            lambda text: self.playlist.setChecked("/playlist?" in text))
        self.more.toggled.connect(self.show_options)
        paste.clicked.connect(
            lambda: self.url.setText(
                " ".join(QApplication.clipboard().text().split())))
        change.clicked.connect(self.choose_folder)
        folder.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(self.folder_label.text())))

    # Settings

    def restore(self):
        get = self.settings.value
        self.folder_label.setText(get("folder", "") or
                                  QStandardPaths.writableLocation(
                                      QStandardPaths.DownloadLocation))
        self.audio.setChecked(get("audio", False, type=bool))
        self.fill_quality()
        for key, box in self.checkboxes():
            box.setChecked(get(key, False, type=bool))
        self.language.setText(get("language", "en"))
        self.browser.setCurrentIndex(
            max(0, self.browser.findData(get("browser", ""))))

    def save(self):
        put = self.settings.setValue
        put("folder", self.folder_label.text())
        put("audio", self.audio.isChecked())
        put("audio_quality" if self.audio.isChecked() else "video_quality",
            self.quality.currentData() or 0)
        for key, box in self.checkboxes():
            put(key, box.isChecked())
        put("language", self.language.text())
        put("browser", self.browser.currentData() or "")

    def checkboxes(self):
        return [("subtitles", self.subtitles), ("metadata", self.metadata),
                ("sponsorblock", self.sponsorblock)]

    def fill_quality(self):
        audio = self.audio.isChecked()
        self.quality.clear()
        for label, value in AUDIO_QUALITY if audio else VIDEO_QUALITY:
            self.quality.addItem(label, value)
        saved = self.settings.value(
            "audio_quality" if audio else "video_quality",
            0 if audio else 1080, type=int)
        self.quality.setCurrentIndex(
            max(0, self.quality.findData(saved or None)))

    def show_options(self, shown):
        self.options.setVisible(shown)
        self.adjustSize()

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Save downloads to",
                                                self.folder_label.text())
        if path:
            self.folder_label.setText(path)

    # Drag and drop

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        data = event.mimeData()
        text = (" ".join(u.toString() for u in data.urls())
                if data.hasUrls() else data.text())
        self.url.setText(" ".join(split_links(text)))

    # Queue

    def add(self):
        if not self.button.isEnabled():
            return
        links = split_links(self.url.text())
        if not links:
            self.status.setText("Paste a link that starts with http first.")
            return
        items = self.items.text().replace(" ", "")
        if self.playlist.isChecked() and not valid_items(items):
            self.status.setText("Write playlist items like 1-5,8")
            return
        self.save()
        folder = self.folder_label.text()
        for link in links:
            args = build_args(
                link, folder, audio=self.audio.isChecked(),
                quality=self.quality.currentData(),
                playlist=self.playlist.isChecked(), items=items,
                subtitles=self.subtitles.isChecked(),
                language=self.language.text().strip(),
                metadata=self.metadata.isChecked(),
                sponsorblock=self.sponsorblock.isChecked(),
                browser=self.browser.currentData(),
                js_runtime=self.js_runtime)
            row = QListWidgetItem("Waiting - " + link)
            row.setData(Qt.UserRole, link)
            self.jobs.addItem(row)
            self.queue.append((row, args))
        self.jobs.show()
        self.url.clear()
        if self.current is None:
            self.next_job()

    def next_job(self):
        if not self.queue:
            self.current = None
            self.button.setText("Download")
            self.stop_button.setEnabled(False)
            return
        self.current = self.queue.pop(0)
        row, args = self.current
        self.stopped, self.error, self.buffer = False, "", b""
        self.title, self.started = row.data(Qt.UserRole), 0
        self.bar.setValue(0)
        row.setText("Downloading - " + self.title)
        self.status.setText("Starting...")
        self.button.setText("Add to queue")
        self.stop_button.setEnabled(True)
        # setsid gives yt-dlp its own process group, so Stop also ends ffmpeg.
        self.proc.start("setsid", [self.ytdlp] + args)

    def stop(self):
        """Stop the running download and drop everything still waiting."""
        for row, _ in self.queue:
            row.setText("Cancelled - " + row.data(Qt.UserRole))
        self.queue = []
        if self.proc.state() != QProcess.NotRunning:
            self.stopped = True
            try:
                os.killpg(self.proc.processId(), signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                self.proc.terminate()

    def read(self):
        data = self.buffer + bytes(self.proc.readAll())
        *lines, self.buffer = data.split(b"\n")
        for line in lines:
            self.handle(line.decode(errors="replace").strip())

    def handle(self, text):
        if text.startswith("PCT "):
            percent, speed, eta = (text[4:].split("|") + ["", ""])[:3]
            try:
                self.bar.setValue(int(float(percent.strip().rstrip("%"))))
            except ValueError:
                return
            detail = [speed.strip()]
            if eta.strip() not in ("", "NA", "Unknown"):
                detail.append(eta.strip() + " left")
            self.status.setText(
                self.title + "\n" + ", ".join(d for d in detail if d))
        elif text.startswith("TITLE "):
            position, _, title = text[6:].partition(" ")
            number, _, total = position.partition("/")
            count = "%s of %s: " % (number, total) if number else ""
            self.title = count + title
            self.started += 1
            self.bar.setValue(0)
            self.status.setText(self.title)
        elif text.startswith("ERROR:"):
            self.error = text
        elif text.startswith(("[Merger]", "[ExtractAudio]", "[VideoRemuxer]",
                              "[EmbedSubtitle]", "[Metadata]",
                              "[ModifyChapters]", "[ThumbnailsConvertor]",
                              "[EmbedThumbnail]")):
            self.status.setText(self.title + "\nFinishing...")

    def done(self, code, exit_status):
        row = self.current[0]
        if self.stopped:
            state, message = "Stopped", "Stopped."
        elif code == 0 and exit_status == QProcess.NormalExit:
            self.bar.setValue(100)
            state, message = "Done", "Done. " + self.title
        else:
            state = "Failed"
            if "not a bot" in self.error:
                message = ("The site blocked this try. Wait a minute, or pick "
                           "a browser sign-in under More options.")
            else:
                message = self.error or "Download failed."
            if self.started > 1:
                state = "Some items failed"
        row.setText(state + " - " + self.title)
        row.setToolTip(message)
        self.status.setText(message)
        self.next_job()
        if self.current is None and not self.stopped:
            self.notify(message)

    def notify(self, message):
        if not self.isActiveWindow() and shutil.which("notify-send"):
            QProcess.startDetached(
                "notify-send", ["-a", "Linux Video Downloader", "--",
                                "Linux Video Downloader", message])

    def closeEvent(self, event):
        if self.current is not None:
            answer = QMessageBox.question(
                self, "Linux Video Downloader",
                "A download is still running. Stop it and close?")
            if answer != QMessageBox.Yes:
                event.ignore()
                return
            self.stop()
            self.proc.waitForFinished(3000)
        self.save()
        event.accept()


def main():
    if "--version" in sys.argv:
        print(VERSION)
        return 0
    app = QApplication(sys.argv)
    app.setApplicationName("Linux Video Downloader")
    app.setDesktopFileName("linux-video-downloader")
    app.setWindowIcon(QIcon.fromTheme("linux-video-downloader"))
    window = Window()
    links = split_links(" ".join(sys.argv[1:]))
    window.url.setText(" ".join(links))
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
