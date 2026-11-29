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

**The product is Flutter on Firebase** (`docs/decisions/Stack-decision-record.md`, `docs/03-architecture.md`). The build in `app/`, `functions/`, `firestore.rules` and `rules-tests/` has every screen the prototype has. `docs/firebase-build.md` covers running it on the emulators, testing, deploying and where it differs from the prototype.

- **Toolchain:** Flutter 3.44.9 in `%USERPROFILE%\dev\flutter\bin`, Node and the Firebase CLI, and Java 21 for the emulators. The Firebase project id is `demo-weekly-album-tracker`, which only exists in the emulators, so no login is needed. The app talks to the emulators unless it's built with `--dart-define=USE_EMULATORS=false`.
- **Tests:** `flutter test` in `app/`; `venv\Scripts\python -m pytest tests` in `functions/`; `npm run test:emulator` in `rules-tests/`.
- **Keep in step:** `app/lib/genres.dart` lists the same broad genres as `functions/importer/genres.py`. Release and artist document ids come from `functions/importer/models.py`.

| Layer | Choice |
|---|---|
| App | Flutter (Dart), built for the web first; Android and iOS later from the same code |
| Sign-in | Firebase Authentication: email and password, with reset emails sent by Firebase |
| Data | Cloud Firestore: `releases` (artist and genres copied into each release, plus a `weekStart` field) and `users/{uid}/lists/{listId}/entries/{releaseId}`. Owner-only security rules keep each listener's lists private |
| Release import | A scheduled Cloud Function in Python. It reads Wikipedia's "List of <year> albums", then fills in genre, type, cover, artist photo and link from Deezer, and missing genres from Last.fm tags (`ARTIST_TAG`) |
| Hosting | Firebase Hosting. Cloud Functions need the Blaze (pay-as-you-go) plan |

**The code in `src/` is the Flask prototype**, kept as the reference. It's Python 3.11+, Flask 3, SQLite and pytest (decisions 0002–0005).

- **Install:** `pip install -e ".[dev]"`. A `.venv` already exists.
- **Tests:** `.venv\Scripts\python.exe -m pytest`.
- **Run:** `.venv\Scripts\flask.exe --app album_tracker run --debug`, then open http://127.0.0.1:5000.
- **Import this week's releases:** set `DATA_CONTACT` (Wikipedia asks API users to identify themselves), then run `flask --app album_tracker import-releases`. Run it each week (or with `--week-of YYYY-MM-DD`): "This week" only shows what's been imported. With `ARTIST_TAG` (a Last.fm API key) in `.env`, releases with no genre from Wikipedia or Deezer get one from the artist's Last.fm tags. There's also `seed-demo` for made-up data and `load-releases <csv>`.
- **Carried into the Firebase build:**
  - `sources.py` and `genres.py` became `functions/importer/`.
  - `week.py` became `app/lib/week.dart`.
  - The UI tokens became `app/lib/theme.dart`.
- **Replaced:** sign-in, reset and the SQLite schema.

## Where things are

- `docs/01-concept-brief.md`, `docs/02-prd.md`: the problem, goals, constraints (§5) and open questions (§8)
- `docs/backlog.md`: user stories US1–US10 with acceptance criteria, and the MVP slice
- `docs/03-architecture.md`: the architecture summary
- `docs/decisions/`: one record per decision, numbered
- `docs/design/`: `gaps.md` (where the stories and the prototype disagree) and `prototype1/index.html` (UI direction, colours and type)
