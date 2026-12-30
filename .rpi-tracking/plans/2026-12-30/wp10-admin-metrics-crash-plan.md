<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: plan:wp10-admin-metrics-crash -->
# Implementation Plan: wp10-admin-metrics-crash (GET /v1/admin/metrics and a crash-reporting port)

**Research:** `.rpi-tracking/research/2026-12-30/wp10-admin-metrics-crash-research.md`
**Date:** 2026-12-30
**Task kind:** change - adds a read-only admin route and a crash port to the existing admin surface of wp9-report-block-admin
Recurrence verdict: DOWN - beta health answered by guesswork goes down: a closed-shape admin metrics endpoint over the projection tables, and a crash port whose closed event shape stops any later provider adapter from leaking personal data

Unattended run (wf-wave): nobody could be asked; every assumption is logged under Open Decisions. Paths below are relative to the worktree `C:/dev/af-wt/wp10-admin-metrics-crash` (repository cotraining, branch `run/wp10-admin-metrics-crash`, base `ea24027`); `services/api/` is abbreviated `api/`.

## Overview

Add `GET /v1/admin/metrics` behind `require_admin`, returning the AC-10.2 beta metrics the projection tables can answer as counts and rates (snaps and nudges reported `available: false`), and a `CrashReporter` port with a no-op adapter called from one ASGI middleware, because Q-P8 is still open.

## Objectives

### User Requirements

- "GET /admin/metrics behind the existing admin claim and token, reporting the beta metrics AC-10.2 names that the current data can answer (counts and rates only, never personal data; anything that needs snaps or push is reported as not available)" — Source: task (STAGE-INPUT `task`); route is `/v1/admin/metrics` per research §Assumptions.
- "if Q-P8 is still open, build only the port with a no-op adapter and name Q-P8 as a VERIFY item for David" — Source: task; Q-P8 is open (research §Assumptions, DATA-MAP.md:37,76).
- "Add the slice's own DECISIONS section." — Source: task.
- "The plan must list every file it writes, tests and tests/db included. No new dependency ... if a crash SDK is needed, say so in the plan as a named follow-up and build the port only." — Source: task.
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: task.

### Derived Objectives

- No migration; `api/tests/db/support.py` `HEAD_REVISION` stays `"0010"` — Derived from: research §Selected Approach (every column already granted to `ct_api`, grants.py:210,255,269,329-331,351-353).
- The response carries only integers, ratios, seconds, booleans, instants and fixed reason/basis strings; no id, name, label or free text — Derived from: user requirement "never personal data"; research §Conventions (closed admin responses).
- The crash event carries no message, traceback text, request path, headers, body or user field — Derived from: research §Crash reporting.
- The survival and renewal windows are settings keys, not literals — Derived from: research §Evidence `tools/scan.py` LIT001.
- The new route joins `ADMIN_ROUTES` so the hidden-admin test keeps holding — Derived from: research §Evidence `tests/http/test_admin_routes.py:12-49`.

## Root Cause and Fix

N/A - change: a new endpoint and port, no defect.

## Context

### Files this plan touches

Source (add / modify):

- `api/cotraining/domain/metrics.py` — add: `MetricCounts` (frozen dataclass of the raw integer counts and the optional median seconds), `Metric` / `BetaMetrics` value types, pure `ratio(num, den) -> float | None` and `fold(counts, as_of) -> BetaMetrics`.
- `api/cotraining/app/metrics/__init__.py` — add: package marker exporting `MetricsService`.
- `api/cotraining/app/metrics/service.py` — add: `MetricsService(reader, clock, settings windows)`; `read()` takes `as_of` from the injected clock, calls the reader, returns `fold(...)`.
- `api/cotraining/app/ports.py` — modify: append `MetricsReader` Protocol, `CrashEvent` frozen dataclass and `CrashReporter` Protocol.
- `api/cotraining/adapters/db/metrics.py` — add: `SqlMetricsReader(engine)` with aggregate `text()` SELECTs on one connection.
- `api/cotraining/adapters/crash.py` — add: `NoopCrashReporter`.
- `api/cotraining/http/crash.py` — add: `CrashReportMiddleware` (pure ASGI).
- `api/cotraining/http/admin.py` — modify: `GET /metrics` route and its response models.
- `api/cotraining/http/__init__.py` — modify: `create_app(container_provider, crash_reporter=None)` installs the middleware; docstring names `/v1/admin/metrics` and crash reporting.
- `api/cotraining/composition.py` — modify: `Container.metrics: MetricsService | None = None`, built in `build_container`; `crash_reporter()` returning `NoopCrashReporter()`.
- `api/cotraining/settings.py` — modify: `metrics_survival_days: int = 28`, `metrics_renewal_window_days: int = 7` with BRIEF source comments.

