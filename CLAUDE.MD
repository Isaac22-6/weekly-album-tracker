# CLAUDE.md

## What this is
Weekly Album Tracker: a tool for music listeners to keep up with the albums, EPs and mixtapes coming out this week, across genres.

- **The week.** "This week" is Sunday to Saturday in America/New_York. It includes projects still to come later in the week, such as Friday's albums when it's only Thursday. Friday is release day, and most projects drop then.
- **Projects** are albums, EPs and mixtapes. Each one shows its title, artist, release date, type and genre, plus a cover or the artist's photo when there is one. A collaboration describes each of its artists separately (US6).
- **The MVP slice** is sign in → see this week's releases → filter by a genre (for example Pop) → save a project to a new named list. In `docs/backlog.md` that's US1 (sign in and password reset), US2 (this week), US3 (genre filter) and US4 (save to a named list).
- **What it isn't.** It isn't a music player: listening happens on the listener's streaming service, through a link. It won't show sales or streaming numbers (US9) and won't have comments (US10). The digest (US5), artist pages (US6), sorting (US7) and past weeks (US8) come after the MVP.

## Who uses it
- **Listeners**: fans who want to stay in the loop with music discourse and expand their taste. They check the week's releases, filter by the genres they like and save projects to their own named lists. Their lists are private to them.

## Conventions
- **The product is Flutter on Firebase** (`app/`, `functions/`, `firestore.rules`, `rules-tests/`). See `docs/decisions/0006-flutter-on-firebase.md` and `docs/03-architecture.md`.
- **`src/` is the Flask prototype**, kept as the reference (Python 3.11+, Flask 3, SQLite, pytest). From it, `sources.py` and `genres.py` became `functions/importer/`, `week.py` became `app/lib/week.dart`, and the UI tokens became `app/lib/theme.dart`. Sign-in, reset and the SQLite schema were replaced.
- **Requirements live in `docs/`.** If a request contradicts them, say so rather than guessing.
- **Keep in step:** `app/lib/genres.dart` lists the same broad genres as `functions/importer/genres.py`. Release and artist document ids come from `functions/importer/models.py`.
- **Releases and artists are written only by the import** (Admin SDK). The app reads them, and writes only the signed-in listener's own lists.

| Layer | Choice |
|---|---|
| App | Flutter (Dart), built for the web first; Android and iOS later from the same code |
| Sign-in | Firebase Authentication: email and password, with reset emails sent by Firebase |
| Data | Cloud Firestore: `releases` (artist and genres copied into each release, plus `weekStart`, and `credits` for a collaboration), `artists`, and `users/{uid}/lists/{listId}/entries/{releaseId}`. Owner-only security rules keep each listener's lists private |
| Release import | A scheduled Cloud Function in Python. It reads Wikipedia's "List of <year> albums", then fills in genre, type, cover, artist photo and link from Deezer, and missing genres from Last.fm tags (`ARTIST_TAG`) |
| Hosting | Firebase Hosting. Cloud Functions need the Blaze (pay-as-you-go) plan |

## Instructions for Claude

1. Stories and their acceptance criteria live in `docs/backlog.md`, grouped by user story (US1–US10). A new feature or change in behaviour starts there, as a story or a new acceptance criterion.
2. When an acceptance criterion changes, update `docs/test-plan.md` to map it to the tests that cover it.
3. When the build and a user story disagree, record it in `docs/design/gaps.md`.
4. A decision about stack, data or design gets recorded in `docs/decisions/`.
5. Stay on task. If you find a bug or an idea for later while working, add it to `docs/backlog.md` and say so, rather than fixing it on the side.
6. Build features in the Firebase build. Change the prototype in `src/` only when asked.
7. We test what we write: widget and unit tests in `app/test/`, import tests in `functions/tests/`, security-rule tests in `rules-tests/`.
8. A change isn't done until the tests pass, `flutter analyze` is clean and the app runs on the emulators without error.
9. Commit only when asked, and never on `master`: work on a branch.

## Running it
Run from the repo root on Windows (PowerShell). `docs/firebase-build.md` is the full reference for the Firebase build: emulators, tests, deploying, and where it differs from the prototype. **The quick way:** double-click `start-local.cmd`. It starts the emulators, imports this week's releases and opens the app at http://127.0.0.1:5002.

| Part | Install (once) | Start | Test | Port |
|---|---|---|---|---|
| Emulators (Auth, Firestore, Hosting) | `npm install -g firebase-tools` | `firebase emulators:start --only auth,firestore,hosting` | | 9099 Auth, 8180 Firestore, 5002 Hosting, 4000 UI |
| `app/` (release build) | `flutter pub get` | `flutter build web`, then served by the Hosting emulator | `flutter analyze; flutter test` | 5002 |
| `app/` (debug, hot reload) | | F5 → "App on emulators (hot reload)", or `start-dev.cmd` | | 5003 |
| `functions/` (import) | `py -3.12 -m venv venv; venv\Scripts\pip install -r requirements-dev.txt` | `$env:FIRESTORE_EMULATOR_HOST="127.0.0.1:8180"; venv\Scripts\python -m importer import` (or `seed-demo`) | `venv\Scripts\python -m pytest tests` | |
| `rules-tests/` | `npm install` | | `npm run test:emulator` | |
| `src/` (Flask prototype) | `pip install -e ".[dev]"` (`.venv` already exists) | `.venv\Scripts\flask.exe --app album_tracker run --debug` | `.venv\Scripts\python.exe -m pytest` | 5000 |

The prototype's import is `flask --app album_tracker import-releases` (or `--week-of YYYY-MM-DD`), plus `seed-demo` for made-up data and `load-releases <csv>`. "This week" only shows what's been imported, so run an import each week.

Gotchas on this machine:
- Flutter 3.44.9 is not on `PATH`: it's in `%USERPROFILE%\dev\flutter\bin`. The emulators need Java 21.
- The Firebase project id is `demo-weekly-album-tracker`, which only exists in the emulators, so no login is needed. The app talks to the emulators unless it's built with `--dart-define=USE_EMULATORS=false`.
- Two Python environments: `.venv` at the root for the prototype, `functions\venv` for the import.
- The import needs `DATA_CONTACT` (Wikipedia asks API users to identify themselves) in `.env` or `functions\.env`. `ARTIST_TAG` (a Last.fm API key) is optional: with it, releases with no genre get one from Last.fm.
- Stop the emulators with Ctrl+C in their window, so `emulator-data\` is saved. Closing the window with the X loses what changed. Don't leave emulators or dev servers running when you finish.
- On port 5002, reloading the page signs you out (`app/lib/emulator_session.dart`). Debug runs on 5003 keep you signed in.
- Password reset emails aren't sent in the emulator: the link appears in the emulator's terminal and in the UI's Authentication tab.
- Never commit `.env`, `functions\.env`, `emulator-data\`, `service-account.json` or the virtual environments; they are git-ignored.

## Where things are
- `docs/01-concept-brief.md`, `docs/02-prd.md`: the problem, goals, constraints (§5) and open questions (§8)
- `docs/backlog.md`: user stories US1–US10 with acceptance criteria, and the MVP slice
- `docs/test-plan.md`: each acceptance criterion and the tests that cover it
- `docs/03-architecture.md`: the architecture summary
- `docs/decisions/`: one record per decision
- `docs/design/`: `gaps.md` (where the stories and the build disagree) and `prototype1/index.html` (UI direction, colours and type)
