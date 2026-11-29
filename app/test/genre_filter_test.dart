// US3: filter this week's releases by the genres ticked in a checklist. Mirrors the prototype's test/test_genre_filter.py.

import 'package:flutter_test/flutter_test.dart';
import 'package:weekly_album_tracker/genres.dart';
import 'package:weekly_album_tracker/models.dart';
import 'package:weekly_album_tracker/week.dart';

import 'helpers.dart';

List<Release> get week => [
  for (final (title, artist, date, genres) in weekReleases)
    Release(
      id: idFor(title),
      title: title,
      artist: artist,
      artistId: idFor(artist),
      type: 'album',
      releaseDate: parseIsoDate(date),
      genres: genres,
    ),
];

void main() {
  group('the logic', () {
    test('each genre this week is counted once per project, alphabetically', () {
      expect(genreCounts(week), {'Electronic': 1, 'Hip-hop': 1, 'Jazz': 1, 'Pop': 2});
    });

    test('the genre in the address ignores case and takes the page spelling', () {
      expect(chosenGenre('pop', genreCounts(week)), 'Pop');
      expect(chosenGenre('HIP-HOP', genreCounts(week)), 'Hip-hop');
      expect(chosenGenre('country', genreCounts(week)), 'Country'); // a broad genre with nothing this week
      expect(chosenGenre('  ', genreCounts(week)), isNull);
      expect(chosenGenre(null, genreCounts(week)), isNull);
    });

    test('several genres in the address are cleaned, once each, in the checklist order', () {
      expect(chosenGenres(['pop', 'JAZZ', 'Pop', ' '], genreCounts(week)), ['Jazz', 'Pop']);
      expect(chosenGenres(['country', 'electronic'], genreCounts(week)), ['Electronic', 'Country']);
      expect(chosenGenres([], genreCounts(week)), isEmpty);
    });

    test('a project matches if it has any ticked genre', () {
      final paperPlanets = week.firstWhere((r) => r.title == 'Paper Planets'); // Electronic, Pop
      expect(hasAnyGenre(paperPlanets, ['Jazz', 'pop']), isTrue);
      expect(hasAnyGenre(paperPlanets, ['Jazz']), isFalse);
    });

    test('ticked genres read as a list joined with "or"', () {
      expect(orList(['Pop']), 'Pop');
      expect(orList(['Pop', 'Jazz']), 'Pop or Jazz');
      expect(orList(['Pop', 'Jazz', 'Rock']), 'Pop, Jazz or Rock');
    });

    test('quiet genres are the broad ones with nothing this week', () {
      final quiet = quietGenres(genreCounts(week), []);
      expect(quiet, contains('Country'));
      expect(quiet, isNot(contains('Pop')));
      expect(quietGenres(genreCounts(week), ['Country']), isNot(contains('Country')));
    });
  });

  group('the page', () {
    // AC 1: choosing one genre shows only projects tagged with it.
    testWidgets('a genre in the address shows only that genre', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Pop');

      expect(releaseTitles(tester), ['Neon Prayer', 'Paper Planets']);
      expect(find.text('2 Pop releases this week, out of 5.'), findsOneWidget);
    });

    testWidgets('a project with several genres shows under each', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Electronic');
      expect(releaseTitles(tester), ['Paper Planets']);
    });

    testWidgets('ticking a genre filters to it', (tester) async {
      await pumpApp(tester);
      await tester.tap(find.text('Jazz').first); // the checklist, not the genre line under Blue Room Sessions
      await settle(tester);

      expect(releaseTitles(tester), ['Blue Room Sessions']);
      expect(find.text('1 Jazz release this week, out of 5.'), findsOneWidget);
      expect(tester.getSemantics(find.bySemanticsLabel('Jazz, 1')), isSemantics(isChecked: true));
    });

    testWidgets('ticking a second genre adds its projects', (tester) async {
      await pumpApp(tester);
      await tester.tap(find.text('Jazz').first);
      await settle(tester);
      await tester.tap(find.text('Hip-hop').first);
      await settle(tester);

      expect(releaseTitles(tester), ['Northbound Lines', 'Blue Room Sessions']);
      expect(find.text('2 Hip-hop or Jazz releases this week, out of 5.'), findsOneWidget);
    });

    testWidgets('unticking a genre takes its projects away again', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Pop&genre=Jazz');
      expect(releaseTitles(tester), ['Neon Prayer', 'Blue Room Sessions', 'Paper Planets']);

      await tester.tap(find.text('Pop').first);
      await settle(tester);
      expect(releaseTitles(tester), ['Blue Room Sessions']);
    });

    testWidgets('unticking a genre keeps projects that have another ticked genre', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Pop&genre=Electronic');
      expect(releaseTitles(tester), ['Neon Prayer', 'Paper Planets']);

      await tester.tap(find.text('Pop').first);
      await settle(tester);
      expect(releaseTitles(tester), ['Paper Planets']); // Electronic and Pop, so it stays
    });

    // AC 2: zero projects from other genres appear.
    testWidgets('nothing from another genre or another week appears', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Jazz');

      for (final other in ['Neon Prayer', 'Northbound Lines', 'Mystery Tape', 'Paper Planets', "Last Week's Pop"]) {
        expect(find.text(other), findsNothing);
      }
      expect(find.text('1 due'), findsOneWidget); // Friday's one Jazz release on the week strip
      expect(find.text('1 out'), findsNothing); // Tuesday's Pop and Wednesday's Hip-hop are filtered away
    });

    // AC 3: a genre with no matches gets its own message, not an error.
    testWidgets('a genre with nothing this week says so', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Country');

      expect(find.text('No Country releases this week.'), findsOneWidget);
      expect(find.text('see all 5 releases'), findsOneWidget);
      expect(find.text('No new releases this week yet.'), findsNothing);
      expect(releaseTitles(tester), isEmpty);
      expect(find.text('Pop'), findsOneWidget); // the checklist stays, to pick another
      expect(find.text('Country'), findsOneWidget); // ticked, so it can be unticked
    });

    testWidgets('genres with nothing this week are named', (tester) async {
      await pumpApp(tester);
      expect(find.textContaining(RegExp(r'^Nothing this week in .*Country')), findsOneWidget);
      expect(find.textContaining(RegExp(r'^Nothing this week in .*Hip-hop')), findsNothing);
    });

    // AC 4: clearing the filter restores the full list.
    testWidgets('Clear filter brings back the whole week', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Pop');
      await tapText(tester, 'Clear filter');

      expect(releaseTitles(tester), [
        'Neon Prayer',
        'Northbound Lines',
        'Blue Room Sessions',
        'Mystery Tape',
        'Paper Planets',
      ]);
      expect(find.text('5 releases this week, across 4 genres.'), findsOneWidget);
      expect(find.text('Clear filter'), findsNothing);
    });

    testWidgets('ticking All genres clears it too', (tester) async {
      await pumpApp(tester, location: '/releases?genre=Pop');
      await tapText(tester, 'All genres');

      expect(releaseTitles(tester).length, 5);
    });
  });
}
