"""US4 (backlog and PRD): save a project to a named list."""

from datetime import date

import pytest

from album_tracker import week
from album_tracker.db import get_db
from album_tracker.releases import save_release
from conftest import sign_out, sign_up, submit

THURSDAY = date(2026, 10, 1)  # the week of Sun Sep 27 – Sat Oct 3


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(week, "today", lambda: THURSDAY)


@pytest.fixture
def add(app):
    def add_release(title, released=date(2026, 10, 2), artist="Odessa Rae", genres=("Pop",)):
        with app.app_context():
            db = get_db()
            with db:
                return save_release(db, title, artist, "album", released, list(genres))

    return add_release


@pytest.fixture
def listener(client):
    sign_up(client, "listener@example.com")
    return client


def save(client, project_id, **form):
    return submit(client, f"/projects/{project_id}/save", form_page=f"/projects/{project_id}", **form)


def saved(query, email="listener@example.com"):
    return query("""SELECT l.name, p.title FROM list_entry e
                    JOIN list l ON l.id = e.list_id JOIN project p ON p.id = e.project_id
                    JOIN user u ON u.id = l.user_id WHERE u.email = ?
                    ORDER BY l.name, p.title""", (email,))


def list_id(query, name):
    [(found,)] = query("SELECT id FROM list WHERE name = ?", (name,))
    return found


# Opening a project from this week's list (PRD §6 step 4).

def test_release_titles_open_the_project_page(add, listener):
    project_id = add("Second Skin")

    page = listener.get("/releases").get_data(as_text=True)
    assert f'href="/projects/{project_id}"' in page

    detail = listener.get(f"/projects/{project_id}").get_data(as_text=True)
    assert "Second Skin" in detail and "Odessa Rae" in detail and "Pop" in detail
    assert "Save to a list" in detail


def test_unknown_project_is_not_found(listener):
    assert listener.get("/projects/999").status_code == 404


# AC 1 — "Save" with a list name adds the project, and it stays after the app restarts.

def test_save_to_a_new_named_list(add, listener, query):
    project_id = add("Second Skin")

    response = save(listener, project_id, new_list="Friday picks")

    assert response.status_code == 302
    assert response.headers["Location"] == f"/projects/{project_id}"
    assert saved(query) == [("Friday picks", "Second Skin")]
    assert "Saved to “Friday picks”." in listener.get(f"/projects/{project_id}").get_data(as_text=True)


def test_save_to_an_existing_list(add, listener, query):
    first, second = add("Second Skin"), add("Paper Planets")
    save(listener, first, new_list="Friday picks")

    save(listener, second, list_id=str(list_id(query, "Friday picks")))

    assert saved(query) == [("Friday picks", "Paper Planets"), ("Friday picks", "Second Skin")]
    assert len(query("SELECT * FROM list")) == 1


def test_save_to_another_new_list_once_lists_exist(add, listener, query):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")

    save(listener, project_id, list_id="new", new_list="Road trip")

    assert saved(query) == [("Friday picks", "Second Skin"), ("Road trip", "Second Skin")]


def test_saved_projects_show_on_my_lists(add, listener):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")

    page = listener.get("/lists").get_data(as_text=True)

    assert "Friday picks" in page and "Second Skin" in page and "1 project" in page


def test_saved_list_survives_restart_and_sign_in_again(make_app, add, listener):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")
    sign_out(listener)

    restarted = make_app().test_client()
    submit(restarted, "/signin", email="listener@example.com", password="listen2music!")
    page = restarted.get("/lists").get_data(as_text=True)

    assert "Friday picks" in page and "Second Skin" in page


def test_project_from_a_past_week_can_still_be_opened(add, listener):
    project_id = add("Old Favourite", released=date(2026, 9, 4))
    save(listener, project_id, new_list="Friday picks")

    assert listener.get(f"/projects/{project_id}").status_code == 200
    assert "Old Favourite" in listener.get("/lists").get_data(as_text=True)


# AC 2 — with no lists yet, saving asks for a new list's name.

def test_first_save_asks_to_name_a_list(add, listener):
    page = listener.get(f"/projects/{add('Second Skin')}").get_data(as_text=True)

    assert "Name your first list" in page
    assert 'type="radio"' not in page


def test_new_list_needs_a_name(add, listener, query):
    response = save(listener, add("Second Skin"), new_list="   ")

    assert response.status_code == 400
    assert "Name your new list." in response.get_data(as_text=True)
    assert query("SELECT * FROM list") == []


