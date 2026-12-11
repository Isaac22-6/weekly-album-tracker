# What you need to run Weekly Album Tracker

There are three ways to run the app. Pick the one you need: each needs more installed than the one before.

| Way | What it's for | Install |
|---|---|---|
| [1. Use it online](#1-use-it-online) | Using the app | A web browser |
| [2. Run the Flask app](#2-run-the-flask-app-src) | The app in `src/` and its tests in `tests/` | Git, Python 3.11+ |
| [3. Run the Flutter + Firebase app locally](#3-run-the-flutter--firebase-app-locally) | The product build in `app/`, on the Firebase emulators | Git, Flutter, Node, the Firebase CLI, Java, Python 3.12+ |

The `.cmd` scripts in the repo run on Windows only. On macOS or Linux, run the commands they contain by hand.
[firebase-build.md](firebase-build.md) lists them.

## 1. Use it online

Nothing to install. Open https://weekly-album-tracker.web.app in a recent Chrome, Edge, Firefox or Safari,
on any device, and create an account.

## 2. Run the Flask app (`src/`)

### Install

| Software | Version | Why |
|---|---|---|
| [Git](https://git-scm.com/downloads) | Any | To clone the repo |
| [Python](https://www.python.org/downloads/) | 3.11 or newer | Runs the app and its tests |

pip installs the rest from `pyproject.toml`:

| Package | Version | Why |
|---|---|---|
| Flask | 3.1 or newer | The web app |
| python-dotenv | 1.0 or newer | Loads settings from `.env` |
| tzdata | Any | Time zone data, which Windows doesn't have built in |
| pytest | 8 or newer | Runs the tests (the `dev` extra) |
| Playwright, with Chromium | 1.48 or newer | Optional. Only for the browser checks in `scripts/run_checks.py` (the `e2e` extra) |

### Set up and run

```
git clone https://github.com/Isaac22-6/weekly-album-tracker.git
cd weekly-album-tracker
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
copy .env.example .env
.venv\Scripts\flask --app album_tracker seed-demo
.venv\Scripts\flask --app album_tracker run
```

Open http://127.0.0.1:5000 and create an account. On macOS or Linux, use `.venv/bin/` instead of
`.venv\Scripts\`, and `cp` instead of `copy`.

`seed-demo` fills this week with made-up releases. To import this week's real releases instead, set
`DATA_CONTACT` in `.env` to your email or website, then run `flask --app album_tracker import-releases`.

### Settings in `.env`

| Setting | Needed? | What it is |
|---|---|---|
| `SECRET_KEY` | No | Signs sign-in cookies and reset links. Left blank, one is generated for you |
| `DATA_CONTACT` | Only for `import-releases` | Your email or website. Wikipedia and Deezer ask apps that use their APIs to say who they are |
| `ARTIST_TAG` | No | A [Last.fm API key](https://www.last.fm/api/account/create). With it, releases with no genre get one from Last.fm |

### Run the tests

```
.venv\Scripts\python -m pytest
```

## 3. Run the Flutter + Firebase app locally

This runs everything on your computer, against the Firebase emulators. You don't need a Firebase account:
the emulators use an offline demo project.

### Install

| Software | Version | Why |
|---|---|---|
| [Git](https://git-scm.com/downloads) | Any | To clone the repo |
| [Flutter SDK](https://docs.flutter.dev/get-started/install) | 3.44 (it brings Dart 3.12, which the app needs) | Builds the app |
| [Node.js](https://nodejs.org/) | 20 or newer | Needed by the Firebase CLI |
| [Firebase CLI](https://firebase.google.com/docs/cli) | 15 or newer: `npm install -g firebase-tools` | Runs the emulators |
| [Java JDK](https://adoptium.net/) | 21 or newer | The Firestore emulator runs on Java |
| [Python](https://www.python.org/downloads/) | 3.12 or newer | Imports the week's releases (`functions/`) |
| Google Chrome | Any | Only for the development run, with hot reload |
| [Flutter extension for VS Code](https://marketplace.visualstudio.com/items?itemName=Dart-Code.flutter) | Any | Optional. Reloads the app each time you save |

The Flutter, Python and Node packages each come from the project's own files:

| Folder | Install with | Installs |
|---|---|---|
| `app/` | `flutter pub get` (`flutter build` runs it for you) | The Flutter packages in `pubspec.yaml`, including the Firebase ones |
| `functions/` | `pip install -r requirements-dev.txt` in a venv | firebase-admin, firebase-functions, tzdata, pytest |
| `rules-tests/` | `npm install` | @firebase/rules-unit-testing and firebase. Only for the security-rule tests |

Check the toolchain with `flutter doctor`, `node -v`, `firebase --version` and `java -version`.

### Set up and run

```
git clone https://github.com/Isaac22-6/weekly-album-tracker.git
cd weekly-album-tracker

cd app
flutter build web
cd ..\functions
python -m venv venv
venv\Scripts\pip install -r requirements-dev.txt
cd ..
```

Copy `.env.example` to `.env` in the repo folder, and replace `YOUR_KEY_HERE` after `DATA_CONTACT=` with
your email or website, so the import can read Wikipedia. Then double-click `start-local.cmd`. It starts the emulators, imports this week's releases
and opens the app at http://127.0.0.1:5002. Stop the emulators with Ctrl+C in their window, which saves your
accounts and lists for next time.

To work on the app with hot reload, keep the emulators running and double-click `start-dev.cmd`. The
development build opens at http://127.0.0.1:5003.

Password reset emails aren't sent on the emulators. The reset link appears in the emulator window, and in
the Authentication tab at http://127.0.0.1:4000.

### Run the tests

```
cd app
flutter test
cd ..\functions
venv\Scripts\python -m pytest tests
cd ..\rules-tests
npm install
npm run test:emulator
```

## Deploying

`deploy.cmd` and `import-prod.cmd` publish to the project's own Firebase project. They need its owner's
Firebase login and a service account key that isn't in the repo, so other people can't run them. To deploy
a copy of your own, follow "Deploy" in [firebase-build.md](firebase-build.md) with your own Firebase project.
