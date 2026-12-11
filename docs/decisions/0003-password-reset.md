# 0003 · Password reset by email

**Status.** Accepted for the Flask prototype, 2026-10-01. In the product, Firebase Authentication sends the reset emails (0006) · **Story.** US1 AC 6–10 in the backlog (US2 in the PRD): reset a forgotten password.

## Decision

- **Reset links, not temporary passwords.** *Forgot your password?* on the sign-in page asks for an email. If it has an account, a link to `/reset/<token>` is emailed to it. The link opens a form for choosing a new password, which follows the same rules as sign-up (decision 0002).
- **Same response either way.** A registered email and an unknown email get the same "Check your email" page. Only a registered one is sent an email, so the form doesn't reveal which emails have accounts.
- **Signed, one-time, 1-hour tokens.** The token is signed with the app's secret key (itsdangerous `URLSafeTimedSerializer`, salt `password-reset`) and holds the user's id plus the last 16 characters of their current password hash. Nothing is stored in the database. Changing the password changes the hash, so a used link stops working. Links expire after `PASSWORD_RESET_MAX_AGE` seconds (3600 by default).
- **After a reset.** The listener goes back to sign in with a "Password updated" message and signs in with the new password.
- **Email delivery.** No email service is chosen yet (PRD §8). `mail.send` prints the email in the terminal running the app, and tests read it from an in-memory outbox.

## Consequences

- Before anyone else uses the app, `mail.send` needs a real email service. That's the only change needed.
- Rotating `SECRET_KEY` makes every outstanding reset link invalid, which is acceptable.
- Sessions already open on other devices stay signed in after a reset. Revisit if accounts start holding anything sensitive.
- There's no rate limit on reset requests yet. Add one before a public launch.
