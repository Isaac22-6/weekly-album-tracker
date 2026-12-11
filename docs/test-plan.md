# Test plan: the MVP slice, and US6


## US1: sign in, and reset a forgotten password

| Acceptance criterion | Tests |
|---|---|
| A new user with a valid, unused email and a strong password gets an account and is signed in | Signing up creates the account and signs the user in; the password is stored hashed (test_auth.py) |
| A returning user with the right email and password is signed in and sees their own data | Signing in with the right password works; email case and spaces are ignored; the account survives an app restart (test_auth.py) |
| A wrong password is refused with an error, and no session starts | A wrong password is denied; an unknown email gets the same message (test_auth.py) |
| Signing up with an email that's already registered is rejected with "account already exists" | A duplicate email is rejected (test_auth.py) |
| Two accounts each see only their own lists | Each account sees only its own lists (test_auth.py); for Firebase, the security rule tests (rules-tests/rules.test.js) |
| "Forgot your password?" sends a reset link to a registered email | The sign-in page links to the reset form; a registered email is sent a reset link (test_password_reset.py) |
| An unregistered email gets the same message, and no email is sent | An unknown email gets the same message and no email is sent (test_password_reset.py) |
| A valid reset link changes the password, and the old one stops working | The reset link changes the password, and the old one stops working (test_password_reset.py) |
| A used link, or one more than an hour old, is refused | A reset link works only once; an expired link is refused; an altered link is refused (test_password_reset.py) |
| A weak new password on the reset form is rejected, and the old one still works | A weak new password is rejected (test_password_reset.py) |

Negative and edge cases beyond the criteria, all in test_auth.py: sign-up rejects weak passwords and badly
formed email addresses, forms sent without a security token are rejected, and pages that need sign-in send
visitors to the sign-in page.

## US2: this week's releases

| Acceptance criterion | Tests |
|---|---|
| Every project released this week (Sun–Sat) is shown, whatever its genre | This week's releases show across all genres; the week includes Sunday and Saturday (test_releases.py); the week runs Sunday to Saturday (test_auth.py) |
| A project from an earlier week doesn't appear | Releases outside this week are left out (test_releases.py) |
| A week with no releases shows an empty-state message | An empty week shows a message (test_releases.py) |
| Each project shows at least its title, artist, release date and genre | Each release shows its title, artist, date and genre; a release without a genre says so (test_releases.py) |
| Projects due later this week are shown, and the page says which days are still to come | Releases still to come this week are shown; the week strip counts releases per day; the "still to come" line goes away once the week is out (test_releases.py) |

The releases themselves come from the import, tested in `test_sources.py` (Wikipedia, Deezer and Last.fm
faked). The flow I'd be most embarrassed to ship broken is the import failing halfway and leaving a
half-filled week: `test_sources::test_wikipedia_failure_stops_the_import_and_changes_nothing`.

## US3: filter by any genres the listener chooses

| Acceptance criterion | Tests |
|---|---|
| Selecting one genre shows only projects tagged with it | The filter shows only that genre; a project with several genres shows under each; the genre in the address ignores case (test_genre_filter.py) |
| Selecting another genre as well shows projects in either | Flutter build only: ticking a second genre adds its projects (app/test/genre_filter_test.dart). See below |
| Deselecting a genre removes its projects, unless they have another selected genre | Flutter build only: unticking a genre takes its projects away again; unticking a genre keeps projects that have another ticked genre (app/test/genre_filter_test.dart) |
| With a filter on, no project from an unselected genre appears | The filter leaves out every other genre; the week strip counts follow the filter (test_genre_filter.py) |
| A filter with no matches this week shows a filtering message, not an error | A genre with nothing this week says so; the genre choices stay on screen to pick another (test_genre_filter.py) |
| Clearing the filter restores the full week | All genres restores the full list; the Clear filter link shows only when a filter is on (test_genre_filter.py) |
| The selected genres survive a reload or a shared link | The genre is read from the address, so it survives a reload (test_genre_filter.py); a link with two genres opens with both ticked (app/test/genre_filter_test.dart) |

## US4: save a project to a named list

| Acceptance criterion | Tests |
|---|---|
| A signed-in listener saves a project to a named list, and it's still there after the app restarts | Saving to a new named list; saving to an existing list; saved projects show on My lists; a saved list survives a restart and signing in again (test_lists.py) |
| A listener with no lists is asked to name one on their first save | The first save asks the listener to name a list (test_lists.py) |
| Saving the same project to the same list twice adds no duplicate | Saving twice to the same list adds no duplicate; the project page marks lists that already have it (test_lists.py) |
| A listener who isn't signed in is sent to sign in instead | Saving after signing out goes to sign in; the project page needs sign-in (test_lists.py) |
| "friday  PICKS" goes into the existing "Friday picks" list | A new name matching an existing list reuses that list (test_lists.py) |
| A blank name, or one over 60 characters, saves nothing and says what to fix | A new list needs a name; a list name has a length limit (test_lists.py) |
| Saving to another account's list is rejected and leaves it unchanged | Saving to someone else's list is refused (test_lists.py); for Firebase, the security rule tests (rules-tests/rules.test.js) |
| A project from a past week still opens from a list and can still be saved | A project from a past week can still be opened (test_lists.py) |

## US6: the artist's description and discography

US6 comes after the MVP slice, but both builds have it.

| Acceptance criterion | Tests |
|---|---|
| Opening the artist shows a short description and their earlier albums, EPs and mixtapes | The artist page shows the description and discography; the project page links to the artist and shows a short description; this week's releases aren't counted as discography (test_artists.py); the artist page lists only earlier releases, newest first; the project page shows the artist's first two sentences (app/test/app_test.dart) |
| An artist with no earlier releases shows "This is their debut release" | An artist with no earlier releases is a debut (test_artists.py); an artist with no profile gets the fallbacks (app/test/app_test.dart) |
| An artist with no description gets a fallback message | A missing description shows a fallback (test_artists.py); an artist with no profile gets the fallbacks (app/test/app_test.dart) |
| A collaboration describes each artist separately, each with their own link and fallback; a single act with "and" or "&" in its name stays one artist | Flutter build only. Credited artists are the separate links in Wikipedia's artist column, so Simon & Garfunkel stays one act; listings keep their credits; each artist on a collaboration gets their own description and discography (functions/tests/test_importer.py); a collaboration describes each artist on their own (app/test/app_test.dart) |

The descriptions and discographies come from the import: `test_sources.py` for the prototype, and
`functions/tests/test_importer.py` for the Firebase build.

## What isn't covered, and why

- **Collaborations in the Flask prototype (US6).** Only the Firebase build splits a collaboration into its
  artists. The prototype still shows one description for the combined name, such as "Future and Metro Boomin".

- **Ticking several genres (two US3 criteria) isn't in `tests/`.** US3 was widened from one genre to
  several after the Flask app was built. The Flutter build has the checklist and its tests.
- **Special characters in passwords (US1).** The criterion asks for a digit and a special character. Both
  apps ask for 8 characters with a letter and a number, so the special-character part is neither built nor
  tested. This is a known gap, that will be settled.
- **Real email delivery (US1).** Tests check that a reset email is created with a working link, not that it
  arrives in an inbox. Delivery belongs to the mail service (Firebase in the product), not this code.


