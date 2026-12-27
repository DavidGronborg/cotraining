<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: review:wp5-rescue-api -->
# Review: wp5-rescue-api (rescue on the manual path, AC-5.6 to AC-5.8)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-rescue-api-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp5-rescue-api-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-api-research.md`
**Reviewed at commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6 (slice staged, uncommitted, worktree C:/dev/af-wt/wp5-rescue-api), round 2
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0 open (1 fixed in round 2)
- Minor: 0 open (3 fixed in round 2)

Round 2 closes every round-1 finding. The week read now lists the week's rescue rows in `WeekResponse.rescues` for both members, so the missed member can find a rescue and approve or dispute it (F-M1). A test pins that a rescue row dated Monday stays in its missed week (F-m1). The close is checked at the exact rescue deadline (F-m2). The unused tally builder is gone (F-m3). The round-2 team raised no BLOCK and no REQUEST_CHANGES. I checked each of its findings against the code. Each one is either an edge the code cannot reach today or a test-depth option below the report threshold, so all of them are recorded as NOTE rows. My validation re-run is green.

Repository rules applied: the repo's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `docs/DECISIONS.md`. The rpi skills, rpi-conventions and `SKILLS.lock.json` were read in the platform checkout. Loaded headers: rpi-review v1.0.8 | 1e94c1dec59a and rpi-conventions v1.1.13 | 67c025802547. The preloaded copy and the project copy of rpi-conventions match, and both match the lock.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

- **F-M1 (RT1), fixed in round 2:** No read listed a rescue session, so the rescue's partner-verify step could not be reached from the API. Round 1 cited `services/api/cotraining/adapters/db/planning.py:127`, `services/api/cotraining/http/planning.py:144-153` and `services/api/cotraining/app/checkin/commands.py:523-536`. Confidence: 85/100.
  - Round 2 verification: `services/api/cotraining/app/planning/commands.py:229-231` reads `rescue_sessions(week.id)` on a locked week, and the reschedule query now includes the rescue ids. `WeekView.rescues` (`app/planning/model.py:124`) carries them to `WeekResponse.rescues` (`http/planning.py:157`, default `[]`, filled at `:224`). `services/api/tests/http/test_rescue_routes.py:107` proves that both members see the rescue on `getWeek` and `getCurrentWeek`, that it never appears among the planned sessions, and that the missed member approves it by the listed id and the original then reads `rescued`. The contract was regenerated, and `npm run check -w @cotraining/contracts` passes in my re-run. W7 decision 1 records the choice (`docs/DECISIONS.md:505`).

### Minor

- **F-m1 (RT2), fixed in round 2:** A rescue row could fall outside its week's dates, and no test pinned that week N+1 ignores it. Round 1 cited `services/api/cotraining/app/checkin/rescue.py:110`. Confidence: 80/100. Verified: `services/api/tests/app/test_rescue_tick.py:190` claims on Monday `SECOND`, keeps the missed week's `pact_week_id`, and shows that after `auto_plan_due` the next week's sessions and view hold no rescue while the missed week's view lists it.
- **F-m2 (RT6), fixed in round 2:** The close-timing test did not check the deadline instant itself. Round 1 cited `services/api/tests/app/test_rescue_tick.py:155`. Confidence: 85/100. Verified: `test_rescue_tick.py:160-163` closes at exactly `deadline` with `closed_at == deadline`, and `deadline - 1 min` still refuses.
- **F-m3 (RT10), fixed in round 2:** necessity. `domain/checkin.member_tallies` was used only by its own test. Round 1 cited `services/api/cotraining/domain/checkin.py:76`. Confidence: 90/100. Verified: the function and its test are removed. No source reference remains; the only match is a stale `.pytest_cache` node id, which is gitignored run output. `tests/domain/test_rescue.py` covers `rescue_tallies`' ordering and zero defaults.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); the check ran because STAGE-INPUT carried a fidelity member)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). The test lens's lensFiles was an empty list again, so the member reviewed the test files in team.files, as in round 1. I also covered the test lens myself in round 2. The new F-M1 HTTP test, the F-m1 test and the F-m2 assertion each pin the finding they fix. The changes log records both negative controls re-run in round 2, each with its one-line patch confirmed by git diff --stat and restored with git checkout --. The data stays synthetic, and no test opens a network connection.
Findings log: written

Rows RT1 to RT16 are round 1's, unchanged except for their status. Rows RT17 to RT29 are round 2's. Every second-opinion claim was fact-checked against the code, and none was dismissed. Three adjustments were made to the round-2 members' findings:

