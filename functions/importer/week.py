"""The Sun–Sat release week in America/New_York (PRD §5). Ported to Dart as app/lib/week.dart."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("America/New_York")


def week_of(day: date) -> list[date]:
    """The seven days, Sunday first, of the week holding `day`."""
    sunday = day - timedelta(days=(day.weekday() + 1) % 7)
    return [sunday + timedelta(days=i) for i in range(7)]


def today() -> date:
    return datetime.now(TIMEZONE).date()
