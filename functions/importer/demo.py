"""Made-up releases placed around the current week, for demos and the emulator. Copied from the prototype."""

from datetime import date, timedelta

from .models import PastRelease
from .week import week_of

# (day offset from Sunday, title, artist, type, genres)
DEMO = [
    (-2, "Last Week's Leftovers", "The Back Catalogue", "album", ["Indie"]),
    (0, "Sunday Static", "Hollow Pines", "ep", ["Indie", "Rock"]),
    (2, "Neon Prayer", "Mira Sol", "album", ["Pop"]),
    (3, "Northbound Lines", "Cass Ferreira", "mixtape", ["Hip-hop"]),
    (5, "Glass Harbor", "The Low Tides", "album", ["Rock"]),
    (5, "Paper Satellites", "Mira Sol", "ep", ["Pop"]),
    (5, "Velvet Hours", "Junie Adair", "album", ["R&B", "Soul"]),
    (5, "Second Skin", "Odessa Rae", "album", ["Pop"]),
    (5, "Dust & Dial Tone", "Wren Calloway", "album", ["Country"]),
    (5, "Blue Room Sessions", "Theo Marsh Trio", "album", ["Jazz"]),
    (5, "Fuego Lento", "Las Brasas", "ep", ["Latin"]),
    (5, "Low Orbit", "Kairo Vance", "album", ["Electronic"]),
    (5, "Ashes Forward", "Iron Meridian", "album", ["Metal"]),
    (6, "Lagos After Dark", "Tobi Adeyemi", "ep", ["Afrobeats"]),
    (6, "Paper Planets", "Odessa Rae", "ep", ["Pop", "Electronic"]),
    (6, "Concrete Garden", "Block Theory", "album", ["Hip-hop"]),
    (8, "Next Week Already", "Early Birds", "album", ["Pop"]),
]

# (description, [(years ago, title, type)]). Block Theory is left out on purpose,
# to show the no-description and debut fallbacks.
DEMO_ARTISTS = {
    "The Low Tides": (
        "The Low Tides are a four-piece rock band from Portland, Maine, known for slow-building, "
        "reverb-heavy songs about the sea and small towns. They formed in 2014 and record live to tape.",
        [(2, "Saltwater Hymns", "album"), (5, "Undertow", "album"), (7, "Breakwater", "ep")]),
    "Mira Sol": (
        "Mira Sol is a pop singer and songwriter from Miami whose bright, bilingual hooks first spread "
        "through short videos. She writes and co-produces all of her own songs.",
        [(1, "Golden Hour Club", "album"), (3, "First Light", "ep")]),
    "Odessa Rae": (
        "Odessa Rae is a synth-pop artist from Toronto. Her songs pair glossy 1980s production with "
        "candid, conversational lyrics.",
        [(2, "Mirror Talk", "album")]),
}


def seed_demo(store, today: date) -> int:
    """Save the demo releases and profiles. Returns how many releases were saved."""
    sunday = week_of(today)[0]
    for offset, title, artist, type, genres in DEMO:
        store.save_release(title, artist, type, sunday + timedelta(days=offset), genres, source="demo")
    for artist, (description, past) in DEMO_ARTISTS.items():
        store.save_artist_profile(artist, description, past=[
            PastRelease(title, type, sunday.replace(year=sunday.year - years_ago, day=min(sunday.day, 28)))
            for years_ago, title, type in past])
    return len(DEMO)
