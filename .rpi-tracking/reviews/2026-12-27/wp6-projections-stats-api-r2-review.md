<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r2 | agent: review:wp6-projections-stats-api-r2 -->
# Review: wp6-projections-stats-api-r2 (round 2: revision 0008, conflict markers, rescue in projections, stats and recap)

**Related plan:** .rpi-tracking/plans/2026-12-27/wp6-projections-stats-api-r2-plan.md
**Changes log:** .rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r2-changes.md
**Research:** .rpi-tracking/research/2026-12-27/wp6-projections-stats-api-r2-research.md
**Reviewed at commit:** 40c4f6c9d6f2a44547f1c0fa1fceffe6b0e02f84 (HEAD of run/wp6-projections-stats-api-r2, the slice and its rework staged on top; the research records the same commit, so no citation drift)
**Review date:** 2026-12-27
**Repository:** C:/dev/cotraining, worktree C:/dev/af-wt/wp6-projections-stats-api-r2; rules from its CLAUDE.md, AGENTS.md and services/api/AGENTS.md
**Review round:** 2 (the re-review after the rework round, changes log section Rework 2)

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 1

The rework fixed all six of round 1's findings, F-M1 to F-M3 and F-m1 to F-m2, and the lead checked each one against the code (see Re-review 2). One new defect is left, and it sits in the same streak_state code as F-M1. When a rescue of a Sunday miss is claimed after the week ends, the week stops counting as live. From the claim until the close, the pact reads building where AC-6.7 asks for at_risk. A verified rescue in that period reads building instead of rescued. A lead probe on the fakes confirmed both. One minor finding is also open: the replay does not say that writers must be stopped while it runs.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below. Round 1's findings are listed with their round 2 status. The open work list is F-M4 and F-m3.

### Critical

None.

### Major

- **F-M4 (RT16, RT27), open:** a locked week that is past its end stops being live once its Sunday miss has a rescue row, so a claimed rescue in flight reads building, not at_risk, and a verified rescue before the close reads building, not rescued — services/api/cotraining/app/stats/service.py:168-178 — Confidence: 90/100
  - Why: check 2, check 4 and team input (zero-context). _owed skips a week when is_past(now, week_end) holds and open_deadlines is empty (service.py:170). The deadlines come from week_rescue_counts, which leaves out every miss that has a rescue row (app/checkin/rescue.py:152-156). So the moment the partner claims a Sunday miss's rescue after the week end, the week drops out. The close is still waiting for it, because the rescue row is not terminal (app/checkin/tick.py:394-395). Even if the week were not skipped, the rescue row's owed deadline is the week end (service.py:172-176). That instant has already passed, so _at_risk (domain/streak.py:71-73) can never fire for it. AC-6.7 asks for at_risk while "a session or rescue is still owed and the week or the rescue window ends within streak_risk_hours". Lead probe, on the fakes with the slice's own helpers: a Sunday miss at the week end reads at_risk at week end plus 1 h. After B's claim at plus 9 h it reads building. After A approves the rescue, with the week still locked and not yet closed, it reads building again, not rescued. The changes log admits that "a rescue row claimed after Sunday never reads at_risk" (Additional or Deviating Changes). The spec is the source of truth, though, and the rest of the slice's own rule is not consistent with that: an unclaimed window reads at_risk, but claiming it makes the state less urgent while the outcome is still open. No test claims a rescue after the week end and then reads the state before the close: rescued_week (tests/app/stats_support.py:173-199) closes as soon as the rescue is verified.
  - Recommended action: /rpi-implement. Keep a locked week live while it is past its end but not yet closed and a rescue row of it is still owed or verified. The simplest rule: a locked week stays live until it closes. Give a rescue row's owed deadline as the original's rescue window end (missed_at plus rescue_window_hours) when that is later than the week end, or state the rule chosen in the slice's DECISIONS section (items 15 and 17). Add the scenario as a test: claim after the week end, read at_risk, verify, read rescued before the close. Add a negative control that fails on the current _owed.
- **F-M1 (RT1, RT2), fixed in round 2:** streak_state read the next week as the current week once that week had locked — services/api/cotraining/app/stats/service.py:146-179 — Confidence: 92/100
  - Round 2: _owed now walks every live week oldest first, merges their owed deadlines and reads rescue_used across them (service.py:164-178). The lead re-ran test_at_risk_in_the_last_hours_after_the_next_week_locked and test_open_rescue_window_past_the_week_end_is_at_risk_after_the_next_lock, and both passed. The changes log records them failing on the pre-rework file.
