"""US2 (backlog) / US1 (PRD): this week's releases across all genres."""

from datetime import date

import pytest

from album_tracker import week
from album_tracker.db import get_db
from album_tracker.releases import save_release
from conftest import sign_up

THURSDAY = date(2026, 10, 1)  # the week of Sun Sep 27 – Sat Oct 3


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(week, "today", lambda: THURSDAY)


@pytest.fixture
def add(app):
    def add_release(title, released, artist="Some Artist", type="album", genres=("Pop",)):
        with app.app_context():
            db = get_db()
            with db:
                save_release(db, title, artist, type, released, list(genres))

    return add_release


@pytest.fixture
def listener(client):
    sign_up(client, "listener@example.com")
    return client


def releases_page(client) -> str:
    response = client.get("/releases")
    assert response.status_code == 200
    return response.get_data(as_text=True)


# AC 1 — every project released this Sun–Sat week shows, whatever its genre.

def test_this_weeks_releases_show_across_all_genres(add, listener):
    add("Neon Prayer", date(2026, 9, 29), genres=["Pop"])
    add("Northbound Lines", date(2026, 9, 30), genres=["Hip-hop"])
    add("Blue Room Sessions", date(2026, 10, 2), genres=["Jazz"])
    add("Ashes Forward", date(2026, 10, 2), genres=["Metal"])

    page = releases_page(listener)

    for title in ["Neon Prayer", "Northbound Lines", "Blue Room Sessions", "Ashes Forward"]:
        assert title in page
    assert "4 releases this week, across 4 genres." in page


def test_week_includes_sunday_and_saturday(add, listener):
    add("First Day", date(2026, 9, 27))
    add("Last Day", date(2026, 10, 3))

    page = releases_page(listener)

    assert "First Day" in page and "Last Day" in page


# AC 2 — projects from other weeks don't show.

def test_releases_outside_this_week_are_left_out(add, listener):
    add("This Friday", date(2026, 10, 2))
    add("Last Saturday", date(2026, 9, 26))
    add("Last Month", date(2026, 9, 4))
    add("Next Sunday", date(2026, 10, 4))

    page = releases_page(listener)

    assert "This Friday" in page
    for title in ["Last Saturday", "Last Month", "Next Sunday"]:
        assert title not in page
    assert "1 release this week" in page


# AC 3 — an empty week shows a message, not a blank screen.

def test_empty_week_shows_message(add, listener):
    add("Last Saturday", date(2026, 9, 26))

    page = releases_page(listener)

    assert "No new releases this week yet." in page
    assert 'class="releases"' not in page


# AC 4 — each entry shows title, artist, release date and genre.

def test_each_release_shows_title_artist_date_and_genre(add, listener):
    add("Velvet Hours", date(2026, 10, 2), artist="Junie Adair", genres=["R&B", "Soul"])

    page = releases_page(listener)

    assert "Velvet Hours" in page
    assert "Junie Adair" in page
    assert 'datetime="2026-10-02"' in page and "Oct 2" in page
    assert "R&amp;B, Soul" in page
    assert "Album" in page


def test_release_without_a_genre_says_so(add, listener):
    add("Mystery Tape", date(2026, 10, 2), type="mixtape", genres=[])

    page = releases_page(listener)

    assert "Mystery Tape" in page and "Genre not listed" in page and "Mixtape" in page


def test_releases_are_ordered_by_date_then_title(add, listener):
    add("Zebra", date(2026, 9, 28))
    add("Beta", date(2026, 10, 2))
    add("alpha", date(2026, 10, 2))

    page = releases_page(listener)

    assert page.index("Zebra") < page.index("alpha") < page.index("Beta")


def test_week_strip_counts_releases_per_day(add, listener):
    add("Monday One", date(2026, 9, 28))
    add("Friday One", date(2026, 10, 2))
    add("Friday Two", date(2026, 10, 2))

    page = releases_page(listener)

    assert "1 out" in page  # Monday has passed
    assert "2 due" in page  # Friday is still to come


# AC 5 — releases later this week show even though their day hasn't come yet.

def test_releases_still_to_come_this_week_show(add, listener):
    add("Already Out", date(2026, 9, 29))
    add("Out Today", THURSDAY)
    add("Due Friday", date(2026, 10, 2))
    add("Due Saturday", date(2026, 10, 3))

    page = releases_page(listener)

    for title in ["Already Out", "Out Today", "Due Friday", "Due Saturday"]:
        assert title in page
    assert "2 are still to come this week." in page


def test_no_still_to_come_line_once_the_week_is_out(add, listener):
    add("Already Out", date(2026, 9, 29))

    assert "still to come" not in releases_page(listener)


def test_releases_need_sign_in(client):
    response = client.get("/releases")

    assert response.status_code == 302 and response.headers["Location"] == "/signin"


# Loading release data (decision 0004).

def test_load_releases_from_csv(app, tmp_path, query):
    csv_file = tmp_path / "releases.csv"
    csv_file.write_text(
        "title,artist,type,release_date,genres\n"
        "Glass Harbor,The Low Tides,Album,2026-10-02,Rock;Indie\n"
        "Bad Date,Someone,album,next friday,Pop\n"
        "Lagos After Dark,Tobi Adeyemi,EP,2026-10-03,Afrobeats\n", encoding="utf-8")
    runner = app.test_cli_runner()

    result = runner.invoke(args=["load-releases", str(csv_file)])
    again = runner.invoke(args=["load-releases", str(csv_file)])

    assert "Loaded 2 releases. Skipped 1." in result.output
    assert "Skipped row 3: release_date 'next friday'" in result.output
    assert again.exit_code == 0
    assert query("SELECT title, type FROM project ORDER BY title") == [
        ("Glass Harbor", "album"), ("Lagos After Dark", "ep")]
    assert query("SELECT count(*) FROM project_genre") == [(3,)]


def test_seed_demo_fills_this_week(app, listener):
    result = app.test_cli_runner().invoke(args=["seed-demo"])

    assert result.exit_code == 0
    page = releases_page(listener)
    assert "Glass Harbor" in page
    assert "Last Week&#39;s Leftovers" not in page and "Next Week Already" not in page
