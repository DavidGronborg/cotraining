<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: review:wp5-manual-checkin-api -->
# Review: wp5-manual-checkin-api (cotraining-D8 manual check-in, pre-gate mode of WP5)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-manual-checkin-api-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp5-manual-checkin-api-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp5-manual-checkin-api-research.md`
**Reviewed at commit:** 6b410b8502a6fefa86f06187cf7c0ecbfd2c7e67 (HEAD; the slice is staged, not committed)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Round 2 (re-review after rework 2). The one round-1 finding, F-M1 (RT7), is fixed: `services/api/tests/app/test_checkin_tick.py:330` carries the streak through 1, 2 and then 0 over three weeks, and its negative control failed and was restored (changes log, Rework 2). No production code changed in the rework. No team member raised a BLOCK, and no new finding reaches the report threshold. The new rows are NOTEs or dismissed claims; the ones worth David's eye are listed under Follow-Up.

Unattended run: nobody could be asked. This repository is the external repository `C:/dev/cotraining` (worktree `C:/dev/af-wt/wp5-manual-checkin-api`). Its `CLAUDE.md` gives the commands. The rpi skills and `SKILLS.lock.json` were read in the platform. Skill headers loaded: rpi-review v1.0.8 `1e94c1dec59a`, rpi-conventions v1.1.13 `67c025802547` (the project copy and the preloaded copy match). Both equal the lock. The `Agent` tool is not available to this role, so I ran all five checks in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) are in their own section below.

### Critical

None.

### Major

None. F-M1 (RT7), the round-1 Major, is fixed (see Re-review 2).

### Minor

None.

## Re-review 2

What changed since round 1: one test, `test_the_streak_grows_from_the_previous_week_and_resets_on_a_failure` in `services/api/tests/app/test_checkin_tick.py:330`. `git status --short` shows the same slice paths staged as in round 1 and an empty `git diff --stat`, so nothing unstaged sits in the tree.

The five checks, round 2:

1. Plan coverage: every plan step still has `[x]` in the changes log's `## Plan step status`; the rework row `Step 3.9 (rework 2)` names the test file.
2. Research fidelity: unchanged; the rework touched a test only.
3. Conventions: `ruff check` and `mypy` pass (re-run below).
4. Validation: the test asserts `streak_after` `[1, 2]`, the week view's streak 2, the `week_closed` payload's streak 2, and week three `failed` with 0 (`fold_streak` agrees). It exercises the previous-week lookup at `services/api/cotraining/app/checkin/tick.py:398-401`. The changes log records the review's negative control (`next_streak(0, outcome)`), which failed with `[1, 1] == [1, 2]` and was restored with `git checkout --`, and `node scripts/check.mjs --full` exit 0 with pytest `1707 passed`.
5. Scope: no path outside the owned ones; nothing under `apps/` or `infra/`.

Team findings, round 2. I checked each against its cited line:

- The zero-context reviewer's REQUEST_CHANGES on the pause-consent race (`app/pact/commands.py:369`) restates round-1 RT2. The code bears it out: `consent_pause` reads the probe before its own unit of work, and Start locks the week, not the pact. The member adds that the session is stuck while paused: true, since End and the tick's auto-end both refuse a pact that is not active (`app/checkin/commands.py:191-196`, `app/checkin/tick.py:141`). But a pause ends by itself after `pause_max_days` (`app/pact/commands.py:458-461`) or by an early resume, and the next beat then auto-ends the session. It needs two people acting within one request of each other. My confidence stays 60, as in round 1, so it is a NOTE (RT22), with the fix listed under Follow-Up.
- The member's SUGGEST on `_attempt` (`app/checkin/tick.py:102`) holds in the code: only `PlanningConflict` and `PlanningNotFound` are swallowed, so another exception ends that step's loop for the beat. It needs a second defect (a row that violates a constraint) to bite, and the step failure is logged by class. Confidence 65: NOTE (RT23).
- Second opinion B's claim at `app/checkin/tick.py:207` holds: an auto-end stamps `started_at + session_max_hours` (4 h), so after a tick outage longer than `verify_timeout_hours` (24 h) the same beat's auto-approve leaves the partner no dispute window. It needs a day-long outage. Confidence 60: NOTE (RT36).
- Second opinion B's necessity claim on `composition.py:99` fails its fact-check: the probe swap is plan Step 3.6 and a derived objective in the plan (AC-2.4), so it was asked for (RT37, dismissed).
- Two second-opinion-A citations point past the end of their files (`app/checkin/commands.py:801`, 440 lines; `app/checkin/tick.py:600`, 431 lines). The facts they state hold at other lines, so I recorded them at the lines that bear them (RT32 at `commands.py:311`, RT34 at `tick.py:398`), each a duplicate of a round-1 row.
- Second opinion A's note on `ck_pact_weeks_closed` (`0006_checkin.py:86`) asks for a test that already exists: `services/api/tests/db/test_checkin_migration.py:83` expects the constraint's `IntegrityError` (RT33).

