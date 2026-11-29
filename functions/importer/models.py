"""Small shared types and the document ids the app links to."""

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from datetime import date

TYPES = {"album", "ep", "mixtape"}


@dataclass
class PastRelease:
    title: str
    type: str
    release_date: date
    cover_url: str | None = None


def _slug(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")[:60]


def _key(*parts: str) -> str:
    return "\x00".join(" ".join(p.split()).casefold() for p in parts)


def doc_id(*parts: str) -> str:
    """A readable, stable id like 'mira-sol--neon-prayer-3fa2c1'. The same names always give the same id,
    ignoring case and extra spaces, so importing twice updates a release instead of adding it again."""
    readable = "--".join(filter(None, (_slug(p) for p in parts))) or "x"
    return f"{readable[:100]}-{hashlib.sha1(_key(*parts).encode()).hexdigest()[:6]}"


def release_id(artist: str, title: str) -> str:
    return doc_id(artist, title)


def artist_id(name: str) -> str:
    return doc_id(name)
