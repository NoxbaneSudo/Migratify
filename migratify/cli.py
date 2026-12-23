"""Interactive command line interface."""

import csv
import os
import sys

from colorama import Fore, Style, just_fix_windows_console
from tqdm import tqdm

from . import __version__, engine, session
from .auth import AuthError
from .client import Blocked, Offline, SessionExpired, YouTubeMusic
from .i18n import TEXTS
from .store import LIKED, Store, playlist_destination
from .tracks import CsvError, Track, read_csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_clipboard():
    try:
        import tkinter

        window = tkinter.Tk()
        window.withdraw()
        try:
            return window.clipboard_get()
        finally:
            window.destroy()
    except Exception:  # no tkinter, no display or a non-text clipboard
        return ""


def format_duration(seconds):
    return f"{seconds // 60}:{seconds % 60:02d}" if seconds else "?:??"


class App:
    def __init__(self, root=ROOT, ask=input, say=print, open_client=YouTubeMusic.open,
                 clipboard=read_clipboard):
        self.root = root
        self.ask = ask
        self.say = say
        self.open_client = open_client
        self.clipboard = clipboard
        self.lang = "en"
        self.client = None
        data = os.path.join(root, "data")
        self.auth_path = os.path.join(data, "browser.json")
        self.legacy_auth_path = os.path.join(root, "oauth.json")  # used by 1.x
        self.headers_path = os.path.join(root, "headers.txt")
        self.failed_path = os.path.join(root, "failed_songs.csv")
        self.dry_report_path = os.path.join(data, "dry_run.csv")
        self.batch_dir = os.path.join(root, "csv_batch")
        self.store = Store(os.path.join(data, "state.json"))

    # -- small helpers -------------------------------------------------
    def t(self, key, **values):
        text = TEXTS[self.lang][key]
        return text.format(**values) if values else text

    def color(self, color, text):
        self.say(f"{color}{text}{Style.RESET_ALL}")

    def info(self, key, **values):
        self.say(self.t(key, **values))

    def good(self, key, **values):
        self.color(Fore.GREEN, self.t(key, **values))

    def warn(self, key, **values):
        self.color(Fore.YELLOW, self.t(key, **values))

    def prompt(self, key, **values):
        return self.ask(self.t(key, **values)).strip()

    def choose(self, key, options, default="1"):
        """Ask until one of the options is given; Enter means the default."""
        self.info(key)
        while True:
            answer = self.ask(f"[{default}] > ").strip() or default
            if answer in options:
                return answer
            self.warn("bad_choice")

    def yes(self, key, **values):
        return self.prompt(key, **values).lower() in ("y", "yes", "д", "да")

    # -- sign in -------------------------------------------------------
    def connect(self, path):
        """Open a client from an auth file; True when the session really works."""
        client = self.open_client(path)
        name = client.account_name()
        self.client = client
        self.good("auth_ok", name=name)
        return True

    def try_headers(self, text):
        """Validate pasted text, verify it online and keep it. True on success."""
        try:
            self.client, name = session.sign_in_with(
                text, self.auth_path, self.open_client, lambda: self.info("auth_checking"))
            self.good("auth_ok", name=name)
            return True
        except AuthError as error:
            self.warn(f"auth_{error.code}")
        except Offline:
            self.warn("auth_offline")
        except Exception:
            self.warn("auth_rejected")
        return False

    def sign_in(self, fresh=False):
        if not fresh:
            if self.client:
                return True
            for path in (self.auth_path, self.legacy_auth_path):
                if not os.path.exists(path):
                    continue
                try:
                    return self.connect(path)
                except Offline:
                    self.warn("auth_offline")
                    return False
                except Exception:
                    self.warn("auth_saved_expired")
                    break
        self.client = None

        if os.path.exists(self.headers_path):
            if self.try_headers(session.read_headers_file(self.headers_path)):
                self.info("auth_file_note")
                return True

        while True:
            self.info("auth_help")
            line = self.ask("> ")
            if line.strip() == "0":
                return False
            if not line.strip():
                text = self.clipboard()
            else:
                lines = [line]
                while line:  # a pasted command ends with an empty line
                    line = self.ask("")
                    lines.append(line)
                text = "\n".join(lines)
            if self.try_headers(text):
                return True

    # -- choosing what and where ---------------------------------------
    def load_tracks(self, path):
        try:
            return read_csv(path)
        except CsvError as error:
            self.warn(f"csv_{error.code}", **({"detail": error.detail} if error.detail else {}))
        except (OSError, UnicodeError, csv.Error) as error:
            self.warn("error", detail=error)
        return None

    def pick_csv(self):
        files = sorted(
            name for name in os.listdir(self.root)
            if name.lower().endswith(".csv") and not name.lower().startswith("failed_songs")
        )
        if files:
            self.info("csv_pick")
            for number, name in enumerate(files, start=1):
                self.say(f"{number}. {name}")
        else:
            self.info("csv_howto")
        while True:
            answer = self.prompt("csv_path").strip("\"'& ")
            if answer == "0":
                return None
            if answer.isdigit() and 1 <= int(answer) <= len(files):
                return os.path.join(self.root, files[int(answer) - 1])
            if not answer:
                if files:
                    return os.path.join(self.root, files[0])
                continue
            path = os.path.expanduser(answer)
            if os.path.isfile(path):
                return path
            self.warn("csv_missing", path=answer)

    def playlist_named(self, name):
        """Reuse the playlist Migratify made for this name, or create one."""
        known = engine.remembered_playlist(self.client, self.store, name)
        if known and self.yes("playlist_reuse", name=name):
            return playlist_destination(known)
        playlist_id = self.client.create_playlist(name)
        self.store.remember_playlist(name, playlist_id)
        self.store.save()
        self.good("playlist_created", name=name)
        return playlist_destination(playlist_id)

    def pick_destination(self, csv_name):
        choice = self.choose("dest_menu", {"1", "2", "3"})
        if choice == "1":
            self.store.name_destination(LIKED, self.t("liked_name"))
            return LIKED
        if choice == "2":
            name = self.prompt("playlist_title", default=csv_name) or csv_name
            return self.playlist_named(name)
        playlists = self.client.playlists()
        if not playlists:
            self.warn("playlist_none")
            return None
        for number, item in enumerate(playlists, start=1):
            count = f"  ({item['count']})" if item.get("count") else ""
            self.say(f"{number}. {item.get('title') or '?'}{count}")
        answer = self.prompt("playlist_number")
        if not (answer.isdigit() and 1 <= int(answer) <= len(playlists)):
            return None
        chosen = playlists[int(answer) - 1]
        destination = playlist_destination(chosen["playlistId"])
        self.store.name_destination(destination, chosen.get("title") or destination)
        return destination

    # -- running -------------------------------------------------------
    def run(self, tracks, destination, *, smart, dry_run=False):
        """Migrate with a progress bar and print the summary."""
        outcomes = []
        labels = {"added": Fore.GREEN + "OK", "found": Fore.GREEN + "OK",
                  "skipped": Fore.CYAN + "==", "review": Fore.YELLOW + "??",
                  "error": Fore.RED + "!!"}
        self.info("starting")
        if dry_run:
            self.warn("dry_run")

        with tqdm(total=len(tracks), unit="song", dynamic_ncols=True) as bar:
            def on_outcome(outcome):
                outcomes.append(outcome)
                bar.set_postfix_str(f"{labels[outcome.status]}{Style.RESET_ALL} {outcome.track.title[:25]}")
                bar.update()

            summary = engine.migrate(tracks, self.client, self.store, destination,
                                     smart=smart, dry_run=dry_run, on_outcome=on_outcome)

        values = {name: getattr(summary, name) for name in
                  ("processed", "total", "added", "found", "skipped", "review", "errors")}
        self.good("summary_dry" if dry_run else "summary", **values)
        if dry_run:
            engine.write_dry_report(self.dry_report_path, outcomes)
            self.info("dry_report", path=self.dry_report_path)
        else:
            count = self.store.export_review(self.failed_path)
            if count:
                self.warn("failed_saved", count=count, path=self.failed_path)
        if summary.stopped:
            last_error = next((o.detail for o in reversed(outcomes) if o.status == "error"), "")
            self.warn(f"stopped_{summary.stopped}",
                      **({"detail": last_error} if summary.stopped == "errors" else {}))
            if summary.stopped == "session":
                self.client = None
        return summary

    def migrate_file(self):
        path = self.pick_csv()
        if not path:
            return
        tracks = self.load_tracks(path)
        if not tracks:
            return
        name = os.path.basename(path)
        self.good("csv_loaded", count=len(tracks), name=name)

        mode = self.choose("mode_menu", {"1", "2", "3"})
        if mode == "2":
            first, _, last = self.prompt("range_prompt").partition("-")
            if not (first.strip().isdigit() and last.strip().isdigit()
                    and 1 <= int(first) <= int(last)):
                self.warn("range_bad")
                return
            tracks = [t for t in tracks if int(first) <= t.row <= int(last)]
            if not tracks:
                self.warn("range_bad")
                return
        dry_run = mode == "3"
        smart = self.choose("smart_menu", {"1", "2"}) == "1"

        if not self.sign_in():
            return
        destination = None
        if not dry_run:
            destination = self.pick_destination(os.path.splitext(name)[0])
            if not destination:
                return
            keep_order = self.choose("order_menu", {"1", "2"}) == "1"
            tracks = engine.ordered(tracks, destination, reverse=not keep_order)
        self.run(tracks, destination, smart=smart, dry_run=dry_run)

    def migrate_folder(self):
        os.makedirs(self.batch_dir, exist_ok=True)
        if self.prompt("batch_wait", path=self.batch_dir) == "0":
            return
        files = sorted(f for f in os.listdir(self.batch_dir) if f.lower().endswith(".csv"))
        if not files:
            self.warn("batch_empty")
            return
        smart = self.choose("smart_menu", {"1", "2"}) == "1"
        if not self.sign_in():
            return
        for filename in files:
            tracks = self.load_tracks(os.path.join(self.batch_dir, filename))
            if not tracks:
                continue
            name = os.path.splitext(filename)[0]
            self.info("batch_file", name=name, count=len(tracks))
            # A playlist from an earlier run is continued without asking.
            known = engine.remembered_playlist(self.client, self.store, name)
            if known:
                destination = playlist_destination(known)
            else:
                destination = self.playlist_named(name)
            if self.run(tracks, destination, smart=smart).stopped:
                break

    def review(self):
        items = self.store.review_items()
        if not items:
            self.info("review_none")
            return
        if not self.sign_in():
            return
        try:
            for number, (destination, key, entry) in enumerate(items, start=1):
                track = Track(entry["title"], tuple(entry["artists"]), entry["duration"],
                              entry["row"], entry.get("album", ""))
                self.color(Fore.CYAN, self.t(
                    "review_header", n=number, total=len(items), track=track.label,
                    duration=format_duration(track.duration),
                    destination=self.store.destination_name(destination)))
                candidates = engine.find_match(self.client, track)[1][:5]
                if not candidates:
                    self.info("review_nothing")
                for index, c in enumerate(candidates, start=1):
                    self.say(f"  {index}. {format_duration(c.duration)} | {', '.join(c.artists)} - {c.title}")
                answer = self.prompt("review_prompt").lower()
                if answer == "q":
                    break
                if answer == "d":
                    self.store.drop_review(destination, key)
                elif answer.isdigit() and 1 <= int(answer) <= len(candidates):
                    video_id = candidates[int(answer) - 1].video_id
                    engine.add_to(self.client, destination, video_id)
                    self.store.mark_done(destination, key, video_id)
                    self.good("review_added")
                self.store.save()
        finally:
            self.store.save()
            self.store.export_review(self.failed_path)

    def reset(self):
        if self.yes("reset_confirm"):
            self.store.reset()
            self.store.export_review(self.failed_path)
            self.good("reset_done")

    def main_menu(self):
        actions = {"1": self.migrate_file, "2": self.migrate_folder, "3": self.review,
                   "4": lambda: self.sign_in(fresh=True), "5": self.reset}
        while True:
            choice = self.choose("main_menu", {*actions, "0"})
            if choice == "0":
                return
            try:
                actions[choice]()
            except KeyboardInterrupt:
                self.say("")
                self.warn("stopped_user")
            except SessionExpired:
                self.client = None
                self.warn("stopped_session")
            except Blocked:
                self.warn("stopped_blocked")
            except Offline:
                self.warn("stopped_offline")
            except EOFError:
                raise
            except Exception as error:  # report and stay in the menu
                self.warn("error", detail=f"{type(error).__name__}: {error}")

    def start(self):
        self.color(Fore.GREEN, f"Migratify {__version__}")
        self.say("1. English\n2. Русский")
        self.lang = "ru" if self.ask("> ").strip() == "2" else "en"
        if self.store.damaged_backup:
            self.warn("state_damaged", path=self.store.damaged_backup)
        self.main_menu()
        self.info("bye")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # old consoles can't print every title
    just_fix_windows_console()
    try:
        App().start()
    except (KeyboardInterrupt, EOFError):
        print()
