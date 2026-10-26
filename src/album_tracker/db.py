import sqlite3
from contextlib import closing
from pathlib import Path

from flask import current_app, g

SCHEMA = Path(__file__).with_name("schema.sql")

# Columns added after a table first shipped: (table, column, definition).
# CREATE TABLE IF NOT EXISTS won't add them to an existing database, so init_db does.
ADDED_COLUMNS = [
    ("project", "cover_url", "TEXT"),
    ("project", "link_url", "TEXT"),
    ("project", "source", "TEXT NOT NULL DEFAULT 'csv'"),
    ("artist", "photo_url", "TEXT"),
    ("artist", "description", "TEXT"),
    ("artist", "description_url", "TEXT"),
    ("artist", "deezer_id", "INTEGER"),
    ("artist", "profile_checked_at", "TEXT"),
]


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(app):
    """Create any missing tables. Existing data is left alone."""
    with closing(sqlite3.connect(app.config["DATABASE"])) as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        for table, column, definition in ADDED_COLUMNS:
            existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            if column not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        conn.commit()


def init_app(app):
    init_db(app)
    app.teardown_appcontext(close_db)
