<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp3-planning-api | agent: review:wp3-planning-api -->
# Review: wp3-planning-api (CoTraining W6: the planning API)

**Related plan:** .rpi-tracking/plans/2026-12-26/wp3-planning-api-plan.md
**Changes log:** .rpi-tracking/changes/2026-12-26/wp3-planning-api-changes.md
**Research:** .rpi-tracking/research/2026-12-26/wp3-planning-api-research.md
**Reviewed at commit:** 4f58fa1d8fae41fc7ed193d622f2bbcd90d45a3a (worktree C:/dev/af-wt/wp3-planning-api, branch run/wp3-planning-api, the slice staged and uncommitted)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

The slice does what the task, plan and research ask. Every plan step is marked done in the changes log with its files. Lint, format, types and the scan are clean, and the whole pytest suite passes, database tests included (re-run below). No team finding above SUGGEST survived its fact-check. Two AC readings remain for David to confirm: W6 decision 8 (the AC-3.1 shortfall in week 1) and D-2 (AC-3.3 is met by plan_locked only). They are under Outstanding.

Unattended run: nobody could be asked. This review ran in the worktree of the external repository C:/dev/cotraining. Its rules came from that repository's CLAUDE.md, AGENTS.md and services/api/AGENTS.md. The skill text and SKILLS.lock.json were read in the platform. The project's rpi-conventions header (v1.1.13 | 67c025802547) equals the preloaded copy and the lock; rpi-review v1.0.8 | 1e94c1dec59a equals the lock.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1, RT11):** A non-conflict exception in one candidate ends the whole tick step — services/api/cotraining/app/planning/tick.py:132 — Confidence: 90/100
  - Why: zero-context and second opinion A. `_attempt` catches only PlanningConflict and PlanningNotFound. Any other error (a database error, or a bad zone on one pact) leaves `auto_plan_due` or `lock_due`, and `jobs/tick.py:45-48` logs it by class name. The next beat lists candidates in the same order and fails on the same pact, so every later pact's lock waits.
  - Recommended action: catch per candidate inside the step loop, log the class name, and go on to the next candidate. Add one fake test with a raising pact before a good one.
- **F-m2 (RT3, RT16):** Auto-plan on a late tick places slots that have already started — services/api/cotraining/app/planning/tick.py:178 — Confidence: 85/100
  - Why: zero-context and second opinion B. `due_week_starts` includes the current week once its lock has passed (`domain/planning.py:127-133`). `auto_plan` places last week's weekdays with no check against now (`domain/planning_rules.py:111-141`), while a member's own plan is refused `start_in_past` (`domain/planning.py:89-91`). A tick that was down into the week, or a pact resumed mid-week with that week still in planning (D-6), gets sessions that already began, and the lock follows in the same beat. On the normal path (lock Sunday 20:00, week from Monday 00:00) this does not happen.
  - Recommended action: drop the auto-placed slots whose start is at or before now and record them as shortfall, or write the case down as a W6 decision. Add one late-tick test either way.
- **F-m3 (RT2):** plan_locked names the partner by the full display name — services/api/cotraining/app/planning/tick.py:83 — Confidence: 80/100
  - Why: zero-context. `_partner_name` passes `users.display_name` as `partner_first_name`. Copy that expects a first name can show a full name on a lock screen. W5 decision 10 already lets push bodies carry the display name, so this is copy fit, not a data leak.
  - Recommended action: take the first token, or confirm with the copy owner that the display name is meant.
- **F-m4 (RT13):** No database test proves the week row lock serialises concurrent commands — services/api/cotraining/app/planning/commands.py:108 — Confidence: 80/100
  - Why: test lens. W6 decision 11 rests plan, auto-plan and lock on `SELECT ... FOR UPDATE` of `pact_weeks`. No test runs two of them at once, so dropping FOR UPDATE would go unnoticed.
  - Recommended action: one tests/db case with two connections, one holding the row lock while the other waits or is refused.
- **F-m5 (RT14):** The week-1 shortfall lock (W6 decision 8) is pinned only by the database twin — services/api/tests/app/test_planning_tick.py:107 — Confidence: 85/100
  - Why: test lens. The fake test of the no-history auto-plan never calls `lock_due`, so a default pytest run without Postgres does not cover AC-3.1's one exception.
  - Recommended action: add `lock_due` to that fake test and assert the week locks with B at 0 sessions.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); the fidelity check ran because the run carries it, the implementer tier is assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always), ran; security dropped (no critical path). The test lens member received an empty lensFiles list and reviewed the test files of team.files, as it says.
