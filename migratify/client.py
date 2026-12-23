"""A thin layer over ytmusicapi that retries and tells failures apart."""

import json
import re
import time

import requests
from ytmusicapi import YTMusic
from ytmusicapi.exceptions import YTMusicGatedError, YTMusicServerError
from ytmusicapi.models.content.enums import LikeStatus

from . import matching

RETRY_DELAYS = (2, 5, 15)
AUTO_PLAYLISTS = {"LM", "SE"}  # "Liked Music" and "Episodes for Later"


class SessionExpired(Exception):
    """The cookies no longer work; the user has to copy them again."""


class Blocked(Exception):
    """YouTube Music refuses to perform requests (rate limit or a dialog)."""


class Offline(Exception):
    """The service cannot be reached."""


def _check_write(response):
    """A gated request returns HTTP 200 with a dialog instead of doing the work."""
    actions = response.get("actions") if isinstance(response, dict) else None
    for action in actions or []:
        if "showEngagementPanelEndpoint" in action or "signInEndpoint" in action:
            raise Blocked("YouTube Music showed a dialog instead of performing the action")


class YouTubeMusic:
    def __init__(self, api, sleep=time.sleep):
        self.api = api
        self._sleep = sleep
        self._albums = {}  # many tracks of a library share an album

    @classmethod
    def open(cls, auth_path):
        try:  # the constructor already talks to music.youtube.com
            return cls(YTMusic(str(auth_path)))
        except requests.RequestException as error:
            raise Offline(str(error)) from error

    def _call(self, request, delays=RETRY_DELAYS):
        for attempt in range(len(delays) + 1):
            try:
                return request()
            except YTMusicGatedError as error:
                raise Blocked(str(error)) from error
            except YTMusicServerError as error:
                match = re.search(r"HTTP (\d{3})", str(error))
                status = int(match.group(1)) if match else 0
                if status in (401, 403):
                    raise SessionExpired(str(error)) from error
                if status != 429 and status < 500:
                    raise
                failure, cause = (Blocked if status == 429 else Offline), error
            except (requests.RequestException, json.JSONDecodeError) as error:
                failure, cause = Offline, error
            if attempt < len(delays):
                self._sleep(delays[attempt])
        raise failure(str(cause)) from cause

    def account_name(self):
        """Also proves the session is signed in: search works without it."""
        try:
            return self._call(self.api.get_account_info)["accountName"]
        except (SessionExpired, Offline, Blocked):
            raise
        except Exception as error:  # a signed-out reply has no account block
            raise SessionExpired(str(error)) from error

    def search(self, query, songs_only=True):
        """Songs only: videos and albums are never returned."""
        if songs_only:
            return self._call(lambda: self.api.search(query, filter="songs")) or []
        results = self._call(lambda: self.api.search(query)) or []
        return [r for r in results if r.get("resultType") == "song"]

    def album_tracks(self, track):
        """Tracks of the album the CSV names, or nothing if it can't be found."""
        key = (track.artists[0].casefold(), track.album.casefold())
        if key not in self._albums:
            query = f"{track.artists[0]} {track.album}"
            found = self._call(lambda: self.api.search(query, filter="albums")) or []
            album = next((a for a in found
                          if a.get("browseId") and matching.same_album(track, a)), None)
            tracks = []
            if album:
                page = self._call(lambda: self.api.get_album(album["browseId"]))
                tracks = page.get("tracks") or []
            self._albums[key] = tracks
        return self._albums[key]

    def like(self, video_id):
        _check_write(self._call(lambda: self.api.rate_song(video_id, LikeStatus.LIKE)))

    def add_to_playlist(self, playlist_id, video_id):
        """Return True if added, False if the playlist already had it."""
        response = self._call(lambda: self.api.add_playlist_items(playlist_id, [video_id]))
        if "SUCCEEDED" in str(response.get("status", "") if isinstance(response, dict) else response):
            return True
        _check_write(response)
        if "duplicate" in json.dumps(response, ensure_ascii=False).lower():
            return False
        raise RuntimeError("YouTube Music did not add the track to the playlist")

    def create_playlist(self, title, description="Migrated via Migratify"):
        title = re.sub(r"[<>]", "", title).strip()[:150] or "Migratify"
        # No retries: a lost reply would leave a second playlist behind.
        response = self._call(lambda: self.api.create_playlist(title, description), delays=())
        if not isinstance(response, str):
            raise RuntimeError("YouTube Music did not create the playlist")
        return response

    def playlists(self):
        found = self._call(lambda: self.api.get_library_playlists(limit=None))
        return [p for p in found if p.get("playlistId") not in AUTO_PLAYLISTS]
