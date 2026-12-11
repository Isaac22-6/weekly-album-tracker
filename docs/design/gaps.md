# Gaps list

Corrections found while building and reviewing the prototype, sorted by why they happened. Story numbers are from `docs/backlog.md`.

## Story was wrong

- **US2.** The story and AC 1–3 say projects "released" this week, but I meant everything expected to drop this week, including Friday's albums when it's only Thursday.
- **US2.** AC 4 says each entry shows its release date, but with 43 of 46 releases on Friday, "Fri Oct 9" repeated on every row.Grouping the list under one heading per day is closer to what I meant.
- **US7.** It sorts by monthly listeners and pre-saves, but no provider we checked publishes either (Spotify removed popularity and followers from its API in February 2026). 
- **US2, US4, US6 (MVP slice).** The Album Display screen asks for "a table of songs", but every story is about projects, not tracks. The prototype lists projects, which is what the stories actually ask for.

## Story was silent

- **US1.** No password rules were given at first, so the prototype chose at least 8 characters with a letter and a number (decision 0002). US1 now asks for at least 8 characters with a digit and a special character, and both apps follow it.
- **US1.** It doesn't say whether a wrong-password message may reveal that an email is registered. The prototype gives the same message for a wrong password and an unknown email.
- **US1.** After a password reset, it doesn't say whether the user is signed in or sent back to sign in. The prototype sends them back to sign in with a "Password updated" message.
- **US2.** It doesn't say which time zone the Sun–Sat week uses. The prototype uses America/New_York, so a midnight release can land in a different week elsewhere.
- **US2.** The order of releases was never stated. The prototype sorts by release date, then title. US7 will need a different default if "most anticipated first" is the point.
- **US2.** It doesn't say what to show when a project has no cover yet, which is most of them before release day. The prototype shows the album cover, then a round artist photo, then a record placeholder.
- **US2.** It doesn't say what to show when a project has no genre. The prototype says "Genre not listed".
- **US3.** It doesn't say which genres can be picked. The prototype offers each genre that has a release this week, with how many, and names the shared genres that have none this week under the list. Any genre can still be asked for in the address (`/releases?genre=Blues`), which is how the no-matches message is reached.
- **US3.** It doesn't say whether the filter should stay put on reload or in a shared link. The prototype keeps it in the address, so it does both. US3 now asks for this too. The prototype filters one genre at a time, as the story first said. The Flutter build lets several be ticked, as US3 now says.
- **US3.** It doesn't say what else follows the filter. The summary line and the per-day counts on the week strip count only the chosen genres' projects, and the chosen genres are bolded in each project's genre list.

## No story at all

- Nothing covers getting release data into the app. The prototype added a weekly import from Wikipedia and Deezer, plus a CSV loader and made-up demo data.
- Nothing covers keeping data fresh. Covers only appear on Deezer around release day, so the import has to run again later in the week. Nothing schedules that; US5 is the closest story.
- Nothing covers listening. The job is "add songs to my playlist", but no story links a project to where it can be played. The prototype links each title to Deezer.
- Nothing covers crediting the data source. Wikipedia's licence  requires attribution, so the prototype added a credit line.
- Nothing covers changing a list after it's made. The prototype added renaming a list (same rules as a new name: not blank, 60 characters at most, not the name of another of your lists), removing a project from a list, and deleting a list. Deleting asks first; removing one project doesn't, because saving it again undoes it.

## Still left out on purpose

- **Tracks.** The CRUD checks expect a track list on a project's page, but no story asks for one (see "Story was wrong" above), and the sources give none before release day. The project page shows the title, artist, date, type, genre and an artist description instead.
- **US6 data.** The artist description is the summary of the Wikipedia page with the artist's exact name, with disambiguation pages skipped. An artist who shares a name with something better known can get the wrong summary; the page links to its source so a listener can tell. The discography is the artist's albums and EPs on Deezer from before this week. In the Firebase build, a collaboration is split into its artists using the separate links in Wikipedia's artist column, and each artist's summary comes from the page that link points to (so "Future" gets "Future (rapper)"). A collaborator Wikipedia doesn't link isn't split out, so the release shows one description for the combined name.
