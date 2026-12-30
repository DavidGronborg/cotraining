<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: review:wp5-miss-rescue-weekclose -->
# Review: wp5-miss-rescue-weekclose (E5-4 to E5-6, AC-5.5 to AC-5.8)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp5-miss-rescue-weekclose-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp5-miss-rescue-weekclose-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp5-miss-rescue-weekclose-research.md`
**Reviewed at commit:** ea24027a1d2db131fb7b5aa926c95891bb849308 (HEAD, with the slice's 17 files staged on branch run/wp5-miss-rescue-weekclose)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

The slice does what the task asks. It lists what the manual loop already delivers (DECISIONS W12a decision 1). It builds the two missing parts of "week close run by the tick": per-candidate isolation, and pact completion guarded by the week close. It adds revision 0012 (grants only, down_revision 0010) with HEAD_REVISION 0012. Snap misses and notifications are named follow-ups. The verification bar the changes log could not reach (node scripts/check.mjs exits 0 with the slice staged) was met by this review's own rerun on a quiet shared Postgres: all 18 steps ok, pytest 2152 passed (see Validation Re-run). Five minor findings remain, all doc or test hygiene. None of them blocks a merge.

Worktree of the external repository C:/dev/cotraining. Its CLAUDE.md governs (verification command `node scripts/check.mjs`). The rpi skills and SKILLS.lock.json were read in the platform repository. No Agent tool was available, so the five checks ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- none

### Major

- none

### Minor

- **F-m1 (RT1):** Wrong cross-reference in the section comment. It says expire_pauses is unwired by W12a decision 3, but the reason is decision 5 (paused pacts), as DECISIONS.md:914 and AGENTS.md say. Decision 3 (DECISIONS.md:912) never mentions expire_pauses. `services/api/cotraining/app/pact/commands.py:564-565`. Confidence: 100/100
- **F-m2 (RT3):** No negative control is recorded for the per-pact isolation in complete_ended. Only the check-in `_attempt` except, the weeks_open guard and the 0012 member grant were mutated red (changes log Phase 1-3). The test exists (`tests/app/test_pact_commands.py`, test_complete_ended_skips_a_failing_pact_and_counts_it), but nobody has shown it can fail. `services/api/cotraining/app/pact/commands.py:616-618`. Confidence: 90/100
- **F-m3 (RT4):** A comment misdescribes its assertion. `beat(world)` runs only the check-in steps, so its `== 1` counts the week close. The completion is the separate `complete_ended()` call on the next line. `services/api/tests/app/test_rescue_tick.py:300`. Confidence: 85/100
- **F-m4 (RT8):** Decision 3 names only "the planning tick off" as the way a pact never completes. It leaves out a week that stays `planning` because its lock is refused `plan_incomplete` or `plan_mismatch` (`cotraining/app/planning/tick.py:248-257`). Such a week never turns terminal, so the new weeks_open guard (`commands.py:124-133`) keeps its pact active forever. Before this slice no pact completed at all, so this is not a regression. It is a gap in the docs and a follow-up. `services/api/cotraining/app/pact/commands.py:124`. Confidence: 85/100
- **F-m5 (RT9):** This is the cross-layer partner of F-m4: the lock step has no terminal path for a refused week. The fix is the same: a DECISIONS sentence or a named follow-up. `services/api/cotraining/app/planning/tick.py:250`. Confidence: 85/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). Test lens note: its lensFiles was an empty list, and the member reviewed the whole diff through the test lens.
Findings log: written

The lead fact-checks, verified against the code:

- The fidelity check marked one requirement unmet: check.mjs exits 0. This review reran it on a quiet server, and it exited 0. The requirement is met now, so RT2 and RT6 are dismissed.
- Second-opinion-B's REQUEST_CHANGES (RT8) holds on the code path: a refused lock leaves the week in planning, and the guard refuses non-terminal weeks. It is downgraded to SUGGEST because the slice introduces no regression (before it, nothing ever completed a pact) and the fix is a doc sentence.
- Second-opinion-B's necessity claim (RT10) is that nothing in the tree calls complete_due. It does not hold. Existing characterisation tests call it, for example `tests/app/test_pact_commands.py:364`, `tests/db/test_pact_events.py:158` and `tests/http/test_pact_routes.py:256`, so the wrapper keeps them unchanged. Dismissed.
- Second-opinion-A's claims (RT13-RT15) were checked against `grants.py:224-257` and the 0012 module. They hold, and the green DB suite in the rerun bears them out.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:565 | The section comment cites W12a decision 3 for expire_pauses being unwired; the reason is decision 5, as DECISIONS and AGENTS.md say
- RT2 | REQUEST_CHANGES | dismissed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-30/wp5-miss-rescue-weekclose-changes.md:86 | Verification bar check.mjs exit 0 was never met by Implement; the lead reran it on a quiet server and it exited 0 with 2152 pytest passed, so it no longer holds
- RT3 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/pact/commands.py:618 | Per-pact isolation in complete_ended has a test but no recorded negative control proving that test can fail
- RT4 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_rescue_tick.py:300 | Comment says the week closes then the pact completes, but beat runs only the check-in steps; completion is the next line
- RT5 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_checkin_tick.py:445 | The app-level weeks_open refusal asserts done is zero but not that failures is empty; only the DB twin catches a leak
- RT6 | NOTE | dismissed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp5-miss-rescue-weekclose-changes.md:86 | check.mjs never reached exit 0 in Implement; the lead rerun on a quiet server reached it, so the integrator rerun is done
- RT7 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/db/test_planning_migration.py:190 | Edited outside the plan file list to match 0012 grants; documented in the changes log as added Step 3.6 and pinned by the new migration test
- RT8 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:124 | A week stuck in planning after a refused lock is never terminal, so the guard keeps its pact active; decision 3 names only the planning-tick-off case
- RT9 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/planning/tick.py:250 | The lock step refuses plan_incomplete or plan_mismatch with no terminal path; say so in decision 3 or name a follow-up
- RT10 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:620 | necessity: complete_due said to have no caller; existing characterisation tests call it, so keeping the wrapper is needed
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/composition.py:255 | necessity: build_pact_tick opens a second ct_jobs engine beside the check-in one; matches the existing builder pattern
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:589 | weeks_open is a silent no-op, so a pact held open by a stuck week shows in no log line or failure entry
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/pact/commands.py:617 | The weeks_open refusal is a PactConflict that the due helper turns into a quiet false; a pact with no week rows completes at once
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/grants.py:223 | The ct_jobs pacts UPDATE and SELECT sets match the store columns and the 0012 grants
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0012_pact_completion_grants.py:34 | 0012 touches only ct_jobs; landing must re-point down_revision away from 0010; head assertions use HEAD_REVISION
- RT16 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/tick.py:104 | When a check-in step fails, the candidate failures drained for that beat are dropped unlogged; deliberate and tested
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/tick.py:133 | The per-candidate catch-all also turns programming errors into a skipped candidate and a count rather than a raised error
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_checkin_events.py:381 | No DB test completes a pact as ct_jobs after its weeks closed; the no-weeks and locked-week cases cover the parts separately
- RT19 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_pact_completion_migration.py:33 | The downgrade target is the literal 0010; the plan allows it as a target, though reading the module down_revision would survive re-pointing