Tests (add / modify):

- `api/tests/domain/test_metrics.py` — add.
- `api/tests/app/test_metrics_service.py` — add.
- `api/tests/db/test_metrics_store.py` — add (compose Postgres; skips without it unless `COTRAINING_REQUIRE_DB=1`).
- `api/tests/http/test_admin_metrics.py` — add.
- `api/tests/http/test_admin_routes.py` — modify: add `("GET", "/v1/admin/metrics")` to `ADMIN_ROUTES`.
- `api/tests/http/conftest.py` — modify: `container_for` passes `metrics=getattr(world, "metrics", None)`.
- `api/tests/test_crash.py` — add.
- `api/tests/test_settings.py` — modify: two new keys in the expected table.
- `api/tests/test_composition.py` — modify only if Step 3.4's check finds it enumerates `Container` fields or `build_container` services (today it does not: lines 22-159 test `LazyContainer` only); otherwise unchanged.

Generated:

- `packages/contracts/openapi.json` — regenerate.
- `packages/contracts/src/schema.d.ts` — regenerate.

Docs:

- `docs/DECISIONS.md` — modify: new section `## W12b decisions (slice wp10-admin-metrics-crash, 2026-12-30)`.
- `services/api/AGENTS.md` — modify: a Metrics and crash bullet next to the Trust bullet (:99).
- `docs/RUNBOOK.md` — modify: :73 and :84 (endpoint exists; crash reporting is a no-op port, provider open, Q-P8).

Read-only references:

- `api/cotraining/adapters/legal_hold.py:30-66` (engine port pattern), `api/cotraining/http/admin.py:23-52`, `api/cotraining/http/deps.py:103-122`, `api/cotraining/composition.py:41-205`, `api/cotraining/adapters/db/grants.py`, `api/alembic/versions/0003_pacts.py`, `0005_planning.py`, `0006_checkin.py`, `0007_rescue.py`, `api/tests/db/support.py`, `api/tests/db/conftest.py`, `api/tests/db/test_legal_hold_store.py` (DB-test seeding pattern), `api/tools/scan.py`.

