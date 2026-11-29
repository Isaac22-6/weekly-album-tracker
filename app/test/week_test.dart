// The Sun–Sat week in New York (PRD §5), ported from week.py.

import 'package:flutter_test/flutter_test.dart';
import 'package:weekly_album_tracker/week.dart';

void main() {
  setUpAll(initWeekTimeZone);

  test('a week runs Sunday to Saturday', () {
    final days = weekOf(day(2026, 10, 1)); // a Thursday
    expect(days.first, day(2026, 9, 27));
    expect(days.last, day(2026, 10, 3));
    expect(days.length, 7);
  });

  test('Sunday starts its own week and Saturday ends it', () {
    expect(weekOf(day(2026, 11, 8)).first, day(2026, 11, 8));
    expect(weekOf(day(2026, 11, 14)).first, day(2026, 11, 8));
    expect(weekOf(day(2026, 11, 15)).first, day(2026, 11, 15));
  });

  test('the week crossing the end of daylight saving still has seven whole days', () {
    final days = weekOf(day(2026, 11, 3));
    expect(days.map(isoDate), [
      '2026-11-01',
      '2026-11-02',
      '2026-11-03',
      '2026-11-04',
      '2026-11-05',
      '2026-11-06',
      '2026-11-07',
    ]);
  });

  test("today is New York's date, not the listener's", () {
    // 03:00 UTC on Saturday Nov 14 is still Friday evening in New York.
    expect(todayInNewYork(DateTime.utc(2026, 11, 14, 3)), day(2026, 11, 13));
    expect(todayInNewYork(DateTime.utc(2026, 11, 14, 6)), day(2026, 11, 14));
  });

  test('Friday is release day', () {
    expect(isFriday(day(2026, 11, 13)), isTrue);
    expect(isFriday(day(2026, 11, 12)), isFalse);
  });

  test('the range is written short within a month and in full across two', () {
    expect(rangeParts(weekOf(day(2026, 11, 12))), ('Nov 8', '– 14'));
    expect(rangeParts(weekOf(day(2026, 10, 1))), ('Sep 27', '– Oct 3'));
  });

  test('dates round-trip through the stored form', () {
    expect(parseIsoDate('2026-09-27'), day(2026, 9, 27));
    expect(isoDate(day(2026, 1, 5)), '2026-01-05');
  });
}
