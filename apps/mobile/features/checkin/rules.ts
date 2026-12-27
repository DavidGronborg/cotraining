// The check-in numbers the app shows or checks, mirrored from cotraining.settings (services/api/cotraining/settings.py).
// The server holds every rule; these only keep the screens from offering what it would refuse and put the number in
// copy by interpolation (UX-SPEC 11). rules.test.ts fails when one drifts from settings.py. They live here, not in
// features/pact/rules.ts, so the check-in owns its own mirror (docs/DECISIONS.md W7 check-in-mobile decision 6).

/** `verify_timeout_hours`: the partner's verdict window after the session ends; then it approves itself. */
export const VERIFY_TIMEOUT_HOURS = 24;

/** `session_min_minutes`: an End before this many minutes counts as missed (`below_minimum`). */
export const SESSION_MIN_MINUTES = 15;

/** `session_max_hours`: a live session ends by itself this many hours after its start. */
export const SESSION_MAX_HOURS = 4;

/** `dispute_reason_max_chars`: the longest dispute reason the API takes. */
export const DISPUTE_REASON_MAX_CHARS = 200;

/** `reproof_limit`: how many times a disputed session may be started again. */
export const REPROOF_LIMIT = 1;
