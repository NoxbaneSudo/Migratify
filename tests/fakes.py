"""A stand-in for ytmusicapi.YTMusic that records what would be changed."""


def song(video_id, title, artist, seconds):
    return {"resultType": "song", "videoId": video_id, "title": title,
            "artists": [{"name": artist}], "duration_seconds": seconds}


class FakeApi:
    def __init__(self, catalog=()):
        self.catalog = list(catalog)
        self.albums = {}  # browseId -> (title, artist, tracks)
        self.liked = []
        self.playlists = {}
        self.titles = {}
        self.fail = {}  # method name -> list of exceptions to raise, one per call

    def _maybe_fail(self, method):
        if self.fail.get(method):
            raise self.fail[method].pop(0)

    def get_account_info(self):
        self._maybe_fail("get_account_info")
        return {"accountName": "Tester"}

    def search(self, query, filter=None):
        self._maybe_fail("search")
        if filter == "albums":
            return [{"browseId": key, "title": title, "artists": [{"name": artist}]}
                    for key, (title, artist, _) in self.albums.items()]
        words = query.casefold().split()
        return [r for r in self.catalog if r["title"].casefold().split()[0] in words]

    def get_album(self, browse_id):
        return {"tracks": self.albums[browse_id][2]}

    def rate_song(self, video_id, rating):
        self._maybe_fail("rate_song")
        self.liked.append(video_id)
        return {"responseContext": {}}

    def create_playlist(self, title, description):
        playlist_id = f"PL{len(self.playlists) + 1}"
        self.playlists[playlist_id] = []
        self.titles[playlist_id] = title
        return playlist_id

    def add_playlist_items(self, playlist_id, video_ids):
        self._maybe_fail("add_playlist_items")
        items = self.playlists[playlist_id]
        if video_ids[0] in items:
            return {"status": "STATUS_FAILED", "actions": [{"text": "Duplicates"}]}
        items.extend(video_ids)
        return {"status": "STATUS_SUCCEEDED"}

    def get_library_playlists(self, limit=None):
        return [{"playlistId": "LM", "title": "Liked Music"}] + [
            {"playlistId": pid, "title": title} for pid, title in self.titles.items()]
