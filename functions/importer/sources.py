"""Fetch a week's releases from Wikipedia, filled in from Deezer and Last.fm (decision 0005).

Ported from the Flask prototype's `sources.py`. The parsing and matching are unchanged; what used
Flask's config and SQLite now takes a `Settings` and a `Store` (see store.py), so the same code runs
in the Cloud Function, the command line and the tests.

Wikipedia's "List of <year> albums" gives the release date, artist, album and, often, genre.
Deezer fills in a missing genre (from the album, or else from the artist's other albums)
and adds the type (album or EP), a cover, the artist's photo and a link. Both need no key.
When neither has a genre, Last.fm's top tags for the artist fill it in, if a key is set.
Network calls go through `fetch`, so tests can replace it.
"""

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date

from .genres import BROAD_GENRES, broad_genres
from .models import PastRelease

WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
WIKIPEDIA_SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/"
DEEZER_API = "https://api.deezer.com"
LASTFM_API = "https://ws.audioscrobbler.com/2.0/"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
COLUMNS = ["date", "artist", "album", "genre", "label", "ref"]


class SourceError(Exception):
    """A source couldn't be reached or returned something unexpected."""


@dataclass
class Settings:
    contact: str | None = None        # sent to Wikipedia and Deezer in the User-Agent, as they ask
    lastfm_api_key: str | None = None  # ARTIST_TAG; without it Last.fm is skipped


# A busy source (Wikipedia's "Too Many Requests", or "Service Unavailable") is asked again after a wait.
RETRY_STATUSES = {429, 503}
RETRY_WAITS = (5, 15, 30)  # seconds, unless the reply's Retry-After asks for something else
MAX_RETRY_WAIT = 60


def _retry_wait(problem: urllib.error.HTTPError, default: float) -> float:
    """The reply's Retry-After in seconds, if it gives a number, capped at a minute."""
    try:
        return min(float(problem.headers.get("Retry-After", "")), MAX_RETRY_WAIT)
    except (TypeError, ValueError):
        return default


def http_fetcher(settings: Settings, sleep=time.sleep):
    """A fetch(url, params) -> dict that identifies us the way Wikipedia's API policy asks."""
    agent = f"WeeklyAlbumTracker/0.2 ({settings.contact or 'contact not set'})"

    def fetch_json(url: str, params: dict) -> dict:
        query = f"?{urllib.parse.urlencode(params)}" if params else ""
        request = urllib.request.Request(f"{url}{query}", headers={"User-Agent": agent})
        for attempt in range(len(RETRY_WAITS) + 1):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    return json.load(response)
            except urllib.error.HTTPError as problem:
                if problem.code in RETRY_STATUSES and attempt < len(RETRY_WAITS):
                    sleep(_retry_wait(problem, RETRY_WAITS[attempt]))
                    continue
                raise SourceError(f"couldn't read {url}: {problem}") from problem  # url only: no key leaks
            except (OSError, ValueError) as problem:
                raise SourceError(f"couldn't read {url}: {problem}") from problem
        raise AssertionError("unreachable")

    return fetch_json


# ---------- Wikipedia ----------

@dataclass
class Listing:
    release_date: date
    artist: str
    title: str
    genres: list[str]
    # Each artist on a collaboration, as (name, Wikipedia page). Empty for a single artist.
    credits: list[tuple[str, str]] = field(default_factory=list)


def credited_artists(cell: str) -> list[tuple[str, str]]:
    """The separately linked artists in an artist cell, like
    `[[Future (rapper)|Future]] and [[Metro Boomin]]`, as (name, page). Wikipedia links each
    collaborator on their own, so links are a safer split than "and" or "&", which also appear
    inside one act's name (Simon & Garfunkel). One link or none is a single artist: []."""
    text = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", "", cell, flags=re.S)
    credits, seen = [], set()
    for target, label in re.findall(r"\[\[([^|\]]+)(?:\|([^\]]*))?\]\]", text):
        page = target.split("#")[0].strip()
        name = clean(label or target)
        if page and name and page.casefold() not in seen:
            seen.add(page.casefold())
            credits.append((name, page))
    return credits if len(credits) > 1 else []