Not edited (bounds): `apps/mobile/**`, `apps/web/**`, `infra/**`, `scripts/spikes/**`, `api/alembic/versions/**`, `api/tests/db/support.py`, `api/cotraining/adapters/db/grants.py`, `api/pyproject.toml`, `uv.lock`, any lockfile.

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` — layering (domain has no clock/random/IO: `tools/scan.py` CR001-CR003), settings literals only in `settings.py` (LIT001), strict mypy, ruff format.
- `docs/DECISIONS.md:891-897` — the slice-section format (heading with slice and date, unattended-run intro, numbered items, VERIFY (David) tags).
- D6 bounds (task): no camera, media, push, realtime; no third-party network call; synthetic data only; no secrets, DSNs or keys.

### External dependencies

- None new. FastAPI/Starlette, SQLAlchemy async and pytest already in `api/pyproject.toml`. No crash SDK (named follow-up, Out of Scope).

## Adjacent Code

- `api/cotraining/http/admin.py:83-175` — the five report routes share the router and `require_admin`; unchanged, the metrics route is appended.
- `api/cotraining/app/ports.py:42-101` `UnitOfWork` — not changed: the metrics reader is engine-based (research Alternative A rejected), so no fake in `api/tests/fakes.py` grows a property.
- `api/cotraining/adapters/legal_hold.py` — the precedent; unchanged.
- `api/cotraining/adapters/db/grants.py` — read by `ct_api` today for every table the reader uses; unchanged (no grant, no migration).
- `api/tests/test_openapi_auth.py:40` — covers `/v1/admin/` by `HIDDEN_PREFIX`; unchanged.
- `api/tests/http/test_admin_routes.py:93` builds its own container through `container_for`; it gets `metrics=None`, and the 404-without-claim check runs before the 503, so it holds.
- Parallel slice `wp10-metrics-analytics` edits `app/ports.py`, `composition.py`, `settings.py`, `tests/test_settings.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md`; not changed here beyond this slice's appends; the integrator keeps both sides at landing.

## Simplest Version Considered

The smallest change: one route that runs the SQL inline in the handler and returns a dict, and no crash code at all. This plan adds (1) a port, service and pure domain fold, because the admin and legal-hold code keep SQL behind ports and the domain fold makes the rate rules unit-testable without Postgres; (2) the crash port, no-op adapter and middleware, because the task requires the port when Q-P8 is open and a closed event shape now prevents a leak design later; (3) two settings keys, because LIT001 rejects the 28 and 7 literals elsewhere.

## Implementation Checklist

### [ ] Phase 1: Domain, ports, settings

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `metrics_survival_days: int = 28` (comment: BRIEF.md:385 week-4 survival) and `metrics_renewal_window_days: int = 7` (comment: BRIEF.md:389 renewal window) to `api/cotraining/settings.py` next to `rescue_window_hours` (:58-59).
  - Why: research §Evidence settings.py:58-59 and `tools/scan.py` LIT001.
  - Success: `Settings().metrics_survival_days == 28`, `...renewal_window_days == 7`.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py` after Step 1.2.
