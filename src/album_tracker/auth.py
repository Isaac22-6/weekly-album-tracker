"""Sign up, sign in and sign out (backlog US1 / PRD US2, decision 0002)."""

import functools
import re
import secrets
import sqlite3

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template, request,
                   session, url_for)
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from . import mail
from .db import get_db

bp = Blueprint("auth", __name__)

EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

INVALID_EMAIL = "Enter an email address like name@example.com."
WEAK_PASSWORD = "Choose a stronger password. Use at least 8 characters, with a number and a special character such as ! or #."
EMAIL_TAKEN = "An account with this email already exists."
NO_MATCH = "That email and password don't match an account. Check them and try again."
PASSWORD_RESET = "Password updated. Sign in with your new password."
SIGN_IN_TO_SAVE = "Sign in to save projects to your lists."


def normalize_email(raw: str) -> str:
    return raw.strip().lower()


def is_strong(password: str) -> bool:
    """At least 8 characters, with a digit and a special character (backlog US1).

    A special character is anything that isn't a letter, a digit or a space. Same rule as
    checkNewPassword in the Flutter app's auth_messages.dart.
    """
    return (len(password) >= 8
            and re.search(r"\d", password) is not None
            and re.search(r"[^A-Za-z0-9\s]", password) is not None)


def csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.signin"))
        return view(**kwargs)

    wrapped.needs_sign_in = True
    return wrapped


def init_app(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf_and_load_user():
        user_id = session.get("user_id")
        g.user = None if user_id is None else get_db().execute(
            "SELECT id, email FROM user WHERE id = ?", (user_id,)).fetchone()
        if request.method == "POST":
            # A signed-out save goes to sign in rather than "form expired" (backlog US4 AC 4).
            view = current_app.view_functions.get(request.endpoint)
            if g.user is None and getattr(view, "needs_sign_in", False):
                flash(SIGN_IN_TO_SAVE)
                return redirect(url_for("auth.signin"))
            sent = request.form.get("csrf_token", "").encode()
            expected = session.get("csrf_token", "").encode()
            if not expected or not secrets.compare_digest(sent, expected):
                abort(400)

    @app.errorhandler(400)
    def expired_form(error):
        return render_template("error.html"), 400


def start_session(user_id: int):
    session.clear()
    session["user_id"] = user_id


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if g.user:
        return redirect(url_for("views.releases"))
    if request.method == "GET":
        return render_template("signup.html")

    email = normalize_email(request.form.get("email", ""))
    password = request.form.get("password", "")
    if not EMAIL.fullmatch(email):
        error = INVALID_EMAIL
    elif not is_strong(password):
        error = WEAK_PASSWORD
    else:
        db = get_db()
        try:
            with db:
                user_id = db.execute(
                    "INSERT INTO user (email, password_hash) VALUES (?, ?)",
                    (email, generate_password_hash(password))).lastrowid
        except sqlite3.IntegrityError:
            error = EMAIL_TAKEN
        else:
            start_session(user_id)
            return redirect(url_for("views.releases"))
    return render_template("signup.html", error=error, email=email), 400


@bp.route("/signin", methods=["GET", "POST"])
def signin():
    if g.user:
        return redirect(url_for("views.releases"))
    if request.method == "GET":
        return render_template("signin.html")

    email = normalize_email(request.form.get("email", ""))
    user = get_db().execute(
        "SELECT id, password_hash FROM user WHERE email = ?", (email,)).fetchone()
    if user is None or not check_password_hash(user["password_hash"], request.form.get("password", "")):
        return render_template("signin.html", error=NO_MATCH, email=email), 401
    start_session(user["id"])
    return redirect(url_for("views.releases"))


@bp.post("/signout")
def signout():
    session.clear()
    return redirect(url_for("auth.signin"))


# Password reset (backlog US1 AC 6–10, decision 0003).

def _reset_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.secret_key, salt="password-reset")


def _hash_tag(password_hash: str) -> str:
    """Part of the current hash, so a link stops working once the password changes."""
    return password_hash[-16:]


def make_reset_token(user) -> str:
    return _reset_serializer().dumps({"id": user["id"], "tag": _hash_tag(user["password_hash"])})


def user_for_reset_token(token: str):
    """The user a reset link belongs to, or None if it's tampered, expired or already used."""
    try:
        data = _reset_serializer().loads(token, max_age=current_app.config["PASSWORD_RESET_MAX_AGE"])
    except BadSignature:  # also covers SignatureExpired
        return None
    user = get_db().execute(
        "SELECT id, email, password_hash FROM user WHERE id = ?", (data.get("id"),)).fetchone()
    if user is None or _hash_tag(user["password_hash"]) != data.get("tag"):
        return None
    return user


@bp.route("/forgot", methods=["GET", "POST"])
def forgot_password():
    if request.method == "GET":
        return render_template("forgot.html")

    email = normalize_email(request.form.get("email", ""))
    if not EMAIL.fullmatch(email):
        return render_template("forgot.html", error=INVALID_EMAIL, email=email), 400

    user = get_db().execute(
        "SELECT id, email, password_hash FROM user WHERE email = ?", (email,)).fetchone()
    if user is not None:
        link = url_for("auth.reset_password", token=make_reset_token(user), _external=True)
        mail.send(email, "Reset your Weekly Album Tracker password", render_template("reset_email.txt", link=link))
    # Same page either way, so the form doesn't reveal which emails have accounts.
    return render_template("forgot_sent.html", email=email)


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = user_for_reset_token(token)
    if user is None:
        return render_template("reset_invalid.html"), 400
    if request.method == "GET":
        return render_template("reset.html", token=token)

    password = request.form.get("password", "")
    if not is_strong(password):
        return render_template("reset.html", token=token, error=WEAK_PASSWORD), 400
    db = get_db()
    with db:
        db.execute("UPDATE user SET password_hash = ? WHERE id = ?",
                   (generate_password_hash(password), user["id"]))
    session.clear()
    flash(PASSWORD_RESET)
    return redirect(url_for("auth.signin"))
