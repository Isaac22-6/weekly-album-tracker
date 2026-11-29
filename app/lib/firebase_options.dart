// Which Firebase project the app talks to.
//
// Out of the box this is the offline demo project, `demo-weekly-album-tracker`, which only exists in
// the local emulators (`firebase emulators:start`) and needs no Firebase account.
//
// For a real project, run `flutterfire configure` in app/ to regenerate this file, or pass the web
// app's values at build time:
//   flutter build web --dart-define=FIREBASE_PROJECT_ID=... --dart-define=FIREBASE_API_KEY=... \
//     --dart-define=FIREBASE_APP_ID=... --dart-define=FIREBASE_SENDER_ID=... --dart-define=USE_EMULATORS=false

import 'package:firebase_core/firebase_core.dart';

const demoProjectId = 'demo-weekly-album-tracker';

const _projectId = String.fromEnvironment('FIREBASE_PROJECT_ID', defaultValue: demoProjectId);

/// Talk to the local emulators instead of the real Firebase. On by default for the demo project.
const useEmulators = bool.fromEnvironment('USE_EMULATORS', defaultValue: _projectId == demoProjectId);

const emulatorHost = String.fromEnvironment('EMULATOR_HOST', defaultValue: '127.0.0.1');

class DefaultFirebaseOptions {
  static const currentPlatform = FirebaseOptions(
    apiKey: String.fromEnvironment('FIREBASE_API_KEY', defaultValue: 'demo-api-key'),
    appId: String.fromEnvironment('FIREBASE_APP_ID', defaultValue: '1:000000000000:web:0000000000000000'),
    messagingSenderId: String.fromEnvironment('FIREBASE_SENDER_ID', defaultValue: '000000000000'),
    projectId: _projectId,
    authDomain: String.fromEnvironment('FIREBASE_AUTH_DOMAIN', defaultValue: '$_projectId.firebaseapp.com'),
  );
}
