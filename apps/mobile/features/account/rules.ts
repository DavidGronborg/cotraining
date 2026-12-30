// The numbers Settings' data section (screen 22) states. The API carries no settings, so this mirrors the defaults of
// `cotraining.settings` (services/api/cotraining/settings.py); rules.test.ts reads that file and fails when one drifts.
// Copy never holds the number: it takes it by interpolation (apps/mobile/AGENTS.md). docs/DECISIONS.md W11 decisions
// (slice wp9-retract-and-retention-mobile).

/** settings.py `erasure_completion_days` (SPEC AC-9.2): a deletion completes within this many days. */
export const ERASURE_COMPLETION_DAYS = 30;

/** settings.py `export_ttl_hours` (W10 decision 2): an export's file is readable for this many hours. */
export const EXPORT_TTL_HOURS = 24;
