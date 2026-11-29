// The genre filter's logic (US3): a checklist, so several genres can be ticked at once. The broad genres are the ones the import maps every source onto
// (functions/importer/genres.py); keep the two lists in the same order.

import 'models.dart';

const broadGenres = [
  'Hip-hop',
  'R&B',
  'K-pop',
  'Pop',
  'Metal',
  'Rock',
  'Alternative',
  'Electronic',
  'Country',
  'Folk',
  'Jazz',
  'Blues',
  'Latin',
  'Afrobeats',
  'Reggae',
  'Classical',
  'Gospel',
  'Soundtrack',
];

String _key(String genre) => genre.toLowerCase();

/// {genre: number of projects} for the week's genres, in alphabetical order, ignoring case.
Map<String, int> genreCounts(List<Release> releases) {
  final names = <String, String>{}, counts = <String, int>{};
  for (final release in releases) {
    for (final genre in {for (final g in release.genres) _key(g): g}.entries) {
      names.putIfAbsent(genre.key, () => genre.value);
      counts[genre.key] = (counts[genre.key] ?? 0) + 1;
    }
  }
  final keys = names.keys.toList()..sort();
  return {for (final k in keys) names[k]!: counts[k]!};
}

/// One genre asked for in the address, spelled the way the page spells it, or null if it's blank.
String? chosenGenre(String? asked, Map<String, int> weekGenres) {
  final cleaned = (asked ?? '').split(RegExp(r'\s+')).where((w) => w.isNotEmpty).join(' ');
  if (cleaned.isEmpty) return null;
  final trimmed = cleaned.length > 60 ? cleaned.substring(0, 60) : cleaned;
  for (final name in [...weekGenres.keys, ...broadGenres]) {
    if (_key(name) == _key(trimmed)) return name;
  }
  return trimmed;
}

/// Every genre ticked in the address (`?genre=Pop&genre=Rock`), spelled the way the page spells them,
/// once each, in the checklist's order (the week's genres, then any others as asked). Empty for all genres.
List<String> chosenGenres(List<String> asked, Map<String, int> weekGenres) {
  final found = <String, String>{};
  for (final a in asked.take(30)) {
    final name = chosenGenre(a, weekGenres);
    if (name != null) found.putIfAbsent(_key(name), () => name);
  }
  final order = [for (final g in weekGenres.keys) _key(g)];
  int rank(String key) => order.contains(key) ? order.indexOf(key) : order.length;
  final keys = found.keys.toList();
  keys.sort((a, b) => rank(a).compareTo(rank(b)));
  return [for (final k in keys) found[k]!];
}

bool hasGenre(Release release, String genre) => release.genres.any((g) => _key(g) == _key(genre));

/// Whether [release] has any of [chosen]. Ticking more genres widens the list.
bool hasAnyGenre(Release release, List<String> chosen) => chosen.any((g) => hasGenre(release, g));

bool isGenreIn(String genre, List<String> chosen) => chosen.any((g) => _key(g) == _key(genre));

/// "Pop", "Pop or Rock", "Pop, Rock or Jazz".
String orList(List<String> names) =>
    names.length <= 1 ? names.join() : '${names.sublist(0, names.length - 1).join(', ')} or ${names.last}';

/// Broad genres with nothing this week, alphabetically, leaving out the [chosen] ones.
List<String> quietGenres(Map<String, int> weekGenres, List<String> chosen) {
  final known = {for (final g in weekGenres.keys) _key(g)};
  return broadGenres.where((g) => !known.contains(_key(g)) && !isGenreIn(g, chosen)).toList()
    ..sort((a, b) => _key(a).compareTo(_key(b)));
}
