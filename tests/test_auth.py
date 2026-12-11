"""US1 (backlog) / US2 (PRD): sign up and sign in with email and password."""

from datetime import date

from album_tracker.week import week_of
from conftest import PASSWORD, sign_in, sign_out, sign_up


def is_signed_in(client) -> bool:
    return client.get("/releases").status_code == 200


# AC 1 — a valid, unused email and a strong password create an account and sign in.

def test_sign_up_creates_account_and_signs_in(client, query):
    response = sign_up(client, "new@example.com")

    assert response.status_code == 302
    assert response.headers["Location"] == "/releases"
    assert query("SELECT email FROM user") == [("new@example.com",)]
    page = client.get("/releases").get_data(as_text=True)
    assert "new@example.com" in page


def test_sign_up_stores_password_hashed(client, query):
    sign_up(client, "new@example.com")

    [(stored,)] = query("SELECT password_hash FROM user")
    assert PASSWORD not in stored
    assert stored.startswith(("scrypt:", "pbkdf2:"))


def test_sign_up_rejects_weak_passwords(client, query):
    for weak in ["short1!", "listen2music", "listen!music", "listen 2music"]:
        response = sign_up(client, "new@example.com", password=weak)
        assert response.status_code == 400
        assert "Choose a stronger password." in response.get_data(as_text=True)
    assert query("SELECT * FROM user") == []
    assert not is_signed_in(client)


def test_sign_up_rejects_invalid_email(client, query):
    response = sign_up(client, "not-an-email")

    assert response.status_code == 400
    assert "Enter an email address like name@example.com." in response.get_data(as_text=True)
    assert query("SELECT * FROM user") == []


# AC 2 — a returning user with the right password is signed in to their own account.

def test_sign_in_with_correct_password(client):
    sign_up(client, "listener@example.com")
    sign_out(client)
    assert not is_signed_in(client)

    response = sign_in(client, "listener@example.com")

    assert response.status_code == 302
    assert response.headers["Location"] == "/releases"
    assert "listener@example.com" in client.get("/releases").get_data(as_text=True)


def test_sign_in_ignores_email_case_and_spaces(client):
    sign_up(client, "listener@example.com")
    sign_out(client)

    sign_in(client, "  Listener@Example.COM ")

    assert is_signed_in(client)


def test_account_survives_app_restart(make_app):
    sign_up(make_app().test_client(), "listener@example.com")

    restarted = make_app().test_client()
    sign_in(restarted, "listener@example.com")

    assert is_signed_in(restarted)


# AC 3 — a wrong password is denied with a message; no account or session is created.

def test_wrong_password_is_denied(client, query):
    sign_up(client, "listener@example.com")
    sign_out(client)

    response = sign_in(client, "listener@example.com", password="wrong-password1")

    assert response.status_code == 401
    assert "don&#39;t match an account" in response.get_data(as_text=True)
    assert not is_signed_in(client)
    assert len(query("SELECT * FROM user")) == 1


def test_unknown_email_gets_the_same_message(client, query):
    response = sign_in(client, "nobody@example.com")

    assert response.status_code == 401
    assert "don&#39;t match an account" in response.get_data(as_text=True)
    assert not is_signed_in(client)
    assert query("SELECT * FROM user") == []


# AC 4 — signing up with a registered email is rejected with a clear error.

def test_duplicate_email_is_rejected(client, query):
    sign_up(client, "listener@example.com")
    sign_out(client)

    response = sign_up(client, "LISTENER@example.com", password="another1pass!")

    assert response.status_code == 400
    assert "An account with this email already exists." in response.get_data(as_text=True)
    assert len(query("SELECT * FROM user")) == 1
    assert not is_signed_in(client)


# AC 5 — two accounts each see only their own lists.

def test_each_account_sees_only_its_own_lists(app, query):
    alice, bobby = app.test_client(), app.test_client()
    sign_up(alice, "alice@example.com")
    sign_up(bobby, "bobby@example.com")
    for email, name in [("alice@example.com", "Alice's Friday picks"),
                        ("bobby@example.com", "Bobby's road trip")]:
        query("INSERT INTO list (user_id, name) SELECT id, ? FROM user WHERE email = ?", (name, email))

    alice_page = alice.get("/lists").get_data(as_text=True)
    bobby_page = bobby.get("/lists").get_data(as_text=True)

    assert "Alice&#39;s Friday picks" in alice_page and "Bobby" not in alice_page
    assert "Bobby&#39;s road trip" in bobby_page and "Alice" not in bobby_page


# Sign-in comes first (PRD §5).

def test_signed_in_pages_require_sign_in(client):
    for path in ["/", "/releases", "/lists"]:
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"] == "/signin"


def test_sign_out_ends_the_session(client):
    sign_up(client, "listener@example.com")

    sign_out(client)

    assert not is_signed_in(client)


def test_forms_without_csrf_token_are_rejected(client, query):
    response = client.post("/signup", data={"email": "new@example.com", "password": PASSWORD})

    assert response.status_code == 400
    assert query("SELECT * FROM user") == []


# The Sun–Sat week shown on the sign-in page.

def test_week_runs_sunday_to_saturday():
    for day in [date(2026, 9, 27), date(2026, 10, 1), date(2026, 10, 3)]:
        days = week_of(day)
        assert days[0] == date(2026, 9, 27)  # Sunday
        assert days[-1] == date(2026, 10, 3)  # Saturday
    assert week_of(date(2026, 10, 4))[0] == date(2026, 10, 4)


# Show / hide password on both forms. It only changes the display; storage is unchanged.

def test_password_fields_have_show_toggle(client):
    for path in ["/signin", "/signup"]:
        page = client.get(path).get_data(as_text=True)
        assert 'aria-controls="password"' in page
        assert "password.js" in page
