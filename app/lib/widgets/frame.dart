// The page frame: the wordmark and, once signed in, the nav and account, then the page. On phone-width
// screens the nav moves to a bar at the bottom.

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../services.dart';
import '../theme.dart';
import 'common.dart';

const maxMeasure = 80 * rem;

double gutterFor(double width) => (width * 0.04).clamp(16.0, 48.0);

/// Below this width the header stacks and the nav is a bottom bar.
bool isNarrow(BuildContext context) => MediaQuery.sizeOf(context).width < 34 * rem;

/// The nav's destinations, in order.
const _destinations = [
  (label: 'This week', route: '/releases', icon: Icons.album_outlined, selectedIcon: Icons.album),
  (label: 'My lists', route: '/lists', icon: Icons.library_music_outlined, selectedIcon: Icons.library_music),
];

class PageFrame extends StatelessWidget {
  const PageFrame({super.key, required this.child, this.current, this.title});

  final Widget child;

  /// The nav item to underline: '/releases' or '/lists'.
  final String? current;

  /// The browser tab's title, before " | Weekly Album Tracker".
  final String? title;

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    final gutter = gutterFor(width);
    final narrow = isNarrow(context);
    final bottomNav = narrow && context.services.user != null;

    Widget measure(Widget child) => Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: maxMeasure),
        child: Padding(padding: EdgeInsets.symmetric(horizontal: gutter), child: child),
      ),
    );

    final content = Padding(
      padding: EdgeInsets.only(top: (width * 0.04).clamp(16.0, 48.0), bottom: 80),
      child: child,
    );

    final page = Scaffold(
      bottomNavigationBar: bottomNav ? _BottomNav(current: current) : null,
      body: SafeArea(
        // Phones: the header scrolls away with the page and the nav is at the bottom.
        // Wider screens: a menu bar across the top that stays put while the page scrolls.
        child: narrow
            ? SingleChildScrollView(
                child: measure(
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [_Header(current: current), content],
                  ),
                ),
              )
            : Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _MenuBar(child: measure(_Header(current: current))),
                  Expanded(child: SingleChildScrollView(child: measure(content))),
                ],
              ),
      ),
    );
    return Title(
      title: title == null ? 'Weekly Album Tracker' : '$title | Weekly Album Tracker',
      color: context.palette.blue,
      child: page,
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({this.current});

  final String? current;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final services = context.services;
    final user = services.user;
    final narrow = isNarrow(context);

    final wordmark = Semantics(
      link: true,
      label: 'Weekly Album Tracker, this week',
      excludeSemantics: true,
      child: InkWell(
        onTap: () => context.go(user == null ? '/signin' : '/releases'),
        borderRadius: BorderRadius.circular(4),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox.square(dimension: 24, child: CustomPaint(painter: _DiscPainter(p))),
            const SizedBox(width: 9),
            Text('Weekly Album Tracker', style: display(18, stretch: 85, weight: 760, color: p.ink)),
          ],
        ),
      ),
    );

    // On phones the nav is the bottom bar instead (_BottomNav).
    final nav = user == null || narrow
        ? null
        : Row(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (final (i, d) in _destinations.indexed) ...[
                if (i > 0) const SizedBox(width: 8),
                _NavLink(d.label, route: d.route, current: current == d.route),
              ],
            ],
          );

    final account = user == null
        ? null
        : Row(
            mainAxisSize: narrow ? MainAxisSize.max : MainAxisSize.min,
            children: [
              Flexible(
                child: Text(
                  user.email ?? '',
                  style: body(15, color: p.inkSoft),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              if (narrow) const Spacer() else const SizedBox(width: 16),
              TextButtonLink(
                'Sign out',
                size: 15,
                onPressed: () async {
                  await services.auth.signOut();
                  if (context.mounted) context.go('/signin');
                },
              ),
            ],
          );

    if (narrow) {
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [wordmark, const Spacer(), const ThemeToggle()]),
            if (account != null) ...[const SizedBox(height: 4), account],
          ],
        ),
      );
    }
    // In the menu bar: the nav items fill its height, so their underline sits on its bottom edge.
    return SizedBox(
      height: _MenuBar.height,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Center(child: wordmark),
          if (nav != null) ...[const SizedBox(width: 40), nav],
          const SizedBox(width: 24),
          // Takes what's left, so a long email shortens with "…" instead of pushing the bar over.
          Expanded(
            child: Align(alignment: Alignment.centerRight, child: account),
          ),
          const SizedBox(width: 16),
          const Center(child: ThemeToggle()),
        ],
      ),
    );
  }
}

