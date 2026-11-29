// This week's releases (US2), narrowed to the genres ticked in a checklist, kept as ?genre=Pop&genre=Rock (US3).

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../genres.dart';
import '../models.dart';
import '../services.dart';
import '../theme.dart';
import '../week.dart';
import '../widgets/common.dart';
import '../widgets/frame.dart';
import '../widgets/week_widgets.dart';

String _plural(int n, String word) => '$n $word${n == 1 ? '' : 's'}';

/// The address for this week with [genres] ticked; '/releases' for all genres.
String genreRoute(List<String> genres) =>
    genres.isEmpty ? '/releases' : Uri(path: '/releases', queryParameters: {'genre': genres}).toString();

class ReleasesScreen extends StatefulWidget {
  const ReleasesScreen({super.key, this.genres = const []});

  /// The genres named in the address, as typed.
  final List<String> genres;

  @override
  State<ReleasesScreen> createState() => _ReleasesScreenState();
}

class _ReleasesScreenState extends State<ReleasesScreen> {
  DateTime? _sunday;
  Stream<List<Release>>? _week;

  @override
  Widget build(BuildContext context) {
    final services = context.services;
    final today = services.today();
    final days = weekOf(today);
    if (_sunday != days.first) {
      // One subscription per week, kept while the genres change.
      _sunday = days.first;
      _week = services.repo.week(days.first);
    }
    final genres = widget.genres;
    return PageFrame(
      current: '/releases',
      title: "This week's releases",
      child: StreamBuilder<List<Release>>(
        stream: _week,
        builder: (context, snap) {
          final everything = snap.data;
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              WeekRange(days, compact: true),
              if (everything == null)
                WeekStrip(days: days, today: today)
              else
                _Week(days: days, today: today, everything: everything, asked: genres),
              if (snap.hasError)
                const Padding(
                  padding: EdgeInsets.only(top: 40),
                  child: Notice(
                    "Couldn't load this week's releases. Check your connection, then reload the page.",
                    kind: NoticeKind.error,
                  ),
                )
              else if (everything == null)
                const Padding(
                  padding: EdgeInsets.only(top: 40),
                  child: Align(alignment: Alignment.centerLeft, child: CircularProgressIndicator()),
                ),
            ],
          );
        },
      ),
    );
  }
}

class _Week extends StatelessWidget {
  const _Week({required this.days, required this.today, required this.everything, required this.asked});

  final List<DateTime> days;
  final DateTime today;
  final List<Release> everything;
  final List<String> asked;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final weekGenres = genreCounts(everything);
    final chosen = chosenGenres(asked, weekGenres);
    final projects = chosen.isEmpty ? everything : everything.where((r) => hasAnyGenre(r, chosen)).toList();
    final named = orList(chosen);
    final perDay = <DateTime, int>{};
    for (final r in projects) {
      perDay[r.releaseDate] = (perDay[r.releaseDate] ?? 0) + 1;
    }
    final upcoming = projects.where((r) => r.releaseDate.isAfter(today)).length;
    final quiet = quietGenres(weekGenres, chosen);

    if (everything.isEmpty) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          WeekStrip(days: days, today: today),
          const SizedBox(height: 48),
          const EmptyState(
            heading: 'No new releases this week yet.',
            lines: ["Most albums come out on a Friday. New projects will show up here as soon as they're out."],
          ),
        ],
      );
    }

    final summary = chosen.isEmpty
        ? '${_plural(projects.length, 'release')} this week'
              '${weekGenres.isEmpty ? '' : ', across ${_plural(weekGenres.length, 'genre')}'}.'
        : projects.isEmpty
        ? 'No $named releases this week.'
        : '${projects.length} $named release${projects.length == 1 ? '' : 's'} this week, '
              'out of ${everything.length}.';

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        WeekStrip(days: days, today: today, counts: perDay),
        const SizedBox(height: 56),
        Heading(summary, style: body(18, weight: 650, height: 1.3, color: p.ink)),
        if (upcoming > 0)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: Text(
              '$upcoming ${upcoming == 1 ? 'is' : 'are'} still to come this week.',
              style: body(17, color: p.inkSoft),
            ),
          ),
        if (chosen.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Align(
              alignment: Alignment.centerLeft,
              child: TextLink(
                'Clear filter',
                route: genreRoute(const []),
                style: body(15, weight: 600, color: p.link),
              ),
            ),
          ),
        const SizedBox(height: 24),
        GenreChecklist(weekGenres: weekGenres, total: everything.length, chosen: chosen),
        const SizedBox(height: 16),
        InkRule(),
        if (projects.isNotEmpty)
          for (final r in projects) ReleaseRow(release: r, today: today, chosen: chosen)
        else
          Padding(
            padding: const EdgeInsets.only(top: 24, bottom: 8),
            child: Wrap(
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                Text(
                  'Nothing tagged $named is out or due this week. Tick another genre, or ',
                  style: body(17, color: p.ink),
                ),
                TextLink('see all ${_plural(everything.length, 'release')}', route: genreRoute(const [])),
                Text('.', style: body(17, color: p.ink)),
              ],
            ),
          ),
        if (quiet.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 60 * 9),
              child: Text('Nothing this week in ${quiet.join(', ')}.', style: body(15, color: p.inkSoft)),
            ),
          ),
        if (projects.any((r) => r.source == 'wikipedia')) _Credit(year: days.last.year),
      ],
    );
  }
}