Findings log: written

Fact-check: every second-opinion claim was checked against the code. Four did not hold and are dismissed below. RT12 and RT17: `pact_members.weekly_target` is written only by `sign` (services/api/cotraining/app/pact/commands.py:302-317), before the pact is active, so a stored plan target cannot drift from the member's at lock today. RT15: activation picks `starts_on` as the first Monday whose plan lock is still ahead (services/api/cotraining/app/pact/commands.py:324-326), so no pact starts with its first lock already passed. RT19: the task points at SPEC E3-1 to E3-4 and AC-3.4, and the reschedule rule is AC-3.4. RT20: BRIEF.md:273 names the current-week route. RT10: the database tests were re-run here against a throwaway Postgres (175 passed), so the open claim is closed. No member raised a BLOCK.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/planning/tick.py:132 | A non-conflict error in one candidate ends the whole step, and the same pact fails first on every beat, so later locks wait
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/planning/tick.py:83 | plan_locked passes the full display name as the partner first name in the push body
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/planning/tick.py:178 | Auto-plan places last week slots without checking them against now, so a late tick plans sessions already started
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/planning/commands.py:466 | A late approval rolls back and leaves the request pending, still counting toward the quota until a decline; decision 12, no test
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/planning/commands.py:390 | Reschedule request and answer do not check the pact status, while the plan put refuses a pact that is not active
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/planning/commands.py:313 | The planning window and the due weeks recompute the lock from the current zone instead of the stored lock instant; latent today
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/planning.py:66 | Tags are called preset but any short string is accepted; kept out of payloads and the read-only role like free text
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/planning/tick.py:107 | Each beat reads every active pact and its weeks one query at a time; fine at beta scale
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/planning/tick.py:250 | AC-3.1 yields to a recorded shortfall for a first-week member with no history; W6 decision 8, for David
- RT10 | NOTE | dismissed | - | af-reviewer | zero-context | services/api/tests/db/test_planning_events.py:223 | The database tests were skipped for the member; the lead re-ran them on a throwaway Postgres and all 175 passed
- RT11 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/planning/tick.py:132 | Same as RT1: catch per candidate and log the class name so one bad pact cannot starve the rest
- RT12 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/planning/tick.py:250 | A changed weekly target after planning would stall the lock, but only sign writes it, before the pact is active
- RT13 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/planning/commands.py:108 | No database test runs two planning commands at once, so dropping the week row lock would go unnoticed
- RT14 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_planning_tick.py:107 | The week-1 shortfall lock is pinned only by the database twin; the fake test never calls the lock step
- RT15 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/planning/tick.py:150 | A pact activated after its first lock cannot occur: activation picks the first Monday whose lock is still ahead
- RT16 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/planning/tick.py:178 | Same as RT3: a tick down across the lock auto-plans slot instants that may already be past
- RT17 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/planning/tick.py:250 | Same claim as RT12; the weekly target cannot change once the pact is active, so the stuck week is not reachable
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/planning/tick.py:253 | Auto plans with a shortfall lock anyway, so the week-1 case without history does not meet AC-3.1; decision 8
- RT19 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/planning/commands.py:398 | necessity: reschedule is in scope, since the task cites SPEC E3-4 and AC-3.4 by name
- RT20 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/planning/commands.py:259 | necessity: the current-week route is in the BRIEF route list, so it is not surplus
- RT21 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/planning/tick.py:269 | AC-3.3 both-notified is met only by plan_locked; auto-plan and reschedule enqueue nothing for want of a catalogue trigger; D-2
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/planning/tick.py:224 | The lock alone refuses a week with an unplanned member; the beat runs auto-plan first, and this is tested
- RT23 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/planning/tick.py:252 | The lock refusals for a changed target and for a member plan count off its target have no test of their own
- RT24 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_planning_events.py:187 | The database AC-X3 twin compares row counts, not contents; the fake twin compares full state
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:130 | The planner assumes the database URL logs in as the jobs role and nothing checks it; the hosted wiring is outside this slice
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0005_planning.py:190 | The downgrade drops the tables with no guarded schema grant, matching 0001 to 0004; the admin must be an owner member

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, recorded and not filed as findings. Confidence below 50 is left out.

