"""US1 (backlog) AC 6–10: reset a forgotten password by email."""

import re
from urllib.parse import urlparse

from album_tracker.mail import outbox
from conftest import PASSWORD, sign_in, sign_out, sign_up, submit

NEW_PASSWORD = "fresh4tunes!"
SENT = "we've sent it a link to reset the password"


def is_signed_in(client) -> bool:
    return client.get("/releases").status_code == 200


def request_reset(client, email):
    return submit(client, "/forgot", email=email)


def reset_path(app) -> str:
    """The path of the reset link in the most recent email."""
    [link] = re.findall(r"https?://\S+", outbox_of(app)[-1]["body"])
    return urlparse(link).path


def outbox_of(app):
    with app.app_context():
        return outbox()


def choose_password(client, path, password=NEW_PASSWORD):
    return submit(client, path, password=password)


def registered(client, email="listener@example.com"):
    sign_up(client, email)
    sign_out(client)


def test_sign_in_page_links_to_reset(client):
    page = client.get("/signin").get_data(as_text=True)

    assert 'href="/forgot"' in page and "Forgot your password?" in page


# AC 6 — a registered email gets a reset link.

def test_registered_email_is_sent_a_reset_link(app, client):
    registered(client)

    response = request_reset(client, "  Listener@Example.com ")

    assert response.status_code == 200
    assert SENT in response.get_data(as_text=True)
    [email] = outbox_of(app)
    assert email["to"] == "listener@example.com"
    assert reset_path(app).startswith("/reset/")


# AC 7 — an unknown email gets the same message and no email.

def test_unknown_email_gets_same_message_and_no_email(app, client):
    response = request_reset(client, "nobody@example.com")

    assert response.status_code == 200
    assert SENT in response.get_data(as_text=True)
    assert outbox_of(app) == []


def test_reset_request_needs_a_valid_email(app, client):
    response = request_reset(client, "not-an-email")

    assert response.status_code == 400
    assert "Enter an email address like name@example.com." in response.get_data(as_text=True)
    assert outbox_of(app) == []


# AC 8 — a valid link sets a new password; the old one stops working.

def test_reset_link_changes_the_password(app, client):
    registered(client)
    request_reset(client, "listener@example.com")

    response = choose_password(client, reset_path(app))

    assert response.status_code == 302
    assert response.headers["Location"] == "/signin"
    assert "Password updated." in client.get("/signin").get_data(as_text=True)
    sign_in(client, "listener@example.com", password=PASSWORD)
    assert not is_signed_in(client)
    sign_in(client, "listener@example.com", password=NEW_PASSWORD)
    assert is_signed_in(client)


# AC 9 — a used, expired or altered link is refused, with a way to get a new one.

def test_reset_link_works_only_once(app, client):
    registered(client)
    request_reset(client, "listener@example.com")
    path = reset_path(app)
    choose_password(client, path)

    response = client.get(path)

    assert response.status_code == 400
    page = response.get_data(as_text=True)
    assert "expired or was already used" in page and 'href="/forgot"' in page


def test_expired_reset_link_is_refused(app, client):
    registered(client)
    request_reset(client, "listener@example.com")
    path = reset_path(app)
    app.config["PASSWORD_RESET_MAX_AGE"] = -1

    response = client.get(path)

    assert response.status_code == 400
    assert "expired or was already used" in response.get_data(as_text=True)


def test_altered_reset_link_is_refused(app, client):
    registered(client)
    request_reset(client, "listener@example.com")

    response = client.get(reset_path(app) + "x")

    assert response.status_code == 400


# AC 10 — a weak new password is rejected and the old one still works.

def test_weak_new_password_is_rejected(app, client):
    registered(client)
    request_reset(client, "listener@example.com")

    response = choose_password(client, reset_path(app), password="short")

    assert response.status_code == 400
    assert "Choose a stronger password." in response.get_data(as_text=True)
    sign_in(client, "listener@example.com", password=PASSWORD)
    assert is_signed_in(client)
