<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4b-pair-chat-api-r4 | agent: plan:wp4b-pair-chat-api-r4 -->
# Implementation Plan: wp4b-pair-chat-api-r4 (integration round 4: the pair chat onto main daa305f, behind wp7)

**Research:** `.rpi-tracking/research/2026-12-30/wp4b-pair-chat-api-r4-research.md`
**Date:** 2026-12-30
**Task kind:** change - integration round of a reviewed slice onto a main that gained wp7 (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - stale migration-base claims after a landing; the re-point updates every text that names 0012 as the chat's base, and the head is read from one `HEAD_REVISION` constant that the migration tests assert, so a second head fails the chain

Worktree: `C:/dev/af-wt/wp4b-pair-chat-api-r4` (repo cotraining, branch `run/wp4b-pair-chat-api-r4`, main daa305f). Every path below is relative to it. The rules are its `CLAUDE.md` and `services/api/AGENTS.md`; the verification command `node scripts/check.mjs` comes from that `CLAUDE.md` and from the task. Written unattended: the Agent tool is not available to this role, so the plan was made in this context; every assumption is under Open Decisions.

## Overview

Resolve the ten conflict-marked files keeping both wp7's and the chat's additions, re-point revision 0014 onto 0013 with `HEAD_REVISION = "0014"`, keep chat and reaction triggers unwired, confirm erasure covers `partner_nudges` and `timeline_items`, and record round 4 in `docs/DECISIONS.md`.

## Objectives

### User Requirements

- "These files are STAGED WITH CONFLICT MARKERS against wp7 and must be resolved first, keeping both sides' intent ... grep for <<<<<<< before anything else" — Source: task text
- "regenerate packages/contracts the way CLAUDE.md says if the routes changed" — Source: task text
- "(1) Re-point revision 0014 to down_revision 0013 and set HEAD_REVISION 0014; one alembic head; grants consistent with 0012 and 0013." — Source: task text
- "(2) Integrate with wp7: wp7 defined chat and reaction triggers unwired; leave them unwired unless wiring is a one-line natural extension the spec requires now (otherwise named follow-up). Erasure covers both partner_nudges and timeline_items." — Source: task text
- "(3) ... the data export not including the user's own chat messages stays the accepted follow-up (round-0 RT14, DECISIONS item 13); mark it in the slice's DECISIONS as must land before any real user (AC-9.3). Record round 4 in one line. Fix any Major the review finds." — Source: task text
- "Bounds (D6): no camera, media, push or realtime I/O (no WebSocket); no real users; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote. Do not edit apps/, scripts/spikes/ or infra/. No new dependency." — Source: task text
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: task text

### Derived Objectives

- Every hunk resolves as an adjacent addition, wp7 (`nudges`) first, the chat (`chat`) second — Derived from: research §Selected Approach, §Conventions Observed
- Every text that names 0012 as the chat's base names 0013 (0014 docstring, chat migration test docstring, DECISIONS item 11, AGENTS.md if it names a base) — Derived from: research §Implementation impact
- `services/api/AGENTS.md`'s `cotraining.adapters.db` bullet lists `chat` (`SqlChatStore`, revision 0014) beside `nudges` on `SqlUnitOfWork` — Derived from: research §Evidence (uow.py keep-both), CLAUDE.md non-negotiable 7 (docs ship with the code)
- wp7's DECISIONS item 13 ("When the chat lands, a nudge or call-out also writes a timeline row; the landing order decides which slice adds that") is answered: not in this round, it stays the chat's named follow-up "nudges in chat" — Derived from: research §Selected Approach (D6, chat item 8 and 13), `docs/DECISIONS.md:1016`

## Root Cause and Fix

N/A - change: an integration round of a reviewed feature, not a defect fix.

## Context

### Files this plan touches

- `services/api/cotraining/adapters/db/grants.py` — modify (resolve two hunks: docstring, matrix entries)
- `services/api/cotraining/adapters/db/uow.py` — modify (resolve two hunks: docstring, properties)
- `services/api/cotraining/app/erasure/model.py` — modify (resolve one hunk: both `PERSONAL_DATA_MAP` entries)
- `services/api/cotraining/app/events.py` — modify (resolve one hunk)
- `services/api/cotraining/app/ports.py` — modify (resolve one hunk)
- `services/api/cotraining/composition.py` — modify (resolve one hunk: `nudges` and `chat` on `Container`)
- `services/api/tests/db/support.py` — modify (resolve one hunk: `HEAD_REVISION = "0014"`)
- `services/api/tests/fakes.py` — modify (resolve seven hunks)
- `services/api/tests/http/conftest.py` — modify (resolve two hunks: `_nudges` and `_chat` helpers, `Container` kwargs)
- `services/api/tests/http/test_pact_membership.py` — modify (resolve one hunk: both route lists)
- `services/api/alembic/versions/0014_pair_chat.py` — modify (`Revises:` and `down_revision` to 0013; docstring base)
- `services/api/tests/db/test_chat_migration.py` — modify (the `_below_chat` docstring names 0013)
- `docs/DECISIONS.md` — modify (item 11 base; item 13 export marked must land before any real user; one "Integration round 4" line)
- `services/api/AGENTS.md` — modify (`cotraining.adapters.db` bullet gains `chat`)
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerate; expected unchanged (verification artefacts)
- `services/api/alembic/versions/0013_partner_nudges.py` — read-only reference (landed; never edited)
- `services/api/cotraining/domain/notify.py`, `services/api/cotraining/http/__init__.py`, `services/api/cotraining/adapters/db/erasure.py`, `services/api/tests/db/test_erasure_coverage.py`, `services/api/tests/db/test_grants.py`, `services/api/tests/db/test_nudge_migration.py` — read-only reference
- `.rpi-tracking/changes/2026-12-30/wp4b-pair-chat-api-r4-changes.md` — add (the implementer's log)

### Standards to follow

- `CLAUDE.md` (worktree) — `node scripts/check.mjs` is the one verification; contracts are regenerated with `npm run generate -w @cotraining/contracts`, never hand-merged
- `services/api/AGENTS.md` — the head is read from `HEAD_REVISION`; frozen migration history (a landed revision is never edited); a new trigger needs a `POLICY` row and a producer test (none is added here)
- Round-1 keep-both pattern — `docs/DECISIONS.md` "Integration round 1" item 1; `.rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md:63`
- D6 / cotraining-D10 (`delivery/cotraining/decisions/2026-12-30-1.md` in the platform repo) — text over HTTP only; no push, realtime, media or camera

### External dependencies

- None new. Compose Postgres (`cotraining-postgres-1`, user `cotraining`, `infra/compose.yaml:60`) for the DB tests, shared with the running slice dev-db-test-role-lock (W12j).

## Adjacent Code

- `services/api/alembic/versions/0013_partner_nudges.py:38-39` — wp7's revision on 0012; landed, so it does not change; 0014 moves onto it.
- `services/api/cotraining/domain/notify.py:136-137` — `Trigger.chat_message` and `Trigger.reaction` are `Timing.unwired`; they stay so (no producer: D6 forbids push, chat DECISIONS item 8 says no outbox row).
- `services/api/cotraining/http/__init__.py:106,110` — both `include_router(nudges.router)` and `include_router(chat.router)` already present after the auto-merge; no change.
- `services/api/tests/fakes.py:1346,1354` — the constructor body already sets both `self._chat` and `self._nudges` (auto-merged); the hunks only add the matching argument, saved snapshot, property, snapshot, reset and restore.
- `services/api/cotraining/adapters/db/erasure.py:137` — clears the erased user's `timeline_items.body`; `partner_nudges` needs no write (pseudonyms); no change.
- `services/api/tests/db/test_nudge_migration.py:120-129` — downgrades to 0012; with 0014 above, the downgrade passes 0014's refuse-while-rows check on an empty table; no change, but it must run green.

## Simplest Version Considered

Resolve the markers keep-both, change `down_revision` and `HEAD_REVISION`, run the check. This plan adds only the text that would otherwise go stale (0014's docstring, the chat migration test docstring, DECISIONS item 11, the AGENTS.md uow bullet) and the two DECISIONS edits the task asks for. It does not wire triggers, write a timeline row for a nudge, or widen the export.

## Implementation Checklist

### [ ] Phase 1: Resolve the conflict markers

<!-- parallelizable: false -->

- [ ] Step 1.1: List every marker: `grep -rn '^<<<<<<<\|^=======$\|^>>>>>>>' services packages docs` in the worktree
  - Why: task "grep for <<<<<<< before anything else"; research §Start Gates premise (1)
  - Success: markers only in the ten named files, at the lines research cites
  - Validation: the grep output
- [ ] Step 1.2: Resolve `services/api/cotraining/adapters/db/grants.py:52-61` (docstring: the 0013 paragraph, then the 0014 paragraph) and `:564-584` (close `partner_nudges` with `},`, then the whole `timeline_items` entry, which keeps the shared `},` as its close)
  - Why: research §Implementation impact (grants.py)
  - Success: no marker; the matrix holds both `partner_nudges` and `timeline_items` keys with their original privileges
  - Validation: `uv run --directory services/api python -c "from cotraining.adapters.db.grants import *"` imports, and `test_grants.py` in Phase 4
- [ ] Step 1.3: Resolve `services/api/cotraining/adapters/db/uow.py:10-16` (one sentence naming `nudges` and `chat`, both W12a) and `:111-119` (both properties, each with its own `@property`, blank line between); confirm both `SqlNudgeStore` and `SqlChatStore` imports and constructions exist
  - Why: research §Implementation impact (uow.py)
  - Success: `SqlUnitOfWork` exposes `nudges` and `chat`
  - Validation: mypy in Phase 4
- [ ] Step 1.4: Resolve `services/api/cotraining/app/erasure/model.py:133-146`: `partner_nudges` entry then `timeline_items` entry, comments kept
  - Why: task (2) "Erasure covers both"; research §Evidence (erasure/model.py)
  - Success: `PERSONAL_DATA_MAP` has both keys with the mappings research lists
  - Validation: `tests/db/test_erasure_coverage.py` in Phase 4
- [ ] Step 1.5: Resolve `services/api/cotraining/app/events.py:102-108` and `services/api/cotraining/app/ports.py:110-116`, keeping wp7's nudge members first and the chat's members after
  - Why: research §Implementation impact
  - Success: no marker; both event types and both port members present
  - Validation: mypy in Phase 4
- [ ] Step 1.6: Resolve `services/api/cotraining/composition.py:84-88`: `nudges: NudgeService` then `chat: ChatService` as adjacent `Container` fields (and their build lines if in the hunk)
  - Why: research §Implementation impact (composition.py)
  - Success: `Container` carries both
  - Validation: mypy and `tests/http` in Phase 4
- [ ] Step 1.7: Resolve `services/api/tests/db/support.py:41-45` to the single line `HEAD_REVISION = "0014"`, the comment above it kept
  - Why: task (1); research §Evidence (support.py)
  - Success: one assignment, value "0014"
  - Validation: `grep -n HEAD_REVISION services/api/tests/db/support.py`
- [ ] Step 1.8: Resolve the seven hunks of `services/api/tests/fakes.py` (docstring list names `nudges` and `chat`; constructor arguments `nudges` then `chat`; `_saved_nudges` and `_saved_chat`; both properties, each with `@property`; both snapshots in `__aenter__`; both resets on commit; both restores on rollback)
  - Why: research §Implementation impact (fakes.py); Adjacent Code (constructor body already sets both)
  - Success: no marker; the fake unit undoes nudge and chat writes on rollback
  - Validation: `tests/app/test_chat_commands.py` and wp7's nudge app tests in Phase 4
- [ ] Step 1.9: Resolve `services/api/tests/http/conftest.py:91-105` into two complete functions, `_nudges` returning `NudgeService(uow_factory=..., clock=..., ids=..., settings=...)` and `_chat` returning `ChatService(...)` with the same arguments, and `:122-126` to both `nudges=_nudges(world)` and `chat=_chat(world)` kwargs
  - Why: research §Implementation impact (conftest.py: the shared body tail must be duplicated)
  - Success: both helpers exist and each returns its service
  - Validation: `tests/http` in Phase 4
- [ ] Step 1.10: Resolve `services/api/tests/http/test_pact_membership.py:52-59`: both route lists (the nudge routes, then the timeline routes)
  - Why: research §Implementation impact
  - Success: the enumeration covers `/v1/pacts/{pact_id}/nudges` and the two pact timeline routes
  - Validation: that test in Phase 4
- [ ] Step 1.11: Repeat Step 1.1's grep
  - Why: task "must be resolved first"
  - Success: no output
  - Validation: the grep

### [ ] Phase 2: Re-point the migration and the stale base texts

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/alembic/versions/0014_pair_chat.py`, set `Revises: 0013` (line 4) and `down_revision = "0013"` (line 45); line 8 says nothing of revisions 0001 to 0013 is touched; lines 30-32 say the revision sits on 0013 (wp7-triggers-nudges, landed at 67bdffe) and 0015 (wp4-session-start-draw) re-points when it lands later. Upgrade, downgrade and `_GRANTS`/`_REVOKES` unchanged
  - Why: task (1); research §Evidence (0014 on 0012, two heads)
  - Success: one alembic head, 0014
  - Validation: `uv run --directory services/api alembic heads` prints one head `0014` (no database needed); otherwise the migration tests in Phase 4
- [ ] Step 2.2: In `services/api/tests/db/test_chat_migration.py:25-26`, the `_below_chat` docstring says "0013 after round 4" in place of "0012 after round 1"; no value changes (it reads `down_revision` from the file)
  - Why: research §Implementation impact (test_chat_migration.py)
  - Success: docstring current; test logic untouched
  - Validation: `git diff` shows only the docstring
- [ ] Step 2.3: Grants check, no edit: 0014 grants only on `timeline_items`, 0013 only on `partner_nudges`, 0012 only on `pacts` and `pact_members`; confirm by reading `_GRANTS` of the three revisions and the `grants.py` matrix after Step 1.2
  - Why: task (1) "grants consistent with 0012 and 0013"; research §Evidence (disjoint tables)
  - Success: no table is granted by two of the three revisions; the matrix equals the union
  - Validation: `tests/db/test_grants.py` in Phase 4

### [ ] Phase 3: Integration verdicts and the decision record

<!-- parallelizable: false -->

- [ ] Step 3.1: Leave `Trigger.chat_message` and `Trigger.reaction` unwired (`services/api/cotraining/domain/notify.py:136-137`, no edit); no outbox row from `ChatService`, no timeline row from `NudgeService`
  - Why: task (2); research §Selected Approach and Alternative A (more than one line; D6 forbids push)
  - Success: `git diff` touches neither `notify.py` nor `app/notify/`
  - Validation: `git -C <worktree> diff --stat -- services/api/cotraining/domain/notify.py services/api/cotraining/app/notify` prints nothing
- [ ] Step 3.2: In `docs/DECISIONS.md` item 11 (`:1043`), state that revision 0014 sits on 0013 (round 4, `down_revision = "0013"`, after wp7-triggers-nudges landed at 67bdffe) and that 0015 re-points when it lands later; leave "Integration round 1" item 2 as history
  - Why: research §Implementation impact (stale text)
  - Success: item 11 names 0013
  - Validation: `grep -n '0014 sits on' docs/DECISIONS.md`
- [ ] Step 3.3: In `docs/DECISIONS.md` item 13 (`:1042`), the export bullet reads: the user's own messages in the data export (AC-9.3), accepted follow-up (round-0 RT14), **must land before any real user**
  - Why: task (3)
  - Success: the phrase "must land before any real user" sits on the export follow-up
  - Validation: `grep -n 'must land before any real user' docs/DECISIONS.md`
- [ ] Step 3.4: Add `### Integration round 4 (main daa305f, 2026-12-30)` after the chat's round-1 section in `docs/DECISIONS.md`, with one line: the round-1 work applied onto main daa305f behind wp7-triggers-nudges (67bdffe); ten files kept both sides; 0014 re-pointed to 0013, `HEAD_REVISION` 0014; grants unchanged (disjoint tables); erasure covers `partner_nudges` (pseudonyms) and `timeline_items` (body cleared); `chat_message` and `reaction` triggers and a nudge's timeline row stay unwired (item 13 "push for a chat message", "nudges in chat"; answers wp7 W12a item 13); contracts regenerated; decision record cotraining-D10 (`delivery/cotraining/decisions/2026-12-30-1.md` in the platform repository)
  - Why: task (3) "Record round 4 in one line"; Derived Objectives (wp7 item 13)
  - Success: one heading, one line
  - Validation: `grep -n 'Integration round 4 (main daa305f' docs/DECISIONS.md`
- [ ] Step 3.5: In `services/api/AGENTS.md:29`, the `SqlUnitOfWork` member list names `chat` (`SqlChatStore`, revision 0014) beside `nudges` (W12a)
  - Why: Derived Objectives (docs ship with the code)
  - Success: the bullet lists both
  - Validation: `grep -n 'SqlChatStore' services/api/AGENTS.md` shows line 29 and the chat bullet

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Regenerate the contracts: `npm run generate -w @cotraining/contracts`; expect no diff against the staged `openapi.json` and `schema.d.ts` (the routes did not change this round); if there is a diff, keep the generated output and name it in the changes log
  - Why: task "regenerate packages/contracts the way CLAUDE.md says"; research §Implementation impact
  - Success: generated files equal the staged ones, or the diff is logged
  - Validation: `git diff --stat -- packages/contracts`
- [ ] Step 4.2: Stage the slice (`git -C <worktree> add -A -- services docs packages .rpi-tracking`; staging, never a commit) and run `node scripts/check.mjs` from the worktree
  - Commands: `node scripts/check.mjs`
  - Why: task "Verification: node scripts/check.mjs exits 0 with the slice staged"
  - Success: exit 0; ruff, ruff format, mypy, pytest (incl. `test_grants.py`, `test_erasure_coverage.py`, `test_chat_migration.py`, `test_nudge_migration.py`, `test_pact_membership.py`, `test_notify_policy_table.py`), scan and contracts all green
- [ ] Step 4.3: On SQLSTATE XX000 on `ct_owner`, a duplicate `pg_authid` key, a deadlock, a `ct_test_*` database collision or a jest timeout under load: a concurrent run (W12j). Poll every minute, up to 60 minutes, until `docker exec cotraining-postgres-1 psql -U cotraining -d cotraining -tAc "select count(*) from pg_database where datname like 'ct_test_%'"` prints 0, then rerun, up to 12 times; log each retry with its time and cause in the changes log
  - Why: task note on W12j; research §Evidence (role `postgres` does not exist; the compose user is `cotraining`)
  - Success: a green run, or 12 logged retries and a stop
- [ ] Step 4.4: Fix minor issues inline (ruff format, lint, obvious type errors from the merge)
- [ ] Step 4.5: For anything beyond minor (a real test failure not caused by a concurrent run, a Major): stop, document it in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- No conflict marker remains — Command: `grep -rn '^<<<<<<<\|^>>>>>>>' services packages docs` prints nothing — Traces to: task
- One alembic head, 0014 on 0013 — Command: `uv run --directory services/api alembic heads` — Traces to: task (1)
- Grants consistent and erasure complete — Command: `node scripts/check.mjs` (pytest runs `test_grants.py`, `test_erasure_coverage.py`, `test_erasure_store.py`) — Traces to: task (1), (2)
- Triggers stay unwired — Command: `git diff --stat -- services/api/cotraining/domain/notify.py services/api/cotraining/app/notify` prints nothing — Traces to: task (2)
- DECISIONS carries the export mark and the round-4 line — Command: `grep -n 'must land before any real user\|Integration round 4' docs/DECISIONS.md` — Traces to: task (3)
- The slice verifies — Command: `node scripts/check.mjs` exits 0 with the slice staged — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Each keep-both resolution preserves both sides' intent (no wp7 line dropped, no chat line dropped) — How to verify: compare `git diff main -- <file>` for the ten files with the round-1 changes log and wp7's commit 67bdffe — Traces to: task "keeping both sides' intent"

## Testing

No behaviour changes in this round, so the existing suites are the characterisation: wp7's nudge tests and the chat's tests must both pass on the merged tree. The migration tests (`test_chat_migration.py`, `test_nudge_migration.py`, `test_checkin_migration.py`) assert the head through `HEAD_REVISION` and the chat's base through its file, so a wrong re-point fails them. `test_grants.py` compares the declared matrix with the migrations; `test_erasure_coverage.py` fails any user-id column missing from `PERSONAL_DATA_MAP`, which is the negative control for a dropped erasure entry. `test_notify_policy_table.py` fails if a trigger row is added or lost.

Why it was not caught: N/A - change, an integration round

## Falsifiable Verification

- 0014 revises 0013 and is the only head. Fails when: `alembic heads` prints two heads, or `test_chat_migration.py`/`test_nudge_migration.py` fails on the head assertion
- Grants are consistent with 0012 and 0013. Fails when: `test_grants.py` reports a matrix/migration difference on `partner_nudges`, `timeline_items`, `pacts` or `pact_members`
- Erasure covers both tables. Fails when: `test_erasure_coverage.py` names an unclassified column of `partner_nudges` or `timeline_items`
- Both features' fakes and containers work. Fails when: any of `tests/app/test_chat_commands.py`, `tests/http/test_chat_routes.py`, wp7's nudge app or HTTP tests, or `test_pact_membership.py` fails
- The routes did not change. Fails when: `npm run generate -w @cotraining/contracts` leaves a diff in `packages/contracts` that the changes log does not explain

## Bug Class and Guard

N/A - change, an integration round of a reviewed feature; the existing head and coverage tests are the guards.

## Risks

- A hunk resolved by dropping one side (for example the shared `},` in grants.py, or the shared body tail in conftest.py) — Mitigation: Steps 1.2 and 1.9 name the exact shape; mypy, `test_grants.py` and the HTTP tests fail on a dropped side.
- DB tests fail on a concurrent W12j run and read as a slice failure — Mitigation: Step 4.3's poll-and-retry, each retry logged.
- `test_nudge_migration.py`'s downgrade to 0012 now also downgrades 0014 — Mitigation: 0014's downgrade refuses only while rows exist; the test runs on an empty table; Step 4.2 runs it rather than assuming.
- The contracts regenerate with an unexpected diff from the merge — Mitigation: Step 4.1 keeps the generated output and logs it.

## Open Decisions (resolve before implementing)

- Wire the chat and reaction triggers, or a nudge's timeline row (wp7 DECISIONS item 13)? — Recommended: no; named follow-ups ("push for a chat message through the outbox", "nudges in chat", chat item 13). Taken unattended on the research's reasoning (D6 forbids push; more than one line). Impact if deferred: none before the WP4 gate.
- Round-0 minors RT1 to RT10 — Recommended: leave open; the task asks for Majors only and the review found none. Impact if deferred: polish only.
- "record delivery/cotraining/decisions/2026-12-30-1.md in the platform repo" — Assumed: the existing cotraining-D10 record is cited in the round-4 line; the platform file is not edited (outside this worktree and this slice's writes). Impact if wrong: the main session adds a line there.

## Out of Scope

- The user's own chat messages in the data export — Reason: accepted follow-up (round-0 RT14, DECISIONS item 13); only its marking is in scope.
- Wiring `chat_message`/`reaction` triggers, push, outbox rows, realtime, media or camera — Reason: D6, cotraining-D10.
- Editing revision 0013 or any landed migration — Reason: frozen history; 0013 is on main.
- `apps/`, `scripts/spikes/`, `infra/`, new dependencies — Reason: task bounds.
- Any deploy, az, gh, eas or git remote call, and any commit — Reason: task bounds; the main session commits.
- `wp9-report-chat-message` — Reason: named follow-up (DECISIONS item 12).
