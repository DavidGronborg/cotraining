<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: implement:wp9-report-block-admin -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: implement:wp9-report-block-admin -->
# Changes: wp9-report-block-admin (reports, blocks, admin claim, legal_hold, screens 23 and 25)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-report-block-admin-plan.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp9-report-block-admin-research.md`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended wf-wave run; no pause was asked for)
**Worktree:** `C:/dev/af-wt/wp9-report-block-admin`, branch `run/wp9-report-block-admin`, base 313dd99
**Verification source:** the repository's `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`)
**Rework round 2:** 2026-12-28, work list `.rpi-tracking/reviews/2026-12-28/wp9-report-block-admin-review.md` (2 Major, 11 Minor); see `## Rework 2`.

## Summary

AC-9.1 for the surfaces that exist before the WP4 gate, on migration 0009. A member reports the pact partner (`profile`) or a partner's checked-in manual session (`session`) through `POST /v1/reports`; the report lands in the admin queue with `due_at` 24 hours later and an `overdue` flag computed on read. `target_kind` is a closed, widenable list: snap and chat targets are named as a follow-up and no code for them exists (D6). `POST /v1/pacts/{pact_id}/block` is one command with one `user_blocked` event: the landed `Leave` ends the pact, the `blocks` row is written, each live session ends `missed` with the new reason `pact_ended` (new planned-session command `EndForPact`), and no outbox row is written, so the partner is never told. A blocked pair cannot accept each other's invite. The admin claim is an `adm: true` access token for `admin_token_minutes` (15) with no refresh, issued by `POST /v1/auth/admin/sign-in` to an allow-listed Apple or Google subject (`COTRAINING_ADMIN_SUBJECTS`, no value in any file); every `/v1/admin` route answers 404 without it. `legal_holds` freezes a report's target, place and release as events. Mobile: screen 23 (inline Report and Block on the pact profile's partner row, Report on the verify view's partner session) and screen 25 (`/admin/reports`, hidden, admin token in memory only), da and en copy, the a11y helper in every new screen and panel test. Docs: `services/api/AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` "W10 decisions (slice wp9-report-block-admin, 2026-12-28)". Rework 2 (review round 1): a member sign-out now clears the admin token; a member who blocks first can still report the person blocked (API through the `blocks` row, mobile through a done state that keeps the profile until Done); the week recap no longer counts a block's end as a miss; `getReport` dropped; tests added for the shared hold, the admin command errors, a paused pact and a partner who left; mobile negative controls recorded.

## Changes

### Added

API:

- `services/api/alembic/versions/0009_reports_blocks.py` — revision 0009 (down 0008): `reports`, `blocks`, `legal_holds` (owned by `ct_owner`, literal grants), `ck_planned_sessions_missed_reason` widened with `pact_ended`; the downgrade refuses while any trust row or `pact_ended` session exists.
- `services/api/cotraining/domain/trust.py` — pure code lists (`ReportTargetKind`, `ReportReason`, `ReportStatus`, `ReportOutcome`, `HoldSubjectKind`), `due_at`, `is_overdue`.
- `services/api/cotraining/app/trust/__init__.py`, `model.py`, `commands.py` — `ReportService.file`, `AdminService` (queue, get, close, place and release a hold), views, `TrustConflict`, `ReportTargetNotFound`, `ReportNotFound`, `AdminNotFound`, `AdminToken`.
- `services/api/cotraining/adapters/db/trust.py` — `SqlTrustStore` (text SQL; duplicates by `ON CONFLICT DO NOTHING`, never a unique violation).
- `services/api/cotraining/http/reports.py` — `POST /v1/reports` (202, 404, 422; `extra="forbid"`).
- `services/api/cotraining/http/admin.py` — `/v1/admin/reports`, `/{report_id}`, `/close`, `/legal-hold`, `/legal-hold/release`, every one behind `require_admin`.
- Tests: `tests/domain/test_trust.py`, `tests/app/trust_support.py`, `tests/app/test_trust_commands.py`, `tests/http/test_report_routes.py`, `tests/http/test_admin_routes.py`, `tests/db/test_reports_migration.py`, `tests/db/test_trust_store.py`, `tests/db/test_trust_events.py`.