- The NOTE rows above (RT4 to RT9, RT18, RT21 to RT26) are confirmed observations of low impact or documented decisions — Confidence: 60 to 75/100 — each is either latent today or a choice the W6 decisions record.

## Documented Deviations (not findings)

- Week rows are created inside the command that first needs them, not by an event-less tick step — Rationale: keeps every state change in run_command (W6 decision 3).
- Commands lock the pact_weeks row instead of the pact row — Rationale: ct_jobs has no UPDATE on pacts, which FOR UPDATE needs; probed on PostgreSQL 16 (W6 decision 11).
- Store method set folded (due_weeks, members_without_plan, previous_week into active_pacts plus pure due_week_starts) — Rationale: fewer store methods, same tests.
- Domain names (planning_open for planning_window; week_bounds, week_in_pact, current_week_start added).
- enqueue_push takes a PushRecipient protocol instead of UserRecord — Rationale: ct_jobs may not read users.email.
- plan_locked due instant is now, not locks_at — Rationale: quiet hours judged at the real lock time.
- Reschedule refinements (one open request per session, two_on_one_day, owner and partner checks) — W6 decisions 7 and 12.
- A partner session of an unlocked week answers 404 by id (D-11 applied to the session read).
- No separate index on planned_sessions (pact_week_id, user_id) — the unique day index serves the prefix.
- test_outbox_migration.py moved two ct_jobs refusals to a 0004-only case, because 0005 lifts them.
- tests/test_tick.py moved with the beat_loop rename and the planning-off line.
- A private loopback Postgres on 4791 for iteration, removed after.

## Outstanding (not findings)

- W6 decision 8 (a first week with no history locks with a shortfall, so AC-3.1 holds except for that case) needs David's confirmation — from changes log, Release Summary.
- W6 decision 10, the fallback words din makker and your partner, is copy for David — from changes log, Manual verification (pending human).
- The hosted tick locks nothing until an infra slice gives it the ct_jobs login and COTRAINING_DATABASE_URL (W6 decision 14) — from changes log, Manual verification (pending human).
- D-2: AC-3.3's both-notified is read as met by plan_locked; a stricter reading needs a new catalogue trigger — research Open Decisions.

## Validation Re-run (if performed)

Run by this review in the worktree, with the slice staged:

- `uv run --directory services/api ruff check` — pass
- `uv run --directory services/api ruff format --check` — pass (169 files)
- `uv run --directory services/api mypy` — pass (162 source files)
- `uv run --directory services/api python -m tools.scan` — clean
- `uv run --directory services/api pytest -o addopts="" -q` — pass, 1458 passed, 175 skipped (database tests skip without Postgres)
- `COTRAINING_TEST_DB_PORT=4792 COTRAINING_REQUIRE_DB=1 uv run pytest tests/db -o addopts="" -q` against a throwaway loopback postgres:16.16 container (repository placeholder password, synthetic data, removed afterwards) — pass, 175 passed
- `npm run check -w @cotraining/contracts` — pass (committed client is current and type-checks)
- Not re-run: `node scripts/check.mjs --full` (it binds the shared compose project and port 4711 that the W6 sibling slices use) and the three negative controls; the changes log records the full check green on its second run and each control red, then restored.

Research fidelity: the review-time commit equals the research commit (4f58fa1), so no citation drift. Spot-checked services/api/cotraining/app/pact/commands.py:322-329 (start and end at activation, now 324-330) and the outbox enqueue the research cites: both resolve. The selected approach (four tables in 0005, PlanningService plus two tick steps, the PactService due-step pattern) is what was built. Scope: no file under apps/ or infra/, and nothing in the platform repository.

## Follow-Up Work

### Deferred from scope (planned)

- Check-in routes and columns — Source: plan Out of Scope (cotraining-D8, wp5-manual-checkin-api).
- plan_not_set reminders and new push triggers — Source: plan Out of Scope (W16).
- The hosted tick's database login — Source: research Potential Next Research (infra slice, David's).
- An expiry step for unanswered reschedules — Source: plan Out of Scope (D-8).

### Discovered during review (new)

- Per-candidate error isolation in the planning tick steps — Reason: F-m1, Severity: minor.
- Auto-plan on a late tick drops or records slots already past — Reason: F-m2, Severity: minor.
- A fake lock test for the week-1 shortfall, and a database concurrency test for the week row lock — Reason: F-m4, F-m5, Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
