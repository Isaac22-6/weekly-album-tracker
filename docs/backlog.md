# Backlog- Lab3

## US1
As a weekly user, I want to sign in with an email and password so that only I can have my own account.

Acceptance Criteria:

- Given a new user enters a valid, unused email and a password meeting complexity requirements (at least 8 characters, with at least 1 digit and 1 special character), when they submit the sign-up form, then an account is created and the user is signed in.

- Given a returning user enters their correct email and password, when they submit the sign-in form, then they are authenticated and taken to their own account/data.

- Given a user enters an incorrect password for an existing email, when they submit the sign-in form, then access is denied and an error message is shown, with no account created or session started.

- Given a user tries to sign up with an email already registered, when they submit the form, then the system rejects the request with a clear "account already exists" error.

- Given two different accounts, when each user signs in, then each sees only their own saved lists and data.

- Given a user has forgotten the password for an email that is linked to an account, when they choose "Forgot your password?" on the sign-in page and submit that email, then a password reset link is sent to that email address.

- Given a user submits an email that is not linked to any account, when they request a reset, then the same confirmation message is shown as for a registered email and no email is sent, so the form doesn't reveal which emails have accounts.

- Given a user opens a valid reset link and enters a new password meeting complexity requirements, when they submit it, then their password is changed, they can sign in with the new password, and the old password no longer works.

- Given a reset link has already been used or is more than 1 hour old, when the user opens it, then the reset is refused with a clear message and a way to request a new link.

- Given a user enters a new password that doesn't meet complexity requirements on the reset form, when they submit it, then the change is rejected with a message explaining the rules and the old password still works.

## US2
As a listener bored with my regular rotation, I want to see the upcoming music projects (albums, EPs, mixtapes) released this week across all genres, so I can quickly keep up with new music without searching multiple sources.

Acceptance Criteria:

- Given the current calendar week has one or more music projects released, when the listener opens the "New Releases" screen, then all projects with a release date within the current week (Sun–Sat) are displayed, regardless of genre.

- Given a project was released in a prior week, when the listener opens the "New Releases" screen, then that project does NOT appear in the current week's list.

- Given no projects have been released in the current week, when the listener opens the screen, then an empty-state message is shown instead of a blank or broken screen.

- Given the listener has no filters applied, when the list loads, then each project entry displays at minimum: title, artist name, release date, and genre.

- Given a project is expected to release later in the current week than today (for example on Friday when today is Thursday), when the listener opens the "New Releases" screen, then that project is displayed along with those already released, and the screen shows which days' releases are still to come.

## US3
As a listener looking to explore different types of music, I want to filter this week's new projects by any genres I choose, so I can expand the range of music in my playlist.

Acceptance Criteria:

- Given the current week's releases include multiple genres, when the listener selects one genre filter, then only projects tagged with that genre are displayed.

- Given one genre is selected, when the listener selects another genre as well, then projects tagged with either genre are displayed, and the list grows rather than narrowing.

- Given several genres are selected, when the listener deselects one of them, then that genre's projects disappear unless they are also tagged with another selected genre.

- Given one or more genre filters are applied, when the listener views the filtered list, then zero projects from unselected genres appear.

- Given the selected genres have no matching projects this week, when the listener applies them, then an empty-state message specific to filtering is shown (not an error).

- Given a filter is applied, when the listener clears/resets the filter, then the full unfiltered list of the week's releases is restored.

- Given one or more genres are selected, when the listener reloads the page or shares its link, then the same genres are still selected.


## US4
As a listener who found a music project that interests me, I want to save it to a named list, so I can organize and revisit my favorites later.

Acceptance Criteria:

- Given a signed-in listener is viewing a project, when they choose "Save" and enter a list name, then the project is added to that named list and persists after the app is closed and reopened.

- Given a listener has no existing lists, when they save a project for the first time, then they are prompted to create a new named list.