def test_list_name_has_a_length_limit(add, listener, query):
    response = save(listener, add("Second Skin"), new_list="x" * 61)

    assert response.status_code == 400
    assert "Keep list names to 60 characters or fewer." in response.get_data(as_text=True)
    assert query("SELECT * FROM list") == []


def test_choosing_nothing_once_lists_exist_says_what_to_do(add, listener, query):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")

    response = save(listener, add("Paper Planets"))

    assert response.status_code == 400
    assert "Choose a list, or name a new one." in response.get_data(as_text=True)


def test_a_new_name_matching_a_list_reuses_it(add, listener, query):
    save(listener, add("Second Skin"), new_list="Friday picks")

    save(listener, add("Paper Planets"), list_id="new", new_list="  friday   PICKS ")

    assert [name for (name,) in query("SELECT name FROM list")] == ["Friday picks"]
    assert len(saved(query)) == 2


# AC 3 — saving the same project to the same list twice doesn't add it twice.

def test_saving_twice_to_the_same_list_adds_no_duplicate(add, listener, query):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")

    save(listener, project_id, list_id=str(list_id(query, "Friday picks")))

    assert saved(query) == [("Friday picks", "Second Skin")]
    assert "Already in this list." in listener.get(f"/projects/{project_id}").get_data(as_text=True)


def test_project_page_marks_lists_that_already_have_it(add, listener):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")

    page = listener.get(f"/projects/{project_id}").get_data(as_text=True)

    assert 'class="choice-saved">Saved<' in page


# AC 4 — signed out, saving is blocked and the listener is sent to sign in.

def test_save_after_signing_out_goes_to_sign_in(add, listener, query):
    project_id = add("Second Skin")
    listener.get(f"/projects/{project_id}")
    sign_out(listener)

    response = listener.post(f"/projects/{project_id}/save", data={"new_list": "Friday picks"})

    assert response.status_code == 302
    assert response.headers["Location"] == "/signin"
    assert "Sign in to save projects to your lists." in listener.get("/signin").get_data(as_text=True)
    assert query("SELECT * FROM list") == []


def test_project_page_needs_sign_in(add, client):
    response = client.get(f"/projects/{add('Second Skin')}")

    assert response.status_code == 302
    assert response.headers["Location"] == "/signin"


# Private means private (PRD §5).

def test_cannot_save_to_someone_elses_list(add, app, query):
    alice, bobby = app.test_client(), app.test_client()
    sign_up(alice, "alice@example.com")
    sign_up(bobby, "bobby@example.com")
    project_id = add("Second Skin")
    save(alice, project_id, new_list="Alice's picks")

    response = save(bobby, project_id, list_id=str(list_id(query, "Alice's picks")))

    assert response.status_code == 400
    assert saved(query, "alice@example.com") == [("Alice's picks", "Second Skin")]
    assert saved(query, "bobby@example.com") == []


def test_saving_still_needs_a_csrf_token(add, listener, query):
    response = listener.post(f"/projects/{add('Second Skin')}/save", data={"new_list": "Friday picks"})

    assert response.status_code == 400
    assert query("SELECT * FROM list") == []


# Renaming a list (CRUD update).

def rename(client, list_id, name):
    return submit(client, f"/lists/{list_id}/rename", form_page="/lists", name=name)


def test_rename_shows_the_name_as_typed(add, listener, query):
    save(listener, add("Second Skin"), new_list="Friday picks")

    response = rename(listener, list_id(query, "Friday picks"), "Late-night jazz")

    assert response.status_code == 302
    assert [name for (name,) in query("SELECT name FROM list")] == ["Late-night jazz"]
    page = listener.get("/lists").get_data(as_text=True)
    assert '<span class="saved-list-title">Late-night jazz</span>' in page
    assert "Renamed to “Late-night jazz”." in page


@pytest.mark.parametrize("name, message", [
    ("", "Give the list a name."),
    ("     ", "Give the list a name."),
    ("x" * 61, "Keep list names to 60 characters or fewer."),
])
def test_rename_rejects_blank_and_long_names(add, listener, query, name, message):
    save(listener, add("Second Skin"), new_list="Friday picks")

    response = rename(listener, list_id(query, "Friday picks"), name)

    assert response.status_code == 400
    assert message in response.get_data(as_text=True)
    assert [name for (name,) in query("SELECT name FROM list")] == ["Friday picks"]


