# Stack decision Record 
**Context:** The MVP slice (sign in, this week's releases, genre filter, save to a list) needs accounts, private per-user lists and a weekly release import, and the prototype proved the screens but hand-builds its own auth and runs only as a website.

**Decision:** Build the app in Flutter for the web, with Firebase Authentication for sign-in and reset emails, Cloud Firestore with owner-only security rules for releases and lists, a scheduled Python Cloud Function for the import, and Firebase Hosting.

**Why not the alternative:** Using Flask means securing my own sign-in, sessions and email and running a server, with no path to a phone app; Supabase's joins aren't needed once artist and genre are copied into each release; the cost is rewriting the screens in Dart and no joins. 

**What would change your mind:** If the security rules can't keep one listener's lists private in emulator tests, or if the Dart rewrite of US1 takes too long.