- Given a listener attempts to save the same project to the same list twice, when they confirm the second save, then the system prevents a duplicate entry (or notifies them it's already saved) rather than adding it twice.

- Given a listener is NOT signed in, when they attempt to save a project, then the action is blocked and they are prompted to sign in first.

- Given a listener already has a list called "Friday picks", when they save a project to a new list named "friday  PICKS", then the project goes into the existing "Friday picks" list (case and extra spaces are ignored) and no second list is created.

- Given a listener names a new list with more than 60 characters, or leaves the name blank, when they save, then nothing is saved and a message says what to fix.

- Given a listener is signed in, when they try to save a project to a list that belongs to another account, then the save is rejected and the other account's list is unchanged.

- Given a project's release week has passed, when the listener opens it from their lists, then its page still opens and it can still be saved to a list.

## US5
As a weekly user, I want a recurring digest (in-app, email, or push) of the week's most anticipated releases, so I don't have to remember to check manually.

Acceptance Criteria:

- Given a signed-in user has enabled digest notifications (in-app, email, or push), when a new release week begins, then a digest is delivered through their selected channel(s) within the defined schedule window

- Given a user has NOT opted into any digest channel, when the digest job runs, then no digest is sent to that user.

- Given a user opts out of the digest after previously enabling it, when the next scheduled digest runs, then they receive nothing through the previously enabled channel.

## US6
As a listener unfamiliar with a new project's artist, I want to see a short description of the artist and their discography, so I can understand their background and general style before listening.

Acceptance Criteria:

- Given a listener taps into a new project's artist, when the artist profile loads, then a short text description of the artist and a list of their past discography (prior albums/EPs/mixtapes) are displayed.

- Given an artist has no prior releases (debut project), when the listener views their profile, then the discography section shows an appropriate empty state ("This is their debut release").

- Given artist description data is unavailable/missing for a given artist, when the profile loads, then the app displays a fallback message. 

- Given a project is a collaboration between multiple artists (for example, "Future and Metro Boomin"), when the listener views the project, then each artist gets their own short description and a link to their own profile, and any artist without a description shows the fallback message on their own. A single act whose name contains "and" or "&" (for example, "Simon & Garfunkel") is still shown as one artist.

## US7
As a listener, I want to sort this week's releases by monthly listeners or pre-saves, so I can see the most anticipated projects first.

Acceptance Criteria:

- Given the current week's release list is displayed, when the listener selects "Sort by Monthly Listeners," then projects are ordered from highest to lowest artist monthly listener count.

- Given the listener selects "Sort by Pre-Saves" instead, when applied, then projects reorder by pre-save count (highest to lowest), replacing the prior sort.

- Given two or more projects have identical values for the selected sort metric, when sorted, then a defined tiebreaker( alphabetical by title) is applied consistently. 

- Given monthly listener or pre-save data is missing for a project, when that sort is applied, then the project is placed at the bottom of the list (or clearly flagged) rather than causing a sort error or crash.

## US8
As a listener who wants to track when a project dropped, I want to browse past weeks' releases, so I can revisit projects I missed or forgot about.

Acceptance Criteria:

- Given a listener navigates to "Past Releases," when they select a specific prior week, then only projects released in that specific week are displayed.

- Given a listener selects a past week with no releases on record, when the list loads, then an empty-state message is shown.

- Given a listener tries to navigate to a week at least 5 years prior, when they attempt it, then the app prevents navigation or clearly indicates no data exists that far back. 
## US9
As a listener following a project's success, I want to see its first-week sales or streaming numbers, so I can gauge how well it performed. — Rationale: users likely wouldn't use album sales as a way to decide what music to listen to.

Acceptance Criteria:

- Given a project has completed its first seven days since release, when the listener views that project's detail page, then its first-week sales and/or streaming numbers are displayed with a clearly labeled source and as-of date.

- Given a project was released fewer than seven days ago, when the listener views its detail page, then the first-week numbers section shows a "not yet available" state instead of a zero, blank, or misleading partial figure.

- Given first-week performance data fails to load from the data provider, when the listener views the project page, then the app displays an error/fallback message.

- Given a project has no reported sales/streaming data, when the listener views its page, then the app explicitly states data is unavailable. 

## US10
As a listener who wants to discuss a project, I want to comment on it and read/reply to others' comments, so I can see how other people feel about it. — Rationale: creates more spam and moderation concerns and deviates from the objective of the product.

Acceptance Criteria:

- Given a signed-in listener is viewing a project, when they submit a non-empty comment, then the comment is posted and visible to other users viewing that project.

- Given a listener is viewing an existing comment, when they submit a reply, then the reply is attached to and displayed under the original comment (threaded, not as a new top-level comment).

- Given a listener submits an empty comment or one exceeding the character limit, when they attempt to post, then the submission is rejected with a validation message and nothing is posted.

- Given a listener is NOT signed in, when they attempt to comment or reply, then the action is blocked and they are prompted to sign in first.

| Must | Should | Could | Won't |
|--- | --- | --- | --- |
| View this week's new releases across all genres | Recurring digest of anticipated releases | Browse past weeks' releases | First-week sales/streaming numbers: users likely wouldn't use album sales as a way to decide what music to listen to |
| Sign in with email and password | Artist description and discography | | Comment and reply on projects: creates more spam and moderation concerns and deviates from the objective of the product |
| Filter releases by one or more genres | Sort by monthly listeners or pre-saves | | |
| Save a project to a named list | | | |

## MVP Slice
Sign in, view the list of projects releasing for the current week, select "Pop music" as a genre, select a pop project and create a new named list to save the project in.

- **Welcome Screen** - US1. A hero that displays the app's name, heading and textox for sign in infomation

- **Album Display** - US2, US3, US7, US4, US6. Cards that music project covers, a table of songs music projects releasing during the week, a checklist of genres to filter by.

- **History log** - US8, A table for music projects released in previous weeks