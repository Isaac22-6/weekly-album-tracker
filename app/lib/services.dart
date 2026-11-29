// What every screen needs, handed down the tree so tests can swap in fakes.

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/material.dart';

import 'repository.dart';
import 'theme_choice.dart';
import 'week.dart';

class Services {
  Services({required this.auth, required this.repo, DateTime Function()? today, ThemeMode? themeMode})
    : today = today ?? todayInNewYork,
      themeMode = ValueNotifier(themeMode ?? loadThemeChoice());

  final FirebaseAuth auth;
  final Repository repo;

  /// Today's date in New York.
  final DateTime Function() today;

  /// Light, dark, or the device setting. The header's toggle sets it and saves it.
  final ValueNotifier<ThemeMode> themeMode;

  void setThemeMode(ThemeMode mode) {
    themeMode.value = mode;
    saveThemeChoice(mode);
  }

  User? get user => auth.currentUser;
}

class AppScope extends InheritedWidget {
  const AppScope({super.key, required this.services, required super.child});

  final Services services;

  static Services of(BuildContext context) => context.dependOnInheritedWidgetOfExactType<AppScope>()!.services;

  @override
  bool updateShouldNotify(AppScope oldWidget) => services != oldWidget.services;
}

extension ServicesOf on BuildContext {
  Services get services => AppScope.of(this);
}
