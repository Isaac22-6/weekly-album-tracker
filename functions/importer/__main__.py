"""Run the import by hand, against the emulator or a real project.

    python -m importer import [--week-of 2026-11-13]        # Wikipedia + Deezer (+ Last.fm with ARTIST_TAG)
    python -m importer seed-demo                            # made-up releases around this week
    python -m importer copy-sqlite <album_tracker.sqlite>   # copy the Flask prototype's releases

Set FIRESTORE_EMULATOR_HOST=127.0.0.1:8180 to write to the emulator. Without it, the Admin SDK uses
your Google credentials (`gcloud auth application-default login`) and GOOGLE_CLOUD_PROJECT.
DATA_CONTACT and ARTIST_TAG are read from the environment, or from the repo's .env.
"""

import argparse
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

from . import demo, sources, week
from .models import PastRelease
from .store import FirestoreStore

EMULATOR_PROJECT = "demo-weekly-album-tracker"


def load_dotenv() -> None:
    """Fill in unset variables from the repo's .env, then functions/.env."""
    here = Path(__file__).resolve()
    for env in [here.parents[2] / ".env", here.parents[1] / ".env"]:
        if not env.exists():
            continue
        for line in env.read_text(encoding="utf-8").splitlines():
            name, sep, value = line.partition("=")
            value = value.strip().strip('"')
            # Blank, or still .env.example's YOUR_KEY_HERE: not set, so the next file can set it.
            if sep and not line.lstrip().startswith("#") and value not in ("", "YOUR_KEY_HERE"):
                os.environ.setdefault(name.strip(), value)


def open_store() -> FirestoreStore:
    if os.environ.get("FIRESTORE_EMULATOR_HOST"):
        # The emulator takes anyone; no Google sign-in needed.
        from google.auth.credentials import AnonymousCredentials
        from google.cloud import firestore
        project = os.environ.get("GOOGLE_CLOUD_PROJECT") or EMULATOR_PROJECT
        return FirestoreStore(firestore.Client(project=project, credentials=AnonymousCredentials()))
    import firebase_admin
    if not firebase_admin._apps:
        project = os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("GCLOUD_PROJECT")
        if not project and os.environ.get("FIRESTORE_EMULATOR_HOST"):
            project = EMULATOR_PROJECT
        firebase_admin.initialize_app(options={"projectId": project} if project else None)
    return FirestoreStore()


def copy_sqlite(store, path: str) -> int:
    """Copy releases and artist profiles from the Flask prototype's SQLite database."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    genres: dict[int, list[str]] = {}
    for row in db.execute("SELECT pg.project_id, g.name FROM project_genre pg JOIN genre g ON g.id = pg.genre_id"):
        genres.setdefault(row["project_id"], []).append(row["name"])
    count = 0
    for row in db.execute("SELECT p.*, a.name AS artist, a.photo_url FROM project p JOIN artist a ON a.id = p.artist_id"):
        store.save_release(row["title"], row["artist"], row["type"], date.fromisoformat(row["release_date"]),
                           sorted(genres.get(row["id"], [])), cover_url=row["cover_url"],
                           link_url=row["link_url"], artist_photo_url=row["photo_url"], source=row["source"])
        count += 1
    for artist in db.execute("SELECT * FROM artist WHERE profile_checked_at IS NOT NULL"):
        past = [PastRelease(r["title"], r["type"], date.fromisoformat(r["release_date"]), r["cover_url"])
                for r in db.execute("SELECT * FROM artist_release WHERE artist_id = ?", (artist["id"],))]
        store.save_artist_profile(artist["name"], artist["description"], artist["description_url"],
                                  past=past, deezer_id=artist["deezer_id"])
    db.close()
    return count


def main(argv=None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="python -m importer")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("import", help="import a week's releases from Wikipedia")
    run.add_argument("--week-of", type=date.fromisoformat, help="any day in the week, like 2026-11-13")
    commands.add_parser("seed-demo", help="add made-up releases around this week")
    copy = commands.add_parser("copy-sqlite", help="copy the Flask prototype's releases")
    copy.add_argument("path")
    args = parser.parse_args(argv)

    store = open_store()
    if args.command == "seed-demo":
        print(f"Added {demo.seed_demo(store, week.today())} made-up releases around this week.")
    elif args.command == "copy-sqlite":
        print(f"Copied {copy_sqlite(store, args.path)} releases.")
    else:
        days = week.week_of(args.week_of or week.today())
        settings = sources.Settings(os.environ.get("DATA_CONTACT"), os.environ.get("ARTIST_TAG"))
        print(f"Importing releases for {days[0]:%b} {days[0].day} – {days[-1]:%b} {days[-1].day}, {days[-1].year}…")
        try:
            saved, matched = sources.import_week(days, store, sources.http_fetcher(settings), settings)
        except sources.SourceError as problem:
            print(f"Import stopped: {problem}. Nothing was changed.", file=sys.stderr)
            return 1
        print(f"Saved {saved} release{'s' * (saved != 1)}. Found {matched} on Deezer for covers and links.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
