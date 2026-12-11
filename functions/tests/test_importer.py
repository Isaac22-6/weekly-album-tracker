"""The Cloud Function's import: Wikipedia, Deezer and Last.fm into Firestore documents.

No network: sources are faked. The fixtures and parsing tests are the Flask prototype's
(test/test_sources.py), unchanged."""

from datetime import date

import pytest

from importer import sources, week
from importer.genres import broad_genres
from importer.models import release_id
from importer.sources import Listing, Settings, SourceError, clean, credited_artists, parse_month
from importer.store import MemoryStore, release_doc

# Shaped like the real October table: a date header spanning rows, refs, links, an empty genre.
OCTOBER = """=== October ===
{| class="wikitable plainrowheaders"
|+ List of albums to be released in October 2026
| colspan="6" style="text-align:center;"|{{Monthbar|Oct=no|TBA=y}}
|-
! scope="col"| Release date
! scope="col"| Artist
! scope="col"| Album
! scope="col"| Genre
! scope="col"| Label
! scope="col"| {{abbr|Ref.|Reference}}
|-
! scope="row" rowspan="2" style="text-align: center;" | October<br>1
| [[Pabllo Vittar]]
| ''Lost in Lust''
|
| [[The Orchard (company)|The Orchard]]
| <ref>{{#invoke:cite | web |url=https://example.com |title=Pabllo Vittar details ''Lost in Lust''}}</ref>
|-
| [[Beabadoobee]]
| ''[[Pylon (Beabadoobee album)|Pylon]]''
| [[Indie rock]], [[Dream pop]]
| [[Dirty Hit]]
|
|-
! scope="row" rowspan="1" style="text-align: center;" | October<br>9
| [[Someone Later]]
| ''Next Week''
| [[Pop music|Pop]]
|
|
|}
"""

SEPTEMBER = """{|
|-
! scope="row" | September<br>27
| [[Klein]]
| ''My Own Fairytale''
| [[Electronic music|Electronic]]<br>[[Ambient music|ambient]]
|
|
|}
"""

SECTIONS = {"parse": {"sections": [{"line": "September", "index": "12"}, {"line": "October", "index": "14"}]}}
WEEK = week.week_of(date(2026, 10, 1))  # Sun Sep 27 – Sat Oct 3


def fake_fetch(deezer_albums=None, artist_albums=None, fail_deezer=False, summaries=None, discographies=None,
               deezer_artists=None, lastfm_tags=None, fail_lastfm=False, september=SEPTEMBER):
    """A stand-in for fetch_json, answering like Wikipedia, Deezer and Last.fm do."""
    calls = []

    def fetch(url, params):
        calls.append((url, params))
        if url == sources.LASTFM_API:
            if fail_lastfm:
                return {"error": 29, "message": "Rate limit exceeded"}
            tags = (lastfm_tags or {}).get(params["artist"], [])
            return {"toptags": {"tag": [{"name": name, "count": count} for name, count in tags]}}
        if url.startswith(sources.WIKIPEDIA_SUMMARY):
            name = url.removeprefix(sources.WIKIPEDIA_SUMMARY)
            if name not in (summaries or {}):
                raise SourceError(f"couldn't read {url}: HTTP Error 404: Not Found")
            return summaries[name]
        if "wikipedia" in url:
            if params["prop"] == "sections":
                return SECTIONS
            return {"parse": {"wikitext": {"12": september, "14": OCTOBER}[params["section"]]}}
        if fail_deezer:
            raise SourceError("Deezer is down")
        if url.endswith("/search/album"):
            query = params["q"]
            if "album:" in query:
                return {"data": (deezer_albums or {}).get(query, [])}
            return {"data": (artist_albums or {}).get(query, [])}
        if "/genre/" in url:
            return {"name": {"132": "Pop", "106": "Electro", "152": "Rock"}[url.rsplit("/", 1)[1]]}
        if url.endswith("/albums") and "/artist/" in url:
            return {"data": (discographies or {}).get(int(url.split("/")[-2]), [])}
        if url.endswith("/search/artist"):
            return {"data": (deezer_artists or {}).get(params["q"], [])}
        raise AssertionError(f"unexpected request {url}")

    fetch.calls = calls
    return fetch


