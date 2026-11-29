// An artist's description and earlier releases (US6).

import 'package:flutter/material.dart';

import '../models.dart';
import '../services.dart';
import '../theme.dart';
import '../week.dart';
import '../widgets/common.dart';
import '../widgets/frame.dart';
import 'project_screen.dart';

class ArtistScreen extends StatefulWidget {
  const ArtistScreen({super.key, required this.artistId});

  final String artistId;

  @override
  State<ArtistScreen> createState() => _ArtistScreenState();
}

class _ArtistScreenState extends State<ArtistScreen> {
  Future<Artist?>? _load;
  String? _loaded;

  @override
  Widget build(BuildContext context) {
    if (_loaded != widget.artistId) {
      _loaded = widget.artistId;
      _load = context.services.repo.artist(widget.artistId);
    }
    return FutureBuilder<Artist?>(
      future: _load,
      builder: (context, snap) {
        if (snap.hasError) return const LoadProblem();
        if (snap.connectionState != ConnectionState.done) return const PageFrame(child: LinearProgressIndicator());
        final artist = snap.data;
        if (artist == null) return const NotFound();
        return PageFrame(
          title: artist.name,
          child: _Artist(artist: artist),
        );
      },
    );
  }
}

class _Artist extends StatelessWidget {
  const _Artist({required this.artist});

  final Artist artist;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final width = MediaQuery.sizeOf(context).width;
    final sunday = weekOf(context.services.today()).first;
    final past = artist.pastBefore(sunday);
    final gap = (width * 0.035).clamp(24.0, 48.0);

    final art = LayoutBuilder(
      builder: (context, c) =>
          Cover(size: c.maxWidth.isFinite ? c.maxWidth : 240, photoUrl: artist.photoUrl, semanticLabel: artist.name),
    );

    final info = ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 44 * rem),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Heading(
            artist.name,
            style: display(
              (width * 0.046).clamp(36.0, 60.0),
              stretch: 112,
              weight: 820,
              height: 0.98,
              letterSpacing: -0.02,
              color: p.ink,
            ),
          ),
          const SizedBox(height: 20),
          Text(
            artist.description ?? "We don't have a description of ${artist.name} yet.",
            style: body(18, height: 1.55, color: artist.description == null ? p.inkSoft : p.ink),
          ),
          if (artist.description != null && artist.descriptionUrl != null)
            Padding(
              padding: const EdgeInsets.only(top: 24),
              child: Wrap(
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Text('From ', style: body(13, color: p.inkSoft)),
                  TextLink(
                    'Wikipedia',
                    url: artist.descriptionUrl,
                    style: body(13, color: p.link),
                  ),
                  Text(', shared under ', style: body(13, color: p.inkSoft)),
                  TextLink(
                    'CC BY-SA 4.0',
                    url: 'https://creativecommons.org/licenses/by-sa/4.0/',
                    style: body(13, color: p.link),
                  ),
                  Text('.', style: body(13, color: p.inkSoft)),
                ],
              ),
            ),
          const SizedBox(height: 40),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.only(bottom: 8),
            decoration: BoxDecoration(
              border: Border(bottom: BorderSide(color: p.ink, width: 3)),
            ),
            child: Heading('Discography', style: body(22, weight: 700, color: p.ink)),
          ),
          if (past.isEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 16),
              child: Text('This is their debut release.', style: body(17, color: p.inkSoft)),
            )
          else
            for (final release in past)
              Container(
                padding: const EdgeInsets.symmetric(vertical: 12),
                decoration: BoxDecoration(
                  border: Border(bottom: BorderSide(color: p.line)),
                ),
                child: Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  spacing: 16,
                  runSpacing: 4,
                  children: [
                    Text(release.title, style: body(17, weight: 650, color: p.ink)),
                    Text('${release.typeLabel} · ${release.releaseDate.year}', style: body(17, color: p.inkSoft)),
                  ],
                ),
              ),
        ],
      ),
    );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const BackLink(),
        const InkRule(),
        SizedBox(height: (width * 0.025).clamp(20.0, 32.0)),
        if (width < 40 * rem) ...[
          ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 15 * rem),
            child: art,
          ),
          SizedBox(height: gap),
          info,
        ] else
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SizedBox(width: (width * 0.2).clamp(10 * rem, 15 * rem), child: art),
              SizedBox(width: gap),
              Expanded(child: info),
            ],
          ),
      ],
    );
  }
}