### Re-review 2 status

✅ Complete

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer: opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always; team.lensFiles came out empty because the pinned globs match no Python test file, so the member reviewed the slice's test files from team.files); dropped: security (score 0, no critical path)
Findings log: written

Rows RT1 to RT21 are round 1's, unchanged but for RT7's status (fixed, verified in round 2). Rows RT22 on are round 2's. No member raised a BLOCK in either round.

- RT1 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/tick.py:226 | Re-proof ends at the day end by the landed machine and AC-4.15 itself (until the end of its scheduled day); the slice implements the spec as written, so this is no defect here
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:438 | Start and pause consent can race: the landed consent_pause reads the probe before its own transaction (pact commands 369); rare, recoverable on resume; follow-up for the pact service
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:311 | One session_finished per session: after a re-proof End the partner gets no second push; plan Open Decision 8 and W7 decision 8 accept it
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/planning.py:181 | Each step lists all open sessions of active pacts and filters by time in Python; fine at tester scale
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0006_checkin.py:262 | The member ran without Postgres; the changes log records the database suites with COTRAINING_REQUIRE_DB=1 and the full check green, which this review did not repeat
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:162 | The check-in tick builds its own engine beside the planning tick, so the tick job holds two pools
- RT7 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/app/test_checkin_tick.py:309 | AC-5.8 streak +1 is only tested from 0; no test reaches a streak of 2, so the previous-week lookup in the tick is untested
- RT8 | NOTE | confirmed | - | af-reviewer | test | .claude/workflows/wf-wave.js:913 | The pinned test lens globs match no Python test file, so lensFiles is empty for a Python repository; a platform follow-up
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/checkin/tick.py:352 | Week close passes empty rescue deadlines as W7 decision 10 records; rescue stays out of scope
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:496 | The day end of AC-5.5 is read as the next local midnight in the pact zone, recorded as W7 decision 7
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0006_checkin.py:1 | The 0006 grant literals match the grants matrix, and the guarded schema CREATE grant wraps the one owner change
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/tick.py:292 | Each step re-reads under the week lock and the machine refuses a handled candidate, so a rerun writes no event
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/planning.py:35 | The API role reads pacts.forfeit_text through its table-level SELECT; a later column narrowing would break the planning reads
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/tick.py:340 | A pact week with no row (pause or renewal gap) keeps the streak; it matches the specified rule
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0006_checkin.py:77 | ck_pact_weeks_closed holds on existing rows only because no earlier code closed a week; no such writer exists
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:195 | The fact holds, but the plan chose it (Open Decision 8, W7 decision 8); kept as an option for David at the gate, not a rework item
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:393 | A second dispute's proof_disputed is deduped away; the fact holds, and it is recorded in W7 decision 8 as a documented deviation
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/tick.py:331 | Auto-approve idempotency rests on auto_verdict refusing a non-submitted session; the AC-X3 test drives the public per-candidate method
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/tick.py:407 | A missing pact week does not reset the streak; this path does not exercise it
- RT20 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/planning.py:556 | necessity: the forfeits read has no production caller, but plan Step 1.5 names it and the database twin uses it; the plan asked for it
- RT21 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/planning.py:122 | necessity: snap_count in the response is asked for: the task names snap_count 0, and the plan checks it in the body
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/pact/commands.py:369 | Round 2 restates RT2: a Start committing between the pause probe and the consent leaves a live session in a paused pact; it ends on the beat after the resume; pact service follow-up
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/tick.py:102 | A tick step swallows only planning conflict and not-found, so any other error on one candidate ends that step for the beat; it needs a second defect to bite
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:311 | Duplicate of RT3 and RT16: a re-proof gets no second partner push and can pass on a silent auto-approve; W7 decision 8 accepts it, for David at the gate
- RT25 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/tick.py:364 | Week close refuses a pact that is not active; once complete_due joins the tick the final week could not close; settle before that wiring
- RT26 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/composition.py:162 | Duplicate of RT6: the check-in tick and the planning tick each build an engine, so the tick job holds two pools
- RT27 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:84 | Duplicate of RT1: a dispute raised after the session day leaves no re-proof; spec AC-4.15 as written, a product question for David
- RT28 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_checkin_commands.py:165 | The below-minimum End test checks the last event type but not the event count; the database twin covers the count
- RT29 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_checkin_tick.py:330 | RT7 closed: the streak test reaches 2 and resets to 0, and its negative control is recorded as applied and restored
- RT30 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/checkin/commands.py:195 | Duplicate of RT16: a re-proof gets no second partner push; a documented decision for David at the gate
- RT31 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:496 | Duplicate of RT10: the day end of AC-5.5 is the next local midnight in the pact zone, W7 decision 7
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/commands.py:311 | Cited line 801 is past the end of the file; the dedupe fact holds at the session push, duplicate of RT3 and RT17, documented in W7 decision 8
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0006_checkin.py:86 | The week close constraint ties closed status to closed_at; the migration test already expects its violation at test_checkin_migration.py line 83
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/tick.py:398 | Cited line 600 is past the end of the file; the fact holds here: a missing week does not break the streak, duplicate of RT14 and RT19
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0006_checkin.py:117 | Only ct_jobs reads forfeit_entries, and grants.py agrees; an API read of forfeits later needs its own revision
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/tick.py:207 | An auto-end stamps start plus the maximum length, so after a tick outage over the verify timeout the same beat auto-approves with no dispute window
- RT37 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/composition.py:99 | necessity: the live-session probe swap is plan Step 3.6 and a plan derived objective for AC-2.4, so it was asked for
- RT38 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:493 | necessity: duplicate of RT16 and RT17; W13 or W16 changes the dedupe key if a re-proof must notify again

