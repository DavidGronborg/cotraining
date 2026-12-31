<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-session-start-draw-r1 | agent: research:wp4-session-start-draw-r1 -->
# Research: wp4-session-start-draw round 1 (integration onto main 5ce5a26)

**Commit:** 5ce5a26dc94384ed052992ccd30e3bb71207c0ad (worktree HEAD; the round-0 work is staged on top, not committed)
**Branch:** run/wp4-session-start-draw-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-session-start-draw-r1)
**Date:** 2026-12-30

Round 1 of the pure moment draw at Start (WP4, E4-4, AC-4.5, AC-4.6; cotraining-D10, D7). The round-0 work was reviewed Complete and is staged with `git apply --3way` onto main 5ce5a26, which gained the Analytics port and the Start product event (W12b), migration 0012 (wp5), the recap and verify screens and the admin metrics. This research settles how to resolve six conflicted files, re-point migration 0015, fix the W12a union review's RT2, and what else the merge touches. Research changes no code: every edit below is for the plan and implement phases.

## Scope and Success Criteria

- Scope in: resolve the six conflict files; re-point 0015 to 0012 and `HEAD_REVISION` to 0015; report a drawn Start's real mode to analytics (RT2) with a test; check the other integration points; the DECISIONS record of round 1. Out: the numbers of the parallel rounds 0013 (wp7-triggers-nudges-r1) and 0014 (wp4b-pair-chat-api-r1); `apps/`, `scripts/spikes/`, `infra/`; any dependency; any capture, push, channel or I/O (D6).
- Assumptions: the sibling rounds land after this one or re-point themselves (task text); `fire_at` and the moment count stay out of every event, response and log (AC-4.6); a required constructor argument is acceptable where it keeps the T7 rule (never a default seeded source).
- Success criteria for this research:
  - the planner can resolve every conflict hunk without re-reading either side;
  - the RT2 fix is named to the line, with its test;
  - the integration breakages that no conflict marker shows are listed.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` does not exist in this repository, so the search ran by hand (terms `session-start-draw`, `snap_moments`, `planned_minutes`): `git log --all -i -F --grep=session-start-draw` and `git branch -a --list "*session-start-draw*"` hit only `run/wp4-session-start-draw` (round 0 of this same slice, worktree C:/dev/af-wt/wp4-session-start-draw at ea24027, unmerged) and this round's branch; `git log main -S snap_moments -- services/api` hits only W2's `dom-moment-draw` and `wp2-event-store-roles` commits (the pure draw and the roles), and `git log main -S planned_minutes` and `git grep main -- services/api/alembic` find nothing. Disposition: the round-0 branch is this change in progress, which this round reworks; nothing of it is on main.
- Task kind: change - STAGE-INPUT `taskKind` is `change`.
- Premise: CONFIRMED - each claim the task rests on, at the recorded commit and the staged tree: six files carry markers (`grep -n '^<<<<<<<'` hit AGENTS.md:5, grants.py:49, commands.py:315 and :326, ports.py:22, composition.py:169, tests/db/support.py:41); main's HEAD_REVISION is "0012" (support.py:42) and the slice's "0015" (support.py:44); `0015_snap_moments.py:64` has `down_revision = "0010"` and `0012_pact_completion_grants.py:30` is on "0010"; main records Start as manual always (commands.py:433-437, `EventProperties(mode=CheckInMode.MANUAL, reproof=reproof)`); `docs/DECISIONS.md` holds no markers (grep clean).

## Research Questions

1. What does each conflict hunk hold, and what resolution keeps both intents?
2. What does re-pointing 0015 to 0012 change in the migration, its docstring and its tests?
3. Where does the Start analytics event take its mode, and how does a drawn Start report `camera` without a moment or `fire_at`?
4. What other code merged from main breaks against the slice's changes without a conflict marker?
5. Do the grants stay consistent with 0012's?

## Selected Approach

Resolve keep-both in the six files; re-point 0015 to `down_revision = "0012"`, `HEAD_REVISION = "0015"`; return the written mode from the Start handler and pass it to `_record`; make `random` a required keyword and fix the test constructor that main added.

**Rationale:** every conflict is two additive hunks on neighbouring lines, so keep-both is exact (the seal reads such a resolution as `rebased`, rpi-conventions). 0012 grants only columns of `pacts` and `pact_members` and 0015 only `planned_sessions.planned_minutes` and `snap_moments`, so the two revisions are independent and chain in either order. The mode already exists as a value at the moment of writing (`updated.check_in_mode`, commands.py:410-418), so the fix needs no new state and the event properties stay `mode` and `reproof` only (analytics.py:50-63), which cannot carry a moment.

**Pattern reference:** `tests/app/test_checkin_analytics.py:68-81` (start and re-proof event assertions) and `tests/app/checkin_support.py:30-43` (`CheckInWorld` with `SeededRandom(DRAW_SEED)`).

**Implementation impact (preview, not a plan):**

1. `services/api/AGENTS.md` (hunk at 5-9): take main's paragraph (it has "then pact completion (W12a), when it has a database") and append the slice's final sentence, "Since W12a (`wp4-session-start-draw`, AC-4.6) a Start with ...", at the end. Drop the slice's older copy of the shared text.
2. `adapters/db/grants.py` (docstring, 49-60): keep main's pact-completion sentences (lines 50-52), then the slice's snap-moments sentences, joined after "``reports`` or ``blocks`` (round 4)." once; the slice side repeats that clause, so write it one time. Both end the triple-quoted docstring on the last sentence.
3. `app/checkin/commands.py` hunk 1 (315-319): keep both parameters, `analytics: AnalyticsRecorder | None = None,` then `random: RandomSource,` (keyword-only, so a required one after a defaulted one is legal; the class uses `*`, commands.py:308-315 area). Hunk 2 (326-338): `self._analytics = analytics`, then `self._random = random  # ...`, then the `_record` method, in that order (attributes before the method).
4. `app/ports.py` (22-26): keep both TYPE_CHECKING imports, `domain.metrics.MetricCounts` then `domain.snap_moment.SecretInstant` (alphabetical, as ruff isort orders them).
5. `composition.py` (169-174): keep both arguments, `analytics=build_analytics(clock, settings),` with its comment and `random=SystemRandom(),`. Both imports are already present outside the hunk (composition.py:21 `build_analytics`, :39 `SystemRandom`).
6. `tests/db/support.py` (41-45): keep one line, `HEAD_REVISION = "0015"`, drop "0012".
7. Migration: `0015_snap_moments.py:64` `down_revision = "0012"`; the docstring (lines 2-4 "Revises: 0010", and "This revision revises 0010; parallel slices ... reserve 0011 to 0014 and 0016") to "Revises: 0012" and reworded; `tests/db/test_snap_moments_migration.py:159-163` `downgrade(..., "0010")` to `"0012"` (also the test name and the recovery comment), so the downgrade keeps 0012's grants and the test proves only 0015's reversal. `tests/db/test_pact_completion_migration.py:33` `BEFORE = "0010"` stays: it is 0012's parent.
8. RT2: in `start()` the handler (commands.py:393-431) returns `reproof, event`; make it return the written mode too (`CheckInMode(updated.check_in_mode)`), unpack it at commands.py:430 and pass `EventProperties(mode=mode, reproof=reproof)` at :433-437. A re-proof stays `manual` (commands.py:408-411).
9. `tests/app/test_checkin_analytics.py`: `AnalyticsWorld.wire` (lines 36-48) builds `CheckInService` without `random`; after the merge that is a TypeError in every test of that file. Add `random=self.random` (the world already has `SeededRandom(DRAW_SEED)`, checkin_support.py:35). Add the RT2 tests (see Evidence, test design).
10. Regenerate `packages/contracts/openapi.json` and `src/schema.d.ts` from the merged app, then `node packages/contracts/scripts/check-stale.mjs`; run `node scripts/check.mjs` (exit 0 required).
11. `docs/DECISIONS.md` W12a section (starts at line 982): add the round-1 record (the re-point, RT2, the required `random`, and that later events are or are not carried, per the open decision).

