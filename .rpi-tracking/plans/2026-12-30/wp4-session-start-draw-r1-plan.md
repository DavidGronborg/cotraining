<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-session-start-draw-r1 | agent: plan:wp4-session-start-draw-r1 -->
# Implementation Plan: wp4-session-start-draw round 1 (integration onto main 5ce5a26, RT2)

**Research:** `.rpi-tracking/research/2026-12-30/wp4-session-start-draw-r1-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind` is `change`; research Start Gates: already shipped NO, premise CONFIRMED
Recurrence verdict: DOWN - the class "an analytics event that misreports the check-in mode it was written with" goes down because the Start handler returns the mode it wrote and a test fails when a drawn Start records manual

Paths below are relative to the worktree `C:/dev/af-wt/wp4-session-start-draw-r1` (repository cotraining); `services/api/` is abbreviated `api/` where it helps. Unattended run: nobody could be asked, so the open decisions are taken on their recommendations and logged below.

## Overview

Resolve the six staged conflict files keep-both, re-point revision 0015 onto 0012, make a drawn Start report `camera` to analytics (W12a union review RT2) with a test, fix the one test constructor main added without `random`, regenerate the contracts and record round 1 in `docs/DECISIONS.md`.

## Objectives

### User Requirements

- "These files are STAGED WITH CONFLICT MARKERS and must be resolved first, keeping both main's and the slice's intent: services/api/AGENTS.md, services/api/cotraining/adapters/db/grants.py, services/api/cotraining/app/checkin/commands.py, services/api/cotraining/app/ports.py, services/api/cotraining/composition.py, services/api/tests/db/support.py." — Source: task text
- "(1) Migration: re-point this slice's revision 0015 to down_revision 0012 and set HEAD_REVISION to 0015 in tests/db/support.py; grants stay consistent with 0012's ... do not touch their numbers." — Source: task text
- "(2) Fix the W12a union review RT2 ... a drawn (camera-mode) Start must be reported with its real mode, without the event carrying any moment or fire_at. Add a test." — Source: task text
- "(3) Check other integration with what landed. Update the slice's DECISIONS section and record round 1. Fix any Major the review finds." — Source: task text
- Bounds (D6): no capture, push, channel, camera, media or realtime I/O; synthetic only; no secrets; no deploy, az, gh, eas or git remote; no edit under `apps/`, `scripts/spikes/`, `infra/`; no new dependency. — Source: task text
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: task text

### Derived Objectives

- `tests/app/test_checkin_analytics.py` builds `CheckInService` without `random`, a TypeError after the merge; pass the world's seeded source. — Derived from: research §Selected Approach item 9
- The 0015 downgrade test targets 0012, so it proves only 0015's reversal and keeps 0012's grants. — Derived from: research §Evidence (`test_snap_moments_migration.py:151-163`)
- The generated contracts reflect the merged app. — Derived from: research §Implementation impact item 10

## Root Cause and Fix

N/A - change: an integration round, not a bug fix. RT2 is a defect main's analytics slice introduced against this slice's new mode; the fix (Phase 3) passes the mode the Start wrote instead of the literal `CheckInMode.MANUAL`.

## Context

### Files this plan touches

- `services/api/AGENTS.md` — modify (resolve conflict, lines 5-9)
- `services/api/cotraining/adapters/db/grants.py` — modify (resolve conflict, docstring lines 49-60)
- `services/api/cotraining/app/checkin/commands.py` — modify (resolve conflicts at 315-319 and 326-338; RT2 at the `start()` handler, ~393-437)
- `services/api/cotraining/app/ports.py` — modify (resolve conflict, 22-26)
- `services/api/cotraining/composition.py` — modify (resolve conflict, 169-174)
- `services/api/tests/db/support.py` — modify (resolve conflict, 41-45)
- `services/api/alembic/versions/0015_snap_moments.py` — modify (docstring lines 4, 9, 37-38; `down_revision` line 48)
- `services/api/tests/db/test_snap_moments_migration.py` — modify (downgrade test, 151-163)
- `services/api/tests/app/test_checkin_analytics.py` — modify (`AnalyticsWorld.wire` 36-48; new RT2 tests)
- `docs/DECISIONS.md` — modify (W12a wp4-session-start-draw section from line 982: decision 10 and a round-1 record)
- `packages/contracts/openapi.json` — regenerate (verification artefact)
- `packages/contracts/src/schema.d.ts` — regenerate (verification artefact)
- `services/api/alembic/versions/0012_pact_completion_grants.py` — read-only reference (parent revision, its grants)
- `services/api/cotraining/app/analytics.py` — read-only reference (`EventProperties`, 50-63)
- `services/api/tests/app/test_snap_moment_draw.py` — read-only reference (`_planned` at 49-51, event test at 204-225)
- `services/api/tests/app/checkin_support.py`, `services/api/tests/fakes.py` — read-only reference (`CheckInWorld.random`, `snap_store.drawn`)
- `services/api/tests/db/test_pact_completion_migration.py` — read-only reference (`BEFORE = "0010"` stays)

