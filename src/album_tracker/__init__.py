"""Weekly Album Tracker: this week's new albums, in any genre."""

import os
import secrets
from pathlib import Path

from flask import Flask

from . import auth, db, releases, sources, views, week


# What .env.example has for every secret. A setting still at this, or blank, counts as not set.
PLACEHOLDER = "YOUR_KEY_HERE"


def setting(name):
    """An environment setting, or None if it's missing, blank or still the .env.example placeholder."""
    value = (os.environ.get(name) or "").strip()
    return None if value in ("", PLACEHOLDER) else value


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=os.path.join(app.instance_path, "album_tracker.sqlite"),
        WEEK_TIMEZONE="America/New_York",
        PASSWORD_RESET_MAX_AGE=60 * 60,  # seconds a reset link stays valid
        # Contact sent to Wikipedia and Deezer in the User-Agent, as their API policies ask.
        DATA_CONTACT=setting("DATA_CONTACT"),
        # Last.fm API key, for genres from artist tags when Wikipedia and Deezer have none.
        LASTFM_API_KEY=setting("ARTIST_TAG"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = setting("SECRET_KEY") or _instance_secret(app)

    db.init_app(app)
    auth.init_app(app)
    week.init_app(app)
    releases.init_app(app)
    sources.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(views.bp)
    return app


def _instance_secret(app) -> str:
    """Generate a secret key once and keep it in the instance folder."""
    path = Path(app.instance_path) / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text().strip()
