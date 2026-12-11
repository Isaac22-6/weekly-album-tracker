import re
import sqlite3

import pytest

from album_tracker import create_app

PASSWORD = "listen2music!"


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.sqlite")


@pytest.fixture
def make_app(db_path):
    def make():
        return create_app({"TESTING": True, "DATABASE": db_path, "SECRET_KEY": "test"})

    return make


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def query(db_path):
    def run(sql, params=()):
        with sqlite3.connect(db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
        conn.close()
        return rows

    return run


def submit(client, path, form_page=None, **form):
    """GET the page holding the form for its CSRF token, then POST the form."""
    page = client.get(form_page or path).get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    return client.post(path, data={"csrf_token": token, **form})


def sign_up(client, email, password=PASSWORD):
    return submit(client, "/signup", email=email, password=password)


def sign_in(client, email, password=PASSWORD):
    return submit(client, "/signin", email=email, password=password)


def sign_out(client):
    return submit(client, "/signout", form_page="/releases")
