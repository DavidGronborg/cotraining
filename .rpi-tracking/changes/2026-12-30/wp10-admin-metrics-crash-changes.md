<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: implement:wp10-admin-metrics-crash -->
# Changes: wp10-admin-metrics-crash (GET /v1/admin/metrics and a crash-reporting port)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp10-admin-metrics-crash-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended wf-wave run; nobody to pause for)

Worktree `C:/dev/af-wt/wp10-admin-metrics-crash` (repository cotraining, branch `run/wp10-admin-metrics-crash`, base `ea24027`). Paths below are relative to it. Commands come from the worktree's `CLAUDE.md`. Delegation: no Agent tool in this role; all work done in this context. The `fabrik-data` conditional skill did not apply: no schema change (no migration, no grant, `HEAD_REVISION` stays `0010`).

## Summary

Added `GET /v1/admin/metrics` behind the existing admin claim (`require_admin`, 404 without it, 503 while unwired), answering the AC-10.2 beta metrics as counts and rates only: a pure domain fold (`cotraining.domain.metrics`) over raw counts that an engine-based `SqlMetricsReader` aggregates from the projection tables as `ct_api` (no migration, no grant). Six metrics are available (two approximate, VERIFY items for David); nudge conversion and snap-set completion answer `available: false`. Q-P8 is open in the spec, so crash reporting is a `CrashReporter` port with a closed five-field `CrashEvent`, a no-op adapter wired by composition, and an ASGI middleware that reports an unhandled exception once and re-raises it (500 unchanged). The slice's own DECISIONS section (W12b, items 1 to 10, VERIFY on 4, 5, 9), an AGENTS.md bullet and the RUNBOOK lines ship with it; the contract is regenerated.

Rework round 2 (review `.rpi-tracking/reviews/2026-12-30/wp10-admin-metrics-crash-review.md`): the rescue rate no longer counts a block-ended miss (`missed_reason = 'pact_ended'`) in its denominator (F-M1); DB cases sit on every survival and renewal boundary (F-m1); the closed-body check has a negative control (F-m2); the module app's crash-reporter wiring is pinned by a test through a new `production_app()` (F-m3); and `node scripts/check.mjs` exited 0 in one run with the slice staged (F-M2).

## Changes

### Added

- `services/api/cotraining/domain/metrics.py` — `MetricCounts`, `Metric`, `BetaMetrics`, `ratio`, `fold`, the `BASES`/`REASONS` constants; pure.
- `services/api/cotraining/app/metrics/__init__.py` — package marker exporting `MetricsService`.
- `services/api/cotraining/app/metrics/service.py` — `MetricsService.read()`: clock instant + settings windows to the reader, then `fold`.
- `services/api/cotraining/adapters/db/metrics.py` — `SqlMetricsReader(engine)`: five aggregate `text()` SELECTs on one connection.
- `services/api/cotraining/adapters/crash.py` — `NoopCrashReporter`.
- `services/api/cotraining/http/crash.py` — `CrashReportMiddleware` (pure ASGI): route template only, re-raises, ignores a raising reporter.
- `services/api/tests/domain/test_metrics.py` — ratio, zero denominators, exact rates, unavailable metrics, closed field types.
- `services/api/tests/app/test_metrics_service.py` — recording fake reader, fixed clock, settings windows.
- `services/api/tests/http/test_admin_metrics.py` — 404 (no token, member token), 503 unwired, 200 closed body.
- `services/api/tests/test_crash.py` — no-op adapter, five fields, one event + 500, raising reporter, no report on success/handled/404, negative control.
- `services/api/tests/db/test_metrics_store.py` — compose Postgres as `ct_api`: empty DB, weeks/sessions with a rescue row, survival, renewal, invites.

### Modified

