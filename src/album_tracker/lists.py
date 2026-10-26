"""Named lists of saved projects (backlog US4), and renaming, emptying and deleting them."""

import sqlite3

from .db import get_db
from .releases import Release, releases_where

MAX_NAME = 60

CHOOSE_LIST = "Choose a list, or name a new one."
NAME_LIST = "Name your new list."
NAME_THE_LIST = "Give the list a name."
NAME_TOO_LONG = f"Keep list names to {MAX_NAME} characters or fewer."
NAME_TAKEN = "You already have a list called “{}”."
ALREADY_SAVED = "Already in this list."
REMOVED = "Removed “{title}” from “{list}”."
LIST_DELETED = "Deleted “{}”."


def clean_list_name(raw: str, blank_error: str = NAME_LIST) -> tuple[str, str | None]:
    """(name with runs of spaces collapsed, what's wrong with it or None)."""
    name = " ".join(raw.split())
    if not name:
        return name, blank_error
    if len(name) > MAX_NAME:
        return name, NAME_TOO_LONG
    return name, None


def owned_list(user_id: int, list_id: int) -> sqlite3.Row | None:
    """The list, if it's this user's."""
    return get_db().execute("SELECT id, name FROM list WHERE id = ? AND user_id = ?",
                            (list_id, user_id)).fetchone()


def lists_for(user_id: int) -> list[sqlite3.Row]:
    return get_db().execute(
        "SELECT id, name FROM list WHERE user_id = ? ORDER BY name COLLATE NOCASE",
        (user_id,)).fetchall()


def lists_holding(user_id: int, project_id: int) -> set[int]:
    """Ids of this user's lists that already have the project."""
    return {row["list_id"] for row in get_db().execute(
        """SELECT e.list_id FROM list_entry e JOIN list l ON l.id = e.list_id
           WHERE l.user_id = ? AND e.project_id = ?""", (user_id, project_id))}


def entries_by_list(user_id: int) -> dict[int, list[Release]]:
    """Each of this user's list ids, with the projects saved to it."""
    saved = {r.id: r for r in releases_where(
        "p.id IN (SELECT e.project_id FROM list_entry e JOIN list l ON l.id = e.list_id WHERE l.user_id = ?)",
        (user_id,))}
    entries: dict[int, list[Release]] = {}
    for row in get_db().execute(
            """SELECT e.list_id, e.project_id FROM list_entry e JOIN list l ON l.id = e.list_id
               WHERE l.user_id = ? ORDER BY e.saved_at, e.rowid""", (user_id,)):
        entries.setdefault(row["list_id"], []).append(saved[row["project_id"]])
    return entries


def find_or_create_list(db: sqlite3.Connection, user_id: int, name: str) -> tuple[int, str]:
    """(id, name) of the user's list with this name, ignoring case, created if it's new."""
    row = db.execute("SELECT id, name FROM list WHERE user_id = ? AND name = ? COLLATE NOCASE",
                     (user_id, name)).fetchone()
    if row:
        return row["id"], row["name"]
    return db.execute("INSERT INTO list (user_id, name) VALUES (?, ?)", (user_id, name)).lastrowid, name


def add_to_list(db: sqlite3.Connection, list_id: int, project_id: int) -> bool:
    """Add the project to the list. False if it was already there, and nothing changes."""
    cursor = db.execute("INSERT OR IGNORE INTO list_entry (list_id, project_id) VALUES (?, ?)",
                        (list_id, project_id))
    return cursor.rowcount == 1


def name_taken(db: sqlite3.Connection, user_id: int, name: str, other_than: int) -> bool:
    """Whether another of the user's lists already has this name, ignoring case."""
    return db.execute("SELECT 1 FROM list WHERE user_id = ? AND name = ? COLLATE NOCASE AND id != ?",
                      (user_id, name, other_than)).fetchone() is not None


def rename_list(db: sqlite3.Connection, list_id: int, name: str) -> None:
    db.execute("UPDATE list SET name = ? WHERE id = ?", (name, list_id))


def remove_entry(db: sqlite3.Connection, list_id: int, project_id: int) -> bool:
    """Take the project out of the list. False if it wasn't there. The project itself stays."""
    cursor = db.execute("DELETE FROM list_entry WHERE list_id = ? AND project_id = ?", (list_id, project_id))
    return cursor.rowcount == 1


def delete_list(db: sqlite3.Connection, list_id: int) -> None:
    """Delete the list. Its entries go with it (ON DELETE CASCADE)."""
    db.execute("DELETE FROM list WHERE id = ?", (list_id,))
