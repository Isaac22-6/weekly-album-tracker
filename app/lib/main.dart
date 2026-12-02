import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:flutter_web_plugins/url_strategy.dart';

import 'app.dart';
import 'emulator_session.dart';
import 'firebase_options.dart';
import 'repository.dart';
import 'services.dart';
import 'week.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  usePathUrlStrategy(); // /releases?genre=Pop, not /#/releases?genre=Pop
  initWeekTimeZone();
  // Before initializeApp, which would restore a saved sign-in against the real Firebase (see the file).
  if (useEmulators) await forgetSavedSignIn(DefaultFirebaseOptions.currentPlatform.apiKey);
  await Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform);

  final auth = FirebaseAuth.instance;
  final db = FirebaseFirestore.instance;
  if (useEmulators) {
    await auth.useAuthEmulator(emulatorHost, 9099);
    db.useFirestoreEmulator(emulatorHost, 8180); // firebase.json; 8080 is often taken by other dev servers
  }
  // Wait for a saved session to come back, so a reload doesn't flash the sign-in page.
  await auth.authStateChanges().first;

  runApp(
    WeeklyAlbumTrackerApp(
      services: Services(auth: auth, repo: Repository(db)),
    ),
  );
}