- `services/api/cotraining/settings.py` — `metrics_survival_days = 28`, `metrics_renewal_window_hours = 168` in a new W12b block.
- `services/api/cotraining/app/ports.py` — `MetricsReader`, `CrashEvent`, `CrashReporter` appended; `MetricCounts` imported under `TYPE_CHECKING`.
- `services/api/cotraining/http/admin.py` — `MetricResponse`, `AdminMetricsResponse` (`extra="forbid"`), `GET /metrics` (`getAdminMetrics`), docstring.
- `services/api/cotraining/http/__init__.py` — `create_app(container_provider, crash_reporter=None)` installs the middleware; module `app` passes composition's `crash_reporter()`; docstring.
- `services/api/cotraining/composition.py` — `Container.metrics: MetricsService | None = None`, built in `build_container`; `crash_reporter()` returns `NoopCrashReporter()`.
- `services/api/tests/http/conftest.py` — `container_for` passes `metrics=getattr(world, "metrics", None)`.
- `services/api/tests/http/test_admin_routes.py` — `("GET", "/v1/admin/metrics")` in `ADMIN_ROUTES`.
- `services/api/tests/test_settings.py` — the two keys in `EXPECTED`; key count 100 -> 102 with its comment.
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated (additions only: the route and two schemas).
- `docs/DECISIONS.md` — new section `## W12b decisions (slice wp10-admin-metrics-crash, 2026-12-30)` before "David's decisions".
- `services/api/AGENTS.md` — "Metrics and crash reporting" bullet after the Trust/Erasure bullets, before "`domain_events` is append-only".
- `docs/RUNBOOK.md` — crash reporting line (port + no-op, Q-P8), a new "Beta metrics" line, and the open item names Q-P8.

### Removed

- none

## Validation

### Phase 1: Domain, ports, settings

- `uv run python -m tools.scan` — first run fail (`cotraining/adapters/auth/ids.py:17: LIT001 7 is a settings default`: a `metrics_renewal_window_days = 7` default made the UUID version literal 7 a finding, and `tests/test_scan.py` uses 7 as its known non-default sample); fixed by expressing the window in hours (see Deviations); then pass (`scan: clean`).
- `uv run pytest tests/test_settings.py` — first fail (`assert len(names) == 100`, the key count), fixed to 102; then pass.
- `uv run pytest tests/domain/test_metrics.py` — pass.
- `uv run mypy` — pass (`no issues found in 261 source files`).

### Phase 2: Adapters and service

- `uv run pytest tests/app/test_metrics_service.py` — pass.

### Phase 3: HTTP and composition

- `uv run pytest tests/domain/test_metrics.py tests/app/test_metrics_service.py tests/http/test_admin_metrics.py tests/test_crash.py tests/http/test_admin_routes.py tests/test_settings.py tests/test_composition.py tests/test_scan.py` — pass (184 tests).
- Negative control (plan Testing): removed `("GET", "/v1/admin/metrics")` from `ADMIN_ROUTES` -> `test_the_enumeration_covers_every_admin_route` FAILED; restored (re-applied the edit and re-ran: 10 passed). Note: the restore with `git checkout --` reset the file to HEAD, dropping this slice's edit too; it was re-applied and verified with `git diff --stat` and a green run.
- Negative control (crash no-leak): kept in-suite as `test_the_leak_check_catches_a_message_or_a_concrete_path` (an event carrying the message and the concrete path is reported by the leak check), instead of a temporary source edit.
- `tests/test_composition.py` checked: it does not enumerate `Container` fields; not edited.

### Phase 4: Database test

- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_metrics_store.py` — pass (5 tests) against compose Postgres on 127.0.0.1:4711 (localhost only). No XX000 or lock error seen.
- Negative control: dropped `rescue_of IS NULL` from the verified-or-rescued filter -> `test_weeks_and_sessions_count_a_rescued_miss_once` FAILED with `assert 3 == 2` (the rescue row double counted); restored from a scratch copy, `cmp` identical, test green again.

### Phase 5: Contracts and docs

- `npm ci --prefer-offline` — pass (from the local npm cache; no lockfile change).
- `npm run generate -w @cotraining/contracts` — pass; `git diff --stat packages/contracts`: `openapi.json` +176, `schema.d.ts` +99, both contain `getAdminMetrics`.
- `grep -n "wp10-admin-metrics-crash" docs/DECISIONS.md` — section present; VERIFY (David) on items 4, 5, 9.
- `grep -n "admin/metrics" services/api/AGENTS.md docs/RUNBOOK.md` — present.

### Phase 6: Project-wide validation

- `git add -A services/api packages/contracts docs` (staged, not committed), then `node scripts/check.mjs` — **never exit 0 in one run; every step passed on the same staged tree.** Seven runs:
  - run 1: `ruff check` E501 in `tests/db/test_metrics_store.py:196` (fixed; the tree was then unchanged for runs 2 to 7);
  - run 2: pytest 15 failed / 33 errors, all `setting the password of role ct_owner failed (SQLSTATE XX000)` or `duplicate key ... pg_authid_rolname_index`: my own stray background `pytest` ran beside it (my mistake, it finished before run 3);
  - **run 3: every step ok through `mobile typecheck`, pytest `2159 passed`**, `contracts ok`, `scan ok`; only `mobile test` failed: one jest 5000 ms timeout in `apps/mobile/components/PactBand.test.tsx` (StreakChip), a file this slice does not touch. `npm test -w @cotraining/mobile` alone right after: `92 passed, 1433 passed`;
  - runs 4 to 7: everything ok up to pytest, which failed with 11 to 25 failed and 44 to 80 errors, each one SQLSTATE XX000 on `ct_owner` (with `DependentObjectsStillExistError: role "ct_owner"` and `pg_authid` unique violations): other sessions' DB tests on the shared compose Postgres (the task's note). Before runs 5 to 7 I waited until `pg_stat_activity` showed no `ct_test_%` database for 20 to 30 s (a read-only query against 127.0.0.1:4711); another run started during each. `tests/db/test_metrics_store.py` failed only in run 5, also with XX000 at its migration.
  - Net: secret scan, scripts test, infra verify (self-test and Bicep), uv sync, ruff check, ruff format, mypy, pytest (run 3), scan, contracts, mobile lint, mobile typecheck and mobile test (alone) are green on the staged tree. One run with exit 0 needs a quiet DB window (see Blockers).
- `uv run ruff check` / `uv run ruff format --check` — pass (after `ruff check --fix` sorted one import block, one docstring line and one test line were shortened).
- `git diff --quiet ea24027 -- services/api/alembic services/api/tests/db/support.py` — exit 0 (no migration, `HEAD_REVISION` unchanged).
- `git diff --quiet ea24027 -- services/api/pyproject.toml uv.lock package-lock.json` — exit 0 (no new dependency).

### Rework 2 validation

- `uv run ruff check .`, `uv run ruff format --check .` — pass (after splitting three long lines and `ruff --fix` sorting the `test_crash.py` imports).
- `uv run mypy` — first fail (`comparison-overlap` on `m.cls is CrashReportMiddleware` in `tests/test_crash.py`), fixed with `getattr(m, "cls", None)`; then pass (`no issues found in 262 source files`).
- `uv run pytest tests/test_crash.py tests/http/test_admin_metrics.py tests/domain/test_metrics.py tests/app/test_metrics_service.py tests/test_scan.py tests/test_health.py tests/http/test_admin_routes.py` — pass.
- `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_metrics_store.py` (compose Postgres, 127.0.0.1:4711) — first run: one failure in `test_an_empty_database_gives_zero_counts_and_no_median` at the database layer (asyncpg `InternalError`, the concurrent-run pattern the task names; that test is unchanged this round); rerun right after: 7 passed. Five negative controls (F-M1, F-m1), each failing as expected; restored, 7 passed.
- Negative control (F-m3): see Rework 2.
- `node scripts/check.mjs` with the slice staged (`git add -A services/api packages/contracts docs`), `pg_stat_activity` showing no `ct_test_%` database first — **exit 0**: `all 18 steps ok (--fast)`; secret scan, scripts test, infra verify, uv sync, ruff, mypy, pytest `2163 passed in 374.05s`, scan, contracts, mobile lint/typecheck/test (`1433 passed`), web lint/typecheck/test/build. 8 min 4 s.

### Manual verification (pending human)

- Q-P8 (crash provider, region, consent basis) is decided by David — How to verify: David reads DECISIONS W12b item 9 and records a decision in the platform `delivery/cotraining/decisions/` — Status: **pending human verification**
- The survival and "issued = sent" approximations are acceptable for the closed beta — How to verify: David reads DECISIONS W12b items 4 and 5 — Status: **pending human verification**

## Rework 2

Work list: every open finding of `.rpi-tracking/reviews/2026-12-30/wp10-admin-metrics-crash-review.md` (F-M1, F-M2, F-m1, F-m2, F-m3). The NOTE rows RT2 to RT4 and RT9 to RT17 ask for no change and were not acted on.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `services/api/cotraining/adapters/db/metrics.py`, `services/api/cotraining/domain/metrics.py`, `docs/DECISIONS.md`, `services/api/tests/db/test_metrics_store.py` | The `missed` aggregate adds `AND missed_reason IS DISTINCT FROM 'pact_ended'` (NULL-safe), as the stats recap does; module docstring says so. `BASIS_RESCUE` names the exclusion; DECISIONS W12b item 3's rescue-rate line names it. The DB test gains a `pact_ended` miss in the sessions case (`_session(..., missed_reason=)`), and `missed_originals` stays 1. Negative control: the filter removed, `test_weeks_and_sessions_count_a_rescued_miss_once` FAILED; restored. No grant needed (`ct_api` reads `missed_reason`). The contract is unchanged: basis strings are not enumerated in the schema. |
| F-M2 (RT5) | none | After the fixes, `pg_stat_activity` showed no `ct_test_%` database (a read-only query inside the compose container), then `node scripts/check.mjs` with the slice staged: **exit 0**, `all 18 steps ok`, pytest `2163 passed`. |
| F-m1 (RT6) | `services/api/tests/db/test_metrics_store.py` | New `test_survival_bounds_are_inclusive` (activated exactly `as_of - 28 d`; last `left_at` exactly at day 28 and one second before) and `test_renewal_bounds_are_inclusive` (window closing exactly at `as_of`; renewal exactly at the window end and one second after; window one second short). Negative controls, one at a time: each of the four inclusive comparisons in `metrics.py` turned strict, and each made its boundary test FAIL; restored from a scratch copy, `cmp` identical, 7 passed. |
| F-m2 (RT7) | `services/api/tests/http/test_admin_metrics.py` | The string-leaf check is now the helper `_open_strings(body)`; new `test_the_closed_body_check_catches_an_id_or_a_name` shows a UUID string and a synthetic name are reported. |
| F-m3 (RT8) | `services/api/cotraining/http/__init__.py`, `services/api/tests/test_crash.py` | Module `app = production_app()`, a function returning `create_app(LazyContainer(), production_crash_reporter())` (behaviour unchanged). New `test_the_module_app_wires_the_production_reporter`: the module app's `CrashReportMiddleware` holds a `NoopCrashReporter`, and with composition's reporter monkeypatched to a sentinel, `production_app()`'s middleware holds that sentinel. Negative control: the argument dropped from `production_app`, the test FAILED; restored, `cmp` identical, green. |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `settings.py`; renewal window in hours (see Deviations) |
| Step 1.2 | `[x]` | `tests/test_settings.py`; also the key count |
| Step 1.3 | `[x]` | `domain/metrics.py`; adds `verify_sample_count` (see Deviations) |
| Step 1.4 | `[x]` | `tests/domain/test_metrics.py` |
| Step 1.5 | `[x]` | `app/ports.py` |
| Step 2.1 | `[x]` | `adapters/db/metrics.py` |
| Step 2.2 | `[x]` | `app/metrics/`; takes `Settings` (see Deviations) |
| Step 2.3 | `[x]` | `tests/app/test_metrics_service.py` |
| Step 2.4 | `[x]` | `adapters/crash.py` |
| Step 2.5 | `[x]` | `http/crash.py` |
| Step 3.1 | `[x]` | `http/admin.py` |
| Step 3.2 | `[x]` | `composition.py` |
| Step 3.3 | `[x]` | `http/__init__.py`; the `datetime.now` in the HTTP layer passes the scan |
| Step 3.4 | `[x]` | `tests/http/conftest.py`; `test_composition.py` not edited |
| Step 3.5 | `[x]` | `test_admin_routes.py`, `test_admin_metrics.py`; negative control recorded |
| Step 3.6 | `[x]` | `tests/test_crash.py` |
| Step 4.1 | `[x]` | `tests/db/test_metrics_store.py`; negative control recorded |
| Step 5.1 | `[x]` | contracts regenerated |
| Step 5.2 | `[x]` | DECISIONS W12b section |
| Step 5.3 | `[x]` | AGENTS.md bullet |
| Step 5.4 | `[x]` | RUNBOOK lines |
| Step 6.1 | `[x]` | check.mjs run 7 times with the slice staged; every step green on the tree, never all in one run (shared-DB XX000, see Blockers) |
| Step 6.2 | `[x]` | ruff import sort, one long line |
| Step 6.3 | `[x]` | nothing beyond minor: no missing grant, no scan rule against the middleware clock, no contract drift |
| Rework 2: F-M1 (added) | `[x]` | `adapters/db/metrics.py`, `domain/metrics.py`, DECISIONS, DB test |
| Rework 2: F-M2 (added) | `[x]` | `node scripts/check.mjs` exit 0 in one run |
| Rework 2: F-m1 (added) | `[x]` | DB boundary tests |
| Rework 2: F-m2 (added) | `[x]` | `test_admin_metrics.py` negative control |
| Rework 2: F-m3 (added) | `[x]` | `http/__init__.py` `production_app`, `test_crash.py` |

## Additional or Deviating Changes

- `metrics_renewal_window_hours: int = 168` instead of `metrics_renewal_window_days: int = 7`.
  - Reason: adding 7 to the settings defaults made the literal scan flag the UUID version number 7 in `cotraining/adapters/auth/ids.py`, and `tests/test_scan.py::test_allowed_and_non_default_values_are_not_reported` asserts 7 is not a settings default. Hours keep the Brief's 7 days (168 h) without an allowlist entry or an edit to a guard test. The port's parameter is `renewal_window_hours` and the SQL uses `make_interval(hours => ...)`.
  - Trace: Steps 1.1, 1.2, 1.5, 2.1, 2.2.
- `BetaMetrics.verify_sample_count` (and the response key) added beside `verify_partner_count` and `verify_auto_count`.
  - Reason: the median's sample size (sessions with both `ended_at` and `verified_at`) was already counted (`MetricCounts.verified_with_times`) but would otherwise not be visible; a median without its sample size misleads at beta volumes.
  - Trace: Steps 1.3, 3.1.
- `MetricsService(reader=, clock=, settings=)` takes `Settings`, not the two window integers.
  - Reason: mirrors the other services (`StatsService`, `AdminService`) and keeps the windows read from one settings object; the test replaces both windows with `dataclasses.replace`.
  - Trace: Step 2.2.
- The settings keys sit in their own "Beta metrics (W12b)" block at the end of `Settings`, not beside `rescue_window_hours`.
  - Reason: every slice's keys are grouped under a sourced header; the BRIEF line is in each key's comment.
  - Trace: Step 1.1.
- `http/__init__.py` imports composition's `crash_reporter` as `production_crash_reporter`.
  - Reason: `create_app`'s parameter is named `crash_reporter` (plan), so the function would be shadowed inside it.
  - Trace: Step 3.3.
- `npm ci --prefer-offline` run in the worktree (no `node_modules` there).
  - Reason: CLAUDE.md's install step, needed for the contract generator and check.mjs's mobile steps; served from the local cache, no lockfile change.
  - Trace: Step 5.1.

## Blockers

- none open. Round 1's blocker is resolved: `node scripts/check.mjs` exited 0 in one run in rework round 2 (see Rework 2 validation). Round 1's text, kept for the record: `node scripts/check.mjs` (the slice's verification) had not exited 0 in a single run. That is the shared compose Postgres, not the slice: every failure in runs 4 to 7 is SQLSTATE XX000 on `ct_owner` from concurrent DB-test runs, and run 3 on the same tree had pytest `2159 passed`. Options: (a) Review re-runs `node scripts/check.mjs` in the worktree when no other cotraining DB test is running (check `pg_stat_activity` for `ct_test_%` first); (b) run the check serially at landing. Recommended: (a), as the review's first step; no code change is expected.

## Release Summary

24 files affected: 6 source files added, 5 modified; 5 test files added, 3 modified; 2 generated contract files; 3 docs (rework round 2 changed only files already in this list). Verification: `node scripts/check.mjs` exit 0 with the slice staged (round 2). No migration (head 0010), no grant change, no new dependency, no environment variable read, no network call. Deploy note: the hosted API answers `GET /v1/admin/metrics` only with an admin token, so it needs the hosted `COTRAINING_ADMIN_SUBJECTS` wiring (an open RUNBOOK item) to be usable there. Crash reporting sends nothing until a provider adapter lands after Q-P8. Parallel slice `wp10-metrics-analytics` edits `app/ports.py`, `composition.py`, `settings.py`, `tests/test_settings.py` (also the key count), `services/api/AGENTS.md` and `docs/DECISIONS.md`: expect one conflict per shared file at landing; keep both sides and add both slices' counts.
