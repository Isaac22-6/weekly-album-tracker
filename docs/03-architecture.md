# Architecture — `CP-M3`

| Section | What it decides | Weekly Album Tracker (Flutter + Firebase) |
|---|---|---|
| **Components** | The boxes and the arrows between them | Browser → Flutter web app → Firebase Auth and Cloud Firestore. A scheduled Cloud Function → Wikipedia and Deezer → Firestore |
| **Stack and versions** | Each layer's technology, pinned | Flutter 3.44 (Dart), FlutterFire (`firebase_core`, `firebase_auth`, `cloud_firestore`) / Firebase Authentication, Cloud Firestore / Cloud Functions in Python 3.12 / Firebase Hosting |
| **Data model → storage** | How PRD §7's things become tables or documents | Collections `releases` (artist and genres copied into each release, plus a `weekStart` field) and `users/{uid}/lists/{listId}/entries/{releaseId}`. Using the release id as the entry id means a project is saved once per list |
| **API** | Routes, request and response shapes, error format | No REST API. The app reads and writes Firestore through the SDK: `releases` where `weekStart == <Sunday>`, plus `genres array-contains <genre>` to filter. Firebase error codes are mapped to plain sentences |
| **Auth** | Who signs in, how, what a session is | Every listener signs in with email and password through Firebase Authentication. The session is a Firebase ID token kept by the SDK. Reset emails come from Firebase, with email enumeration protection on |
| **Hosting** | Where it runs and how it gets there | Firebase Hosting for the web app. Cloud Functions for the weekly import, which needs the Blaze plan. The live URL goes in the README |
| **Constraints** | How each PRD §5 constraint is met | Sun–Sat week fixed to America/New_York, sign-in before any screen, owner-only `firestore.rules` on `users/{uid}`, empty and error states on every list, and fallbacks for missing covers and genres |
| **Alternatives rejected** | What else was considered and why it lost | "Flask + SQLite prototype: hand-built auth, web only" · "Supabase: joins we don't need" · "Spotify API: removed new releases in 2026" |
| **Risks** | What could sink it, and the plan | "Security rules leak lists" → emulator tests with two accounts · "Wikipedia table changes" → parser tests, and a failed import changes nothing · "Unexpected bill" → budget alert |
