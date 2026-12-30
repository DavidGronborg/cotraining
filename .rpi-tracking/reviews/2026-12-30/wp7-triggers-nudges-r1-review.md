<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-triggers-nudges-r1 | agent: review:wp7-triggers-nudges-r1 -->
# Review: wp7-triggers-nudges-r1 (integration and rework round 1 of wp7-triggers-nudges)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp7-triggers-nudges-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp7-triggers-nudges-r1-research.md`
**Reviewed at commit:** 5ce5a26dc94384ed052992ccd30e3bb71207c0ad (the slice staged on top, nothing committed), review round 2
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

Round 2 reviewed the tree after rework 2. Every finding round 1 filed is fixed, and the lead checked each fix against the code. F-C1: `node scripts/check.mjs` exited 0 with the slice staged (all 18 steps). Its DB tests ran on a private loopback Postgres through the supported `COTRAINING_TEST_DB_PORT` knob, because concurrent runs kept breaking the shared compose one. The lead accepts that as the task's verification, and RT30 asks for one quiet-window rerun on the shared database before landing. F-M1: `NotifyTick._attempt` now isolates each candidate as `CheckInTick._attempt` does, and a negative control shows the test failing without the isolation. F-m1 to F-m6 are fixed too. Four Minor findings are new, and none blocks the merge.

Repo rules came from the cotraining worktree's `CLAUDE.md` and `services/api/AGENTS.md`. The skill texts, the rpi-conventions section and `SKILLS.lock.json` were read in the platform checkout. rpi-conventions header: `v1.1.13 | 67c025802547` in both the project copy and the preloaded copy, the same as the lock. rpi-review header: `v1.0.8 | 1e94c1dec59a`, the same as the lock.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below. Round 1's findings (F-C1, F-M1, F-m1 to F-m6) are fixed: see `## Re-review 2`.

### Critical

- None.

### Major

- None.

### Minor

- **F-m7 (RT23): the reduced final-week copy depends on the pact's status when the reminder runs, not on the week being the pact's last** — `services/api/cotraining/app/notify/tick.py:515` — Confidence: 80/100. Suppose completion has not moved the pact to `completed` by the Monday morning, because `complete_ended` refused or its candidate raised and was isolated. The last week's reminder then rotates through every variant, and the third says a new week starts. It is rare, and the copy is all that goes wrong.
- **F-m8 (RT25): the F-M1 test faults before any write, so it proves that the next candidate still runs but not the rollback** — `services/api/tests/app/test_notify_tick.py:568` — Confidence: 85/100. `count_kind` raises before `enqueue_push` (`app/notify/tick.py:177`). A fault after the outbox insert would prove that the half-written command rolls back.
- **F-m9 (RT26): the DB test of the recently-closed read has no paused pact and no close exactly at `since`** — `services/api/tests/db/test_planning_store.py:188` — Confidence: 85/100. The SQL status list leaves out `paused`, and the bound is inclusive (`>=`). Neither edge is pinned in SQL.
- **F-m10 (RT30): the green check used a private Postgres, so one shared-compose run in a quiet window is still owed before landing** — `services/api/tests/db/test_nudge_migration.py:70` — Confidence: 80/100. The evidence is valid: the same image and the supported port knob (`tests/db/support.py:31`). The task's environment is the compose service, though, and every run there failed on concurrent runs.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), so the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). team.lensFiles was empty, so the test lens member reviewed the test files in team.files and said so.
Findings log: written

Round 2: the rows RT1 to RT22 are round 1's, unchanged except for their status. RT1 to RT9 are now `fixed`, each verified in `## Re-review 2`. RT23 onward are this round's. No member raised a BLOCK. The lead fact-checked each second-opinion claim against the code. RT35 is dismissed. It argues for keeping the one-week margin, an option the round already settled: RT9's negative control shows a zero margin fails. Its citation `app/notify/tick.py:78` lands on the comment, and the constant itself is at `:81`. The zero-context NOTE cited `adapters/db/planning.py:242`, which is `_RESCHEDULE_COLUMNS`. Its claim is about `_RECENTLY_CLOSED`, so the row cites `:46`.