- [ ] Step 1.2: Add both keys to the expected table in `api/tests/test_settings.py` (beside `rescue_window_hours`, :23) as `(int, 28)` and `(int, 7)`.
  - Why: research §Implementation impact.
  - Success: test passes.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`.
- [ ] Step 1.3: Create `api/cotraining/domain/metrics.py`: `MetricCounts` (frozen dataclass, all `int`: `weeks_past_planning`, `verified_or_rescued_originals`, `weeks_succeeded`, `weeks_failed`, `pacts_old_enough`, `pacts_survived`, `invites_issued`, `invites_accepted`, `verified_with_times`, `verified_by_partner`, `verified_auto`, `missed_originals`, `rescued_originals`, `completed_pacts_past_window`, `renewed_in_window`; plus `median_verify_seconds: float | None`); `Metric` (frozen: `available: bool`, `rate: float | None`, `numerator: int | None`, `denominator: int | None`, `basis: str`, `reason: str | None`); `BetaMetrics` (frozen: `as_of: datetime`, one `Metric` per row of research §The metrics table — `verified_sessions_per_pact_week`, `pact_week_success_rate`, `week4_pact_survival`, `invite_conversion`, `rescue_rate`, `renewal_rate`, `nudge_conversion`, `snap_set_completion` — and `median_time_to_verify_seconds: float | None`, `verify_partner_count: int`, `verify_auto_count: int`); `ratio(n, d)` returns `None` when `d == 0`, else `n / d`; `fold(counts, as_of) -> BetaMetrics` builds each metric, with `nudge_conversion` `available=False, reason="needs push"` and `snap_set_completion` `available=False, reason="needs snaps (WP4)"`; `basis` strings are module constants (e.g. survival: `"approximate: last member left_at stands in for the pact end"`; invites: `"issued counts as sent"`). No clock, no random, no IO.
  - Why: research §Selected Approach (metrics table, pure fold), user requirement "counts and rates only".
  - Success: module imports with no `datetime.now`, `random` or DB import; scan passes.
  - Validation: `uv run --directory services/api python -m tools.scan` (via check.mjs scan step) and Step 1.4.
- [ ] Step 1.4: Create `api/tests/domain/test_metrics.py`: `ratio` with zero denominator is `None`; `fold` on all-zero counts gives every available metric `rate is None`; `fold` on synthetic counts gives exact rates (e.g. 3/4 = 0.75); nudge and snap metrics are `available is False` with their reasons; every field of `BetaMetrics` and `Metric` is one of `int | float | bool | datetime | None` or a `basis`/`reason` string drawn from the module's constant set (asserts no free text can enter).
  - Why: research §Implementation impact, user requirement "never personal data".
  - Success: tests pass.
  - Validation: `uv run --directory services/api pytest tests/domain/test_metrics.py`.
- [ ] Step 1.5: Append to `api/cotraining/app/ports.py`: `class MetricsReader(Protocol)`: `async def counts(self, *, as_of: datetime, survival_days: int, renewal_window_days: int) -> MetricCounts`; `@dataclass(frozen=True) class CrashEvent`: `component: str`, `exception_type: str`, `route: str | None`, `occurred_at: datetime`, `release: str` (exactly these five fields, docstring states what it must never carry); `class CrashReporter(Protocol)`: `def report(self, event: CrashEvent) -> None`.
  - Why: research §Selected Approach, §Crash reporting.
  - Success: mypy strict passes; no change to `UnitOfWork`.
  - Validation: `uv run --directory services/api mypy`.

### [ ] Phase 2: Adapters and service

<!-- parallelizable: false -->

- [ ] Step 2.1: Create `api/cotraining/adapters/db/metrics.py`: `SqlMetricsReader(engine: AsyncEngine)`; `counts()` opens one `async with self._engine.connect()` and runs plain `text()` aggregates with `bindparams` (`as_of`, `survival_days`, `renewal_window_days`; intervals built as `make_interval(days => :d)`), selecting only `count(*)`, `count(*) FILTER (...)` and `percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM verified_at - ended_at))`, per research §The metrics definitions: weeks past planning `pact_weeks.status IN ('locked','succeeded','failed')`; verified/rescued originals `planned_sessions.status IN ('verified','rescued') AND rescue_of IS NULL`; succeeded/failed weeks; survival over pacts with `activated_at <= :as_of - survival` (survived = status not `ended`, or `ended` with `max(pact_members.left_at) >= activated_at + survival`); invites issued/accepted (`accepted_at IS NOT NULL`); verified with both times, partner/auto by `verdict_source`; missed/rescued originals (`rescue_of IS NULL`); completed pacts with `ends_at + window <= :as_of`, renewed where `renewed_at <= ends_at + window`. Returns `MetricCounts`. No column outside `ct_api`'s grants, no id/text column selected.
  - Why: research §Selected Approach and §Evidence grants; pattern `adapters/legal_hold.py:30-66`.
  - Success: mypy passes; Step 4.1 DB tests pass.
  - Validation: `uv run --directory services/api pytest tests/db/test_metrics_store.py` with compose Postgres.
- [ ] Step 2.2: Create `api/cotraining/app/metrics/__init__.py` and `api/cotraining/app/metrics/service.py`: `MetricsService(reader: MetricsReader, clock: Clock, survival_days: int, renewal_window_days: int)`; `async def read(self) -> BetaMetrics` takes `as_of = clock.now()`, calls `reader.counts(...)`, returns `fold(counts, as_of)`. Use the existing clock port type the other services take (as in `composition.py` `build_container`). No DB import.
  - Why: research §Implementation impact.
  - Success: mypy passes; Step 2.3 passes.
  - Validation: Step 2.3.
- [ ] Step 2.3: Create `api/tests/app/test_metrics_service.py`: a fake `MetricsReader` recording its arguments; a fixed clock; `read()` passes `as_of` = the clock instant and the two windows, and returns `fold` of the fake counts.
  - Why: research §Implementation impact.
  - Success: passes.
  - Validation: `uv run --directory services/api pytest tests/app/test_metrics_service.py`.
- [ ] Step 2.4: Create `api/cotraining/adapters/crash.py`: `class NoopCrashReporter` with `report(self, event: CrashEvent) -> None` that does nothing (docstring: Q-P8 open, no provider, no network).
  - Why: user requirement (Q-P8 open branch).
  - Success: satisfies `CrashReporter` under mypy.
  - Validation: Step 3.6.
- [ ] Step 2.5: Create `api/cotraining/http/crash.py`: `CrashReportMiddleware` as a pure ASGI middleware (`__init__(self, app, reporter: CrashReporter, release: str, now: Callable[[], datetime])`); for `scope["type"] == "http"` it awaits the inner app inside `try`; on `Exception` it builds `CrashEvent(component="api", exception_type=type(exc).__name__, route=<scope["route"].path if a matched route is in scope, else None>, occurred_at=now(), release=release)`, calls `reporter.report` inside its own `try/except Exception: pass`, then re-raises the original exception. Never reads `scope["path"]`, query string, headers or body.
  - Why: research §Crash reporting.
  - Success: Step 3.6 tests pass.
  - Validation: Step 3.6.

### [ ] Phase 3: HTTP and composition

<!-- parallelizable: false -->

- [ ] Step 3.1: In `api/cotraining/http/admin.py` add response models `MetricResponse` (`available`, `rate`, `numerator`, `denominator`, `basis`, `reason`) and `AdminMetricsResponse` (`as_of` plus one `MetricResponse` per metric, `median_time_to_verify_seconds`, `verify_partner_count`, `verify_auto_count`), both `model_config = ConfigDict(extra="forbid")` if the existing admin models use it (follow `AdminReportResponse`, :37-52), and `GET /metrics` on the existing router (`operation_id="getAdminMetrics"`, `tags` as the other admin routes), which reads `container.metrics`, raises the existing `ServiceUnavailable` path (503) when it is `None`, else maps `await service.read()` to the response.
  - Why: user requirement (admin claim and token); research §Evidence admin.py:23-31, composition.py:41-42,67-76.
  - Success: route in schema under `/v1/admin/metrics`; 404 without claim (router dependency).
  - Validation: Step 3.5.
- [ ] Step 3.2: In `api/cotraining/composition.py` add `metrics: MetricsService | None = None` as a trailing optional field of `Container` (after `exports`), construct `MetricsService(SqlMetricsReader(engine), clock, settings.metrics_survival_days, settings.metrics_renewal_window_days)` in `build_container`, and add `def crash_reporter() -> CrashReporter: return NoopCrashReporter()`.
  - Why: research §Implementation impact; precedent `Container.erasure`.
  - Success: mypy passes; `build_container` returns a container with `metrics` set.
  - Validation: `uv run --directory services/api mypy`.
- [ ] Step 3.3: In `api/cotraining/http/__init__.py` change `create_app(container_provider, crash_reporter: CrashReporter | None = None)`; install `CrashReportMiddleware` with `crash_reporter or NoopCrashReporter()`, `release=VERSION` and a UTC `datetime.now` callable (http layer, outside `domain/`, allowed by scan; if scan forbids it here, take the clock from composition instead); module-level `app = create_app(LazyContainer(), crash_reporter())`; extend the docstring with `/v1/admin/metrics` (W12b) and the crash middleware (no-op until Q-P8).
  - Why: research §Crash reporting, §Implementation impact.
  - Success: existing route tests still pass (default argument keeps every `create_app(lambda: container)` call valid).
  - Validation: `uv run --directory services/api pytest tests/http`.
- [ ] Step 3.4: In `api/tests/http/conftest.py` `container_for` (:91-105) add `metrics=getattr(world, "metrics", None)`; read `api/tests/test_composition.py` and edit it only if it enumerates `Container` fields (expected: no edit).
  - Why: research §Implementation impact.
  - Success: all http tests pass.
  - Validation: `uv run --directory services/api pytest tests/http tests/test_composition.py`.
- [ ] Step 3.5: Edit `api/tests/http/test_admin_routes.py` `ADMIN_ROUTES` (:41-47) to add `("GET", "/v1/admin/metrics")`; create `api/tests/http/test_admin_metrics.py`: no token -> 404 with the shared body; a member (non-admin) token -> 404; admin token with `metrics=None` -> 503; admin token with a `MetricsService` over a fake reader returning synthetic counts -> 200, the body's key set equals the closed expected set exactly (recursively), every leaf is a number, bool, null, an ISO instant or a `basis`/`reason` constant, `nudge_conversion.available is false`, `snap_set_completion.available is false`.
  - Why: user requirement (claim, counts and rates only); research §Evidence test_admin_routes.py.
  - Success: tests pass.
  - Validation: `uv run --directory services/api pytest tests/http/test_admin_routes.py tests/http/test_admin_metrics.py`.
- [ ] Step 3.6: Create `api/tests/test_crash.py`: `NoopCrashReporter().report(...)` returns `None`; an app from `create_app` with a recording reporter and a test-only route that raises `RuntimeError("secret-ish synthetic message")` under a path with an id: the client (`raise_server_exceptions=False`) gets 500, the reporter got exactly one `CrashEvent` with `exception_type == "RuntimeError"`, `route` the template (no concrete id), `component == "api"`, and no field equals or contains the message or the concrete path; `dataclasses.fields(CrashEvent)` names exactly the five fields; a reporter that raises does not change the 500; a request that succeeds reports nothing.
  - Why: research §Crash reporting.
  - Success: tests pass.
  - Validation: `uv run --directory services/api pytest tests/test_crash.py`.

### [ ] Phase 4: Database test

<!-- parallelizable: false -->

- [ ] Step 4.1: Create `api/tests/db/test_metrics_store.py` following `tests/db/test_legal_hold_store.py` and `tests/db/conftest.py` fixtures (migrated to `HEAD_REVISION`, seed as `ct_owner`, read through an engine logged in as `ct_api`): synthetic pacts, members, invites, weeks and sessions (synthetic names only); one case per metric, including: a rescue session row (`rescue_of` set) is not double counted; a pact `ended` with last `left_at` before day 28 is not a survivor and one after is; a pact younger than 28 days is not in the survival denominator; renewed-in-window vs. late renewal; median over partner and auto verdicts; empty database gives zero counts and `median_verify_seconds is None`. If SQLSTATE XX000 on `ct_owner` or a lock error appears, wait a minute, rerun, and note it in the changes log.
  - Why: research §Implementation impact; task DB note.
  - Success: passes against compose Postgres as `ct_api` (proves no missing grant).
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_metrics_store.py` (compose Postgres up; if it cannot be started, record that the test skipped and leave it to `--full`).

