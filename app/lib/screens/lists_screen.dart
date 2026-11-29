// My lists (US4): each named list with what's saved in it. Rename, remove and, once empty, delete.

import 'package:flutter/material.dart';

import '../models.dart';
import '../repository.dart';
import '../services.dart';
import '../theme.dart';
import '../week.dart';
import '../widgets/common.dart';
import '../widgets/frame.dart';

class ListsScreen extends StatefulWidget {
  const ListsScreen({super.key});

  @override
  State<ListsScreen> createState() => _ListsScreenState();
}

class _ListsScreenState extends State<ListsScreen> {
  Stream<List<SavedList>>? _lists;
  String? _message;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final services = context.services;
    _lists ??= services.repo.lists(services.user!.uid);
  }

  void _say(String message) => setState(() => _message = message);

  @override
  Widget build(BuildContext context) {
    return PageFrame(
      current: '/lists',
      title: 'My lists',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const PageTitle('My lists'),
          const SizedBox(height: 48),
          if (_message != null)
            Align(
              alignment: Alignment.centerLeft,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 52 * rem),
                child: Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Notice(_message!, background: context.palette.surface),
                ),
              ),
            ),
          StreamBuilder<List<SavedList>>(
            stream: _lists,
            builder: (context, snap) {
              if (snap.hasError) {
                return const Notice(
                  "Couldn't load your lists. Check your connection, then reload the page.",
                  kind: NoticeKind.error,
                );
              }
              final lists = snap.data;
              if (lists == null) {
                return const Align(alignment: Alignment.centerLeft, child: CircularProgressIndicator());
              }
              if (lists.isEmpty) {
                return EmptyState(
                  heading: "You don't have any lists yet.",
                  lines: const ['Open a project from this week\'s releases and save it to start your first list.'],
                  action: TextLink("See this week's releases", route: '/releases'),
                );
              }
              return Align(
                alignment: Alignment.centerLeft,
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 52 * rem),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      for (final list in lists)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 48),
                          child: _ListSection(key: ValueKey(list.id), list: list, onMessage: _say),
                        ),
                    ],
                  ),
                ),
              );
            },
          ),
        ],
      ),
    );
  }
}

class _ListSection extends StatefulWidget {
  const _ListSection({super.key, required this.list, required this.onMessage});

  final SavedList list;
  final ValueChanged<String> onMessage;

  @override
  State<_ListSection> createState() => _ListSectionState();
}

