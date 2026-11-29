# Weekly Album Tracker

Find the most anticipated new albums of the week, in any genre.

## Why

Tired of the same music on repeat? Streaming home pages usually recommend songs like the ones you just played, so you don't see much of what's actually new. Weekly Album Tracker shows you each week's most anticipated album releases across genres, so you can find new artists and grow your playlist without spending hours searching.

## Who it's for

Music listeners who want to discover new albums and artists and stay current with new releases, without spending a lot of time doing it.

## How it works

1. Pick the genres you care about.
2. See this week's most anticipated albums in those genres.
3. Add the songs you like to your playlist.

## Getting started

The app is built with Flutter and Firebase: a Flutter web app in `app/`, Firebase Authentication and Cloud Firestore, and a scheduled Cloud Function in `functions/` that imports each week's releases. [docs/firebase-build.md](docs/firebase-build.md) explains how to run it on the Firebase emulators, test it and deploy it.

The Flask prototype it grew from is still in `src/`, and the rest of this section is about that prototype.

Weekly Album Tracker is in early development. So far you can create an account, sign in, sign out, reset a forgotten password and see this week's new releases across all genres. No email service is connected yet, so password reset emails are printed in the terminal running the app. Copy the link from there. The stack is Python, Flask and SQLite (see [decision 0002](docs/decisions/0002-stack-and-sign-in.md)).

```sh
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
flask --app album_tracker run   # then open http://127.0.0.1:5000
pytest                          # run the tests
```

### Getting this week's releases

The This week page starts empty. To fill it with real releases, import them from Wikipedia's list of albums, with genres, covers and links filled in from Deezer ([decision 0005](docs/decisions/0005-wikipedia-and-deezer.md)). Both are free and need no account. Set a contact first, because Wikipedia asks API users to identify themselves:

```powershell
$env:DATA_CONTACT = "you@example.com"              # macOS/Linux: export DATA_CONTACT=you@example.com
flask --app album_tracker import-releases           # this week
flask --app album_tracker import-releases --week-of 2026-10-09   # another week
```

Run it again later in the week to pick up covers for albums that weren't on Deezer before their release day. Running it twice updates releases instead of duplicating them.

Other ways to fill the page ([decision 0004](docs/decisions/0004-release-data.md)):

```sh
flask --app album_tracker seed-demo                   # made-up releases for this week, for demos
flask --app album_tracker load-releases releases.csv  # your own CSV
```

The CSV needs the columns `title,artist,type,release_date,genres`, for example `Glass Harbor,The Low Tides,album,2026-10-02,Rock;Indie`.