def clean(wikitext: str, separator: str = " ") -> str:
    """Plain text from a wikitext cell."""
    text = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", "", wikitext, flags=re.S)
    text = re.sub(r"<br\s*/?>", separator, text, flags=re.I)
    while True:  # templates, innermost first
        replaced = re.sub(r"\{\{([^{}]*)\}\}", _template_text, text)
        if replaced == text:
            break
        text = replaced
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)  # [[target|label]] -> label
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _template_text(match) -> str:
    name, *params = match.group(1).split("|")
    name = name.strip().lower()
    if name == "abbr" and params:
        return params[0]
    if name in {"nowrap", "sort", "small", "lang", "nobr"} and params:
        return params[-1]
    return ""  # footnotes, flags, citations-needed and the like


def _split_cell(cell: str) -> tuple[str, int]:
    """(content, rowspan) for a cell, dropping any `attributes |` prefix."""
    depth, cut = 0, None
    for i, char in enumerate(cell):
        if char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
        elif char == "|" and depth == 0:
            cut = i
            break
    attributes, content = ("", cell) if cut is None else (cell[:cut], cell[cut + 1:])
    if cut is not None and "=" not in attributes:
        attributes, content = "", cell  # the bar belonged to the content
    span = re.search(r'rowspan\s*=\s*"?(\d+)', attributes)
    return content, int(span.group(1)) if span else 1


def _rows(table: str):
    """Each table row as a list of raw cells."""
    for raw_row in re.split(r"\n\|-[^\n]*", table):
        cells = []
        for line in raw_row.split("\n"):
            if line.startswith(("{|", "|}", "|+")):
                continue
            if line.startswith(("!", "|")):
                cells.extend(re.split(r"\|\||!!", line[1:]))
            elif cells:
                cells[-1] += "\n" + line  # a cell carried onto the next line
        if cells:
            yield cells


def parse_month(wikitext: str, year: int) -> list[Listing]:
    """Every listing in one month's table, filling in cells that span several rows."""
    listings, carried = [], {}  # column -> [content, rows left]
    for cells in _rows(wikitext):
        if any("scope=\"col\"" in c for c in cells) or "Monthbar" in "".join(cells):
            continue  # header rows
        row, queue = {}, list(cells)
        for column in COLUMNS:
            if column in carried and carried[column][1] > 0:
                row[column] = carried[column][0]
                carried[column][1] -= 1
            elif queue:
                content, span = _split_cell(queue.pop(0))
                row[column] = content
                if span > 1:
                    carried[column] = [content, span - 1]
        day = re.fullmatch(r"([A-Z][a-z]+) (\d{1,2})", clean(row.get("date", "")))
        artist, title = clean(row.get("artist", "")), clean(row.get("album", ""))
        if not day or day.group(1) not in MONTHS or not artist or not title:
            continue
        genres = [g.strip() for g in clean(row.get("genre", ""), ",").split(",") if g.strip()]
        listings.append(Listing(date(year, MONTHS.index(day.group(1)) + 1, int(day.group(2))),
                                artist, title, genres, credited_artists(row.get("artist", ""))))
    return listings


def wikipedia_pages(year: int, month: int) -> list[str]:
    """Pages that may hold a month's listings, most likely first.

    Once a year's list grows long, Wikipedia splits it into two half-year pages and
    leaves `List_of_<year>_albums` as a page linking to them.
    """
    half = "January–June" if month <= 6 else "July–December"
    return [f"List_of_{year}_albums_({half})", f"List_of_{year}_albums"]


def wikipedia_listings(days: list[date], fetch=None) -> list[Listing]:
    """Listings dated within `days`, from each month section those days fall in."""
    section_indexes = {}  # page -> {heading: section index}, or None when there's no such page

    def sections_of(page):
        if page not in section_indexes:
            found = fetch(WIKIPEDIA_API, {"action": "parse", "page": page, "prop": "sections",
                                          "format": "json", "formatversion": 2})
            section_indexes[page] = ({s["line"]: s["index"] for s in found["parse"]["sections"]}
                                     if "parse" in found else None)
        return section_indexes[page]

    listings = []
    for year, month in sorted({(d.year, d.month) for d in days}):
        name, pages = MONTHS[month - 1], wikipedia_pages(year, month)
        page = next((p for p in pages if name in (sections_of(p) or {})), None)
        if page is None:
            raise SourceError(f"Wikipedia has no {name} {year} section in {' or '.join(pages)}")
        text = fetch(WIKIPEDIA_API, {"action": "parse", "page": page, "prop": "wikitext",
                                     "section": section_indexes[page][name], "format": "json",
                                     "formatversion": 2})
        listings.extend(parse_month(text["parse"]["wikitext"], year))
    return [listing for listing in listings if listing.release_date in days]