- **F-M2 (RT3), fixed in round 2:** the at_risk and open rescue window tests never locked the following week — services/api/tests/app/test_stats_projection.py:434-478 — Confidence: 90/100
  - Round 2: three tests call lock_next before they read the state. All three pass, and the recorded negative control fails exactly these three.
- **F-M3 (RT4), fixed in round 2:** the 0008 downgrade dropped the settle marks with no guard — services/api/alembic/versions/0008_game_projections.py:172-217 — Confidence: 85/100
  - Round 2: _REFUSE_WITH_SETTLED runs first in downgrade (0008_game_projections.py:217). It refuses while an entry is settled or carries an amount. DECISIONS item 18 writes the recovery path. test_the_downgrade_refuses_while_an_entry_is_settled is recorded failing with the guard removed. The lead did not re-run tests/db (no Postgres in this stage).

### Minor

- **F-m3 (RT23, RT19), open:** the replay does not say that live writers must be stopped, and nothing enforces it — services/api/cotraining/app/stats/replay.py:35-59 and services/api/cotraining/adapters/db/stats.py:373 — Confidence: 82/100. The caller reads the events first (read_events_for_replay). Then replay_projections clears the three tables (replay.py:40) and rebuilds them, and takes the pact locks only at the rebuild (replay.py:55). If a command commits a fact between the read and the clear, the clear deletes that fact and nothing rebuilds it. Locks taken across many pacts and users can also deadlock against a live command. The replay is an owner-run operation with no entrypoint (DECISIONS item 7), so this matters only when someone runs it beside live traffic. Write in the replay docstring and services/api/AGENTS.md that writers must be stopped, or take one lock that serialises the replay against the projection hook.
- **F-m1 (RT5), fixed in round 2:** ct_jobs kept table-wide SELECT and INSERT on forfeit_entries — services/api/alembic/versions/0008_game_projections.py:135-139, services/api/cotraining/adapters/db/grants.py:319-321 — Confidence: 80/100. Round 2 scopes both to the seven 0006 columns. The downgrade restores the table-wide grant (0008_game_projections.py:155), and DECISIONS item 19 records it.
- **F-m2 (RT6), fixed in round 2:** the replay page comment claimed it bounded memory — services/api/cotraining/adapters/db/stats.py:143-145 — Confidence: 90/100. The comment and the docstring (stats.py:374-375) now say it bounds one query's result.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); the fidelity member ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Round 2. RT1 to RT15 are round 1's rows, kept byte for byte with only their status changed. RT16 to RT27 are this round's. No member raised a BLOCK. The fidelity member's aligned verdict holds for the five numbered items of the task. F-M4 is a defect inside item (3)'s streak_state that the fidelity check did not exercise. The test lens ran again with team.lensFiles an empty list, read team.files instead, and found nothing new. The lead accepts that scope.