### Standards to follow

- `C:/dev/cotraining/CLAUDE.md` (worktree copy) — `node scripts/check.mjs` is the one verification entry point; domain logic pure, randomness injected (`tools/scan.py`).
- `services/api/AGENTS.md` — the package's rules.
- Keep-both conflict resolution: take both sides' lines as they are, so the seal reads the files `rebased` (rpi-conventions, "Merging a reviewed slice", step 3).
- Moment secrecy (AC-4.6, `commands.py` module docstring, `analytics.py:50`): no event, response or log line carries a moment's time or count.

### External dependencies

- None new. Local compose Postgres (`cotraining-postgres-1`) for the DB tests; shared with other workflows (see Risks).

## Adjacent Code

- `api/cotraining/app/checkin/commands.py:113` — `MANUAL = EventProperties(mode=CheckInMode.MANUAL)`, the default of `_record` for submit, missed, disputed, verified and rescue; does not change this round (Open Decision 1, option a).
- `api/cotraining/app/checkin/commands.py:178-190` — `checkin_event` already writes `mode=session.check_in_mode` into the stored `session_started`; unchanged, and the RT2 fix aligns the analytics event with it.
- `api/cotraining/app/analytics.py:50-63` — `EventProperties` holds only `mode` and `reproof`; unchanged, which is why no moment can reach the event.
- `api/alembic/versions/0012_pact_completion_grants.py` — grants on `pacts` and `pact_members` only; unchanged, disjoint from 0015's `planned_sessions.planned_minutes` and `snap_moments`.
- `api/tests/db/test_pact_completion_migration.py:33` — `BEFORE = "0010"`, 0012's own parent; unchanged.
- `api/tests/db/test_migration_admin.py:233-243` — the slice's STRIPPED case for 0015; unchanged (0012 has no schema-create grant).

## Simplest Version Considered

The smallest change is: strip the markers keep-both, change `down_revision` to "0012" and `HEAD_REVISION` to "0015", and replace `CheckInMode.MANUAL` at the RT2 site with the written mode. That leaves `test_checkin_analytics.py` failing with a TypeError (no `random`), the downgrade test reverting 0012 too, and a 0015 docstring that names the wrong parent, so the plan adds those three fixes, the RT2 test the task asks for, the regenerated contracts and the DECISIONS record. It does not carry the mode into the later events (Open Decision 1).

## Implementation Checklist

### [ ] Phase 1: Resolve the staged conflicts keep-both

<!-- parallelizable: false -->

- [ ] Step 1.0: Run `git -C C:/dev/af-wt/wp4-session-start-draw-r1 grep -n -e '^<<<<<<<' -e '^=======' -e '^>>>>>>>' -- services docs packages` before any edit
  - Why: task text ("grep for <<<<<<< before anything else")
  - Success: hits only in the six files named, at AGENTS.md:5, grants.py:49, commands.py:315 and :326, ports.py:22, composition.py:169, support.py:41 (research §Start Gates). Any other hit: stop and record it in the changes log.
  - Validation: the grep command itself