- The zero-context reviewer's two SUGGESTs (RT17, RT18) and the test lens's SUGGEST (RT21) are recorded as NOTE, at confidence 50 to 60 (see the lower-confidence notes).
- Fidelity's citation `docs/DECISIONS.md:13` points into the ADR table. The text it describes is at line 505, so RT29 cites that line.
- Second opinion A's `0007_rescue.py:82` is cited at the downgrade's first statement, line 89.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/planning.py:127 | No read lists a rescue row, so the missed member cannot find the rescue to approve or dispute it and the rescuer cannot find it again after the claim
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/rescue.py:110 | A late-Sunday claim dates a week N rescue row on a Monday of week N+1; nothing pins that week N+1 views and auto-plan ignore it
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0007_rescue.py:89 | The downgrade refuses while rescue rows exist; the documented recovery path is a manual export and delete before a rollback
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_rescue_properties.py:50 | The property test runs 200 examples in about 45 s, unmarked, so it adds that time to every default unit run
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/rescue.py:81 | The claim checks ownership before status, so an owner rescuing a non-missed session gets owner_cannot_rescue rather than not_rescuable
- RT6 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/app/test_rescue_tick.py:155 | The close-timing test checks deadline minus and plus one minute but not the exact deadline instant where the close must be allowed
- RT7 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_rescue_properties.py:50 | The profile is derandomized, so every run replays the same 200 sequences; an opt-in randomized profile would keep exploring
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/planning.py:154 | The delete-sessions statement does not filter rescue rows; unreachable today since rescue rows exist only on locked weeks
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/rescue.py:97 | A claim late in the day leaves minutes before mark-missed ends the rescue and costs the allowance; recorded as W7 decision 6
- RT10 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/checkin.py:76 | necessity: member_tallies is now used only by its own test since tick.py moved to rescue_tallies; fold or drop one builder
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:428 | The original missed to rescued flip has no event of its own; only the rescue row session_verified event carries rescued_session_id, per W7 decision 7
- RT12 | NOTE | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/planning.py:127 | sessions() hides rescue rows from every plan and week view; the same gap as RT1
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:199 | The offer is judged at miss time and not re-checked at claim; safe since the claim re-checks allowance and window
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-27/wp5-rescue-api-changes.md:165 | No test reaches the tick auto-end below the minimum offer; a documented gap since the defaults make it unreachable
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/app/test_rescue_properties.py:246 | Invariant 3 checks the rescue deadline only when no rescue row exists; weaker than the plan wording but sound
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/checkin/rescue.py:64 | The partner-only offer and the route deviate from SPEC; recorded as decisions 4 and 5, pending David
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/rescue.py:137 | Verification re-runs the window rule at the claim instant; lowering rescue_window_hours between claim and verify would leave the rescue row submitted and hold the week close
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/app/test_rescue_properties.py:50 | About 5 percent of the 200 derandomized examples end with a rescued miss; the example tests in test_rescue_tick pin the rescued close directly
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_rescue_migration.py:42 | The 0007 migration and DB store tests were skipped in review runs without compose Postgres; the changes log records them passing in the full check
- RT20 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/rescue.py:156 | A missed row with a null missed_at gets no rescue deadline, so the close would not wait for it; the machine always sets missed_at on a miss
- RT21 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_rescue_properties.py:267 | Invariant 4 checks the streak only from zero; a carried streak with a rescued week is not exercised by the property test
- RT22 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_rescue_routes.py:135 | The route test approves the listed rescue by id; dispute by the listed id is not exercised at HTTP level
- RT23 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_rescue_tick.py:206 | The fake auto-plan puts the rescuer on Tuesday and Friday, so a same-day planned row beside a Monday rescue row is covered only by the DB store test
- RT24 | NOTE | confirmed | - | af-reviewer | test | - | The test lens globs match no Python test path under services/api/tests, so lensFiles was empty and the member fell back to team.files
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/rescue.py:134 | A rescue row later missed or disputed still consumes the week allowance and its original stays missed; documented as W7 decision 3
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0007_rescue.py:89 | The downgrade refuses while rescue rows exist and restores the 0005 unique constraint only after, so the contract step cannot hit a duplicate day
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0007_rescue.py:49 | necessity: the rescue self-reference check is nearly redundant since a rescue row gets a fresh id at insert and no path updates rescue_of
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/rescue.py:53 | A claim uses the week allowance even if its rescue row is later disputed to missed; the original cannot be re-claimed; David confirms at the gate
- RT29 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:505 | The week response rescues field defaults to an empty list but the generated client types it as always present; recorded in W7 decision 1, no app reads it yet

## Lower-confidence notes (below report threshold)