How I settled the round-1 rows that were not plain NOTEs is unchanged from round 1. In short: RT1 is the spec's own rule (AC-4.15), RT2, RT16 and RT17 are NOTEs (a rare, self-healing race and two documented decisions), and RT20 and RT21 failed their fact-check because the plan and the task asked for both surfaces. Round 2's settlements are under Re-review 2 above.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: listed for the record, not filed as findings. Anything below 50 is omitted.

- A Start racing a pause consent can leave a `live` session in a paused pact — `services/api/cotraining/app/pact/commands.py:369` — Confidence: 60/100 — it needs two requests within one request of each other, and it heals on the beat after the resume (RT2, RT22)
- A re-proof gets no partner push, so it can be auto-approved unseen — `services/api/cotraining/app/checkin/commands.py:195` — Confidence: 70/100 — the plan accepted this on purpose. Together with THREAT-MODEL T20 (W7 decision 12) it is worth David's look at the gate (RT16, RT24, RT30)
- One failing candidate ends a tick step for the beat — `services/api/cotraining/app/checkin/tick.py:102` — Confidence: 65/100 — needs a row that already breaks a constraint; the step failure is logged (RT23)
- A day-long tick outage leaves an auto-ended session no dispute window — `services/api/cotraining/app/checkin/tick.py:207` — Confidence: 60/100 — needs an outage longer than `verify_timeout_hours` (RT36)

## Documented Deviations (not findings)

