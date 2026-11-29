// Small pieces shared by every screen: links, buttons, notices, fields, the record placeholder.

import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../theme.dart';

/// Underlined text that goes to an in-app [route], or opens an outside [url] in a new tab.
class TextLink extends StatefulWidget {
  const TextLink(
    this.label, {
    super.key,
    this.route,
    this.url,
    this.onTap,
    this.style,
    this.semanticLabel,
    this.color,
    this.underlineOnHover = false,
  });

  final String label;
  final String? route, url, semanticLabel;
  final VoidCallback? onTap;
  final TextStyle? style;
  final Color? color;

  /// Plain until hovered or focused, like a project title in a list.
  final bool underlineOnHover;

  @override
  State<TextLink> createState() => _TextLinkState();
}

class _TextLinkState extends State<TextLink> {
  bool _hover = false, _focus = false;

  void _go() {
    if (widget.onTap != null) {
      widget.onTap!();
    } else if (widget.route != null) {
      context.go(widget.route!);
    } else if (widget.url != null) {
      launchUrl(Uri.parse(widget.url!), webOnlyWindowName: '_blank');
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final color = widget.color ?? p.link;
    final base = widget.style ?? body(17, weight: 600, color: color);
    return Semantics(
      link: true,
      label: widget.semanticLabel,
      excludeSemantics: widget.semanticLabel != null,
      child: FocusableActionDetector(
        mouseCursor: SystemMouseCursors.click,
        onShowHoverHighlight: (v) => setState(() => _hover = v),
        onShowFocusHighlight: (v) => setState(() => _focus = v),
        actions: {ActivateIntent: CallbackAction<ActivateIntent>(onInvoke: (_) => _go())},
        shortcuts: const {SingleActivator(LogicalKeyboardKey.enter): ActivateIntent()},
        child: GestureDetector(
          onTap: _go,
          child: Container(
            decoration: _focus ? focusRing(p) : null,
            child: Text(
              widget.label,
              style: base.copyWith(
                color: base.color ?? color,
                decoration: widget.underlineOnHover && !_hover && !_focus
                    ? TextDecoration.none
                    : TextDecoration.underline,
                decorationColor: base.color ?? color,
                decorationThickness: _hover && !widget.underlineOnHover ? 2.2 : 1.2,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

BoxDecoration focusRing(Palette p, {double radius = 4}) => BoxDecoration(
  borderRadius: BorderRadius.circular(radius),
  border: Border.all(color: p.blue, width: 3, strokeAlign: BorderSide.strokeAlignOutside),
);

/// The pill-shaped blue button.
class PrimaryButton extends StatelessWidget {
  const PrimaryButton(this.label, {super.key, required this.onPressed, this.busy = false, this.small = false});

  final String label;
  final VoidCallback? onPressed;
  final bool busy, small;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final button = FilledButton(
      onPressed: busy ? null : onPressed,
      style: ButtonStyle(
        backgroundColor: WidgetStateProperty.resolveWith(
          (s) => s.contains(WidgetState.hovered) || s.contains(WidgetState.pressed) ? p.blueDeep : p.blue,
        ),
        foregroundColor: WidgetStatePropertyAll(p.onBlue),
        padding: WidgetStatePropertyAll(
          small
              ? const EdgeInsets.symmetric(horizontal: 20, vertical: 14)
              : const EdgeInsets.symmetric(horizontal: 24, vertical: 19),
        ),
        shape: const WidgetStatePropertyAll(StadiumBorder()),
        side: WidgetStateProperty.resolveWith(
          (s) => s.contains(WidgetState.focused)
              ? BorderSide(color: p.ink, width: 3, strokeAlign: BorderSide.strokeAlignOutside)
              : BorderSide.none,
        ),
        textStyle: WidgetStatePropertyAll(body(small ? 15 : 17, weight: 650, height: 1)),
        overlayColor: const WidgetStatePropertyAll(Colors.transparent),
      ),
      child: Text(label),
    );
    return small ? button : SizedBox(width: double.infinity, child: button);
  }
}

/// A plain underlined button, like "Sign out" or "Remove".
class TextButtonLink extends StatelessWidget {
  const TextButtonLink(
    this.label, {
    super.key,
    required this.onPressed,
    this.danger = false,
    this.size = 17,
    this.semanticLabel,
  });

  final String label;
  final VoidCallback onPressed;
  final bool danger;
  final double size;
  final String? semanticLabel;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final color = danger ? p.error : p.link;
    return Semantics(
      button: true,
      label: semanticLabel,
      excludeSemantics: semanticLabel != null,
      child: TextLink(
        label,
        onTap: onPressed,
        style: body(size, weight: 600, color: color),
        color: color,
      ),
    );
  }
}

enum NoticeKind { info, error }

/// A short message with a coloured rule on its left: blue for news, red for problems.
class Notice extends StatelessWidget {
  const Notice(this.message, {super.key, this.kind = NoticeKind.info, this.trailing, this.background});

  final String message;
  final NoticeKind kind;
  final Widget? trailing;
  final Color? background;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final error = kind == NoticeKind.error;
    return Semantics(
      liveRegion: true,
      child: Container(
        width: double.infinity,
        margin: const EdgeInsets.only(bottom: 20),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        decoration: BoxDecoration(
          color: error ? p.errorWash : (background ?? p.paper),
          border: Border(left: BorderSide(color: error ? p.error : p.blue, width: 4)),
          borderRadius: const BorderRadius.horizontal(right: Radius.circular(6)),
        ),
        child: Wrap(
          spacing: 8,
          runSpacing: 4,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(message, style: body(15, color: p.ink)),
            ?trailing,
          ],
        ),
      ),
    );
  }
}

/// A labelled text box with an optional hint and error, like the prototype's `.field`.
class LabeledField extends StatelessWidget {
  const LabeledField({
    super.key,
    required this.label,
    required this.controller,
    this.hint,
    this.labelTrailing,
    this.obscure = false,
    this.suffix,
    this.keyboardType,
    this.autofillHints,
    this.autofocus = false,
    this.maxLength,
    this.onSubmitted,
    this.placeholder,
    this.hideLabel = false,
    this.onChanged,
    this.focusNode,
  });

  final String label;
  final TextEditingController controller;
  final String? hint, placeholder;
  final Widget? labelTrailing, suffix;
  final bool obscure, autofocus, hideLabel;
  final TextInputType? keyboardType;
  final Iterable<String>? autofillHints;
  final int? maxLength;
  final ValueChanged<String>? onSubmitted, onChanged;
  final FocusNode? focusNode;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    OutlineInputBorder border(Color color, double width) => OutlineInputBorder(
      borderRadius: BorderRadius.circular(6),
      borderSide: BorderSide(color: color, width: width),
    );
    return Padding(
      padding: const EdgeInsets.only(bottom: 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (!hideLabel)
            Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.end,
                spacing: 16,
                children: [
                  ExcludeSemantics(
                    child: Text(label, style: body(15, weight: 620, color: p.ink)),
                  ),
                  ?labelTrailing,
                ],
              ),
            ),
          TextField(
            controller: controller,
            focusNode: focusNode,
            obscureText: obscure,
            keyboardType: keyboardType,
            autofillHints: autofillHints,
            autofocus: autofocus,
            onSubmitted: onSubmitted,
            onChanged: onChanged,
            maxLength: maxLength,
            style: body(17, color: p.ink),
            decoration: InputDecoration(
              labelText: null,
              hintText: placeholder,
              hintStyle: body(17, color: p.inkSoft),
              semanticCounterText: '',
              counterText: '',
              filled: true,
              fillColor: p.surface,
              isDense: true,
              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
              enabledBorder: border(p.ink, 2),
              focusedBorder: border(p.blue, 3),
              suffixIcon: suffix,
            ),
          ).withSemanticsLabel(label),
          if (hint != null)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(hint!, style: body(14, color: p.inkSoft, height: 1.4)),
            ),
        ],
      ),
    );
  }
}

