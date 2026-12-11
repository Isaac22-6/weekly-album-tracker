# Weekly Album Tracker

Find the most anticipated new albums of the week, in any genre.

## How to run it

**What it is:** a web app for music listeners that shows this week's album, EP and mixtape releases across genres, so they can filter by the genres they like and save projects to their own named lists.

The repo has two versions of the app. Every step below has a part for each, so follow the part for the one you're running:

- **The Flask app** (`src/`): Python, Flask and SQLite. It's the quickest to run and works the same on Windows, macOS and Linux.
- **The Flutter + Firebase app** (`app/` and `functions/`): the product build. A Flutter web app with Firebase Authentication and Cloud Firestore, run on your computer on the Firebase emulators. No Firebase account or login is needed.

To just use the app without running anything, open https://weekly-album-tracker.web.app and create an account.

### You need

**For the Flask app:**

| Install | Version | Check with |
|---|---|---|
| [Git](https://git-scm.com/downloads) | Any | `git --version` |
| [Python](https://www.python.org/downloads/) | 3.11 or newer. On Windows, tick **Add python.exe to PATH** in the installer | `python --version` (macOS/Linux: `python3 --version`) |

**For the Flutter + Firebase app:**

| Install | Version | Check with |
|---|---|---|
| [Git](https://git-scm.com/downloads) | Any | `git --version` |
| [Flutter SDK](https://docs.flutter.dev/get-started/install) | 3.44 (it brings Dart 3.12) | `flutter --version` |
| [Node.js](https://nodejs.org/) | 20 or newer | `node -v` |
| Firebase CLI: `npm install -g firebase-tools` | 15 or newer | `firebase --version` |
| [Java JDK](https://adoptium.net/) | 21 or newer, for the Firestore emulator | `java -version` |
| [Python](https://www.python.org/downloads/) | 3.12 or newer, for the release import | `python --version` |

**Outside services:** none are required. Both versions get real releases from Wikipedia and Deezer, which are free and need no account. A free [Last.fm API key](https://www.last.fm/api/account/create) is optional (see [Secrets](#secrets)).

### Get the code and install

```sh
git clone https://github.com/Isaac22-6/weekly-album-tracker.git
cd weekly-album-tracker
```

**For the Flask app:**

```sh
python -m venv .venv
.venv\Scripts\activate              # macOS/Linux: python3 -m venv .venv, then source .venv/bin/activate
pip install -e ".[dev]"
```

**For the Flutter + Firebase app:**

```sh
cd app
flutter pub get
flutter build web                   # takes a few minutes the first time
cd ../functions
python -m venv venv
venv\Scripts\pip install -r requirements-dev.txt    # macOS/Linux: venv/bin/pip install -r requirements-dev.txt
cd ..
```

### Secrets

Both versions read their settings from `.env` in the repo folder. Git ignores `.env`, so your values are never committed. Make it from the example:

```sh
cp .env.example .env
```

Then open `.env` and replace `YOUR_KEY_HERE` with your own value for each setting you need. A setting left as `YOUR_KEY_HERE` counts as not set.

| Name | Needed? | Where it comes from |
|---|---|---|
| `DATA_CONTACT` | Only to import this week's real releases. Without it, use the made-up releases in [Try it](#try-it) | Your own email address. Wikipedia and Deezer ask apps that use their APIs to say who they are, so there's no sign-up |
| `SECRET_KEY` | No (Flask app only) | Any long random text, for example the output of `python -c "import secrets; print(secrets.token_hex(32))"`. It signs sign-in cookies and reset links. If it isn't set, the app makes one |
| `ARTIST_TAG` | No | A Last.fm API key. Create a free account, then fill in the form at https://www.last.fm/api/account/create and copy the **API key**. With it, releases that Wikipedia and Deezer give no genre get one from Last.fm |

### Start it

**The Flask app** (with `.venv` activated, as in the install step):

```sh
flask --app album_tracker run
```

Then open **http://127.0.0.1:5000**.

**The Flutter + Firebase app:**

On Windows, run `start-local.cmd` from the repo folder (or double-click it). It starts the emulators in their own window, imports this week's releases and opens **http://127.0.0.1:5002**.

On macOS or Linux, start the emulators:

```sh
firebase emulators:start --project demo-weekly-album-tracker --only auth,firestore,hosting
```

Then, in a second terminal, import this week's releases and open **http://127.0.0.1:5002**:

```sh
cd functions
FIRESTORE_EMULATOR_HOST=127.0.0.1:8180 venv/bin/python -m importer import
```

To stop the emulators, press Ctrl+C in their window.

### Try it

- **Test account:** there are no built-in accounts. Choose **Create an account** on the sign-in page and sign up with any email address, real or not, such as `listener@example.com`. The password needs at least 8 characters, with at least 1 digit and 1 special character, for example `listen2music!`.
- **Sample data:** if This week is empty (for example, because `DATA_CONTACT` isn't set), load made-up releases for this week, then reload the page.

  The Flask app (with `.venv` activated):

  ```sh
  flask --app album_tracker seed-demo
  ```

  The Flutter + Firebase app, with the emulators running:

  ```sh
  cd functions
  $env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8180"                     # Windows PowerShell
  venv\Scripts\python -m importer seed-demo
  # macOS/Linux: FIRESTORE_EMULATOR_HOST=127.0.0.1:8180 venv/bin/python -m importer seed-demo
  ```

- **Password reset:** no email service is connected. The Flask app prints the reset email, with its link, in the terminal it's running in. The emulators show the link in their window and in the Authentication tab at http://127.0.0.1:4000.
- **Then try the MVP:** sign in, see this week's releases, pick a genre such as Pop, open a project and save it to a new named list.

### Run the tests

**The Flask app** (with `.venv` activated):

```sh
pytest
```

**The Flutter + Firebase app:**

```sh
cd app
flutter test                            # the app, with fake Firebase
cd ../functions
venv\Scripts\python -m pytest tests     # the release import. macOS/Linux: venv/bin/python -m pytest tests
cd ../rules-tests
npm install
npm run test:emulator                   # the security rules, in the Firestore emulator
```

[docs/test-plan.md](docs/test-plan.md) lists which test covers each acceptance criterion.

## Why

Tired of the same music on repeat? Streaming home pages usually recommend songs like the ones you just played, so you don't see much of what's actually new. Weekly Album Tracker shows you each week's album releases across genres, so you can find new artists without spending hours searching.

## Who it's for

Music listeners who want to discover new albums and artists and stay current with new releases, without spending a lot of time doing it.

## How it works

1. Pick the genres you care about.
2. See this week's albums, EPs and mixtapes in those genres.
3. Save the projects you want to hear to your own named lists, and open them on your streaming service.

## More

- **Real releases in the Flask app.** With `DATA_CONTACT` set, `flask --app album_tracker import-releases` imports this week's releases from Wikipedia, with genres, covers and links from Deezer. Add `--week-of 2026-10-09` for another week. Running it again later in the week picks up covers that weren't on Deezer before release day, and updates releases instead of duplicating them.
- **Your own CSV.** `flask --app album_tracker load-releases releases.csv` loads releases from a CSV with the columns `title,artist,type,release_date,genres`, for example `Glass Harbor,The Low Tides,album,2026-10-02,Rock;Indie`.
- **Hot reload for the Flutter app.** Keep the emulators running and run `start-dev.cmd` (Windows). It opens http://127.0.0.1:5003; press `r` in its window to load your changes.
- **Deploying, and more on the Firebase build:** [docs/firebase-build.md](docs/firebase-build.md). More detail on each tool: [docs/requirements.md](docs/requirements.md).