BLANK_PHOTO = "https://cdn-images.dzcdn.net/images/artist//250x250-000000-80-0-0.jpg"  # Deezer's "no photo"


def album(artist, title, genre_id=132, record_type="album", cover="https://cdn.example/c.jpg", photo=None,
          artist_id=None):
    return {"artist": {"name": artist, "picture_medium": photo, "id": artist_id}, "title": title, "genre_id": genre_id,
            "record_type": record_type, "cover_medium": cover,
            "link": f"https://www.deezer.com/album/{abs(hash(title)) % 1000}"}


# Reading Wikipedia's tables.

def test_clean_strips_wikitext():
    assert clean("''[[Pylon (Beabadoobee album)|Pylon]]''") == "Pylon"
    assert clean("[[Pabllo Vittar]] <ref>{{cite|x}}</ref>") == "Pabllo Vittar"
    assert clean("October<br>2") == "October 2"
    assert clean("{{nowrap|Rock &amp; Roll}}") == "Rock & Roll"


def test_parse_month_reads_rows_and_spanning_dates():
    listings = parse_month(OCTOBER, 2026)

    assert listings == [
        Listing(date(2026, 10, 1), "Pabllo Vittar", "Lost in Lust", []),
        Listing(date(2026, 10, 1), "Beabadoobee", "Pylon", ["Indie rock", "Dream pop"]),
        Listing(date(2026, 10, 9), "Someone Later", "Next Week", ["Pop"]),
    ]


def test_genres_split_on_line_breaks_too():
    [listing] = parse_month(SEPTEMBER, 2026)

    assert listing.genres == ["Electronic", "ambient"]


def test_wikipedia_listings_keep_only_this_week_across_months():
    listings = sources.wikipedia_listings(WEEK, fake_fetch())

    assert [l.title for l in listings] == ["My Own Fairytale", "Lost in Lust", "Pylon"]


def test_missing_wikipedia_page_is_an_error():
    def fetch(url, params):
        return {"error": {"code": "missingtitle"}}

    with pytest.raises(SourceError, match="no September 2026 section in List_of_2026_albums_"):
        sources.wikipedia_listings(WEEK, fetch)


def test_wikipedia_listings_read_the_half_year_page_after_a_split():
    # The year's page only links to the two halves; neither has month sections of its own there.
    pages = []

    def fetch(url, params):
        pages.append(params["page"])
        if params["page"] == "List_of_2026_albums_(July–December)":
            return fake_fetch()(url, params)
        if params["page"] == "List_of_2026_albums":
            return {"parse": {"sections": []}}
        return {"error": {"code": "missingtitle"}}

    listings = sources.wikipedia_listings(WEEK, fetch)

    assert [l.title for l in listings] == ["My Own Fairytale", "Lost in Lust", "Pylon"]
    assert pages.count("List_of_2026_albums_(July–December)") == 3  # sections once, then two months


def test_wikipedia_listings_fall_back_to_the_whole_year_page():
    def fetch(url, params):
        if params["page"] == "List_of_2026_albums":
            return fake_fetch()(url, params)
        return {"error": {"code": "missingtitle"}}

    listings = sources.wikipedia_listings(WEEK, fetch)

    assert [l.title for l in listings] == ["My Own Fairytale", "Lost in Lust", "Pylon"]


# One set of broad genres for every source.

@pytest.mark.parametrize("source, expected", [
    (["Indie rock", "Dream pop"], ["Pop", "Rock", "Alternative"]),
    (["Rap/Hip Hop"], ["Hip-hop"]),
    (["Electro"], ["Electronic"]),
    (["K-pop"], ["K-pop"]),
    (["Synth-pop"], ["Pop", "Electronic"]),
    (["Melodic death metal"], ["Metal"]),
    (["Neo soul"], ["R&B"]),
    (["Trip hop"], ["Trip hop"]),  # unknown genres are kept as written
    ([], []),
])
def test_broad_genres(source, expected):
    assert broad_genres(source) == expected


# Importing into documents.

def run(fetch, key=None):
    store = MemoryStore()
    saved, matched = sources.import_week(WEEK, store, fetch, Settings("test@example.com", key), pause=0)
    return store, saved, matched


def release(store, artist, title):
    return store.releases[release_id(artist, title)]