class _Credit extends StatelessWidget {
  const _Credit({required this.year});
  final int year;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final text = body(13, color: p.inkSoft, height: 1.5);
    final link = body(13, color: p.link, height: 1.5);
    return Padding(
      padding: const EdgeInsets.only(top: 24),
      child: Wrap(
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Text("Release list from Wikipedia's ", style: text),
          TextLink('List of $year albums', url: 'https://en.wikipedia.org/wiki/List_of_${year}_albums', style: link),
          Text(', shared under ', style: text),
          TextLink('CC BY-SA 4.0', url: 'https://creativecommons.org/licenses/by-sa/4.0/', style: link),
          Text('. Genres, covers and links from ', style: text),
          TextLink('Deezer', url: 'https://www.deezer.com', style: link),
          Text(' and ', style: text),
          TextLink('Last.fm', url: 'https://www.last.fm', style: link),
          Text('.', style: text),
        ],
      ),
    );
  }
}

/// The genre filter (US3): a checklist of the week's genres with their counts. Ticking several shows
/// projects in any of them. "All genres" is ticked when nothing else is, and ticking it clears the rest.
class GenreChecklist extends StatelessWidget {
  const GenreChecklist({super.key, required this.weekGenres, required this.total, required this.chosen});

  final Map<String, int> weekGenres;
  final int total;
  final List<String> chosen;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    // Ticked genres with nothing this week (from the address) stay in the list, so they can be unticked.
    final missing = [for (final g in chosen) if (!isGenreIn(g, weekGenres.keys.toList())) g];

    void toggle(String genre) {
      final next = isGenreIn(genre, chosen)
          ? [for (final g in chosen) if (g.toLowerCase() != genre.toLowerCase()) g]
          : [...chosen, genre];
      context.go(genreRoute(next));
    }

    return Semantics(
      label: 'Filter by genre',
      container: true,
      explicitChildNodes: true,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Filter by genre', style: body(15, weight: 650, color: p.ink)),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _GenreBox('All genres', total, checked: chosen.isEmpty, onTap: () => context.go(genreRoute(const []))),
              for (final e in weekGenres.entries)
                _GenreBox(e.key, e.value, checked: isGenreIn(e.key, chosen), onTap: () => toggle(e.key)),
              for (final g in missing) _GenreBox(g, 0, checked: true, onTap: () => toggle(g)),
            ],
          ),
        ],
      ),
    );
  }
}

/// One line of the checklist: a box, the genre and how many projects it has this week.
class _GenreBox extends StatelessWidget {
  const _GenreBox(this.name, this.count, {required this.checked, required this.onTap});

