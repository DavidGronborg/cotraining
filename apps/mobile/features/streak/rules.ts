// The streak number screen 18 and Today's chip compute with. The API carries no settings, so this mirrors the
// `streak_risk_hours` default of `cotraining.settings` (services/api/cotraining/settings.py); rules.test.ts reads that
// file and fails when it drifts. The rescue window is mirrored once, in features/rescue/rules.ts, and read from there.
// Copy never holds the number: it takes it by interpolation (UX-SPEC 11). docs/DECISIONS.md W8 decisions (slice wp6-streak-recap-mobile).

/** settings.py `streak_risk_hours` (SPEC:359): the streak is at risk within this many hours of a deadline. */
export const STREAK_RISK_HOURS = 24;
