import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'router.dart';
import 'services.dart';
import 'theme.dart';

class WeeklyAlbumTrackerApp extends StatefulWidget {
  const WeeklyAlbumTrackerApp({super.key, required this.services, this.initialLocation = '/releases'});

  final Services services;
  final String initialLocation;

  @override
  State<WeeklyAlbumTrackerApp> createState() => _WeeklyAlbumTrackerAppState();
}

class _WeeklyAlbumTrackerAppState extends State<WeeklyAlbumTrackerApp> {
  late final GoRouter _router = buildRouter(widget.services, initialLocation: widget.initialLocation);

  @override
  void dispose() {
    _router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScope(
      services: widget.services,
      child: ValueListenableBuilder<ThemeMode>(
        valueListenable: widget.services.themeMode,
        builder: (context, mode, _) => MaterialApp.router(
          title: 'Weekly Album Tracker',
          debugShowCheckedModeBanner: false,
          theme: buildTheme(Palette.light, Brightness.light),
          darkTheme: buildTheme(Palette.dark, Brightness.dark),
          themeMode: mode,
          routerConfig: _router,
        ),
      ),
    );
  }
}
