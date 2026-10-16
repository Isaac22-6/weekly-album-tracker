"""The Sun–Sat release week, in one time zone (PRD §5)."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import current_app

FRIDAY = 4  # date.weekday(); most albums come out on a Friday


def week_of(day: date) -> list[date]:
    """The seven days, Sunday first, of the week holding `day`."""
    sunday = day - timedelta(days=(day.weekday() + 1) % 7)
    return [sunday + timedelta(days=i) for i in range(7)]


def today() -> date:
    return datetime.now(ZoneInfo(current_app.config["WEEK_TIMEZONE"])).date()


def range_parts(days: list[date]) -> tuple[str, str]:
    """('Sep 27', '– Oct 3'), or ('Oct 4', '– 10') within one month."""
    first, last = days[0], days[-1]
    end = str(last.day) if first.month == last.month else f"{last:%b} {last.day}"
    return f"{first:%b} {first.day}", f"– {end}"


def init_app(app):
    @app.context_processor
    def inject_week():
        now = today()
        return {"week_days": week_of(now), "today": now, "FRIDAY": FRIDAY}

    app.jinja_env.filters["week_range"] = range_parts
