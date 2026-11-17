// US4 (save a project to a named list): one test per acceptance criterion in docs/backlog.md, in order.
// Runs against fake Firebase. Criterion 7 is also tested against the real rules in rules-tests/us4.test.js.

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:weekly_album_tracker/app.dart';
import 'package:weekly_album_tracker/repository.dart';

import 'helpers.dart';

void main() {
  Future<List<Map<String, dynamic>>> listsOf(TestApp app, String uid) async =>
      (await app.db.collection('users').doc(uid).collection('lists').get()).docs.map((d) => d.data()).toList();

  Future<int> entryCount(TestApp app, String uid) async {
    final lists = await app.db.collection('users').doc(uid).collection('lists').get();
    var n = 0;
    for (final list in lists.docs) {
      n += (await list.reference.collection('entries').get()).docs.length;
    }
    return n;
  }

  group('US4 acceptance criteria', () {
    testWidgets('1. Save with a list name adds the project, and it is still there after reopening the app',
        (tester) async {
      final app = await pumpApp(tester, location: '/projects/neon-prayer');
      await tester.enterText(find.byType(TextField).first, 'Friday picks');
      await tapText(tester, 'Save to new list');
      expect(find.text('Saved to “Friday picks”.'), findsOneWidget);

      // "Close" the app: throw the widget tree away. "Reopen": a new app on the same stored data.
      await tester.pumpWidget(const SizedBox());
      await tester.pumpWidget(WeeklyAlbumTrackerApp(services: app.services, initialLocation: '/lists'));
      await settle(tester);

      expect(find.text('Friday picks'), findsOneWidget);
      expect(find.text('Neon Prayer'), findsOneWidget);
      expect(find.text('1 project'), findsOneWidget);
    });

    testWidgets('2. With no lists yet, the first save asks for a new list name', (tester) async {
      final app = await pumpApp(tester, location: '/projects/neon-prayer');

      expect(await listsOf(app, app.uid), isEmpty);
      expect(find.text('Name your first list'), findsOneWidget);
      expect(find.text('Save to new list'), findsOneWidget);
      expect(find.text('New list'), findsNothing); // no list picker until there's a list to pick
    });

    testWidgets('3. Saving the same project to the same list twice keeps one entry and says so', (tester) async {
      final app = await pumpApp(tester, location: '/projects/neon-prayer');
      await tester.enterText(find.byType(TextField).first, 'Road trip');
      await tapText(tester, 'Save to new list');

      await tapText(tester, 'Road trip');
      await tapText(tester, 'Save');

      expect(find.text(alreadySaved), findsOneWidget);
      expect(await entryCount(app, app.uid), 1);
    });

    testWidgets('4. A signed-out visitor trying to save is sent to sign in', (tester) async {
      final app = await pumpApp(tester, location: '/projects/neon-prayer', signedIn: false);

      expect(find.text('Save to a list'), findsNothing);
      expect(find.text('Sign in'), findsWidgets);
      expect(find.text('Create an account'), findsOneWidget);
      expect((await app.db.collection('users').get()).docs, isEmpty);
    });

    testWidgets('5. "friday  PICKS" goes into the existing "Friday picks" list, with no second list',
        (tester) async {
      final app = await pumpApp(tester);
      await app.services.repo.save(app.uid, (await app.services.repo.release('paper-planets'))!,
          newName: 'Friday picks');
      await tapText(tester, 'Neon Prayer');

      await tester.enterText(find.byType(TextField).first, 'friday  PICKS');
      await tapText(tester, 'Save');

      expect(find.text('Saved to “Friday picks”.'), findsOneWidget);
      final lists = await listsOf(app, app.uid);
      expect(lists.map((l) => l['name']), ['Friday picks']);
      expect(await entryCount(app, app.uid), 2);
    });

    testWidgets('6. A blank name, or one over 60 characters, saves nothing and says what to fix', (tester) async {
      final app = await pumpApp(tester, location: '/projects/neon-prayer');
      final neonPrayer = (await app.services.repo.release('neon-prayer'))!;

      // Blank, through the page.
      await tester.enterText(find.byType(TextField).first, '   ');
      await tapText(tester, 'Save to new list');
      expect(find.text(nameList), findsOneWidget);

      // 61 characters. The text field stops typing at 60, so this goes straight to the save.
      await expectLater(
        app.services.repo.save(app.uid, neonPrayer, newName: 'x' * 61),
        throwsA(isA<ListProblem>().having((p) => p.message, 'message', nameTooLong)),
      );
      await tester.enterText(find.byType(TextField).first, 'x' * 61);
      expect(tester.widget<TextField>(find.byType(TextField).first).controller!.text.length, 60);

      expect(await listsOf(app, app.uid), isEmpty);
    });

    testWidgets("7. Saving to another account's list is rejected and that list is unchanged", (tester) async {
      final app = await pumpApp(tester);
      final otherList = app.db.collection('users').doc('listener-2').collection('lists').doc('their-list');
      await otherList.set({'name': 'Their list', 'nameKey': 'their list', 'createdAt': DateTime(2026, 9, 1)});

      await expectLater(
        app.services.repo.save(app.uid, (await app.services.repo.release('neon-prayer'))!, listId: otherList.id),
        throwsA(isA<ListProblem>()),
      );

      expect((await otherList.get()).data()!['name'], 'Their list');
      expect((await otherList.collection('entries').get()).docs, isEmpty);
      expect(await listsOf(app, app.uid), isEmpty);
    });

    testWidgets("8. A project from a past week still opens from my lists and can still be saved", (tester) async {
      final app = await pumpApp(tester, location: '/lists');
      await app.services.repo.save(app.uid, (await app.services.repo.release('last-weeks-pop'))!,
          newName: 'Old favourites');
      await settle(tester);

      await tapText(tester, "Last Week's Pop");
      expect(find.text('Save to a list'), findsOneWidget);

      await tester.enterText(find.byType(TextField).first, 'Another list');
      await tapText(tester, 'Save');

      expect(find.text('Saved to “Another list”.'), findsOneWidget);
      expect(await entryCount(app, app.uid), 2);
    });
  });
}