Mobile:

- `apps/mobile/lib/api/report.ts`, `report.test.ts` — `fileReport`, `REPORT_REASONS`, `reportErrorKind`.
- `apps/mobile/lib/api/admin.ts`, `admin.test.ts` — `adminSignIn`, `listReports`, `getReport`, `closeReport`, `placeHold`, `releaseHold`, `adminErrorKind`, shape guards.
- `apps/mobile/lib/auth/admin-session.ts`, `admin-session.test.ts` — the admin token in a zustand store, memory only, `validAdminToken(state, now)`.
- `apps/mobile/features/report/ReportPanel.tsx`, `BlockPanel.tsx`, `queries.ts`, `ReportPanel.test.tsx`, `BlockPanel.test.tsx` — screen 23.
- `apps/mobile/features/admin/AdminReportsScreen.tsx`, `queries.ts`, `AdminReportsScreen.test.tsx` — screen 25.
- `apps/mobile/app/admin/reports.tsx` — the hidden route (re-export only).

Tracking:

- `.rpi-tracking/changes/2026-12-28/wp9-report-block-admin-changes.md` — this log.

### Modified

API:

- `services/api/cotraining/domain/planned_session.py` — `SessionMissedReason.PACT_ENDED`, `SessionCommandKind.END_FOR_PACT`, command `EndForPact`, rule `_end_for_pact`, one cell per status (`live` allows, `verified`, `missed`, `rescued` terminal, the rest illegal).
- `services/api/cotraining/settings.py` — `report_review_hours = 24`, `admin_token_minutes = 15`.
- `services/api/cotraining/app/ports.py` — `UnitOfWork.trust`, `PlanningStore.live_sessions_of`, `AdminTokenIssuer`, `ReportRecord`, `BlockRecord`, `LegalHoldRecord`, `TrustStore`.
- `services/api/cotraining/app/events.py` — `_HandlerView.trust`.
- `services/api/cotraining/app/pact/commands.py` — `PactService.block`; `accept_invite` refuses a blocked pair (`InviteNotFound`).
- `services/api/cotraining/app/pact/model.py` — `PactHandlerCode.NO_PARTNER`.
- `services/api/cotraining/app/identity/commands.py` — `IdentityService.admin_sign_in`; optional `admin_tokens`, `admin_subjects` constructor arguments (empty by default: admin sign-in is 404).
- `services/api/cotraining/adapters/auth/jwt_tokens.py` — `issue_admin`, `verify_admin`, `admin_lifetime_seconds`; `verify` refuses a token carrying the admin claim; a non-true claim is invalid.
- `services/api/cotraining/adapters/auth/config.py` — `ADMIN_SUBJECTS_ENV`, `admin_subjects()` (malformed entries logged by count only).
- `services/api/cotraining/adapters/db/grants.py` — the three tables' role matrix.
- `services/api/cotraining/adapters/db/planning.py` — `live_sessions_of` (`FOR UPDATE OF s`).
- `services/api/cotraining/adapters/db/uow.py` — `trust` property.
- `services/api/cotraining/composition.py` — `Container.reports`, `Container.admin`; the admin issuer and allow-list wired into `IdentityService`.
- `services/api/cotraining/http/deps.py` — `require_admin` (404 with the shared body), `AdminUser`.
- `services/api/cotraining/http/pacts.py` — `POST /v1/pacts/{pact_id}/block` (204, behind `require_member`).
- `services/api/cotraining/http/auth.py` — `POST /v1/auth/admin/sign-in` (`AdminSignIn`, `AdminTokenResponse`, `no-store`).
- `services/api/cotraining/http/__init__.py` — includes `reports.router` and `admin.router`.
- `services/api/tests/fakes.py` — `InMemoryTrustStore`, `TrustTables`, `InMemoryPlanningStore.live_sessions_of`, `FakeUnitOfWork.trust` with snapshot and rollback.
- `services/api/tests/app/pact_support.py`, `planning_support.py`, `stats_support.py` — the shared `trust_store`.
- `services/api/tests/app/identity_support.py` — `admin_subjects` field; the service wired with the admin issuer.
- `services/api/tests/app/test_pact_commands.py` — characterisation test (Step 1.1) and the block and blocked-pair tests.
- `services/api/tests/app/test_identity_commands.py` — admin sign-in, every miss one 404, a dev token never admin.
- `services/api/tests/app/test_stats_mapper.py` — the trust event types map to no fact.
- `services/api/tests/auth/test_jwt_tokens.py`, `tests/auth/test_config.py` — the admin claim and the allow-list.
- `services/api/tests/domain/test_planned_session.py`, `machine_samples.py`, `test_state_machine_tables.py` — `EndForPact` cells (pinned table, 80 pairs, 168 in all).
- `services/api/tests/http/conftest.py` — the container gains `reports` and `admin`.
- `services/api/tests/http/test_pact_membership.py` — `MEMBER_ROUTES` gains the block route.
- `services/api/tests/http/test_pact_routes.py` — the block route.
- `services/api/tests/test_openapi_auth.py` — `PUBLIC` gains the admin sign-in; `HIDDEN_PREFIX` (`/v1/admin/` expects 404, not 401).
- `services/api/tests/test_settings.py` — 90 keys.
- `services/api/tests/db/test_migration_admin.py` — `TRUST_TABLES`, the 0009 stripped-grant case, head 0009.
- `services/api/tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py` — the head assertion reads `0009`.
- `services/api/AGENTS.md` — the Trust conventions bullet and the `COTRAINING_ADMIN_SUBJECTS` row.

