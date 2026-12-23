"""Walk through the menus with scripted answers."""

import os
import tempfile
import unittest

from migratify.cli import App
from migratify.client import YouTubeMusic
from tests.fakes import FakeApi, song

CSV = "title,artist,duration\nNewest,Band,3:00\nOldest,Band,3:00\nMissing,Band,3:00\n"
CURL = "curl 'https://music.youtube.com' -b '__Secure-3PAPISID=abc'"
CATALOG = [song("new", "Newest", "Band", 180), song("old", "Oldest", "Band", 180)]


class CliTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.write("library.csv", CSV)
        self.api = FakeApi(CATALOG)
        self.output = []

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def exists(self, *parts):
        return os.path.exists(os.path.join(self.root, *parts))

    def start(self, *answers):
        script = iter(answers)
        app = App(root=self.root, ask=lambda _: next(script), say=self.output.append,
                  open_client=lambda _: YouTubeMusic(self.api, sleep=lambda s: None),
                  clipboard=lambda: CURL)
        app.start()
        self.assertEqual(list(script), [], "not every answer was used")
        return "\n".join(self.output)

    def test_liked_songs_end_up_in_the_order_of_the_file(self):
        # language, migrate, first file, all, careful, sign in from clipboard, liked, same order, exit
        text = self.start("2", "1", "1", "1", "1", "", "1", "1", "0")
        self.assertEqual(self.api.liked, ["old", "new"])
        self.assertIn("Вы вошли как Tester", text)
        self.assertTrue(self.exists("data", "browser.json"))
        self.assertFalse(self.exists("data", "browser.json.new"))
        self.assertTrue(self.exists("failed_songs.csv"))

    def test_new_playlist_keeps_the_order_and_is_reused(self):
        self.start("1", "1", "1", "1", "1", "", "2", "Mine", "1", "0")
        self.assertEqual(self.api.playlists["PL1"], ["new", "old"])
        self.start("1", "1", "1", "1", "1", "2", "Mine", "y", "1", "0")
        self.assertEqual(list(self.api.playlists), ["PL1"])
        self.assertEqual(self.api.playlists["PL1"], ["new", "old"])

    def test_dry_run(self):
        self.start("1", "1", "1", "3", "1", "", "0")
        self.assertEqual(self.api.liked, [])
        self.assertTrue(self.exists("data", "dry_run.csv"))

    def test_range_of_rows(self):
        self.start("1", "1", "1", "2", "2-2", "1", "", "1", "1", "0")
        self.assertEqual(self.api.liked, ["old"])

    def test_folder_of_csvs(self):
        os.makedirs(os.path.join(self.root, "csv_batch"))
        self.write(os.path.join("csv_batch", "Road.csv"), CSV)
        self.start("1", "2", "", "1", "", "0")
        self.assertEqual(self.api.playlists["PL1"], ["new", "old"])

    def test_review_adds_the_chosen_track(self):
        self.start("1", "1", "1", "1", "1", "", "1", "1", "0")
        self.api.catalog.append(song("alt", "Missing (Live)", "Band", 180))
        self.start("1", "3", "1", "0")
        self.assertEqual(self.api.liked[-1], "alt")
        self.assertFalse(self.exists("failed_songs.csv"))

    def test_bad_input_keeps_the_menu_running(self):
        self.write("library.csv", "a,b,c\n1,2,3\n")
        text = self.start("1", "9", "1", "1", "0")
        self.assertIn("There is no such option.", text)
        self.assertIn("Cannot find a track title column", text)

    def test_cancel_sign_in(self):
        self.start("1", "4", "0", "0")
        self.assertFalse(self.exists("data", "browser.json"))


if __name__ == "__main__":
    unittest.main()
