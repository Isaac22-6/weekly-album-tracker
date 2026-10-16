from collections import Counter

from flask import Blueprint, g, redirect, render_template, url_for

from . import week
from .auth import login_required
from .db import get_db
from .releases import this_week

bp = Blueprint("views", __name__)


@bp.route("/")
@login_required
def home():
    return redirect(url_for("views.releases"))


@bp.route("/releases")
@login_required
def releases():
    projects = this_week()
    return render_template(
        "releases.html",
        projects=projects,
        per_day=Counter(p.release_date for p in projects),
        genre_count=len({g.casefold() for p in projects for g in p.genres}),
        upcoming=sum(p.release_date > week.today() for p in projects),
    )


@bp.route("/lists")
@login_required
def lists():
    rows = get_db().execute(
        "SELECT name FROM list WHERE user_id = ? ORDER BY name COLLATE NOCASE",
        (g.user["id"],)).fetchall()
    return render_template("lists.html", lists=rows)