  final String name;
  final int count;
  final bool checked;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final radius = BorderRadius.circular(8);
    return Semantics(
      checked: checked,
      label: '$name, $count',
      excludeSemantics: true,
      child: Material(
        color: checked ? p.surface : Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: radius,
          side: BorderSide(color: checked ? p.ink : p.line, width: checked ? 2 : 1),
        ),
        child: InkWell(
          onTap: onTap,
          borderRadius: radius,
          hoverColor: p.line.withValues(alpha: 0.5),
          focusColor: p.blue.withValues(alpha: 0.18),
          child: Padding(
            padding: EdgeInsets.fromLTRB(4, 0, 14, 0),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                // The whole line is the control; the box is how it looks, not a second tab stop.
                ExcludeFocus(
                  child: Checkbox(
                    value: checked,
                    onChanged: (_) => onTap(),
                    visualDensity: VisualDensity.compact,
                    activeColor: p.ink,
                    checkColor: p.paper,
                    side: BorderSide(color: p.inkSoft, width: 1.5),
                  ),
                ),
                Text(name, style: body(15, weight: checked ? 700 : 550, height: 1.2, color: p.ink)),
                const SizedBox(width: 7),
                Text(
                  '$count',
                  style: body(
                    14,
                    weight: 550,
                    height: 1.2,
                    color: p.inkSoft,
                  ).copyWith(fontFeatures: const [FontFeature.tabularFigures()]),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// One project in the week's list.
class ReleaseRow extends StatelessWidget {
  const ReleaseRow({super.key, required this.release, required this.today, this.chosen = const []});

  final Release release;
  final DateTime today;

  /// The ticked genres, shown in bold in the genre line.
  final List<String> chosen;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final narrow = MediaQuery.sizeOf(context).width < 34 * rem;
    final r = release;
    final isToday = sameDay(r.releaseDate, today);

    final date = Semantics(
      label:
          '${weekdayName(r.releaseDate)}, ${monthName(r.releaseDate)} ${r.releaseDate.day}${isToday ? ', today' : ''}',
      excludeSemantics: true,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(weekdayShort(r.releaseDate), style: body(14, color: p.inkSoft, height: 1.1)),
              if (isToday) ...[
                const SizedBox(width: 6),
                Container(
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(color: p.pink, shape: BoxShape.circle),
                ),
              ],
            ],
          ),
          Text(
            '${monthShort(r.releaseDate)} ${r.releaseDate.day}',
            style: display(narrow ? 18 : 22, weight: 720, height: 1.1, color: isFriday(r.releaseDate) ? p.blue : p.ink),
          ),
        ],
      ),
    );

    final main = Row(
      children: [
        Cover(size: narrow ? 44 : 56, coverUrl: r.coverUrl, photoUrl: r.artistPhotoUrl),
        SizedBox(width: narrow ? 12 : 16),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Semantics(
                header: true,
                child: TextLink(
                  r.title,
                  route: '/projects/${r.id}',
                  style: body(20, weight: 700, height: 1.25, color: p.ink),
                  color: p.ink,
                  underlineOnHover: true,
                ),
              ),
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Text(r.artist, style: body(17, color: p.inkSoft, height: 1.4)),
              ),
            ],
          ),
        ),
      ],
    );

    final genreStyle = body(15, color: p.inkSoft, height: 1.35);
    final meta = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(r.typeLabel, style: body(15, weight: 650, height: 1.35, color: p.ink)),
        Text.rich(
          r.genres.isEmpty
              ? const TextSpan(text: 'Genre not listed')
              : TextSpan(
                  children: [
                    for (var i = 0; i < r.genres.length; i++) ...[
                      TextSpan(
                        text: r.genres[i],
                        style: isGenreIn(r.genres[i], chosen)
                            ? body(15, weight: 700, height: 1.35, color: p.ink)
                            : null,
                      ),
                      if (i < r.genres.length - 1) const TextSpan(text: ', '),
                    ],
                  ],
                ),
          style: genreStyle,
        ),
        if (r.linkUrl != null)
          Padding(
            padding: const EdgeInsets.only(top: 3),
            child: TextLink(
              'Listen',
              url: r.linkUrl,
              style: body(15, weight: 600, color: p.link),
              semanticLabel: 'Listen to ${r.title} on Deezer (opens in a new tab)',
            ),
          ),
      ],
    );

    return Container(
      padding: const EdgeInsets.symmetric(vertical: 16),
      decoration: BoxDecoration(
        border: Border(bottom: BorderSide(color: p.line)),
      ),
      child: narrow
          ? Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(width: 68, child: date),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [main, const SizedBox(height: 6), meta],
                  ),
                ),
              ],
            )
          : Row(
              children: [
                SizedBox(width: 104, child: date),
                const SizedBox(width: 24),
                Expanded(flex: 14, child: main),
                const SizedBox(width: 24),
                Expanded(flex: 10, child: meta),
              ],
            ),
    );
  }
}