Confidence 50–79: surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The window is re-judged at verification. If `rescue_window_hours` were lowered between claim and verify, `rescued_state` would raise `PlanningConflict`, and the week close would wait on the rescue row — `services/api/cotraining/app/checkin/rescue.py:137` — Confidence: 60/100. This needs an operator to change a setting while a rescue is open. The docstring calls a refusal here a bug, and rolling back loudly is the safer of the two failure modes. A logged fallback could come with the projection slice (RT17).
- The property test exercises the rescued close in only about 10 of 200 examples — `services/api/tests/app/test_rescue_properties.py:50` — Confidence: 55/100. The three explicit `@example`s and `test_rescue_tick.py:170` and `:241` pin the rescued close as example tests, so the rule is covered. The property's breadth is an option (RT18).
- The streak property checks only from zero — `services/api/tests/app/test_rescue_properties.py:267` — Confidence: 55/100. The streak fold is the landed `fold_streak`, which `test_checkin_tick.py` tests. A rescued week reaches it only through `succeeded`, which invariant 1 pins (RT21).
- The other team NOTE rows (RT3 to RT5, RT7 to RT9, RT11, RT13 to RT16, RT19, RT20, RT22 to RT29) stand as the record. Each is either documented in DECISIONS W7 or cannot be reached today.

## Documented Deviations (not findings)

- Domain module written before its test, so no red run is recorded. Rationale: the module is two small delegating functions, and the negative controls stand in as the falsification evidence (changes log, Deviations 1).
- Four existing week-close tests and one outbox-count test were updated for the intended behaviour change (changes log, Deviations 2).
- `tests/http/test_session_membership.py` lists the new route. Rationale: that test requires every `{session_id}` route to be listed (Deviations 3).
- No test of the tick's auto-end below the minimum, because the defaults make it unreachable (Deviations 4, RT14).
- `tests/db/support.delete_rescue_rows` was added as a test-only recovery helper (Deviations 5).
- DECISIONS has 13 decisions instead of the plan's 12 (Deviations 6). The property test's weighting and beat spacing are described in Deviations 7.
- Decisions 4 (the offer goes to the partner only) and 5 (the route `POST /v1/sessions/{id}/rescue`) deviate from SPEC wording and are recorded for David.
- Round 2: F-M1 took the round-1 review's first option, a `rescues` list on the week read rather than a back-pointer on the original, and recorded it in W7 decision 1.

## Outstanding (not findings)

- Manual: David checks the thirteen DECISIONS entries against the diff. This is pending human verification.
- Manual: David accepts decisions 4 and 5 at the review gate, and decision 3's spent allowance (RT28). This is pending human verification.
- Manual: confirm the offer copy and that it reaches only the partner. This is pending human verification.
- Applying 0007 to any hosted database is David's call. No hosted database exists for the tick today.

## Validation Re-run (if performed)

Round 2, on the staged tree:

- `uv run pytest --ignore=tests/db -q` (services/api, addopts cleared, cache off) — pass, 1563 passed in 60 s
- `uv run ruff check` — pass ("All checks passed!")
- `uv run ruff format --check` — pass ("193 files already formatted")
- `uv run mypy` — pass ("no issues found in 184 source files")
- `npm run check -w @cotraining/contracts` — pass ("committed client is current and type-checks")
- `git status --short -- apps infra` — empty (ownership bound held)
- Not re-run: `node scripts/check.mjs --full` and the db tests. Compose Postgres on 127.0.0.1:4711 was not running, and I did not start it. I relied on the changes log's round-2 report: all 20 steps passed, with 1756 tests passing against the database. Round 2 made no schema change, so the 0007 migration tests are the same tests round 1 relied on. Research commit equals HEAD (58b2d7a), so no citation drift is possible.

## Follow-Up Work

### Deferred from scope (planned)

- The `rescue_expiring` nudge and the `week_closed` push (W16). Source: plan Out of Scope.
- XP, badges, reliability and `streak_state` for rescues (the projection slice). Source: plan Out of Scope.
- Releasing the allowance after a failed rescue (OD-1). Source: plan Out of Scope.

### Discovered during review (new)

- Mobile rescue screens read `WeekResponse.rescues` from the contract. Reason: the `apps/` slice needs it. Severity: none, the field is in place.
- An opt-in randomized Hypothesis profile and a carried-streak example (RT7, RT18, RT21). Reason: property breadth. Severity: note.
- A logged fallback when verification refuses on a changed window setting (RT17). Reason: an operator edge. Severity: note.
- The wf-wave test lens globs miss Python tests (RT24). Reason: a platform tooling gap, not this slice's. Severity: note.

## Re-review 2

Round 2 reviews the rework against round 1's work list. All four work items (F-M1, F-m1, F-m2, F-m3) are fixed and verified at the lines cited above. The rework stayed inside the slice's own files: planning model, commands and HTTP, the regenerated contracts, two test files, the domain module and its test, DECISIONS and AGENTS.md. Nothing under `apps/` or `infra/` changed. The round-2 team (fidelity aligned, zero-context, test lens, second opinions A and B) raised no BLOCK and no REQUEST_CHANGES.

### Re-review 2 status

✅ Complete

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
