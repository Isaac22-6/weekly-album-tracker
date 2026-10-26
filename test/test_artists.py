"""US6 (backlog): an artist's description and discography."""

from datetime import date

import pytest

from album_tracker import week
from album_tracker.db import get_db
from album_tracker.releases import PastRelease, save_artist_profile, save_release
from conftest import sign_up

THURSDAY = date(2026, 10, 1)  # the week of Sun Sep 27 – Sat Oct 3


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(week, "today", lambda: THURSDAY)


@pytest.fixture
def add(app):
    def add_release(title, artist="The Low Tides", description=None, past=()):
        with app.app_context():
            db = get_db()
            with db:
                project_id = save_release(db, title, artist, "album", date(2026, 10, 2), ["Rock"])
                if description or past:
                    save_artist_profile(db, artist, description, "https://en.wikipedia.org/wiki/X", list(past))
                [artist_id] = db.execute("SELECT artist_id FROM project WHERE id = ?", (project_id,)).fetchone()
            return project_id, artist_id

    return add_release


@pytest.fixture
def listener(client):
    sign_up(client, "listener@example.com")
    return client


DESCRIPTION = ("The Low Tides are a rock band from Portland, Maine. They formed in 2014. "
               "They record live to tape.")


def test_artist_page_shows_description_and_discography(add, listener):
    _, artist_id = add("Glass Harbor", description=DESCRIPTION, past=[
        PastRelease("Undertow", "album", date(2021, 5, 1)), PastRelease("Breakwater", "ep", date(2019, 3, 1))])

    page = listener.get(f"/artists/{artist_id}").get_data(as_text=True)

    assert "The Low Tides" in page and DESCRIPTION in page and "Wikipedia" in page
    assert page.index("Undertow") < page.index("Breakwater")  # newest first
    assert "Album · 2021" in page and "EP · 2019" in page


def test_project_page_links_to_the_artist_and_shows_a_short_description(add, listener):
    project_id, artist_id = add("Glass Harbor", description=DESCRIPTION)

    page = listener.get(f"/projects/{project_id}").get_data(as_text=True)

    assert f'href="/artists/{artist_id}"' in page
    assert "About the artist" in page
    assert "They formed in 2014." in page and "They record live to tape." not in page  # two sentences


def test_missing_description_shows_a_fallback(add, listener):
    project_id, artist_id = add("Concrete Garden", artist="Block Theory")

    artist_page = listener.get(f"/artists/{artist_id}")
    project_page = listener.get(f"/projects/{project_id}")

    assert artist_page.status_code == 200 and project_page.status_code == 200
    assert "We don't have a description of Block Theory yet." in artist_page.get_data(as_text=True)
    assert "We don't have a description of Block Theory yet." in project_page.get_data(as_text=True)


def test_artist_with_no_earlier_releases_is_a_debut(add, listener):
    _, artist_id = add("Concrete Garden", artist="Block Theory")

    assert "This is their debut release." in listener.get(f"/artists/{artist_id}").get_data(as_text=True)


def test_releases_from_this_week_are_not_discography(add, listener):
    _, artist_id = add("Glass Harbor", past=[PastRelease("This Sunday", "ep", date(2026, 9, 27))])

    page = listener.get(f"/artists/{artist_id}").get_data(as_text=True)

    assert "This Sunday" not in page and "This is their debut release." in page


def test_artist_page_needs_sign_in(add, client):
    _, artist_id = add("Glass Harbor")

    response = client.get(f"/artists/{artist_id}")

    assert response.status_code == 302 and response.headers["Location"] == "/signin"


def test_unknown_artist_is_not_found(listener):
    assert listener.get("/artists/999").status_code == 404


def test_seed_demo_includes_the_check_fixtures(app, listener):
    app.test_cli_runner().invoke(args=["seed-demo"])

    page = listener.get("/releases").get_data(as_text=True)

    for title in ("Glass Harbor", "Paper Satellites", "Concrete Garden"):
        assert title in page
