# The Flutter + Firebase build

The product build from `docs/decisions/0006-flutter-on-firebase.md` and `docs/03-architecture.md`. It has every
screen the Flask prototype has: sign in, sign up and password reset (US1), this week (US2), the genre
filter (US3), saving to named lists and managing them (US4), and artist pages (US6). The prototype in
`src/` stays as the reference.

| Folder | What's in it |
|---|---|
| `app/` | The Flutter app (web first). `lib/screens/` has one file per screen; `lib/repository.dart` has every Firestore read and write; `lib/week.dart` is `week.py` in Dart |
| `functions/` | The Python Cloud Function `import_releases`, which runs every day at 6:00 in New York and imports the current week. `importer/` is the prototype's `sources.py` and `genres.py`, writing to Firestore |
| `firestore.rules` | Who may read and write what. Releases and artists can be read by anyone signed in and written only by the import. Lists are visible to their owner only |
| `rules-tests/` | The rules, tested against the Firestore emulator with two accounts |

## Run it locally

**The quick way:** double-click `start-local.cmd` in the repo folder. It starts the emulators in their own
window, imports this week's releases and opens the app. Accounts, lists and releases are kept in
`emulator-data\` (not committed) and saved when you stop the emulators with Ctrl+C in their window.
Closing that window with the X loses whatever changed since the last save. The import needs
`functions\.env` with `DATA_CONTACT` set. The steps below are what the script does.

Everything runs against the Firebase emulators under the offline project `demo-weekly-album-tracker`, so
you don't need a Firebase account. You need Flutter 3.44, Node, Java 21, Python 3.12+ and the Firebase CLI
(`npm install -g firebase-tools`).

```powershell
# 1. Build the web app (rebuild after changing app/)
cd app; flutter build web; cd ..

# 2. Start Auth, Firestore and Hosting. The emulator UI is at http://127.0.0.1:4000
firebase emulators:start --only auth,firestore,hosting

# 3. In a second terminal, fill this week: made-up releases, or the real ones
cd functions
py -3.12 -m venv venv; venv\Scripts\pip install -r requirements-dev.txt
$env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8180"
venv\Scripts\python -m importer seed-demo
venv\Scripts\python -m importer import                                   # needs DATA_CONTACT in .env
venv\Scripts\python -m importer copy-sqlite ..\src\instance\album_tracker.sqlite   # the prototype's data
```

Open http://127.0.0.1:5002 and create an account. Password reset emails aren't sent in the emulator. The
link appears in the emulator's terminal and in the UI's Authentication tab.

**While you work on the app**, run it in debug mode instead of rebuilding (step 1 takes minutes), with
the emulators still running:

- In VS Code with the Flutter extension, use Run and Debug (F5) and pick "App on emulators (hot reload)"
  (`.vscode/launch.json`). Every save hot-reloads the page.
- Or double-click `start-dev.cmd`, then press `r` in its window after a change (`R` for a full restart).

Either way the app opens at http://127.0.0.1:5003.

After a rebuild, reloading port 5002 shows the new version. The app doesn't use Flutter's service worker
(`app/web/flutter_bootstrap.js`), and Hosting sends `Cache-Control: no-cache` for the HTML, JS and JSON
(`firebase.json`). On port 5003, a reload alone doesn't pick up changes: press `r`, or `R` after bigger
ones, in the `start-dev.cmd` window.

In the release build on port 5002, reloading the page signs you out. The app forgets a saved sign-in at
startup (`app/lib/emulator_session.dart`), because otherwise Firebase restores it against the real servers
before the app can switch to the emulator, and every sign-in, sign-up and reset after that fails. Debug runs
keep you signed in, because firebase_auth_web reconnects to the emulator first there.

## Tests

```powershell
cd app; flutter test                                  # 53 widget and unit tests, with fake Firebase
cd functions; venv\Scripts\python -m pytest tests     # 32 import tests, with faked Wikipedia, Deezer and Last.fm
cd rules-tests; npm install; npm run test:emulator    # 12 security-rule tests in the real Firestore emulator
```

## Deploy

1. In the [Firebase console](https://console.firebase.google.com), create a project and turn on the
   **Blaze** plan. Scheduled functions need it.
2. Turn on **Authentication → Email/Password**, and **Email enumeration protection**.
3. Create a **Firestore** database.
4. Point the repo at the project: `firebase login`, then `firebase use --add <project-id>`.
5. Point the app at it. In `app/`, either run `dart pub global activate flutterfire_cli` and then
   `flutterfire configure` (this regenerates `lib/firebase_options.dart`), or pass the web app's settings
   as `--dart-define`s (see the top of that file).
6. Configure the import:
   - Copy `.env.example` to `functions/.env` and set `DATA_CONTACT`. The deployed function reads its settings
     from `functions/.env` only.
   - Run `firebase functions:secrets:set ARTIST_TAG` and paste the Last.fm API key.
7. Build and deploy:
   `cd app; flutter build web --dart-define=USE_EMULATORS=false; cd ..; firebase deploy`

## Where it differs from the prototype

- **The genre filter runs on the screen.** The architecture plans a `genres array-contains` query. The
  checklist needs every genre's count anyway, so the app reads the week once (`weekStart == <Sunday>`) and
  filters it. The address still holds the genres (`/releases?genre=Pop&genre=Rock`), so reloads and shared
  links keep them.
- **The genre filter is a checklist, not tabs.** Several genres can be ticked at once, and the list shows
  projects in any of them, as US3 describes. The Flask prototype still filters one genre at a time.
- **Password reset finishes on Firebase's page.** Firebase sends the email and hosts the page where the new
  password is chosen, so there's no reset screen in the app. The "Check your email" screen looks the same
  whether or not the account exists. The app checks the password rule (8 characters, a digit and a special
  character) on sign-up, but Firebase's reset page only checks it once a matching password policy is set in
  **Authentication → Settings → Password policy**.
- **List entries copy the release's title, artist, type, date and cover.** That way My lists needs no extra
  reads. The entry's id is the release's id, and the rules allow no updates to an entry, so a project is
  saved once per list.
- **List names are unique per listener.** The app enforces this; the rules can't check it without an extra
  index document. Two saves at the same moment could make two lists with the same name.
- **Lists can be deleted only once they're empty**, as in the prototype, so no entries are left behind.
