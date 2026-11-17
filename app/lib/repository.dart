// Every Firestore read and write the screens make. No REST API: the SDK talks to Firestore, and
// firestore.rules decide who may do what (docs/03-architecture.md).

import 'package:cloud_firestore/cloud_firestore.dart';

import 'models.dart';
import 'week.dart';

const maxListName = 60;

// The prototype's wording (src/album_tracker/lists.py).
const chooseList = 'Choose a list, or name a new one.';
const nameList = 'Name your new list.';
const nameTheList = 'Give the list a name.';
const nameTooLong = 'Keep list names to $maxListName characters or fewer.';
String nameTaken(String name) => 'You already have a list called “$name”.';
const alreadySaved = 'Already in this list.';
String savedTo(String name) => 'Saved to “$name”.';
String removedFrom(String title, String list) => 'Removed “$title” from “$list”.';
String listDeleted(String name) => 'Deleted “$name”.';
String renamedTo(String name) => 'Renamed to “$name”.';

/// A list name with runs of spaces collapsed, or the problem with it.
({String name, String? problem}) cleanListName(String raw, {String blankError = nameList}) {
  final name = raw.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).join(' ');
  if (name.isEmpty) return (name: name, problem: blankError);
  if (name.length > maxListName) return (name: name, problem: nameTooLong);
  return (name: name, problem: null);
}

String nameKey(String name) => name.toLowerCase();

class ListProblem implements Exception {
  ListProblem(this.message);
  final String message;
  @override
  String toString() => message;
}

class Repository {
  Repository(this.db);

  final FirebaseFirestore db;

  CollectionReference<Map<String, dynamic>> get _releases => db.collection('releases');
  CollectionReference<Map<String, dynamic>> _lists(String uid) => db.collection('users').doc(uid).collection('lists');

  // ---------- Releases and artists (US2, US3, US6) ----------

  /// Every release in the week starting [sunday], by date then title. Genre filtering happens on the
  /// screen, because the tabs need every genre's count anyway.
  Stream<List<Release>> week(DateTime sunday) => _releases
      .where('weekStart', isEqualTo: isoDate(sunday))
      .snapshots()
      .map((snap) => snap.docs.map(Release.fromDoc).toList()..sort(byDateThenTitle));

  Future<Release?> release(String id) async {
    final doc = await _releases.doc(id).get();
    return doc.exists ? Release.fromDoc(doc) : null;
  }

  Future<Artist?> artist(String id) async {
    final doc = await db.collection('artists').doc(id).get();
    return doc.exists ? Artist.fromDoc(doc) : null;
  }

  // ---------- Lists (US4) ----------

  Stream<List<SavedList>> lists(String uid) =>
      _lists(uid).orderBy('nameKey').snapshots().map((snap) => snap.docs.map(SavedList.fromDoc).toList());

  Stream<List<ListEntry>> entries(String uid, String listId) => _lists(uid)
      .doc(listId)
      .collection('entries')
      .orderBy('savedAt')
      .snapshots()
      .map((snap) => snap.docs.map(ListEntry.fromDoc).toList());

  /// Ids of the listener's lists that already hold [releaseId].
  Stream<Set<String>> listsHolding(String uid, String releaseId) => lists(uid).asyncMap((all) async {
    final held = <String>{};
    for (final list in all) {
      final entry = await _lists(uid).doc(list.id).collection('entries').doc(releaseId).get();
      if (entry.exists) held.add(list.id);
    }
    return held;
  });

  Future<DocumentSnapshot<Map<String, dynamic>>?> _listNamed(String uid, String name) async {
    final found = await _lists(uid).where('nameKey', isEqualTo: nameKey(name)).limit(1).get();
    return found.docs.isEmpty ? null : found.docs.first;
  }

  /// Saves [release] to the list [listId], or to the list named [newName] (made if it's new).
  /// Returns the message to show. Throws [ListProblem] for a missing list or a name that won't do.
  Future<String> save(String uid, Release release, {String? listId, String? newName}) async {
    final list = await _findOrMakeList(uid, listId: listId, newName: newName);

    final entryRef = list.ref.collection('entries').doc(release.id);
    if (!list.isNew && (await entryRef.get()).exists) return alreadySaved;

    final batch = db.batch();
    if (list.isNew) {
      batch.set(list.ref, _newListFields(list.name));
    }
    batch.set(entryRef, {...release.entryFields(), 'savedAt': FieldValue.serverTimestamp()});
    await batch.commit();
    return savedTo(list.name);
  }

  /// The list [listId], or the list named [newName], or a new list by that name (not yet written,
  /// so [isNew] is true). Throws [ListProblem] for a missing list or a name that won't do.
  Future<({DocumentReference<Map<String, dynamic>> ref, String name, bool isNew})> _findOrMakeList(
    String uid, {
    String? listId,
    String? newName,
  }) async {
    if (listId != null) {
      final doc = await _lists(uid).doc(listId).get();
      if (!doc.exists) throw ListProblem(chooseList);
      return (ref: doc.reference, name: doc.data()!['name'] as String, isNew: false);
    }
    final cleaned = cleanListName(newName ?? '');
    if (cleaned.problem != null) throw ListProblem(cleaned.problem!);
    final existing = await _listNamed(uid, cleaned.name);
    if (existing != null) {
      return (ref: existing.reference, name: existing.data()!['name'] as String, isNew: false);
    }
    return (ref: _lists(uid).doc(), name: cleaned.name, isNew: true);
  }

  /// What a new list stores. firestore.rules allow exactly these fields.
  static Map<String, Object> _newListFields(String name) =>
      {'name': name, 'nameKey': nameKey(name), 'createdAt': FieldValue.serverTimestamp()};

  Future<String> rename(String uid, String listId, String raw) async {
    final cleaned = cleanListName(raw, blankError: nameTheList);
    if (cleaned.problem != null) throw ListProblem(cleaned.problem!);
    final existing = await _listNamed(uid, cleaned.name);
    if (existing != null && existing.id != listId) throw ListProblem(nameTaken(cleaned.name));
    await _lists(uid).doc(listId).update({'name': cleaned.name, 'nameKey': nameKey(cleaned.name)});
    return renamedTo(cleaned.name);
  }

  Future<String> remove(String uid, SavedList list, ListEntry entry) async {
    await _lists(uid).doc(list.id).collection('entries').doc(entry.releaseId).delete();
    return removedFrom(entry.title, list.name);
  }

  /// Deletes a list. The screen only offers this once the list is empty.
  Future<String> deleteList(String uid, SavedList list) async {
    await _lists(uid).doc(list.id).delete();
    return listDeleted(list.name);
  }
}