extension on Widget {
  Widget withSemanticsLabel(String label) => Semantics(label: label, child: this);
}

/// A white rounded panel, for forms.
class Panel extends StatelessWidget {
  const Panel({super.key, required this.child, this.maxWidth});

  final Widget child;
  final double? maxWidth;

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    final pad = (width * 0.03).clamp(24.0, 36.0);
    return ConstrainedBox(
      constraints: BoxConstraints(maxWidth: maxWidth ?? double.infinity),
      child: Container(
        padding: EdgeInsets.all(pad),
        decoration: BoxDecoration(color: context.palette.surface, borderRadius: BorderRadius.circular(12)),
        child: child,
      ),
    );
  }
}

/// A heading, marked as one for screen readers.
class Heading extends StatelessWidget {
  const Heading(this.text, {super.key, required this.style, this.padding = EdgeInsets.zero});

  final String text;
  final TextStyle style;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) => Padding(
    padding: padding,
    child: Semantics(header: true, child: Text(text, style: style)),
  );
}

/// A record in its sleeve, in the poster's two inks: shown when a project has no cover or photo.
class RecordPlaceholder extends StatelessWidget {
  const RecordPlaceholder({super.key, required this.size});

  final double size;

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: SizedBox.square(
      dimension: size,
      child: CustomPaint(painter: _RecordPainter(context.palette)),
    ),
  );
}

