# 0002 · Tech stack and sign-in rules

**Status.** Accepted for the Flask prototype, 2026-10-01. The stack is superseded for the product by 0006, and the password rule by 0007 · **Story.** US1 in the backlog (US2 in the PRD): sign up and sign in.

## Decision

- **Stack.** Python 3.11+, Flask 3 with server-rendered Jinja templates, SQLite for storage, pytest for tests. It's one process and one database file, with nothing to host or run separately, which is enough for the MVP slice.
- **Passwords.** Stored only as salted hashes (Werkzeug's `generate_password_hash`, scrypt). Never logged or stored as plain text.
- **Password rules.** At least 8 characters, with at least one letter and one number. This resolves the PRD §8 open question for US2 AC 1.
- **Emails.** Trimmed and lowercased before they're stored or looked up, so `Me@Example.com` and `me@example.com` are the same account.
- **Wrong sign-in.** A wrong password and an unknown email get the same message, so the form doesn't reveal which emails are registered.
- **Sessions.** Flask's signed session cookie (HttpOnly, SameSite=Lax). Every POST form carries a CSRF token.
- **Week time zone.** `America/New_York` by default (`WEEK_TIMEZONE` in `create_app`). This is still an open question in PRD §8. Changing it is a one-line config change.

## Consequences

- Moving to a hosted database later means replacing `db.py`. The schema in `schema.sql` is plain SQL.
- The secret key comes from `SECRET_KEY` in the environment, or is generated once into `instance/secret_key`. Set it explicitly in any deployed environment.
