import json
import os
import tempfile
import unittest

from migratify.auth import AuthError, parse_headers, save_auth
from migratify.tracks import CsvError, parse_csv, read_csv

EXPORTIFY = (
    '"Track URI","Track Name","Artist URI(s)","Artist Name(s)","Album URI","Album Name",'
    '"Album Artist URI(s)","Album Artist Name(s)","Album Release Date","Album Image URL",'
    '"Disc Number","Track Number","Track Duration (ms)"\n'
    '"spotify:track:1","Группа крови","spotify:artist:1","Кино","","","","","","","1","1","285000"\n'
    '"spotify:track:2","EARFQUAKE","spotify:artist:2","Tyler\\, The Creator, Playboi Carti",'
    '"","","","","","","1","2","190000"\n'
)

COOKIE = "SID=abc; __Secure-3PAPISID=xyz/123; OTHER=1"


class CsvTests(unittest.TestCase):
    def test_exportify(self):
        first, second = parse_csv(EXPORTIFY)
        self.assertEqual((first.title, first.artists, first.duration), ("Группа крови", ("Кино",), 285))
        self.assertEqual(second.artists, ("Tyler, The Creator", "Playboi Carti"))

    def test_exportify_in_an_unknown_language(self):
        lines = EXPORTIFY.split("\n")
        lines[0] = ",".join(f"col{i}" for i in range(13))
        track = parse_csv("\n".join(lines))[0]
        self.assertEqual((track.title, track.artist, track.duration), ("Группа крови", "Кино", 285))

    def test_excel_file_with_bom_and_semicolons(self):
        tracks = parse_csv("Title;Artist;Duration\nSong;Band;3:05\n")
        self.assertEqual((tracks[0].title, tracks[0].artist, tracks[0].duration), ("Song", "Band", 185))

    def test_windows_1251_and_utf8_bom(self):
        for encoding in ("cp1251", "utf-8-sig", "utf-16"):
            with tempfile.TemporaryDirectory() as folder:
                path = os.path.join(folder, "a.csv")
                with open(path, "w", encoding=encoding) as handle:
                    handle.write("Track name,Artist name\nПачка сигарет,Кино\n")
                self.assertEqual(read_csv(path)[0].title, "Пачка сигарет", encoding)

    def test_row_numbers_survive_blank_titles(self):
        tracks = parse_csv("title,artist\nA,x\n,y\nC,z\n")
        self.assertEqual([t.row for t in tracks], [1, 3])

    def test_errors(self):
        for text, code in (("", "empty"), ("a,b,c\n1,2,3\n", "no_columns"), ("title,artist\n", "no_tracks")):
            with self.assertRaises(CsvError) as caught:
                parse_csv(text)
            self.assertEqual(caught.exception.code, code, text)


class AuthTests(unittest.TestCase):
    def check(self, text):
        headers = parse_headers(text)
        self.assertEqual(headers["cookie"], COOKIE)
        self.assertIn("SAPISIDHASH", headers["authorization"])
        self.assertEqual(headers["x-goog-authuser"], "0")
        return headers

    def test_bash_curl_from_chrome(self):
        self.check(
            "curl 'https://music.youtube.com/youtubei/v1/browse' \\\n"
            "  -H 'accept: */*' \\\n"
            f"  -b '{COOKIE}' \\\n"
            "  --data-raw '{\"context\":{}}'"
        )

    def test_bash_ansi_quoting_and_cookie_header(self):
        headers = self.check(
            f"curl 'https://x' -H 'cookie: {COOKIE}' -H $'x-title: it\\'s \\u0021' "
            "-H 'authorization: SAPISIDHASH 1_2'"
        )
        self.assertEqual(headers["x-title"], "it's !")
        self.assertEqual(headers["authorization"], "SAPISIDHASH 1_2")

    def test_cmd_curl(self):
        headers = self.check(
            'curl ^"https://music.youtube.com/browse^" ^\r\n'
            '  -H ^"sec-ch-ua: ^\\^"Chromium^\\^";v=^\\^"1^\\^"^" ^\r\n'
            f'  -b ^"{COOKIE}^"'
        )
        self.assertEqual(headers["sec-ch-ua"], '"Chromium";v="1"')

    def test_raw_headers(self):
        self.check(f":authority: music.youtube.com\ncookie: {COOKIE}\nx-goog-authuser: 0\n")
        self.check(f"cookie:\n{COOKIE}\naccept:\n*/*\n")

    def test_rejected_input(self):
        cases = {
            "": "empty",
            "https://music.youtube.com/": "url",
            "$session = New-Object X\nInvoke-WebRequest": "powershell",
            'fetch("https://x", {});': "fetch",
            "hello": "no_headers",
            "curl 'https://x' -H 'accept: */*'": "no_cookie",
            "curl 'https://x' -b 'VISITOR=1'": "not_logged_in",
        }
        for text, code in cases.items():
            with self.assertRaises(AuthError) as caught:
                parse_headers(text)
            self.assertEqual(caught.exception.code, code, text)

    def test_saved_file_is_what_ytmusicapi_expects(self):
        from ytmusicapi.auth.auth_parse import determine_auth_type, parse_auth_str
        from ytmusicapi.auth.types import AuthType

        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data", "browser.json")
            save_auth(parse_headers(f"curl 'https://x' -b '{COOKIE}'"), path)
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["cookie"], COOKIE)
            self.assertEqual(determine_auth_type(parse_auth_str(path)[0]), AuthType.BROWSER)


if __name__ == "__main__":
    unittest.main()