- RT1 | BLOCK | fixed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md:74 | The task verification is unmet: check.mjs failed in all 8 runs on tests/db and again in the lead rerun, each time with shared-Postgres concurrency errors; no green full check exists
- RT2 | REQUEST_CHANGES | fixed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md:1 | The required check.mjs exit 0 is unproven; rerun it in a quiet window before landing (same cause as RT1)
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:126 | NotifyTick isolates no candidate: an unexpected exception aborts the step, and the same row first each beat stops later reminders of that trigger; main isolates every other tick step
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/jobs/tick.py:141 | The reminders failure line does not name the failed step and drops the counts of the steps that succeeded in that beat
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/planning.py:46 | The recently-closed query repeats the pact column list instead of building it from the shared constant, so it can drift from what the row mapper expects
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/http/nudges.py:82 | The nudge route documents its 409 codes without not_a_partner, which the service raises; the text reaches the generated OpenAPI contract
- RT7 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/domain/push_copy.py:352 | The week_closed copy rotates by count, so a completed pact can get the variant saying a new week starts, untrue for its final week
- RT8 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/app/test_notify_tick.py:424 | The RT1 test sets the pact status to completed by hand; no test runs the real wp5 completion step and then week_closed
- RT9 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/app/test_notify_tick.py:464 | The scan margin is unpinned: a margin of zero still passes every test, yet would drop a Sunday-end close from the scan an hour into its window
- RT10 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/notify/tick.py:63 | necessity: a bound by the late hours alone would suffice; dismissed, the window opens on the Monday morning after the close, so that bound loses a Sunday-end close early
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/notify/tick.py:451 | The scan margin is one week, not the planned two days, because of the literal scan; documented as a deviation
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/db/test_nudge_migration.py:1 | The downgrade test checks the 0012 column-level UPDATE grant with a column privilege check, which is correct; documented as a deviation
- RT13 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/service.py:150 | A held partner-sent push would still be delivered after a block once a sender exists; nothing is sent today, for wp7-push-client
- RT14 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:223 | Each session trigger scans every open session per beat with N+1 reads; fine at closed-beta scale, bound it before the beta widens
- RT15 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:470 | A pact paused between a week close and its Monday morning gets no week_closed for that week; likely intended, not stated beside the RT1 rationale
- RT16 | NOTE | confirmed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md:84 | Mobile jest failed once out of 1489 and passed on three reruns; the failing test was not captured
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/planning.py:46 | The RT1 fix holds: the candidate query and the remind guard take active and completed pacts, and ended pacts stay excluded
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/jobs/tick.py:218 | The beat runs completion before the reminders, so a pact completed this beat is still read by week_closed; a test pins the order
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/grants.py:228 | ct_jobs already reads the pacts and pact_weeks columns the new scan reads, so no grant changes and grants stay consistent with 0012
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/app/test_notify_tick.py:438 | The member could not run the tests with the system python; the lead ran the slice tests with the project venv and they pass
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/notify/tick.py:70 | The final-week reminder of a completed pact reuses the week_closed trigger and recap action; consistent with the named pact_completed follow-up
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/db/test_planning_store.py:1 | No test goes through SQL from pact completion to the week_closed enqueue; the fake and SQL filters are proven separately
- RT23 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/notify/tick.py:515 | The reduced final-week copy is chosen only when the pact already reads completed, so a final week whose completion was refused or isolated gets the full rotation, which can say a new week starts
- RT24 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/planning.py:46 | The recently-closed read still checks every active or completed pact once per beat through a correlated EXISTS; DECISIONS item 17 says the read stays proportional to recent closes; fine at closed-beta scale
- RT25 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/app/test_notify_tick.py:568 | The F-M1 test faults in count_kind before any outbox write, so it proves the next candidate runs but not that a half-written command rolls back
- RT26 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_planning_store.py:188 | The DB test of the recently-closed read covers active, completed, old, ended and open, but not a paused pact nor a close exactly at the inclusive bound
- RT27 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/support.py:31 | The green check ran its DB tests on a private loopback Postgres on port 4791 through the supported port knob, not the compose service
- RT28 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_tick.py:893 | The completion-before-reminders order test pins check-in, completion, reminders and retention; erasure and drain are pinned only by the other order test
- RT29 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp7-triggers-nudges-r1-changes.md:110 | The green check.mjs run used a private loopback Postgres, not the shared compose one; the member did not rerun it
- RT30 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/test_nudge_migration.py:70 | Every shared-Postgres run failed on concurrent runs; rerun check.mjs once on the compose database in a quiet window before landing
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/planning.py:386 | The new read runs as ct_jobs over pacts and pact_weeks columns that the 0006 and 0012 grants already cover, so no grant changes
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/analytics.py:39 | The closed analytics catalogue names no reminder, nudge or call-out event, and the slice emits none
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/jobs/tick.py:221 | The beat runs completion before the reminders, so a pact completed this beat reaches week_closed in the same beat; a test pins the order
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/notify/tick.py:472 | Scan and re-check agree: the port, the SQL adapter and the guard all take active or completed pacts
- RT35 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/notify/tick.py:78 | necessity: the one-week margin widens the scan beyond the catch-up bound; dismissed, the margin is needed and pinned by a test with a negative control
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0013_partner_nudges.py:39 | down_revision is 0012 and HEAD_REVISION is 0013; the 0014 and 0015 sibling rounds are untouched

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: listed for the record, not filed as findings. Anything under 50 is left out.

