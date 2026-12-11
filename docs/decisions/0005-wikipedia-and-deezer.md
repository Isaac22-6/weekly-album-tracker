# 0005 · Release data from Wikipedia, filled in from Deezer

**Status.** Accepted, 2026-10-02. Carried into the product's import (`functions/importer/`, decision 0006) · **Story.** US2 in the backlog (US1 in the PRD). Resolves the provider question in PRD §8 for release dates and genres. Builds on decision 0004.

## Options considered (checked live on 2026-10-01)

| Provider | Why not the main source |
|---|---|
| Spotify Web API | `GET /browse/new-releases` was removed in February 2026. New apps need a Premium account, are limited to 5 users, and no longer get popularity or followers. |
| Deezer `editorial/0/releases` | Returns no results. |
| MusicBrainz | Searching for a release date also matches releases dated only by year, and few results have genre tags. |
| Apple Music API | $99/year, and there's no "released this week" query. |

## Decision

- **Wikipedia's "List of <year> albums" is the release list.** It's free, needs no key, and lists notable releases by exact date, which is a reasonable first answer to "most anticipated". `flask --app album_tracker import-releases` reads the month sections the current Sun–Sat week falls in, through the MediaWiki API. `--week-of 2026-10-09` picks another week.
- **Deezer fills in the rest.** The importer searches Deezer for each listing, by artist and album:
  - On a match, it takes the type (album or EP), genre, cover and link.
  - Wikipedia rarely fills in its Genre column (12 of 215 September rows). When Deezer doesn't list the album yet, which is common before release day, the genre comes from the artist's other albums on Deezer.
  - Until an album's cover is out, the page shows **the artist's photo** from Deezer, as a circle so it isn't mistaken for the cover. It comes from the matched album, or else from the artist's other albums. Deezer's blank "no photo" image is ignored. For the week of Oct 4 this cut placeholders from 28 of 46 releases to 5.
  - If Deezer is unreachable, the listing is still saved. If Wikipedia is unreachable, the import stops and nothing changes.
- **One shared set of broad genres.** Both sources' genres are mapped onto broad genres in `genres.py`: Pop, Hip-hop, R&B, Rock, Alternative, Metal, Electronic, Country, Latin and so on. That way US3 filters on one vocabulary. A genre that matches nothing is kept as written.
- **Attribution.** Wikipedia content is CC BY-SA 4.0. The New Releases page credits the list and Deezer whenever it shows imported releases.
- **Being a polite API client.** Requests send a User-Agent with a contact, set through the `DATA_CONTACT` environment variable as Wikimedia's policy asks. Deezer requests are spaced out to stay well under its limit of 50 per 5 seconds.

## Consequences

- **Coverage is mostly notable, English-language releases.** On 2026-10-01 the week of Sep 27 had 47 releases. 21 were found on Deezer, and only 10 had covers before release day. Run the import again after Friday to pick up covers.
- **Imports are manual for now.** A scheduled weekly import can come with US5, which needs a scheduled job anyway.
- **US7 has no data source.** None of these providers publish monthly listeners or pre-saves, so sorting by them is still unresolved (PRD §8).
- **`load-releases` and `seed-demo` still exist** for CSV data and demos (decision 0004).
