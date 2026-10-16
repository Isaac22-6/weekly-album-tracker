"""This week's releases (backlog US2 / PRD US1, decision 0004)."""

import csv
import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta

import click
from flask.cli import with_appcontext

from . import week
from .db import get_db

TYPES = {"album": "Album", "ep": "EP", "mixtape": "Mixtape"}


@dataclass
class Release:
    id: int
    title: str
    artist: str
    type: str
    release_date: date
    cover_url: str | None = None
    artist_photo_url: str | None = None
    link_url: str | None = None
    source: str = "csv"
    genres: list[str] = field(default_factory=list)

    @property
    def type_label(self) -> str:
        return TYPES.get(self.type, self.type.title())


def released_between(first: date, last: date) -> list[Release]:
    """Every project released from `first` to `last`, inclusive, in any genre."""
    db = get_db()
    span = (first.isoformat(), last.isoformat())
    rows = db.execute(
        """SELECT p.id, p.title, a.name AS artist, p.type, p.release_date, p.cover_url, p.link_url, p.source,
                  a.photo_url AS artist_photo_url
           FROM project p JOIN artist a ON a.id = p.artist_id
           WHERE p.release_date BETWEEN ? AND ?
           ORDER BY p.release_date, p.title COLLATE NOCASE""", span).fetchall()
    releases = {row["id"]: Release(row["id"], row["title"], row["artist"], row["type"],
                                   date.fromisoformat(row["release_date"]),
                                   cover_url=row["cover_url"], artist_photo_url=row["artist_photo_url"],
                                   link_url=row["link_url"], source=row["source"]) for row in rows}
    for row in db.execute(
            """SELECT pg.project_id, g.name
               FROM project_genre pg
               JOIN genre g ON g.id = pg.genre_id
               JOIN project p ON p.id = pg.project_id
               WHERE p.release_date BETWEEN ? AND ?
               ORDER BY g.name COLLATE NOCASE""", span):
        releases[row["project_id"]].genres.append(row["name"])
    return list(releases.values())


def this_week() -> list[Release]:
    days = week.week_of(week.today())
    return released_between(days[0], days[-1])


def save_release(db: sqlite3.Connection, title: str, artist: str, type: str,
                 release_date: date, genres: list[str], *, cover_url: str | None = None,
                 link_url: str | None = None, artist_photo_url: str | None = None,
                 source: str = "csv") -> int:
    """Add a project, or update it if this artist already has one with this title.

    A cover, link or artist photo already saved is kept when the update doesn't have one.
    """
    db.execute("INSERT OR IGNORE INTO artist (name) VALUES (?)", (artist,))
    [artist_id] = db.execute("SELECT id FROM artist WHERE name = ?", (artist,)).fetchone()
    if artist_photo_url:
        db.execute("UPDATE artist SET photo_url = ? WHERE id = ?", (artist_photo_url, artist_id))
    [project_id] = db.execute(
        """INSERT INTO project (artist_id, title, type, release_date, cover_url, link_url, source)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT (artist_id, title) DO UPDATE SET
               type = excluded.type,
               release_date = excluded.release_date,
               cover_url = coalesce(excluded.cover_url, project.cover_url),
               link_url = coalesce(excluded.link_url, project.link_url),
               source = excluded.source
           RETURNING id""",
        (artist_id, title, type, release_date.isoformat(), cover_url, link_url, source)).fetchone()
    db.execute("DELETE FROM project_genre WHERE project_id = ?", (project_id,))
    for name in genres:
        db.execute("INSERT OR IGNORE INTO genre (name) VALUES (?)", (name,))
        db.execute("""INSERT OR IGNORE INTO project_genre (project_id, genre_id)
                      SELECT ?, id FROM genre WHERE name = ?""", (project_id, name))
    return project_id


def parse_row(row: dict) -> tuple:
    """(title, artist, type, release_date, genres) from a CSV row, or ValueError saying what's wrong."""
    title = (row.get("title") or "").strip()
    artist = (row.get("artist") or "").strip()
    type = (row.get("type") or "").strip().lower()
    raw_date = (row.get("release_date") or "").strip()
    genres = [g.strip() for g in (row.get("genres") or "").split(";") if g.strip()]
    if not title or not artist:
        raise ValueError("title and artist are required")
    if type not in TYPES:
        raise ValueError(f"type {type!r} must be album, EP or mixtape")
    try:
        release_date = date.fromisoformat(raw_date)
    except ValueError:
        raise ValueError(f"release_date {raw_date!r} isn't a date like 2026-10-02") from None
    return title, artist, type, release_date, genres


# Demo data: made-up projects, placed relative to the current week.
# (day offset from Sunday, title, artist, type, genres)
DEMO = [
    (-2, "Last Week's Leftovers", "The Back Catalogue", "album", ["Indie"]),
    (0, "Sunday Static", "Hollow Pines", "ep", ["Indie", "Rock"]),
    (2, "Neon Prayer", "Mira Sol", "album", ["Pop"]),
    (3, "Northbound Lines", "Cass Ferreira", "mixtape", ["Hip-hop"]),
    (5, "Glass Harbor", "The Low Tides", "album", ["Rock"]),
    (5, "Velvet Hours", "Junie Adair", "album", ["R&B", "Soul"]),
    (5, "Second Skin", "Odessa Rae", "album", ["Pop"]),
    (5, "Dust & Dial Tone", "Wren Calloway", "album", ["Country"]),
    (5, "Blue Room Sessions", "Theo Marsh Trio", "album", ["Jazz"]),
    (5, "Fuego Lento", "Las Brasas", "ep", ["Latin"]),
    (5, "Low Orbit", "Kairo Vance", "album", ["Electronic"]),
    (5, "Ashes Forward", "Iron Meridian", "album", ["Metal"]),
    (6, "Lagos After Dark", "Tobi Adeyemi", "ep", ["Afrobeats"]),
    (6, "Paper Planets", "Odessa Rae", "ep", ["Pop", "Electronic"]),
    (8, "Next Week Already", "Early Birds", "album", ["Pop"]),
]


@click.command("load-releases")
@with_appcontext
@click.argument("csv_file", type=click.File(encoding="utf-8-sig"))
def load_releases_command(csv_file):
    """Load releases from a CSV with columns title, artist, type, release_date, genres.

    Separate several genres with semicolons. Rows already loaded are updated, not duplicated.
    """
    db = get_db()
    loaded, skipped = 0, 0
    with db:
        for line, row in enumerate(csv.DictReader(csv_file), start=2):
            try:
                save_release(db, *parse_row(row))
            except ValueError as problem:
                click.echo(f"Skipped row {line}: {problem}.", err=True)
                skipped += 1
            else:
                loaded += 1
    click.echo(f"Loaded {loaded} release{'s' * (loaded != 1)}."
               + (f" Skipped {skipped}." if skipped else ""))


@click.command("seed-demo")
@with_appcontext
def seed_demo_command():
    """Fill the current week with made-up releases for demos."""
    sunday = week.week_of(week.today())[0]
    db = get_db()
    with db:
        for offset, title, artist, type, genres in DEMO:
            save_release(db, title, artist, type, sunday + timedelta(days=offset), genres, source="demo")
    click.echo(f"Added {len(DEMO)} made-up releases around the week of {sunday:%b} {sunday.day}.")


def init_app(app):
    app.cli.add_command(load_releases_command)
    app.cli.add_command(seed_demo_command)