## Lower-confidence notes (below report threshold)

Confidence 50–79: listed for the record, not filed as findings. (Confidence < 50 is omitted.)

- The catch-all `except Exception` per candidate (RT17) can hide a handler bug in app tests. `services/api/cotraining/app/checkin/tick.py:133`. Confidence: 60/100. This is a design trade-off taken on purpose (F-M1 precedent) and documented in decision 2.
- After landing, the downgrade target literal 0010 in the migration test (RT19) will be stale once 0012's down_revision is re-pointed. The test would then downgrade past the predecessor slice's revision. `services/api/tests/db/test_pact_completion_migration.py:33`. Confidence: 70/100. It holds in this tree; the integrator should check it when re-pointing.

## Documented Deviations (not findings)

- Step 1.4 injects the fault on update_session_progress for one of two candidates in one pair, not on lock_week. Rationale: both candidates share one week (changes log, Additional or Deviating Changes).
- Step 2.6 (a) builds its own CheckInWorld, the plan's named fallback.
- Step 2.10 adds a sixth tick test that proves the failures are drained on the failed path.
- Step 3.1 writes the GRANT/REVOKE statements as plain literals, for ruff S608.
- Step 3.6 was added: `tests/db/test_planning_migration.py` was amended because 0012 grants the columns that test pinned as refused. It is a least-privilege test narrowed on purpose and pinned by the new migration test. The plan's file list missed it; the changes log documents it.

## Outstanding (not findings)

- Manual: a human should read the DECISIONS "W12a decisions" section against research §Evidence (changes log, Manual verification).
- Manual: the hosted completion step is not live until David's migration step applies 0012 (an A10 action on a client-owned running element is David's).
- At landing: re-point 0012's down_revision to the revision landed before it, keep HEAD_REVISION equal to the last landed revision, and expect merge conflicts in `adapters/db/grants.py`, `tests/db/support.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md` and `jobs/tick.py`.

## Validation Re-run (if performed)

- `node scripts/check.mjs --keep-going` in the worktree with the slice staged. It started at 02:24:52Z, after polling until no `ct_test_*` database remained in cotraining-postgres-1. Result: pass, exit 0, "check: all 18 steps ok (--fast)". pytest 2152 passed (1875 non-db + the DB suite) in 387 s, mobile 92 suites and 1433 tests, web 71 tests, web build ok. The tree was unchanged afterwards (git status shows only the staged slice and the untracked tracking files).
- Research citations spot-checked at ea24027: `app/checkin/tick.py:114-121` (`_attempt`), `jobs/tick.py:82-94` (five steps), `app/pact/commands.py:574-590` (expire_pauses, complete_due) and `docs/DECISIONS.md:859` (F-M1). All resolve. HEAD equals the research commit, so there is no drift.

## Follow-Up Work

### Deferred from scope (planned)

- Snap-related misses and the AC-5.7 missed_count + snap_count property (media, WP4 gate). Source: plan §Out of Scope, DECISIONS W12a decision 7.
- week_closed and rescue_expiring notifications (wp7-triggers-nudges). Source: DECISIONS W12a decision 7.
- wp5-pause-freeze (AC-2.4, David's product rule). Source: DECISIONS W12a decision 5.

### Discovered during review (new)

- Weeks stuck in planning after a refused lock never close, and with this slice their pact never completes (F-m4, F-m5). Name it in decision 3 or as a follow-up beside wp5-pause-freeze, and consider a log line for pacts held by weeks_open (RT12). Severity: minor.
- Fix the decision 3 / decision 5 cross-reference (F-m1), add the complete_ended isolation negative control (F-m2) and fix the test comment (F-m3) in the next touch of these files. Severity: minor.

## Iteration Path

- ✅ Complete → review done. The user may proceed with commit/merge, but first clears the items under "Outstanding" (the manual DECISIONS read, the down_revision re-point at landing; the hosted 0012 apply is David's).
