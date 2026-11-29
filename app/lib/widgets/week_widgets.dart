// The Sun–Sat week: the one loud thing. Friday is release day; today wears the pink sticker.

import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme.dart';
import '../week.dart';

/// "Nov 8 / – 14", huge and wide, on two lines; [compact] puts it on one, smaller, above the week's list.
class WeekRange extends StatelessWidget {
  const WeekRange(this.days, {super.key, this.compact = false});

  final List<DateTime> days;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final (start, end) = rangeParts(days);
    final width = MediaQuery.sizeOf(context).width;
    final size = compact ? (width * 0.055).clamp(36.0, 68.0) : (width * 0.084).clamp(48.0, 108.0);
    final style = display(
      size,
      stretch: 135,
      weight: 820,
      height: 0.92,
      letterSpacing: -0.025,
      color: context.palette.ink,
    );
    return Semantics(
      header: true,
      label: 'New releases for the week of $start $end',
      excludeSemantics: true,
      child: Padding(
        padding: EdgeInsets.only(bottom: (MediaQuery.sizeOf(context).width * 0.03).clamp(24.0, 40.0)),
        child: Text.rich(
          TextSpan(
            text: compact ? '$start ' : '$start\n',
            children: [TextSpan(text: end.replaceAll(' ', ' '))],
          ),
          style: style,
        ),
      ),
    );
  }
}

/// Seven columns under a thick rule. [counts] adds "2 out" / "1 due" under each day.
class WeekStrip extends StatelessWidget {
  const WeekStrip({super.key, required this.days, required this.today, this.counts});

  final List<DateTime> days;
  final DateTime today;
  final Map<DateTime, int>? counts;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final narrow = MediaQuery.sizeOf(context).width < 34 * rem;
    return Semantics(
      label: 'Days this week',
      container: true,
      child: Container(
        decoration: BoxDecoration(
          border: Border(top: BorderSide(color: p.ink, width: 3)),
        ),
        child: IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (var i = 0; i < days.length; i++)
                Expanded(
                  child: _Day(
                    day: days[i],
                    isToday: sameDay(days[i], today),
                    isPast: !days[i].isAfter(today),
                    count: counts?[days[i]] ?? 0,
                    first: i == 0,
                    afterReleaseDay: i > 0 && isFriday(days[i - 1]),
                    narrow: narrow,
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Day extends StatelessWidget {
  const _Day({
    required this.day,
    required this.isToday,
    required this.isPast,
    required this.count,
    required this.first,
    required this.afterReleaseDay,
    required this.narrow,
  });

  final DateTime day;
  final bool isToday, isPast, first, afterReleaseDay, narrow;
  final int count;

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final releaseDay = isFriday(day);
    final fg = releaseDay ? p.onBlue : p.ink;
    final soft = releaseDay ? p.onBlue : p.inkSoft;
    final note = isToday && releaseDay
        ? 'Release day, today'
        : releaseDay
        ? 'Release day'
        : isToday
        ? 'Today'
        : null;
    final width = MediaQuery.sizeOf(context).width;
    final numSize = (width * 0.036).clamp(26.0, 42.0);
    final align = narrow ? CrossAxisAlignment.center : CrossAxisAlignment.start;
    final countText = count > 0 ? '$count ${isPast ? 'out' : 'due'}' : null;

    return Semantics(
      label: [weekdayName(day), '${monthName(day)} ${day.day}', ?countText, ?note].join(', '),
      excludeSemantics: true,
      child: Container(
        constraints: BoxConstraints(minHeight: narrow ? 108 : 144),
        padding: narrow ? const EdgeInsets.fromLTRB(3, 8, 3, 10) : const EdgeInsets.fromLTRB(10, 11, 10, 14),
        decoration: BoxDecoration(
          color: releaseDay ? p.blue : null,
          border: first
              ? null
              : Border(left: BorderSide(color: releaseDay || afterReleaseDay ? p.blue : p.line, width: 1)),
        ),
        child: Column(
          crossAxisAlignment: align,
          children: [
            Text(weekdayShort(day), style: body(narrow ? 13 : 15, color: soft, height: 1.3)),
            SizedBox(height: narrow ? 10 : 15),
            isToday
                ? _Sticker(
                    size: numSize,
                    child: Text('${day.day}', style: display(numSize, weight: 720, color: p.onPink)),
                  )
                : Text('${day.day}', style: display(numSize, weight: 720, color: fg)),
            if (countText != null)
              Padding(
                padding: const EdgeInsets.only(top: 9),
                child: Text(
                  countText,
                  style: body(narrow ? 11 : 13, color: soft, height: 1.2),
                  textAlign: TextAlign.center,
                ),
              ),
            const Spacer(),
            if (note != null)
              Padding(
                padding: const EdgeInsets.only(top: 12),
                child: Text(
                  note,
                  textAlign: narrow ? TextAlign.center : TextAlign.start,
                  style: body(narrow ? 11 : 13, weight: 650, height: 1.2, color: fg),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Today's sticker, stamped on once when the page opens (not when motion is reduced).
class _Sticker extends StatefulWidget {
  const _Sticker({required this.size, required this.child});

  final double size;
  final Widget child;

  @override
  State<_Sticker> createState() => _StickerState();
}

class _StickerState extends State<_Sticker> with SingleTickerProviderStateMixin {
  late final AnimationController _stamp = AnimationController(vsync: this, duration: const Duration(milliseconds: 520));
  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) return;
    _started = true;
    if (MediaQuery.disableAnimationsOf(context)) {
      _stamp.value = 1;
    } else {
      Future.delayed(const Duration(milliseconds: 200), () {
        if (mounted) _stamp.forward();
      });
    }
  }

  @override
  void dispose() {
    _stamp.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final p = context.palette;
    final curve = CurvedAnimation(parent: _stamp, curve: const Cubic(0.2, 1.4, 0.4, 1));
    final disc = widget.size * 1.6;
    return Stack(
      clipBehavior: Clip.none,
      alignment: Alignment.center,
      children: [
        AnimatedBuilder(
          animation: curve,
          builder: (context, _) {
            final t = curve.value;
            return Opacity(
              opacity: _stamp.value,
              child: Transform.rotate(
                angle: (-30 + 22 * t) * math.pi / 180,
                child: Transform.scale(
                  scale: 1.8 - 0.8 * t,
                  child: Container(
                    width: disc,
                    height: disc,
                    decoration: BoxDecoration(color: p.pink, shape: BoxShape.circle),
                  ),
                ),
              ),
            );
          },
        ),
        widget.child,
      ],
    );
  }
}
