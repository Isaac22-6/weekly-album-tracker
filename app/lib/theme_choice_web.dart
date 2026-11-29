import 'dart:js_interop';
import 'dart:js_interop_unsafe';

import 'package:flutter/material.dart';

const _key = 'weekly-album-tracker-theme';

JSObject? get _storage {
  try {
    return globalContext['localStorage'] as JSObject?;
  } catch (_) {
    return null; // storage blocked, e.g. some private windows
  }
}

/// The saved choice: light, dark, or the device setting if nothing is saved.
ThemeMode loadThemeChoice() {
  try {
    final saved = _storage?.callMethod<JSAny?>('getItem'.toJS, _key.toJS);
    return switch (saved == null ? null : (saved as JSString).toDart) {
      'light' => ThemeMode.light,
      'dark' => ThemeMode.dark,
      _ => ThemeMode.system,
    };
  } catch (_) {
    return ThemeMode.system;
  }
}

void saveThemeChoice(ThemeMode mode) {
  try {
    if (mode == ThemeMode.system) {
      _storage?.callMethod('removeItem'.toJS, _key.toJS);
    } else {
      _storage?.callMethod('setItem'.toJS, _key.toJS, mode.name.toJS);
    }
  } catch (_) {}
}
