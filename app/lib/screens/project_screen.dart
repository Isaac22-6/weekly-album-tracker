// One project, and saving it to a named list (US4).

import 'package:flutter/material.dart';

import '../models.dart';
import '../repository.dart';
import '../services.dart';
import '../theme.dart';
import '../week.dart';
import '../widgets/common.dart';
import '../widgets/frame.dart';

class ProjectScreen extends StatefulWidget {
  const ProjectScreen({super.key, required this.releaseId});

  final String releaseId;

  @override
  State<ProjectScreen> createState() => _ProjectScreenState();
}

class _ProjectScreenState extends State<ProjectScreen> {
  Future<(Release?, List<Artist?>)>? _load;
  String? _loaded;

  /// The release, and a profile (or null) for each of its artists, in credit order.
  Future<(Release?, List<Artist?>)> _fetch() async {
    final repo = context.services.repo;
    final release = await repo.release(widget.releaseId);
    if (release == null) return (null, const <Artist?>[]);
    final artists = await Future.wait(release.artists.map((a) => repo.artist(a.artistId)));
    return (release, artists);
  }

  @override
  Widget build(BuildContext context) {
    if (_loaded != widget.releaseId) {
      _loaded = widget.releaseId;
      _load = _fetch();
    }
    return FutureBuilder<(Release?, List<Artist?>)>(
      future: _load,
      builder: (context, snap) {
        if (snap.hasError) return const LoadProblem();
        if (!snap.hasData) return const PageFrame(child: LinearProgressIndicator());
        final (release, artists) = snap.data!;
        if (release == null) return const NotFound();
        return PageFrame(
          title: release.title,
          child: _Project(release: release, artists: artists),
        );
      },
    );
  }
}

class _Project extends StatelessWidget {
  const _Project({required this.release, required this.artists});

  final Release release;
  final List<Artist?> artists;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final r = release;
    final today = context.services.today();
    final width = MediaQuery.sizeOf(context).width;
    final titleSize = (width * 0.046).clamp(36.0, 60.0);
    final friday = isFriday(r.releaseDate);

    final art = LayoutBuilder(
      builder: (context, c) {
        final size = c.maxWidth.isFinite ? c.maxWidth : 320.0;
        return Cover(
          size: size,
          radius: 6,
          coverUrl: r.coverUrl,
          photoUrl: r.artistPhotoUrl,
          semanticLabel: r.coverUrl != null ? 'Cover of ${r.title}' : r.artist,
        );
      },
    );

    final credits = r.artists;
    final info = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text.rich(
          TextSpan(
            children: [
              TextSpan(
                text: '${weekdayName(r.releaseDate)}, ${monthName(r.releaseDate)} ${r.releaseDate.day}',
                style: friday ? body(17, weight: 700, color: p.blue) : null,
              ),
              if (r.releaseDate.isAfter(today)) const TextSpan(text: ', coming soon'),
            ],
          ),
          style: body(17, weight: 550, color: p.inkSoft),
        ),
        const SizedBox(height: 12),
        Heading(
          r.title,
          style: display(titleSize, stretch: 112, weight: 820, height: 0.98, letterSpacing: -0.02, color: p.ink),
        ),
        const SizedBox(height: 10),
        TextLink(
          r.artist,
          route: '/artists/${r.artistId}',
          style: body(21, weight: 600, color: p.ink),
          color: p.ink,
        ),
        const SizedBox(height: 28),
        Wrap(
          spacing: 40,
          runSpacing: 12,
          children: [
            _Fact('Type', r.typeLabel),
            _Fact('Genre', r.genres.isEmpty ? 'Genre not listed' : r.genres.join(', ')),
          ],
        ),
        if (r.linkUrl != null) ...[
          const SizedBox(height: 28),
          TextLink(
            'Listen on Deezer',
            url: r.linkUrl,
            style: body(17, weight: 650, color: p.link),
            semanticLabel: 'Listen on Deezer (opens in a new tab)',
          ),
        ],
        const SizedBox(height: 32),
        Container(
          constraints: const BoxConstraints(maxWidth: 40 * rem),
          padding: const EdgeInsets.only(top: 20),
          decoration: BoxDecoration(
            border: Border(top: BorderSide(color: p.line)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Heading(
                credits.length > 1 ? 'About the artists' : 'About the artist',
                style: body(16, weight: 700, color: p.ink),
                padding: const EdgeInsets.only(bottom: 8),
              ),
              for (final (i, credit) in credits.indexed) ...[
                if (i > 0) const SizedBox(height: 20),
                _About(
                  credit: credit,
                  artist: i < artists.length ? artists[i] : null,
                  named: credits.length > 1,
                ),
              ],
            ],
          ),
        ),
      ],
    );

    final save = SavePanel(release: r);
    final columns = width >= 70 * rem ? 3 : (width >= 40 * rem ? 2 : 1);
    final gap = (width * 0.035).clamp(24.0, 48.0);

    Widget layout;
    if (columns == 3) {
      layout = Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 20 * rem),
            child: SizedBox(width: width * 0.2, child: art),
          ),
          SizedBox(width: gap),
          Expanded(child: info),
          SizedBox(width: gap),
          SizedBox(width: 23 * rem, child: save),
        ],
      );
    } else if (columns == 2) {
      layout = Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SizedBox(width: (width * 0.25).clamp(10 * rem, 16 * rem), child: art),
              SizedBox(width: gap),
              Expanded(child: info),
            ],
          ),
          SizedBox(height: gap),
          save,
        ],
      );
    } else {
      layout = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 15 * rem),
            child: art,
          ),
          SizedBox(height: gap),
          info,
          SizedBox(height: gap),
          save,
        ],
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const BackLink(),
        const InkRule(),
        SizedBox(height: (width * 0.025).clamp(20.0, 32.0)),
        layout,
      ],
    );
  }
}