- The wording of DECISIONS item 17 overstates how the read scales — `services/api/cotraining/adapters/db/planning.py:46` — Confidence: 60/100. The rows returned grow with recent closes. The EXISTS probe still runs once for each active or completed pact, but it uses the `(pact_id, week_start)` index prefix, so it stays cheap.
- A paused pact gets no `week_closed` for a week that closed before the pause — `services/api/cotraining/app/notify/tick.py:470` — Confidence: 60/100. Carried from round 1, probably intended.
- A held nudge or call-out is delivered after a block that ends the pact — `services/api/cotraining/app/notify/service.py:150` — Confidence: 60/100. Carried from round 1. Nothing is sent today (D6).
- The session triggers scan every open session per beat with N+1 reads — `services/api/cotraining/app/notify/tick.py:223` — Confidence: 55/100. Carried from round 1.

## Documented Deviations (not findings)

- `_CLOSE_MARGIN` is one week, not the plan's two days — Rationale: `tools.scan` LIT001 refuses the literal outside settings, and reusing `_WEEK` needs no new settings key; the window still decides each send (changes log, Additional or Deviating Changes).
- `test_nudge_migration.py` checks 0012's grant with `has_column_privilege` — Rationale: 0012 grants a column-level UPDATE.
- The DB test locks each week before closing it — Rationale: `ck_pact_weeks_locked` (revision 0005).
- `npm ci` before regenerating the contracts — Rationale: the worktree had no `node_modules`; no dependency or lockfile changed.
- Rework 2: the green `check.mjs` ran its DB tests on a private loopback Postgres — Rationale: the shared compose Postgres failed on concurrent runs again; the private one used the compose image, held synthetic data only, and was removed afterwards.
- Rework 2, F-m6: the margin test uses a world whose quiet hours are 03:00 to 04:00 — Rationale: under the default quiet hours, the reviewer's suggested instant falls inside them, and the hold would hide the margin.
- Rework 2, F-m4: the variants are picked in the tick (`_FINAL_WEEK_VARIANTS`), not in main's copy catalogue — Rationale: main's `domain/push_copy.py` stays unchanged, and a test fails if the catalogue's wording moves.

## Outstanding (not findings)