class _RecordPainter extends CustomPainter {
  _RecordPainter(this.p);
  final Palette p;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final r = RRect.fromRectAndRadius(rect.deflate(0.5), const Radius.circular(4));
    canvas.drawRRect(r, Paint()..color = p.surface);
    canvas.drawRRect(
      r,
      Paint()
        ..color = p.line
        ..style = PaintingStyle.stroke,
    );
    final c = rect.center, side = math.min(size.width, size.height);
    canvas.drawCircle(c, side * 0.46, Paint()..color = p.ink);
    canvas.drawCircle(c, side * 0.22, Paint()..color = p.pink);
    canvas.drawCircle(c, side * 0.09, Paint()..color = p.paper);
  }

  @override
  bool shouldRepaint(_RecordPainter old) => old.p != p;
}

/// The cover; else the artist's photo, round so it isn't mistaken for the cover; else the record.
class Cover extends StatelessWidget {
  const Cover({super.key, required this.size, this.coverUrl, this.photoUrl, this.semanticLabel, this.radius = 4});

  final double size, radius;
  final String? coverUrl, photoUrl, semanticLabel;

  @override
  Widget build(BuildContext context) {
    final url = coverUrl ?? photoUrl;
    if (url == null) return RecordPlaceholder(size: size);
    final round = coverUrl == null;
    final image = Image.network(
      url,
      width: size,
      height: size,
      fit: BoxFit.cover,
      semanticLabel: semanticLabel,
      excludeFromSemantics: semanticLabel == null,
      errorBuilder: (context, error, stack) => RecordPlaceholder(size: size),
    );
    return SizedBox.square(
      dimension: size,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: context.palette.line,
          shape: round ? BoxShape.circle : BoxShape.rectangle,
          borderRadius: round ? null : BorderRadius.circular(radius),
        ),
        child: round ? ClipOval(child: image) : ClipRRect(borderRadius: BorderRadius.circular(radius), child: image),
      ),
    );
  }
}

/// A full-width rule in ink, the poster's main divider.
class InkRule extends StatelessWidget {
  const InkRule({super.key, this.thickness = 3});
  final double thickness;

  @override
  Widget build(BuildContext context) => Container(height: thickness, color: context.palette.ink);
}
