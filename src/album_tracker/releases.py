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
    artist_id: int | None = None

    @property
    def type_label(self) -> str:
        return TYPES.get(self.type, self.type.title())


def releases_where(condition: str, params: tuple = ()) -> list[Release]:
    """Projects matching an SQL condition on `p` (the project table), by date then title."""
    db = get_db()
    rows = db.execute(
        f"""SELECT p.id, p.title, a.name AS artist, p.type, p.release_date, p.cover_url, p.link_url, p.source,
                   a.photo_url AS artist_photo_url, a.id AS artist_id
            FROM project p JOIN artist a ON a.id = p.artist_id
            WHERE {condition}
            ORDER BY p.release_date, p.title COLLATE NOCASE""", params).fetchall()
    releases = {row["id"]: Release(row["id"], row["title"], row["artist"], row["type"],
                                   date.fromisoformat(row["release_date"]),
                                   cover_url=row["cover_url"], artist_photo_url=row["artist_photo_url"],
                                   link_url=row["link_url"], source=row["source"],
                                   artist_id=row["artist_id"]) for row in rows}
    for row in db.execute(
            f"""SELECT pg.project_id, g.name
                FROM project_genre pg
                JOIN genre g ON g.id = pg.genre_id
                JOIN project p ON p.id = pg.project_id
                WHERE {condition}
                ORDER BY g.name COLLATE NOCASE""", params):
        releases[row["project_id"]].genres.append(row["name"])
    return list(releases.values())


def released_between(first: date, last: date) -> list[Release]:
    """Every project released from `first` to `last`, inclusive, in any genre."""
    return releases_where("p.release_date BETWEEN ? AND ?", (first.isoformat(), last.isoformat()))


def release_by_id(project_id: int) -> Release | None:
    found = releases_where("p.id = ?", (project_id,))
    return found[0] if found else None


def this_week() -> list[Release]:
    days = week.week_of(week.today())
    return released_between(days[0], days[-1])


# ---------- Artists (backlog US6) ----------

@dataclass
class PastRelease:
    title: str
    type: str
    release_date: date
    cover_url: str | None = None

    @property
    def type_label(self) -> str:
        return TYPES.get(self.type, self.type.title())


def artist_by_id(artist_id: int) -> sqlite3.Row | None:
    return get_db().execute(
        "SELECT id, name, photo_url, description, description_url FROM artist WHERE id = ?",
        (artist_id,)).fetchone()


def discography(artist_id: int) -> list[PastRelease]:
    """The artist's releases from before this week, newest first."""
    sunday = week.week_of(week.today())[0]
    return [PastRelease(row["title"], row["type"], date.fromisoformat(row["release_date"]), row["cover_url"])
            for row in get_db().execute(
                """SELECT title, type, release_date, cover_url FROM artist_release
                   WHERE artist_id = ? AND release_date < ?
                   ORDER BY release_date DESC, title COLLATE NOCASE""",
                (artist_id, sunday.isoformat()))]


def save_artist_profile(db: sqlite3.Connection, artist: str, description: str | None = None,
                        description_url: str | None = None, past: list[PastRelease] = (),
                        deezer_id: int | None = None) -> None:
    """Store what we found about an artist, and note that we looked, even if we found nothing."""
    db.execute("INSERT OR IGNORE INTO artist (name) VALUES (?)", (artist,))
    [artist_id] = db.execute("SELECT id FROM artist WHERE name = ?", (artist,)).fetchone()
    db.execute("""UPDATE artist SET description = coalesce(?, description),
                                    description_url = coalesce(?, description_url),
                                    deezer_id = coalesce(?, deezer_id),
                                    profile_checked_at = CURRENT_TIMESTAMP
                  WHERE id = ?""", (description, description_url, deezer_id, artist_id))
    for release in past:
        db.execute("""INSERT OR REPLACE INTO artist_release (artist_id, title, type, release_date, cover_url)
                      VALUES (?, ?, ?, ?, ?)""",
                   (artist_id, release.title, release.type, release.release_date.isoformat(), release.cover_url))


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
    (5, "Paper Satellites", "Mira Sol", "ep", ["Pop"]),
    (5, "Velvet Hours", "Junie Adair", "album", ["R&B", "Soul"]),
    (5, "Second Skin", "Odessa Rae", "album", ["Pop"]),
    (5, "Dust & Dial Tone", "Wren Calloway", "album", ["Country"]),
    (5, "Blue Room Sessions", "Theo Marsh Trio", "album", ["Jazz"]),
    (5, "Fuego Lento", "Las Brasas", "ep", ["Latin"]),
    (5, "Low Orbit", "Kairo Vance", "album", ["Electronic"]),
    (5, "Ashes Forward", "Iron Meridian", "album", ["Metal"]),
    (6, "Lagos After Dark", "Tobi Adeyemi", "ep", ["Afrobeats"]),
    (6, "Paper Planets", "Odessa Rae", "ep", ["Pop", "Electronic"]),
    (6, "Concrete Garden", "Block Theory", "album", ["Hip-hop"]),
    (8, "Next Week Already", "Early Birds", "album", ["Pop"]),
]

# Made-up artist profiles: (description, [(years ago, title, type)]).
# Block Theory is left out on purpose, to show the no-description and debut fallbacks.
DEMO_ARTISTS = {
    "The Low Tides": (
        "The Low Tides are a four-piece rock band from Portland, Maine, known for slow-building, "
        "reverb-heavy songs about the sea and small towns. They formed in 2014 and record live to tape.",
        [(2, "Saltwater Hymns", "album"), (5, "Undertow", "album"), (7, "Breakwater", "ep")]),
    "Mira Sol": (
        "Mira Sol is a pop singer and songwriter from Miami whose bright, bilingual hooks first spread "
        "through short videos. She writes and co-produces all of her own songs.",
        [(1, "Golden Hour Club", "album"), (3, "First Light", "ep")]),
    "Odessa Rae": (
        "Odessa Rae is a synth-pop artist from Toronto. Her songs pair glossy 1980s production with "
        "candid, conversational lyrics.",
        [(2, "Mirror Talk", "album")]),
}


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
        for artist, (description, past) in DEMO_ARTISTS.items():
            save_artist_profile(db, artist, description, past=[
                PastRelease(title, type, sunday.replace(year=sunday.year - years_ago, day=min(sunday.day, 28)))
                for years_ago, title, type in past])
    click.echo(f"Added {len(DEMO)} made-up releases around the week of {sunday:%b} {sunday.day}.")


def init_app(app):
    app.cli.add_command(load_releases_command)
    app.cli.add_command(seed_demo_command)
