"""Cloud Functions for Weekly Album Tracker.

`import_releases` runs every morning and imports the current Sun–Sat week (America/New_York), so
listings added to Wikipedia during the week, and Friday's covers on Deezer, show up the same day.
Scheduled functions need the Blaze plan.

Configuration:
- DATA_CONTACT (functions/.env): an email or site, sent to Wikipedia and Deezer as their API policies ask.
- ARTIST_TAG (`firebase functions:secrets:set ARTIST_TAG`): a Last.fm API key, used to fill in genres
  that Wikipedia and Deezer don't have.
"""

import firebase_admin
from firebase_functions import scheduler_fn
from firebase_functions.options import MemoryOption
from firebase_functions.params import SecretParam, StringParam

from importer import sources, week
from importer.store import FirestoreStore

DATA_CONTACT = StringParam("DATA_CONTACT", description="Email or site sent to Wikipedia and Deezer")
ARTIST_TAG = SecretParam("ARTIST_TAG")

firebase_admin.initialize_app()


@scheduler_fn.on_schedule(schedule="0 6 * * *", timezone="America/New_York", secrets=[ARTIST_TAG],
                          timeout_sec=1800, memory=MemoryOption.MB_512)
def import_releases(event: scheduler_fn.ScheduledEvent) -> None:
    settings = sources.Settings(contact=DATA_CONTACT.value, lastfm_api_key=ARTIST_TAG.value or None)
    days = week.week_of(week.today())
    saved, matched = sources.import_week(days, FirestoreStore(), sources.http_fetcher(settings), settings)
    print(f"Imported {saved} releases for the week of {days[0]}; {matched} matched on Deezer.")
