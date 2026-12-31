<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-session-start-draw-r3 | agent: plan:wp4-session-start-draw-r3 -->
# Implementation Plan: wp4-session-start-draw integration round 3

**Research:** `.rpi-tracking/research/2026-12-31/wp4-session-start-draw-r3-research.md`
**Date:** 2026-12-31
**Task kind:** change - integration of a reviewed slice onto a main that gained wp7, pair chat and the DB-test lock (STAGE-INPUT taskKind)
Recurrence verdict: DOWN - plans resting on a stale migration parent: the snap-moments downgrade test reads 0015's parent from its file instead of a literal, so a later re-point no longer breaks it

Paths below are relative to the worktree `C:/dev/af-wt/wp4-session-start-draw-r3`; `api/` means `services/api/`. "ours" is main's side (wp7, pair chat, lock), "theirs" is round 1's (research §Scope). Rules come from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`, not the platform's.

## Overview

Resolve the 12 conflicted files keeping both sides, re-point revision 0015 onto 0014 with `HEAD_REVISION` 0015, confirm Start and wp7's `session_started` producer agree, record round 3, and pass `node scripts/check.mjs`.

## Objectives

### User Requirements

- "These files are STAGED WITH CONFLICT MARKERS and must be resolved first, keeping both sides' intent ... grep for <<<<<<< before anything else." — Source: STAGE-INPUT task
- "packages/contracts/schema.d.ts (regenerate the way CLAUDE.md says rather than hand-merge)" — Source: STAGE-INPUT task
- "services/api/tests/db/support.py (keep the lock)" — Source: STAGE-INPUT task
- "(1) Re-point revision 0015 to down_revision 0014 and set HEAD_REVISION 0015; one alembic head; grants consistent with 0012 to 0014." — Source: STAGE-INPUT task
- "(2) Integrate with wp7: its session_started producer and the Start command must agree (one event per Start, the mode carried where wp7 reads it, no moment or fire_at in any event, outbox row or log). Erasure and export still cover snap_moments as round 0 decided." — Source: STAGE-INPUT task
- "(3) Run the verification. Record round 3 in one line in the slice's DECISIONS section. Fix any Major the review finds." — Source: STAGE-INPUT task
- Bounds D6: no capture, push scheduling, channel, camera, media, push or realtime I/O; synthetic only; no secrets; no deploy, az, gh or eas; no git remote; no edits to `apps/`, `scripts/spikes/`, `infra/`; no new dependency — Source: STAGE-INPUT task
- "node scripts/check.mjs exits 0 with the slice staged", with the tests/db race retry rule (poll for no `ct_test_*` database every minute up to 60 minutes, rerun up to 12 times, note each retry) — Source: STAGE-INPUT task

### Derived Objectives

- Every conflict is an adjacent addition; keep both members in each (nudges, chat and snap_moments together) — Derived from: research §Selected Approach
- `tests/db/test_snap_moments_migration.py` downgrades to the literal `0012`; after the re-point it must downgrade to 0015's parent (0014) and check a grant that 0014 holds, reading the parent from the revision file as `tests/db/test_chat_migration.py:25-29` does — Derived from: research §Evidence (0015 chain) and the 0015 re-point
- Drop `QuietPolicy` from `commands.py` imports if unused after the merge (`push` uses `POLICY[trigger].quiet`, commands.py:235) — Derived from: research §Implementation impact

## Root Cause and Fix

N/A - change: an integration round, no defect.

## Context

### Files this plan touches

- `packages/contracts/openapi.json` — modify (regenerated)
- `packages/contracts/src/schema.d.ts` — modify (regenerated)
- `services/api/AGENTS.md` — modify (resolve marker)
- `services/api/cotraining/adapters/db/grants.py` — modify (resolve 2 markers)
- `services/api/cotraining/adapters/db/uow.py` — modify (resolve 2 markers)
- `services/api/cotraining/app/checkin/commands.py` — modify (resolve 2 import markers)
- `services/api/cotraining/app/erasure/model.py` — modify (resolve marker)
- `services/api/cotraining/app/events.py` — modify (resolve marker)
- `services/api/cotraining/app/ports.py` — modify (resolve marker)
- `services/api/cotraining/composition.py` — modify (resolve marker)
- `services/api/tests/db/support.py` — modify (resolve marker: main's lock, `HEAD_REVISION = "0015"`)
- `services/api/tests/fakes.py` — modify (resolve 9 markers)
- `services/api/alembic/versions/0015_snap_moments.py` — modify (`down_revision`, docstring)
- `services/api/tests/db/test_snap_moments_migration.py` — modify (downgrade target read from the file)
- `docs/DECISIONS.md` — modify (one round-3 line in the wp4-session-start-draw section, after item 12 at line 1088)
- `services/api/alembic/versions/0014_pair_chat.py` — read-only reference (revision and docstring line 31)
- `services/api/tests/db/test_chat_migration.py` — read-only reference (parent-from-file pattern, lines 25-29)
- `services/api/tests/db/test_grants.py` — read-only reference (catalogue vs. migrations)
- `services/api/cotraining/app/outbox.py`, `cotraining/domain/notify.py` — read-only reference (wp7 producer)

### Standards to follow

- `C:/dev/af-wt/wp4-session-start-draw-r3/CLAUDE.md` — commands: `node scripts/check.mjs` (verify), `npm run generate -w @cotraining/contracts` (regenerate openapi.json and the TS client), `npm run check -w @cotraining/contracts`
- `services/api/AGENTS.md` — migration and grants rules (frozen literals in revisions; `grants.py` declares the head matrix)
- `docs/DECISIONS.md` W12a items 10 and 12 — the re-point convention and the round record

### External dependencies

- Local Postgres container `cotraining-postgres-1` (localhost only) for tests/db — no new dependency

## Adjacent Code

- `api/cotraining/app/checkin/commands.py:433-451` — Start's one `push(... Trigger.session_started ...)` and one `checkin_event(SESSION_STARTED ...)`; wp7's producer is this call, not a second path. Unchanged beyond imports.
- `api/cotraining/app/checkin/commands.py:190-198` — `checkin_event` writes `mode=session.check_in_mode`; `push` receives `session=updated`, which carries the drawn mode. Unchanged.
- `api/alembic/versions/0014_pair_chat.py:31` — its docstring already says 0015 re-points onto it. Unchanged.
- `api/tests/db/test_chat_migration.py:25-29` — reads the chat's parent from its file; mirrored, not changed.

## Simplest Version Considered

Resolve the markers keep-both, change two literals (`down_revision`, `HEAD_REVISION`) and run check.mjs. This plan adds only what that would break or leave unrecorded: the 0015 downgrade test's `0012` literal (it would downgrade through 0014 and 0013 and assert the wrong version), the docstring's "Revises", the contracts regeneration (required by CLAUDE.md) and the one DECISIONS line (required by the task).

## Implementation Checklist

### [ ] Phase 1: Resolve the conflict markers

<!-- parallelizable: false -->

- [ ] Step 1.1: List the markers: `git -C C:/dev/af-wt/wp4-session-start-draw-r3 grep -n '^<<<<<<<\|^=======$\|^>>>>>>>' -- . ':!*.png'`
  - Why: user requirement (grep first)
  - Success: exactly the 12 files of research §Start Gates (a) are listed
  - Validation: the command above
- [ ] Step 1.2: `api/cotraining/app/checkin/commands.py:90-94` and `:109-113` — keep `from cotraining.domain.notify import POLICY` and `from cotraining.domain.moment_draw import SessionTooShort, draw_moments`; keep `from cotraining.domain.snap_moment import SecretInstant`; drop `from cotraining.domain.quiet_hours import QuietPolicy` if `grep -n QuietPolicy` then finds only the import
  - Why: research §Implementation impact (commands.py)
  - Success: no marker; ruff reports no unused import
  - Validation: `cd services/api && uv run ruff check cotraining/app/checkin/commands.py`
- [ ] Step 1.3: `api/cotraining/adapters/db/grants.py:52-67` (docstring) — keep main's 0013/0014 paragraph and round 1's 0015 paragraph; `:572-607` (table dict) — keep `partner_nudges`, `timeline_items` and `snap_moments` entries, each closed with its own `),`
  - Why: research §Implementation impact (grants.py)
  - Success: module imports; three entries present
  - Validation: `cd services/api && uv run python -c "import cotraining.adapters.db.grants"`
- [ ] Step 1.4: `api/cotraining/adapters/db/uow.py` (2 markers) — imports of the nudge, chat and snap-moment stores and properties `nudges`, `chat`, `snap_moments` on the SQL unit and its wrapper; merged docstring
  - Why: research §Implementation impact (uow.py)
  - Success: no marker; all three properties present
  - Validation: `cd services/api && uv run mypy cotraining/adapters/db/uow.py`
- [ ] Step 1.5: `api/cotraining/app/ports.py` — protocol properties `nudges`, `chat`, `snap_moments`, each with its docstring and `...`
  - Why: research §Implementation impact (ports.py)
  - Success: no marker; mypy clean
  - Validation: `cd services/api && uv run mypy cotraining/app/ports.py`
- [ ] Step 1.6: `api/cotraining/app/erasure/model.py`, `api/cotraining/app/events.py`, `api/cotraining/composition.py` — keep both sides' entries and imports (erasure keeps `partner_nudges`, `timeline_items`, `snap_moments` with the three code columns, as round 0 decided)
  - Why: research §Implementation impact; user requirement (erasure and export cover snap_moments)
  - Success: no marker in the three files
  - Validation: `cd services/api && uv run python -c "import cotraining.composition"`
- [ ] Step 1.7: `api/tests/fakes.py` (9 markers) — the fake unit and fakes keep `nudges`, `chat` and `snap_moments` members together
  - Why: research §Implementation impact (fakes.py)
  - Success: no marker; `tests/app` collects
  - Validation: `cd services/api && uv run pytest tests/app -q --co`
- [ ] Step 1.8: `api/tests/db/support.py:46-65` — take main's block (the advisory lock, `ROLE_LOCK_KEY`, `ROLES_USED_ELSEWHERE_SQL`) with `HEAD_REVISION = "0015"`
  - Why: user requirement (keep the lock); research §Implementation impact
  - Success: lock code present; `HEAD_REVISION` is "0015"
  - Validation: `grep -n "HEAD_REVISION\|ROLE_LOCK_KEY" services/api/tests/db/support.py`
- [ ] Step 1.9: `services/api/AGENTS.md` — diff the two sides' lines and keep main's text plus round 1's additions
  - Why: research §Implementation impact (AGENTS.md)
  - Success: no marker; both slices' facts present
  - Validation: (manual verification) read the merged line
- [ ] Step 1.10: Contracts — with the API files free of markers, run `npm run generate -w @cotraining/contracts` (overwrites `packages/contracts/openapi.json` and `src/schema.d.ts`), then `npm run check -w @cotraining/contracts`
  - Why: user requirement (regenerate, not hand-merge); research §Alternative B
  - Success: both files free of markers; contain pair-chat paths and the Start body `planned_minutes`; check exits 0
  - Validation: `npm run check -w @cotraining/contracts`

### [ ] Phase 2: Migration chain

<!-- parallelizable: false -->

- [ ] Step 2.1: `api/alembic/versions/0015_snap_moments.py:48` — `down_revision = "0014"`; docstring line 4 `Revises: 0014`, and the last docstring paragraph (lines 37-39) says it revises 0014 (wp4b-pair-chat-api, fc3248e) after 0013 (wp7, 67bdffe), the re-point of W12a decision 10
  - Why: user requirement (1); research §Evidence
  - Success: one head
  - Validation: `cd services/api && uv run alembic heads` prints only `0015 (head)`
- [ ] Step 2.2: `api/tests/db/test_snap_moments_migration.py:151-168` — rename to `test_downgrade_below_0015_relabels_camera_and_drops_the_moments`, take the target from 0015's file (`walk_revisions`, path ending `_snap_moments.py`, its `down_revision`, the `test_chat_migration.py:25-29` pattern), assert `alembic_version` equals it, and replace the 0012 grant assertion with one 0014 holds plus the kept 0012 one (both survive a downgrade to 0014); fix the comment
  - Why: derived objective (re-point breaks the literal); user requirement (grants consistent with 0012 to 0014)
  - Success: the test passes against a 0014 parent
  - Validation: `cd services/api && uv run pytest tests/db/test_snap_moments_migration.py -q`
- [ ] Step 2.3: Grants consistency — confirm `tests/db/test_grants.py` passes (catalogue in `grants.py` equals the migrated head 0015, with 0013's and 0014's tables)
  - Why: user requirement (1)
  - Success: test passes
  - Validation: `cd services/api && uv run pytest tests/db/test_grants.py -q`

### [ ] Phase 3: Start and wp7 agreement

<!-- parallelizable: false -->

- [ ] Step 3.1: Confirm one event and one outbox row per Start, mode carried: run `tests/app/test_snap_moment_draw.py`, `tests/app/test_checkin_analytics.py`, `tests/db/test_checkin_events.py` and wp7's `tests/db/test_notify_events.py`; if no test asserts that a drawn Start writes exactly one `session_started` event (mode `camera`) and exactly one `session_started` outbox row, add one test to `tests/app/test_snap_moment_draw.py` asserting both counts and that neither the event payload nor the outbox row's payload contains `fire_at`, a moment's ISO instant or the moment count
  - Why: user requirement (2); research §Not verified (whether any test asserts mode on the outbox row)
  - Success: the tests pass; the counts are asserted
  - Validation: `cd services/api && uv run pytest tests/app/test_snap_moment_draw.py tests/app/test_checkin_analytics.py -q`
- [ ] Step 3.2: Leak check — `grep -rn fire_at services/api/cotraining/app services/api/cotraining/http services/api/cotraining/adapters/db/outbox*` finds only `ports.py` docs, `commands.py` passing a `SecretInstant`, and no log call or payload builder
  - Why: user requirement (2); research §Not verified
  - Success: no hit in an event, outbox payload or log statement
  - Validation: the grep above, reviewed (manual verification)

### [ ] Phase 4: Record round 3

<!-- parallelizable: false -->

- [ ] Step 4.1: `docs/DECISIONS.md`, after item 12 of "W12a decisions (slice wp4-session-start-draw, 2026-12-30)" (line 1088): add item 13, one line: round 3 (2026-12-31) onto main 71619bb; 12 files resolved keep-both; 0015 re-pointed to 0014, `HEAD_REVISION` 0015; contracts regenerated; Start's one `session_started` event and wp7's one outbox row agree on the mode; the downgrade test reads 0015's parent from its file; and each check.mjs retry, if any
  - Why: user requirement (3)
  - Success: one new numbered line
  - Validation: `grep -n "Round 3" docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: No marker remains: `git -C C:/dev/af-wt/wp4-session-start-draw-r3 grep -n '^<<<<<<<\|^>>>>>>>' -- . ':!*.png'` prints nothing
