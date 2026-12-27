// The rescue numbers the app shows or checks, mirrored from cotraining.settings (services/api/cotraining/settings.py
// `rescue_window_hours`, `rescues_per_week`). The server holds every rule; these only keep the screens from offering
// a rescue the week has no allowance for, and put the window in copy by interpolation (UX-SPEC 11). rules.test.ts
// fails when one drifts from settings.py. They live here, not in features/pact/rules.ts or features/checkin/rules.ts,
// so the rescue owns its own mirror (docs/DECISIONS.md W8 decisions, slice wp5-rescue-mobile).

/** `rescues_per_week`: how many rescues a pact week allows, whoever claims them (AC-5.6). */
export const RESCUES_PER_WEEK = 1;

/** `rescue_window_hours`: how long after the miss its rescue may be claimed (AC-5.6). */
export const RESCUE_WINDOW_HOURS = 24;
