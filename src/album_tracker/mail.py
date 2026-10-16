"""Outgoing email.

No email service is chosen yet (PRD §8), so messages are printed to the terminal running
the app. Tests read them from the outbox. Swapping in a real service only changes `send`.
"""

from flask import current_app


def outbox() -> list[dict]:
    return current_app.extensions.setdefault("outbox", [])


def send(to: str, subject: str, body: str):
    message = {"to": to, "subject": subject, "body": body}
    if current_app.testing:
        outbox().append(message)
        return
    print(f"\n--- Email to {to} ---\nSubject: {subject}\n\n{body}\n--- End of email ---\n", flush=True)