### [ ] Phase 5: Contracts and docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Regenerate `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` with `npm run generate -w @cotraining/contracts`.
  - Why: research §Generated and docs (check.mjs fails stale contracts).
  - Success: both files contain `getAdminMetrics`; contracts step in check.mjs passes.
  - Validation: `git -C C:/dev/af-wt/wp10-admin-metrics-crash diff --stat packages/contracts`.
- [ ] Step 5.2: Append to `docs/DECISIONS.md` the section `## W12b decisions (slice wp10-admin-metrics-crash, 2026-12-30)` with the unattended-run intro line and numbered items: 1 route `/v1/admin/metrics` under the admin claim, 503 when unwired; 2 metrics read the projection tables as `ct_api`, not `domain_events` (no grant, no migration; BRIEF.md:392 deviation); 3 each metric's definition (the table from research), rescue originals only; 4 week-4 survival approximation via last `left_at` (VERIFY (David)); 5 invite issued counts as sent (VERIFY (David)); 6 nudge conversion and snap-set completion `available: false`; 7 closed response, counts and rates only; 8 crash port with no-op adapter, closed five-field event; 9 Q-P8 open: provider, region, consent basis, DSN from Key Vault env, default off — VERIFY (David); 10 follow-ups: crash SDK adapter + mobile port after Q-P8, exact counts from the event log, admin rate limit.
  - Why: user requirement (own DECISIONS section, Q-P8 VERIFY).
  - Success: section present with VERIFY (David) on items 4, 5, 9.
  - Validation: `grep -n "wp10-admin-metrics-crash" docs/DECISIONS.md`.
