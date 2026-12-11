# 0004 · Release data before a provider is chosen

**Status.** Accepted, 2026-10-01. The release source is superseded by 0005; the CSV import and demo data are kept · **Story.** US2 in the backlog (US1 in the PRD): this week's releases across all genres.

## Decision

- **Store releases locally.** Projects, artists and genres live in SQLite (`project`, `artist`, `genre`, `project_genre`), matching PRD §7. The New Releases screen only reads these tables, so it doesn't depend on any provider.
- **Load them from a CSV for now.** `flask --app album_tracker load-releases releases.csv` reads the columns `title, artist, type, release_date, genres`:
  - `type` is album, EP or mixtape.
  - `release_date` is `YYYY-MM-DD`.
  - Several genres are separated with semicolons.
  - A project the same artist already has with the same title is updated, not duplicated.
  - Bad rows are skipped, and the command reports their row number and the problem.
- **Demo data is labelled as made up.** `flask --app album_tracker seed-demo` adds 15 fictional projects placed around the current week. One is from last week and one from next week, to show the week boundary.
- **The week.** A project is "this week" when its release date falls from Sunday to Saturday of today's week in `WEEK_TIMEZONE` (decision 0002). Release dates are stored as dates, without a time.
- **Order.** By release date, then title. Sorting by anticipation comes with US7.

## Consequences

- PRD §8's provider question is still open. When it's answered, the provider's import writes through `save_release`, and the screen doesn't change.
- A project with no genres shows "Genre not listed" instead of breaking the row (PRD §5).