/// One artist's first two sentences and a link to their page. On a collaboration each artist gets one,
/// headed by their name.
class _About extends StatelessWidget {
  const _About({required this.credit, required this.artist, required this.named});

  final Credit credit;
  final Artist? artist;
  final bool named;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final about = artist?.shortDescription;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (named)
          Heading(
            credit.name,
            style: body(17, weight: 650, color: p.ink),
            padding: const EdgeInsets.only(bottom: 4),
          ),
        Text(
          about ?? "We don't have a description of ${credit.name} yet.",
          style: body(17, height: 1.5, color: about == null ? p.inkSoft : p.ink),
        ),
        const SizedBox(height: 8),
        TextLink('More about ${credit.name}', route: '/artists/${credit.artistId}'),
      ],
    );
  }
}

class _Fact extends StatelessWidget {
  const _Fact(this.label, this.value);
  final String label, value;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: body(14, color: p.inkSoft)),
        Text(value, style: body(17, weight: 650, color: p.ink)),
      ],
    );
  }
}

class BackLink extends StatelessWidget {
  const BackLink({super.key});

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 24),
    child: Align(
      alignment: Alignment.centerLeft,
      child: TextLink(
        "‹ This week's releases",
        route: '/releases',
        semanticLabel: "This week's releases",
        style: body(15, weight: 600, color: context.palette.link),
      ),
    ),
  );
}

/// Pick one of your lists, or name a new one (US4). With no lists yet, it only asks for a name.
class SavePanel extends StatefulWidget {
  const SavePanel({super.key, required this.release});

  final Release release;

  @override
  State<SavePanel> createState() => _SavePanelState();
}