The lead fact-checked each second-opinion claim. Second opinion A's claims hold: one linear chain 0006, 0007, 0008 (alembic heads gives 0008), no conflict markers (git grep is empty), the projection hook on the one append path, and rescue handled as main's close handles it (mapper.py:110-118). The live rescue_count claim is RT22. Second opinion B's claims are checked as follows. RT24 holds. RT25 is dismissed: rescue_count is a pact total, and the only fold that reads it tests it against zero (domain/xp.py:149), so pact total versus per member makes no difference. RT26 is dismissed: the original's miss keeps its fact (mapper.py:118-119, which skips only a rescue row's miss), so a failed rescue costs the missed member as before, and the rescue row counts for nobody (W3 item 5). RT23 holds, together with the zero-context RT19: replay.py:40 clears before replay.py:55 locks. The zero-context RT18 cited projector.py:242, which is past the end of the file (147 lines). The refold it describes is at projector.py:94-130, so the row cites projector.py:98.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:155 | The current week is the newest locked week not yet ended, so after the Sunday 20:00 lock of next week streak_state reads next week and misses at_risk in the last hours
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:161 | A rescue window running past the week end is never seen once next week has locked, so its open deadline and rescue_used_this_week come from the wrong week
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/tests/app/test_stats_projection.py:273 | The at_risk and open rescue window tests lock only the current week, never the following one, so the production order is untested and RT1 passes
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/alembic/versions/0008_game_projections.py:190 | The 0008 downgrade drops settled_at and settled_by even when entries are settled; replay never rebuilds them and no guard or written recovery path exists
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/grants.py:318 | ct_jobs keeps table-level SELECT and INSERT on forfeit_entries and so reaches the new currency and amount_minor columns; E6-4 is enforced for ct_api only
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/stats.py:143 | The replay page comment says it bounds memory, but read_events_for_replay collects every event into one list before it returns
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:263 | The week recap lists only current members, so a member who left gets no row in a past week while their forfeit entries for that week are still listed
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/projector.py:89 | pact_completed reads the pact through uow.pacts.get_pact; a future tick-driven completion as ct_jobs may hit column grants and roll its step back
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/stats/mapper.py:130 | A week_closed event without week_id maps to no fact; safe for the close, which always sets it, but a hand-built or legacy event is dropped silently
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r2-changes.md:187 | Negative control c left the streak rescued test green, against plan step 6.2 c; the log documents it and five other rescue tests did fail
- RT11 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_stats_projection.py:317 | No negative control reaches the rescued streak state through the fact feed, since it reads planning rows; control c leaves this test green
- RT12 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_stats_events.py:254 | The serialise test leans on a fixed one second sleep to show the second unit waits; the row count is the real proof and no lock-removal control was recorded
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/projector.py:86 | The week-closed fact counts the planned sessions now rescued, matching week_rescue_counts and the close; replay reads the same rows, so live and replay agree
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/mapper.py:118 | A rescue row miss maps to no fact while the original miss keeps its fact; one mapper serves the live hook and replay, so the round trip is consistent
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/service.py:260 | The recap takes verified, missed and rescued from live rows and XP and reliability from the projection; both rest on the same terminal statuses
- RT16 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:170 | A week past its end is skipped once its Sunday miss has a rescue row, so a rescue claimed after the week end reads building, not at_risk, while the close still waits for it
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/service.py:173 | An owed rescue row is given the week end as its deadline, not its rescue window end, so for a rescue running past the week end the deadline read is earlier than the real one
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/stats/projector.py:98 | necessity: every mapped event refolds all the facts of the pact and of each named user under advisory locks in the command transaction; the cost grows with history
- RT19 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/stats.py:373 | The replay reads the events, then clears and rebuilds; a fact committed by a live command in between is deleted and not rebuilt, and the adapter does not say writers must stop
- RT20 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/stats/projector.py:85 | The week_closed rescue_count is read live from current session statuses; correct only while a closed week keeps its statuses, as the mapper docstring assumes
- RT21 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r2-changes.md:92 | The pass results and negative-control outputs are the implementer's own record; the fidelity member did not re-run them
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/stats/projector.py:87 | The week_closed fact reads the rescued count live from planned session statuses; if a later slice lets a status change after close, replay drifts from live
- RT23 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/replay.py:56 | Replay clears the tables before it takes any pact lock and locks only at the rebuild; a concern only when it runs beside live commands, which nothing forbids in writing
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/projector.py:77 | The week_closed rescue_count is read when the hook runs and again on replay; the two agree only while a closed week keeps its statuses, which the close guarantees today
- RT25 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/mapper.py:112 | The mapper sums rescued sessions over the pact while the close keeps them per member; consistent only if the fact field is a pact total
- RT26 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/stats/mapper.py:98 | necessity: a rescue row miss maps to no fact, which may let a failed rescue go uncounted unless the original miss already covers it
- RT27 | REQUEST_CHANGES | confirmed | - | af-reviewer | lead | services/api/cotraining/app/stats/service.py:178 | A Sunday rescue verified after the week end reads building, not rescued, until the close runs, because the week is skipped before rescue_used is read

## Re-review 2

### Re-review 2 status

⚠️ Needs Rework

The rework fixed F-M1, F-M2, F-M3, F-m1 and F-m2 (RT1 to RT6 fixed), and the lead checked each against its line. One new major and one new minor are open, F-M4 and F-m3. F-M4 is in the code that F-M1's fix rewrote. That fix keeps a week live while an unclaimed rescue window is open. It does not keep the week live while a claimed rescue is in flight, or once a rescue is verified and the close has not yet run. Nothing else in round 2 regressed. The lead re-ran 65 fake-backed tests and they passed. Alembic has one head, and no conflict markers remain.

## Failure analysis

Round 1 cause: streak_state took the newest locked week that had not ended as the only current week (RT1, RT2), and the tests never locked the next week (RT3). Separately, the 0008 downgrade could lose settle marks (RT4).

Round 2 cause: the live-week rule now covers an open, unclaimed rescue window. It does not cover a claimed rescue, because week_rescue_counts gives only the deadlines of misses with no rescue row, and the rescue row's own owed deadline is the week end that has already passed (RT16, RT27).

Same cause, or a different one? The same root, not the same defect. Both rounds come from deriving which week is current in _owed without following the close's own wait rule. The close waits while any session or rescue row is not terminal, and while an unclaimed window is open (app/checkin/tick.py:394-395 and the rescue deadlines). _owed mirrors only the second half. A fix that keeps a locked week live until it closes (or until all its rows are terminal and no window is open) closes the gap, and a test that claims after the week end proves it. The replay finding (F-m3) is new and independent.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. Recorded here, not filed as findings. Anything under 50 is left out.

- The replay rebuilds facts from current rows (rescue_of, statuses) rather than from the event payloads — services/api/cotraining/app/stats/projector.py:69-91 — Confidence: 60/100 — safe while closed weeks and terminal rescue rows never change (research Assumption 1). A later erasure or correction that rewrites a row would make the replay disagree with live. Three members raised the same point this round (RT20, RT22, RT24).
- RT8's ct_jobs failure is speculative — Confidence: 55/100 — nothing in the tick emits pact_completed today (round 1 decision: mapped, not wired).
- The full refold on every mapped event (RT18) — Confidence: 60/100 — fine at today's volume. A bound or an incremental fold is a later option, not a defect of this slice.

## Documented Deviations (not findings)

- tests/db/test_stats_events.py _week moves past the rescue window before it closes, and _closed carries week_id — Rationale: the close now waits for the rescue window (changes log, Additional or Deviating Changes).
- A week_id that names no week row gives rescue_count 0, not None — Rationale: PlanningStore has no cheap week-by-id read in the projector's unit.
- The owed rescue deadline is the window itself, not the earlier of the week end and the window — Rationale: the window can run past the week end. F-M4 extends the same reasoning to a claimed rescue row, whose deadline the log leaves at the week end.
- Negative control (c) left test_streak_reads_rescued_after_a_verified_rescue green — Rationale: rescue_used_this_week reads planning rows (plan step 3.2); five feed-level tests failed.
- MemberRecapView.rescued is required on the app dataclass and optional only in the HTTP model — Rationale: only the contract has fixture literals.
- Rework: rescue_used_this_week reads any live week, not only the earliest (DECISIONS item 17) — Rationale: a rescue in the next week's first hours should read rescued at once.
- Rework: the F-M1 to F-M3 negative controls were restored from scratchpad copies, not with git checkout -- — Rationale: the fixed files were unstaged at the time, so git checkout -- would have restored the pre-rework version. The lead confirmed the tree has no unstaged change (git status shows only staged entries and this stage's two untracked files).

## Outstanding (not findings)

- Manual (pending human): the recorded negative-control outputs are real and the tree was restored. The lead checked that the worktree has no unstaged change.
- Manual (pending human): no edit under apps/ or infra/. The lead confirmed it in the staged file list. An origin remote (github DavidGronborg/cotraining) exists although the repo's CLAUDE.md says there is none. Nothing was pushed. Pushing stays David's (A10).
- Manual (pending human): the DECISIONS edit stays inside the slice's own section. The lead read the diff: items 1 to 19 and the round 2 paragraph, all under the slice's heading.
- node scripts/check.mjs --full is recorded passing (exit 0, all 20 steps ok) with the rework staged, on its first run. The lead did not re-run it.

## Validation Re-run (if performed)

- uv run pytest tests/app/test_stats_projection.py tests/app/test_stats_service.py tests/app/test_stats_mapper.py tests/http/test_stats_routes.py tests/test_openapi.py tests/test_alembic_revisions.py (services/api, fakes, no database) — pass (65 passed)
- uv run alembic heads (services/api) — pass (0008 (head))
- git grep -nE for conflict markers in services, docs and packages — pass (no output)
- Lead probe for F-M4, a throwaway test outside the worktree (scratchpad, never in the tree). It uses the slice's helpers locked_week_days, verify_all_but, beat, rescue and verify_rescue, plus _state, which compares both members with the replay. Result: at_risk at week end plus 1 h; building after the claim at plus 9 h; building after the verified rescue with the week still locked. It confirms both halves of F-M4.
- node scripts/check.mjs --full and tests/db — not re-run by the lead: they need a localhost Postgres. F-M4 and F-m3 come from the code and the probe, not from a failing run of the chain.

## Follow-Up Work

### Deferred from scope (planned)

- Money and the amount columns, snaps, the recap card (AC-6.5), the hosted replay, and wiring pact completion into the tick — Source: plan Out of Scope.

### Discovered during review (new)

- A recap of a past week for a member who has since left (RT7) — Reason: the row is missing while the member's forfeit entries are listed, Severity: note.
- An incremental or bounded fold in the projection hook (RT18) — Reason: the cost grows with history, Severity: note.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp6-projections-stats-api-r2` (it reads this review log as its work list).
