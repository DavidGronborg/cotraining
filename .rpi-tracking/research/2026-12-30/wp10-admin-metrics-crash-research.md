<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: research:wp10-admin-metrics-crash -->
# Research: wp10-admin-metrics-crash (GET /v1/admin/metrics and crash reporting behind a port)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp10-admin-metrics-crash
**Repo:** cotraining (worktree C:/dev/af-wt/wp10-admin-metrics-crash of C:/dev/cotraining)
**Date:** 2026-12-30

CoTraining WP10, AC-10.2 (SPEC.md:227), pulled forward before the WP4 gate by cotraining-D10 (platform `delivery/cotraining/decisions/2026-12-30-1.md`). The slice adds a read-only admin endpoint that returns the Brief's Metrics table as counts and rates, and crash reporting per open question Q-P8. This research settles which metrics today's data can answer, which role may read them, where crash reporting hangs, and what the plan must list. Verification for the slice is `node scripts/check.mjs` (CLAUDE.md Commands). `file:line` citations are in the worktree at the commit above unless a platform path is named. The platform's `delivery/cotraining/` files are read from C:/dev/AgentFabrikken/AgentFabrikken.

## Scope and Success Criteria

- Scope in: one route `GET /v1/admin/metrics` behind `require_admin` (the route prefix is `/v1/admin`; the task's `/admin/metrics` is that route); the metrics of BRIEF.md:377-390 that `planned_sessions`, `pact_weeks`, `pacts`, `pact_members` and `invites` can answer, each as counts and a rate; the ones that need snaps, nudges or push answered as not available with a reason; a `CrashReporter` port with a no-op adapter and a no-leak event shape; the slice's DECISIONS section; the docs that name the endpoint and the crash state.
- Scope out: a crash SDK or any provider adapter (Q-P8 is open, no new dependency, no network); analytics events and the PostHog adapter (sibling slice `wp10-metrics-analytics`); a mobile admin screen for the metrics; mobile crash capture; snap-set completion, nudge conversion and anything needing push; any migration; `infra/`, `scripts/spikes/`, deploy.
- Assumptions:
  - Q-P8 is open: DATA-MAP.md:37 and :76, TECH-SPEC.md:22 and SUB-PROCESSORS.md:13 (platform) all say "OPEN" and "provider not chosen"; no decision record names it (`grep Q-P8` over `delivery/cotraining` finds only those and WAVE-PLAN.md:191). So the task's second branch applies: build the port only, with a no-op adapter, and name Q-P8 a VERIFY item for David.
  - The route is `/v1/admin/metrics` because every admin route sits under `prefix="/v1/admin"` (`cotraining/http/admin.py:23-31`).
  - "Pseudonymised user id in product events" (AC-10.2's last clause) belongs to `wp10-metrics-analytics`, not here.
  - No migration is needed (see Selected Approach), so revision 0016 and `HEAD_REVISION` stay untouched; `tests/db/support.py:41` stays `"0010"`.
- Success criteria for this research:
  - The planner can begin without re-investigating which tables, grants and settings the metrics use.
  - Each metric has a definition, the columns it reads and a stated approximation where the data falls short.
  - The crash port's event shape is closed, so no choice of provider can leak personal data through it.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp10-admin-metrics-crash --term "admin/metrics" --term CrashReporter --repo <worktree>` exited 0 with `ok:false, hits:44`. Every hit is a mention of the planned endpoint: two commits (c1bedd2 wp10-runbook-release-config, c1e5998 wp9-report-block-admin), their plan and research files under `.rpi-tracking/` (copied into every worktree, 39 worktree-file hits), none the same change. Related, not the same: docs/RUNBOOK.md:73 ("Crash reporting: none yet (`wp10-admin-metrics-crash`, W17; provider not chosen)") and :84. A code search finds no implementation: `grep -ril "metrics\|CrashReport" services/api/cotraining services/api/tests` returns nothing. Branch `run/wp10-metrics-analytics` and worktree C:/dev/af-wt/wp10-metrics-analytics are a different slice (analytics port), unrelated to this change but touching nearby files (see Open Decisions, collisions). Branch `run/wp10-admin-metrics-crash` is this slice.
- Task kind: change - STAGE-INPUT `taskKind` is `change`; it adds to the existing admin surface of wp9-report-block-admin.
- Premise: CONFIRMED - (1) An admin claim and token exist: `POST /v1/auth/admin/sign-in` issues a 15-minute JWT with `adm: true` (docs/DECISIONS.md:783-800 decision 8; `cotraining/http/deps.py:103-122` `require_admin`, 404 for anything else). (2) Every `/v1/admin` route is checked for that dependency by `tests/http/test_admin_routes.py:12-49`, which lists `ADMIN_ROUTES` and enumerates the schema, so a new admin route must be added to that set. (3) No `/admin/metrics` route exists: the only admin routes are the five reports routes (`cotraining/http/admin.py:83-175`). (4) No crash reporting exists: no match for `sentry|crash` in `services/api/cotraining`; RUNBOOK.md:73 says "none yet". (5) Q-P8 is open (above). (6) `ct_api` cannot read `domain_events`: its grant is INSERT on five content columns and SELECT on `seq` only (`cotraining/adapters/db/grants.py:68-75` `_EVENT_WRITER`, uow.py:3-4), so the Brief's "computed in SQL from `domain_events`" (BRIEF.md:392) cannot be followed as written; the metrics read the projection tables instead.

## Research Questions

1. Which role may read the metrics, and through which seam? Answered: `ct_api`, through an engine-based read port, as `SqlLegalHold` does; see Selected Approach.
2. Which of the eight Brief metrics plus snap-set completion can the data answer today? Answered below: six, with two approximations; nudge conversion and snap-set completion are not available.
3. Does the slice need a migration? No: every needed column is readable by `ct_api` today (grants cited below).
4. Where does crash reporting attach, and what may an event carry? Answered below: a `CrashReporter` port in `cotraining/app/ports.py`, a no-op adapter, called from one ASGI middleware, with a closed event of exception type, route template, component and instant.
5. Which settings, tests, generated files and docs change? Listed in Implementation impact.

## Selected Approach

A read-only `MetricsReader` port (engine-based, one short connection of aggregate SELECTs, as `SqlLegalHold`) feeding a `MetricsService` that turns the counts into rates with a pure domain function and `GET /v1/admin/metrics` behind `require_admin`; plus a `CrashReporter` port with a no-op adapter called from one ASGI middleware, and no migration.

**Rationale:** The data the Brief names is in the projection tables, which `ct_api` already reads (`grants.py` per table: `pacts`, `pact_members`, `invites`, `pact_weeks`, `planned_sessions` all give `ct_api` SELECT; planned_sessions at grants.py:351-353, pact_weeks at :329-331, pacts at :210, invites at :269). An engine-based reader needs no change to the `UnitOfWork` protocol, so none of the fakes in `tests/` must grow a property (the unit of work is implemented by `SqlUnitOfWork` and the in-memory fakes in `tests/fakes.py`), and it follows the precedent of `Container.erasure` and `Container.exports`, which are optional and answer 503 when unset (`composition.py:67-76`; `tests/http/conftest.py:91-105`). Q-P8 is open, so the crash side builds the port only, as the task's second branch says; a closed event shape (no message, no stack text, no id) lets a later provider adapter be chosen without a re-design.

**Pattern reference:** `cotraining/adapters/legal_hold.py:1-66` (engine port, plain `text()`, one short connection per call, wired in `composition.py` by function); `cotraining/http/admin.py:23-50,95-110` (router under `require_admin`, response models, operation ids); `Container.erasure: ErasureService | None = None` (`composition.py:67-76`).

**The metrics (definitions the plan builds, all-time since the first pact, "as of" the injected clock; every rate is `null` with a zero denominator; every count is an integer):**

| Metric (BRIEF.md:381-390) | Available | Definition on today's tables |
|---|---|---|
| Verified sessions per pact-week | yes | numerator: `planned_sessions` with `status IN ('verified','rescued') AND rescue_of IS NULL` (the rescue session itself is a row with `rescue_of` set and would double count; the original flips `missed -> rescued`, `app/checkin/rescue.py:12-14`, and the tally counts verified plus rescued per member, `domain/rescue.py:28-36`); denominator: `pact_weeks` with `status IN ('locked','succeeded','failed')` (a week past planning, `0005_planning.py:57-60`). Returns both counts and the ratio |
| Pact-week success rate | yes | `succeeded / (succeeded + failed)` on `pact_weeks.status` |
| Week-4 pact survival | approximate | pacts with `activated_at <= now - 28 days`; survivors are not `ended`, or `ended` with the last `pact_members.left_at` at or after `activated_at + 28 days`. `pacts` has no `ended_at` (`0003_pacts.py:39-55`); the only way a pact ends is `Leave`, which sets the leaver's `left_at` (`domain/pact.py:354-355`, DECISIONS.md:788 decision 5 and :808 decision 17), so the last `left_at` stands in for the end instant. A `completed` pact survived. Recorded as an approximation |
| Invite conversion | yes | `invites` with `accepted_at IS NOT NULL` over all invites (`0003_pacts.py:76-86`). `issued_at` counts as "sent" (an invite is a code the member shares; nothing records a send) |
| Median time to verify | yes | `percentile_cont(0.5)` of `verified_at - ended_at` in seconds over sessions with `verified_at` and `ended_at` set (`0006_checkin.py:42-60`); also the count by `verdict_source` (`partner`, `auto`), because an auto verdict at the timeout would pull the median to the timeout |
| Nudge conversion | NO | nothing in the repository sends or records a nudge: `grep -ril nudge cotraining` finds only the outbox, push copy, quiet-hours and settings keys, no nudge table or event, and push is locked by D6 (AGENTS.md Boundaries). Reported as `available: false` with the reason `needs push` |
| Rescue rate | yes | rescued originals over (missed originals + rescued originals), `rescue_of IS NULL` (`0007_rescue.py:47-48`); a missed session whose window is still open counts as missed. Observe only (BRIEF.md:388) |
| Renewal rate | yes | completed pacts whose `renewed_at` is set within the renewal window (7 days) of `ends_at`, over completed pacts that are old enough for the window to have passed (`pacts.renewed_at`, `ends_at`, `renewed_from`, `0003_pacts.py:40-55`) |
| Snap-set completion (AC-10.2) | NO | needs snaps, which are WP4 (no snap table; `snap_count` on `planned_sessions` is 0 for a manual check-in, `0006_checkin.py:46`). Reported `available: false`, reason `needs snaps (WP4)` |

The response also carries `as_of`, and for each metric `available`, the counts the rate came from, and a short `basis` string. It carries no id, name, email, label, text or free-form column of any kind: only integers, ratios, seconds and instants (counts and rates only, never personal data).

**Crash reporting:** `CrashReporter` Protocol in `cotraining/app/ports.py` with one method taking a closed `CrashEvent` (component, exception type name, route template or `None`, occurred_at, release). `NoopCrashReporter` in `cotraining/adapters/crash.py` is the only adapter and the default. One ASGI middleware in `create_app` calls the port on an unhandled exception and re-raises, so the 500 behaves as before; the call itself is guarded so a failing reporter never changes the response. The event never carries the exception message, arguments, traceback text, request path (ids), headers or body, and has no user field. The provider, its region, the consent basis and the DSN handling stay Q-P8 (VERIFY for David). A DSN never appears in the repository: a later adapter reads it from an environment variable that the hosted environment fills from Key Vault, and its default is off.

**Implementation impact (preview, not a plan). Every file the plan writes, so the plan can list them:**

Source (services/api/cotraining/):
- `domain/metrics.py` (new): pure `ratio`, `median`-free helpers and the `MetricCounts` to `BetaMetrics` fold (rates, `None` on a zero denominator). Under `domain/`, so no clock, no random (`tools/scan.py` CR001-CR003).
- `app/metrics/__init__.py`, `app/metrics/service.py` (new): `MetricsService.read()` uses the injected clock for `as_of` and the reader; no database import.
- `app/ports.py` (edit): `MetricsReader` Protocol, `CrashReporter` Protocol and `CrashEvent`.
- `adapters/db/metrics.py` (new): `SqlMetricsReader(engine)`, one connection, plain `text()` aggregates, the 28 and 7 day windows passed as bind parameters from settings.
- `adapters/crash.py` (new): `NoopCrashReporter`.
- `http/admin.py` (edit): `GET /v1/admin/metrics`, `operation_id="getAdminMetrics"`, response models.
- `http/__init__.py` (edit): the crash middleware, `create_app(container_provider, crash_reporter=None)`; docstring names `/v1/admin/metrics`.
- `composition.py` (edit): `Container.metrics: MetricsService | None = None`, built in `build_container` from the same engine; `crash_reporter()` function returning the no-op; the module-level `app` passes it.
- `settings.py` (edit): `metrics_survival_days: int = 28` and `metrics_renewal_window_days: int = 7` (named with their BRIEF source; the literal scan, `tools/scan.py` LIT001, forbids these numbers elsewhere).

Tests (services/api/tests/), tests and tests/db included:
- `domain/test_metrics.py` (new): rates, zero denominators, `None`, no field carries text.
- `app/test_metrics_service.py` (new): fake reader, injected clock.
- `db/test_metrics_store.py` (new, against the compose Postgres): synthetic pacts, weeks, sessions, invites seeded as `ct_owner`, read as `ct_api`; one case per metric including the rescue double count and the survival approximation; a case asserting the reader needs no column `ct_api` lacks (it runs as the API login).
- `http/test_admin_metrics.py` (new): 404 without the claim, 503 when `metrics` is `None`, 200 with a body that contains only the closed keys, a synthetic world.
- `http/test_admin_routes.py` (edit): add `("GET", "/v1/admin/metrics")` to `ADMIN_ROUTES` (:41-47).
- `http/conftest.py` (edit): `container_for` passes `metrics=getattr(world, "metrics", None)`.
- `test_crash.py` (new): the no-op adapter, the middleware reports the closed event once and re-raises, a failing reporter does not change the 500, the event has no message, path ids or user field.
- `test_settings.py` (edit): the two new keys in the expected table.
- `test_composition.py` (edit, if it enumerates `Container` fields; the plan checks first).
- `test_openapi_auth.py` needs no edit (it covers the `/v1/admin/` prefix by `HIDDEN_PREFIX`, :40).

Generated and docs:
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` (regenerated by `npm run generate -w @cotraining/contracts`; check.mjs checks them stale).
- `services/api/AGENTS.md` (a Metrics and crash bullet next to the Trust bullet at :99), `docs/DECISIONS.md` (the slice's own "W12b decisions (slice wp10-admin-metrics-crash, 2026-12-30)" section, items numbered from 1, Q-P8 a VERIFY (David) item), `docs/RUNBOOK.md` (:73 and :84: the endpoint exists, crash reporting is a no-op port, provider open).
- Not edited: `apps/mobile/**`, `infra/**`, `scripts/spikes/**`, `alembic/versions/**`, `tests/db/support.py`, `adapters/db/grants.py`, the platform's DATA-MAP.md (the platform's follow-up: Q-P8 stays open).

## Evidence

### Codebase

- `cotraining/http/admin.py:23-31` - router `prefix="/v1/admin"`, `dependencies=[Depends(require_admin)]`; five routes, from :83 to :175. A metrics route added here is under the claim without more code.
- `cotraining/http/deps.py:103-122` - `require_admin` answers 404 with the shared body for any token that is not a valid admin one; `AdminUser` alias at :122.
- `tests/http/test_admin_routes.py:12-49` - `ADMIN_ROUTES` is a fixed set compared with the schema's `/v1/admin/` routes, so the new route fails that test until the set names it.
- `cotraining/adapters/db/grants.py:68-75` - `_EVENT_WRITER`: INSERT on five columns, SELECT on `seq` only; `ct_api` cannot read `domain_events`.
- `cotraining/adapters/db/grants.py:210,255,269,329-331,351-353` - `ct_api` has SELECT and INSERT on `pacts`, `pact_members`, `invites`, `pact_weeks`, `planned_sessions` (helper `_api`, grants.py:78-82), so the metrics need no new grant and no migration. `ct_readonly` reads the same tables except free text (`planned_sessions.label`, `tags`, `dispute_reason`; `pacts.forfeit_text`; `invites.code_hash`), which is why the reader runs as `ct_api` (the composition engine's login) and selects aggregates only.
- `cotraining/adapters/legal_hold.py:30-66` - the pattern: `AsyncEngine`, `text()` with `bindparams`, `async with self._engine.connect()`; wired by a function in `composition.py:83-92`.
- `cotraining/composition.py:55-76` - `Container` is a frozen dataclass with optional trailing services (`erasure`, `exports`) defaulting to `None`; `build_container` at :105-205 builds services from one `engine`; a missing key answers 503 via `ServiceUnavailable` (:41-42).
- `tests/http/conftest.py:91-105` - `container_for` builds `Container(...)` and reads optional services by `getattr(world, ..., None)`.
- `cotraining/app/ports.py:42-101` - `UnitOfWork` Protocol with one property per projection; adding a property would force every unit-of-work fake to grow it, which the engine-based port avoids.
- `alembic/versions/0003_pacts.py:39-55,62-72,76-86` - `pacts` (`status`, `activated_at`, `ends_at`, `renewed_at`, `renewed_from`, no `ended_at`), `pact_members` (`left_at`), `invites` (`issued_at`, `accepted_at`).
- `alembic/versions/0005_planning.py:50-64,80-95` - `pact_weeks.status IN ('planning','locked','succeeded','failed')`; `planned_sessions.status IN (... 'verified','missed','rescued')`.
- `alembic/versions/0006_checkin.py:42-66` - `started_at`, `ended_at`, `snap_count`, `verdict_source`, `verified_at`, `verified_by`; `pact_weeks.closed_at`, `streak_after`.
- `alembic/versions/0007_rescue.py:47-48` - `planned_sessions.rescue_of` and the partial unique index; a rescue session is its own row.
- `cotraining/domain/pact.py:354-355` - `Leave` is the one transition to `ENDED` and emits `PactEnded`; DECISIONS.md:788 and :808 (decisions 5 and 17) say a block ends pacts by the landed `Leave` with the blocker's `left_at`.
- `cotraining/domain/rescue.py:28-36` and `cotraining/app/checkin/rescue.py:12-14` - verified plus rescued is the member's tally; the original flips `missed -> rescued` when the rescue session is verified.
- `cotraining/settings.py:58-59` - `verify_timeout_hours` and `rescue_window_hours` exist; no 28 or 7 key exists (grep over settings.py), and `tools/scan.py:1-12` (LIT001) rejects a settings number as a literal anywhere else, so the two windows are new settings keys.
- `tests/db/support.py:41` - `HEAD_REVISION = "0010"`; unchanged here.
- `docs/RUNBOOK.md:73,84` - states crash reporting is "none yet" and its provider open.
- `docs/DECISIONS.md:783-817` - the admin claim and the trust section; the metrics section follows the "W11b decisions" format at :891-897 (a heading with slice and date, an intro line saying the run was unattended, numbered items, VERIFY (David) tags).

### External

- Platform spec files read (no web): `delivery/cotraining/SPEC.md:227` (AC-10.2), `delivery/cotraining/BRIEF.md:377-392` (Metrics table and the SQL remark), `delivery/cotraining/DATA-MAP.md:36-37,76` (crash reports row OPEN, Q-P8), `delivery/cotraining/design/TECH-SPEC.md:22` (crash reporting open: Sentry EU region or none in the beta), `delivery/cotraining/SUB-PROCESSORS.md:13`, `delivery/cotraining/decisions/2026-12-30-1.md` (D10) and `delivery/cotraining/build/WAVE-PLAN.md:191` (the slice's row), all read 2026-12-30.
- No web fetch: no third-party SDK is used or specified, and the worktree has no network.

### Conventions Observed

- Admin routes are hidden: 404 without the claim, enumerated from the schema - `tests/http/test_admin_routes.py:12-49`, `tests/test_openapi_auth.py:40`.
- Optional services on the container answer 503 when unset - `composition.py:67-76`, `tests/http/conftest.py:101-104`.
- Engine-based read ports with plain `text()` and bind parameters - `cotraining/adapters/legal_hold.py:30-66`.
- Settings numbers only in `settings.py`, each with its source comment - `cotraining/settings.py:58-59`, `tools/scan.py:1-12`.
- A slice's decisions go in `docs/DECISIONS.md` in a section headed `## <wave> decisions (slice <slug>, <date>)`, with VERIFY (David) items - `docs/DECISIONS.md:891-897`.
- A closed set of fields, no free text, in responses that an admin reads - DECISIONS.md:783-788 decisions 1 and 10 (`AdminReportResponse`, `http/admin.py:37-52`).
- Synthetic data only, one DB-test run at a time (concurrent runs against the compose Postgres give SQLSTATE XX000 on `ct_owner` or a lock error; wait and rerun, and note it) - CLAUDE.md Rules, task note.

## Alternatives Evaluated

### Alternative A: a `metrics` property on the `UnitOfWork`

- Summary: add `MetricsStore` to `UnitOfWork`, read through `uow.metrics` inside `run`-style units, as `trust`, `stats` and `erasure` do.
- Pros: one transaction boundary; the same shape as the other stores.
- Cons: every in-memory `UnitOfWork` fake in `tests/` must grow the property; the metrics are reads over many tables with no write, so the unit's event and commit machinery is unused.
- Rejected because: `ports.py:42-101` shows the protocol's property per projection, which makes the diff wider than needed, and `SqlLegalHold` (`legal_hold.py`) is a read-only precedent that avoids it.

### Alternative B: compute the metrics from `domain_events`, as the Brief says

- Summary: aggregate over the event log (BRIEF.md:392).
- Pros: matches the Brief's wording; covers invite events and the pact end instant exactly.
- Cons: needs SELECT on `domain_events` columns for a new login or a SECURITY DEFINER function, hence a migration (revision 0016, down_revision 0010) and a grant the API deliberately lacks (`grants.py:68-75`, W2 decision 3), which is a security-surface change for an internal report.
- Rejected because: the projection tables answer six of the eight metrics today, the one approximation (survival) is small and named, and a grant change on the append-only log would need a human decision under AC-X12's neighbour rules. A follow-up can add an events function if David wants exact survival.

### Alternative C: a crash SDK adapter switched off by default

- Summary: add a Sentry adapter behind the port, off unless a DSN variable is set.
- Pros: finishes AC-10.2's "crash reporting works" once a DSN exists.
- Cons: needs a new dependency and no network is available in the worktree; Q-P8 (provider, region, consent) is open, and choosing Sentry pre-empts that decision (TECH-SPEC.md:22 says "Sentry EU region or none").
- Rejected because: the task says to build only the port when Q-P8 is open; the SDK is a named follow-up for after David decides.

### Alternative D: also put crash capture in the mobile app now

- Summary: a TypeScript `CrashReporter` and an error boundary wired in `apps/mobile/app/_layout.tsx`.
- Pros: most crashes a tester sees happen on the device.
- Cons: a native SDK is a dev-build change; the root layout is shared with the mobile slices running in parallel (`wp6-mobile-recap`, `wp8-verify-screen-static`, `wp8-theme`); with no provider there is nothing to wire it to.
- Rejected because: the mobile side is a named follow-up after Q-P8; this slice builds the API-side port and a closed event shape the mobile port will mirror.

## Open Decisions for the User

- Q-P8, crash reporting provider, region and consent (VERIFY, David) - options: Sentry EU region, another EU provider, or none for the beta. Recommendation: decide at the beta gate with fabrik-privacy and counsel (DATA-MAP.md:37 says device and stack are "ordinary", the basis is OPEN); until then the no-op adapter is the only one, and AC-10.2's "crash reporting works" stays unmet. The follow-up slice adds the adapter and the mobile port.
- Survival and "sent invite" approximations (VERIFY, David) - the plan records them as DECISIONS items. Alternative: a migration that gives the API a read function over the event log for exact numbers. Recommendation: keep the approximations for the closed beta.
- Whether the metrics may be read by `ct_readonly` for a later BI view - not needed now; out of scope.
- Parallel-slice collisions (a note for the integrator, not a decision to take now): `wp10-metrics-analytics` (C:/dev/af-wt/wp10-metrics-analytics) also edits `app/ports.py`, `composition.py`, `settings.py`, `services/api/AGENTS.md` and `docs/DECISIONS.md`; `Container` gains fields in both slices; `tests/test_settings.py`'s expected key table changes in both. Expect one rebase conflict per shared file at landing: keep both sides. Neither slice touches the other's new files.

## Potential Next Research

- Crash provider adapter and its mobile port - Reason: AC-10.2 "crash reporting works" is unmet until Q-P8 is decided and a dependency is allowed. Reference: DATA-MAP.md:76, TECH-SPEC.md:22.
- Exact survival and sent-invite counts from the event log - Reason: `pacts` has no `ended_at` and `invites` records no send. Reference: `0003_pacts.py:39-55`; Alternative B above.
- Nudge conversion and snap-set completion - Reason: they need `wp7-triggers-nudges` and WP4 snaps; the endpoint returns `available: false` until then. Reference: BRIEF.md:387, SPEC.md:227.
- A mobile admin screen for the metrics and paging of the admin queue - Reason: the report queue's follow-up list already names paging (DECISIONS.md:813); a metrics screen is not in AC-10.2.
- Rate limit on the admin routes - Reason: DECISIONS.md:813 names it for the admin sign-in; a metrics read is cheap (aggregates) but unbounded callers are an admin token's only limit.
