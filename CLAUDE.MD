# CLAUDE.md

## What this is

Weekly Album Tracker is a tool for music listeners to keep up with music projects from various genres that are coming out for the current week.

- **The week.** "This week" is Sunday to Saturday in America/New_York. It includes projects still to come later in the week, such as Friday's albums when it's only Thursday. Friday is release day, and most projects drop then.
- **Projects** are albums, EPs and mixtapes. Each one shows its title, artist, release date, type and genre, plus a cover or the artist's photo when there is one.
- **The MVP slice** is sign in → see this week's releases → filter by a genre (for example Pop) → save a project to a new named list. In `docs/backlog.md` that's US1 (sign in and password reset), US2 (this week), US3 (genre filter) and US4 (save to a named list).
- **What it isn't.** It isn't a music player: listening happens on the listener's streaming service, through a link. It won't show sales or streaming numbers (US9) and won't have comments (US10). The digest (US5), artist pages (US6), sorting (US7) and past weeks (US8) come after the MVP.

## Who uses it

Fans of music who want to stay in the loop with music discourse and expand their music taste.

## Stack

**The product is planned as Flutter on Firebase** (`docs/decisions/0006-stack-flutter-firebase.md`, `docs/03-architecture.md`). That build hasn't started.

| Layer | Choice |
|---|---|
| App | Flutter (Dart), built for the web first; Android and iOS later from the same code |
| Sign-in | Firebase Authentication: email and password, with reset emails sent by Firebase |
| Data | Cloud Firestore: `releases` (artist and genres copied into each release, plus a `weekStart` field) and `users/{uid}/lists/{listId}/entries/{releaseId}`. Owner-only security rules keep each listener's lists private |
| Release import | A scheduled Cloud Function in Python. It reads Wikipedia's "List of <year> albums", then fills in genre, type, cover, artist photo and link from Deezer |
| Hosting | Firebase Hosting. Cloud Functions need the Blaze (pay-as-you-go) plan |

**The code in `src/` today is the Flask prototype**, which works for US1 and US2. It's Python 3.11+, Flask 3, SQLite and pytest (decisions 0002–0005).

- **Install:** `pip install -e ".[dev]"`. A `.venv` already exists.
- **Tests:** `.venv\Scripts\python.exe -m pytest`.
- **Run:** `.venv\Scripts\flask.exe --app album_tracker run --debug`, then open http://127.0.0.1:5000.
- **Import this week's releases:** set `DATA_CONTACT` (Wikipedia asks API users to identify themselves), then run `flask --app album_tracker import-releases`. There's also `seed-demo` for made-up data and `load-releases <csv>`.
- **Carried into the Firebase build:**
  - `sources.py` (the Wikipedia and Deezer import) and `genres.py` (the shared broad genres) move into the Cloud Function.
  - `week.py` (the Sun–Sat rule) is ported to Dart.
  - The UI tokens in `docs/design/prototype1/index.html` carry over to the Flutter screens.
- **Replaced:** sign-in, reset and the SQLite schema.

## Where things are

- `docs/01-concept-brief.md`, `docs/02-prd.md`: the problem, goals, constraints (§5) and open questions (§8)
- `docs/backlog.md`: user stories US1–US10 with acceptance criteria, and the MVP slice
- `docs/03-architecture.md`: the architecture summary
- `docs/decisions/`: one record per decision, numbered
- `docs/design/`: `gaps.md` (where the stories and the prototype disagree) and `prototype1/index.html` (UI direction, colours and type)