- [ ] Step 1.1: `services/api/AGENTS.md` lines 5-9: keep the `ours` paragraph (main's, with "then pact completion (W12a),") and append to its end, after "(see "Erasure, export and retention" below).", the `theirs` final sentence beginning "Since W12a (`wp4-session-start-draw`, AC-4.6) a Start with `{"planned_minutes": n}` ..." verbatim; delete the `theirs` copy of the shared text and the three marker lines
  - Why: research §Implementation impact item 1
  - Success: one Overview paragraph containing both "then pact completion (W12a)" and "Since W12a (`wp4-session-start-draw`"; no markers
  - Validation: `grep -c "then pact completion (W12a)\|Since W12a (\`wp4-session-start-draw\`" services/api/AGENTS.md` prints 1 (one line)
- [ ] Step 1.2: `services/api/cotraining/adapters/db/grants.py` lines 49-60: write "``reports`` or ``blocks`` (round 4)." once, then main's pact-completion sentences (revision 0012) as they are, then the slice's sentences from "The snap moments (revision 0015, W12a" to "``ct_readonly`` reads it." as they are; delete markers
  - Why: research §Implementation impact item 2; task "grants stay consistent with 0012's"
  - Success: docstring names revision 0012 then 0015; the grant data structures below the docstring are untouched
  - Validation: `uv run --directory services/api ruff check cotraining/adapters/db/grants.py`
- [ ] Step 1.3: `services/api/cotraining/app/checkin/commands.py` hunk at 315-319: keep both keyword-only parameters, `analytics: AnalyticsRecorder | None = None,` then `random: RandomSource,` (no default; both are after `*`)
  - Why: research §Implementation impact item 3; Open Decision 2 (required `random`)
  - Success: `CheckInService.__init__` takes both; `random` has no default
  - Validation: `uv run --directory services/api mypy` (in Phase 5)
- [ ] Step 1.4: `commands.py` hunk at 326-338: `self._analytics = analytics`, then `self._random = random` with the slice's comment, then main's `_record` method, in that order
  - Why: research §Implementation impact item 3
  - Success: no markers; attributes assigned before the method definition
  - Validation: `uv run --directory services/api ruff check cotraining/app/checkin/commands.py`
- [ ] Step 1.5: `services/api/cotraining/app/ports.py` 22-26: keep both TYPE_CHECKING imports, `from cotraining.domain.metrics import MetricCounts` then `from cotraining.domain.snap_moment import SecretInstant` (isort order)
  - Why: research §Implementation impact item 4
  - Success: both names import; ruff isort clean
  - Validation: `uv run --directory services/api ruff check cotraining/app/ports.py`
- [ ] Step 1.6: `services/api/cotraining/composition.py` 169-174: keep both arguments, `analytics=build_analytics(clock, settings),` with its comment, then `random=SystemRandom(),`; confirm the imports at :21 and :39 exist once
  - Why: research §Implementation impact item 5; T7 (composition wires the CSPRNG)
  - Success: production `CheckInService` gets both; `tests/test_system_random.py` passes
  - Validation: `uv run --directory services/api pytest tests/test_system_random.py`
- [ ] Step 1.7: `services/api/tests/db/support.py` 41-45: one line `HEAD_REVISION = "0015"`; drop `"0012"` and the markers
  - Why: task (1); research item 6
  - Success: `grep -n HEAD_REVISION services/api/tests/db/support.py` shows only `"0015"`
  - Validation: the grep
- [ ] Step 1.8: Re-run the Step 1.0 grep
  - Why: task text
  - Success: no hit anywhere
  - Validation: the grep exits 1 (no match)

### [ ] Phase 2: Re-point revision 0015 onto 0012

<!-- parallelizable: false -->

- [ ] Step 2.1: `services/api/alembic/versions/0015_snap_moments.py:48` set `down_revision = "0012"`; docstring line 4 "Revises: 0012"; line 9 "Nothing else of revisions 0001 to 0012 is changed beyond added grants."; lines 37-38 reworded to "This revision revises 0012 (W12a wp5-miss-rescue-weekclose, landed f48f229); parallel rounds 0013 and 0014 also sit on 0012, and whichever lands later re-points ``down_revision`` (W12a decision 10)." Leave line 121's frozen-literals comment ("0001 to 0010") as is unless 0015 imports nothing of 0012 (it does not), in which case it stays accurate
  - Why: task (1); research item 7
  - Success: `uv run --directory services/api alembic heads` (or the test) shows one head 0015 in this tree; 0013 and 0014 are not referenced
  - Validation: `grep -n "down_revision\|Revises" services/api/alembic/versions/0015_snap_moments.py`
- [ ] Step 2.2: `services/api/tests/db/test_snap_moments_migration.py:151-163` rename the test to `test_downgrade_to_0012_relabels_camera_and_drops_the_moments`, downgrade to `"0012"`, assert `version_num == "0012"`, and update the module docstring or recovery comment where it names 0010 as the parent; add one assertion that 0012's grant survives (`SELECT has_table_privilege('ct_jobs', 'pacts', 'UPDATE')` or the column-level equivalent that 0012 grants, per `0012_pact_completion_grants.py` `_GRANTS`)
  - Why: research §Evidence (the 0010 target would also revert 0012); task "grants stay consistent with 0012's"
  - Success: the test passes and fails if 0015's downgrade revoked a 0012 grant
  - Validation: `uv run --directory services/api pytest tests/db/test_snap_moments_migration.py tests/db/test_pact_completion_migration.py tests/db/test_migration_admin.py`

### [ ] Phase 3: RT2, a drawn Start reports its real mode

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/cotraining/app/checkin/commands.py` `start()` handler (~393-431): return `reproof, CheckInMode(updated.check_in_mode), event` instead of `reproof, event`; unpack `reproof, mode, _ = await run_command(...)` at ~430; pass `EventProperties(mode=mode, reproof=reproof)` at ~433-437. Adjust the handler's return annotation if it has one
  - Why: task (2); research §Selected Approach item 8; union review RT2 (`C:/dev/af-wt/w12a-union/.rpi-tracking/reviews/2026-12-30/wf-wave-wp6-projections-replay-ledger-union-review.md:37-39`)
  - Success: a body-less Start and a re-proof still record `manual` (the written mode, commands.py:408-411); a drawn Start records `camera`; `EventProperties` unchanged
  - Validation: Step 3.3's tests
- [ ] Step 3.2: `services/api/tests/app/test_checkin_analytics.py` `AnalyticsWorld.wire` (36-48): add `random=self.random,` to the `CheckInService(...)` call (the world's `SeededRandom(DRAW_SEED)`, `checkin_support.py:35`); if `AnalyticsWorld` does not expose `self.random`, add `snap_moments`/`random` wiring the way `CheckInWorld` does
  - Why: research item 9 (TypeError after the merge)
  - Success: the file's existing tests (start, re-proof, end, missed, ...) pass unchanged
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_analytics.py`
- [ ] Step 3.3: Add to `test_checkin_analytics.py`, after `test_reproof_start_records_reproof_true`: (a) `test_a_drawn_start_records_camera_and_no_moment`: start with `planned_minutes = world.settings.session_max_hours * 60` (the `_planned` expression of `test_snap_moment_draw.py:49-51`, written locally); assert `world.captured() == [("session_started", {"mode": "camera", "reproof": False})]`; assert the captured mapping's keys are `{"mode", "reproof"}`; for every instant in `world.snap_store.drawn(session.id)`, assert its `isoformat()`, UTC and naive isoformats are absent from `str(world.sink.calls)`, and `"fire_at"` and `"moment"` are absent (mirror `test_snap_moment_draw.py:204-225`); (b) `test_a_reproof_of_a_drawn_session_records_manual`: drawn Start, end, dispute by the partner, start again; the last capture is `("session_started", {"mode": "manual", "reproof": True})`
  - Why: task (2) "Add a test"; research §Test design for RT2
  - Success: both pass with Step 3.1, and (a) fails without it (negative control, Testing)
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_analytics.py -k "drawn"`

### [ ] Phase 4: Other integration, contracts and the record

<!-- parallelizable: false -->

- [ ] Step 4.1: Integration sweep: `git -C <wt> grep -n "CheckInService(" -- services/api` and confirm every construction passes `random` (expected: `composition.py`, `checkin_support.py`, `test_checkin_events.py`, `http/conftest.py`, `test_snap_moment_draw.py`, `test_checkin_analytics.py`); `git grep -n '"0010"\|"0012"' -- services/api/tests/db` and confirm each remaining literal is a deliberate parent (0012's own tests); `git grep -n "MANUAL" -- services/api/cotraining/app/checkin/commands.py` and confirm only the five later-event `_record` defaults remain (Open Decision 1)
  - Why: task (3); research §Research Question 4
  - Success: no construction lacks `random`; no stale parent literal for 0015; findings recorded in the changes log, and any further break fixed in the file it lives in and listed there
  - Validation: the three grep commands
- [ ] Step 4.2: Regenerate the contracts: `npm run generate -w @cotraining/contracts`, then `npm run check -w @cotraining/contracts`
  - Why: research item 10; the generated files must match the merged app
  - Success: `packages/contracts/openapi.json` and `src/schema.d.ts` regenerated; the stale check passes
  - Validation: `node packages/contracts/scripts/check-stale.mjs`
- [ ] Step 4.3: `docs/DECISIONS.md`, W12a wp4-session-start-draw section (line 982): rewrite decision 10 to "Revision 0015 revises 0012 (round 1, after wp5-miss-rescue-weekclose landed 0012 at f48f229); parallel rounds 0013 (wp7-triggers-nudges-r1) and 0014 (wp4b-pair-chat-api-r1) also sit on 0012 and whichever lands later re-points; `HEAD_REVISION` is 0015." and add a numbered entry "Round 1 (2026-12-30)": the keep-both resolution of six files; RT2 fixed (the Start's analytics event carries the mode it wrote, `camera` for a drawn Start, `manual` for a body-less Start or a re-proof; `EventProperties` unchanged, so no moment, `fire_at` or count); `random` is a required argument of `CheckInService` (no default; `test_checkin_analytics.py` wired); later events of a drawn session (submit, missed, disputed, verified, rescue) still record `manual`, a named follow-up for the camera loop (VERIFY, David); the downgrade test now targets 0012. Do not touch main's other W12a/W12b sections
  - Why: task (3) "Update the slice's DECISIONS section and record round 1"
  - Success: the section names 0012 as the parent, RT2 and the follow-up; no other section changes
  - Validation: `git -C <wt> diff --staged -- docs/DECISIONS.md` shows changes only inside the wp4-session-start-draw section (plus the round-0 additions already staged)

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Stage the slice (`git -C C:/dev/af-wt/wp4-session-start-draw-r1 add -A -- services packages docs`; no commit) and run `node scripts/check.mjs` from the worktree root
  - Commands: `node scripts/check.mjs` (secret scan, ruff check, ruff format --check, mypy, pytest including DB tests, scan, contracts, mobile lint/typecheck/test)
  - On SQLSTATE XX000 on `ct_owner`, a lock error or a `ct_test_*` collision: wait until `docker exec cotraining-postgres-1 psql -U postgres -Atc "select datname from pg_database where datname like 'ct_test_%'"` returns nothing, rerun, up to 8 times; note each retry in the changes log
- [ ] Step 5.2: Fix minor issues inline (ruff format, import order, mypy annotation of the handler's tuple)
- [ ] Step 5.3: For anything beyond minor (a failing DB test that is not a concurrent run, a grant mismatch with 0012, a contract diff outside the Start body): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- No conflict marker remains — Command: `git -C C:/dev/af-wt/wp4-session-start-draw-r1 grep -n -e '^<<<<<<<' -e '^>>>>>>>' -- .` exits 1 — Traces to: task text
- 0015 sits on 0012 and is the head — Command: `uv run --directory services/api pytest tests/db/test_snap_moments_migration.py tests/db/test_pact_completion_migration.py tests/db/test_migration_admin.py` — Traces to: task (1)
- A drawn Start records `camera` with no moment; a re-proof records `manual` — Command: `uv run --directory services/api pytest tests/app/test_checkin_analytics.py tests/app/test_snap_moment_draw.py` — Traces to: task (2), RT2
- Contracts are current — Command: `npm run check -w @cotraining/contracts` — Traces to: research item 10
- The whole slice is green staged — Command: `node scripts/check.mjs` exits 0 — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The keep-both resolutions changed no line of either side — How to verify: compare each resolved hunk with `git show :2:<path>` / `:3:<path>` or main 5ce5a26 and the round-0 branch ea24027; the seal will report `rebased` for these files only if so — Traces to: rpi-conventions merge step 3
- The DECISIONS round-1 record reads correctly and the later-event follow-up is acceptable — How to verify: David reads the W12a wp4-session-start-draw section — Traces to: task (3), Open Decision 1

## Testing

Characterisation first: before Step 3.1, run `test_checkin_analytics.py` with Step 3.2 only applied; the existing manual Start and re-proof tests must pass, pinning today's behaviour for the body-less path. Negative control for RT2: with Steps 3.2 and 3.3 applied but Step 3.1 reverted (edit the line back by hand, never from a /tmp copy), test (a) must fail with `"manual" != "camera"`; record that output in the changes log, then re-apply Step 3.1. Negative control for the downgrade: the 0012-grant assertion in Step 2.2 must fail if the downgrade target is put back to "0010" (run once, record, restore). Suites: `tests/app/`, `tests/db/` (compose Postgres), `tests/http/test_start_draw_routes.py`, all inside `node scripts/check.mjs`.

Why it was not caught: N/A - change; RT2 arose because main's analytics slice and this slice landed apart and only the union review saw both.

## Falsifiable Verification

- A drawn Start's analytics event says `camera`. Fails when: `test_a_drawn_start_records_camera_and_no_moment` captures `{"mode": "manual", "reproof": False}`.
- The analytics event carries no moment, `fire_at` or count. Fails when: any drawn instant's isoformat, or the string `fire_at` or `moment`, appears in `str(world.sink.calls)`, or the mapping has a key other than `mode` and `reproof`.
- A re-proof and a body-less Start still say `manual`. Fails when: `test_reproof_start_records_reproof_true`, `test_start_records_session_started` or `test_a_reproof_of_a_drawn_session_records_manual` captures `camera`.
- Revision 0015's parent is 0012 and its downgrade keeps 0012's grants. Fails when: `test_downgrade_to_0012_...` sees `version_num` other than `0012`, or the 0012 grant check returns false, or alembic reports two heads in this tree.
- The merged tree is consistent. Fails when: `node scripts/check.mjs` exits non-zero after the concurrent-run retries.

## Bug Class and Guard

N/A - change: an integration round; RT2's guard is the new test itself, not a separate mechanism.

## Risks

- Concurrent DB test runs on the shared compose Postgres (XX000 on `ct_owner`, locks, `ct_test_*` collisions) — Mitigation: wait for no `ct_test_*` database, rerun up to 8 times, log each retry (task note).
- A keep-both resolution that edits a line makes the seal read `integration-edit` — Mitigation: copy each side's lines verbatim; the one deliberate de-duplication (grants.py's repeated "``reports`` or ``blocks`` (round 4).") is a shared line, recorded in the changes log.
- 0013 and 0014 also revise 0012, so the union of the three rounds has three heads — Mitigation: out of scope by the task; whichever lands later re-points; recorded in DECISIONS.
- Contract regeneration picks up a sibling's change — Mitigation: regenerate from this tree only; union review RT6 already names the cross-slice regeneration.
- Python 3.12 shadowing: a parameter named `random` shadows the stdlib module inside `__init__` — Mitigation: the slice already uses it (round 0 reviewed Complete); `commands.py` does not import `random`.

## Open Decisions (resolve before implementing)

- Later events of a drawn session (submit, missed, disputed, verified, rescue) still record `manual` (`commands.py:113`) — Recommended: (a) fix the Start only, as RT2 names it, and record (b) "carry the session's mode into the later events" as a VERIFY follow-up in DECISIONS for the camera loop. Taken unattended on (a). Impact if deferred: AC-10.2's counts read drawn sessions' later events as manual, harmless while every drawn session is synthetic.
- `random` required versus defaulted to `SystemRandom()` — Recommended: required (T7: tests wire a seeded source explicitly, composition the CSPRNG). Taken unattended. Impact if deferred: none; a reviewer may prefer the default.
- Whether Step 2.2's 0012-grant assertion belongs in the 0015 test — Recommended: yes, one assertion, since the task binds "grants stay consistent with 0012's". Impact if deferred: a downgrade that revoked 0012's grants would go unseen.

## Out of Scope

- Re-numbering 0013 (wp7-triggers-nudges-r1) and 0014 (wp4b-pair-chat-api-r1) — Reason: task "do not touch their numbers"; the later lander re-points.
- Carrying the camera mode into the later events — Reason: Open Decision 1, option (a); a named follow-up.
- Any scheduler, moment job, push, capture, upload or realtime channel — Reason: D6 bounds; behind the WP4 gate.
- `apps/`, `scripts/spikes/`, `infra/` and any new dependency — Reason: task bounds.
- Committing, pushing or merging — Reason: the main session owns commits; on this client-style repository a merge is David's.