- [ ] Step 5.3: In `services/api/AGENTS.md` add a Metrics and crash bullet after the Trust bullet (:99): the route, the engine-based reader, the closed response, the crash port and its no-op default, no DSN in the repo.
  - Why: research §Generated and docs; CLAUDE.md docs ship with code.
  - Success: bullet present.
  - Validation: `grep -n "admin/metrics" services/api/AGENTS.md`.
- [ ] Step 5.4: Update `docs/RUNBOOK.md` :73 (crash reporting: no-op port in the API, provider not chosen, Q-P8) and :84 (the metrics endpoint exists, admin token required).
  - Why: research §Evidence RUNBOOK.md:73,84.
  - Success: lines no longer say "none yet" without the port.
  - Validation: `grep -n "admin/metrics\|Crash reporting" docs/RUNBOOK.md`.

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation with the slice staged.
  - Commands: `git -C C:/dev/af-wt/wp10-admin-metrics-crash add -A services/api packages/contracts docs` (staging only, never commit), then `node scripts/check.mjs` from the worktree root (must exit 0); also the DB test of Step 4.1 if compose Postgres is reachable.
- [ ] Step 6.2: Fix minor issues inline (ruff, format, mypy, scan findings).
- [ ] Step 6.3: For anything beyond minor (a grant missing for `ct_api`, a scan rule that forbids the middleware clock, contract drift outside this route): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `node scripts/check.mjs` exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification.
- The admin route is hidden and claimed — Command: `uv run --directory services/api pytest tests/http/test_admin_routes.py tests/http/test_admin_metrics.py` — Traces to: user requirement (admin claim and token).
- The response holds only closed keys and numeric/bool/null/instant/constant leaves — Command: `uv run --directory services/api pytest tests/http/test_admin_metrics.py tests/domain/test_metrics.py` — Traces to: user requirement (never personal data).
- Each metric's SQL is correct on synthetic data as `ct_api` — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_metrics_store.py` — Traces to: research §The metrics.
- The crash middleware reports the closed event once and re-raises — Command: `uv run --directory services/api pytest tests/test_crash.py` — Traces to: user requirement (Q-P8 open: port + no-op).
- No migration: `HEAD_REVISION` unchanged — Command: `git -C C:/dev/af-wt/wp10-admin-metrics-crash diff --quiet ea24027 -- services/api/alembic services/api/tests/db/support.py` — Traces to: research §Assumptions.
- No new dependency — Command: `git -C C:/dev/af-wt/wp10-admin-metrics-crash diff --quiet ea24027 -- services/api/pyproject.toml uv.lock package-lock.json` — Traces to: task.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Q-P8 (crash provider, region, consent basis) is decided by David — How to verify: David reads DECISIONS item 9 and records a decision in the platform `delivery/cotraining/decisions/` — Traces to: task ("name Q-P8 as a VERIFY item for David").
- The survival and "issued = sent" approximations are acceptable for the closed beta — How to verify: David reads DECISIONS items 4 and 5 — Traces to: research §Open Decisions.

