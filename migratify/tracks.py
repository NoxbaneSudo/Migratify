"""Reading tracks from CSV exports (Exportify, TuneMyMusic, Soundiiz, ...)."""

import csv
import io
import re
from dataclasses import dataclass

# Column names, in order of preference. The non-English ones are what Exportify
# writes when its interface is in another language.
TITLE_COLUMNS = (
    "track name", "title", "song", "song name", "track title", "track", "name",
    "название", "трек", "track-name", "nombre de la canción", "nom du titre",
    "nome della traccia", "nummernaam", "nome da faixa", "låtens namn",
    "parça adı", "όνομα κομματιού", "اسم الأغنية", "トラック名", "歌名",
    "曲目名称", "曲目名稱",
)
ARTIST_COLUMNS = (
    "artist name(s)", "artist name", "artists", "artist", "creator",
    "исполнитель", "артист", "künstlername(n)", "nombre(s) del artista",
    "nom(s) de l'artiste", "nome dell'artista", "naam van artiest",
    "nome(s) do artista", "artistens namn", "sanatçı adı",
    "όνομα/τα καλλιτέχνη", "أسماء الفنانين", "アーティスト名", "artist 名",
    "艺人名称", "藝人名稱",
)
ALBUM_COLUMNS = (
    "album name", "album", "альбом", "album-name", "nombre del álbum",
    "nom de l'album", "nome dell'album", "naam van album", "nome do álbum",
    "albumets namn", "albüm adı", "όνομα άλμπουμ", "اسم الألبوم", "アルバム名",
    "專輯名", "专辑名称", "專輯名稱",
)
DURATION_COLUMNS = (
    "track duration (ms)", "duration (ms)", "duration_ms", "time (ms)",
    "duration", "length", "time", "длительность", "track-dauer (ms)",
    "duración de la canción (ms)", "durée du titre (ms)",
    "durata della traccia (ms)", "nummerduur (ms)", "duração da faixa (ms)",
    "låtlängd (ms)", "parça süresi (ms)", "διάρκεια κομματιού (ms)",
    "مدة الأغنية (بالمللي ثانية)", "トラックの長さ（ミリ秒）",
    "曲目時長（毫秒）", "曲目时长（毫秒）", "曲目長度（毫秒）",
)


class CsvError(Exception):
    """code is one of: empty, no_columns, no_tracks."""

    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class Track:
    title: str
    artists: tuple = ()
    duration: int = None  # seconds
    row: int = 0  # 1-based position among the data rows of the CSV
    album: str = ""

    @property
    def artist(self):
        return ", ".join(self.artists)

    @property
    def label(self):
        return f"{self.artist} - {self.title}" if self.artists else self.title

    @property
    def key(self):
        """Identity of a track across runs, independent of its row number."""
        return "|".join((self.artist.casefold(), self.title.casefold(), str(self.duration or "")))


def _decode(data):
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1251", errors="replace")  # Excel on Russian Windows


def _detect_delimiter(text):
    first_line = text.split("\n", 1)[0]

    def columns(delimiter):
        return len(next(csv.reader([first_line], delimiter=delimiter), []))

    return max((",", ";", "\t"), key=columns)


def _find_column(header, names):
    normalized = [h.strip().strip("\ufeff").casefold() for h in header]
    for name in names:
        if name.casefold() in normalized:
            return normalized.index(name.casefold())
    return None


def parse_duration(value, column_name=""):
    """Return seconds from '3:45', '225', '225000' and the like."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        if ":" in value:
            seconds = 0
            for part in value.split(":"):
                seconds = seconds * 60 + int(part)
        else:
            seconds = float(value.replace(",", "."))
            name = column_name.casefold()
            if "ms" in name or "мс" in name or seconds >= 10000:
                seconds /= 1000
        return int(seconds) or None
    except (ValueError, OverflowError):
        return None


def split_artists(value, escaped_commas=False):
    value = (value or "").strip()
    if not value:
        return ()
    # Current Exportify joins artists with ", " and escapes commas inside names.
    if escaped_commas or "\\," in value:
        parts = [p.replace("\\,", ",") for p in re.split(r"(?<!\\),", value)]
    elif ";" in value:
        parts = value.split(";")
    else:
        parts = [value]  # "Tyler, The Creator" must stay whole
    return tuple(p.strip() for p in parts if p.strip())


def parse_csv(text):
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=_detect_delimiter(text))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        raise CsvError("empty")
    header, body = rows[0], rows[1:]

    title_col = _find_column(header, TITLE_COLUMNS)
    artist_col = _find_column(header, ARTIST_COLUMNS)
    duration_col = _find_column(header, DURATION_COLUMNS)
    album_col = _find_column(header, ALBUM_COLUMNS)
    escaped_commas = False

    # Exportify with a header we don't know: recognise it by its Spotify URIs.
    first = body[0] if body else []
    if len(first) >= 13 and first[0].startswith("spotify:") and first[2].startswith("spotify:"):
        escaped_commas = True
        if title_col is None or artist_col is None:
            title_col, artist_col, album_col, duration_col = 1, 3, 5, 12

    if title_col is None:
        if len(header) != 2:
            raise CsvError("no_columns", ", ".join(header))
        title_col, artist_col = 0, 1

    def cell(row, index):
        return row[index].strip() if index is not None and index < len(row) else ""

    tracks = []
    for number, row in enumerate(body, start=1):
        title = cell(row, title_col)
        if not title:
            continue
        duration_name = header[duration_col] if duration_col is not None else ""
        tracks.append(Track(
            title=title,
            artists=split_artists(cell(row, artist_col), escaped_commas),
            duration=parse_duration(cell(row, duration_col), duration_name),
            row=number,
            album=cell(row, album_col),
        ))
    if not tracks:
        raise CsvError("no_tracks")
    return tracks


def read_csv_bytes(data):
    return parse_csv(_decode(data))


def read_csv(path):
    with open(path, "rb") as handle:
        return read_csv_bytes(handle.read())
