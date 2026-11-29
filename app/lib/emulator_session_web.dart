import 'dart:async';
import 'dart:js_interop';
import 'dart:js_interop_unsafe';

import 'package:flutter/foundation.dart' show kDebugMode;

// Where the Firebase JS SDK keeps the signed-in user (packages/auth/src/platform_browser/persistence).
const _database = 'firebaseLocalStorageDb';
const _store = 'firebaseLocalStorage';

/// Deletes the saved user of the default Firebase app from IndexedDB, localStorage and sessionStorage
/// (see emulator_session.dart). Gives up quietly after two seconds, so startup never hangs on it.
///
/// Not needed in a debug run (`flutter run`) once this tab has connected to the emulator: firebase_auth_web
/// then reconnects before restoring the user, from the origin it saved in sessionStorage. Skipping it
/// keeps you signed in across reloads while you work on the app.
Future<void> forgetSavedSignIn(String apiKey) async {
  if (kDebugMode && _pluginReconnectsEmulator()) return;
  final key = 'firebase:authUser:$apiKey:[DEFAULT]';
  for (final name in ['localStorage', 'sessionStorage']) {
    try {
      (globalContext[name] as JSObject?)?.callMethod('removeItem'.toJS, key.toJS);
    } catch (_) {}
  }
  try {
    await _deleteFromIndexedDb(key).timeout(const Duration(seconds: 2));
  } catch (_) {}
}

/// firebase_auth_web's own check (shouldReusePersistedAuthEmulator): a loopback host and the emulator
/// origin it saved under `<app name>-firebaseEmulatorOrigin`.
bool _pluginReconnectsEmulator() {
  try {
    final host = ((globalContext['location'] as JSObject)['hostname'] as JSString).toDart;
    if (!const {'localhost', '127.0.0.1', '[::1]'}.contains(host)) return false;
    final saved = (globalContext['sessionStorage'] as JSObject)
        .callMethod<JSAny?>('getItem'.toJS, '[DEFAULT]-firebaseEmulatorOrigin'.toJS);
    return saved != null;
  } catch (_) {
    return false;
  }
}

Future<void> _deleteFromIndexedDb(String key) {
  final done = Completer<void>();
  void finish() {
    if (!done.isCompleted) done.complete();
  }

  final indexedDb = globalContext['indexedDB'] as JSObject?;
  if (indexedDb == null) return Future.value();
  final open = indexedDb.callMethod<JSObject>('open'.toJS, _database.toJS);
  // No database yet means nothing is saved. Abort, so this doesn't create an empty one.
  open['onupgradeneeded'] = ((JSAny? _) {
    (open['transaction'] as JSObject).callMethod('abort'.toJS);
  }).toJS;
  open['onerror'] = ((JSAny? _) => finish()).toJS;
  open['onblocked'] = ((JSAny? _) => finish()).toJS;
  open['onsuccess'] = ((JSAny? _) {
    final db = open['result'] as JSObject;
    void close() {
      db.callMethod('close'.toJS);
      finish();
    }

    final stores = db['objectStoreNames'] as JSObject;
    if (!(stores.callMethod<JSBoolean>('contains'.toJS, _store.toJS)).toDart) {
      close();
      return;
    }
    final tx = db.callMethod<JSObject>('transaction'.toJS, _store.toJS, 'readwrite'.toJS);
    tx.callMethod<JSObject>('objectStore'.toJS, _store.toJS).callMethod('delete'.toJS, key.toJS);
    tx['oncomplete'] = ((JSAny? _) => close()).toJS;
    tx['onerror'] = ((JSAny? _) => close()).toJS;
    tx['onabort'] = ((JSAny? _) => close()).toJS;
  }).toJS;
  return done.future;
}