/// Switches between light and dark. It starts from the device setting; a tap picks the other one and
/// the choice is remembered (theme_choice.dart).
class ThemeToggle extends StatelessWidget {
  const ThemeToggle({super.key});

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final dark = Theme.of(context).brightness == Brightness.dark;
    final label = dark ? 'Switch to light mode' : 'Switch to dark mode';
    return IconButton(
      tooltip: label,
      onPressed: () => context.services.setThemeMode(dark ? ThemeMode.light : ThemeMode.dark),
      color: p.ink,
      hoverColor: p.line.withValues(alpha: 0.5),
      icon: Icon(dark ? Icons.light_mode_outlined : Icons.dark_mode_outlined, semanticLabel: label),
    );
  }
}

/// The desktop menu bar: full width, on the surface colour, with a rule under it.
class _MenuBar extends StatelessWidget {
  const _MenuBar({required this.child});

  static const height = 64.0;

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: p.surface,
        border: Border(bottom: BorderSide(color: p.line)),
      ),
      child: child,
    );
  }
}

class _NavLink extends StatelessWidget {
  const _NavLink(this.label, {required this.route, required this.current});

  final String label, route;
  final bool current;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return Semantics(
      link: true,
      selected: current,
      // A menu-bar item: as tall as the bar, with the current page's underline on the bar's bottom edge.
      child: InkWell(
        onTap: () => context.go(route),
        hoverColor: p.paper,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14),
          alignment: Alignment.center,
          decoration: BoxDecoration(
            border: Border(bottom: BorderSide(color: current ? p.pink : Colors.transparent, width: 3)),
          ),
          child: Text(label, style: body(17, weight: current ? 700 : 550, color: current ? p.ink : p.inkSoft)),
        ),
      ),
    );
  }
}

/// The nav on phone-width screens: a bar fixed to the bottom, like a phone app's tabs.
class _BottomNav extends StatelessWidget {
  const _BottomNav({this.current});

  /// '/releases' or '/lists'. Null on pages under neither (a project or an artist), which highlight neither.
  final String? current;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final index = _destinations.indexWhere((d) => d.route == current);
    final highlight = index >= 0;
    return DecoratedBox(
      decoration: BoxDecoration(border: Border(top: BorderSide(color: p.line))),
      child: NavigationBarTheme(
        data: NavigationBarThemeData(
          backgroundColor: p.surface,
          surfaceTintColor: Colors.transparent,
          elevation: 0,
          height: 64,
          indicatorColor: highlight ? p.pink : Colors.transparent,
          iconTheme: WidgetStateProperty.resolveWith(
            (states) => IconThemeData(
              color: highlight && states.contains(WidgetState.selected) ? p.onPink : p.inkSoft,
            ),
          ),
          labelTextStyle: WidgetStateProperty.resolveWith(
            (states) => highlight && states.contains(WidgetState.selected)
                ? body(13, weight: 700, color: p.ink)
                : body(13, weight: 550, color: p.inkSoft),
          ),
        ),
        child: NavigationBar(
          // NavigationBar always marks one item; with highlight off it looks like neither.
          selectedIndex: highlight ? index : 0,
          onDestinationSelected: (i) {
            if (i != index) context.go(_destinations[i].route);
          },
          destinations: [
            for (final d in _destinations)
              NavigationDestination(
                icon: Icon(d.icon),
                selectedIcon: Icon(highlight ? d.selectedIcon : d.icon),
                label: d.label,
              ),
          ],
        ),
      ),
    );
  }
}

class _DiscPainter extends CustomPainter {
  _DiscPainter(this.p);
  final Palette p;

  @override
  void paint(Canvas canvas, Size size) {
    final c = size.center(Offset.zero), unit = size.width / 24;
    canvas.drawCircle(c, 11 * unit, Paint()..color = p.pink);
    canvas.drawCircle(c, 3.2 * unit, Paint()..color = p.paper);
  }

  @override
  bool shouldRepaint(_DiscPainter old) => old.p != p;
}

/// A page's big title, like "My lists".
class PageTitle extends StatelessWidget {
  const PageTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) {
    final size = (MediaQuery.sizeOf(context).width * 0.055).clamp(36.0, 68.0);
    return Heading(
      text,
      style: display(size, stretch: 135, weight: 820, height: 0.95, letterSpacing: -0.02, color: context.palette.ink),
    );
  }
}

/// A plain empty or error state: a heading, a line or two, and somewhere to go.
class EmptyState extends StatelessWidget {
  const EmptyState({super.key, required this.heading, this.lines = const [], this.action});

  final String heading;
  final List<String> lines;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    return ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 40 * rem),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Heading(
            heading,
            style: body(24, weight: 700, height: 1.2, color: p.ink),
            padding: const EdgeInsets.only(bottom: 8),
          ),
          for (final line in lines)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(line, style: body(17, color: p.inkSoft)),
            ),
          ?action,
        ],
      ),
    );
  }
}