- [ ] Step 5.2: Stage the slice (`git -C <worktree> add` the touched paths; never commit) and run `node scripts/check.mjs` from the worktree root
  - Commands: `node scripts/check.mjs`
  - On a failure only in tests/db with XX000 on `ct_owner`, a duplicate `pg_authid` key or a deadlock: poll `docker exec cotraining-postgres-1 psql -U postgres -Atc "SELECT datname FROM pg_database WHERE datname LIKE 'ct_test_%'"` every minute, up to 60 minutes, until empty; rerun; up to 12 times; note each retry in the changes log and the DECISIONS line
- [ ] Step 5.3: Fix minor issues inline (ruff format, unused imports, mypy)
- [ ] Step 5.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- No conflict marker in the tree — Command: `git grep -n '^<<<<<<<' -- . ':!*.png'` prints nothing — Traces to: user requirement (resolve first)
- One alembic head, 0015 on 0014 — Command: `cd services/api && uv run alembic heads` — Traces to: user requirement (1)
- Contracts current — Command: `npm run check -w @cotraining/contracts` — Traces to: user requirement (regenerate)
- Full verification — Command: `node scripts/check.mjs` exits 0 — Traces to: STAGE-INPUT Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- AGENTS.md's merged line keeps both slices' facts — How to verify: read the line against both sides in `git show 71619bb:services/api/AGENTS.md` and round 1's — Traces to: research §Implementation impact
- No `fire_at` in a log statement — How to verify: read the Step 3.2 grep hits — Traces to: user requirement (2)

