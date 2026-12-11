// The documents the app reads (docs/03-architecture.md). The import function writes releases and
// artists; listeners write only their own lists.

import 'package:cloud_firestore/cloud_firestore.dart';

import 'week.dart';

const _typeLabels = {'album': 'Album', 'ep': 'EP', 'mixtape': 'Mixtape'};

String typeLabel(String type) => _typeLabels[type] ?? (type.isEmpty ? type : type[0].toUpperCase() + type.substring(1));

String? _text(Map<String, dynamic> data, String field) {
  final value = data[field];
  return value is String && value.isNotEmpty ? value : null;
}

class Release {
  Release({
    required this.id,
    required this.title,
    required this.artist,
    required this.artistId,
    required this.type,
    required this.releaseDate,
    this.genres = const [],
    this.coverUrl,
    this.artistPhotoUrl,
    this.linkUrl,
    this.source = 'wikipedia',
    this.credits = const [],
  });

  factory Release.fromDoc(DocumentSnapshot<Map<String, dynamic>> doc) {
    final data = doc.data()!;
    return Release(
      id: doc.id,
      title: data['title'] as String,
      artist: data['artist'] as String,
      artistId: data['artistId'] as String,
      type: data['type'] as String? ?? 'album',
      releaseDate: parseIsoDate(data['releaseDate'] as String),
      genres: [for (final g in (data['genres'] as List? ?? const [])) g as String],
      coverUrl: _text(data, 'coverUrl'),
      artistPhotoUrl: _text(data, 'artistPhotoUrl'),
      linkUrl: _text(data, 'linkUrl'),
      source: data['source'] as String? ?? 'wikipedia',
      credits: [
        for (final c in (data['credits'] as List? ?? const []))
          if (c is Map && c['name'] is String && c['artistId'] is String)
            Credit(c['name'] as String, c['artistId'] as String),
      ],
    );
  }

  final String id, title, artist, artistId, type, source;
  final DateTime releaseDate;
  final List<String> genres;
  final String? coverUrl, artistPhotoUrl, linkUrl;

  /// Each artist on a collaboration, from the import. Empty for a single artist.
  final List<Credit> credits;

  /// The artists to describe: each collaborator, or the one artist.
  List<Credit> get artists => credits.isNotEmpty ? credits : [Credit(artist, artistId)];

  String get typeLabel => _typeLabels[type] ?? type;

  /// What a list entry keeps of the release, so My lists needs no extra reads.
  Map<String, Object?> entryFields() => {
    'title': title,
    'artist': artist,
    'type': type,
    'releaseDate': isoDate(releaseDate),
    'coverUrl': coverUrl,
    'artistPhotoUrl': artistPhotoUrl,
  };
}

/// One artist credited on a release, with their own artist page.
class Credit {
  const Credit(this.name, this.artistId);

  final String name, artistId;
}

/// By release date, then title ignoring case (the prototype's order; gaps.md US2).
int byDateThenTitle(Release a, Release b) {
  final byDate = a.releaseDate.compareTo(b.releaseDate);
  return byDate != 0 ? byDate : a.title.toLowerCase().compareTo(b.title.toLowerCase());
}

class PastRelease {
  PastRelease(this.title, this.type, this.releaseDate);

  final String title, type;
  final DateTime releaseDate;

  String get typeLabel => _typeLabels[type] ?? type;
}

class Artist {
  Artist({
    required this.id,
    required this.name,
    this.photoUrl,
    this.description,
    this.descriptionUrl,
    this.discography = const [],
  });

  factory Artist.fromDoc(DocumentSnapshot<Map<String, dynamic>> doc) {
    final data = doc.data()!;
    return Artist(
      id: doc.id,
      name: data['name'] as String,
      photoUrl: _text(data, 'photoUrl'),
      description: _text(data, 'description'),
      descriptionUrl: _text(data, 'descriptionUrl'),
      discography: [
        for (final item in (data['discography'] as List? ?? const []))
          if (item is Map && item['title'] is String && item['releaseDate'] is String)
            PastRelease(
              item['title'] as String,
              item['type'] as String? ?? 'album',
              parseIsoDate(item['releaseDate'] as String),
            ),
      ],
    );
  }

  final String id, name;
  final String? photoUrl, description, descriptionUrl;
  final List<PastRelease> discography;

  /// Releases from before this week, newest first.
  List<PastRelease> pastBefore(DateTime sunday) =>
      discography.where((r) => r.releaseDate.isBefore(sunday)).toList()..sort((a, b) {
        final byDate = b.releaseDate.compareTo(a.releaseDate);
        return byDate != 0 ? byDate : a.title.toLowerCase().compareTo(b.title.toLowerCase());
      });

  /// The first two sentences, for the project page.
  String? get shortDescription {
    final text = description?.trim();
    if (text == null) return null;
    return text.split(RegExp(r'(?<=[.!?])\s+')).take(2).join(' ');
  }
}

class SavedList {
  SavedList(this.id, this.name);

  factory SavedList.fromDoc(DocumentSnapshot<Map<String, dynamic>> doc) =>
      SavedList(doc.id, doc.data()!['name'] as String);

  final String id, name;
}

class ListEntry {
  ListEntry({
    required this.releaseId,
    required this.title,
    required this.artist,
    required this.type,
    required this.releaseDate,
    this.coverUrl,
    this.artistPhotoUrl,
  });

  factory ListEntry.fromDoc(DocumentSnapshot<Map<String, dynamic>> doc) {
    final data = doc.data()!;
    return ListEntry(
      releaseId: doc.id,
      title: data['title'] as String,
      artist: data['artist'] as String,
      type: data['type'] as String? ?? 'album',
      releaseDate: parseIsoDate(data['releaseDate'] as String),
      coverUrl: _text(data, 'coverUrl'),
      artistPhotoUrl: _text(data, 'artistPhotoUrl'),
    );
  }

  final String releaseId, title, artist, type;
  final DateTime releaseDate;
  final String? coverUrl, artistPhotoUrl;

  String get typeLabel => _typeLabels[type] ?? type;
}