## Testing

Characterisation first: Steps 3.3-3.4 change `create_app` and `container_for` signatures with defaults only; the full existing `tests/http` and `tests/test_openapi*.py` suites run unchanged before the new tests are added, proving existing behaviour is preserved (500 responses still 500; every route still routed). New unit tests: domain fold (pure), service (fake reader, fixed clock), HTTP (fake reader), crash middleware (recording and failing reporters). DB test against compose Postgres as `ct_api`. Negative controls: in Step 3.5, temporarily drop the route from `ADMIN_ROUTES` and see `test_admin_routes.py` fail, then restore with `git checkout --`; in Step 3.6, temporarily add the exception message to the event and see the no-leak assertion fail, then restore. Record both in the changes log.

Why it was not caught: N/A - change, not a bug.

## Falsifiable Verification

- The route answers only an admin. Fails when: `GET /v1/admin/metrics` without a token or with a member token returns anything but 404 with the shared body.
- The response carries no personal data. Fails when: the response JSON has a key outside the closed set, or a string leaf that is not an ISO instant or a module `basis`/`reason` constant.
- Rescues are not double counted. Fails when: in `test_metrics_store.py` a verified rescue of a missed session raises `verified_or_rescued_originals` by 2.
- Unavailable metrics say so. Fails when: `nudge_conversion.available` or `snap_set_completion.available` is `true` or carries a rate.
- Zero denominators give null. Fails when: an empty database's response has a rate `0` or raises `ZeroDivisionError`.
- Crash events cannot leak. Fails when: `CrashEvent` has a field other than the five, or a recorded event contains the exception message or the concrete request path.
- A crash still answers 500. Fails when: a raising route, or a raising reporter, yields a status other than 500 or a reported event count other than 1.
- No migration and no dependency. Fails when: the two `git diff --quiet ea24027 -- ...` commands exit 1.

