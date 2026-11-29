// The riso gig-poster palette and type from docs/design/prototype1, carried over from the
// prototype's style.css. Colours live in [Palette]; read them with `context.palette`.

import 'package:flutter/material.dart';

@immutable
class Palette extends ThemeExtension<Palette> {
  const Palette({
    required this.paper,
    required this.surface,
    required this.ink,
    required this.inkSoft,
    required this.line,
    required this.blue,
    required this.blueDeep,
    required this.onBlue,
    required this.link,
    required this.pink,
    required this.onPink,
    required this.error,
    required this.errorWash,
  });

  final Color paper, surface, ink, inkSoft, line, blue, blueDeep, onBlue, link, pink, onPink, error, errorWash;

  static const light = Palette(
    paper: Color(0xFFF1F3F8),
    surface: Color(0xFFFFFFFF),
    ink: Color(0xFF181C55),
    inkSoft: Color(0xFF4F5689),
    line: Color(0xFFC9CEE4),
    blue: Color(0xFF3346D3),
    blueDeep: Color(0xFF2433A8),
    onBlue: Color(0xFFFFFFFF),
    link: Color(0xFF3346D3),
    pink: Color(0xFFFF6FA8),
    onPink: Color(0xFF181C55),
    error: Color(0xFFB3124A),
    errorWash: Color(0xFFFCE8EF),
  );

  static const dark = Palette(
    paper: Color(0xFF12153A),
    surface: Color(0xFF1B1F4D),
    ink: Color(0xFFEEF0FB),
    inkSoft: Color(0xFFAEB4DA),
    line: Color(0xFF353A73),
    blue: Color(0xFF7383FF),
    blueDeep: Color(0xFF93A0FF),
    onBlue: Color(0xFF0E1133),
    link: Color(0xFFA3ADFF),
    pink: Color(0xFFFF7DB3),
    onPink: Color(0xFF181C55),
    error: Color(0xFFFF8FB1),
    errorWash: Color(0xFF3A1631),
  );

  @override
  Palette copyWith() => this;

  @override
  Palette lerp(Palette? other, double t) => t < 0.5 || other == null ? this : other;
}

extension PaletteOf on BuildContext {
  Palette get palette => Theme.of(this).extension<Palette>()!;
}

const _display = 'Anybody';
const _text = 'InstrumentSans';

/// Anybody, the poster face. [stretch] is its width axis in percent (50–150).
TextStyle display(
  double size, {
  double stretch = 100,
  double weight = 720,
  double height = 1,
  Color? color,
  double letterSpacing = 0,
}) {
  return TextStyle(
    fontFamily: _display,
    fontSize: size,
    height: height,
    color: color,
    letterSpacing: letterSpacing * size,
    fontWeight: _nearest(weight),
    fontVariations: [FontVariation('wdth', stretch), FontVariation('wght', weight)],
    fontFeatures: const [FontFeature.tabularFigures()],
  );
}

/// Instrument Sans, for everything else.
TextStyle body(double size, {double weight = 400, double height = 1.55, Color? color}) {
  return TextStyle(
    fontFamily: _text,
    fontSize: size,
    height: height,
    color: color,
    fontWeight: _nearest(weight),
    fontVariations: [FontVariation('wght', weight)],
  );
}

FontWeight _nearest(double weight) => FontWeight.values[((weight / 100).round() - 1).clamp(0, 8)];

ThemeData buildTheme(Palette p, Brightness brightness) {
  final scheme = ColorScheme.fromSeed(
    seedColor: p.blue,
    brightness: brightness,
  ).copyWith(primary: p.blue, onPrimary: p.onBlue, surface: p.paper, onSurface: p.ink, error: p.error);
  return ThemeData(
    useMaterial3: true,
    brightness: brightness,
    colorScheme: scheme,
    scaffoldBackgroundColor: p.paper,
    fontFamily: _text,
    textTheme: TextTheme(
      bodyMedium: body(17, color: p.ink),
      bodyLarge: body(17, color: p.ink),
    ),
    extensions: [p],
    focusColor: p.blue.withValues(alpha: 0.18),
    hoverColor: p.line.withValues(alpha: 0.5),
    splashFactory: NoSplash.splashFactory,
    radioTheme: RadioThemeData(fillColor: WidgetStatePropertyAll(p.blue)),
    textSelectionTheme: TextSelectionThemeData(cursorColor: p.ink),
    snackBarTheme: SnackBarThemeData(
      backgroundColor: p.ink,
      contentTextStyle: body(15, color: p.paper),
    ),
    dialogTheme: DialogThemeData(backgroundColor: p.surface),
  );
}

/// 1rem in the prototype.
const rem = 16.0;