def test_import_saves_the_week_with_deezer_details():
    fetch = fake_fetch(
        deezer_albums={'artist:"Pabllo Vittar" album:"Lost in Lust"': [album("Pabllo Vittar", "Lost in Lust", record_type="ep")]},
        artist_albums={'artist:"Klein"': []},
    )

    store, saved, matched = run(fetch)

    assert (saved, matched) == (3, 1)
    lost = release(store, "Pabllo Vittar", "Lost in Lust")
    assert (lost["type"], lost["genres"], lost["coverUrl"]) == ("ep", ["Pop"], "https://cdn.example/c.jpg")
    assert lost["releaseDate"] == "2026-10-01" and lost["weekStart"] == "2026-09-27"
    assert release(store, "Klein", "My Own Fairytale")["genres"] == ["Electronic"]
    assert release(store, "Beabadoobee", "Pylon")["genres"] == ["Pop", "Rock", "Alternative"]
    assert "coverUrl" not in release(store, "Beabadoobee", "Pylon")
    assert {r["source"] for r in store.releases.values()} == {"wikipedia"}


def test_week_start_is_the_sunday_even_across_months():
    store, *_ = run(fake_fetch())

    assert {r["weekStart"] for r in store.releases.values()} == {"2026-09-27"}


def test_release_ids_are_stable_and_ignore_case_and_spacing():
    assert release_id("Mira Sol", "Neon Prayer") == release_id("mira  sol", "NEON PRAYER")
    assert release_id("Mira Sol", "Neon Prayer").startswith("mira-sol--neon-prayer-")
    assert release_id("BLACKPINK", "A") != release_id("BLACKPINK", "B")
    assert "/" not in release_id("AC/DC", "Power Up")


def test_names_with_no_latin_letters_still_get_an_id():
    assert release_id("아이유", "꽃갈피") != release_id("아이유", "다른")


def test_import_twice_updates_instead_of_duplicating():
    store = MemoryStore()
    for _ in range(2):
        sources.import_week(WEEK, store, fake_fetch(), pause=0)

    assert len(store.releases) == 3


def test_a_later_import_without_a_cover_keeps_the_earlier_one():
    store = MemoryStore()
    store.save_release("Pylon", "Beabadoobee", "album", date(2026, 10, 1), ["Pop"], cover_url="https://c/1.jpg")
    sources.import_week(WEEK, store, fake_fetch(), pause=0)

    assert release(store, "Beabadoobee", "Pylon")["coverUrl"] == "https://c/1.jpg"


def test_release_doc_leaves_out_missing_links():
    doc = release_doc("T", "A", "album", date(2026, 10, 2), [], cover_url=None, link_url="https://l")
    assert "coverUrl" not in doc and doc["linkUrl"] == "https://l"


def test_import_still_saves_when_deezer_is_down():
    store, saved, matched = run(fake_fetch(fail_deezer=True))

    assert (saved, matched) == (3, 0)
    assert release(store, "Pabllo Vittar", "Lost in Lust")["genres"] == []


def test_wikipedia_failure_raises_before_writing_anything():
    def fetch(url, params):
        raise SourceError("Wikipedia is down")

    store = MemoryStore()
    with pytest.raises(SourceError):
        sources.import_week(WEEK, store, fetch, pause=0)
    assert store.releases == {}


def test_new_album_not_on_deezer_gets_the_artists_usual_genre():
    fetch = fake_fetch(artist_albums={'artist:"Pabllo Vittar"': [
        album("Pabllo Vittar", "111", genre_id=132), album("Pabllo Vittar", "Batidão", genre_id=132),
        album("Pabllo Vittar", "Remix", genre_id=106), album("Someone Else", "X", genre_id=152)]})

    store, *_ = run(fetch)

    assert release(store, "Pabllo Vittar", "Lost in Lust")["genres"] == ["Pop"]


def test_artist_photo_is_copied_into_the_release_and_the_artist():
    fetch = fake_fetch(artist_albums={'artist:"Pabllo Vittar"': [
        album("Pabllo Vittar", "111", photo="https://cdn.example/pv.jpg", artist_id=7)]})

    store, *_ = run(fetch)

    lost = release(store, "Pabllo Vittar", "Lost in Lust")
    assert lost["artistPhotoUrl"] == "https://cdn.example/pv.jpg"
    assert store.artists[lost["artistId"]]["photoUrl"] == "https://cdn.example/pv.jpg"


