"""What has already been migrated, and what still needs the user's attention.

Progress is remembered per track and per destination rather than as a row
number, so editing the CSV, reversing the order or switching files is safe.
"""

import codecs
import csv
import json
import os

LIKED = "liked"


def playlist_destination(playlist_id):
    return f"playlist:{playlist_id}"


class Store:
    def __init__(self, path):
        self.path = str(path)
        self.damaged_backup = None
        self.data = {"done": {}, "review": {}, "playlists": {}, "names": {}}
        if os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as handle:
                    self.data.update(json.load(handle))
            except (ValueError, TypeError, OSError):
                self.damaged_backup = self.path + ".broken"
                os.replace(self.path, self.damaged_backup)
        self._videos = {dest: set(done.values()) for dest, done in self.data["done"].items()}

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        temporary = self.path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, ensure_ascii=False, indent=1)
        os.replace(temporary, self.path)  # never leaves a half-written file

    def is_done(self, destination, key):
        return key in self.data["done"].get(destination, {})

    def has_video(self, destination, video_id):
        return video_id in self._videos.get(destination, ())

    def mark_done(self, destination, key, video_id):
        self.data["done"].setdefault(destination, {})[key] = video_id
        self._videos.setdefault(destination, set()).add(video_id)
        self.drop_review(destination, key)

    def add_review(self, destination, track, reason):
        self.data["review"].setdefault(destination, {})[track.key] = {
            "title": track.title,
            "artists": list(track.artists),
            "duration": track.duration,
            "row": track.row,
            "album": track.album,
            "reason": reason,
        }

    def drop_review(self, destination, key):
        entries = self.data["review"].get(destination, {})
        entries.pop(key, None)
        if not entries:
            self.data["review"].pop(destination, None)

    def review_items(self):
        return [
            (destination, key, entry)
            for destination, entries in self.data["review"].items()
            for key, entry in entries.items()
        ]

    def remember_playlist(self, name, playlist_id):
        self.data["playlists"][name] = playlist_id
        self.data["names"][playlist_destination(playlist_id)] = name

    def name_destination(self, destination, name):
        self.data["names"][destination] = name

    def playlist_for(self, name):
        return self.data["playlists"].get(name)

    def destination_name(self, destination):
        return self.data["names"].get(destination, destination)

    def clear_history(self):
        """Forget what was migrated, so it can be added again."""
        self.data["done"] = {}
        self._videos = {}
        self.save()

    def clear_review(self):
        self.data["review"] = {}
        self.save()

    def reset(self):
        """Forget progress and the review list; playlists stay remembered."""
        self.clear_history()
        self.clear_review()

    @staticmethod
    def _set_aside_old_list(path):
        """1.x kept its own list under the same name: rename it instead of losing it."""
        if not os.path.exists(path):
            return
        with open(path, "rb") as handle:
            if handle.readline().startswith(codecs.BOM_UTF8 + b"Artist,Title,"):
                return
        stem, number = os.path.splitext(path)[0], 1
        while os.path.exists(f"{stem}_old{number}.csv"):
            number += 1
        os.replace(path, f"{stem}_old{number}.csv")

    def export_review(self, path):
        """Write failed_songs.csv, or remove it when nothing is left."""
        self._set_aside_old_list(path)
        items = self.review_items()
        if not items:
            if os.path.exists(path):
                os.remove(path)
            return 0
        with open(path, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["Artist", "Title", "Reason", "Destination"])
            for destination, _, entry in items:
                writer.writerow([", ".join(entry["artists"]), entry["title"],
                                 entry["reason"], self.destination_name(destination)])
        return len(items)
