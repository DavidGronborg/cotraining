// The planned lengths the pre-start screen offers (screen 7, UX-SPEC 4 "of about 45 min"; W15a decision 13). The camera
// Start needs `planned_minutes` (the server draws the moments in it), and a planned session carries no duration, so the
// owner picks one here. They are a proposal David may change; rules.test.ts keeps each inside the server's bounds
// (`session_min_minutes` to `session_max_hours`, mirrored in features/checkin/rules.ts). Copy takes them by
// interpolation (UX-SPEC 11), never as a literal.

/** The planned lengths offered, in minutes, shortest first. */
export const PLANNED_MINUTES_OPTIONS: readonly number[] = [30, 45, 60, 90];

/** The length picked when the screen opens: one of the options. */
export const PLANNED_MINUTES_DEFAULT = 45;
