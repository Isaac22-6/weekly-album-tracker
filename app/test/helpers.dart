import 'package:fake_cloud_firestore/fake_cloud_firestore.dart';
import 'package:firebase_auth_mocks/firebase_auth_mocks.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:weekly_album_tracker/app.dart';
import 'package:weekly_album_tracker/repository.dart';
import 'package:weekly_album_tracker/services.dart';
import 'package:weekly_album_tracker/week.dart';

/// Thursday of the week Sun Sep 27 – Sat Oct 3, 2026.
final thursday = day(2026, 10, 1);

/// The same week as the Flask prototype's test_genre_filter.py, plus one from the week before.
const weekReleases = [
  ('Neon Prayer', 'Mira Sol', '2026-09-29', ['Pop']),
  ('Paper Planets', 'Odessa Rae', '2026-10-02', ['Electronic', 'Pop']),
  ('Northbound Lines', 'Cass Ferreira', '2026-09-30', ['Hip-hop']),
  ('Blue Room Sessions', 'Theo Marsh Trio', '2026-10-02', ['Jazz']),
  ('Mystery Tape', 'Nobody Knows', '2026-10-02', <String>[]),
];

String idFor(String title) => title.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-');

Future<FakeFirebaseFirestore> seededDb({bool withLastWeek = true}) async {
  final db = FakeFirebaseFirestore();
  for (final (title, artist, date, genres) in weekReleases) {
    await db.collection('releases').doc(idFor(title)).set({
      'title': title,
      'artist': artist,
      'artistId': idFor(artist),
      'type': title == 'Mystery Tape' ? 'mixtape' : 'album',
      'releaseDate': date,
      'weekStart': '2026-09-27',
      'genres': genres,
      'source': 'wikipedia',
      if (title == 'Neon Prayer') 'linkUrl': 'https://www.deezer.com/album/1',
    });
  }
  if (withLastWeek) {
    await db.collection('releases').doc('last-weeks-pop').set({
      'title': "Last Week's Pop",
      'artist': 'Some Artist',
      'artistId': 'some-artist',
      'type': 'album',
      'releaseDate': '2026-09-26',
      'weekStart': '2026-09-20',
      'genres': ['Pop'],
      'source': 'wikipedia',
    });
  }
  await db.collection('artists').doc('mira-sol').set({
    'name': 'Mira Sol',
    'description': 'Mira Sol is a pop singer from Miami. She writes her own songs. She also produces them.',
    'descriptionUrl': 'https://en.wikipedia.org/wiki/Mira_Sol',
    'discography': [
      {'title': 'Golden Hour Club', 'type': 'album', 'releaseDate': '2025-09-20'},
      {'title': 'First Light', 'type': 'ep', 'releaseDate': '2023-09-20'},
      {'title': 'Neon Prayer', 'type': 'album', 'releaseDate': '2026-09-29'}, // this week: not "past"
    ],
  });
  await db.collection('artists').doc('odessa-rae').set({'name': 'Odessa Rae'});
  return db;
}

class TestApp {
  TestApp(this.db, this.auth) : services = Services(auth: auth, repo: Repository(db), today: () => thursday);

  final FakeFirebaseFirestore db;
  final MockFirebaseAuth auth;
  final Services services;

  String get uid => auth.currentUser!.uid;
}

/// Pumps the app at [location], signed in unless [signedIn] is false, on a screen of [size].
Future<TestApp> pumpApp(
  WidgetTester tester, {
  String location = '/releases',
  bool signedIn = true,
  FakeFirebaseFirestore? db,
  Size size = const Size(1280, 2600),
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  final app = TestApp(
    db ?? await seededDb(),
    MockFirebaseAuth(
      signedIn: signedIn,
      mockUser: MockUser(uid: 'listener-1', email: 'listener@example.com'),
    ),
  );
  await tester.pumpWidget(WeeklyAlbumTrackerApp(services: app.services, initialLocation: location));
  await settle(tester);
  return app;
}

/// Lets streams deliver and the sticker animation finish.
Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 5; i++) {
    await tester.pump(const Duration(milliseconds: 300));
  }
}

Future<void> tapText(WidgetTester tester, String text) async {
  final target = find.text(text).last;
  await tester.ensureVisible(target);
  await tester.tap(target);
  await settle(tester);
}

/// The titles in the week's list, top to bottom.
List<String> releaseTitles(WidgetTester tester) {
  final titles = weekReleases.map((r) => r.$1).toList()..add("Last Week's Pop");
  final found = <(double, String)>[];
  for (final title in titles) {
    final f = find.text(title);
    if (f.evaluate().isNotEmpty) found.add((tester.getTopLeft(f.first).dy, title));
  }
  found.sort((a, b) => a.$1.compareTo(b.$1));
  return [for (final (_, t) in found) t];
}