## Testing

Characterisation is the existing suites on both sides: wp7's notify and outbox tests, pair chat's chat migration tests, the lock in `tests/db/support.py`, and round 1's draw, store, migration and route tests all run unchanged except the one downgrade test whose target moves (Step 2.2). Step 3.1 adds at most one test pinning one event and one outbox row per drawn Start. Negative control for Step 2.2: with `down_revision` temporarily back at "0012", the rewritten test must still pass and assert 0012 (it follows the file); with the test's target hard-coded to "0013" it must fail on the `alembic_version` assertion. Restore with `git checkout --` is not possible for staged-with-markers files, so make the control edit in memory only (a scratch copy run with pytest `--rootdir`), never in the tracked file.

Why it was not caught: N/A - change, not a defect.

## Falsifiable Verification

- 0015 sits on 0014 and is the only head. Fails when: `uv run alembic heads` prints two heads or a head other than 0015.
- Start and wp7 write one event and one outbox row with the drawn mode. Fails when: the Step 3.1 test counts two `session_started` events or rows, or reads mode `manual` for a drawn Start.
- No moment leaks. Fails when: an event payload, outbox payload or captured DEBUG log of a drawn Start contains `fire_at` or a moment instant (`tests/http/test_start_draw_routes.py`, Step 3.1 test).
- Grants match the head. Fails when: `tests/db/test_grants.py` reports a difference between `grants.py` and the migrated 0015 database.
- The lock is kept. Fails when: `grep ROLE_LOCK_KEY services/api/tests/db/support.py` prints nothing.