class _SavePanelState extends State<SavePanel> {
  static const _newList = '\u0000new';
  final _name = TextEditingController();
  final _nameFocus = FocusNode();
  String? _chosen, _error, _message;
  bool _busy = false;
  Stream<List<SavedList>>? _lists;
  Stream<Set<String>>? _held;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final services = context.services;
    final uid = services.user!.uid;
    _lists ??= services.repo.lists(uid);
    _held ??= services.repo.listsHolding(uid, widget.release.id);
  }

  @override
  void dispose() {
    _name.dispose();
    _nameFocus.dispose();
    super.dispose();
  }

  Future<void> _save(List<SavedList> lists) async {
    final services = context.services;
    final uid = services.user!.uid;
    final typed = _name.text;
    String? listId;
    String? newName;
    if (lists.isEmpty || _chosen == _newList || (_chosen == null && typed.trim().isNotEmpty)) {
      newName = typed;
    } else if (_chosen != null) {
      listId = _chosen;
    } else {
      setState(() {
        _error = chooseList;
        _message = null;
      });
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
      _message = null;
    });
    try {
      final message = await services.repo.save(uid, widget.release, listId: listId, newName: newName);
      if (!mounted) return;
      setState(() {
        _message = message;
        _name.clear();
        _chosen = null;
        _held = services.repo.listsHolding(uid, widget.release.id); // so "Saved" shows on that list
      });
    } on ListProblem catch (problem) {
      setState(() => _error = problem.message);
    } catch (_) {
      setState(() => _error = "Couldn't save. Check your connection and try again.");
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return Panel(
      child: StreamBuilder<List<SavedList>>(
        stream: _lists,
        builder: (context, listsSnap) {
          final lists = listsSnap.data;
          return StreamBuilder<Set<String>>(
            stream: _held,
            builder: (context, heldSnap) {
              final held = heldSnap.data ?? const <String>{};
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Heading(
                    'Save to a list',
                    style: body(22, weight: 700, height: 1.15, color: p.ink),
                    padding: const EdgeInsets.only(bottom: 20),
                  ),
                  if (_message != null)
                    Notice(
                      _message!,
                      trailing: TextLink(
                        'See my lists',
                        route: '/lists',
                        style: body(15, weight: 650, color: p.link),
                      ),
                    ),
                  if (_error != null) Notice(_error!, kind: NoticeKind.error),
                  if (lists == null)
                    const LinearProgressIndicator()
                  else if (lists.isEmpty) ...[
                    LabeledField(
                      label: 'Name your first list',
                      controller: _name,
                      maxLength: maxListName,
                      hint: 'For example, Friday picks or Road trip. Up to 60 characters.',
                      onSubmitted: (_) => _save(lists),
                    ),
                    PrimaryButton('Save to new list', onPressed: () => _save(lists), busy: _busy),
                  ] else ...[
                    RadioGroup<String>(
                      groupValue: _chosen,
                      onChanged: (v) => setState(() => _chosen = v),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          for (final list in lists)
                            _Choice(
                              value: list.id,
                              label: list.name,
                              saved: held.contains(list.id),
                              chosen: _chosen == list.id,
                              onTap: () => setState(() => _chosen = list.id),
                            ),
                          _Choice(
                            value: _newList,
                            label: 'New list',
                            chosen: _chosen == _newList,
                            onTap: () => setState(() => _chosen = _newList),
                          ),
                        ],
                      ),
                    ),
                    LabeledField(
                      label: 'New list name',
                      hideLabel: true,
                      controller: _name,
                      focusNode: _nameFocus,
                      placeholder: 'Name it',
                      maxLength: maxListName,
                      hint: 'Up to 60 characters.',
                      onChanged: (v) {
                        if (v.isNotEmpty && _chosen != _newList) setState(() => _chosen = _newList);
                      },
                      onSubmitted: (_) => _save(lists),
                    ),
                    PrimaryButton('Save', onPressed: () => _save(lists), busy: _busy),
                  ],
                ],
              );
            },
          );
        },
      ),
    );
  }
}

class _Choice extends StatelessWidget {
  const _Choice({
    required this.value,
    required this.label,
    required this.chosen,
    required this.onTap,
    this.saved = false,
  });

  final String value, label;
  final bool chosen, saved;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(6),
        canRequestFocus: false,
        child: Container(
          constraints: const BoxConstraints(minHeight: 48),
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
          decoration: BoxDecoration(
            border: Border.all(color: chosen ? p.blue : p.line, width: 2),
            borderRadius: BorderRadius.circular(6),
          ),
          child: Row(
            children: [
              Radio<String>(value: value),
              Expanded(
                child: Text(label, style: body(16, color: p.ink)),
              ),
              if (saved)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 2),
                  decoration: BoxDecoration(color: p.pink, borderRadius: BorderRadius.circular(999)),
                  child: Text('Saved', style: body(13, weight: 700, color: p.onPink)),
                ),
              const SizedBox(width: 8),
            ],
          ),
        ),
      ),
    );
  }
}

/// A missing page: an id that matches nothing, or someone else's list.
class NotFound extends StatelessWidget {
  const NotFound({super.key});

  @override
  Widget build(BuildContext context) => PageFrame(
    title: 'Not found',
    child: EmptyState(
      heading: "That page doesn't exist.",
      lines: const ['The link may be old, or the project may have been removed.'],
      action: TextLink("See this week's releases", route: '/releases'),
    ),
  );
}

class LoadProblem extends StatelessWidget {
  const LoadProblem({super.key});

  @override
  Widget build(BuildContext context) => PageFrame(
    child: EmptyState(
      heading: "Couldn't load this page.",
      lines: const ['Check your connection, then reload the page.'],
      action: TextLink("See this week's releases", route: '/releases'),
    ),
  );
}
