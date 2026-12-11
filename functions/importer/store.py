"""Where imported releases and artist profiles are written.

`FirestoreStore` writes the documents the app reads (docs/03-architecture.md):
- releases/{id}: title, artist, artistId, type, releaseDate and weekStart ("YYYY-MM-DD"), genres,
  coverUrl, linkUrl, artistPhotoUrl, source, and for a collaboration credits: [{name, artistId}], one
  per artist. Artist name and genres are copied in, so no joins.
- artists/{id}: name, photoUrl, description, descriptionUrl, deezerId, profileCheckedAt, discography.

`MemoryStore` keeps the same documents in a dict, for tests.
"""

from datetime import date, datetime, timezone

from .models import PastRelease, artist_id, release_id
from .week import week_of


def release_doc(title: str, artist: str, type: str, release_date: date, genres: list[str], *,
                cover_url=None, link_url=None, artist_photo_url=None, credits=None, source="wikipedia") -> dict:
    """The fields to write. A cover, link or photo that's None is left out, so one saved earlier is kept."""
    doc = {
        "title": title, "artist": artist, "artistId": artist_id(artist), "type": type,
        "releaseDate": release_date.isoformat(), "weekStart": week_of(release_date)[0].isoformat(),
        "genres": genres, "source": source,
    }
    for field, value in [("coverUrl", cover_url), ("linkUrl", link_url), ("artistPhotoUrl", artist_photo_url)]:
        if value:
            doc[field] = value
    if credits:
        doc["credits"] = [{"name": name, "artistId": artist_id(name)} for name in credits]
    return doc


def artist_doc(name, description=None, description_url=None, past=(), deezer_id=None, photo_url=None) -> dict:
    doc = {"name": name, "profileCheckedAt": datetime.now(timezone.utc)}
    for field, value in [("description", description), ("descriptionUrl", description_url),
                         ("deezerId", deezer_id), ("photoUrl", photo_url)]:
        if value:
            doc[field] = value
    if past:
        doc["discography"] = [{"title": p.title, "type": p.type, "releaseDate": p.release_date.isoformat(),
                               "coverUrl": p.cover_url} for p in past]
    return doc


class MemoryStore:
    def __init__(self):
        self.releases: dict[str, dict] = {}
        self.artists: dict[str, dict] = {}

    def save_release(self, title, artist, type, release_date, genres, **extra) -> str:
        key = release_id(artist, title)
        self.releases.setdefault(key, {}).update(release_doc(title, artist, type, release_date, genres, **extra))
        self.artists.setdefault(artist_id(artist), {"name": artist})
        if extra.get("artist_photo_url"):
            self.artists[artist_id(artist)]["photoUrl"] = extra["artist_photo_url"]
        return key

    def needs_profile(self, artist: str) -> bool:
        return "profileCheckedAt" not in self.artists.get(artist_id(artist), {})

    def save_artist_profile(self, artist, description=None, description_url=None,
                            past: list[PastRelease] = (), deezer_id=None) -> None:
        self.artists.setdefault(artist_id(artist), {}).update(
            artist_doc(artist, description, description_url, past, deezer_id))


class FirestoreStore:
    """Writes with the Admin SDK, which the security rules don't apply to."""

    def __init__(self, client=None):
        if client is None:
            from firebase_admin import firestore
            client = firestore.client()
        self.db = client

    def save_release(self, title, artist, type, release_date, genres, **extra) -> str:
        key = release_id(artist, title)
        self.db.collection("releases").document(key).set(
            release_doc(title, artist, type, release_date, genres, **extra), merge=True)
        artist_fields = {"name": artist}
        if extra.get("artist_photo_url"):
            artist_fields["photoUrl"] = extra["artist_photo_url"]
        self.db.collection("artists").document(artist_id(artist)).set(artist_fields, merge=True)
        return key

    def needs_profile(self, artist: str) -> bool:
        snapshot = self.db.collection("artists").document(artist_id(artist)).get()
        return (snapshot.to_dict() or {}).get("profileCheckedAt") is None

    def save_artist_profile(self, artist, description=None, description_url=None,
                            past: list[PastRelease] = (), deezer_id=None) -> None:
        self.db.collection("artists").document(artist_id(artist)).set(
            artist_doc(artist, description, description_url, past, deezer_id), merge=True)