class _ListSectionState extends State<_ListSection> {
  Stream<List<ListEntry>>? _entries;
  bool _renaming = false;
  String? _renameError;
  late final _name = TextEditingController(text: widget.list.name);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final services = context.services;
    _entries ??= services.repo.entries(services.user!.uid, widget.list.id);
  }

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  Future<void> _rename() async {
    final services = context.services;
    try {
      final message = await services.repo.rename(services.user!.uid, widget.list.id, _name.text);
      setState(() {
        _renaming = false;
        _renameError = null;
      });
      widget.onMessage(message);
    } on ListProblem catch (problem) {
      setState(() => _renameError = problem.message);
    }
  }

  Future<void> _delete() async {
    final p = context.palette;
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text('Delete “${widget.list.name}”?', style: body(20, weight: 700, color: p.ink)),
        content: Text("This can't be undone.", style: body(17, color: p.ink)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Keep it')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: p.error),
            child: const Text('Delete list'),
          ),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    final services = context.services;
    widget.onMessage(await services.repo.deleteList(services.user!.uid, widget.list));
  }

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final list = widget.list;
    final width = MediaQuery.sizeOf(context).width;
    return StreamBuilder<List<ListEntry>>(
      stream: _entries,
      builder: (context, snap) {
        final saved = snap.data ?? const <ListEntry>[];
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Container(
              padding: const EdgeInsets.only(bottom: 10),
              decoration: BoxDecoration(
                border: Border(bottom: BorderSide(color: p.ink, width: 3)),
              ),
              child: Semantics(
                header: true,
                child: Wrap(
                  spacing: 16,
                  runSpacing: 4,
                  crossAxisAlignment: WrapCrossAlignment.end,
                  children: [
                    Text(
                      list.name,
                      style: display(
                        (width * 0.03).clamp(24.0, 32.0),
                        stretch: 112,
                        weight: 780,
                        height: 1.1,
                        color: p.ink,
                      ),
                    ),
                    Text(
                      '${saved.length} project${saved.length == 1 ? '' : 's'}',
                      style: body(15, weight: 550, color: p.inkSoft, height: 1.6),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: TextButtonLink(
                _renaming ? 'Cancel renaming' : 'Rename',
                size: 15,
                semanticLabel: _renaming ? 'Cancel renaming ${list.name}' : 'Rename ${list.name}',
                onPressed: () => setState(() {
                  _renaming = !_renaming;
                  _renameError = null;
                  _name.text = list.name;
                }),
              ),
            ),
            if (_renaming)
              Align(
                alignment: Alignment.centerLeft,
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 26 * rem),
                  child: Padding(
                    padding: const EdgeInsets.only(top: 12, bottom: 16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (_renameError != null) Notice(_renameError!, kind: NoticeKind.error),
                        LabeledField(
                          label: 'New name',
                          controller: _name,
                          maxLength: maxListName,
                          autofocus: true,
                          hint: 'Up to 60 characters.',
                          onSubmitted: (_) => _rename(),
                        ),
                        PrimaryButton('Save name', small: true, onPressed: _rename),
                      ],
                    ),
                  ),
                ),
              ),
            if (snap.hasData && saved.isEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'This list is empty now. Save more projects to it, or delete it.',
                      style: body(17, color: p.inkSoft),
                    ),
                    const SizedBox(height: 4),
                    TextButtonLink('Delete this list', danger: true, onPressed: _delete),
                  ],
                ),
              )
            else
              for (final entry in saved) _EntryRow(list: list, entry: entry, onMessage: widget.onMessage),
          ],
        );
      },
    );
  }
}

class _EntryRow extends StatelessWidget {
  const _EntryRow({required this.list, required this.entry, required this.onMessage});

  final SavedList list;
  final ListEntry entry;
  final ValueChanged<String> onMessage;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final narrow = MediaQuery.sizeOf(context).width < 34 * rem;
    final services = context.services;
    final remove = TextButtonLink(
      'Remove',
      size: 15,
      semanticLabel: 'Remove ${entry.title} from ${list.name}',
      onPressed: () async => onMessage(await services.repo.remove(services.user!.uid, list, entry)),
    );
    final meta = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(entry.typeLabel, style: body(15, weight: 650, color: p.ink, height: 1.35)),
        Text(
          'Out ${weekdayShort(entry.releaseDate)}, ${monthShort(entry.releaseDate)} ${entry.releaseDate.day}',
          style: body(15, color: p.inkSoft, height: 1.35),
        ),
      ],
    );
    final titles = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: TextLink(
            entry.title,
            route: '/projects/${entry.releaseId}',
            style: body(20, weight: 700, height: 1.25, color: p.ink),
            color: p.ink,
            underlineOnHover: true,
          ),
        ),
        Text(entry.artist, style: body(17, color: p.inkSoft)),
      ],
    );
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 14),
      decoration: BoxDecoration(
        border: Border(bottom: BorderSide(color: p.line)),
      ),
      child: Row(
        crossAxisAlignment: narrow ? CrossAxisAlignment.start : CrossAxisAlignment.center,
        children: [
          Cover(size: narrow ? 44 : 56, coverUrl: entry.coverUrl, photoUrl: entry.artistPhotoUrl),
          const SizedBox(width: 16),
          if (narrow)
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [titles, const SizedBox(height: 4), meta, const SizedBox(height: 4), remove],
              ),
            )
          else ...[
            Expanded(child: titles),
            const SizedBox(width: 16),
            SizedBox(width: 12 * rem, child: meta),
            const SizedBox(width: 16),
            remove,
          ],
        ],
      ),
    );
  }
}
