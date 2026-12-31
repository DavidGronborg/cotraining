<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-session-start-draw-r3 | agent: research:wp4-session-start-draw-r3 -->
# Research: wp4-session-start-draw round 3 (integration with wp7, pair chat and the DB-test lock)

**Commit:** 71619bb5fb671da35c34cd08c58e3f460a0e5015
**Branch:** run/wp4-session-start-draw-r3
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-session-start-draw-r3)
**Date:** 2026-12-31

Round 1's staged work (pure moment draw at Start, `snap_moments`, migration 0015) is applied onto main 71619bb with conflict markers. Main now holds wp5 (0012), wp7 (0013, session_started producer), the DB-test role lock and pair chat (0014). Paths are relative to `services/api/`.

## Scope and Success Criteria

- Scope: resolve 12 conflicted files keeping both sides; re-point 0015 to 0014; HEAD_REVISION 0015; make Start and wp7's session_started producer agree; run `node scripts/check.mjs`. Out: apps/, scripts/spikes/, infra/, new dependencies, any capture, push, channel or deploy.
- Assumptions: "ours" = main side (wp7, pair chat, lock); "theirs" = round 1. Round 0/1 decisions stand (erasure and export cover snap_moments as codes only). The marker in `design/art/token/probes/probe-c-stoneware.png` is binary noise, not a conflict.
- Success criteria: the planner can resolve each marker without re-reading; one alembic head; no `fire_at` or moment in any event, outbox row or log.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-session-start-draw --repo <worktree> --term snap_moments --term wp4-session-start-draw` exited 1 with 161 hits: 0 commits, 0 branches; every hit is this slice's own rounds, pickaxe on foundation/planning commits (dom-moment-draw 07ee44c, wp2 676b455, wp7 67bdffe mention snap_moments in docs and grants only), or tracking files in sibling union worktrees. `git log -S snap_moments main` shows no commit adding the table or the draw to main. Related, not the same change: wp7 67bdffe.
- Task kind: change - STAGE-INPUT taskKind.
- Premise: CONFIRMED - (a) markers exist in exactly the 12 named files (`grep -c '^<<<<<<<'`: openapi 1, schema.d.ts 1, AGENTS.md 1, grants.py 2, uow.py 2, commands.py 2, erasure/model.py 1, events.py 1, ports.py 1, composition.py 1, tests/db/support.py 1, fakes.py 9); (b) `alembic/versions/0015_snap_moments.py:47-48` has revision "0015" on down_revision "0012", while `0014_pair_chat.py:43-44` is revision "0014" on "0013"; (c) `tests/db/support.py:46-65` conflicts HEAD_REVISION "0014" against "0015"; (d) `app/checkin/commands.py:419-451` Start already calls wp7's `push(... Trigger.session_started ...)` once and emits one `checkin_event(SESSION_STARTED ...)`.

## Research Questions

1. What does each conflict hold on each side, and can both be kept?
2. Does the one-event Start and producer agreement already hold after the merge?
3. What must change for the migration chain and grants?
4. How are the contracts regenerated?

## Selected Approach

Keep-both resolution file by file, re-point 0015 to 0014, regenerate contracts, then verify with check.mjs.

**Rationale:** every conflict is an adjacent addition, not a semantic one: main added nudges and chat members, round 1 added snap_moments members, and no line is changed by both (sections read at the cited lines). Start already carries one producer call and one event (commands.py:433-451).

**Pattern reference:** `cotraining/adapters/db/grants.py:572-607` (per-table entries); the 0015 docstring (lines 31 and 39) already names the re-point as expected.

**Implementation impact (preview, not a plan):**

- `adapters/db/grants.py`: docstring keeps both the 0013/0014 paragraph and the 0015 paragraph; the table dict keeps `partner_nudges`, `timeline_items` and `snap_moments`. Both entries are cut mid-expression at the marker (the closing `),` after `>>>>>>> theirs` belongs to whichever entry comes last), so close each entry explicitly. Check the grants catalogue test still matches 0012 to 0014 plus 0015.
- `adapters/db/uow.py`: properties `nudges`, `chat`, `snap_moments` on the SQL unit and on the wrapper; docstring merged; imports for all three stores.
- `app/ports.py`: protocol properties `nudges`, `chat`, `snap_moments`, each with its own docstring and `...` (the marker splits the `chat` body from the shared `...`).
- `app/checkin/commands.py`: imports keep `POLICY` (used at :235) and round 1's `draw_moments`, `SessionTooShort`, `SecretInstant`; `QuietPolicy` is probably dead, since `push` now uses `POLICY[trigger].quiet` (:235): drop it if unused.
- `app/erasure/model.py`: keep `partner_nudges`, `timeline_items` and `snap_moments` entries.
- `app/events.py`, `composition.py` (keep both imports), `tests/fakes.py` (9 hunks; the fake unit needs `nudges`, `chat` and `snap_moments` together), `AGENTS.md` (one long line each side: diff the two lines and keep main's text plus round 1's additions).
- `tests/db/support.py`: take main's block (lock, ROLE_LOCK_KEY, ROLES_USED_ELSEWHERE_SQL) with `HEAD_REVISION = "0015"`.
- `alembic/versions/0015_snap_moments.py`: `down_revision = "0014"`; docstring "Revises: 0014" (line 4 says 0012). Its grants (column grant on `planned_sessions.planned_minutes`, table grants on `snap_moments`) touch no table of 0013 or 0014.
- Contracts: regenerate `packages/contracts/openapi.json` and `src/schema.d.ts` the way the repo CLAUDE.md says, not by hand.

## Evidence

### Codebase

- `app/checkin/commands.py:395-401` - the product event carries the mode the Start wrote (`camera` or `manual`), never a moment, its time or its count.
- `app/checkin/commands.py:419-432` - Start draws only when `planned_minutes` is given and the session is not a re-proof; moments are inserted through the write-only `uow.snap_moments` in the same transaction.
- `app/checkin/commands.py:433-451` - one `push(... Trigger.session_started ...)` (outbox row, never sent) then one `checkin_event(SESSION_STARTED ...)`.
- `app/checkin/commands.py:190-198` - `checkin_event` writes `mode=session.check_in_mode`, so the mode sits in the event where wp7 reads it from the session row.
- `app/checkin/commands.py:206-235` - `push` takes its quiet policy from `POLICY[trigger]`.
- `domain/notify.py:114` - `Trigger.session_started` goes to the partner, immediate.
- `alembic/versions/0015_snap_moments.py:47-48`, `0014_pair_chat.py:43-44`, `tests/db/support.py:46-65` - the chain facts above.
- `adapters/db/grants.py:572-607` - the two sides of the table dict.

### Conventions Observed

- Re-point of a late migration's `down_revision` with a one-line `HEAD_REVISION` edit (support.py:45 comment; 0015 docstring).
- Secret `fire_at`: `ct_api` has INSERT only on `snap_moments`, no SELECT (0015 docstring).

### Not verified in this research

- check.mjs result, the regenerated contracts diff, and whether any test asserts mode on the outbox row. The implementer runs `node scripts/check.mjs` and `grep -rn fire_at cotraining/app cotraining/http` for leakage into events, outbox rows and logs.

## Alternatives Evaluated

### Alternative A: take main's side and re-apply round 1 by hand

- Summary: drop the staged hunks and redo them. Pros: no markers. Cons: redoes 12 files and loses round 1's reviewed bytes.
- Rejected because every conflict is additive (see Selected Approach), so keep-both is smaller.

### Alternative B: hand-merge the generated contracts

- Summary: edit openapi.json and schema.d.ts markers directly. Cons: risks drift between the two files.
- Rejected because the repo's CLAUDE.md says regenerate.

## Open Decisions for the User

- None blocking. Assumption logged: if check.mjs fails only in tests/db with XX000 on ct_owner, a duplicate pg_authid key or a deadlock, wait for no `ct_test_*` database in cotraining-postgres-1 and rerun (up to 12 times), noting each retry.

## Potential Next Research

- The moment job and its fire path - Reason: `snap_moments` has no access-path index by design. Reference: `alembic/versions/0015_snap_moments.py` docstring.
