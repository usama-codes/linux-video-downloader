import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtCore import QSettings  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import grabjar  # noqa: E402

app = QApplication.instance() or QApplication([])


class Arguments(unittest.TestCase):
    def test_link_is_never_read_as_an_option(self):
        self.assertEqual(grabjar.build_args("-x", "/d")[-2:], ["--", "-x"])

    def test_single_video_by_default(self):
        args = grabjar.build_args("u", "/d")
        self.assertIn("--no-playlist", args)
        self.assertIn("res:1080,vcodec:h264,acodec:aac", args)

    def test_audio_ignores_subtitles(self):
        args = grabjar.build_args("u", "/d", audio=True, quality=128,
                             subtitles=True)
        self.assertIn("128K", args)
        self.assertNotIn("--embed-subs", args)

    def test_playlist_items(self):
        args = grabjar.build_args("u", "/d", playlist=True, items="1-3")
        self.assertIn("--yes-playlist", args)
        self.assertEqual(args[args.index("-I") + 1], "1-3")

    def test_no_sign_in_unless_chosen(self):
        self.assertNotIn("--cookies-from-browser", grabjar.build_args("u", "/d"))

    def test_split_links(self):
        self.assertEqual(grabjar.split_links("a http://x\n https://y -o"),
                         ["http://x", "https://y"])

    def test_item_format(self):
        for good in ("", "3", "1-5,8", "2:4"):
            self.assertTrue(grabjar.valid_items(good), good)
        for bad in ("a", "1-", ",2", "1--2"):
            self.assertFalse(grabjar.valid_items(bad), bad)


class Settings(unittest.TestCase):
    def test_choices_are_remembered(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.ini")
            first = grabjar.Window(QSettings(path, QSettings.IniFormat))
            first.audio.setChecked(True)
            first.quality.setCurrentIndex(first.quality.findData(192))
            first.metadata.setChecked(True)
            first.save()
            first.settings.sync()
            second = grabjar.Window(QSettings(path, QSettings.IniFormat))
            self.assertTrue(second.audio.isChecked())
            self.assertEqual(second.quality.currentData(), 192)
            self.assertTrue(second.metadata.isChecked())


if __name__ == "__main__":
    unittest.main()