## Bug Class and Guard

N/A - change, not a bug; no class fix count or guard applies.

## Risks

- A metric needs a column `ct_api` lacks — Mitigation: the DB test runs as `ct_api`; research checked every grant; if one is missing, stop (Step 6.3), no grant change in this slice.
- `scope["route"]` is not set by this Starlette version — Mitigation: fall back to `None` for `route` (never `scope["path"]`); the test asserts no concrete path in the event, not that a template is present, if the version lacks it (note in changes log).
- A middleware that swallows exceptions changes 500 behaviour — Mitigation: re-raise always; Step 3.6 asserts the 500.
- Shared compose Postgres with parallel slices (XX000, lock errors) — Mitigation: wait a minute and rerun; note in the changes log.
- Rebase conflicts with `wp10-metrics-analytics` in `ports.py`, `composition.py`, `settings.py`, `test_settings.py`, AGENTS.md, DECISIONS.md — Mitigation: append-only edits; integrator keeps both sides.
- The datetime-now callable in `http/__init__.py` trips a clock scan rule — Mitigation: take the clock from composition's existing clock factory instead (Step 3.3 fallback).

## Open Decisions (resolve before implementing)

- Q-P8 crash provider, region and consent basis (VERIFY, David) — Recommended: keep the no-op adapter for now; decide Sentry EU, another EU provider or none at the beta gate with fabrik-privacy. Impact if deferred: AC-10.2 "crash reporting works" stays unmet; nothing else blocks. Assumed for this run: Q-P8 open, port only.
- Survival approximation (last `left_at` as pact end) and "issued counts as sent" for invites (VERIFY, David) — Recommended: accept for the closed beta. Impact if deferred: none for the build; exact numbers need an event-log read function and a migration later.
- Metrics are all-time, not windowed by date range — Recommended: all-time for the closed beta (assumed). Impact if deferred: a `since` query parameter can be added later without breaking the response.

## Out of Scope

- A crash SDK (e.g. Sentry) adapter and its DSN handling — Reason: Q-P8 open, no new dependency, no network; named follow-up after David decides.
- Mobile crash capture and a mobile/web admin metrics screen — Reason: research Alternative D; parallel mobile slices; not in AC-10.2's API side.
- Analytics events, PostHog adapter, pseudonymised user id — Reason: sibling slice `wp10-metrics-analytics`.
- Nudge conversion and snap-set completion values — Reason: need push (D6) and WP4 snaps; reported `available: false`.
- Exact metrics from `domain_events` and any migration or grant change — Reason: research Alternative B; security-surface change for a human.
- Rate limiting the admin routes — Reason: follow-up already named at DECISIONS.md:813.
- `infra/`, `scripts/spikes/`, deploy, az, gh, eas, git remote — Reason: task bounds (D6).