Contract (regenerated, never hand-edited):

- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — `npm run generate -w @cotraining/contracts`.

Mobile:

- `apps/mobile/lib/api/pact.ts`, `pact.test.ts` — `blockPartner`.
- `apps/mobile/features/pact/PactProfileScreen.tsx`, `.test.tsx` — Report and Block on the partner's row; the read-only assertions now expect exactly those two buttons; four new cases.
- `apps/mobile/features/verify/VerifyScreen.tsx`, `.test.tsx` — Report on the partner's checked-in session; three new cases.
- `apps/mobile/app/_layout.tsx` — `admin/reports` under the signed-in guard.
- `apps/mobile/features/auth/routes.test.tsx` — `/admin/reports` unreachable signed out; signed in it opens on the admin sign-in.
- `apps/mobile/lib/i18n/da.ts`, `en.ts` — blocks `report`, `block`, `admin`.
- `apps/mobile/lib/testing/fixtures.ts` — `adminReport()`.
- `apps/mobile/AGENTS.md` — `features/report`, `features/admin`, `lib/api`, `lib/auth` rows and the screen 23 and 25 convention.

Repository:

- `docs/DECISIONS.md` — `## W10 decisions (slice wp9-report-block-admin, 2026-12-28)`, decisions 1 to 13 and the follow-ups.
- `scripts/secret-scan.mjs` — one `value` allowlist entry (see Additional or Deviating Changes).

### Removed

- None.

## Validation

### Phase 1: Characterisation and domain

- `uv run --directory services/api pytest tests/domain tests/app tests/auth tests/http` at 313dd99, before any change — pass, 1433 passed (the characterisation baseline).
- `uv run --directory services/api pytest tests/app/test_pact_commands.py` with the new characterisation test `test_characterisation_leave_leaves_a_live_session_live` at 313dd99 code — pass.
- `uv run --directory services/api pytest tests/domain tests/test_settings.py` — first run 1 failed (`test_the_five_machines_have_160_pairs`: the pair count is pinned; renamed `..._168_pairs`, 35 + 8 + 80 + 20 + 25), then pass.

### Phase 2: Migration 0009 and the store

- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_reports_migration.py` — pass, 8 passed (owner, no free-text column, constraints, least privilege, downgrade to 0008 and up, three refusing downgrades).
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_trust_store.py` — pass, 4 passed.
- Postgres: 127.0.0.1:4711 did not answer at the start, so this run started only postgres (`docker compose -f infra/compose.yaml up -d --wait postgres`, project `cotraining`); it is left running for the other slices of the wave, and no `down -v` was run. No `SQLSTATE XX000` (concurrent ct_owner password) was met in this run.

### Phase 3: Commands

- `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/app/test_stats_mapper.py` — pass (first run: one test used `outbox.rows()`, a property; fixed).
- `uv run --directory services/api pytest tests/app/test_pact_commands.py` — pass, 34 passed.

### Phase 4: Admin claim and sign-in

- `uv run --directory services/api pytest tests/auth tests/app/test_identity_commands.py` — pass.

### Phase 5: HTTP and contract

- `uv run --directory services/api pytest tests/http tests/test_openapi_auth.py` — pass.
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_trust_events.py` — pass, 4 passed (each command one event, ids-only payloads, refusals none; the block's rows commit or roll back together under a fault injected after the block insert; the admin sign-in event).
- `npm run generate -w @cotraining/contracts` then `npm run check -w @cotraining/contracts` — pass ("committed client is current and type-checks").
- `uv run --directory services/api ruff check`, `ruff format --check`, `mypy` — pass after line-length and one `no-untyped-call` fix in the new tests.

### Phase 6: Mobile

- `npm run typecheck -w @cotraining/mobile` — pass.
- `npm run lint -w @cotraining/mobile` — pass (zero warnings).
- `npm test -w @cotraining/mobile` — pass, 91 suites, 1411 tests (the catalogue parity and use test, `modal-guard`, `no-async-storage` and the Settings negative control included). First runs: the profile's two "read-only: no button" assertions failed as expected once Report and Block were mounted (now they expect exactly those two); the admin route test first used a cold-start deep link, which the guards drop while the session loads, as for every route (now it navigates once signed in).

### Phase 7: Docs and validation

- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db` — pass, 225 passed, no skip.
- Negative controls (Step 7.3), run by a script that patches one line, runs the named tests, restores the file from its bytes and checks the sha256 is back, then reruns green:
  - (a) `PactService.block` without `update_pact` (the blocked partner's pact stays active) — `tests/app/test_pact_commands.py::test_block_ends_the_pact_silently_and_writes_one_event` FAILED; restored, rerun pass.
  - (b) `ReportService.file` without `insert_report` (a report with no admin queue entry) — `tests/app/test_trust_commands.py::test_a_profile_report_on_the_partner_lands_in_the_queue` FAILED; restored, rerun pass.
  - (c) `require_admin` accepting a member token (`verify` for `verify_admin`) — `tests/http/test_admin_routes.py::test_admin_route_answers_404_without_the_claim[GET /v1/admin/reports]`, `[POST /v1/admin/reports/{report_id}/close]` and `test_an_admin_token_works_and_is_not_a_member_token` FAILED (the other three routes still answer 404 to a member token by accident: a random report id is not found); restored, rerun pass.
  - (d) `PactService.block` without the `EndForPact` loop (the live session stays live) — `tests/app/test_pact_commands.py::test_block_ends_a_live_session_as_pact_ended` FAILED; restored, rerun pass.
  - (e) `accept_invite` without the `blocked_between` check — `tests/app/test_pact_commands.py::test_a_blocked_pair_cannot_form_a_new_pact` FAILED; restored, rerun pass.
  - Also in-suite: `test_enumeration_flags_an_admin_route_without_the_claim_check` (a `/v1/admin/probe` guarded by the member token alone is reported by the structural and the behavioural check).
- `git -C C:/dev/af-wt/wp9-report-block-admin add -A`, then `node scripts/secret-scan.mjs` — first run 2 findings (see Additional or Deviating Changes), then 0 findings.
- `node scripts/check.mjs` with the slice staged (this log not yet written) — pass, exit 0: "all 18 steps ok (--fast)": secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1947 passed, the database tests included against the compose postgres), scan, contracts, mobile lint, mobile typecheck, mobile test (91 suites, 1411 tests), web lint, web typecheck, web test, web build.
- This log staged afterwards, `node scripts/secret-scan.mjs` — pass, 0 findings.