def test_import_saves_artist_profiles_once():
    fetch = fake_fetch(
        summaries={"Beabadoobee": {"type": "standard", "extract": "Beabadoobee is a singer.",
                                   "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Beabadoobee"}}}})
    store = MemoryStore()
    sources.import_week(WEEK, store, fetch, pause=0)
    first = len(fetch.calls)
    sources.import_week(WEEK, store, fetch, pause=0)

    bea = store.artists[release(store, "Beabadoobee", "Pylon")["artistId"]]
    assert bea["description"] == "Beabadoobee is a singer."
    assert bea["descriptionUrl"] == "https://en.wikipedia.org/wiki/Beabadoobee"
    assert not any(sources.WIKIPEDIA_SUMMARY in url for url, _ in fetch.calls[first:])


# Last.fm tags (ARTIST_TAG) fill in a genre Wikipedia and Deezer don't have.

VITTAR_ON_DEEZER = {'artist:"Pabllo Vittar"': [album("Pabllo Vittar", "111", genre_id=106)]}  # usually "Electro"
VITTAR_TAGS = {"Pabllo Vittar": [("pop", 100), ("seen live", 80), ("brazilian", 60), ("drag", 40), ("funk", 10)]}


def lastfm_calls(fetch):
    return [params for url, params in fetch.calls if url == sources.LASTFM_API]


def test_lastfm_tags_fill_a_missing_genre():
    fetch = fake_fetch(artist_albums=VITTAR_ON_DEEZER, lastfm_tags=VITTAR_TAGS)

    store, *_ = run(fetch, key="test-key")

    assert sorted(release(store, "Pabllo Vittar", "Lost in Lust")["genres"]) == ["Latin", "Pop"]
    assert [(c["artist"], c["api_key"]) for c in lastfm_calls(fetch)] == [("Pabllo Vittar", "test-key")]


def test_lastfm_is_skipped_without_a_key():
    fetch = fake_fetch(artist_albums=VITTAR_ON_DEEZER, lastfm_tags=VITTAR_TAGS)

    store, *_ = run(fetch, key=None)

    assert lastfm_calls(fetch) == []
    assert release(store, "Pabllo Vittar", "Lost in Lust")["genres"] == ["Electronic"]


def test_deezer_artist_genre_is_used_when_lastfm_fails():
    store, *_ = run(fake_fetch(artist_albums=VITTAR_ON_DEEZER, fail_lastfm=True), key="test-key")

    assert release(store, "Pabllo Vittar", "Lost in Lust")["genres"] == ["Electronic"]


def test_http_errors_never_include_the_key():
    fetch = sources.http_fetcher(Settings(lastfm_api_key="secret-key"))
    with pytest.raises(SourceError) as raised:
        fetch("http://127.0.0.1:9/2.0/", {"api_key": "secret-key"})
    assert "secret-key" not in str(raised.value)


class _Reply:
    """Stands in for urlopen's response."""
    def __init__(self, body: bytes):
        self.body = body
    def read(self, *_):
        return self.body
    def __enter__(self):
        return self
    def __exit__(self, *_):
        return False


def _busy(code=429, retry_after=None):
    import email.message
    import urllib.error
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://en.wikipedia.org/w/api.php", code, "Too Many Requests", headers, None)


def test_a_busy_source_is_asked_again_after_waiting(monkeypatch):
    replies = [_busy(retry_after="2"), _busy(503), _Reply(b'{"ok": true}')]
    def urlopen(request, timeout):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
    monkeypatch.setattr(sources.urllib.request, "urlopen", urlopen)
    waits = []
    fetch = sources.http_fetcher(Settings(), sleep=waits.append)

    assert fetch("https://en.wikipedia.org/w/api.php", {}) == {"ok": True}
    assert waits == [2.0, 15]  # Retry-After when given, else the next default wait


def test_a_source_that_stays_busy_stops_the_import(monkeypatch):
    def urlopen(request, timeout):
        raise _busy(retry_after="600")
    monkeypatch.setattr(sources.urllib.request, "urlopen", urlopen)
    waits = []
    fetch = sources.http_fetcher(Settings(), sleep=waits.append)

    with pytest.raises(SourceError, match="429"):
        fetch("https://en.wikipedia.org/w/api.php", {})
    assert waits == [60, 60, 60]  # capped at a minute, three tries


