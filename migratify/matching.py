"""Deciding which search result, if any, is the track we are looking for."""

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

# A result must carry the same version markers as the source track, otherwise
# it is a different recording and is never accepted without the user's say-so.
VERSION_TAGS = {
    "karaoke": r"karaoke|караоке",
    "instrumental": r"instrumental|инструментал|минус",
    "cover": r"\bcover\b|кавер",
    "remix": r"remix|ремикс",
    "live": r"\blive\b|концерт",
    "acoustic": r"acoustic|акустик",
    "nightcore": r"nightcore",
    "sped up": r"sped[\s-]*up|speed[\s-]*up",
    "slowed": r"slowed",
    "reverb": r"reverb",
    "8d": r"\b8d\b",
    "demo": r"\bdemo\b",
}

# Suffixes that do not change which recording it is.
_NOISE = (r"remaster|\bfeat\b|\bft\.|\bfrom\b|\bmono\b|\bstereo\b"
          r"|single version|album version|radio edit|[\(\[]\s*with\b")
_BRACKETS = re.compile(r"[\(\[]([^\)\]]*)[\)\]]")
_DASH = re.compile(r"\s[-–—]\s")

_CYRILLIC = dict(zip(
    "абвгдежзийклмнопрстуфхцчшщъыьэюя",
    ("a b v g d e zh z i y k l m n o p r s t u f kh ts ch sh shch _ y _ e yu ya").split(),
))


@dataclass
class Candidate:
    video_id: str
    title: str
    artists: tuple
    duration: int = None
    score: float = 0.0
    acceptable: bool = False


def normalize(text):
    text = (text or "").casefold().replace("ё", "е").replace("&", " and ")
    chars = []
    for char in text:
        base = unicodedata.normalize("NFKD", char)[:1]
        chars.append(base if base.isascii() else char)  # é -> e, but keep й
    cleaned = " ".join(re.sub(r"[^\w\s]|_", " ", "".join(chars)).split())
    return cleaned or text.strip()


def transliterate(text):
    return "".join(_CYRILLIC.get(c, c) for c in text).replace("_", "")


def _extras(title):
    """The parts of a title where version markers live: brackets and ' - ' tails."""
    return _BRACKETS.findall(title) + _DASH.split(_BRACKETS.sub(" ", title))[1:]


def version_tags(title):
    extras = " ".join(_extras(title)).casefold()
    tags = {name for name, pattern in VERSION_TAGS.items() if re.search(pattern, extras)}
    part = re.search(r"\b(?:part|pt\.?|часть)\s*(\d+|[ivx]+)\b", title.casefold())
    if part:
        tags.add(f"part {part.group(1)}")
    return tags


def _strip_noise(title):
    """Drop remaster/feat decorations but keep what names a distinct version."""
    title = _BRACKETS.sub(lambda m: " " if re.search(_NOISE, m.group(0), re.I) else m.group(0), title)
    head, *tails = _DASH.split(title)
    kept = [tail for tail in tails if not re.search(_NOISE, tail, re.I)]
    result = " - ".join([head, *kept])
    result = re.sub(r"\s(feat|ft)\.\s.*$", "", result, flags=re.I)
    return " ".join(result.split()) or title


def base_title(title):
    """Title without any decorations, used for comparing names."""
    stripped = _BRACKETS.sub(" ", _strip_noise(title))
    parts = _DASH.split(stripped)
    if len(parts) > 1 and version_tags(" - ".join(["x", *parts[1:]])):
        stripped = parts[0]
    return normalize(stripped) if stripped.strip() else normalize(title)


def _ratio(a, b):
    if not a or not b:
        return 0.0
    direct = SequenceMatcher(None, a, b).ratio()
    return max(direct, SequenceMatcher(None, transliterate(a), transliterate(b)).ratio())


def _artist_parts(artists):
    parts = set()
    for artist in artists:
        parts.add(normalize(artist))
        parts.update(normalize(p) for p in re.split(r",|&|\sfeat\.?\s|\sft\.\s|\sx\s", artist) if p.strip())
    parts.discard("")
    return parts