def wikipedia_summary(artist: str, fetch=None, page_title: str | None = None) -> tuple[str, str] | None:
    """(summary, page url) of the artist's Wikipedia page, or None if there's no clear match.
    `page_title` is the page a listing links to, when known; otherwise the page named after the artist."""
    title = page_title or artist
    try:
        page = fetch(WIKIPEDIA_SUMMARY + urllib.parse.quote(title.replace(" ", "_"), safe=""), {})
    except SourceError:
        return None  # most often a 404: no page by that name
    extract = (page.get("extract") or "").strip()
    if page.get("type") != "standard" or not extract:
        return None  # a disambiguation page, or nothing to show
    return extract, page.get("content_urls", {}).get("desktop", {}).get("page")


# ---------- Deezer ----------

@dataclass
class DeezerMatch:
    type: str
    genre: str | None
    cover_url: str | None
    link_url: str | None
    artist_photo_url: str | None = None
    artist_id: int | None = None


@dataclass
class DeezerArtist:
    genre: str | None
    photo_url: str | None
    artist_id: int | None = None


def _artist_photo(album: dict) -> str | None:
    """The artist's photo from a Deezer album, or None for Deezer's blank placeholder."""
    url = album.get("artist", {}).get("picture_medium")
    return None if not url or "/images/artist//" in url else url


def _simple(text: str) -> str:
    text = re.sub(r"\(.*?\)|\[.*?\]", "", text.casefold())
    return re.sub(r"[^\w]+", " ", re.sub(r"^the ", "", text.strip())).strip()


def deezer_match(listing: Listing, fetch=None, genre_names=None) -> DeezerMatch | None:
    """The Deezer album for a listing, if one with the same artist and title exists."""
    found = fetch(f"{DEEZER_API}/search/album",
                  {"q": f'artist:"{listing.artist}" album:"{listing.title}"', "limit": 5})
    for album in found.get("data", []):
        if (_simple(album.get("artist", {}).get("name", "")) == _simple(listing.artist)
                and _simple(album.get("title", "")) == _simple(listing.title)):
            genre = None
            if album.get("genre_id", -1) > 0:
                genre = _deezer_genre(album["genre_id"], fetch, genre_names if genre_names is not None else {})
            return DeezerMatch("ep" if album.get("record_type") == "ep" else "album",
                               genre, album.get("cover_medium"), album.get("link"), _artist_photo(album),
                               album.get("artist", {}).get("id"))
    return None


def deezer_artist(artist: str, fetch=None, genre_names=None) -> DeezerArtist | None:
    """An artist's usual genre and photo, from their other albums, for a new album Deezer doesn't list yet."""
    found = fetch(f"{DEEZER_API}/search/album", {"q": f'artist:"{artist}"', "limit": 25})
    albums = [album for album in found.get("data", [])
              if _simple(album.get("artist", {}).get("name", "")) == _simple(artist)]
    if not albums:
        return None
    ids = [album["genre_id"] for album in albums if album.get("genre_id", -1) > 0]
    genre = None
    if ids:
        most_common = max(set(ids), key=ids.count)
        genre = _deezer_genre(most_common, fetch, genre_names if genre_names is not None else {})
    photo = next((url for url in map(_artist_photo, albums) if url), None)
    return DeezerArtist(genre, photo, albums[0].get("artist", {}).get("id"))


def deezer_artist_id(artist: str, fetch=None) -> int | None:
    """The Deezer id of the artist with exactly this name, for artists imported before ids were kept."""
    found = fetch(f"{DEEZER_API}/search/artist", {"q": f'artist:"{artist}"', "limit": 5})
    return next((a["id"] for a in found.get("data", []) if _simple(a.get("name", "")) == _simple(artist)), None)


def deezer_discography(deezer_artist_id: int, fetch=None) -> list[PastRelease]:
    """The artist's albums and EPs on Deezer. Singles and compilations are left out."""
    found = fetch(f"{DEEZER_API}/artist/{deezer_artist_id}/albums", {"limit": 100})
    past = {}
    for album in found.get("data", []):
        kind = album.get("record_type")
        try:
            released = date.fromisoformat(album.get("release_date", ""))
        except ValueError:
            continue
        if kind in {"album", "ep"} and album.get("title"):
            past.setdefault(album["title"], PastRelease(album["title"], kind, released, album.get("cover_medium")))
    return list(past.values())


