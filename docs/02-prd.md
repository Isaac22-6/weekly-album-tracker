# Product Requirements Document — `CP-M2`

**Product.** Weekly Album Tracker · **Author.** Isaac Otusanya · **Version.** 1.0, 2026-09-27 · **Status.** Living — revised as the build teaches us things (see change log at the end).


---

## 1 · Problem and user

**The user** — someone who is tired of their regular rotation and wants to find new music without making it a project. They aren't looking for a music-industry dashboard. They want to know what came out this week, pick something outside their usual lane, and save it for later.

**The job.** When I get tired of the music I regularly listen to, I want to find out the newest albums in any genre releasing for the week, so I can add more songs I enjoy to my playlist.

**What they do today.** They listen to whatever their streaming service puts on its home page. That page recommends music like what they played recently, so it narrows their taste instead of widening it. Finding the week's releases across genres means checking several sources by hand (US1).

**The weekly user is the same person on a schedule.** They come back every release week, keep saved lists, and would rather be reminded than remember (US5). The MVP serves them through accounts and saved lists. The digest waits until after the MVP.

## 2 · Goals and success measures

| # | Goal | Measure — observable in the `DD` demo or the live app |
|---|---|---|
| G1 | The week's releases are in one place | The New Releases screen shows every project with a release date in the current Sun–Sat week, across all genres, and nothing from prior weeks. Verified by a test with releases dated on both sides of the week boundary. |
| G2 | Listeners explore outside their usual genre | Filtering by one or more genres shows only projects in those genres, with zero from other genres, and clearing it restores the full list. Verified by test. |
| G3 | A project found is a project kept | A project saved to a named list is still there after the app restarts and after sign-out / sign-in. Saving it to the same list twice does not create a duplicate. |
| G4 | Each listener's data is their own | Two test accounts each see only their own lists.  |
| G5 | It's faster than checking several sources | In the demo, the MVP path (sign in → this week → filter to Pop → save to a new list) should only take a couple of minutes. |

## 3 · Non-goals

| Non-goal | What it protects |
|---|---|
| **First-week sales and streaming numbers** (US9). | Listeners are unlikely to decide what to play based on sales. Protects the semester from a performance-data integration, and its "not yet available" and as-of-date edge cases, that doesn't serve the job. |
| **Comments and replies** (US10). | Comments bring spam and moderation work and pull the product away from discovery. Protects the auth model from needing moderation, reporting or public profiles. |
| **Playing music in the app.** Listening happens in the listener's streaming service. | Protects scope and avoids licensing entirely. The product helps people decide what to play. It is not the player. |

## 4 · Requirements

**The MVP slice — build these, in this order, and nothing else until they all work:**

| Story | Requirement | Why this order |
|---|---|---|
| US2 | Sign up and sign in with email and password, and reset a forgotten password by email (backlog US1 AC 6–10) | The front door of the MVP: every listener signs in before anything else. Saving writes per-user data, and writes need a gate. G4 lives here. |
| US1 | View this week's new releases (Sun–Sat) across all genres, each showing title, artist, release date, genre | This the primary goal. Everything else filters or saves from this list. |
| US3 | Filter this week's releases by any genres the listener picks; clear restores the full list | Filtering comes after the music projects are displayed. |
| US4 | Save a project to a named list; no duplicates; blocked when signed out | This is also dependent on US2 and comes after a project of intrest has been found. |

**Should — after the slice is demonstrable end to end, in this order:** US7 (sort by monthly listeners or pre-saves), US6 (artist description and discography), US5 (recurring digest). US7 comes first because it is the first attempt at answering "most anticipated" (§8). US5 comes last because it needs a scheduled job and a delivery channel.

**Could:** US8 (browse past weeks). Built only if the Shoulds are done and tested.

**Won't:** first-week sales numbers

## 5 · Constraints on how it works

| Constraint | Requirement | Traces to |
|---|---|---|
| **A week is Sun–Sat, in one time zone** | "This week" means Sunday 00:00 through Saturday 23:59 in a single, documented time zone. Every screen and job uses the same boundary. | US1, US5, US8 |
| **Sign in comes first** | The app opens on sign in / sign up. Releases, filters, saving, lists and digest settings are available only after sign-in. If a session has ended, saving is blocked and the listener is sent back to sign in. | US2, US4 AC 4, MVP slice |
| **Private means private** | A signed-in user can read or change only their own lists and settings. Passwords are stored hashed, never plain. | US2 AC 5 |
| **Resetting a password reveals nothing** | A reset request gets the same response whether or not the email has an account. A reset link works once and expires after 1 hour. | US2 AC 6–10 |
| **Empty and error states everywhere** | Every list has a defined empty state, and a filter that matches nothing has its own message instead of an error. Every form has a defined error message. | US1, US3, US6, US8 |
| **Missing data never breaks a screen** | When a release, artist or metric is missing from the data source, the screen shows a fallback message and keeps working. A missing sort value sorts to the bottom. | US6 AC 3, US7 AC 4 |
| **Data survives restarts** | Accounts and saved lists persist across app restarts. | US4 AC 1, G3 |