def artist_similarity(source, found):
    best = 0.0
    for a in _artist_parts(source):
        for b in _artist_parts(found):
            ratio = _ratio(a, b)
            # "Ye" vs "Ye Ye" is noise, "Кино" inside "Группа Кино" is not.
            if min(len(a), len(b)) >= 4 and (f" {a} " in f" {b} " or f" {b} " in f" {a} "):
                ratio = max(ratio, 0.9)
            best = max(best, ratio)
    return best


def _duration_score(diff):
    if diff is None:
        return 0.5
    for limit, score in ((3, 1.0), (10, 0.8), (30, 0.4), (90, 0.1)):
        if diff <= limit:
            return score
    return 0.0


def evaluate(track, result):
    """Turn one ytmusicapi search result into a scored Candidate."""
    found_title = result.get("title") or ""
    artists = tuple(a["name"] for a in result.get("artists") or [] if a.get("name"))
    duration = result.get("duration_seconds")
    candidate = Candidate(result["videoId"], found_title, artists, duration)

    title = _ratio(base_title(track.title), base_title(found_title))
    artist = artist_similarity(track.artists, artists) if track.artists else None
    diff = abs(duration - track.duration) if duration and track.duration else None
    same_version = version_tags(track.title) == version_tags(found_title)

    # Words the found title has and ours lacks: "(Del Mar '91)", a subtitle...
    extra_words = (set(normalize(_strip_noise(found_title)).split())
                   - set(normalize(_strip_noise(track.title)).split()))
    extra_artists = bool(track.artists) and any(
        artist_similarity(track.artists, (name,)) < 0.8 for name in artists)

    candidate.score = (0.45 * title + 0.35 * (0.7 if artist is None else artist)
                       + 0.2 * _duration_score(diff) - (0 if same_version else 0.3)
                       - (0.05 if extra_words else 0) - (0.05 if extra_artists else 0))

    if not same_version or (diff is not None and diff > 90):
        return candidate
    if artist is None:
        candidate.acceptable = title >= 0.85 and (diff is None or diff <= 10)
    elif not _is_imitator(track.artists, artists):
        # A matching title and length are not enough: covers copy both.
        exact_length = diff is not None and diff <= 3
        candidate.acceptable = artist >= 0.8 and (title >= 0.75 or (title >= 0.6 and exact_length))
    # With no length to check against, the names have to be exactly ours.
    if diff is None and track.duration and (extra_words or extra_artists):
        candidate.acceptable = False
    return candidate


def _is_imitator(source, found):
    """'Metallica Tribute Band' contains the name but is not the artist."""
    words = r"tribute|karaoke|\bcovers?\b|караоке|трибьют"
    return bool(re.search(words, " ".join(found), re.I)) and not re.search(words, " ".join(source), re.I)


def usable(results):
    return [r for r in results if r.get("videoId") and r.get("isAvailable", True)]


def best_first(candidates):
    return sorted(candidates, key=lambda c: (c.acceptable, c.score), reverse=True)


def rank(track, results):
    """All usable results, best first."""
    return best_first(evaluate(track, r) for r in usable(results))


def is_convincing(track, candidate):
    """Good enough to stop searching."""
    if not candidate.acceptable:
        return False
    if not track.duration or not candidate.duration:
        return True
    return abs(track.duration - candidate.duration) <= 10


def same_album(track, result):
    """Is this album search result the album the track comes from?"""
    names = [a["name"] for a in result.get("artists") or [] if a.get("name")]
    return (_ratio(base_title(track.album), base_title(result.get("title") or "")) >= 0.85
            and artist_similarity(track.artists, names) >= 0.8)


def search_plan(track):
    """(query, songs_only) pairs to try in turn.

    YouTube Music often ranks the official recording far down, or returns it
    for one wording and not for another, so one search is not enough.
    """
    main_artist = track.artists[0] if track.artists else ""
    title = _strip_noise(track.title)
    plan = [
        (f"{main_artist} {title}".strip(), True),
        (f"{title} {main_artist}".strip(), True),
        (f"{main_artist} {title} {track.album}".strip(), True),
        (f"{main_artist} {title}".strip(), False),
        (f"{track.artist} {track.title}".strip(), True),
    ]
    return list(dict.fromkeys(plan))