def _deezer_genre(genre_id: int, fetch, cache: dict) -> str | None:
    if genre_id not in cache:
        cache[genre_id] = fetch(f"{DEEZER_API}/genre/{genre_id}", {}).get("name")
    return cache[genre_id]


# ---------- Last.fm ----------

LASTFM_MIN_WEIGHT = 25  # Last.fm weights each tag 0–100 against the artist's top tag
LASTFM_MAX_TAGS = 5


def lastfm_genres(artist: str, fetch, api_key: str | None) -> list[str]:
    """Broad genres from the artist's top Last.fm tags, or [] when there's no key or no fitting tag.

    Listeners tag freely ("seen live", "female vocalists"), so only tags that name a broad genre count.
    """
    if not api_key:
        return []
    reply = fetch(LASTFM_API, {"method": "artist.gettoptags", "artist": artist, "autocorrect": 1,
                               "api_key": api_key, "format": "json"})
    if "error" in reply:
        raise SourceError(f"Last.fm said: {reply.get('message', 'error ' + str(reply['error']))}")
    tags = reply.get("toptags", {}).get("tag", [])
    if isinstance(tags, dict):  # a lone tag comes back as an object, not a list
        tags = [tags]
    strong = [t["name"] for t in tags if int(t.get("count", 0)) >= LASTFM_MIN_WEIGHT][:LASTFM_MAX_TAGS]
    broad = {name for name, _ in BROAD_GENRES}
    return [genre for genre in broad_genres(strong) if genre in broad]


# ---------- Import ----------

def fill_artist_profile(store, artist: str, deezer_id: int | None, fetch, page_title: str | None = None) -> None:
    """Look up the artist's description and discography, and save whatever turns up."""
    summary = wikipedia_summary(artist, fetch, page_title)
    past = []
    if deezer_id:
        try:
            past = deezer_discography(deezer_id, fetch)
        except SourceError:
            pass  # the description alone is still worth keeping
    description, description_url = summary or (None, None)
    store.save_artist_profile(artist, description, description_url, past=past, deezer_id=deezer_id)


def import_week(days: list[date], store, fetch, settings: Settings | None = None,
                pause: float = 0.15) -> tuple[int, int]:
    """Save the week's Wikipedia listings, filled in. Returns (saved, matched on Deezer).

    If Wikipedia can't be read, SourceError is raised before anything is written.
    """
    settings = settings or Settings()
    listings = wikipedia_listings(days, fetch)
    genre_names, tagged, matched = {}, {}, 0
    for listing in listings:
        match, artist = None, None
        needs_genre = not listing.genres
        try:
            match = deezer_match(listing, fetch, genre_names)
            needs_genre = needs_genre and not (match and match.genre)
            needs_photo = not (match and (match.cover_url or match.artist_photo_url))
            if needs_genre or needs_photo:
                time.sleep(pause)
                artist = deezer_artist(listing.artist, fetch, genre_names)
        except SourceError:
            pass  # Deezer is only a helper; the listing is still saved
        if needs_genre and listing.artist not in tagged:
            try:
                tagged[listing.artist] = lastfm_genres(listing.artist, fetch, settings.lastfm_api_key)
            except SourceError:
                tagged[listing.artist] = []  # so is Last.fm
            time.sleep(pause)
        time.sleep(pause)
        matched += match is not None
        # Last.fm's tags describe the artist better than the genre of their usual Deezer albums.
        source_genres = (listing.genres or ([match.genre] if match and match.genre else [])
                         or tagged.get(listing.artist)
                         or ([artist.genre] if artist and artist.genre else []))
        store.save_release(listing.title, listing.artist, match.type if match else "album",
                           listing.release_date, broad_genres(source_genres),
                           cover_url=match.cover_url if match else None,
                           link_url=match.link_url if match else None,
                           artist_photo_url=(match and match.artist_photo_url) or (artist and artist.photo_url),
                           credits=[name for name, _ in listing.credits] or None,
                           source="wikipedia")
        if store.needs_profile(listing.artist):
            artist_id = (match and match.artist_id) or (artist and artist.artist_id)
            fill_artist_profile(store, listing.artist, artist_id, fetch)
            time.sleep(pause)
        for name, page_title in listing.credits:  # a collaboration: each artist gets their own profile
            if store.needs_profile(name):
                try:
                    deezer_id = deezer_artist_id(name, fetch)
                except SourceError:
                    deezer_id = None
                fill_artist_profile(store, name, deezer_id, fetch, page_title)
                time.sleep(pause)
    return len(listings), matched
