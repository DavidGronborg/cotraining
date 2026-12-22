<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: review:dom-week-close-streak-verdict -->
# Review: dom-week-close-streak-verdict

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-week-close-streak-verdict-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/dom-week-close-streak-verdict-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/dom-week-close-streak-verdict-research.md`
**Reviewed at commit:** 4440ada24763377be1ebf872aafde8188deaa174 (the slice is staged and uncommitted on run/dom-week-close-streak-verdict in the cotraining worktree C:/dev/af-wt/dom-week-close-streak-verdict)
**Review date:** 2026-12-21 (round 2; the wall clock read 2026-12-22)

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Round 2. Rework 2 closed both round-1 majors and all three minors. Property 5 now replays generated snap-moment command scripts through `snap_moment.decide`, with zero moments drawn pinned for D8. A new property runs MarkMissed and ExpireDispute twice on every replayed session. Property 5 also runs ExpireWindow and MarkNotReached twice. `close_week` now sends a week that is not locked to the machine before it reads the time or the tallies. Four more negative controls are recorded. Two minors remain. Neither blocks: one is a necessity option the implementer declined with a reason, and the other is a streak display question that the projection slice and David own.

Unattended run: no person was present. The repository is the external cotraining repo, and its CLAUDE.md supplied the commands. The rpi skills and SKILLS.lock.json were read in the platform. rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.11 e98bc35f780e both match the lock.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None. Round-1 F-M1 (RT1) and F-M2 (RT2) are fixed. See Re-review 2.

### Minor

- **F-m1 (RT6, RT27):** `week_close_ready_at` only forwards to `planning_rules.week_close_at`. `services/api/cotraining/domain/week_close.py:94`. Confidence: 80/100. This is a necessity option, raised by second opinion B in both rounds. The implementer kept the function by choice and gave the reason in the changes log Rework 2 table and under Additional or Deviating Changes. It is not a defect, and it is not carried into rework.
- **F-m2 (RT19):** after an owed deadline passes and before the week closes, `streak_state` shows `building` or `rescued` for a week that can no longer succeed. `services/api/cotraining/domain/streak.py:73`. Confidence: 85/100. Verified: `_at_risk` is exclusive at the deadline (test_streak.py asserts BUILDING at the deadline), and `close_week` waits for the later rescue deadline. The function behaves as DECISIONS item 3 says. The fix needs a fact this function is not given, namely whether the week can still succeed, so it belongs to the `StreakInputs` contract with the `pact_stats` projection slice and to AC-6.7's reading of `lost`. Deferred, `contract-change`.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, a tier other than the implementer's; implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 0, pinned always); security dropped (no critical path). The test lens found its lens file list empty and read the slice's tests anyway. It returned no finding at or above the threshold and confirmed that the round-1 test findings are fixed.
Findings log: written

No member raised a BLOCK. The lead checked every second-opinion claim against the code. RT26 is dismissed: `auto_verdict` with a naive `now` does not reach a TypeError, because `decide_by_table` calls `require_aware` on the command's time first (`cotraining/domain/state_machine.py:130`), which raises the domain's usual ValueError. RT28 is dismissed for the reason RT8 was dismissed in round 1. RT18 is dismissed: the zero-context reviewer claimed that nothing checks that every non-locked week refuses Close. In fact `test_week_close.py:181-214` covers PLANNING, SUCCEEDED and FAILED, which is every status other than LOCKED. The landed pin `tests/domain/test_state_machine_tables.py:64-71` also fixes those cells as refusals, so a table change that accepted one would fail that pin first. RT24 (second opinion A) records the same dependency as a NOTE, and that is correct. Some zero-context citations pointed past the end of their file. The rows below cite the lines that hold the code each finding describes. Rows RT1 to RT17 are round 1's, with only their status changed.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/domain/test_week_close_properties.py:298 | AC-5.7 snap invariant property restates the helper; no snap moment event sequence is replayed and the gap is unrecorded
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/domain/test_week_close_properties.py:201 | Every-job-step idempotence property covers only close_week and auto_verdict; MarkMissed and ExpireDispute have no run-twice property
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/week_close.py:106 | close_week checks timing and validates tallies before the machine terminal check; a repeat close with malformed tallies raises
- RT4 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/week_close.py:111 | close_week computes week_outcome before the machine terminal check, so a repeat close with malformed tallies raises ValueError
- RT5 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/domain/test_week_close_properties.py:154 | Only the rescue invariant has a negative control; success-iff-target, streak fold and close idempotence have none recorded
- RT6 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/week_close.py:98 | necessity: week_close_ready_at only wraps planning_rules.week_close_at and its only non-test caller is close_week
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/streak.py:77 | streak_state trusts caller-built inputs; a wrong projection gives a wrong state with no error; round trip belongs to the projection slice
- RT8 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/verdict.py:53 | necessity: members_short and snap_counts_consistent lack a production caller; dismissed, both are plan steps with named consumers
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/verdict.py:44 | verdict_due recomputes the deadline with verify_deadline while the machine uses its own helper; formulas agree and a property covers it
- RT10 | NOTE | fixed | - | af-reviewer | zero-context | services/api/cotraining/domain/week_close.py:112 | Idempotence of a second close depends on the caller passing the same valid tallies again; the property always reuses them
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/streak.py:81 | streak_state accepts inconsistent inputs such as FAILED with a positive count, or no close with a positive count
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/verdict.py:36 | verdict_due is false for a hand-built submitted state with no ended_at, while the machine falls back to the command time
- RT13 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/week_close.py:82 | members_short does not validate its tallies, unlike week_outcome
- RT14 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/pyproject.toml:22 | hypothesis has only a lower bound; reproducibility rests on uv.lock at 6.177.1, acceptable for a dev dependency
- RT15 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_streak.py:33 | AC-6.7 asks for streak states replayed from events; tests build the inputs by hand, so the derivation waits for the projection slice
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/streak.py:77 | streak_state ranks at_risk above rescued against research; DECISIONS item 3 documents the deviation and the spec is silent
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/week_close.py:98 | close_week adds its own too_early guard because the week machine Close checks no time; documented in DECISIONS item 2
- RT18 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/domain/week_close.py:117 | Placeholder FAILED outcome for a non-locked week is unguarded; dismissed, tests cover all three non-locked statuses and the landed table pin fixes them as refusals
- RT19 | SUGGEST | deferred | contract-change | af-reviewer | zero-context | services/api/cotraining/domain/streak.py:73 | After the last owed deadline passes and before close, streak_state shows building or rescued for a week that can no longer succeed
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/streak.py:79 | streak_state accepts FAILED with a positive count or SUCCEEDED with zero, unlike validate_tallies; same observation as RT11
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/verdict.py:58 | snap_counts_consistent returns False on negative counts while sibling helpers raise ValueError on negative input
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/domain/test_verdict.py:75 | The complement test checks only Approve at the verify deadline; Dispute at the deadline is pinned by the landed planned-session tests instead
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/domain/week_close.py:60 | validate_tallies bounds the pact rescue total but not rescued within a member's misses or totals within planned slots; a design limit of decision 1
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/week_close.py:117 | The placeholder outcome for a non-locked week relies on every non-locked Close cell being a Deny; holds today and the table pin guards it
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/domain/streak.py:84 | streak_state trusts the caller to pass owed deadlines already clamped; documented in the class docstring and DECISIONS item 3
- RT26 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/verdict.py:52 | auto_verdict lacks require_aware so a naive now raises TypeError; dismissed, decide_by_table checks the command time first and raises ValueError
- RT27 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/week_close.py:94 | necessity: week_close_ready_at only forwards to planning_rules.week_close_at; same option as RT6, declined by the implementer with a reason
- RT28 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/verdict.py:55 | necessity: snap_counts_consistent has no domain caller; dismissed as RT8 was, it states the AC-5.7 invariant and property 5 uses it
- RT29 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/domain/streak.py:84 | Precedence ranks at_risk above rescued against research; documented deviation in DECISIONS item 3, as RT16

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The `StreakInputs.owed_deadlines` docstring tells the caller to use "the earlier of the week end and that item's rescue window". AC-5.6 lets a rescue landing after Sunday 23:59 count for its week. If an owed rescue's deadline is clipped to the week end, it stops reading `at_risk` while it can still be done. `services/api/cotraining/domain/streak.py:60`. Confidence: 70/100. AC-6.7's wording ("the week or the rescue window ends") could support either reading. This goes with RT19 to the projection slice.
- `services/api/AGENTS.md` does not name the three new modules. The changes log flags this for the union review. Confidence: 60/100. The file is outside this slice's ownership. The union review or the landing should add the line.

## Documented Deviations (not findings)

- `streak_state` precedence is `lost > milestone > at_risk > rescued > building`. Rationale: at_risk asks for an action (plan D-2, DECISIONS item 3).
- `week_close_ready_at` was added as a named delegate and kept in rework 2 by the implementer's choice (changes log §Additional).
- `streak_state` and `verdict_due` refuse naive datetimes and negative counts with `ValueError` (module conventions).
- Property 3 is split into separate tests, and property 2 varies `rescues_per_week` from 0 to 3.
- Rework 2: `close_week` passes a placeholder outcome to `pact_week.decide` for a week that is not locked. The changes log records it, and the code comments it (RT18, RT24).
- Rework 2: the property slots gain `disputed` and `due`, so that MarkMissed and ExpireDispute also transition.
- Rework 2: negative controls C1, C2 and C5 patched landed tables for one run each, and `git checkout --` restored them. The lead confirmed that the landed modules and `settings.py` do not differ from main.

## Outstanding (not findings)

- Manual: David reads W3 decisions items 3 and 4 (streak precedence, and how long lost and milestone show). From changes log §Manual verification (pending human).
- Landing beside dom-game-projections: `docs/DECISIONS.md`, and possibly `pyproject.toml` and `uv.lock`, are shared. Re-run `uv lock` if the sibling also adds a dev dependency.

## Validation Re-run (if performed)

- `uv run --offline --directory services/api pytest tests/domain/test_week_close.py tests/domain/test_streak.py tests/domain/test_verdict.py tests/domain/test_week_close_properties.py`: pass, 79 passed
- `node scripts/check.mjs` (worktree root, slice staged): pass, "check: all 14 steps ok (--fast)"
- `git diff --name-only main -- pact_week.py planned_session.py snap_moment.py settings.py` (full paths): empty
- `git status --short`: only the slice's staged paths and the four untracked tracking files
- Negative controls C1 to C5: not re-run by the lead, because a control patches a landed module and this stage writes only its review paths. The changes log records each patch as shown applied, failed and restored. The restore is confirmed by the empty landed-module diff above.
- Plan coverage: all 24 step rows and the five rework rows are `[x]` in the changes log's Plan step status.
- Research fidelity: the review commit equals the research commit (4440ada), so citations cannot have drifted.

## Follow-Up Work

### Deferred from scope (planned)

- Forfeit entry and text (AC-5.8 text, AC-6.4 ledger): E6-4. Source: plan §Out of Scope.
- Timing guard inside the week machine's table: a landed-module change. Source: research §Potential Next Research.
- Streak states replayed from events (AC-6.7): the `pact_stats` projection slice (RT15).

### Discovered during review (new)

- The streak display after the last owed deadline passes and before close, and whether an owed rescue's deadline may run past the week end (RT19, RT25, lower-confidence note). Reason: AC-6.7 does not say what a week that can no longer succeed shows before its close. Severity: minor, deferred to the projection slice and to David.
- Consistency checks on `StreakInputs` (RT11, RT20) belong to the projection slice that builds the inputs. Severity: note.

## Re-review 2

Work list: the round-1 findings F-M1, F-M2 and F-m1 to F-m3 (RT1 to RT6, RT10).

- F-M1 (RT1), fixed. `test_drawn_moments_end_captured_or_missed_exactly_once` drives 0 to 6 drawn moments through `snap_moment.decide` with generated Trigger, Capture, CaptureFailed, ExpireWindow and MarkNotReached commands. It runs the session-end job, requires every moment to end terminal, and counts the `MomentCaptured` and `MomentMissed` events against the drawn count. `@example(scripts=[])` pins zero drawn (D8). DECISIONS item 10 says what the property replays. Control C1 is recorded.
- F-M2 (RT2), fixed. `test_session_job_steps_twice_change_nothing_the_second_time` runs MarkMissed and ExpireDispute twice on every replayed session. Property 5 runs ExpireWindow and MarkNotReached twice. A shared helper asserts that the second run is refused with the state unchanged. Control C2 is recorded.
- F-m1 (RT3, RT4, RT10), fixed. `week_close.py:115-117` refuses a week that is not locked through the machine before the timing guard and before counting. Two new example tests cover a closed week, whatever the time and the tallies, and a planning week.
- F-m2 (RT5), fixed. Controls C3, C4 and C5 are recorded beside the round-1 rescue control.
- F-m3 (RT6), kept by the implementer's choice, with a reason. It remains a confirmed necessity option and is not a defect.

### Re-review 2 status

✅ Complete

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
