<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r3 | agent: review:wp6-projections-stats-api-r3 -->
# Review: wp6-projections-stats-api-r3 (round 3, F-M4 claimed rescue after the week end, F-m3 replay against live writers)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-projections-stats-api-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-r3-research.md`
**Reviewed at commit:** 40c4f6c9d6f2a44547f1c0fa1fceffe6b0e02f84 with the slice staged (worktree C:/dev/af-wt/wp6-projections-stats-api-r3, branch run/wp6-projections-stats-api-r3)
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Both round 3 fixes are in the code, each has a test that the changes log shows red before the fix, and every negative control the task names was run and restored. The F-M4 rule matches the task's "until its rescue window ends or the week closes, whichever comes first". The F-m3 lock pair closes the read-then-clear race. The three Minor findings are wording and one untested interval. None changes behaviour, so they are carried forward and do not need a rework round.

Assumptions (unattended, nobody could be asked): the repository is the external one, so its own CLAUDE.md governs the checks. I re-ran the stats app tests, ruff and mypy, but not `node scripts/check.mjs --full`; the changes log's exit-0 run (run 2, all 20 steps ok) is the evidence for it. Run 1 failed on two cold-start jest timeouts under `apps/`, which the slice does not touch. The rpi-conventions header loaded is v1.1.13 | 67c025802547 and rpi-review v1.0.8 | 1e94c1dec59a; both equal SKILLS.lock.json.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT20):** The docstring and DECISIONS item 20 call the stats live-week instant "the close's own rule" and "the close's own ready time", which is inaccurate — services/api/cotraining/app/stats/service.py:157, docs/DECISIONS.md (slice section, item 20) — Confidence: 85/100
  - Why: check #3. The close's ready time is `week_close_at(week end, unclaimed deadlines)` (app/checkin/tick.py:406-413, app/checkin/rescue.py:152-158). It does not include claimed rescue windows. The close instead refuses `sessions_open` while any rescue row is non-terminal (tick.py:394-395). The stats rule adds the claimed windows. In practice it agrees with what the close does, because a week whose rescue is in flight cannot close, but it is not the same formula.
  - Recommended action: reword both to say the week is live until its end, its open unclaimed deadlines and its rescue rows' windows, or until the close, whichever comes first. No code change.
- **F-m2 (RT21):** The replay lock rule depends on READ COMMITTED, and AGENTS.md does not say so — services/api/AGENTS.md:94 — Confidence: 85/100
  - Why: check #3/#5, from RT3 and RT19. Nothing in `cotraining/` sets an isolation level (grep is empty), so the Postgres default holds and the database test proves the rule at that default. Under REPEATABLE READ the snapshot would be taken at the lock SELECT, before the lock is granted, and the race would come back. A future replay entrypoint could change the isolation level without knowing this.
  - Recommended action: add one sentence to the AGENTS.md rule and the replay docstring that the replay's unit runs at READ COMMITTED.
- **F-m3 (RT5, RT10):** No test reads streak_state between a rescue window's end and the close — services/api/tests/app/test_stats_projection.py:578 — Confidence: 80/100
  - Why: check #4. DECISIONS item 20 says a rescue row still owed after its window reads `building` until the close. The guard at :578 runs the close at the window instant, so the window-only part of the skip branch is unpinned.
  - Recommended action: add one test that reads at the window end plus a little, with the week still locked, and expects `building`.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Fact-checks of the members' REQUEST_CHANGES and second-opinion claims:

