// Forget a saved sign-in before Firebase starts, when the app runs against the emulators.
//
// On the web, Firebase.initializeApp creates the Auth instance and restores a saved sign-in right away,
// before main() can call useAuthEmulator. In a release build (`flutter build web`) that restore goes to
// the real identitytoolkit.googleapis.com, which rejects the demo API key. The late useAuthEmulator then
// fails with auth/emulator-config-failed, which firebase_auth_web ignores, so every sign-in, sign-up and
// reset after it goes to Google too and shows "That didn't work". With nothing saved there is nothing to
// restore, and useAuthEmulator connects in time. Emulator accounts are wiped on every restart anyway, so
// a saved emulator session is usually stale. Elsewhere this does nothing.

export 'emulator_session_stub.dart' if (dart.library.js_interop) 'emulator_session_web.dart';