### Manual verification (pending human)

- The da report reasons and the da block confirmation read naturally — How to verify: read the `report` and `block` blocks of `apps/mobile/lib/i18n/da.ts` (the reasons await David's and counsel's read, UX-SPEC [C2]) — Status: **pending human verification**
- The five negative controls are recorded with their failing test names — How to verify: read "Phase 7" above — Status: **pending human verification**
- `COTRAINING_ADMIN_SUBJECTS` carries no value in any file — How to verify: `git -C C:/dev/af-wt/wp9-report-block-admin grep -n "COTRAINING_ADMIN_SUBJECTS"` shows only the name (implementer's run: `config.py`, `AGENTS.md`, `DECISIONS.md`, tests that set synthetic subjects through `monkeypatch`) — Status: **pending human verification**
- The block-then-report flow reads well on a device: after Block, the done line, Report beside it, then Done to Today (and the da words `block.done`, `block.finish`) — How to verify: on a dev build with two synthetic users, block from the pact profile, report, press Done — Status: **pending human verification**

## Rework 2

Work list: the round-1 review log's open findings. Every Major is fixed; every Minor is fixed or, where the review itself calls it a documented deviation, kept and named.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT20) | `apps/mobile/lib/auth/session.ts`, `apps/mobile/lib/auth/session.test.ts`, `apps/mobile/lib/auth/admin-session.ts` (comment), `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` (W10 decision 13, new 15) | `createSessionStore` subscribes to its own store and clears `useAdminSession` on every step out of `signed-in` (sign-out, refused refresh, expired session). Three tests: sign-out clears it, a refused refresh clears it, staying signed in keeps it. |
| F-M2 (RT23; RT2, RT21) | `services/api/cotraining/app/ports.py` (`TrustStore.find_block`), `adapters/db/trust.py`, `tests/fakes.py`, `app/trust/commands.py` (`_profile_pact` and module doc), `tests/app/test_trust_commands.py`, `tests/http/test_report_routes.py`, `tests/db/test_trust_store.py`; `apps/mobile/features/report/BlockPanel.tsx`, `queries.ts`, `BlockPanel.test.tsx`, `features/pact/PactProfileScreen.test.tsx`, `lib/i18n/da.ts`, `en.ts` (`block.done`, `block.finish`); `services/api/AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` (decisions 3, 13, new 14) | Option (a). A profile report also resolves through the reporter's own `blocks` row (one direction) and is filed under the pact the block ended. On mobile the block no longer reads the pacts list at once: a done line ("Blocked. … You can still report …") replaces the panel with Done; the Report beside it stays usable; Done (or unmounting) reads the pacts list again, Done goes to Today. Round trip tested at the service, the HTTP route and the profile screen. |
| F-m1 (RT28, RT5) | `services/api/cotraining/app/stats/service.py`, `tests/app/test_stats_service.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` (new 16) | `week_recap` leaves `missed` sessions with `missed_reason = pact_ended` out of `missed`. |
| F-m2 (RT24) | `apps/mobile/lib/api/admin.ts` (header), `apps/mobile/lib/api/admin.test.ts` | The server answers a gone report with the same shared 404 as a missing claim (ARCHITECTURE 6), so the app cannot tell them apart: the comment now says so, and a test pins that both read `signed-out`. Behaviour unchanged. |
| F-m3 (RT27) | `apps/mobile/lib/api/admin.ts`, `apps/mobile/lib/api/admin.test.ts`, `docs/DECISIONS.md` (follow-ups) | `getReport` removed (no caller); named as a follow-up for when a screen needs the single-report read. |
| F-m4 (RT4, RT25) | `services/api/tests/app/test_trust_commands.py` | `test_two_reports_on_one_target_share_its_hold`: a second report on a held target reads On hold, cannot hold again (409 `hold_active`), and releasing from it releases the first report's hold; the event carries the one `hold_id`. Behaviour as W10 decision 11. |
| F-m5 (RT6) | none | Documented deviation kept (W10 decision 10): paging stays a follow-up, listed in Release Summary. |
| F-m6 (RT9) | `apps/mobile/features/admin/AdminReportsScreen.test.tsx` | A 409, a 500 and no network on a command each show the command-error line once on the row, keep the admin token and read the queue again. |
| F-m7 (RT10) | this log (Rework 2 validation) | Three mobile negative controls recorded below, each failing named mobile tests. |
| F-m8 (RT11) | `apps/mobile/features/pact/PactProfileScreen.test.tsx` | A paused pact with a partner offers Report and Block. |
| F-m9 (RT12) | `apps/mobile/features/pact/PactProfileScreen.test.tsx` | The partner-who-left case also asserts no `block-open` and no safety container. |
| F-m10 | as F-M2 | Closed with F-M2. |
| F-m11 | as F-M1 | Closed with F-M1. |

No path dirty at the start of this round was restored, reverted or deleted; no stray path found.

### Rework 2 validation

- `npm test -w @cotraining/mobile -- lib/auth features/report features/pact/PactProfileScreen features/admin lib/api/admin` — pass (lib/auth 12 suites, 93 tests after the F-M1 tests; report and profile 3 suites, 47 tests; admin 2 suites, 18 tests).
- `uv run --directory services/api pytest tests/app tests/http/test_report_routes.py` — pass; `tests/app/test_stats_service.py` — pass.
- `uv run --directory services/api ruff check`, `ruff format --check`, `mypy` — pass. `npm run lint -w @cotraining/mobile` — first run 1 error (`react-hooks/refs`: a ref written during render in `BlockPanel`); the unmount read moved into an effect over a stable `useLeaveBlockedPact` callback; then pass. `npm run typecheck -w @cotraining/mobile` — pass.
- Negative controls (script in the session scratchpad: patch one line, run the named tests, restore from the saved bytes and check the sha256 is back):
  - (m1) `session.ts` never clears the admin token — `lib/auth/session.test.ts` › "sign-out forgets the admin token, so the next member on the device cannot use it (review F-M1)" and "a session that ends signed out on a refused refresh forgets the admin token too (review F-M1)" FAILED (2 failed, 30 passed); restored.
  - (m2) `BlockPanel` goes to Today on the block's success (the round-1 behaviour) — `BlockPanel.test.tsx` › "Block sends once and says so, keeping the pact until Done (review F-M2)" and `PactProfileScreen.test.tsx` › "block then report: Report stays on the profile after Block and files on the partner (review F-M2)" FAILED (2 failed, 36 passed); restored.
  - (m3) `AdminReportsScreen` without the command-error line — `AdminReportsScreen.test.tsx` › "a command refused with a 409 (the report moved) …", "… with a 500 …", "… with no network …" FAILED (3 failed, 11 passed); restored.
  - (a1) `_profile_pact` without the `find_block` path — `tests/app/test_trust_commands.py::test_block_then_report_files_on_the_pact_the_block_ended` and `tests/http/test_report_routes.py::test_block_then_report_round_trip` FAILED; restored.
  - (a2) `week_recap` counting `pact_ended` as missed — `tests/app/test_stats_service.py::test_the_recap_does_not_count_a_session_a_block_ended_as_missed` FAILED; restored.
- Final, with the slice staged (`git add -A` in the worktree, this log included up to this line): `node scripts/secret-scan.mjs` — pass, 1080 files, 0 findings; `node scripts/check.mjs` — pass, exit 0, "all 18 steps ok (--fast)": pytest 1951 passed (the database tests included, against the compose postgres at 127.0.0.1; no `SQLSTATE XX000` met), contracts ok (no route or schema changed this round, so the generated client is unchanged), mobile lint, typecheck and test (91 suites, 1422 tests), web lint, typecheck, test and build. This log's last edit was staged afterwards and scanned again.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | baseline 1433 passed; `test_characterisation_leave_leaves_a_live_session_live` |
| Step 1.2 | `[x]` | `cotraining/domain/trust.py`, `tests/domain/test_trust.py` |
| Step 1.3 | `[x]` | `EndForPact`, `PACT_ENDED`, table cells and pinned tests |
| Step 1.4 | `[x]` | two settings keys, count 90 |
| Step 2.1 | `[x]` | `0009_reports_blocks.py`, `tests/db/test_reports_migration.py` |
| Step 2.2 | `[x]` | `grants.py`; `tests/db/test_grants.py` passes unchanged |
| Step 2.3 | `[x]` | `app/ports.py` (records, `TrustStore`, `live_sessions_of`, `AdminTokenIssuer`, `UnitOfWork.trust`) |
| Step 2.4 | `[x]` | `adapters/db/trust.py`, `planning.py`, `uow.py`, `tests/fakes.py`, `tests/db/test_trust_store.py` |
| Step 3.1 | `[x]` | `ReportService.file` |
| Step 3.2 | `[x]` | `AdminService` |
| Step 3.3 | `[x]` | `PactService.block` |
| Step 3.4 | `[x]` | `accept_invite` refuses a blocked pair |
| Step 3.5 | `[x]` | `test_the_trust_events_map_to_no_fact` |
| Step 4.1 | `[x]` | `issue_admin`, `verify_admin`; `verify` refuses the claim |
| Step 4.2 | `[x]` | `admin_subjects()` |
| Step 4.3 | `[x]` | `IdentityService.admin_sign_in`, wired in `composition.py` |
| Step 5.1 | `[x]` | `require_admin`, `AdminUser` |
| Step 5.2 | `[x]` | `http/reports.py`, the block route, the admin sign-in route |
| Step 5.3 | `[x]` | `http/admin.py`, both routers included |
| Step 5.4 | `[x]` | `tests/http/test_admin_routes.py`; `tests/test_openapi_auth.py` (see Additional or Deviating Changes) |
| Step 5.5 | `[x]` | contract regenerated; check passes |
| Step 5.6 | `[x]` | `tests/db/test_trust_events.py` |
| Step 6.1 | `[x]` | `report`, `block`, `admin` in da and en |
| Step 6.2 | `[x]` | `lib/api/report.ts`, `admin.ts`, `blockPartner`, their tests |
| Step 6.3 | `[x]` | `lib/auth/admin-session.ts` and test |
| Step 6.4 | `[x]` | `ReportPanel`, `BlockPanel`, `queries.ts` and tests |
| Step 6.5 | `[x]` | mounted on `PactProfileScreen` and `VerifyScreen`; tests extended |
| Step 6.6 | `[x]` | `AdminReportsScreen`, `app/admin/reports.tsx`, `_layout.tsx`, route test |
| Step 7.1 | `[x]` | both AGENTS.md files and DECISIONS W10 |
| Step 7.2 | `[x]` | `tests/db` 225 passed with `COTRAINING_REQUIRE_DB=1` |
| Step 7.3 | `[x]` | five negative controls, above |
| Step 7.4 | `[x]` | staged; `node scripts/check.mjs` (result in Phase 7) |
| Step 7.5 | `[x]` | ruff, format, mypy, eslint, tsc fixes inline |
| Step 7.6 | `[x]` | nothing beyond minor |
| Rework 2: F-M1, F-M2, F-m1 to F-m11 | `[x]` | see `## Rework 2` (F-m5 kept as the documented deviation; F-m10 and F-m11 closed with the Majors) |
| Step 2.5 (added) | `[x]` | the head assertions of eight migration test modules and `test_migration_admin.py` move to 0009 (see Additional or Deviating Changes) |

## Additional or Deviating Changes

- `tests/test_openapi_auth.py`: `unguarded()` expects 404, not 401, for operations under `/v1/admin/` (`HIDDEN_PREFIX`).
  - Reason: the plan's Step 5.4 asked both for "404 for no token" on every admin route and for the existing AC-X8 check (every secured operation answers 401 with no token or a garbage token) to keep holding; they cannot both hold. ARCHITECTURE 6 ("each tested for 404 without the claim") wins for the admin surface; the AC-X8 check keeps its strength there (any other answer than 404, a 200 included, still fails).
  - Trace: Step 5.4.
- Head assertions moved from `"0008"` to `"0009"` in `tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py` (and the test name `test_head_is_0009_...`), `test_stats_migration.py`; `test_migration_admin.py` gains `TRUST_TABLES` and a `0009-without-schema-create` stripped case.
  - Reason: the plan did not list them; every revision's test asserts the head after `upgrade head`. The sibling slice taking 0010 will move the same lines: a merge the integrator resolves.
  - Trace: Step 2.1 (added as Step 2.5).
- `scripts/secret-scan.mjs`: one allowlist `value` entry, `jwt_tokens.py:41-117`, rule `generic-assignment`.
  - Reason: the research log (a predecessor artefact this stage may not edit) cites that file and line range, which the `generic-assignment` rule reads as an assignment once the tracking files are staged with the slice. Precedent: the entries for quoted tracking-log text. The second finding, a variable named `token` holding the admin token result in `IdentityService.admin_sign_in`, was fixed by renaming it `issued`.
  - Trace: Step 7.4.
- The admin queue is unbounded (no `limit`); `TrustStore.queue()` takes no argument.
  - Reason: a limit needs a third settings key or a literal (AC-X1); before real users nothing is filed. Paging is named as a follow-up (DECISIONS W10 decision 10).
  - Trace: Step 2.3.
- A `session` report needs the partner's session to have a check-in (`started_at` set), on top of the visibility rule; the report service applies the planning visibility rule itself rather than calling `PlanningService`.
  - Reason: the task names "a submitted session"; a planned or due session has nothing to report. `PlanningService._visible_session` is private to that service.
  - Trace: Step 3.1.
- Admin calls on mobile do not go through the member session's `authed`.
  - Reason: the admin routes refuse a member token (404) by design, and the admin token has no refresh; `apps/mobile/AGENTS.md` records the exception.
  - Trace: Step 6.2, 6.6.
- `IdentityService` takes `admin_tokens` and `admin_subjects` as optional constructor arguments (default: none, so admin sign-in is 404), so the existing builders and rigs are unchanged.
  - Reason: least change.
  - Trace: Step 4.3.
- `POST /v1/auth/admin/sign-in` answers 404 also when the provider is not configured or unreachable, not 503.
  - Reason: the plan's "any miss 404": the admin surface is not revealed.
  - Trace: Step 5.2.
- Migration landing note for the integrator: this slice keeps `down_revision = "0008"`; the sibling 0010 points at `0009` when it lands second (plan Risks).

## Blockers

None. Every plan step is done, and every round-1 finding is addressed; nothing stopped the run.

## Release Summary

About 95 files: 11 new API modules and test files, 8 new mobile modules with tests and one route, the regenerated contract, three docs, one scanner allowlist entry and this log. Schema: revision 0009 (expand only: three tables, one widened CHECK), never auto-applied to production; its downgrade refuses while trust rows or `pact_ended` sessions exist (recovery path in the revision's docstring and DECISIONS W10 decision 12). Deployment notes: nothing deploys from this slice. Before admin sign-in works anywhere, David sets `COTRAINING_ADMIN_SUBJECTS` in Key Vault and wires it in `infra/` (a follow-up; unset means every admin sign-in answers 404). The report reasons' copy awaits David's and counsel's read. Follow-ups: snap and chat-message report targets and `report_media_viewed` after the WP4 gate; retention and erasure of reports, blocks and holds (wp9-erasure-export-retention); paging the queue (F-m5); a rate limit on `POST /v1/reports`; unblock; recapping an ended pact's open week; a client call for the single-report admin read when a screen needs it (F-m3). Rework 2 adds no migration and no route: 0009 is unchanged; one new store read (`TrustStore.find_block`, a SELECT `ct_api` already holds), two copy keys in da and en (`block.done`, `block.finish`, awaiting the same read as the rest of the report copy).