- Row RT3 is dismissed as a defect. The claim is about a precondition, and that precondition holds today: no isolation level is set in `cotraining/`, the Postgres default is READ COMMITTED, and `tests/db/test_stats_events.py:292` exercises the default. Its cited line does not exist (replay.py has 74 lines; the lock is at replay.py:53 and stats.py:281-285). The documentation gap it points at is kept as RT21 (F-m2).
- Row RT16 is dismissed. The claim is that main closes a claimed-rescue week at the week end on the next tick, so `at_risk` lasts only until that tick. The code says otherwise. `close_week` refuses `sessions_open` while any planned session or rescue row is non-terminal (app/checkin/tick.py:394-395), so a claimed rescue still in flight holds the week `locked` and the at_risk reading lasts to the window end. A verified rescue's `rescued` reading lasts until the next tick closes the week, which is the task's "or the week closes, whichever comes first". The inaccurate wording in item 20 is kept as RT20 (F-m1).
- Row RT17 is dismissed for the same reason: tick.py:394-395 holds the week open for a non-terminal rescue row, so the close does not miss a claimed rescue in flight, and there is no main-side gap.
- Row RT4 is dismissed for this round. The per-pact and per-user locks in the replay are round 2's code, which this round was told to leave as it is. The lock-table cost is real Postgres behaviour, but it matters only at a scale far beyond the demo. It is listed under Follow-Up Work.
- Every NOTE was checked against its line and holds as an observation.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/stats/service.py:186 | The stats week-live rule includes claimed rescue windows while the close waits only for unclaimed deadlines; the read stays correct because a closed week is no longer locked
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/stats/replay.py:53 | The replay lock has no timeout, so live commands wait for the whole replay; documented and accepted
- RT3 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/replay.py:418 | The replay is race-safe only under READ COMMITTED and nothing pins that isolation level for the replay unit of work
- RT4 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/replay.py:434 | The replay holds one advisory lock per pact and per user until commit, which can exhaust the shared lock table at scale and is redundant under the exclusive replay lock
- RT5 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:186 | Between the last rescue window end and the close the week drops out of live reads and reads building; no test covers that interval directly
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/stats.py:53 | Advisory lock keys use a 32-bit hashtext in one shared keyspace; a collision with the replay key could deadlock two live writers, odds tiny
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:312 | A creditor who left the pact gets 404 on settle and nobody can settle that entry; intent not stated
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:311 | settled_at comes from a clock read separate from the event instant; DECISIONS item 18 already records the gap
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/stats.py:154 | The replay reads the whole event log into memory under the exclusive lock, so a hosted replay blocks live commands for its whole length
- RT10 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_stats_projection.py:578 | No test reads state between window end and close; this guard runs the close at the window instant, so the skip-by-window branch alone is unpinned
- RT11 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_stats_projection.py:553 | The F-M4 negative control reverted the skip and the deadline together; a deadline-only revert was not run
- RT12 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_stats_events.py:275 | The blocked probe counts any ungranted advisory lock in the test database, sound only while the replay is the sole lock holder
- RT13 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/support.py:31 | Per-phase DB evidence came from a private Postgres on 4791; the passing full check used the default setup
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/stats/projector.py:123 | fact_for reads rows before the shared lock; the result stays correct because the fact comes from the command's own transaction
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/stats/service.py:186 | The stats rule waits for every rescue window while the close waits for unclaimed ones; no output differs
- RT16 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/service.py:186 | Claims main closes a claimed-rescue week at the week end on the next tick, so at_risk and rescued readings end at that tick
- RT17 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/tick.py:406 | Claims the tick passes only unclaimed deadlines, so a claimed rescue in flight does not hold the week open
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/stats.py:54 | Advisory keys use hashtext with no namespace; a collision only adds waiting, worth a sentence in AGENTS.md
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/projector.py:127 | The lock order holds only while the replay read runs at READ COMMITTED; no isolation setting appears in the code
- RT20 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/cotraining/app/stats/service.py:157 | The docstring and DECISIONS item 20 call the live-week instant the close's own ready time, but the close excludes claimed windows and waits on terminal rows instead
- RT21 | SUGGEST | confirmed | - | af-reviewer | lead | services/api/AGENTS.md:94 | The replay lock rule depends on READ COMMITTED and AGENTS.md does not say so; one sentence would pin it for a future entrypoint

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings. (Confidence below 50 is omitted.)

- The replay's per-pact and per-user advisory locks are redundant under the exclusive replay lock and cost lock-table slots — services/api/cotraining/app/stats/replay.py:70 — Confidence: 60/100 — round 2 code, out of this round's scope, demo scale.
- A deadline-only revert of F-M4 was not run as a control — services/api/tests/app/test_stats_projection.py:553 — Confidence: 55/100 — by reading streak.py:71-73, the at_risk test would catch it.

## Documented Deviations (not findings)

- Step 2.1 counts the window of every rescue row, not only rows still owed — Rationale: a verified row is not owed, so the verified-rescue reading needs it. This matches the research's Selected Approach (from changes log §Additional or Deviating Changes).
- Step 1.3 runs only close_weeks at the window end, and Step 1.4 verifies the other sessions so that only the rescue row is owed — Rationale: to isolate the asserted case (changes log).
- Step 5.2 adds a Round 3 lead-in paragraph before items 20 and 21 — Rationale: consistency with the section.
- The DB tests per phase ran on a private Postgres on 127.0.0.1:4791 — Rationale: another writer collided on 4711. The final full check used the default.

## Outstanding (not findings)

- AGENTS.md line 94 and DECISIONS items 20 and 21 are to be read against the code — from changes log §Manual verification (pending human).
- The staged set is to be compared with round 2's set plus this round's files — from changes log §Manual verification (pending human). The reviewer's check: `git diff --cached --stat 40c4f6c -- apps infra` is empty.
- DECISIONS items 20 and 21 are proposals taken unattended (`max(week end, window)`, building from the window end to the close, a replay lock with no timeout) — David confirms or gives the rule.

## Validation Re-run (if performed)

- `uv run pytest -q tests/app/test_stats_projection.py tests/app/test_stats_service.py tests/app/test_stats_mapper.py` (services/api) — pass, all dots, no failure
- `uv run ruff check .` — pass
- `uv run mypy` — pass, 199 source files
- `node scripts/check.mjs --full` — not re-run here; the changes log records run 2 as exit 0, all 20 steps ok, pytest 1835 passed
- Negative controls (F-M4; F-m3 a and b; round 2's a, b, c, F-M1/F-M2, F-M3, F-m1) — not re-run here; the changes log records each red, restored with git checkout and confirmed with an empty git diff --stat

## Follow-Up Work

### Deferred from scope (planned)

- A replay entrypoint and runbook — Source: plan §Out of Scope, DECISIONS slice item 7
- RT7 and RT18 of round 2 (a recap row for a member who left; an incremental fold in the hook) — Source: plan §Out of Scope

### Discovered during review (new)

- Drop or release the per-pact and per-user locks in the replay, since the exclusive replay lock makes them redundant (RT4) — Reason: lock-table slots at scale, Severity: Minor
- Use the two-argument advisory lock form to give the replay key its own namespace (RT6, RT18) — Reason: hashtext collisions, Severity: Minor
- Decide whether a creditor who left the pact may still settle their entry (RT7) — Reason: the intent is not stated, Severity: Minor
- F-m1, F-m2 and F-m3 above — Reason: wording and one test, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
