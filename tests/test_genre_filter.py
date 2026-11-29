"""US3 (backlog) / PRD US3: filter this week's releases by one genre."""

import re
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
def listener(app, client):
    with app.app_context():
        db = get_db()
        with db:
            for title, released, genres in [
                ("Neon Prayer", date(2026, 9, 29), ["Pop"]),
                ("Paper Planets", date(2026, 10, 2), ["Electronic", "Pop"]),
                ("Northbound Lines", date(2026, 9, 30), ["Hip-hop"]),
                ("Blue Room Sessions", date(2026, 10, 2), ["Jazz"]),
                ("Mystery Tape", date(2026, 10, 2), []),
                ("Last Week's Pop", date(2026, 9, 26), ["Pop"]),
            ]:
                save_release(db, title, "Some Artist", "album", released, genres)
    sign_up(client, "listener@example.com")
    return client


def page(client, genre=None) -> str:
    response = client.get("/releases", query_string={"genre": genre} if genre else None)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def release_titles(html: str) -> list[str]:
    return re.findall(r'class="release-title">\s*<a [^>]*>([^<]+)</a>', html)


# AC 1 — choosing one genre shows only projects tagged with it.

def test_filter_shows_only_that_genre(listener):
    html = page(listener, "Pop")

    assert release_titles(html) == ["Neon Prayer", "Paper Planets"]
    assert "2 Pop releases this week, out of 5." in html


def test_a_project_with_several_genres_shows_under_each(listener):
    assert "Paper Planets" in release_titles(page(listener, "Electronic"))
    assert "Paper Planets" in release_titles(page(listener, "Pop"))


def test_genre_in_the_address_ignores_case(listener):
    assert release_titles(page(listener, "pop")) == ["Neon Prayer", "Paper Planets"]


def test_each_genre_this_week_is_offered_with_its_count(listener):
    html = page(listener)

    tabs = re.findall(r'class="crate-tab" href="([^"]+)"[^>]*>\s*([^<]+?) <span class="crate-count">'
                      r'<span class="visually-hidden">, </span>(\d+)', html)
    assert [(name, count) for _, name, count in tabs] == [
        ("All genres", "5"), ("Electronic", "1"), ("Hip-hop", "1"), ("Jazz", "1"), ("Pop", "2")]
    assert "/releases?genre=Hip-hop" in tabs[2][0]


def test_chosen_genre_is_marked_current(listener):
    html = page(listener, "Jazz")

    assert re.search(r'genre=Jazz[^"]*" aria-current="page"', html)
    assert html.count('aria-current="page"') == 2  # the "This week" nav link and the Jazz tab


# AC 2 — nothing from other genres appears.

def test_filter_leaves_out_every_other_genre(listener):
    titles = release_titles(page(listener, "Jazz"))

    assert titles == ["Blue Room Sessions"]
    for other in ["Neon Prayer", "Northbound Lines", "Mystery Tape", "Last Week's Pop"]:
        assert other not in titles


def test_week_strip_counts_follow_the_filter(listener):
    html = page(listener, "Jazz")

    assert "1 due" in html  # Friday's one Jazz release
    assert "1 out" not in html  # Tuesday's Pop and Wednesday's Hip-hop are filtered away


# AC 3 — a genre with nothing this week gets its own message, not an error.

def test_genre_with_nothing_this_week_says_so(listener):
    html = page(listener, "Country")

    assert "No Country releases this week." in html
    assert "see all 5 releases" in html
    assert 'class="releases"' not in html
    assert "No new releases this week yet." not in html


def test_empty_genre_keeps_the_tabs_to_pick_another(listener):
    html = page(listener, "Country")

    assert "/releases?genre=Pop" in html
    assert re.search(r'genre=Country[^"]*" aria-current="page"', html)


def test_genres_with_nothing_this_week_are_named(listener):
    html = page(listener)

    assert "Nothing this week in Hip-hop" not in html
    assert re.search(r"Nothing this week in [^.]*Country", html)


# AC 4 — clearing the filter brings back the whole week.

def test_all_genres_restores_the_full_list(listener):
    html = page(listener, "Pop")
    clear = re.search(r'<a class="crate-tab" href="([^"]+)"', html).group(1)
    assert "genre=" not in clear

    html = page(listener)

    assert release_titles(html) == ["Neon Prayer", "Northbound Lines", "Blue Room Sessions",
                                    "Mystery Tape", "Paper Planets"]
    assert "5 releases this week, across 4 genres." in html


def test_blank_genre_means_all_genres(listener):
    assert len(release_titles(page(listener, "  "))) == 5


def test_clear_filter_link_shows_only_when_filtered(listener):
    filtered = page(listener, "Pop")
    clear = re.search(r'class="crate-clear"><a href="([^"]+)">Clear filter</a>', filtered).group(1)
    assert "genre=" not in clear

    assert "Clear filter" not in page(listener)