## Evidence

### Codebase

- `services/api/AGENTS.md:5-9` - the two sides differ only in main's insertion "then pact completion (W12a)" and the slice's last sentence about the Start draw and revision 0015.
- `services/api/cotraining/adapters/db/grants.py:49-60` - main: revision 0012's sentences on `ct_jobs`; slice: revision 0015's matrix (`ct_api` inserts `snap_moments`, `ct_readonly` reads all but `fire_at`, `ct_jobs` reads it, `planned_minutes` updates). Disjoint tables and columns.
- `services/api/cotraining/app/checkin/commands.py:315-338` - main adds `analytics: AnalyticsRecorder | None = None` and `_record(self, event, user_id, properties=MANUAL)` (calls `self._analytics.record` only when a recorder is set); the slice adds `random: RandomSource` and `self._random`.
- `commands.py:113` - `MANUAL = EventProperties(mode=CheckInMode.MANUAL)`, the default for submit, missed, disputed, verified and rescue (`_record` at :489, :540, :585, :628 use it or `NO_PROPERTIES`).
- `commands.py:405-419` - the written mode: manual for no `planned_minutes` or a re-proof, `CAMERA` with the draw.
- `commands.py:433-437` - the RT2 site: `EventProperties(mode=CheckInMode.MANUAL, reproof=reproof)`.
- `services/api/cotraining/app/analytics.py:50-63` - `EventProperties` has only `mode` and `reproof`; `as_mapping` emits those. No field can carry a moment, an instant or a count.
- `commands.py:178-190` - `checkin_event` already puts `mode=session.check_in_mode` in the stored event, so the stored `session_started` carries `camera` and the analytics one is the odd one out.
- `services/api/tests/app/test_checkin_analytics.py:36-48` - the only `CheckInService(` construction in main's tests that lacks `random`; the others are `tests/app/checkin_support.py:36`, `tests/db/test_checkin_events.py:57`, `tests/http/conftest.py:54` and `tests/app/test_snap_moment_draw.py:166`, which the slice already updated. `composition.py:163` is the production site.
- `services/api/alembic/versions/0015_snap_moments.py:64` `down_revision = "0010"`; its `_GRANTS` (lines 92-103) touch `planned_sessions (planned_minutes)` and `snap_moments` only; its `_REVOKES` (105-109) revoke only what it granted. `0012_pact_completion_grants.py:30` and its `_GRANTS` touch `pacts` and `pact_members` only. No shared object, so the chain 0010, 0012, 0015 holds and a downgrade of 0015 leaves 0012's grants.
- `tests/db/test_snap_moments_migration.py:159-163` - the downgrade test targets "0010", which would also revert 0012 and prove nothing about the new parent.
- `tests/db/test_pact_completion_migration.py:33` - `BEFORE = "0010"`, 0012's parent; unaffected.
- `tests/db/test_migration_admin.py:233-243` (the slice's added STRIPPED case for 0015) sits beside main's cases; no marker, no overlap with 0012 (0012 has no schema-create grant, so it has no case).
- `services/api/cotraining/app/erasure/model.py:135` - the slice adds `snap_moments` to the erasure inventory with no user key; main's erasure work (0010) is untouched by 0012, so no overlap.
- W12a union review RT2: `C:/dev/af-wt/w12a-union/.rpi-tracking/reviews/2026-12-30/wf-wave-wp6-projections-replay-ledger-union-review.md:37-39` - the finding, confidence 85, recommended action: pass the mode the Start wrote into the Start's properties and add a test that fails when a drawn Start records manual. The same file's RT3 (line 57) records the multi-head state that this round's re-point answers for 0015, and its lower-confidence note (line 69) says `HEAD_REVISION` keeps the highest landed revision.

### External

- None. Nothing here depends on a library's behaviour.

### Conventions Observed

- Keep-both resolution for two appends reads `rebased` at the seal (rpi-conventions, step 3): conflict hunks above are all appends; do not alter a changed line.
- Moment secrecy: no event, response or log line carries a moment's time or count (`commands.py:32-39` module docstring; `analytics.py:50` "no id, no free text, no media").
- Tests build the service over `SeededRandom(DRAW_SEED)` from `tests/fakes.py:93`; composition alone wires `SystemRandom()` (T7, `composition.py:~160`).
- Required wiring over silent defaults: `random` has no default so a missing source fails at construction, not at the first draw.

### Test design for RT2 (in `tests/app/test_checkin_analytics.py`, main's style)

- A drawn Start (`world.checkin.start(owner, session.id, planned_minutes=<valid>)`, valid per `session_min_minutes` and the longest session in `Settings`) records exactly `("session_started", {"mode": "camera", "reproof": False})`.
- The recorded mapping's keys equal `{"mode", "reproof"}`, and no value is a number, a datetime string or an ISO instant (no moment, no `fire_at`, no count); compare against the rows `world.snap_store` holds, asserting none of their `fire_at` isoformats appears in any captured value.
- A re-proof Start of a drawn session after a dispute (end, dispute, start again) records `{"mode": "manual", "reproof": True}`, which matches `commands.py:408-411`.
- The existing manual cases (lines 68-81) stay as they are.

## Alternatives Evaluated

### Alternative A: derive the mode inside `_record` from the session

- Summary: let `_record` read the session's `check_in_mode` for every event.
- Pros: all events of a drawn session carry `camera` with one change.
- Cons: `_record` runs after the commit and has no session; it would need a second read or every handler to return the session, and the manual handlers' return types (`tuple[None, NewEvent]` at approve) change.
- Rejected because: the larger change touches five handlers for a finding that names the Start (RT2). Kept as the optional step in the open decision below.

### Alternative B: make `random` optional with a `SystemRandom()` default

- Summary: avoids touching `AnalyticsWorld` and any other caller.
- Pros: no test edit.
- Cons: a seeded or missing source then goes unnoticed; T7 says composition wires the CSPRNG and tests wire a seeded one explicitly.
- Rejected because: `composition.py:163-175` and the four test constructors already pass it, and the one missed constructor is a one-line fix.

### Alternative C: re-point 0015 to 0012 by renumbering after the siblings

- Summary: wait for 0013 and 0014 and take 0016.
- Rejected because: the task fixes 0015 on 0012 and says the later lander re-points.

## Open Decisions for the User

- Later events of a drawn session (submit, missed, disputed, verified) still default to `manual` (`commands.py:113`), so a camera session's later events read manual in AC-10.2's counts. Options: (a) fix the Start only, as RT2 names it; (b) also carry the session's mode into those four events. Recommendation: (a) now, and record (b) as a named follow-up in DECISIONS, because those events belong to the camera loop that does not exist yet (every drawn session is synthetic until the camera slice) and (b) changes five handlers; the implementer takes (b) only if David wants it. This round proceeds on (a); unattended, nobody answers.
- `random` required versus optional: recommendation required (Alternative B rejected); recorded so a reviewer who prefers the default can say so.

## Potential Next Research

- Camera-mode analytics for the later events of a drawn session - Reason: the open decision above. Reference: `commands.py:113`, `:489`, `:540`, `:585`.
- Landing order and re-pointing of 0013, 0014 and 0015 - Reason: three heads on 0012 until each lands; the later lander re-points. Reference: W12a union review RT3 (line 57), 0012 docstring.
- Regenerating the contracts from the merged app after all three parallel rounds land - Reason: the generated files conflict in every slice. Reference: union review RT6.
