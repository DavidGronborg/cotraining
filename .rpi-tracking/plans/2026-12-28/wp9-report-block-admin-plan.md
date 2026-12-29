<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: plan:wp9-report-block-admin -->
# Implementation Plan: wp9-report-block-admin (reports, blocks, admin claim, legal_hold, screens 23 and 25)

**Research:** `.rpi-tracking/research/2026-12-28/wp9-report-block-admin-research.md`
**Date:** 2026-12-28
**Task kind:** new - no report, block, admin or legal_hold code exists at 313dd99 (research Start Gates; STAGE-INPUT taskKind `new`)
Recurrence verdict: DOWN - the class "a partner harm path with no recourse or an admin surface reachable without its claim" goes down because route-enumeration tests answer 404 for every `/v1/admin` route without the claim, and negative-control tests fail a block that leaves the pact active or the live session live, and a report with no queue entry

Run unattended (wf-wave, autonomy `pause`): nobody could be asked, so every Open Decision below is resolved with its recommendation as an assumption the implementer follows, and the af-gate after this stage is where David can overturn any of them. This planner held no Agent tool; the read-only checks the research did not cover (the tick's active-pact filter, the session state-machine table, the stats mapper, `accept_invite`, the auth routes) were read in this context and are cited below.

## Overview

Build AC-9.1 for the pre-WP4 surfaces: a member reports the pact partner (profile) or a session they can see, reports land in an admin queue with a 24-hour review target, a block ends the pact silently and ends a live session, an admin claim on a 15-minute access token gates `/v1/admin`, `legal_holds` freezes a subject, and mobile screens 23 (inline report and block panels) and 25 (hidden admin queue), on migration 0009.

## Objectives

### User Requirements

- "reports, blocks, the admin claim and legal_hold, and screens 23 and 25, per AC-9.1, for the surfaces that exist before the WP4 gate: the profile and the pact partner, and the manual check-in (a submitted session)" — Source: STAGE-INPUT task.
- "Snaps and chat messages do not exist yet (D6): build the report target as an extensible kind so they slot in later, and name them as a follow-up; do not build snap or chat code" — Source: STAGE-INPUT task.
- "Reports land in an admin queue with the 24-hour review target; blocking the partner ends the pact silently as AC-9.1 says" — Source: STAGE-INPUT task; SPEC AC-9.1 (SPEC.md:220) adds "and ends a live session".
- "the admin claim and legal_hold as the spec and data model define" — Source: STAGE-INPUT task; ARCHITECTURE 6 (ARCHITECTURE.md:288-293).
- "Your migration is 0009 ... Expand-contract and reversible, never auto-applied to production" — Source: STAGE-INPUT task; CLAUDE.md non-negotiable 6.
- "Mobile screens follow the closed copy (da/en via the copy catalogue), tokens and shared components, with the a11y helper in each screen test" — Source: STAGE-INPUT task; apps/mobile/AGENTS.md Conventions.
- "node scripts/check.mjs exits 0 with the slice staged; record negative controls in the changes log (a blocked partner's pact still active fails a test; a report without the admin queue entry fails)" — Source: STAGE-INPUT task Verification.
- Bounds: no camera, media capture, push or realtime I/O; synthetic data; no secrets; no deploy, az, gh or eas; no git remote; `infra/` and `scripts/spikes/` untouched — Source: STAGE-INPUT task (D6).

### Derived Objectives

- The report target is a closed but widenable `target_kind` (`profile`, `session`), with no free-text column and ids-only event payloads — Derived from: research §Selected Approach 1 and 3; THREAT-MODEL T13.
- A block writes no outbox row, so the partner is never pushed or told — Derived from: research §Selected Approach 4; UX-SPEC.md:198 ("Mette isn't told why").
- A live session of a blocked pact ends as `missed` with reason `pact_ended` and counts against nobody — Derived from: research Open Decision 1 (recommendation (a)), and the finding that the tick only reads sessions of active pacts (`adapters/db/planning.py:194`), so a live session of an ended pact would otherwise stay `live` for ever.
- An admin token works only on `/v1/admin`, and a member token never does — Derived from: ARCHITECTURE.md:290-291; research §Selected Approach 2.
- A blocked pair cannot form a new pact through an invite — Derived from: research Open Decision 2 (recommendation taken).

## Root Cause and Fix

N/A - new work: there is no defect; the slice adds AC-9.1's report, block and admin surfaces.

## Context

### Files this plan touches

API, add:

- `services/api/alembic/versions/0009_reports_blocks.py` — add: revision `0009`, down `0008`; `reports`, `blocks`, `legal_holds`; widen `ck_planned_sessions_missed_reason`.
- `services/api/cotraining/domain/trust.py` — add: pure enums (`ReportTargetKind`, `ReportReason`, `ReportStatus`, `ReportOutcome`, `HoldSubjectKind`) and `due_at`, `is_overdue`.
- `services/api/cotraining/app/trust/__init__.py`, `services/api/cotraining/app/trust/commands.py`, `services/api/cotraining/app/trust/model.py` — add: `ReportService` (file), `AdminService` (queue, get, close, place and release hold), views and errors.
- `services/api/cotraining/adapters/db/trust.py` — add: `SqlTrustStore`.
- `services/api/cotraining/http/reports.py`, `services/api/cotraining/http/admin.py` — add: routes.
- `services/api/tests/domain/test_trust.py`, `services/api/tests/app/trust_support.py`, `services/api/tests/app/test_trust_commands.py`, `services/api/tests/http/test_report_routes.py`, `services/api/tests/http/test_admin_routes.py`, `services/api/tests/db/test_reports_migration.py`, `services/api/tests/db/test_trust_store.py`, `services/api/tests/db/test_trust_events.py` — add: tests.

API, modify:

- `services/api/cotraining/domain/planned_session.py` — `SessionMissedReason.PACT_ENDED`, command `EndForPact` (kind `end_for_pact`), table cells (`:440-500`).
- `services/api/cotraining/app/ports.py` — records `ReportRecord`, `BlockRecord`, `LegalHoldRecord`; protocol `TrustStore`; `UnitOfWork.trust`; `PlanningStore.live_sessions_of(pact_id)`; `AdminTokenIssuer` protocol.
- `services/api/cotraining/app/pact/commands.py` — `PactService.block` (`:339-393` pattern); `accept_invite` (`:274-299`) refuses a blocked pair.
- `services/api/cotraining/app/identity/commands.py` — `IdentityService.admin_sign_in` (`:203-240` pattern).
- `services/api/cotraining/adapters/auth/jwt_tokens.py` — `issue_admin`, `verify_admin`; `verify` refuses a token with the admin claim (`:41-117`).
- `services/api/cotraining/adapters/auth/config.py` — `ADMIN_SUBJECTS_ENV = "COTRAINING_ADMIN_SUBJECTS"` and its parser (`:14-24` pattern).
- `services/api/cotraining/adapters/db/grants.py` — the three tables' role matrix.
- `services/api/cotraining/adapters/db/planning.py` — `live_sessions_of` query (`:197-199` pattern).
- `services/api/cotraining/adapters/db/uow.py` — `trust` property (`:57-79` pattern).
- `services/api/cotraining/composition.py` — wire `ReportService`, `AdminService`, the admin allow-list (`:53-124`).
- `services/api/cotraining/settings.py` — `report_review_hours = 24`, `admin_token_minutes = 15`.
- `services/api/cotraining/http/deps.py` — `require_admin` (404 without the claim), `AdminUser` alias.
- `services/api/cotraining/http/pacts.py` — `POST /v1/pacts/{pact_id}/block`.
- `services/api/cotraining/http/auth.py` — `POST /v1/auth/admin/sign-in`.
- `services/api/cotraining/http/__init__.py` — include `reports.router`, `admin.router` (`:55-62`).
- `services/api/tests/fakes.py` — fake trust store, `live_sessions_of`, `FakeUnitOfWork.trust` (`:955`).
- `services/api/tests/domain/test_planned_session.py`, `services/api/tests/domain/test_state_machine_tables.py` — `EndForPact` cells.
- `services/api/tests/app/test_pact_commands.py`, `services/api/tests/app/test_identity_commands.py`, `services/api/tests/app/test_stats_mapper.py` — block, blocked-pair accept, admin sign-in, `user_blocked` maps to no fact.
- `services/api/tests/auth/test_jwt_tokens.py`, `services/api/tests/auth/test_config.py` — admin claim, allow-list parse.
- `services/api/tests/http/test_pact_routes.py` — block route.
- `services/api/tests/test_openapi_auth.py` — `PUBLIC` gains the admin sign-in with its reason.
- `services/api/tests/test_settings.py` — key count 88 to 90 (`:125`).
- `services/api/tests/db/test_grants.py` — only if it holds literal expectations beyond `grants.py`.
- `services/api/tests/db/test_pact_events.py` — `user_blocked` database twin (or in `test_trust_events.py`).

Contract, regenerated (never hand-edited):

- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — `npm run generate -w @cotraining/contracts`.

Mobile, add:

- `apps/mobile/lib/api/report.ts`, `apps/mobile/lib/api/report.test.ts` — `fileReport`.
- `apps/mobile/lib/api/admin.ts`, `apps/mobile/lib/api/admin.test.ts` — `adminSignIn`, `listReports`, `closeReport`, `placeHold`, `releaseHold`.
- `apps/mobile/lib/auth/admin-session.ts`, `apps/mobile/lib/auth/admin-session.test.ts` — in-memory admin token store, cleared at expiry, never persisted.
- `apps/mobile/features/report/ReportPanel.tsx`, `apps/mobile/features/report/BlockPanel.tsx`, `apps/mobile/features/report/queries.ts` and their `.test.tsx` / `.test.ts` — screen 23.
- `apps/mobile/features/admin/AdminReportsScreen.tsx`, `apps/mobile/features/admin/AdminReportsScreen.test.tsx`, `apps/mobile/features/admin/queries.ts` — screen 25.
- `apps/mobile/app/admin/reports.tsx` — hidden route.

Mobile, modify:

- `apps/mobile/lib/api/pact.ts`, `apps/mobile/lib/api/pact.test.ts` — `blockPartner`.
- `apps/mobile/features/pact/PactProfileScreen.tsx`, `apps/mobile/features/pact/PactProfileScreen.test.tsx` — mount Report and Block for the partner.
- `apps/mobile/features/verify/VerifyScreen.tsx`, `apps/mobile/features/verify/VerifyScreen.test.tsx` — mount Report for the partner's session.
- `apps/mobile/app/_layout.tsx` — `admin/reports` under the `signedIn` guard (`:38-44`).
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — blocks `report`, `block`, `admin`.
- `apps/mobile/lib/testing/fixtures.ts` — synthetic report rows.

Docs, modify:

- `services/api/AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` — new section `## W10 decisions (slice wp9-report-block-admin, 2026-12-28)`.

Read-only references:

- `services/api/alembic/versions/0008_game_projections.py:1-223` (migration shape), `0006_checkin.py:70-72` (the CHECK being widened).
- `services/api/cotraining/http/deps.py:55-99`, `services/api/tests/http/test_pact_membership.py` (route enumeration pattern).
- `services/api/cotraining/app/checkin/tick.py:123-176`, `services/api/cotraining/app/stats/mapper.py:1-30`, `services/api/cotraining/app/stats/service.py:262-285`.
- `apps/mobile/features/settings/SettingsScreen.test.tsx:261-263` (no report or admin control in Settings), `apps/mobile/components/modal-guard.test.ts`, `apps/mobile/lib/testing/a11y.ts`.
- Platform record (read only): `delivery/cotraining/SPEC.md:220`, `design/ARCHITECTURE.md:288-293`, `design/UX-SPEC.md:112-114,187-215`.

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (repo root) — synthetic data, no secrets, D6, AC-X12 stop list.
- `services/api/AGENTS.md` Boundaries — every state change through `run_command` with exactly one `domain_events` row (AC-X2); payloads carry ids, never text or names; a new command gets a fake test and a database twin; `cotraining.app` imports no SQLAlchemy; migrations import nothing from `cotraining` (`tests/test_alembic_revisions.py:21-37`); time from the injected clock (`tools.scan`, AC-X4); every tunable in `Settings` (AC-X1).
- `apps/mobile/AGENTS.md` Conventions — no `Modal` outside `LiveAwareModal`; tokens only; every control labelled with a 44 pt target; each screen test calls `checkEachTest` and the `lib/testing/a11y.ts` helpers; da and en share keys; API types from `@cotraining/contracts` only; bearer calls through `useSession` `authed`.
- UX-SPEC.md:206 and :215 — destructive actions name the action, state the consequence, never auto-focus destroy; Report, Block, Close are fixed domain labels.
- `fabrik-data` (CLAUDE.md non-negotiable 6) — expand only, a reversible downgrade that refuses while a row would lose meaning.

### External dependencies

- None new. Existing: FastAPI, SQLAlchemy async, Alembic, PyJWT (HS256) in `services/api`; Expo SDK 58, TanStack Query, zustand, i18next in `apps/mobile` (research §External: none consulted).

## Adjacent Code

- `services/api/cotraining/app/pact/commands.py:339-358` (`_transition`) — writes the leaver's `left_at` and one event; unchanged. `PactService.block` repeats its Leave decision inside its own handler because it must also insert the block row and end the live session in the same transaction, and emit `user_blocked` rather than `pact_ended`.
- `services/api/cotraining/app/checkin/tick.py:123-176` and `adapters/db/planning.py:194` — the tick reads only sessions of `active` pacts; unchanged. This is why the block ends the live session itself: after the block nothing else would.
- `services/api/cotraining/app/checkin/commands.py:253-258` (`require_open`) — unchanged; `PactService.block` does not go through the check-in service (the pact is no longer active once the handler sets `ENDED`), it decides `EndForPact` directly on the session state.
- `services/api/cotraining/app/stats/mapper.py:7-10` — maps `session_verified`, `session_missed`, `week_closed`, `pact_completed`; every other type to `None`. Unchanged: `user_blocked` and `report_*` map to `None`, so the pact-ended miss gives no reliability or XP fact. A test pins it.
- `services/api/cotraining/app/stats/service.py:262-285` — a closed week's recap counts `missed` rows; unchanged, because a blocked pact's week never closes (tick filters active pacts). Recorded as a follow-up should an ended pact's open week ever be recapped.
- `services/api/cotraining/adapters/db/planning.py:197-199` (`_HAS_LIVE`) — `is_live` for consent-pause; unchanged. The new `live_sessions_of` returns the rows, with the same join, `FOR UPDATE`.
- `services/api/cotraining/adapters/auth/dev_signin.py:13` — "never an admin claim"; unchanged, and a test asserts a dev-sign-in token fails `verify_admin`.
- `apps/mobile/features/settings/SettingsScreen.tsx` — unchanged; its negative control (`SettingsScreen.test.tsx:261-263`) must keep passing: no report, block or admin control in Settings.
- `apps/mobile/components/LiveAwareModal.tsx` — unchanged; panels are inline, so `modal-guard.test.ts` keeps passing.

## Simplest Version Considered

The smallest change meeting AC-9.1 for these surfaces: `reports` and `blocks` tables, `POST /v1/reports`, a block route that calls the existing `leave`, and an admin list behind the claim. This plan adds to it: (1) ending the live session with a `pact_ended` miss, because AC-9.1 says the block ends it and the tick never would (Adjacent Code); (2) `legal_holds`, because the task names legal_hold and ARCHITECTURE 6 makes the freeze an event; (3) refusing an invite between a blocked pair, because without it the blocked partner can rejoin the blocker at once (research Decision 2); (4) the block in one command with one `user_blocked` event rather than calling `leave`, because two commands would write two events and could leave a block row without an ended pact. Snap, chat and media targets, report erasure and retention are out (Out of Scope).

## Implementation Checklist

### [ ] Phase 1: Characterisation and domain (pure)

<!-- parallelizable: false -->

- [ ] Step 1.1: Characterise before changing: run `uv run --directory services/api pytest tests/domain tests/app tests/auth tests/http -q` and record the pass count in the changes log; add to `services/api/tests/app/test_pact_commands.py` a test that a `leave` on an active pact with a `live` session leaves that session `live` (today's behaviour, the gap the block closes), marked as characterisation.
  - Why: CLAUDE.md non-negotiable 2 (characterisation before change); research Evidence `tick.py:166-176`, `planning.py:194`.
  - Success: suite green; the characterisation test passes at 313dd99 code.
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -q`
- [ ] Step 1.2: Add `services/api/cotraining/domain/trust.py`: `ReportTargetKind` (`profile`, `session`; docstring names `snap`, `chat_message` as later values, no code for them), `ReportReason` (`harassment`, `unsafe`, `other`), `ReportStatus` (`open`, `closed`), `ReportOutcome` (`no_action`, `action_taken`), `HoldSubjectKind` (`report_target`), and pure `due_at(created_at, settings) -> datetime` (= `created_at + report_review_hours`) and `is_overdue(due_at, now) -> bool`.
  - Why: research §Selected Approach 1 and 5; Open Decision 3 (reason list).
  - Success: `tests/domain/test_trust.py` covers `due_at` at 24 h, `is_overdue` at due minus 1 s (false) and at due (true), and the enum values equal the CHECK literals of Step 2.1.
  - Validation: `uv run --directory services/api pytest tests/domain/test_trust.py -q`
- [ ] Step 1.3: Add `SessionMissedReason.PACT_ENDED = "pact_ended"`, `SessionCommandKind.END_FOR_PACT`, the `EndForPact(at)` command to the `SessionCommand` union (`planned_session.py:174`), and table cells: `(_S.LIVE, _K.END_FOR_PACT): Allow(apply=_end_for_pact)` returning `_missed(state, PACT_ENDED, at)`; every other status `_ILLEGAL` (`:440-500`).
  - Why: research Open Decision 1 (a); AC-9.1 "ends a live session".
  - Success: `tests/domain/test_planned_session.py` has `EndForPact` from `live` giving `missed` with `pact_ended`, and from `submitted` refused; `tests/domain/test_state_machine_tables.py` stays total (it fails a missing cell).
  - Validation: `uv run --directory services/api pytest tests/domain -q`
- [ ] Step 1.4: Add `settings.py` keys `report_review_hours: int = 24  # SPEC:220 AC-9.1 review target` and `admin_token_minutes: int = 15  # ARCHITECTURE 6 admin token lifetime`; change `tests/test_settings.py:125` to `90`.
  - Why: AC-X1 (every tunable in Settings); research Evidence `settings.py:119-122`, `test_settings.py:125`.
  - Success: `tests/test_settings.py` passes with 90 keys; `python -m tools.scan` finds no literal 24 or 15 in the new code.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q`

### [ ] Phase 2: Migration 0009 and the store

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `services/api/alembic/versions/0009_reports_blocks.py` in the 0008 shape (literal role names, no `cotraining` import, owned by `ct_owner`): `reports` (`id uuid pk`, `reporter_id uuid not null fk users`, `target_kind text` with `ck_reports_target_kind CHECK IN ('profile','session')`, `target_id uuid not null`, `pact_id uuid null fk pacts`, `reason text` CHECK IN the three codes, `status text` CHECK IN ('open','closed') default 'open', `created_at`, `due_at`, `closed_at null`, `closed_by uuid null`, `outcome text null` CHECK IN the two codes, `ck_reports_closed` (closed iff `closed_at`, `closed_by`, `outcome` set)); no free-text column; partial unique index `ux_reports_open_target (reporter_id, target_kind, target_id) WHERE status = 'open'`; index `(status, due_at)`. `blocks` (`blocker_id`, `blocked_id`, `pact_id`, `created_at`, pk `(blocker_id, blocked_id)`, `ck_blocks_not_self`). `legal_holds` (`id`, `report_id fk reports`, `subject_kind` CHECK IN ('report_target'), `subject_id uuid`, `placed_by`, `placed_at`, `released_at null`, `released_by null`, partial unique `(subject_kind, subject_id) WHERE released_at IS NULL`). Drop and re-add `ck_planned_sessions_missed_reason` with `'pact_ended'` added. Grants: `ct_api` SELECT, INSERT on all three, UPDATE (`status`, `closed_at`, `closed_by`, `outcome`) on `reports`, UPDATE (`released_at`, `released_by`) on `legal_holds`; no DELETE; `ct_readonly` SELECT on all three; `ct_jobs`, `ct_erasure` nothing. Downgrade refuses (raises) while any `planned_sessions.missed_reason = 'pact_ended'` row or any row in the three tables exists, then restores the 0006 CHECK and drops the tables.
  - Why: research §Selected Approach 1; user requirement "migration is 0009 ... expand-contract and reversible"; 0008 pattern.
  - Success: `alembic upgrade head` then `downgrade 0008` then `upgrade head` succeed on an empty database; downgrade with a report row raises.
  - Validation: `uv run --directory services/api pytest tests/db/test_reports_migration.py tests/test_alembic_revisions.py -q` (database tests need the compose postgres, Phase 7)
- [ ] Step 2.2: Declare the same matrix in `services/api/cotraining/adapters/db/grants.py`.
  - Why: research Evidence `grants.py:1-60`; `tests/db/test_grants.py` fails a table without an entry.
  - Success: `tests/db/test_grants.py` passes against the upgraded database.
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py -q`
- [ ] Step 2.3: Add records and protocol to `services/api/cotraining/app/ports.py`: `ReportRecord`, `BlockRecord`, `LegalHoldRecord`, `class TrustStore(Protocol)` with `insert_report` (returns `None` on the open-target unique violation, `ReportDuplicate` raised as a typed exception), `find_open_report(reporter_id, target_kind, target_id)`, `report(id)`, `lock_report(id)`, `queue(limit)` (open first, `due_at` ascending, then closed newest), `close_report(record)`, `insert_block`, `blocked_between(a, b) -> bool` (either direction), `insert_hold`, `active_hold(subject_kind, subject_id)`, `release_hold(record)`; `UnitOfWork.trust`; `PlanningStore.live_sessions_of(pact_id) -> Sequence[PlannedSessionRecord]` (locked).
  - Why: research §Implementation impact; `app` imports no SQLAlchemy.
  - Success: `mypy` strict passes.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.4: Add `services/api/cotraining/adapters/db/trust.py` (`SqlTrustStore`, text SQL, constant column lists as `adapters/db/planning.py` does), `live_sessions_of` in `adapters/db/planning.py` (join as `_HAS_LIVE`, `FOR UPDATE`), the `trust` property in `adapters/db/uow.py`, and the fakes in `services/api/tests/fakes.py` with the same semantics (unique open target, either-direction block).
  - Why: research §Implementation impact; AGENTS.md "a fake test and a database twin".
  - Success: `tests/db/test_trust_store.py` covers insert, duplicate open target, queue order, close, block either direction, hold place and release, a second active hold refused, `live_sessions_of`.
  - Validation: `uv run --directory services/api pytest tests/db/test_trust_store.py -q`

### [ ] Phase 3: Commands (app)

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/cotraining/app/trust/` with `ReportService.file(user_id, target_kind, target_id, reason) -> ReportReceipt`: inside one `run_command`, resolve the target (`profile`: the other current member of a pact the reporter is a current member of, giving `pact_id`; `session`: `uow.planning` `can_see_session(user_id, target_id)`, giving the session's pact), else raise `ReportTargetNotFound` (404); an open report by the same reporter on the same target returns its existing receipt without a new row (checked before `run_command`, and the unique violation inside it maps to the same answer); insert the row with `due_at` from `domain.trust.due_at`; one event `report_filed` with `report_id`, `target_kind`, `target_id`, `reason` (ids and codes only). No outbox row.
  - Why: research §Selected Approach 3; AC-9.1 "reports land in an admin queue"; AC-X7 (404 one body).
  - Success: `tests/app/test_trust_commands.py`: profile report on the partner stores one row and one event; a report on a stranger, on oneself, or on a session the reporter cannot see raises not-found and writes nothing; a duplicate writes no second row or event; the payload has no key outside the id and code set.
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -q`
- [ ] Step 3.2: Add `AdminService` in `app/trust/commands.py`: `queue(now) -> list[AdminReportView]` (id, target_kind, target_id, pact_id, reason, status, created_at, due_at, `overdue` from `is_overdue`, `on_hold` bool; never a name or text), `get(report_id)`, `close(admin_id, report_id, outcome)` (one event `report_closed`; a closed report is a 409 `REPORT_CLOSED`), `place_hold(admin_id, report_id)` (subject = the report's target; one event `legal_hold_placed`; an active hold is 409 `HOLD_ACTIVE`), `release_hold(admin_id, report_id)` (one event `legal_hold_released`; none active is 409 `NO_HOLD`).
  - Why: research §Selected Approach 5; ARCHITECTURE.md:292-293 (metadata only; "the freeze is an event").
  - Success: tests cover the queue order and the overdue flag at the 24 h edge with a fixed clock, each command's one event, and each 409.
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -q`
- [ ] Step 3.3: Add `PactService.block(user_id, pact_id) -> None` in `app/pact/commands.py`: one `run_command` handler that loads the pact via `_member_pact`, decides `Leave` through `_decide` (allowed from pending, active, paused, `domain/pact.py:387-401`), writes the pact and the blocker's `left_at` as `_transition` does, inserts `BlockRecord(blocker_id=user_id, blocked_id=<the other current member>, pact_id)` (a pending pact with no partner raises `PactConflict(NO_PARTNER)`), then for each `uow.planning.live_sessions_of(pact_id)` decides `EndForPact(at=now)` and stores it with `update_session_progress`; one event `user_blocked` with `pact_id`, `user_id`, `blocked_id`, `ended_session_ids` (list of ids, empty when none). No outbox row, no `offer_rescue`.
  - Why: research §Selected Approach 4, Alternative B (no new pact transition), Open Decision 1 (a); AC-9.1 "ends the pact silently, and ends a live session".
  - Success: `tests/app/test_pact_commands.py`: after `block` the pact is `ended`, the blocker's `left_at` is set, one `blocks` row, exactly one event of type `user_blocked`, the outbox is empty, a live session is `missed` with `pact_ended`; the blocker then reads 404 on the pact; the partner still reads the ended pact (W4 decision 10). The Step 1.1 characterisation test stays green (plain `leave` unchanged).
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -q`
- [ ] Step 3.4: In `accept_invite` (`app/pact/commands.py:285`), after the own-pact check, raise `InviteNotFound` when `uow.trust.blocked_between(user_id, <the pact's current member>)`; same body as a bad code, so the block is not disclosed.
  - Why: research Open Decision 2 (recommendation taken as an assumption).
  - Success: a test where B, blocked by A, accepts A's new invite gets `InviteNotFound`, and so does A accepting B's; an unrelated user's accept still succeeds.
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -q`
- [ ] Step 3.5: Pin in `tests/app/test_stats_mapper.py` that `map_event` returns `None` for `user_blocked`, `report_filed`, `report_closed`, `legal_hold_placed`, `legal_hold_released`.
  - Why: Adjacent Code `stats/mapper.py:7-10`; the pact-ended miss must count against nobody (Open Decision 1).
  - Success: test passes; no mapper code change.
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_mapper.py -q`

### [ ] Phase 4: Admin claim and sign-in

<!-- parallelizable: false -->

- [ ] Step 4.1: In `adapters/auth/jwt_tokens.py` add `issue_admin(user_id) -> str` (claims as `issue` plus `"adm": True`, `exp` from `admin_token_minutes`), `admin_lifetime_seconds`, and `verify_admin(token) -> UUID` (raises `InvalidAccessToken` unless `adm is True`); make `verify` raise `InvalidAccessToken` when `adm` is present, so an admin token never acts as a member. Add `AdminTokenIssuer` protocol to `app/ports.py`.
  - Why: ARCHITECTURE.md:290 (15 minutes, no refresh); research §Selected Approach 2; THREAT-MODEL T13 (separate admin and member auth).
  - Success: `tests/auth/test_jwt_tokens.py`: an admin token verifies with `verify_admin`, fails `verify`; a member token fails `verify_admin`; an admin token is expired at exactly 15 minutes on the injected clock; a tampered `adm` fails the signature.
  - Validation: `uv run --directory services/api pytest tests/auth/test_jwt_tokens.py -q`
- [ ] Step 4.2: In `adapters/auth/config.py` add `ADMIN_SUBJECTS_ENV = "COTRAINING_ADMIN_SUBJECTS"` and `admin_subjects() -> frozenset[tuple[str, str]]` parsing `apple:<sub>,google:<sub>` (blank or unset is empty; a malformed entry is ignored and logged by count only, never by value).
  - Why: research Open Decision 4 (recommendation); the value is David's and lives in Key Vault, never a file.
  - Success: `tests/auth/test_config.py` covers unset, blank, two valid pairs, a malformed entry, an unknown provider; fixtures use synthetic subjects (`apple:synthetic-admin-1`).
  - Validation: `uv run --directory services/api pytest tests/auth/test_config.py -q`
- [ ] Step 4.3: Add `IdentityService.admin_sign_in(provider, id_token, nonce) -> AdminToken` in `app/identity/commands.py`: verify through `ProviderTokenVerifier` off the event loop as `sign_in_with_provider` does (`:217-222`); require `(provider, subject)` in the allow-list and `find_user_by_identity` to return a user, else raise `AdminNotFound`; one `run_command` with event `admin_signed_in` (`user_id` only); return `{access_token, expires_in}` and no refresh token. Wire the allow-list and the issuer in `composition.py`.
  - Why: ARCHITECTURE.md:290; research §Selected Approach 2.
  - Success: `tests/app/test_identity_commands.py`: an allow-listed existing user gets an admin token and one event; a non-listed subject, a listed subject with no user, a bad provider token, and an empty allow-list each raise `AdminNotFound` and write nothing.
  - Validation: `uv run --directory services/api pytest tests/app/test_identity_commands.py -q`

### [ ] Phase 5: HTTP and contract

<!-- parallelizable: false -->

- [ ] Step 5.1: In `http/deps.py` add `require_admin(request, credentials) -> UUID` that answers 404 with the shared `NOT_FOUND` body on a missing, member, expired or invalid token (never 401 or 403), and `AdminUser = Annotated[UUID, Depends(require_admin)]`.
  - Why: ARCHITECTURE.md:291 ("each tested for 404 without the claim"); research Evidence `deps.py:81-99`.
  - Success: covered by Step 5.4.
  - Validation: `uv run --directory services/api pytest tests/http/test_admin_routes.py -q`
- [ ] Step 5.2: Add `http/reports.py`: `POST /v1/reports` (bearer, body `{target_kind, target_id, reason}` with enum-typed fields, 202 `ReportReceipt {id}`; not-found 404 one body; unknown `target_kind` 422). In `http/pacts.py` add `POST /v1/pacts/{pact_id}/block` behind `PactMember`, 204. In `http/auth.py` add `POST /v1/auth/admin/sign-in` (body `{provider, id_token, nonce}`, 200 `{access_token, token_type, expires_in}`, any miss 404).
  - Why: research §Selected Approach 2-4; user requirement (report and block on profile and session).
  - Success: `tests/http/test_report_routes.py` and `tests/http/test_pact_routes.py` cover 202, 204, 404, 422; the block route is picked up by `tests/http/test_pact_membership.py`'s enumeration (a non-member gets 404).
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 5.3: Add `http/admin.py` (router prefix `/v1/admin`, every operation depends on `AdminUser`): `GET /reports`, `GET /reports/{report_id}`, `POST /reports/{report_id}/close` (body `{outcome}`), `POST /reports/{report_id}/legal-hold`, `DELETE`-free release as `POST /reports/{report_id}/legal-hold/release`; 409 bodies carry the code. Include both routers in `http/__init__.py`.
  - Why: research §Selected Approach 5; ARCHITECTURE.md:291-292.
  - Success: routes answer with an admin token from the fake container.
  - Validation: `uv run --directory services/api pytest tests/http/test_admin_routes.py -q`
- [ ] Step 5.4: Add `tests/http/test_admin_routes.py` with an enumeration test that reads every `/v1/admin` operation from the OpenAPI schema and asserts 404 with the shared body for no token, a member token and an expired admin token (the `test_pact_membership.py` pattern), plus a test that an admin token on `GET /v1/me` answers 401. Add `("POST", "/v1/auth/admin/sign-in"): "admin sign-in: allow-listed provider ID token (ARCHITECTURE 6)"` to `PUBLIC` in `tests/test_openapi_auth.py`; declare the admin routes' bearer security so the secured-operation check holds.
  - Why: ARCHITECTURE.md:291; research §Verification negative controls ("admin route without the claim answers 404 not 401 or 403").
  - Success: the enumeration finds at least the five admin operations and every probe answers 404.
  - Validation: `uv run --directory services/api pytest tests/http/test_admin_routes.py tests/test_openapi_auth.py -q`
- [ ] Step 5.5: Regenerate the contract with `npm run generate -w @cotraining/contracts`; never hand-edit `packages/contracts/openapi.json` or `src/schema.d.ts`.
  - Why: AC-X6; research §Implementation impact.
  - Success: `npm run check -w @cotraining/contracts` exits 0.
  - Validation: `npm run check -w @cotraining/contracts`
- [ ] Step 5.6: Add database twins `tests/db/test_trust_events.py`: `report_filed`, `report_closed`, `legal_hold_placed`, `legal_hold_released`, `user_blocked` and `admin_signed_in` each write exactly one `domain_events` row with ids-only payloads; the block's pact row, member row, block row and session row commit or roll back together (force a failure after the block insert and assert nothing persisted).
  - Why: AGENTS.md "a new command adds a fake test and a database twin"; AC-X2.
  - Success: tests pass against the compose postgres.
  - Validation: `uv run --directory services/api pytest tests/db/test_trust_events.py -q`

### [ ] Phase 6: Mobile, screens 23 and 25

<!-- parallelizable: false -->

- [ ] Step 6.1: Add catalogue blocks in `lib/i18n/da.ts` and `lib/i18n/en.ts` (same keys): `report` (`action` "Report"/"Rapportér", `title` `"Report {{name}}?"`, the three reason labels, `consequence` `"Our team will look at it within a day. {{name}} isn't told."`, `confirm` "Report", `cancel`, `done` "Reported. Thanks for telling us.", error lines), `block` (`action` "Block", `confirm` copy exactly UX-SPEC.md:198 `"Block {{name}}? This ends your pact and your streak. {{name}} isn't told why."` and its Danish, `cancel` "Keep pact"), `admin` (title, sign-in, empty, overdue, due, on hold, Close, the two outcomes, Hold, Release, expired). Mark the reason labels in a comment "awaits David's and counsel's read (UX-SPEC [C2])". No name appears in the text except through `{{name}}` from the API.
  - Why: user requirement (closed copy, da/en); UX-SPEC.md:194-215; research Open Decision 3.
  - Success: `lib/i18n/catalogues.test.ts` (key parity) passes.
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n`
- [ ] Step 6.2: Add `lib/api/report.ts` (`fileReport(baseUrl, bearer, body)`), `lib/api/admin.ts` (`adminSignIn`, `listReports`, `getReport`, `closeReport`, `placeHold`, `releaseHold`, an `adminErrorKind` mapping 404 to `not-found`), `blockPartner(baseUrl, bearer, pactId)` in `lib/api/pact.ts`, types from `@cotraining/contracts`, each with a `.test.ts` over a fake fetch (path, method, bearer header, body, error mapping).
  - Why: apps/mobile/AGENTS.md (generated types, one API module per area); research §Selected Approach 6.
  - Success: the three test files pass.
  - Validation: `npm test -w @cotraining/mobile -- lib/api`
- [ ] Step 6.3: Add `lib/auth/admin-session.ts`: a zustand store holding `{token, expiresAt}` in memory only (no `expo-secure-store`, no AsyncStorage), `signIn(provider)` that obtains an ID token through the existing `lib/auth/providers` functions and calls `adminSignIn`, `clear()`, and `valid(now)` false at or after `expiresAt`.
  - Why: ARCHITECTURE.md:290 (15 minutes, no refresh); research §Selected Approach 6.
  - Success: test: the token is gone after `clear`, invalid at expiry on an injected clock, and the module imports no storage (`no-async-storage.test.ts` keeps passing).
  - Validation: `npm test -w @cotraining/mobile -- lib/auth`
- [ ] Step 6.4: Add `features/report/ReportPanel.tsx` (inline, no `Modal`: a "Report" `ActionButton` expands radio-style reason rows with `accessibilityRole="radio"` and `accessibilityState.checked`, the consequence line, "Report" confirm disabled until a reason is chosen, Cancel as the default focus; on success the done line; errors through `ErrorText`) and `features/report/BlockPanel.tsx` (inline "Block" expands the UX-SPEC confirmation, "Keep pact" is first and default, "Block" names the action; on success invalidate the pacts query and `router.replace('/')`, since the pacts list drops ended pacts and the `hasPact` guard closes the pact routes), with `features/report/queries.ts` (TanStack mutations through `useSession` `authed`). Tokens and `features/auth/ui` components only.
  - Why: UX-SPEC.md:112 (screen 23), :198, :206; apps/mobile/AGENTS.md (no Modal, tokens, 44 pt targets).
  - Success: `ReportPanel.test.tsx` and `BlockPanel.test.tsx` call `checkEachTest` and the a11y helpers; they assert the confirm is disabled without a reason, the request body carries the code and no text, the block confirmation text, the safe choice first, the redirect after block, and error states.
  - Validation: `npm test -w @cotraining/mobile -- features/report`
- [ ] Step 6.5: Mount on the hosts: `features/pact/PactProfileScreen.tsx` shows Report (target `profile`, the partner's user id) and Block for the partner's row only, never for the caller and never with no partner; update the header comment (`:1-9`, "No pact actions" now reads "Report and Block only"). `features/verify/VerifyScreen.tsx` shows Report (target `session`) on the partner's session only, never on the caller's own. Extend both screen tests (a11y helper kept).
  - Why: user requirement (profile and the pact partner; the manual check-in); research Assumptions 1 and 2.
  - Success: tests assert the controls render for the partner and not for self or a pending pact without a partner; existing assertions still pass.
  - Validation: `npm test -w @cotraining/mobile -- features/pact features/verify`
- [ ] Step 6.6: Add `features/admin/AdminReportsScreen.tsx` (screen 25) and `app/admin/reports.tsx`, registered in `app/_layout.tsx` under the `signedIn` guard and linked from nowhere (deep link only): without a valid admin token it shows only "Sign in as admin" (Apple or Google); with one, a list of report metadata (target kind, reason, created, due, an "Overdue" marker, "On hold"), oldest due first, each with Close (choose outcome, then Close), Hold or Release; empty, loading, error and expired states; a 404 from any admin call clears the admin token and shows the sign-in again. No names, no text, no media.
  - Why: UX-SPEC.md:114 (screen 25, "no design effort beyond lists"); ARCHITECTURE.md:291-292.
  - Success: `AdminReportsScreen.test.tsx` with synthetic fixture rows from `lib/testing/fixtures.ts` calls `checkEachTest`; covers sign-in state, list order, overdue marker, Close, Hold, Release, a 404 resetting to sign-in; `SettingsScreen.test.tsx:261-263` still passes; a route test asserts `admin/reports` is unreachable signed out.
  - Validation: `npm test -w @cotraining/mobile -- features/admin features/settings features/auth/routes`

### [ ] Phase 7: Docs and validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Update `services/api/AGENTS.md` (the trust package, the admin claim and `require_admin` 404 rule, the block as one command with `user_blocked`, `COTRAINING_ADMIN_SUBJECTS` named without a value), `apps/mobile/AGENTS.md` (`features/report`, `features/admin`, the in-memory admin token, the hidden route), and add `## W10 decisions (slice wp9-report-block-admin, 2026-12-28)` to `docs/DECISIONS.md` recording Open Decisions 1-6 as taken, and the follow-ups in Out of Scope.
  - Why: CLAUDE.md non-negotiable 7 (docs ship with the code); research §Implementation impact.
  - Success: the three files carry the entries.
  - Validation: (manual verification)
- [ ] Step 7.2: Run the database tests against the local compose postgres: if 127.0.0.1:4711 answers, run `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q`; if not, start only postgres with `docker compose -f infra/compose.yaml up -d --wait postgres` and do not run `down -v` on a stack this run did not start. On `setting the password of role ct_owner failed (SQLSTATE XX000)`, wait a few minutes, rerun, and record it in the changes log.
  - Why: STAGE-INPUT note on concurrent runs; `scripts/check.mjs:150-169`.
  - Success: `tests/db` passes with `COTRAINING_REQUIRE_DB=1` (no skips).
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q`
- [ ] Step 7.3: Run the negative controls and record each in the changes log (patch, failing test name, restore with `git checkout -- <file>`, rerun green): (a) remove the `update_pact` call in `PactService.block`, so the blocked pact stays active, and a Step 3.3 test fails; (b) skip `insert_report` in `ReportService.file`, so a report has no queue entry, and Step 3.1 and Step 5.6 tests fail; (c) make `require_admin` accept a member token, and the Step 5.4 enumeration fails; (d) skip the `EndForPact` loop in `block`, so the live session stays `live`, and a Step 3.3 test fails; (e) remove the `blocked_between` check, and the Step 3.4 test fails.
  - Why: STAGE-INPUT Verification; research Potential Next Research (negative controls).
  - Success: each control fails its named test and passes after the restore; `git diff` shows no control left behind.
  - Validation: `uv run --directory services/api pytest tests/app tests/http -q`
- [ ] Step 7.4: Stage the slice and run project-wide validation.
  - Commands: `uv sync --project services/api`, `npm ci` (CLAUDE.md install), `git -C C:/dev/af-wt/wp9-report-block-admin add -A`, `node scripts/check.mjs`
- [ ] Step 7.5: Fix minor issues inline (ruff, format, mypy, eslint, tsc).
- [ ] Step 7.6: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification.
- Database tests pass with no skips, migration 0009 upgrades and downgrades — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q` — Traces to: user requirement "migration 0009 ... reversible".
- A block ends the pact, ends a live session as `pact_ended`, writes one `user_blocked` event and no outbox row — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py -q` — Traces to: AC-9.1.
- A report lands in the queue with `due_at` 24 h later and the overdue flag at the edge — Command: `uv run --directory services/api pytest tests/app/test_trust_commands.py -q` — Traces to: AC-9.1.
- Every `/v1/admin` route answers 404 without the admin claim — Command: `uv run --directory services/api pytest tests/http/test_admin_routes.py -q` — Traces to: ARCHITECTURE 6.
- The contract is current — Command: `npm run check -w @cotraining/contracts` — Traces to: AC-X6.
- Screens 23 and 25 pass their tests with the a11y helper — Command: `npm test -w @cotraining/mobile` — Traces to: user requirement (screens, a11y helper).

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The da report reason labels and the da block confirmation read naturally — How to verify: David reads the `report` and `block` blocks of `apps/mobile/lib/i18n/da.ts` — Traces to: research Open Decision 3 (counsel's list is open).
- The five negative controls are recorded with their failing test names — How to verify: read the changes log section — Traces to: STAGE-INPUT Verification.
- `COTRAINING_ADMIN_SUBJECTS` carries no value in any file — How to verify: `git -C <worktree> grep -n "COTRAINING_ADMIN_SUBJECTS"` shows only the name — Traces to: CLAUDE.md No secrets.

## Testing

Characterisation first (Step 1.1): the existing suites' pass count, and a test pinning that today's `leave` leaves a live session `live`. Then fake-backed unit tests per command (`tests/app`), domain tests for the pure rules and the session table (`tests/domain`), token and config tests (`tests/auth`), route tests and two enumeration tests (`tests/http`, `tests/test_openapi_auth.py`), and database twins (`tests/db`) that run only with the compose postgres and are forced with `COTRAINING_REQUIRE_DB=1`. Mobile: API module tests over a fake fetch, panel and screen tests with `checkEachTest`, the existing catalogue parity, modal guard, no-async-storage and Settings negative-control tests. Negative controls: Step 7.3 (a) to (e). All fixtures synthetic (`user-synthetic-a`, `apple:synthetic-admin-1`).

Why it was not caught: N/A - new work, no existing behaviour is wrong.

## Falsifiable Verification

- A block ends the pact. Fails when: after `PactService.block`, the pact's `status` is not `ended` or `test_block_ends_pact` reports `active`.
- A block is silent. Fails when: the outbox holds a row for the blocked partner after the block, or the `user_blocked` payload carries any key outside `pact_id`, `user_id`, `blocked_id`, `ended_session_ids`.
- A block ends a live session and counts against nobody. Fails when: the session is still `live` after the block, or its `missed_reason` is not `pact_ended`, or `map_event` returns a fact for `user_blocked`.
- A report lands in the admin queue with a 24-hour target. Fails when: `AdminService.queue` does not list a filed report, or its `due_at` differs from `created_at + 24 h`, or `overdue` is true one second before `due_at`.
- Admin routes are hidden without the claim. Fails when: any `/v1/admin` operation answers anything but 404 to no token, a member token or an expired admin token.
- An admin token is not a member token. Fails when: `GET /v1/me` with an admin token answers 200.
- A blocked pair cannot re-pact. Fails when: `accept_invite` between the pair succeeds.
- Migration 0009 is reversible and refuses to lose data. Fails when: `downgrade 0008` on an empty database fails, or succeeds while a `reports` row or a `pact_ended` session exists.
- A report stores no free text. Fails when: `reports` has any `text` column other than the CHECK-constrained code columns, or the route accepts an extra free-text field into storage.

## Bug Class and Guard

N/A - new work, not a bug fix; there is no defect class to count.

## Risks

- `tests/test_settings.py` key count and `docs/DECISIONS.md` conflict with the sibling 0010 slice — Mitigation: none in this slice; the integrator resolves the count by hand as docs/DECISIONS.md line 211 records; keep the settings keys and the decisions section in their own contiguous blocks.
- The sibling slice's 0010 assumes 0008 as its down revision — Mitigation: this slice keeps `down_revision = "0008"`; the integrator re-points 0010 to 0009 when landing second (noted in the changes log).
- Concurrent database runs on the shared compose postgres (`SQLSTATE XX000`) — Mitigation: Step 7.2 wait-and-rerun, recorded.
- The report reasons are counsel's (UX-SPEC [C2]) and may change — Mitigation: closed code list behind a CHECK that a later revision widens; copy marked as awaiting David's and counsel's read.
- The admin allow-list is empty in every environment until David sets it — Mitigation: empty means admin sign-in answers 404 (safe default); the hosted variable is a named follow-up, `infra/` untouched.
- A block during a live session races the session's own End — Mitigation: `live_sessions_of` takes `FOR UPDATE`, and the pact is locked by `_member_pact`, so one of the two commands sees the other's result; the End then meets `PACT_NOT_ACTIVE`.

## Open Decisions (resolve before implementing)

All six are taken as recommended (unattended run, logged as assumptions); David may overturn any at the plan gate.

- D1. A live session when a block ends the pact — Recommended: end it as `missed` with new reason `pact_ended` through `EndForPact`, inside the block command, with no `session_missed` event, so the stats mapper produces no fact and nobody's reliability or XP changes (research Decision 1 (a); this plan drops the research's separate mapper rule because the event type already maps to `None`). Impact if deferred: the session stays `live` for ever and AC-9.1's "ends a live session" fails.
- D2. A block also refuses a new pact between the pair — Recommended: yes, `accept_invite` answers `InviteNotFound` in either direction. Impact if deferred: the blocked partner can invite the blocker at once.
- D3. Report reasons — Recommended: `harassment`, `unsafe`, `other`, no free text, copy marked for David's and counsel's read. Impact if deferred: no report can be filed.
- D4. Admin allow-list — Recommended: `COTRAINING_ADMIN_SUBJECTS` as `apple:<sub>,google:<sub>`, empty answers 404; the value goes in Key Vault; the Bicep wiring is a follow-up. Impact if deferred: no admin can sign in anywhere.
- D5. The 24-hour target is `due_at` plus an overdue flag, with no reminder or push — Recommended: accept (D6 forbids push). Impact if deferred: none for this slice.
- D6. Block is offered on the pact profile (screen 21) only; the verify view (screen 17) offers Report only — Recommended: accept; the profile is where the pact lives, and UX-SPEC.md:70's "Report or Block" on Verify can be added by mounting the same `BlockPanel` later. Impact if deferred: none.

## Out of Scope

- Snap and chat message report targets, `report_media_viewed`, a 5-minute media URL for the admin — Reason: D6 and cotraining-D9; `snaps`, `media_assets`, `timeline_items` do not exist. Follow-up slice after the WP4 gate widens `ck_reports_target_kind`.
- Retention and erasure of reports, blocks and holds (`ct_erasure`), and the retention job reading `legal_holds` — Reason: wp9-erasure-export-retention (RETENTION.md:21, ARCHITECTURE 7).
- Hosted wiring of `COTRAINING_ADMIN_SUBJECTS` in `infra/` and Key Vault — Reason: task bounds (`infra/` untouched); a follow-up David sets.
- The illegal-content runbook and C2 counsel conditions — Reason: counsel's (THREAT-MODEL T2).
- Rate limiting of `POST /v1/reports` — Reason: not in AC-9.1; duplicates are already idempotent per target; named as a follow-up.
- Unblock, and hiding the blocked user elsewhere (Q10 hide-incoming, AC-9.6) — Reason: not in AC-9.1; Q10 builds nothing (research §Scope out).
- `GET /admin/metrics` (AC-10.2) — Reason: WP10.
- Recapping an ended pact's open week (`stats/service.py:262-285`) — Reason: an ended pact's week never closes today; follow-up if that changes.
- Push, realtime, camera, deploy, `az`, `gh`, `eas`, any git remote — Reason: D6 and the task bounds.
