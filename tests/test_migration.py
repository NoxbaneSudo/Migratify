import os
import tempfile
import unittest

import requests
from ytmusicapi.exceptions import YTMusicServerError

from migratify import engine
from migratify.client import YouTubeMusic
from migratify.matching import rank
from migratify.store import LIKED, Store
from migratify.tracks import Track
from tests.fakes import FakeApi, song

ONE = Track("One", ("Metallica",), 447, 1)
TWO = Track("Two", ("Band",), 200, 2)
CATALOG = [song("v1", "One", "Metallica", 446), song("v2", "Two", "Band", 201)]


def server_error(status):
    return YTMusicServerError(f"Server returned HTTP {status}: x.\n")


class MatchingTests(unittest.TestCase):
    def best(self, track, *results):
        ranked = rank(track, list(results))
        return ranked[0].video_id if ranked and ranked[0].acceptable else None

    def test_prefers_the_studio_version(self):
        track = Track("Numb", ("Linkin Park",), 187)
        self.assertEqual(self.best(
            track,
            song("live", "Numb (Live)", "Linkin Park", 188),
            song("karaoke", "Numb (Karaoke Version)", "Linkin Park", 187),
            song("good", "Numb", "Linkin Park", 186),
        ), "good")

    def test_never_takes_another_version_on_its_own(self):
        track = Track("Numb", ("Linkin Park",), 187)
        self.assertIsNone(self.best(track, song("k", "Numb (Instrumental)", "Linkin Park", 187),
                                    song("s", "Numb (Sped Up)", "Linkin Park", 180)))

    def test_rejects_other_songs_and_ten_hour_loops(self):
        track = Track("Numb", ("Linkin Park",), 187)
        self.assertIsNone(self.best(track, song("x", "In the End", "Linkin Park", 216)))
        self.assertIsNone(self.best(track, song("loop", "Numb", "Linkin Park", 36000)))
        self.assertIsNone(self.best(track, song("other", "Numb", "Marshmello", 157)))

    def test_same_title_and_length_by_someone_else_is_a_cover(self):
        track = Track("Numb", ("Linkin Park",), 187)
        self.assertIsNone(self.best(track, song("c", "Numb", "Peyton Parrish", 189)))
        self.assertIsNone(self.best(track, song("t", "Numb", "Linkin Park Tribute", 187)))
        self.assertIsNone(self.best(Track("Blinding Lights", ("The Weeknd",), 200),
                                    song("h", "Blinding Lights", "Hans", 198),
                                    song("r", "Blinding Lights", "The Retro Weeknd", 113)))

    def test_unknown_length_needs_an_exact_name(self):
        track = Track("Smells Like Teen Spirit", ("Nirvana",), 301)
        live = song("l", "Smells Like Teen Spirit (Del Mar '91)", "Nirvana", None)
        self.assertIsNone(self.best(track, live))
        duet = song("m", "Bohemian Rhapsody", "Queen", None)
        duet["artists"].append({"name": "The Muppets"})
        self.assertIsNone(self.best(Track("Bohemian Rhapsody", ("Queen",), 355), duet))

    def test_decorations_and_transliteration(self):
        self.assertEqual(self.best(Track("Let It Be - Remastered 2009", ("The Beatles",), 243),
                                   song("a", "Let It Be", "The Beatles", 243)), "a")
        self.assertEqual(self.best(Track("Stay (with Justin Bieber)", ("The Kid LAROI", "Justin Bieber"), 141),
                                   song("b", "STAY", "The Kid LAROI", 141)), "b")
        self.assertEqual(self.best(Track("Звезда по имени Солнце", ("Кино",), 225),
                                   song("c", "Звезда по имени Солнце", "Kino", 226)), "c")

    def test_word_in_brackets_is_not_a_version_marker_in_the_name(self):
        self.assertEqual(self.best(Track("Live and Let Die", ("Wings",), 192),
                                   song("a", "Live And Let Die", "Wings", 193)), "a")


class EngineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "data", "state.json")
        self.api = FakeApi(CATALOG)
        self.client = YouTubeMusic(self.api, sleep=lambda _: None)

    def run_migration(self, tracks, destination=LIKED, **options):
        return engine.migrate(tracks, self.client, Store(self.path), destination,
                              sleep=lambda _: None, **options)

    def test_official_track_found_only_without_the_songs_filter(self):
        cover = song("cover", "One", "Someone Else", 447)
        official = song("v1", "One", "Metallica", None)
        video = dict(song("clip", "One", "Metallica", 447), resultType="video")
        self.api.search = lambda query, filter=None: [cover] if filter else [video, official]
        self.run_migration([ONE])
        self.assertEqual(self.api.liked, ["v1"])

    def test_track_missing_from_search_is_taken_from_its_album(self):
        track = Track("Hidden", ("Band",), 200, 1, "Record")
        self.api.albums["MPRE1"] = ("Record", "Band", [song("deep", "Hidden", "Band", 201)])
        self.assertEqual(self.run_migration([track]).added, 1)
        self.assertEqual(self.api.liked, ["deep"])

    def test_second_run_changes_nothing(self):
        self.assertEqual(self.run_migration([ONE, TWO]).added, 2)
        again = self.run_migration([TWO, ONE])
        self.assertEqual((again.added, again.skipped), (0, 2))
        self.assertEqual(self.api.liked, ["v1", "v2"])

    def test_progress_is_separate_for_each_destination(self):
        self.run_migration([ONE])
        playlist = self.client.create_playlist("Mix")
        self.assertEqual(self.run_migration([ONE], f"playlist:{playlist}").added, 1)
        self.assertEqual(self.api.playlists[playlist], ["v1"])

    def test_track_already_in_the_playlist(self):
        playlist = self.client.create_playlist("Mix")
        self.api.playlists[playlist].append("v1")
        summary = self.run_migration([ONE], f"playlist:{playlist}")
        self.assertEqual((summary.added, summary.skipped, summary.errors), (0, 1, 0))

    def test_unmatched_tracks_go_to_review_and_leave_it_once_added(self):
        missing = Track("Zzz", ("Nobody",), 100, 3)
        self.assertEqual(self.run_migration([missing]).review, 1)
        self.assertEqual(len(Store(self.path).review_items()), 1)
        self.api.catalog.append(song("v3", "Zzz", "Nobody", 100))
        self.assertEqual(self.run_migration([missing]).added, 1)
        self.assertEqual(Store(self.path).review_items(), [])

    def test_dry_run_changes_nothing(self):
        summary = self.run_migration([ONE], None, dry_run=True)
        self.assertEqual(summary.found, 1)
        self.assertEqual(self.api.liked, [])
        self.assertFalse(os.path.exists(self.path))

    def test_expired_session_stops_without_losing_progress(self):
        self.api.fail["rate_song"] = [None] * 0 + [server_error(401)]
        summary = self.run_migration([ONE, TWO])
        self.assertEqual((summary.stopped, summary.added, summary.errors), ("session", 0, 0))
        self.assertEqual(self.run_migration([ONE, TWO]).added, 2)

    def test_temporary_failures_are_retried(self):
        self.api.fail["search"] = [requests.ConnectionError(), server_error(503)]
        self.assertEqual(self.run_migration([ONE]).added, 1)

    def test_rate_limit_and_offline_stop_the_run(self):
        self.api.fail["search"] = [server_error(429)] * 4
        self.assertEqual(self.run_migration([ONE]).stopped, "blocked")
        self.api.fail["search"] = [requests.Timeout()] * 4
        self.assertEqual(self.run_migration([ONE]).stopped, "offline")

    def test_dialog_instead_of_a_like_is_not_counted(self):
        self.api.rate_song = lambda *_: {"actions": [{"showEngagementPanelEndpoint": {}}]}
        summary = self.run_migration([ONE])
        self.assertEqual((summary.stopped, summary.added), ("blocked", 0))

    def test_repeated_errors_stop_the_run(self):
        self.api.fail["search"] = [KeyError("contents")] * 20
        tracks = [Track(f"T{i}", ("A",), 100, i) for i in range(20)]
        summary = self.run_migration(tracks)
        self.assertEqual((summary.stopped, summary.errors), ("errors", engine.MAX_ERRORS_IN_A_ROW))

    def test_ctrl_c_saves_progress(self):
        self.api.fail["rate_song"] = []
        original = self.api.rate_song

        def interrupt_on_second(video_id, rating):
            if self.api.liked:
                raise KeyboardInterrupt
            return original(video_id, rating)

        self.api.rate_song = interrupt_on_second
        self.assertEqual(self.run_migration([ONE, TWO]).stopped, "user")
        self.assertTrue(Store(self.path).is_done(LIKED, ONE.key))

    def test_failed_list_from_1x_is_kept_and_our_own_is_removed_when_empty(self):
        folder = os.path.dirname(os.path.dirname(self.path))
        path = os.path.join(folder, "failed_songs.csv")
        with open(path, "w") as handle:
            handle.write("Track Index,Query,Reason\n1,x,y\n")
        store = Store(self.path)
        store.add_review(LIKED, ONE, "no match")
        self.assertEqual(store.export_review(path), 1)
        store.drop_review(LIKED, ONE.key)
        self.assertEqual(store.export_review(path), 0)
        self.assertEqual(sorted(os.listdir(folder)), ["failed_songs_old1.csv"])
        with open(os.path.join(folder, "failed_songs_old1.csv")) as handle:
            self.assertIn("1,x,y", handle.read())

    def test_damaged_progress_file_is_set_aside(self):
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w") as handle:
            handle.write("{broken")
        store = Store(self.path)
        self.assertTrue(os.path.exists(store.damaged_backup))


if __name__ == "__main__":
    unittest.main()
