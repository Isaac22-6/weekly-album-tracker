"""Settings from .env: a value left as .env.example's YOUR_KEY_HERE counts as not set."""

from album_tracker import create_app, setting


def test_placeholder_and_blank_settings_count_as_not_set(monkeypatch):
    monkeypatch.setenv("ARTIST_TAG", "YOUR_KEY_HERE")
    monkeypatch.setenv("DATA_CONTACT", "  ")
    assert setting("ARTIST_TAG") is None
    assert setting("DATA_CONTACT") is None
    assert setting("NOT_IN_THE_ENVIRONMENT") is None

    monkeypatch.setenv("ARTIST_TAG", "real-key")
    assert setting("ARTIST_TAG") == "real-key"


def test_placeholder_secret_key_is_not_used(monkeypatch, tmp_path):
    monkeypatch.setenv("SECRET_KEY", "YOUR_KEY_HERE")
    monkeypatch.setenv("ARTIST_TAG", "YOUR_KEY_HERE")
    app = create_app({"DATABASE": str(tmp_path / "test.sqlite")})

    assert app.config["SECRET_KEY"] != "YOUR_KEY_HERE"
    assert app.config["LASTFM_API_KEY"] is None
