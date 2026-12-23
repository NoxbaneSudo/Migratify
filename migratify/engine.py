"""The migration itself. No printing and no input, so any interface can drive it."""

import csv
import os
import time
from dataclasses import dataclass

from . import matching
from .client import Blocked, Offline, SessionExpired
from .store import LIKED

MAX_ERRORS_IN_A_ROW = 5
SAVE_EVERY = 10


@dataclass
class Outcome:
    track: object
    status: str  # added, found, skipped, review, error
    match: matching.Candidate = None
    detail: str = ""


@dataclass
class Summary:
    total: int = 0
    added: int = 0
    found: int = 0
    skipped: int = 0
    review: int = 0
    errors: int = 0
    stopped: str = None  # user, session, blocked, offline, errors

    @property
    def processed(self):
        return self.added + self.found + self.skipped + self.review + self.errors


def find_match(client, track, smart=True):
    """Return (chosen candidate or None, all candidates best first)."""
    seen = {}
    for query, songs_only in matching.search_plan(track):
        results = client.search(query, songs_only)
        if not smart:
            usable = matching.usable(results)
            if usable:
                first = matching.evaluate(track, usable[0])
                return first, [first]
            continue
        for candidate in matching.rank(track, results):
            known = seen.get(candidate.video_id)
            if known is None or (candidate.duration and not known.duration):
                seen[candidate.video_id] = candidate
        if any(matching.is_convincing(track, c) for c in seen.values()):
            break
    else:  # search did not settle it: look on the album itself
        if smart and track.album and track.artists:
            for candidate in matching.rank(track, client.album_tracks(track)):
                seen[candidate.video_id] = candidate
    ranked = matching.best_first(seen.values())
    best = ranked[0] if ranked and ranked[0].acceptable else None
    return best, ranked


def add_to(client, destination, video_id):
    """Put a video into a destination; False if it was already there."""
    if destination == LIKED:
        client.like(video_id)
        return True
    return client.add_to_playlist(destination.split(":", 1)[1], video_id)


def _migrate_one(client, store, track, destination, smart, dry_run):
    if not dry_run and store.is_done(destination, track.key):
        store.drop_review(destination, track.key)
        return Outcome(track, "skipped")

    match, ranked = find_match(client, track, smart)
    if match is None:
        reason = "not sure" if ranked else "not found"
        if not dry_run:
            store.add_review(destination, track, reason)
        return Outcome(track, "review", ranked[0] if ranked else None, reason)
    if dry_run:
        return Outcome(track, "found", match)

    already = store.has_video(destination, match.video_id)
    added = not already and add_to(client, destination, match.video_id)
    store.mark_done(destination, track.key, match.video_id)
    return Outcome(track, "added" if added else "skipped", match)


def ordered(tracks, destination, reverse=False):
    """Order to process tracks in, so the destination ends up like the file.

    Liked Songs shows the latest addition first and a playlist shows it last,
    so the same result needs opposite directions.
    """
    return tracks[::-1] if (destination == LIKED) != reverse else list(tracks)


def remembered_playlist(client, store, name):
    """Id of the playlist Migratify made for this name, if it still exists."""
    known = store.playlist_for(name)
    if known and any(p.get("playlistId") == known for p in client.playlists()):
        return known
    return None


def write_dry_report(path, outcomes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Source", "Status", "Match", "Link"])
        for outcome in outcomes:
            match = outcome.match
            writer.writerow([
                outcome.track.label, outcome.status,
                f"{', '.join(match.artists)} - {match.title}" if match else outcome.detail,
                f"https://music.youtube.com/watch?v={match.video_id}" if match else "",
            ])


def migrate(tracks, client, store, destination, *, smart=True, dry_run=False,
            on_outcome=None, should_stop=lambda: False, pause=0.5, sleep=time.sleep):
    summary = Summary(total=len(tracks))
    errors_in_a_row = 0
    try:
        for index, track in enumerate(tracks, start=1):
            if should_stop():
                summary.stopped = "user"
                break
            try:
                outcome = _migrate_one(client, store, track, destination, smart, dry_run)
                errors_in_a_row = 0
            except SessionExpired:
                summary.stopped = "session"
                break
            except Blocked:
                summary.stopped = "blocked"
                break
            except Offline:
                summary.stopped = "offline"
                break
            except Exception as error:  # one odd track must not end the run
                errors_in_a_row += 1
                detail = f"{type(error).__name__}: {error}"
                if not dry_run:
                    store.add_review(destination, track, detail)
                outcome = Outcome(track, "error", detail=detail)

            counter = "errors" if outcome.status == "error" else outcome.status
            setattr(summary, counter, getattr(summary, counter) + 1)
            if on_outcome:
                on_outcome(outcome)
            if errors_in_a_row >= MAX_ERRORS_IN_A_ROW:
                summary.stopped = "errors"
                break
            if not dry_run:
                if index % SAVE_EVERY == 0:
                    store.save()
                if outcome.status == "added":
                    sleep(pause)
    except KeyboardInterrupt:
        summary.stopped = "user"
    finally:
        if not dry_run:
            store.save()
    return summary