def test_other_http_errors_are_not_retried(monkeypatch):
    calls = []
    def urlopen(request, timeout):
        calls.append(1)
        raise _busy(404)
    monkeypatch.setattr(sources.urllib.request, "urlopen", urlopen)
    fetch = sources.http_fetcher(Settings(), sleep=lambda s: None)

    with pytest.raises(SourceError):
        fetch("https://en.wikipedia.org/w/api.php", {})
    assert calls == [1]


def test_dotenv_skips_the_env_example_placeholder(tmp_path, monkeypatch):
    from importer import __main__ as cli
    root = tmp_path / "repo"
    (root / "functions" / "importer").mkdir(parents=True)
    (root / ".env").write_text("DATA_CONTACT=YOUR_KEY_HERE\nARTIST_TAG=\n", encoding="utf-8")
    (root / "functions" / ".env").write_text("DATA_CONTACT=me@example.com\n", encoding="utf-8")
    monkeypatch.setattr(cli, "__file__", str(root / "functions" / "importer" / "__main__.py"))
    monkeypatch.delenv("DATA_CONTACT", raising=False)
    monkeypatch.delenv("ARTIST_TAG", raising=False)

    cli.load_dotenv()

    assert cli.os.environ["DATA_CONTACT"] == "me@example.com"  # the placeholder didn't win
    assert "ARTIST_TAG" not in cli.os.environ


# Collaborations: each linked artist gets their own description.

COLLAB_SEPTEMBER = """{|
|-
! scope="row" | September<br>27
| [[Future (rapper)|Future]] and [[Metro Boomin]]<ref>x</ref>
| ''We Still Don't Trust You''
| [[Hip-hop music|Hip-hop]]
|
|
|-
! scope="row" | September<br>28
| [[Simon & Garfunkel]]
| ''Reunion''
| [[Folk music|Folk]]
|
|
|}
"""


def summary(text, page):
    return {"type": "standard", "extract": text,
            "content_urls": {"desktop": {"page": f"https://en.wikipedia.org/wiki/{page}"}}}


def test_credited_artists_are_the_separate_links():
    assert credited_artists("[[Future (rapper)|Future]] and [[Metro Boomin]]") == [
        ("Future", "Future (rapper)"), ("Metro Boomin", "Metro Boomin")]
    assert credited_artists("[[Simon & Garfunkel]]") == []  # one act, even with "&" in its name
    assert credited_artists("Tyler, the Creator") == []
    assert credited_artists("[[Drake (musician)|Drake]] & [[Drake (musician)|Drake]]") == []


def test_parse_month_keeps_the_credits():
    first, second = parse_month(COLLAB_SEPTEMBER, 2026)

    assert first.artist == "Future and Metro Boomin"
    assert first.credits == [("Future", "Future (rapper)"), ("Metro Boomin", "Metro Boomin")]
    assert second.credits == []


def test_each_artist_on_a_collaboration_gets_a_description():
    fetch = fake_fetch(
        september=COLLAB_SEPTEMBER,
        summaries={"Future_%28rapper%29": summary("Future is a rapper from Atlanta.", "Future_(rapper)"),
                   "Metro_Boomin": summary("Metro Boomin is a record producer.", "Metro_Boomin")},
        deezer_artists={'artist:"Metro Boomin"': [{"id": 42, "name": "Metro Boomin"}]},
        discographies={42: [{"title": "Heroes & Villains", "record_type": "album", "release_date": "2022-12-02"}]})

    store, *_ = run(fetch)

    collab = release(store, "Future and Metro Boomin", "We Still Don't Trust You")
    assert [c["name"] for c in collab["credits"]] == ["Future", "Metro Boomin"]
    future, metro = (store.artists[c["artistId"]] for c in collab["credits"])
    assert future["description"] == "Future is a rapper from Atlanta."
    assert future["descriptionUrl"] == "https://en.wikipedia.org/wiki/Future_(rapper)"
    assert metro["description"] == "Metro Boomin is a record producer."
    assert metro["discography"][0]["title"] == "Heroes & Villains"
    assert "credits" not in release(store, "Simon & Garfunkel", "Reunion")