## Bug Class and Guard

N/A - change: no defect class is fixed.

## Risks

- tests/db races on the shared Postgres despite the lock — Mitigation: the task's poll-and-retry rule (Step 5.2), each retry noted.
- Contract generation fails while a Python file still has a marker — Mitigation: Step 1.10 runs after Steps 1.2 to 1.9.
- A keep-both in `grants.py` leaves an entry unclosed (research: cut mid-expression) — Mitigation: Step 1.3 imports the module; `test_grants.py` in Step 2.3.
- Another test asserts 0015's parent is 0012 — Mitigation: `grep -rn '"0012"' services/api/tests/db` after Step 2.2 and fix only snap-moments tests; others belong to their slices.

## Open Decisions (resolve before implementing)

- Whether `QuietPolicy` stays in `commands.py` — Recommended: drop it when only the import references it (ruff would fail otherwise). Impact if deferred: ruff fails check.mjs.
- Whether to add the Step 3.1 count test when an existing one covers it — Recommended: add only when none exists. Impact if deferred: the one-event agreement rests on reading, not a test.

## Out of Scope

- The `Scheduler` port, the moment job, push at a moment, capture, upload, realtime channel — Reason: D6 bounds and W12a decision 11.
- Carrying the session's mode into later product events — Reason: named follow-up in W12a decision 12.
- `planned_minutes` and moments in the data export — Reason: W12a decision 11 (wp9 follow-up); erasure coverage is kept as round 0 decided.
- `apps/`, `scripts/spikes/`, `infra/`, any new dependency, any remote, deploy, az, gh or eas call — Reason: task bounds.
- The binary marker-like bytes in `design/art/token/probes/probe-c-stoneware.png` — Reason: research §Scope, binary noise, not a conflict.