def test_rename_to_another_lists_name_is_rejected(add, listener, query):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")
    save(listener, project_id, list_id="new", new_list="Road trip")

    response = rename(listener, list_id(query, "Road trip"), "FRIDAY picks")

    assert response.status_code == 400
    assert "You already have a list called “FRIDAY picks”." in response.get_data(as_text=True)
    assert sorted(name for (name,) in query("SELECT name FROM list")) == ["Friday picks", "Road trip"]


def test_rename_can_change_just_the_case(add, listener, query):
    save(listener, add("Second Skin"), new_list="friday picks")

    rename(listener, list_id(query, "friday picks"), "Friday Picks")

    assert [name for (name,) in query("SELECT name FROM list")] == ["Friday Picks"]


def test_cannot_rename_someone_elses_list(add, app, query):
    alice, bobby = app.test_client(), app.test_client()
    sign_up(alice, "alice@example.com")
    sign_up(bobby, "bobby@example.com")
    save(alice, add("Second Skin"), new_list="Alice's picks")

    response = rename(bobby, list_id(query, "Alice's picks"), "Mine now")

    assert response.status_code == 404
    assert [name for (name,) in query("SELECT name FROM list")] == ["Alice's picks"]


# Removing a project from a list, and deleting a list (CRUD delete).

def remove(client, list_id, project_id):
    return submit(client, f"/lists/{list_id}/entries/{project_id}/remove", form_page="/lists")


def test_remove_leaves_the_rest_of_the_list(add, listener, query):
    first, second, third = add("Glass Harbor"), add("Paper Satellites"), add("Concrete Garden")
    save(listener, first, new_list="My favorite Albums")
    picks = list_id(query, "My favorite Albums")
    save(listener, second, list_id=str(picks))
    save(listener, third, list_id=str(picks))

    response = remove(listener, picks, second)

    assert response.status_code == 302
    assert saved(query) == [("My favorite Albums", "Concrete Garden"), ("My favorite Albums", "Glass Harbor")]
    page = listener.get("/lists").get_data(as_text=True)
    assert "Removed “Paper Satellites” from “My favorite Albums”." in page
    assert "Paper Satellites" in listener.get("/releases").get_data(as_text=True)


def test_removing_the_last_project_shows_the_empty_list(add, listener, query):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")

    remove(listener, list_id(query, "Friday picks"), project_id)

    page = listener.get("/lists").get_data(as_text=True)
    assert "This list is empty now." in page and "Delete this list" in page
    assert len(query("SELECT * FROM list")) == 1


def test_cannot_remove_from_someone_elses_list(add, app, query):
    alice, bobby = app.test_client(), app.test_client()
    sign_up(alice, "alice@example.com")
    sign_up(bobby, "bobby@example.com")
    project_id = add("Second Skin")
    save(alice, project_id, new_list="Alice's picks")

    response = remove(bobby, list_id(query, "Alice's picks"), project_id)

    assert response.status_code == 404
    assert saved(query, "alice@example.com") == [("Alice's picks", "Second Skin")]


def test_removing_still_needs_a_csrf_token(add, listener, query):
    project_id = add("Second Skin")
    save(listener, project_id, new_list="Friday picks")

    response = listener.post(f"/lists/{list_id(query, 'Friday picks')}/entries/{project_id}/remove")

    assert response.status_code == 400
    assert saved(query) == [("Friday picks", "Second Skin")]


def test_delete_a_list(add, listener, query):
    save(listener, add("Second Skin"), new_list="Friday picks")

    response = submit(listener, f"/lists/{list_id(query, 'Friday picks')}/delete", form_page="/lists")

    assert response.status_code == 302
    assert query("SELECT * FROM list") == [] and query("SELECT * FROM list_entry") == []
    assert "You don't have any lists yet." in listener.get("/lists").get_data(as_text=True)


def test_cannot_delete_someone_elses_list(add, app, query):
    alice, bobby = app.test_client(), app.test_client()
    sign_up(alice, "alice@example.com")
    sign_up(bobby, "bobby@example.com")
    save(alice, add("Second Skin"), new_list="Alice's picks")

    alices = list_id(query, "Alice's picks")

    response = submit(bobby, f"/lists/{alices}/delete", form_page="/lists")

    assert response.status_code == 404
    assert saved(query, "alice@example.com") == [("Alice's picks", "Second Skin")]
