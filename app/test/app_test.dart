// US1 (sign in), US2 (this week), US4 (save to a list) and US6 (artist pages), against fake Firebase.
// Who may read and write what is tested against the real rules in rules-tests/.

import 'package:fake_cloud_firestore/fake_cloud_firestore.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:weekly_album_tracker/auth_messages.dart';
import 'package:weekly_album_tracker/repository.dart';
import 'package:weekly_album_tracker/widgets/frame.dart';

import 'helpers.dart';

void main() {
  group('signing in (US1)', () {
    testWidgets('every page sends a signed-out visitor to sign in', (tester) async {
      await pumpApp(tester, location: '/lists', signedIn: false);

      expect(find.text('Sign in'), findsWidgets);
      expect(find.text('My lists'), findsNothing);
    });

    testWidgets('signing in opens this week', (tester) async {
      await pumpApp(tester, signedIn: false);
      await tester.enterText(find.byType(TextField).at(0), 'listener@example.com');
      await tester.enterText(find.byType(TextField).at(1), 'listen2music!');
      await tapText(tester, 'Sign in');

      expect(find.text('5 releases this week, across 4 genres.'), findsOneWidget);
    });

    testWidgets('a malformed email is caught before asking Firebase', (tester) async {
      await pumpApp(tester, location: '/signup', signedIn: false);
      await tester.enterText(find.byType(TextField).at(0), 'not-an-email');
      await tester.enterText(find.byType(TextField).at(1), 'listen2music!');
      await tapText(tester, 'Create account');

      expect(find.text(invalidEmail), findsOneWidget);
    });

    testWidgets('sign up asks for 8 characters with a digit and a special character', (tester) async {
      await pumpApp(tester, location: '/signup', signedIn: false);
      await tester.enterText(find.byType(TextField).at(0), 'new@example.com');
      await tester.enterText(find.byType(TextField).at(1), 'listen2music');
      await tapText(tester, 'Create account');

      expect(find.text(weakPassword), findsOneWidget);
    });

    test('the password rule needs 8 characters, a digit and a special character', () {
      for (final weak in ['short1!', 'listen2music', 'listen!music', 'listen 2music']) {
        expect(checkNewPassword(weak), weakPassword, reason: weak);
      }
      for (final strong in ['listen2music!', '12345678#', 'a1-b2-c3']) {
        expect(checkNewPassword(strong), isNull, reason: strong);
      }
    });

    testWidgets('a reset request says the same thing whether or not the account exists', (tester) async {
      await pumpApp(tester, location: '/forgot', signedIn: false);
      await tester.enterText(find.byType(TextField).first, 'someone@example.com');
      await tapText(tester, 'Send reset link');

      expect(find.text('Check your email'), findsWidgets);
      expect(find.textContaining('someone@example.com', findRichText: true), findsOneWidget);
    });

    testWidgets('signing out returns to sign in', (tester) async {
      await pumpApp(tester);
      await tapText(tester, 'Sign out');

      expect(find.text('Create an account'), findsOneWidget);
    });
  });

  group('this week (US2)', () {
    testWidgets('shows only this week, by date then title', (tester) async {
      await pumpApp(tester);

      expect(releaseTitles(tester), [
        'Neon Prayer',
        'Northbound Lines',
        'Blue Room Sessions',
        'Mystery Tape',
        'Paper Planets',
      ]);
      expect(find.text("Last Week's Pop"), findsNothing);
      expect(find.text('3 are still to come this week.'), findsOneWidget);
    });

    testWidgets('a project with no genre says so', (tester) async {
      await pumpApp(tester);
      expect(find.text('Genre not listed', findRichText: true), findsOneWidget);
    });

    testWidgets('an empty week gets its own message', (tester) async {
      await pumpApp(tester, db: FakeFirebaseFirestore());
      expect(find.text('No new releases this week yet.'), findsOneWidget);
    });
  });

  group('saving to a list (US4)', () {
    Future<void> openNeonPrayer(WidgetTester tester) async {
      await tapText(tester, 'Neon Prayer');
      expect(find.text('Save to a list'), findsOneWidget);
    }

    testWidgets('with no lists yet, it asks for a name and saves to the new list', (tester) async {
      final app = await pumpApp(tester);
      await openNeonPrayer(tester);

      expect(find.text('Name your first list'), findsOneWidget);
      await tester.enterText(find.byType(TextField).first, '  Friday   picks ');
      await tapText(tester, 'Save to new list');

      expect(find.text('Saved to “Friday picks”.'), findsOneWidget);
      final lists = await app.db.collection('users').doc(app.uid).collection('lists').get();
      expect(lists.docs.single.data()['name'], 'Friday picks');
      expect(lists.docs.single.data()['nameKey'], 'friday picks');
      final entries = await lists.docs.single.reference.collection('entries').get();
      expect(entries.docs.single.id, 'neon-prayer');
      expect(entries.docs.single.data()['title'], 'Neon Prayer');
    });

    testWidgets('a blank name is refused', (tester) async {
      await pumpApp(tester);
      await openNeonPrayer(tester);
      await tapText(tester, 'Save to new list');

      expect(find.text(nameList), findsOneWidget);
    });

    testWidgets('saving the same project to the same list twice adds it once', (tester) async {
      final app = await pumpApp(tester);
      await app.services.repo.save(app.uid, (await app.services.repo.release('neon-prayer'))!, newName: 'Road trip');
      await openNeonPrayer(tester);

      expect(find.text('Saved'), findsOneWidget); // the chip on "Road trip"
      await tapText(tester, 'Road trip');
      await tapText(tester, 'Save');

      expect(find.text(alreadySaved), findsOneWidget);
      final lists = await app.db.collection('users').doc(app.uid).collection('lists').get();
      expect((await lists.docs.single.reference.collection('entries').get()).docs.length, 1);
    });

    testWidgets('typing an existing name, in any case, saves to that list', (tester) async {
      final app = await pumpApp(tester);
      final repo = app.services.repo;
      await repo.save(app.uid, (await repo.release('paper-planets'))!, newName: 'Road trip');

      expect(
        await repo.save(app.uid, (await repo.release('neon-prayer'))!, newName: 'ROAD TRIP'),
        'Saved to “Road trip”.',
      );
      expect((await app.db.collection('users').doc(app.uid).collection('lists').get()).docs.length, 1);
    });

    testWidgets('Save with nothing picked asks to choose', (tester) async {
      final app = await pumpApp(tester);
      await app.services.repo.save(app.uid, (await app.services.repo.release('paper-planets'))!, newName: 'Road trip');
      await openNeonPrayer(tester);
      await tapText(tester, 'Save');

      expect(find.text(chooseList), findsOneWidget);
    });

    test('list names are cleaned and capped', () {
      expect(cleanListName('  a   b ').name, 'a b');
      expect(cleanListName('').problem, nameList);
      expect(cleanListName('x' * 61).problem, nameTooLong);
      expect(cleanListName('x' * 60).problem, isNull);
    });
  });

  group('my lists', () {
    Future<TestApp> withList(WidgetTester tester) async {
      final app = await pumpApp(tester, location: '/lists');
      final repo = app.services.repo;
      await repo.save(app.uid, (await repo.release('neon-prayer'))!, newName: 'Road trip');
      await repo.save(app.uid, (await repo.release('neon-prayer'))!, newName: 'Gym');
      await settle(tester);
      return app;
    }

    testWidgets('with no lists, it says how to start one', (tester) async {
      await pumpApp(tester, location: '/lists');
      expect(find.text("You don't have any lists yet."), findsOneWidget);
    });

    testWidgets('shows each list, alphabetically, with what is saved in it', (tester) async {
      await withList(tester);

      expect(tester.getTopLeft(find.text('Gym')).dy, lessThan(tester.getTopLeft(find.text('Road trip')).dy));
      expect(find.text('1 project'), findsNWidgets(2));
      expect(find.text('Neon Prayer'), findsNWidgets(2));
    });

    testWidgets('renaming to a name already used is refused', (tester) async {
      await withList(tester);
      await tester.tap(find.text('Rename').first); // Gym, the first list
      await settle(tester);
      await tester.enterText(find.byType(TextField).first, 'road TRIP');
      await tapText(tester, 'Save name');

      expect(find.text(nameTaken('road TRIP')), findsOneWidget);
    });

    testWidgets('renaming works', (tester) async {
      await withList(tester);
      await tapText(tester, 'Rename');
      await tester.enterText(find.byType(TextField).first, 'Leg day');
      await tapText(tester, 'Save name');

      expect(find.text('Renamed to “Leg day”.'), findsOneWidget);
      expect(find.text('Leg day'), findsOneWidget);
    });

    testWidgets('removing the last project offers to delete the list', (tester) async {
      final app = await withList(tester);
      await tapText(tester, 'Remove');

      expect(find.text('Removed “Neon Prayer” from “Road trip”.'), findsOneWidget);
      await tapText(tester, 'Delete this list');
      await tapText(tester, 'Delete list');

      expect(find.text('Deleted “Road trip”.'), findsOneWidget);
      final lists = await app.db.collection('users').doc(app.uid).collection('lists').get();
      expect(lists.docs.map((d) => d.data()['name']), ['Gym']);
    });
  });

  group('artists (US6)', () {
    testWidgets("the project page shows the artist's first two sentences", (tester) async {
      await pumpApp(tester, location: '/projects/neon-prayer');

      expect(find.text('Mira Sol is a pop singer from Miami. She writes her own songs.'), findsOneWidget);
      expect(find.text('Listen on Deezer'), findsOneWidget);
    });

    testWidgets('the artist page lists only earlier releases, newest first', (tester) async {
      await pumpApp(tester, location: '/artists/mira-sol');

      expect(find.text('Golden Hour Club'), findsOneWidget);
      expect(
        tester.getTopLeft(find.text('Golden Hour Club')).dy,
        lessThan(tester.getTopLeft(find.text('First Light')).dy),
      );
      expect(find.text('Neon Prayer'), findsNothing);
      expect(find.text('Wikipedia'), findsOneWidget);
    });

    testWidgets('an artist with no profile gets the fallbacks', (tester) async {
      await pumpApp(tester, location: '/artists/odessa-rae');

      expect(find.text("We don't have a description of Odessa Rae yet."), findsOneWidget);
      expect(find.text('This is their debut release.'), findsOneWidget);
    });

    testWidgets('a collaboration describes each artist on their own', (tester) async {
      final db = await seededDb();
      await db.collection('releases').doc('team-up').set({
        'title': 'Team Up',
        'artist': 'Mira Sol and Odessa Rae',
        'artistId': 'mira-sol-and-odessa-rae',
        'type': 'album',
        'releaseDate': '2026-10-02',
        'weekStart': '2026-09-27',
        'genres': ['Pop'],
        'source': 'wikipedia',
        'credits': [
          {'name': 'Mira Sol', 'artistId': 'mira-sol'},
          {'name': 'Odessa Rae', 'artistId': 'odessa-rae'},
        ],
      });
      await pumpApp(tester, location: '/projects/team-up', db: db);

      expect(find.text('About the artists'), findsOneWidget);
      expect(find.text('Mira Sol is a pop singer from Miami. She writes her own songs.'), findsOneWidget);
      expect(find.text("We don't have a description of Odessa Rae yet."), findsOneWidget);
      expect(find.text('More about Mira Sol'), findsOneWidget);
      expect(find.text('More about Odessa Rae'), findsOneWidget);

      await tapText(tester, 'More about Odessa Rae');
      expect(find.text('This is their debut release.'), findsOneWidget);
    });

    testWidgets('a project that does not exist is a not-found page', (tester) async {
      await pumpApp(tester, location: '/projects/nothing-here');
      expect(find.text("That page doesn't exist."), findsOneWidget);
    });
  });

  group('the nav', () {
    const phone = Size(540, 2600); // under the 544px breakpoint; the test font is too wide for 390

    testWidgets('on a phone, This week and My lists are a bar at the bottom', (tester) async {
      await pumpApp(tester, size: phone);
      final bar = find.byType(NavigationBar);
      expect(bar, findsOneWidget);
      expect(tester.widget<NavigationBar>(bar).selectedIndex, 0);

      await tester.tap(find.descendant(of: bar, matching: find.text('My lists')));
      await settle(tester);

      expect(tester.widget<NavigationBar>(bar).selectedIndex, 1);
      expect(find.text('This week'), findsOneWidget); // only in the bar, not the header too
    });

    testWidgets('on a wide screen the nav is a menu bar that stays at the top', (tester) async {
      await pumpApp(tester, size: const Size(1280, 700)); // short, so the page scrolls
      expect(find.byType(NavigationBar), findsNothing);
      final myLists = find.text('My lists');
      expect(myLists, findsOneWidget);
      final barTop = tester.getTopLeft(myLists).dy;
      final release = find.text('Neon Prayer');
      final releaseTop = tester.getTopLeft(release).dy;

      await tester.drag(find.byType(SingleChildScrollView).first, const Offset(0, -300));
      await settle(tester);
      expect(tester.getTopLeft(release).dy, lessThan(releaseTop)); // the page scrolled
      expect(tester.getTopLeft(myLists).dy, barTop); // the bar didn't

      await tapText(tester, 'My lists');
      expect(find.text("You don't have any lists yet."), findsOneWidget);
    });

    testWidgets('signed out, there is no bar', (tester) async {
      await pumpApp(tester, signedIn: false, size: phone);
      expect(find.byType(NavigationBar), findsNothing);
    });
  });

  group('light and dark', () {
    Brightness brightness(WidgetTester tester) =>
        Theme.of(tester.element(find.byType(ThemeToggle).first)).brightness;

    testWidgets('the toggle switches to dark and back', (tester) async {
      final app = await pumpApp(tester);
      expect(brightness(tester), Brightness.light);

      await tester.tap(find.byTooltip('Switch to dark mode'));
      await settle(tester);
      expect(brightness(tester), Brightness.dark);
      expect(app.services.themeMode.value, ThemeMode.dark);

      await tester.tap(find.byTooltip('Switch to light mode'));
      await settle(tester);
      expect(brightness(tester), Brightness.light);
    });

    testWidgets('it is there when signed out and on a phone', (tester) async {
      await pumpApp(tester, signedIn: false, size: const Size(540, 2600));
      expect(find.byType(ThemeToggle), findsOneWidget);
    });
  });
}
