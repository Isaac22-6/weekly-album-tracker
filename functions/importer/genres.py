"""One shared set of broad genres, so filters work the same whatever the source (decision 0005).

Wikipedia lists specific genres ("Indie rock", "Melodic death metal") and Deezer has its own
("Rap/Hip Hop", "Electro"). Both are mapped onto the broad genres below.
"""

import re

# (broad genre, words that put a source genre in it). Checked in order; a genre can match several.
BROAD_GENRES = [
    ("Hip-hop", ["hip hop", "hip-hop", "rap", "trap", "drill", "grime"]),
    ("R&B", ["r&b", "rhythm and blues", "soul", "funk", "neo soul"]),
    ("K-pop", ["k-pop", "kpop", "j-pop", "asian"]),
    ("Pop", ["pop"]),
    ("Metal", ["metal", "metalcore", "deathcore", "doom", "djent", "grindcore"]),
    ("Rock", ["rock", "punk", "grunge", "emo", "shoegaze", "hardcore", "garage"]),
    ("Alternative", ["alternative", "indie"]),
    ("Electronic", ["electronic", "electro", "house", "techno", "edm", "dance", "ambient",
                    "trance", "dubstep", "drum and bass", "synth", "hyperpop"]),
    ("Country", ["country", "americana", "bluegrass"]),
    ("Folk", ["folk", "singer-songwriter", "acoustic"]),
    ("Jazz", ["jazz", "swing", "bebop"]),
    ("Blues", ["blues"]),
    ("Latin", ["latin", "reggaeton", "regional mexican", "salsa", "bachata", "cumbia", "corrido",
               "música mexicana", "sertanejo", "funk carioca", "brazilian"]),
    ("Afrobeats", ["afrobeat", "afrobeats", "amapiano", "afropop", "african", "highlife"]),
    ("Reggae", ["reggae", "dancehall", "ska", "dub"]),
    ("Classical", ["classical", "opera", "orchestral", "contemporary classical", "choral"]),
    ("Gospel", ["gospel", "christian", "worship"]),
    ("Soundtrack", ["soundtrack", "film", "score", "musical", "games"]),
]


def _matches(word: str, text: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", text) is not None


def broad_genres(source_genres: list[str]) -> list[str]:
    """The broad genres a list of source genres belongs to, in a stable order.

    A genre that matches nothing is kept as written, so no information is thrown away.
    """
    found, unmatched = [], []
    for raw in source_genres:
        text = raw.strip().lower()
        if not text:
            continue
        hits = [name for name, words in BROAD_GENRES if any(_matches(w, text) for w in words)]
        if "K-pop" in hits and "Pop" in hits:  # K-pop is its own shelf
            hits.remove("Pop")
        if hits:
            found.extend(hits)
        else:
            unmatched.append(raw.strip())

    order = [name for name, _ in BROAD_GENRES]
    result = sorted(set(found), key=order.index)
    for genre in unmatched:
        if genre.casefold() not in {g.casefold() for g in result}:
            result.append(genre)
    return result
