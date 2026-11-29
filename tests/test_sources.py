"""Importing a week's releases from Wikipedia and Deezer (decision 0005). No network: sources are faked."""

from datetime import date

import pytest

from album_tracker import sources, week
from album_tracker.genres import broad_genres
from album_tracker.sources import Listing, SourceError, clean, parse_month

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
               deezer_artists=None, lastfm_tags=None, fail_lastfm=False):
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
            return {"parse": {"wikitext": {"12": SEPTEMBER, "14": OCTOBER}[params["section"]]}}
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


# Importing into the database.

def run_import(app, monkeypatch, fetch):
    monkeypatch.setattr(sources, "fetch_json", fetch)
    monkeypatch.setattr(sources.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(week, "today", lambda: date(2026, 10, 1))
    return app.test_cli_runner().invoke(args=["import-releases"])


def test_import_saves_the_week_with_deezer_details(app, monkeypatch, query):
    fetch = fake_fetch(
        deezer_albums={'artist:"Pabllo Vittar" album:"Lost in Lust"': [album("Pabllo Vittar", "Lost in Lust", record_type="ep")]},
        artist_albums={'artist:"Klein"': []},
    )

    result = run_import(app, monkeypatch, fetch)

    assert result.exit_code == 0, result.output
    assert "Saved 3 releases. Found 1 on Deezer" in result.output
    rows = query("""SELECT p.title, p.type, p.cover_url IS NOT NULL, p.source, g.name
                    FROM project p LEFT JOIN project_genre pg ON pg.project_id = p.id
                    LEFT JOIN genre g ON g.id = pg.genre_id""")
    saved = {}
    for title, type, has_cover, source, genre in rows:
        saved.setdefault(title, [type, has_cover, source, []])[3].append(genre)
    assert {title: [*rest, sorted(genres)] for title, (*rest, genres) in saved.items()} == {
        "Lost in Lust": ["ep", 1, "wikipedia", ["Pop"]],                    # genre and type from Deezer
        "My Own Fairytale": ["album", 0, "wikipedia", ["Electronic"]],      # "ambient" counts as Electronic
        "Pylon": ["album", 0, "wikipedia", ["Alternative", "Pop", "Rock"]],  # Wikipedia's genres, mapped
    }


def test_new_album_not_on_deezer_gets_the_artists_usual_genre(app, monkeypatch, query):
    fetch = fake_fetch(artist_albums={'artist:"Pabllo Vittar"': [
        album("Pabllo Vittar", "111", genre_id=132), album("Pabllo Vittar", "Batidão", genre_id=132),
        album("Pabllo Vittar", "Remix", genre_id=106), album("Someone Else", "X", genre_id=152)]})

    run_import(app, monkeypatch, fetch)

    assert query("""SELECT g.name FROM project p JOIN project_genre pg ON pg.project_id = p.id
                    JOIN genre g ON g.id = pg.genre_id WHERE p.title = 'Lost in Lust'""") == [("Pop",)]


def test_import_still_saves_when_deezer_is_down(app, monkeypatch, query):
    result = run_import(app, monkeypatch, fake_fetch(fail_deezer=True))

    assert result.exit_code == 0
    assert "Saved 3 releases. Found 0 on Deezer" in result.output
    assert len(query("SELECT * FROM project")) == 3


def test_import_twice_updates_instead_of_duplicating(app, monkeypatch, query):
    run_import(app, monkeypatch, fake_fetch())
    run_import(app, monkeypatch, fake_fetch())

    assert len(query("SELECT * FROM project")) == 3


def test_wikipedia_failure_stops_the_import_and_changes_nothing(app, monkeypatch, query):
    def fetch(url, params):
        raise SourceError("couldn't read https://en.wikipedia.org/w/api.php: timed out")

    result = run_import(app, monkeypatch, fetch)

    assert result.exit_code != 0
    assert "Import stopped" in result.output and "Nothing was changed." in result.output
    assert query("SELECT * FROM project") == []


def test_imported_releases_show_cover_link_and_credit(app, monkeypatch, client):
    from conftest import sign_up
    fetch = fake_fetch(deezer_albums={'artist:"Pabllo Vittar" album:"Lost in Lust"': [album("Pabllo Vittar", "Lost in Lust")]})
    run_import(app, monkeypatch, fetch)
    sign_up(client, "listener@example.com")

    page = client.get("/releases").get_data(as_text=True)

    assert 'src="https://cdn.example/c.jpg"' in page
    assert 'href="https://www.deezer.com/album/' in page
    assert "release-cover--blank" in page  # the two without a cover
    assert "List of 2026 albums" in page and "CC BY-SA 4.0" in page


# The artist's photo stands in until an album's cover is out.

def photos(query):
    return dict(query("""SELECT p.title, a.photo_url FROM project p JOIN artist a ON a.id = p.artist_id"""))


def test_album_without_cover_gets_the_artists_photo(app, monkeypatch, query):
    fetch = fake_fetch(deezer_albums={'artist:"Pabllo Vittar" album:"Lost in Lust"': [
        album("Pabllo Vittar", "Lost in Lust", cover=None, photo="https://cdn.example/pabllo.jpg")]})

    run_import(app, monkeypatch, fetch)

    assert photos(query)["Lost in Lust"] == "https://cdn.example/pabllo.jpg"


def test_album_not_on_deezer_gets_the_photo_from_other_albums(app, monkeypatch, query):
    fetch = fake_fetch(artist_albums={'artist:"Klein"': [
        album("Klein", "Old One", photo=BLANK_PHOTO), album("Klein", "Older One", photo="https://cdn.example/klein.jpg")]})

    run_import(app, monkeypatch, fetch)

    assert photos(query)["My Own Fairytale"] == "https://cdn.example/klein.jpg"


def test_deezers_blank_photo_is_ignored(app, monkeypatch, query):
    fetch = fake_fetch(artist_albums={'artist:"Klein"': [album("Klein", "Old One", photo=BLANK_PHOTO)]})

    run_import(app, monkeypatch, fetch)

    assert photos(query)["My Own Fairytale"] is None


def test_page_prefers_cover_then_round_artist_photo_then_placeholder(app, monkeypatch, client):
    from conftest import sign_up
    fetch = fake_fetch(
        deezer_albums={'artist:"Pabllo Vittar" album:"Lost in Lust"': [
            album("Pabllo Vittar", "Lost in Lust", cover=None, photo="https://cdn.example/pabllo.jpg")],
                       'artist:"Beabadoobee" album:"Pylon"': [
            album("Beabadoobee", "Pylon", cover="https://cdn.example/pylon.jpg", photo="https://cdn.example/bea.jpg")]})
    run_import(app, monkeypatch, fetch)
    sign_up(client, "listener@example.com")

    page = client.get("/releases").get_data(as_text=True)

    assert 'release-cover release-cover--artist" src="https://cdn.example/pabllo.jpg"' in page
    assert 'src="https://cdn.example/pylon.jpg"' in page and "bea.jpg" not in page
    assert page.count("release-cover--blank") == 1  # Klein: no cover, no photo


def test_existing_database_gets_the_photo_column(tmp_path):
    import sqlite3
    from album_tracker import create_app
    path = tmp_path / "old.sqlite"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE artist (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE)")
    conn.close()

    create_app({"TESTING": True, "DATABASE": str(path), "SECRET_KEY": "x"})

    with sqlite3.connect(path) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(artist)")}
    conn.close()
    assert "photo_url" in columns


# Artist profiles (backlog US6): Wikipedia's summary and Deezer's back catalogue.

def summary(text, kind="standard", page="https://en.wikipedia.org/wiki/Pabllo_Vittar"):
    return {"type": kind, "extract": text, "content_urls": {"desktop": {"page": page}}}


def test_wikipedia_summary_found():
    fetch = fake_fetch(summaries={"Pabllo_Vittar": summary("Pabllo Vittar is a Brazilian singer.")})

    assert sources.wikipedia_summary("Pabllo Vittar", fetch) == (
        "Pabllo Vittar is a Brazilian singer.", "https://en.wikipedia.org/wiki/Pabllo_Vittar")


def test_wikipedia_summary_skips_missing_and_disambiguation_pages():
    fetch = fake_fetch(summaries={"Klein": summary("Klein may refer to:", kind="disambiguation")})

    assert sources.wikipedia_summary("Klein", fetch) is None
    assert sources.wikipedia_summary("Nobody Here", fetch) is None


def test_deezer_discography_keeps_albums_and_eps():
    fetch = fake_fetch(discographies={7: [
        {"title": "111", "record_type": "album", "release_date": "2020-03-20"},
        {"title": "Batidão", "record_type": "ep", "release_date": "2021-05-07"},
        {"title": "A Single", "record_type": "single", "release_date": "2022-01-01"},
        {"title": "No Date", "record_type": "album", "release_date": ""},
    ]})

    past = sources.deezer_discography(7, fetch)

    assert [(p.title, p.type, p.release_date) for p in past] == [
        ("111", "album", date(2020, 3, 20)), ("Batidão", "ep", date(2021, 5, 7))]


def test_import_saves_artist_profiles(app, monkeypatch, query):
    fetch = fake_fetch(
        deezer_albums={'artist:"Pabllo Vittar" album:"Lost in Lust"': [
            album("Pabllo Vittar", "Lost in Lust", artist_id=7)]},
        summaries={"Pabllo_Vittar": summary("Pabllo Vittar is a Brazilian singer.")},
        discographies={7: [{"title": "111", "record_type": "album", "release_date": "2020-03-20"}]})

    run_import(app, monkeypatch, fetch)

    assert query("""SELECT name, description, deezer_id FROM artist WHERE name = 'Pabllo Vittar'""") == [
        ("Pabllo Vittar", "Pabllo Vittar is a Brazilian singer.", 7)]
    assert query("SELECT title, type, release_date FROM artist_release") == [("111", "album", "2020-03-20")]
    # Artists with no page are still marked as looked up, so the next import doesn't ask again.
    assert query("SELECT count(*) FROM artist WHERE profile_checked_at IS NULL") == [(0,)]


def test_import_looks_up_each_artist_once(app, monkeypatch):
    first, second = fake_fetch(), fake_fetch()
    run_import(app, monkeypatch, first)
    run_import(app, monkeypatch, second)

    assert sum(url.startswith(sources.WIKIPEDIA_SUMMARY) for url, _ in first.calls) == 3
    assert not any(url.startswith(sources.WIKIPEDIA_SUMMARY) for url, _ in second.calls)


def test_import_artists_fills_in_artists_already_saved(app, monkeypatch, query):
    from album_tracker.db import get_db
    from album_tracker.releases import save_release
    with app.app_context():
        db = get_db()
        with db:
            save_release(db, "Lost in Lust", "Pabllo Vittar", "album", date(2026, 10, 1), ["Pop"])
    monkeypatch.setattr(sources, "fetch_json", fake_fetch(
        deezer_artists={'artist:"Pabllo Vittar"': [{"id": 7, "name": "Pabllo Vittar"}]},
        summaries={"Pabllo_Vittar": summary("Pabllo Vittar is a Brazilian singer.")},
        discographies={7: [{"title": "111", "record_type": "album", "release_date": "2020-03-20"}]}))
    monkeypatch.setattr(sources.time, "sleep", lambda seconds: None)

    result = app.test_cli_runner().invoke(args=["import-artists"])

    assert "Looked up 1 artist." in result.output
    assert query("SELECT description, deezer_id FROM artist") == [("Pabllo Vittar is a Brazilian singer.", 7)]
    assert query("SELECT title FROM artist_release") == [("111",)]


# Last.fm tags (ARTIST_TAG) fill in a genre Wikipedia and Deezer don't have.

def genres_of(query, title):
    return sorted(name for (name,) in query(
        """SELECT g.name FROM project p JOIN project_genre pg ON pg.project_id = p.id
           JOIN genre g ON g.id = pg.genre_id WHERE p.title = ?""", (title,)))


def lastfm_calls(fetch):
    return [params for url, params in fetch.calls if url == sources.LASTFM_API]


VITTAR_ON_DEEZER = {'artist:"Pabllo Vittar"': [album("Pabllo Vittar", "111", genre_id=106)]}  # usually "Electro"
VITTAR_TAGS = {"Pabllo Vittar": [("pop", 100), ("seen live", 80), ("brazilian", 60), ("drag", 40), ("funk", 10)]}


def test_lastfm_tags_fill_a_missing_genre(app, monkeypatch, query):
    app.config["LASTFM_API_KEY"] = "test-key"
    fetch = fake_fetch(artist_albums=VITTAR_ON_DEEZER, lastfm_tags=VITTAR_TAGS)

    run_import(app, monkeypatch, fetch)

    # "pop" and "brazilian" name genres; "seen live" and "drag" don't; "funk" is too weak a tag.
    # Last.fm wins over the genre of the artist's usual Deezer albums.
    assert genres_of(query, "Lost in Lust") == ["Latin", "Pop"]
    assert [(c["artist"], c["api_key"], c["method"]) for c in lastfm_calls(fetch)] == [
        ("Pabllo Vittar", "test-key", "artist.gettoptags")]  # only for the listing with no genre


def test_lastfm_is_skipped_without_a_key(app, monkeypatch, query):
    app.config["LASTFM_API_KEY"] = None
    fetch = fake_fetch(artist_albums=VITTAR_ON_DEEZER, lastfm_tags=VITTAR_TAGS)

    run_import(app, monkeypatch, fetch)

    assert lastfm_calls(fetch) == []
    assert genres_of(query, "Lost in Lust") == ["Electronic"]


def test_deezer_artist_genre_is_used_when_lastfm_fails(app, monkeypatch, query):
    app.config["LASTFM_API_KEY"] = "test-key"
    result = run_import(app, monkeypatch, fake_fetch(artist_albums=VITTAR_ON_DEEZER, fail_lastfm=True))

    assert result.exit_code == 0, result.output
    assert genres_of(query, "Lost in Lust") == ["Electronic"]


def test_lastfm_tags_that_name_no_genre_leave_it_unlisted(app, monkeypatch, query):
    app.config["LASTFM_API_KEY"] = "test-key"
    run_import(app, monkeypatch, fake_fetch(lastfm_tags={"Pabllo Vittar": [("seen live", 100), ("brasil", 90)]}))

    assert genres_of(query, "Lost in Lust") == []


def test_lastfm_still_asked_when_deezer_is_down(app, monkeypatch, query):
    app.config["LASTFM_API_KEY"] = "test-key"
    run_import(app, monkeypatch, fake_fetch(fail_deezer=True, lastfm_tags=VITTAR_TAGS))

    assert genres_of(query, "Lost in Lust") == ["Latin", "Pop"]