- Manual: each AGENTS.md and DECISIONS paragraph keeps both slices' facts once — pending human verification.
- Manual: no sender, device token or provider call added — pending human verification. The lead checked again that the staged diff from 5ce5a26 lists nothing under `apps/`, `infra/` or `scripts/spikes/` and no lockfile.
- Landing: one `node scripts/check.mjs` run on the shared compose Postgres in a quiet window (RT30).
- Landing: 0014 (`wp4b-pair-chat-api-r1`) and 0015 (`wp4-session-start-draw-r1`) also sit on 0012. Whichever lands after this slice re-points onto 0013.

## Validation Re-run (if performed)

Round 2, by the lead:

- `git grep -n` for line-start conflict markers outside `.rpi-tracking/` — none.
- `0013_partner_nudges.py` — `down_revision = "0012"` (`:39`); `tests/db/support.py:41` — `HEAD_REVISION = "0013"`.
- `uv run --frozen pytest -q tests/app/test_notify_tick.py tests/test_tick.py tests/test_settings.py tests/app/test_notify_policy_table.py tests/app/test_nudges.py` — pass, no failure.
- `uv run --frozen ruff check .` — all checks passed. `uv run --frozen python -m tools.scan` — clean.
- `npm run check -w @cotraining/contracts` — "committed client is current and type-checks".
- `node scripts/check.mjs` — not rerun by the lead. Round 1's rerun failed on the shared database's concurrency. The implementer's rework run 2 exited 0, and the changes log records it (`:110`). That run is accepted, and RT30 covers the compose environment.

## Re-review 2

Each fix from round 1, checked against the code:

- F-C1 (RT1, RT2) fixed: the changes log `:110` records "check: all 18 steps ok", pytest 2381 passed with the DB tests run and none skipped, and Step 5.3 is `[x]` (`:147`). The port knob is the project's own (`tests/db/support.py:31`).
- F-M1 (RT3) fixed: `NotifyTick._attempt` (`app/notify/tick.py:139-152`) catches `Exception` after the no-op classes and appends the class name. `take_failures()` drains the list (`:131-135`). `run_command` rolls the candidate's unit of work back. `test_a_candidate_that_raises_does_not_stop_the_next_one` (`tests/app/test_notify_tick.py:568`) has a negative control in the changes log (`:103`).
- F-m1 (RT4) fixed: `_notify` (`jobs/tick.py:134-149`) names the failed step, still logs the counts of the steps that ran, appends `failures=` and drains on every path.
- F-m2 (RT5) fixed: `_RECENTLY_CLOSED` builds its SELECT from `_PACT_COLUMNS` (`adapters/db/planning.py:46-50`).
- F-m3 (RT6) fixed: the nudge route's 409 text names `not_a_partner` (`http/nudges.py:82`), and the regenerated contracts are current.
- F-m4 (RT7) fixed: a completed pact's reminder rotates through `_FINAL_WEEK_VARIANTS = (0, 1)` only (`app/notify/tick.py:86`, `:515-517`), and a test checks that those variants' text does not say a new week starts. RT23 notes the edge that remains.
- F-m5 (RT8) fixed: a fake-world test runs the real `close_weeks` and `complete_ended`, then `week_closed`, with a negative control (changes log `:105`).
- F-m6 (RT9) fixed: a test pins the margin late in the window, and it fails with the margin at zero (changes log `:102`).

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- A `pact_completed` push message — Source: research Alternative C.
- Analytics names for push events — Source: research Potential Next Research; the catalogue is closed.
- A terminal path for a week whose lock is refused — Source: plan Out of Scope (wp5 follow-up).

### Discovered during review (new)

- Key the final-week copy on the week being the pact's last, not on the status at send time — Reason: RT23, Severity: minor.
- A rollback-proving fault after the outbox insert, plus the paused and inclusive-bound DB cases — Reason: RT25 and RT26, Severity: minor.
- The drain re-checks pact or block status for partner-sent kinds before `wp7-push-client` wires a sender — Reason: the lower-confidence note on `app/notify/service.py:150`, Severity: note.
- A bounded session scan before the beta widens — Reason: the lower-confidence note on `app/notify/tick.py:223`, Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