## 6 · The listener's path through the MVP

1. **Sign in / sign up.** The first screen. Email + password. Wrong password → same page, one message, no session started. Email already registered → "An account with this email already exists." Success → New Releases. Forgot the password → *Forgot your password?* sends a reset link to the email, and the link leads to a form for choosing a new password. Then the listener signs in again with the new one. *(US2)*
2. **New Releases.** It lists this week's projects, and each shows title, artist, release date and genre. Empty week → "No new releases this week yet." *(US1)*
3. **Filter by genre.** Tick one genre (for example, Pop) and the list narrows to that genre. Tick more (Pop and Rock) and it shows projects in any of them. No matches → "No Pop releases this week." A visible *Clear* restores the full list. *(US3)*
4. **Open a project.** Tap an entry to see its detail and a *Save* button. *(US1, US4)*
5. **Choose a list.** No lists yet → prompted to name a new one. Otherwise pick an existing list or create a new one. If the session has ended, the save is blocked and the listener is sent back to step 1. *(US4)*
6. **Saved.** Confirmation shown. Saving the same project to the same list again → "Already in this list," and no duplicate is added. *(US4)*
7. **My Lists.** Each named list and its projects, the same after closing and reopening the app. Empty state before anything is saved. *(US4)*

## 7 · What the product must remember

- **User** — email (unique), password. 
- **Project** — title, artist, release date, type (album / EP / mixtape), one or more genres. Comes from the release-data source, not typed in by users.
- **Artist** — name. Has many projects.
- **Genre** — name. A project can have more than one. 
- **List** — name; belongs to one user; name unique per user.
- **List entry** — a list and a project; a project appears at most once in a given list.

Later stories add: Artist.monthlyListeners and Project.preSaves (US7), Artist.description plus discography via past Projects (US6), a DigestPreference per user and channel (US5). None of them change the six above.

## 8 · Open questions

| Question | Why it matters | Resolve by |
|---|---|---|
| Which provider supplies release dates and genres, and how complete is its coverage across genres? | Without a source there is no US1. | Resolved in `docs/decisions/0005`: Wikipedia's list of albums, filled in from Deezer. Coverage is mostly notable, English-language releases. |
| Where can monthly listeners and pre-saves come from? | US7 sorts by them, but none of the providers checked publish either. Spotify removed popularity and followers from its API in February 2026. | Choose a substitute measure (for example Deezer fans or Last.fm listeners) or rewrite US7 before building it. |
| Which time zone defines the Sun–Sat week? | Releases often drop at midnight local time, so a release can land in different weeks depending on the zone. | Add to US1 acceptance criteria before Lab 5. |
| What are the password complexity rules? | US2 acceptance criteria 1 depends on them and can't be tested until they're defined. | Resolved in backlog US1: at least 8 characters, with at least 1 digit and 1 special character (anything that isn't a letter, digit or space). This replaces decision 0002's letter-and-number rule. |
| Which email service sends password reset links? | Until one is chosen, reset emails are only printed in the app's terminal, so a real listener can't receive them. | Record the choice in `docs/decisions/` before the app is used by anyone else. |

## 9 · Change log

| Date | Change |
|---|---|
| 2026-09-27 | Version 1.0. |
| 2026-10-01 | Added password reset to US2 (backlog US1 AC 6–10), the reset constraint in §5, step 1 of §6 and the email-service question in §8. Marked the password-rules question resolved. |
| 2026-10-01 | Built US1 (New Releases). Until a provider is chosen, releases come from a CSV import or made-up demo data (decision 0004). Updated the provider question in §8. |
| 2026-10-02 | Chose Wikipedia and Deezer for release data (decision 0005) and resolved that question in §8. Added an open question on where US7's monthly listeners and pre-saves can come from. |
| 2026-11-28 | Widened US3 to any genres the listener picks (backlog US3 AC 2, 3 and 7), and built it in the Flutter app. |
| 2026-12-11 | Changed the password rule to at least 8 characters with a digit and a special character (backlog US1). |
| 2026-12-11 | Built US6 (artist description and discography). Added backlog US6 AC 4: a collaboration describes each of its artists separately, because Wikipedia rarely has a page for the combined name. |
| 2026-12-11 | Cut US5, US7 and US8 from the final submission. US7 has no source for monthly listeners or pre-saves (§8), and US5 has no email service yet (§8). US8 was Could. The backlog now marks each story's status. |


