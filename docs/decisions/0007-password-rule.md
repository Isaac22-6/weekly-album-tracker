# 0007 · Passwords need a digit and a special character

**Date:** 2026-12-11

**Status:** Accepted. Supersedes the password rule in 0002. Story: US1 AC 1 and AC 10.

**Context:** Decision 0002 set the rule at 8 characters with a letter and a number, because the PRD hadn't defined one yet (PRD §8). The backlog later asked for a digit and a special character, but wrote it into the sign-in criterion, where no password is chosen. The test plan listed the special character as a known gap: neither app asked for it.

**Decision:** At least 8 characters, with at least 1 digit and 1 special character (anything that isn't a letter, digit or space). The rule moves into the sign-up criterion, and sign-up and the reset form both enforce it.

**Why not the alternative:** Keeping 0002's letter-and-number rule would leave the build disagreeing with the backlog, and the gap open at the final submission. Accounts made under the old rule still sign in; the rule applies only when a password is chosen.

**What would change my mind:** If listeners regularly fail sign-up on the special character, or if Firebase's own password policy is turned on and makes the app's check redundant.
