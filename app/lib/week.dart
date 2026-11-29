// The Sun–Sat release week in America/New_York (PRD §5). Ported from the prototype's week.py.
//
// Days are plain calendar dates, kept as UTC midnights so adding days never trips over daylight saving.

import 'package:timezone/data/latest_10y.dart' as tzdata;
import 'package:timezone/timezone.dart' as tz;

const weekTimeZone = 'America/New_York';

/// Loads the time zone database. Call once before [todayInNewYork].
void initWeekTimeZone() => tzdata.initializeTimeZones();

/// A calendar date with no time of day.
DateTime day(int year, int month, int dayOfMonth) => DateTime.utc(year, month, dayOfMonth);

/// Today's date in New York, whatever time zone the listener is in.
DateTime todayInNewYork([DateTime? now]) {
  final there = tz.TZDateTime.from(now ?? DateTime.now(), tz.getLocation(weekTimeZone));
  return day(there.year, there.month, there.day);
}

/// The seven days, Sunday first, of the week holding [date].
List<DateTime> weekOf(DateTime date) {
  final d = day(date.year, date.month, date.day);
  final sunday = d.subtract(Duration(days: d.weekday % 7)); // Dart: Monday 1 … Sunday 7
  return [for (var i = 0; i < 7; i++) sunday.add(Duration(days: i))];
}

bool isFriday(DateTime d) => d.weekday == DateTime.friday; // most albums come out on a Friday

bool sameDay(DateTime a, DateTime b) => a.year == b.year && a.month == b.month && a.day == b.day;

/// "2026-11-13", the form Firestore stores dates in.
String isoDate(DateTime d) =>
    '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

DateTime parseIsoDate(String text) {
  final p = text.split('-').map(int.parse).toList();
  return day(p[0], p[1], p[2]);
}

const _months = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];
const _weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

String monthName(DateTime d) => _months[d.month - 1];
String monthShort(DateTime d) => monthName(d).substring(0, 3);
String weekdayName(DateTime d) => _weekdays[d.weekday - 1];
String weekdayShort(DateTime d) => weekdayName(d).substring(0, 3);

/// ('Sep 27', '– Oct 3'), or ('Nov 8', '– 14') within one month.
(String, String) rangeParts(List<DateTime> days) {
  final first = days.first, last = days.last;
  final end = first.month == last.month ? '${last.day}' : '${monthShort(last)} ${last.day}';
  return ('${monthShort(first)} ${first.day}', '– $end');
}