- The `ct_jobs` forfeit-text refusal in `tests/db/test_planning_migration.py` was replaced with a `pacts.created_by` refusal, because 0006 grants `forfeit_text` by plan. Rationale: the plan's grant supersedes the W6 pin (W7 decision 14). Source: changes log, Additional or Deviating Changes.
- `test_no_check_in_route_exists_yet` now asserts the four check-in routes and their tag. Rationale: the W6 placeholder is what this slice replaces.
- The `build_checkin_tick` tests sit in `tests/test_tick.py` beside `build_planning_tick`'s. Rationale: mirror W6.
- There is no `CHECKIN_OFF` log line. Rationale: the check-in steps are off exactly when planning is.
- Docstrings were updated in `app/outbox.py` and `app/pact/commands.py` (added Step 3.11). Rationale: docs ship with the code. Both are inside `services/api/` (file ownership).
- The second dispute's `proof_disputed` is deduped (W7 decision 8), the dispute text is kept through a re-proof (W7 decision 6), and `close_week` refuses `plan_incomplete` rather than inventing a target.
- fabrik-data: expand only and reversible (the downgrade to 0005 is tested), no backfill, no maintenance window, never auto-applied hosted.

## Outstanding (not findings)

Manual success criteria are not Implement's to certify. This review checked what it could:

- The negative controls failed and were restored, including round 2's streak control. The changes log records each failing run with its `git diff --stat`. I found no unstaged edit in the worktree now (`git diff --stat` is empty, and every slice path shows as staged only). A human should still read the recorded runs.
- W7 decision 1 is enough for W13. I read `docs/DECISIONS.md:486`: it names `check_in_mode`, `'manual'`, `ck_planned_sessions_mode`, `snap_count`, `missed_count`, the four routes and the unchanged `CheckInService.approve`/`dispute` path. The human check remains.
- Nothing outside the owned paths changed. `git status --short` lists only `docs/DECISIONS.md`, `packages/contracts/`, `services/api/` and the untracked `.rpi-tracking/`. Nothing under `apps/` or `infra/` changed.
- For David (changes log Release Summary): W7 decision 12 (T20 accepted for the manual loop), the settings proposals `reproof_limit` 1 and `dispute_reason_max_chars` 200, and W7 decision 10's rule for paused pacts. Applying 0006 hosted is David's job, before the new API or tick image runs. Merging the slice into `C:/dev/cotraining` is an A10 action David accepts.

## Validation Re-run (if performed)

Round 2:

- `uv run --directory services/api pytest -q`: pass, exit 0 (database tests skipped: no Postgres on 127.0.0.1:4711)
- `uv run --directory services/api pytest -q tests/app/test_checkin_tick.py tests/app/test_checkin_commands.py tests/http/test_checkin_routes.py`: pass, exit 0
- `uv run --directory services/api ruff check`: pass (`All checks passed!`)
- `uv run --directory services/api mypy`: pass (175 source files)
- I did not repeat the database suites or `node scripts/check.mjs --full`, for the reason round 1 gave: the compose project has the fixed name `cotraining` and binds fixed ports, so `up`/`down -v` from this worktree could tear down a sibling W7a slice's check. The changes log records, for rework 2, `check: all 20 steps ok (--full)` with pytest `1707 passed` and the new test staged.

Round 1: the same four commands passed, plus `python -m tools.scan` (`scan: clean`).

## Follow-Up Work

### Deferred from scope (planned)

- Rescue (AC-5.6), `rescue_deadlines` and the rescue push. Source: plan Out of Scope.
- Snaps, moments, `missed_count` and camera consent (W13 `wp5-verify-reproof`). Source: plan Out of Scope.
- The slow verifier's reliability drop, `streak_state`, forfeit routes, and amount and currency columns. Source: plan Out of Scope.

### Discovered during review (new)

- AC-4.15's day-end bound leaves no re-proof for a dispute raised after the session day. This is a product question for David (RT1, RT27). Severity: none here (spec as written).
- Move the pause-consent live probe inside the pact's locked transaction, or have Start lock the pact row (RT2, RT22). Severity: Minor, pact service.
- Consider a per-reproof dedupe key for `session_finished` and `proof_disputed` if David overrides Open Decision 8 (RT16, RT17, RT24, RT38).
- Isolate a failing candidate inside each check-in tick step, as the outbox drain does (RT23). Severity: Minor.
- Give an auto-ended session a dispute window that starts when it is submitted, or skip auto-approve in the beat that auto-ended it (RT36). Severity: Minor.
- Decide how the final week of a pact closes before `complete_due` is wired into the tick (RT25).
- Platform: the pinned `test` lens globs in `.claude/workflows/wf-wave.js` match no `test_*.py`, so an external Python repository gets empty lensFiles (RT8).

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
