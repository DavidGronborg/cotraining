// The pact numbers the screens put in copy. The API carries no settings, so these mirror the defaults of
// `cotraining.settings` (services/api/cotraining/settings.py); rules.test.ts reads that file and fails when a
// default here drifts from it. Copy never holds one of these numbers: it takes them by interpolation
// (UX-SPEC 11, "numbers are never constants in copy"). docs/DECISIONS.md W5 decision 4.

/** settings.py `snaps_per_session_min` (SPEC:347). */
export const SNAPS_PER_SESSION_MIN = 2;
/** settings.py `snaps_per_session_max` (SPEC:347). */
export const SNAPS_PER_SESSION_MAX = 3;
/** settings.py `media_retention_days` (BRIEF:301). */
export const MEDIA_RETENTION_DAYS = 90;
/** settings.py `weekly_target_range.min` (BRIEF:291). */
export const WEEKLY_TARGET_MIN = 1;
/** settings.py `weekly_target_range.max` (BRIEF:291). */
export const WEEKLY_TARGET_MAX = 6;
/** settings.py `pact_length_weeks_default` (BRIEF:40, AC-2.3). */
export const DEFAULT_LENGTH_WEEKS = 4;
/** settings.py `reliability_scale` (AC-6.2): reliability is an integer from 0 to this. */
export const RELIABILITY_SCALE = 100;
/** settings.py `reschedules_per_user_per_week` (BRIEF:297): a member's pending and approved requests of a week. */
export const RESCHEDULES_PER_USER_PER_WEEK = 1;

/**
 * The version of the partner receive-consent text on the terms screen (UX-SPEC 6, T8). Sent with the signature
 * since W15a (`PactSign.consent_version`, with the locale), and stored by the server in the sign event (W5 decision 5
 * closed by W15a decision 4). Bump it whenever `pactTerms.consent` changes in either catalogue: rules.test.ts holds
 * the text's fingerprint per version and fails on a change without a bump.
 */
export const CONSENT_TEXT_VERSION = 'w5-1';

/**
 * The version of the per-session consent sheet at a camera Start (screen 7, UX-SPEC 6, AC-4.5, AC-9.5; W15a decision
 * 6), sent with the Start and stored by the server in `session_started`. Bump it whenever anything in
 * `session.consent` changes in either catalogue: rules.test.ts fails on a change without a bump.
 */
export const SESSION_CONSENT_TEXT_VERSION = 's1-1';

/** The weekly targets a member may pick, in order. */
export function weeklyTargets(): number[] {
  return Array.from({ length: WEEKLY_TARGET_MAX - WEEKLY_TARGET_MIN + 1 }, (_, i) => WEEKLY_TARGET_MIN + i);
}
