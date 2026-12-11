# Weekly Album Tracker

Find the most anticipated new albums of the week, in any genre.

## How to run it

**What it is:** a web app for music listeners that shows this week's album, EP and mixtape releases across genres, so they can filter by the genres they like and save projects to their own named lists.

The repo has two versions of the app. Every step below has a part for each, so follow the part for the one you're running:

- **The Flask app** (`src/`): Python, Flask and SQLite. It's the quickest to run and works the same on Windows, macOS and Linux.
- **The Flutter + Firebase app** (`app/` and `functions/`): the product build. A Flutter web app with Firebase Authentication and Cloud Firestore, run on your computer on the Firebase emulators. No Firebase account or login is needed.

To just use the app without running anything, open https://weekly-album-tracker.web.app and create an account. The live site shows only the weeks that have been imported into it, and it changes only when it's redeployed. See [Update the live site](#update-the-live-site).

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

On Windows, run `start-local.cmd` from the repo folder (or double-click it). It starts the emulators in their own window, imports this week's releases and opens **http://127.0.0.1:5002**. On Windows 11 that window opens as a tab in Windows Terminal, titled **Firebase emulators (Ctrl+C here to stop and save)**. Accounts, lists and releases are kept in `emulator-data\` between runs.

If `start-local.cmd` stops with **"Could not start Emulator UI, port taken"** (or "Port 5002 is not open"), the emulators are already running from an earlier start. Just open http://127.0.0.1:5002, or stop them first (below) and run `start-local.cmd` again.

Port 5002 serves the built copy of the app in `app/build/web`. After you change code in `app/`, run `flutter build web` in `app/` again and reload the page; until then, port 5002 shows the old version. Reloading on port 5002 signs you out, which is expected.

On macOS or Linux, start the emulators:

```sh
firebase emulators:start --project demo-weekly-album-tracker --only auth,firestore,hosting
```

Then, in a second terminal, import this week's releases and open **http://127.0.0.1:5002**:

```sh
cd functions
FIRESTORE_EMULATOR_HOST=127.0.0.1:8180 venv/bin/python -m importer import
```

To stop the emulators, press **Ctrl+C** in their window and wait until they've shut down. That saves your data to `emulator-data\`. Closing the window with the X skips the save.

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

## Update the live site

https://weekly-album-tracker.web.app is a separate copy of the Flutter app, on the real Firebase project `weekly-album-tracker`. Pushing to GitHub doesn't change it, and neither does running the app on your computer. These steps are for the project's owner, and need `firebase login` once with an account that has access to the project.

**Put a new version online.** On Windows, run `deploy.cmd` from the repo folder (or double-click it). It builds the app for the live project into `app/build/web-prod` (a few minutes), then deploys the website, security rules and indexes. When it says "Deploy complete", reload the site; use Ctrl+Shift+R if you still see the old version. On macOS or Linux, run what it runs:

```sh
cd app
flutter build web --no-wasm-dry-run --dart-define-from-file=firebase-prod.json --output build/web-prod
cd ..
firebase deploy --config firebase.prod.json --project weekly-album-tracker --only hosting,firestore
```

**Fill this week's releases.** The live site has no automatic import: the scheduled Cloud Function needs Firebase's Blaze plan and isn't deployed. If This week is empty on the live site, import the week by hand, against the live database:

1. In the [Firebase console](https://console.firebase.google.com/project/weekly-album-tracker/settings/serviceaccounts/adminsdk), choose **Generate new private key** and save the file as `functions/service-account.json`. Git ignores it. Never commit it or share it: it can write to the live database.
2. Set `DATA_CONTACT` in `.env` (see [Secrets](#secrets)).
3. Run the import:

   ```powershell
   cd functions
   $env:GOOGLE_APPLICATION_CREDENTIALS = "$PWD\service-account.json"
   $env:GOOGLE_CLOUD_PROJECT = "weekly-album-tracker"
   Remove-Item Env:FIRESTORE_EMULATOR_HOST -ErrorAction SilentlyContinue   # otherwise it imports into the emulator
   venv\Scripts\python -m importer import
   ```

   On macOS or Linux: `GOOGLE_APPLICATION_CREDENTIALS=$PWD/service-account.json GOOGLE_CLOUD_PROJECT=weekly-album-tracker venv/bin/python -m importer import`, in a terminal where `FIRESTORE_EMULATOR_HOST` isn't set.

When it prints "Saved N releases", reload the live site. Run it again each week, and once more after Friday to pick up covers. Importing a week twice updates its releases instead of duplicating them, and never touches listeners' accounts or lists.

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
- **Setting up a new Firebase project, and more on the Firebase build:** [docs/firebase-build.md](docs/firebase-build.md). More detail on each tool: [docs/requirements.md](docs/requirements.md).
