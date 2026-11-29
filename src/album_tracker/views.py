import re
from collections import Counter

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from . import lists as saved_lists
from . import week
from .auth import login_required
from .db import get_db
from .genres import BROAD_GENRES
from .releases import artist_by_id, discography, release_by_id, this_week

bp = Blueprint("views", __name__)


@bp.route("/")
@login_required
def home():
    return redirect(url_for("views.releases"))


@bp.route("/releases")
@login_required
def releases():
    """This week's releases (US2), narrowed to one genre with ?genre= (US3)."""
    everything = this_week()
    week_genres = _genre_counts(everything)
    chosen = _chosen_genre(request.args.get("genre", ""), week_genres)
    projects = everything if chosen is None else [
        p for p in everything if chosen.casefold() in {g.casefold() for g in p.genres}]
    known = {name.casefold() for name in week_genres}
    return render_template(
        "releases.html",
        projects=projects,
        week_total=len(everything),
        week_genres=week_genres,
        chosen=chosen,
        quiet_genres=[name for name, _ in BROAD_GENRES if name.casefold() not in known],
        per_day=Counter(p.release_date for p in projects),
        genre_count=len(week_genres),
        upcoming=sum(p.release_date > week.today() for p in projects),
    )


def _genre_counts(projects):
    """{genre: number of projects} for this week's genres, in alphabetical order."""
    counts, names = Counter(), {}
    for project in projects:
        for genre in {g.casefold(): g for g in project.genres}.values():
            names.setdefault(genre.casefold(), genre)
            counts[genre.casefold()] += 1
    return {names[key]: counts[key] for key in sorted(names)}


def _chosen_genre(asked, week_genres):
    """The genre named in the address, spelled the way the page spells it, or None for all genres."""
    asked = " ".join(asked.split())[:60]
    if not asked:
        return None
    for name in [*week_genres, *(name for name, _ in BROAD_GENRES)]:
        if name.casefold() == asked.casefold():
            return name
    return asked


@bp.route("/projects/<int:project_id>")
@login_required
def project(project_id):
    return _project_page(project_id)


def _project_page(project_id, error=None, chosen=None, new_name="", status=200):
    release = release_by_id(project_id)
    if release is None:
        abort(404)
    user_id = g.user["id"]
    artist = artist_by_id(release.artist_id)
    return render_template(
        "project.html",
        project=release,
        about=_first_sentences(artist["description"]) if artist["description"] else None,
        lists=saved_lists.lists_for(user_id),
        saved_in=saved_lists.lists_holding(user_id, project_id),
        error=error, chosen=chosen, new_name=new_name,
    ), status


def _first_sentences(text, count=2):
    return " ".join(re.split(r"(?<=[.!?])\s+", text.strip())[:count])


@bp.route("/artists/<int:artist_id>")
@login_required
def artist(artist_id):
    """An artist's description and earlier releases (backlog US6)."""
    found = artist_by_id(artist_id)
    if found is None:
        abort(404)
    return render_template("artist.html", artist=found, past=discography(artist_id))


@bp.post("/projects/<int:project_id>/save")
@login_required
def save(project_id):
    """Save a project to one of the listener's lists, or to a new list they name (backlog US4)."""
    if release_by_id(project_id) is None:
        abort(404)
    user_id = g.user["id"]
    own_lists = {row["id"]: row["name"] for row in saved_lists.lists_for(user_id)}
    chosen = request.form.get("list_id", "")
    new_name, problem = saved_lists.clean_list_name(request.form.get("new_list", ""))

    # With no lists yet, the form only asks for a name. A typed name with nothing picked means a new list.
    if not own_lists or chosen == "new" or (not chosen and new_name):
        if problem:
            return _project_page(project_id, problem, "new", new_name, status=400)
        db = get_db()
        with db:
            list_id, name = saved_lists.find_or_create_list(db, user_id, new_name)
            added = saved_lists.add_to_list(db, list_id, project_id)
    elif chosen.isdigit() and int(chosen) in own_lists:
        list_id, name = int(chosen), own_lists[int(chosen)]
        db = get_db()
        with db:
            added = saved_lists.add_to_list(db, list_id, project_id)
    else:
        return _project_page(project_id, saved_lists.CHOOSE_LIST, status=400)

    flash(f"Saved to “{name}”." if added else saved_lists.ALREADY_SAVED)
    return redirect(url_for("views.project", project_id=project_id))


@bp.route("/lists")
@login_required
def lists():
    return _lists_page()


def _lists_page(renaming=None, error=None, typed="", status=200):
    user_id = g.user["id"]
    return render_template("lists.html", lists=saved_lists.lists_for(user_id),
                           entries=saved_lists.entries_by_list(user_id),
                           renaming=renaming, error=error, typed=typed), status


def _own_list_or_404(list_id):
    found = saved_lists.owned_list(g.user["id"], list_id)
    if found is None:
        abort(404)  # someone else's list looks the same as no list
    return found


@bp.post("/lists/<int:list_id>/rename")
@login_required
def rename_list(list_id):
    _own_list_or_404(list_id)
    name, problem = saved_lists.clean_list_name(request.form.get("name", ""), saved_lists.NAME_THE_LIST)
    db = get_db()
    if not problem and saved_lists.name_taken(db, g.user["id"], name, list_id):
        problem = saved_lists.NAME_TAKEN.format(name)
    if problem:
        return _lists_page(list_id, problem, name, status=400)
    with db:
        saved_lists.rename_list(db, list_id, name)
    flash(f"Renamed to “{name}”.")
    return redirect(url_for("views.lists", _anchor=f"list-{list_id}"))


@bp.post("/lists/<int:list_id>/entries/<int:project_id>/remove")
@login_required
def remove_from_list(list_id, project_id):
    found = _own_list_or_404(list_id)
    release = release_by_id(project_id)
    db = get_db()
    with db:
        removed = saved_lists.remove_entry(db, list_id, project_id)
    if removed and release:
        flash(saved_lists.REMOVED.format(title=release.title, list=found["name"]))
    return redirect(url_for("views.lists", _anchor=f"list-{list_id}"))


@bp.post("/lists/<int:list_id>/delete")
@login_required
def delete_list(list_id):
    found = _own_list_or_404(list_id)
    db = get_db()
    with db:
        saved_lists.delete_list(db, list_id)
    flash(saved_lists.LIST_DELETED.format(found["name"]))
    return redirect(url_for("views.lists"))
