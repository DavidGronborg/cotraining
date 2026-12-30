<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: research:wp5-miss-rescue-weekclose -->
# Research: wp5-miss-rescue-weekclose (E5-4 to E5-6, AC-5.5 to AC-5.8)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp5-miss-rescue-weekclose
**Repo:** cotraining (worktree C:/dev/af-wt/wp5-miss-rescue-weekclose, external repository C:/dev/cotraining)
**Date:** 2026-12-30

CoTraining BUILD wave W12a, pulled forward before the WP4 gate by cotraining-D10 (`delivery/cotraining/decisions/2026-12-30-1.md` in the platform repo). The task: first establish which of E5-4 to E5-6 and AC-5.5 to AC-5.8 the manual loop already delivers (`wp5-manual-checkin-api`, `wp5-rescue-api`, the tick), then build only what is missing. All `file:line` citations below are in `services/api/` of the worktree at the commit above unless a path says otherwise. The repository has a CLAUDE.md; its commands apply (`node scripts/check.mjs`). No Agent tool was available, so I ran the lenses in my own context; no `subagents/` notes were written.

## Scope and Success Criteria

- Scope in: a delivered-versus-missing matrix for E5-4 to E5-6 and AC-5.5 to AC-5.8; the missing parts that are buildable on the manual loop without media, push or a product decision; the slice's own DECISIONS section.
- Scope out: snap-related misses (missed snap windows, `missed_count`, AC-5.2 and the AC-5.7 `missed_count + snap_count` property: media follow-up); push sending (D6); `week_closed` and `rescue_expiring` notifications (see Evidence, wp7-triggers-nudges runs in parallel); apps/, scripts/spikes/, infra/.
- Assumptions:
  - The spec the task points at is the platform's `delivery/cotraining/SPEC.md` (AC-5.5 to AC-5.8 at lines 180-183) and `define/BACKLOG.md` (E5-4 to E5-6 at lines 86-91); both read from `C:/dev/AgentFabrikken/AgentFabrikken`.
  - Nobody can be asked: where a product rule is missing, the plan builds nothing and records an open decision.
  - I did not run the DB test suites (they share one compose Postgres with the parallel slices); the claims about tests rest on reading them.
- Success criteria for this research:
  - The planner can start without re-investigating what is delivered: the matrix below is the answer.
  - The selected approach names every file class the plan must list, including migration 0012 and `tests/db`.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp5-miss-rescue-weekclose --term mark-missed --term rescue_deadline --term week_closed --repo <worktree>` and a second run with `--term expire_pauses --term complete_due --term pact_lifecycle` exited 0 with hits, all dispositioned. Related, not the same change: f75adbd `wp5-manual-checkin-api`, ec209be `wp5-rescue-api-r2`, 562e340 `wp6-projections-stats-api-r3`, fb5aad7 `dom-week-close-streak-verdict`, db12f7c and 6c47a13 `dom-time-rules`, 6d416a4 `wp0-hosted-jobs-db` (these are the manual loop the task tells me to establish first, and they deliver most of the slice: see the matrix). Unrelated: c1e5998, d13173a, 3c2f631, 250e2cf, 39036b6. The terms `expire_pauses` and `complete_due` hit only their definition (7bc22d6 `wp2-pact-api`) and the note "the tick job does not call them yet" (`AGENTS.md:93`); no branch or worktree (`wp6-projections-replay-ledger`, `wp7-triggers-nudges`, `wp4-session-start-draw`) wires them (`git grep` in each, only the definitions). The remainder this research selects is therefore not shipped or in progress.
- Task kind: change - the task adds to and hardens an existing feature (the manual loop); STAGE-INPUT `taskKind` is `change`.
- Premise: CONFIRMED - the premise is that the manual loop delivers most of the slice and something is still missing. Confirmed both ways: delivered (matrix, with citations, e.g. `cotraining/app/checkin/tick.py:267-303` mark-missed, `:373-451` week close, `cotraining/app/checkin/rescue.py:141-158` rescue window wait); missing (the tick calls five check-in steps only, `cotraining/jobs/tick.py:82-88`, and `PactService.expire_pauses`/`complete_due` have no caller: `grep -rn "complete_due\|expire_pauses" cotraining` finds only `app/pact/commands.py:574,581` and the unrelated erasure `complete_due`).

## Research Questions

1. Which of E5-4, E5-5, E5-6, AC-5.5, AC-5.6, AC-5.7, AC-5.8 does the manual loop already deliver, and with which tests?
2. What is missing on the manual loop for miss detection, the rescue window rules and week close run by the tick, with their events and projections?
3. Which missing parts are blocked by media, by a product rule or by a parallel slice, and so are named follow-ups?
4. Does the slice need a migration, and which revision?

## Selected Approach

**Close the two tick gaps on the manual loop that need no product rule: (1) isolate each tick candidate's failure so one bad row cannot stop a check-in step, and (2) wire the pact's completion (`complete_due`) into the tick after the week close, completing a pact only once its last week has closed, with the `ct_jobs` grants that needs as migration 0012. Leave the pause freeze, the pause expiry and every media or notification part as named follow-ups or open decisions.**

**Rationale:** The matrix (Evidence) shows E5-4, E5-5, E5-6, AC-5.5, AC-5.6, AC-5.8 and AC-5.7's four job-side invariants delivered and tested at fake and database level, so rebuilding any of them would be the same change twice. Two defects remain in "week close run by the tick". First, `_attempt` catches only `PlanningConflict` and `PlanningNotFound` (`tick.py:114-121`), so any other exception raised for one candidate (for example the `ValueError` of `week_close.validate_tallies`, `domain/week_close.py:67-85`, or a database error on one row) leaves the step's loop (`tick.py:174-176`, `:235-237`, `:275-277`, `:315-317`, `:369-370`) and every later candidate waits behind it on every beat; `_check_in` only logs the class and goes on to the next step (`jobs/tick.py:89-94`). The erasure tick already isolates a candidate that way (`docs/DECISIONS.md:859`, F-M1), so there is a pattern to mirror. Second, a pact never completes: `complete_due` is not called (W4 decision 9 and handoff 14, `docs/DECISIONS.md:362,367`), so `pact_completed`, which the projection mapper maps (`app/stats/mapper.py:51-56`) for the pact-completed badge fold, can never fire. Wiring it naively would break week close, because `ends_at` is the local midnight after the last week (`app/pact/commands.py:339-345`) and the rescue window lets that week close up to 24 h later, while `close_week` refuses a pact that is not `active` (`tick.py:381-382`): the last week would never close and its forfeit entries and streak would be lost. So completion must wait for the last week's close.

**Pattern reference:** per-candidate isolation: `cotraining/app/erasure/tick.py:92` and `docs/DECISIONS.md:859` (F-M1); tick-step shape and idempotency guard: `cotraining/app/checkin/tick.py:1-38`, `:114-121`; grants as an expand-only revision with a downgrade and a pinned head: `alembic/versions/0006_checkin.py:114-132` and `tests/db/support.py:41`.

**Implementation impact (preview, not a plan; the plan lists every file, tests and tests/db included):**

- `cotraining/app/checkin/tick.py`: `_attempt` isolates an unexpected exception per candidate (count it by exception class, never a message; the step goes on to the next candidate); a new step completes due pacts after the week close, only when none of the pact's weeks is `locked` and none has an open rescue row (the pact's own `Complete` command stays the machine; `app/pact/commands.py:574-590`).
- `cotraining/jobs/tick.py`: the sixth step and its log line (`jobs/tick.py:78-96`); the docstrings of both tick modules.
- `cotraining/composition.py:237-252`: the completion step needs a `PactService` over the same `ct_jobs` engine (or a narrower store method on `CheckInTick`: the plan decides).
- `alembic/versions/0012_*.py` with `down_revision = "0010"`: `ct_jobs` UPDATE on the `pacts` columns `update_pact` writes (`adapters/db/pacts.py:57-59`: `status, starts_on, ends_at, activated_at, pause_requested_by, paused_until, renewed_at`) and SELECT on the `pact_members` columns and `pacts` columns the command reads, nothing else; its downgrade revokes them. `tests/db/support.py` `HEAD_REVISION` becomes `0012`; the migration tests that pin the head use `HEAD_REVISION`.
- Tests: `tests/app/test_checkin_tick.py` and `tests/app/test_rescue_tick.py` (isolation; completion waits for the last week and the rescue window; idempotent twice, AC-X3); `tests/db/test_checkin_events.py` (the tick as `ct_jobs` completes a pact, one event, `pact_completed` projection); a new `tests/db/test_pact_lifecycle_migration.py` or an added case in `tests/db/test_rescue_migration.py` for the grants and the downgrade; `tests/app/test_rescue_properties.py` may add the completion to its beat.
- Docs: `docs/DECISIONS.md` (this slice's own section, "W12a decisions (slice wp5-miss-rescue-weekclose)"), `services/api/AGENTS.md` ("Check-in" and the tick lines, and `AGENTS.md:93` which says the tick does not call `complete_due`).

## Evidence

### Codebase

Delivered by the manual loop (the answer to the task's first question):

| Spec item | Delivered? | Where | Tests |
| --- | --- | --- | --- |
| AC-5.5 a session with no Start by its day end is `missed`, idempotent | Yes | `app/checkin/tick.py:267-303` (`mark_missed`, `MarkMissed` through `decide_now`, reason `day_ended`); day end = next local midnight, `domain/planning_rules.py:203-205`; W7 decision 7 reads "23:59" as that instant (`docs/DECISIONS.md:491`) | `tests/app/test_checkin_tick.py:122` idempotent, `:213` not before the local day end |
| AC-5.5 a `live` session at the day end continues | Yes | `tick.py:267-277` lists `planned` and `due` only; auto-end after `session_max_hours`, `tick.py:166-224` | `test_checkin_tick.py:228` |
| AC-5.5 the partner is notified with a rescue offer | Yes, outbox only | `offer_rescue` after each miss (`tick.py:197,254,294`), trigger `session_missed`, action `rescue` (`app/checkin/commands.py:218`, `docs/DECISIONS.md` W7c decision 4); nothing sent (D6) | `tests/app/test_rescue_tick.py:65,77,92,104` |
| AC-5.6 at most `rescues_per_week` per pact week, each within `rescue_window_hours` | Yes | `app/checkin/rescue.py:63-94` (claim), `domain/week_close.py:57-62`; settings `rescue_window_hours` 24, `rescues_per_week` 1 (`settings.py:59-60`); route `POST /v1/sessions/{session_id}/rescue` | `tests/app/test_rescue_commands.py`, `tests/http/test_rescue_routes.py` |
| AC-5.6 a rescue is a session with its own Start | Yes (manual); moments and snaps: no, media | rescue row = `planned_sessions.rescue_of` (revision 0007), started and ended by hand | `test_rescue_tick.py:119,241` |
| AC-5.6 a rescue after Sunday still counts, week close waits for the window | Yes | `app/checkin/rescue.py:141-158` (deadlines from misses with no rescue row), `tick.py:393-415`, `domain/week_close.py:100-123` | `test_rescue_tick.py:142,170,190,216` |
| AC-5.7 success iff every member's verified plus rescued meets target | Yes | `domain/week_close.py:88-92`, `tick.py:402-420` | `tests/domain/test_week_close_properties.py:193`, `tests/app/test_rescue_properties.py:305` |
| AC-5.7 at most one rescue per week | Yes | `rescue_available`, `uq_planned_sessions_rescue` (0007) | `test_week_close_properties.py:219`, properties invariant 2 |
| AC-5.7 every job step idempotent twice | Yes | refusal guard in each handler (`tick.py:1-10`) | `test_checkin_tick.py:79-157`, `test_rescue_tick.py:265`, `test_week_close_properties.py:316`, `tests/db/test_checkin_events.py:161` |
| AC-5.7 streak +1 on success, 0 on failure | Yes | `tick.py:418-421` via `next_streak`, stored as `pact_weeks.streak_after` | `test_checkin_tick.py:317,339`, properties invariant 4 |
| AC-5.7 `missed_count + snap_count` equals drawn moments | No: camera loop, media | `test_week_close_properties.py:383` holds the pure form only | follow-up |
| AC-5.8 a failed week logs one forfeit entry per member short, with the forfeit text | Yes | `tick.py:423-438` | `test_checkin_tick.py:289`, properties invariant 5 |
| E5-5 "the rescued partner's reliability still drops" | Yes | the original's miss keeps its fact, a rescue row's own miss maps to `None` (`app/stats/mapper.py:109-118`) | `tests/app/test_stats_mapper.py` |
| Events and projections | Yes | one event per command (`session_missed`, `rescue_claimed`, `session_verified` with `rescued_session_id`, `week_closed`); `run_command` projects in the same transaction (`AGENTS.md` "Stats and projections"); week-closed fact carries `rescue_count` (`mapper.py:121-133`) | `tests/app/test_stats_projection.py`, `tests/db/test_stats_events.py` |
| Grants for the tick as `ct_jobs` | Yes for the check-in steps | `alembic/versions/0006_checkin.py:114-118` | `tests/db/test_checkin_events.py:252,319` |

Missing or open on the manual loop:

- `jobs/tick.py:82-88` runs five steps; no step completes a pact or expires a pause. `app/pact/commands.py:574-590` has the commands, `AGENTS.md:93` and `docs/DECISIONS.md:362` say the tick does not call them.
- `ends_at` is `starts_on + length_weeks` weeks at local midnight (`app/pact/commands.py:339-345`); the domain `Complete` only checks `at >= ends_at` (`domain/pact.py:336-344`). `close_week` refuses a non-active pact (`app/checkin/tick.py:381-382`) and the week-close candidates come from `locked_weeks()` (`tick.py:362`). The last week closes at `ends_at` or up to `rescue_window_hours` later (`domain/planning_rules.py:213-223`).
- `_attempt` catches only two exception types (`tick.py:114-121`); the per-candidate loops are plain `for` loops (`tick.py:174-176,235-237,275-277,315-317,369-370`).
- Pause and the streak: AC-2.4 says a pause "freezes the pact with no streak loss" (`SPEC.md:138`). While paused, `mark_missed` and `close_week` skip the pact (`test_checkin_tick.py:238`, `tick.py:381-382`, `require_open`); nothing stores when a pause began (`pacts` has `pause_requested_by` and `paused_until`, `adapters/db/pacts.py:25-26`, no `paused_at`) and no code excuses a week or a day. On resume the paused days have long ended, so the first beat marks each unstarted session `missed`, offers rescues and fails the week with a forfeit entry and streak 0. W7 decision 10 names this "a product rule for David" (`docs/DECISIONS.md:495`).
- `missed_at` for a tick-detected miss is the beat's `now`, not the day end (`MarkMissed(at=now)`, `tick.py:284-289`), so the rescue window starts at detection. With the hosted tick on a 5-minute cron (`jobs/tick.py:1`) the lag is small; after tick downtime it grows. No decision text records this either way.
- No notification exists for a week closing or a rescue window running out: `Trigger.week_closed` and `Trigger.rescue_expiring` are in the catalogue (`domain/push_copy.py:56-57`) but only `session_missed` is enqueued from the check-in code (`grep "Trigger\.(rescue_expiring|week_closed...)"` finds only `commands.py:218`).

### External

- None. The task is internal to the repository and the platform spec; no SDK or external documentation was needed.

### Conventions Observed

- One `run_command` per candidate, a refusal as `PlanningConflict` rolled back with no event, which is the idempotency guard - `app/checkin/tick.py:1-10,114-121`.
- Step failures are logged by exception class only, never a message, and the tick outlives them - `jobs/tick.py:89-96`, `:99-108`.
- Revisions are expand-only with a guarded downgrade, grants as column lists, and the head is pinned through `HEAD_REVISION` - `alembic/versions/0006_checkin.py:114-132`, `tests/db/support.py:41`.
- The slice's decisions go in `docs/DECISIONS.md` under "W<n> decisions (slice <slug>, <date>)", taken unattended on the research's recommendation - `docs/DECISIONS.md:482-483,557-558`.
- Fakes first, then a database twin for each command or step - `services/api/AGENTS.md` "Check-in".
- A concurrent run of the DB tests against the shared compose Postgres reads as SQLSTATE XX000 on `ct_owner` or a lock error: wait a minute and rerun (task note).

## Alternatives Evaluated

### Alternative A: Build nothing; record that the manual loop delivers the slice

- Summary: close the slice with the matrix and a DECISIONS section only.
- Pros: no risk, no migration.
- Cons: leaves a pact that never completes and a tick step that one bad row can stall; leaves the W4 handoff open.
- Rejected because: the two defects above are real, cited and fixable without a product rule; the task says to build what is missing.

### Alternative B: Also freeze a paused pact (excuse the paused weeks)

- Summary: store `paused_at`, and on resume excuse the sessions or weeks that fall in the pause so AC-2.4's "no streak loss" holds; wire `expire_pauses` so a pause ends by itself.
- Pros: closes the largest gap against the spec text.
- Cons: needs a rule nobody has stated: a pause mid-week (prorate the target, excuse the whole week, or excuse only the days); whether an excused week carries the streak or counts toward the pact's length; a new week outcome or session status in the machines and the `WeekClosedFact`; a migration for `paused_at` plus a CHECK change. It changes what a week counts, which touches the pact rules (AC-X12 stops for David).
- Rejected because: it is a product decision, not a research finding (open decision 1). Wiring `expire_pauses` alone is worse than today: a pause would end by itself and the next beat would fail the paused weeks and reset the streak. So `expire_pauses` stays unwired until decision 1 is made.

### Alternative C: Complete the pact in the tick without waiting for the last week

- Summary: call `complete_due` as is, after the existing steps.
- Pros: the smallest change.
- Cons: at `ends_at` the pact turns `completed`, `close_week` then refuses it (`tick.py:381-382`), and the last week's streak and forfeit entries are never written.
- Rejected because: the cited ordering (`ends_at` equals the last week's end; the rescue window can hold the close up to 24 h) makes it lose data.

### Alternative D: Widen `close_week` to close the weeks of a completed pact

- Summary: let `close_week` accept `completed`, so the pact may complete first.
- Pros: no ordering rule.
- Cons: changes `require_open`'s meaning for every step and the event order a replay sees (`pact_completed` before the last `week_closed`); the badge fold reads the pact's facts in `seq` order (`app/stats/mapper.py:51-56`).
- Rejected because: completing after the last close keeps one rule (a pact completes when its weeks are closed) and leaves `require_open` untouched.

## Open Decisions for the User

- Pause freeze (AC-2.4, "no streak loss") - today a paused pact stays frozen, but on resume every unstarted day of the pause is missed and the week fails. Options: (1) excuse the whole week for any pause day, streak carried, no forfeit; (2) excuse the paused days and reduce that week's targets in proportion; (3) leave as is and say so in the app. Recommendation: (1), the simplest rule that keeps the streak; it needs `pacts.paused_at` (revision) and a new closed-week outcome. Not built here; named follow-up `wp5-pause-freeze` and `expire_pauses` wiring after it. The slice's DECISIONS section records the gap.
- Anchor of the rescue window - detection time (today) or the day end. Recommendation: keep detection time: a miss the tick found late still gets the full 24 h, which is the user-friendly reading; record it in the DECISIONS section.
- Completion wiring touches the pact lifecycle (WP2), not WP5 - it is in scope here only because it decides whether the last week closes. Recommendation: include it as selected; if David wants it out, the isolation fix alone is still a valid slice.

## Potential Next Research

- `wp5-pause-freeze` (excuse paused weeks, `paused_at`, wire `expire_pauses`) - Reason: AC-2.4 against the tick today. Reference: `SPEC.md:138`, `docs/DECISIONS.md:495`.
- Snap-related misses (missed snap windows, `missed_count`, AC-5.2, the AC-5.7 `missed_count + snap_count` property) - Reason: needs the media job and the camera loop (D6, WP4 gate). Reference: `tests/domain/test_week_close_properties.py:383`.
- `week_closed` and `rescue_expiring` notifications - Reason: the catalogue has the triggers (`domain/push_copy.py:56-57`), no code enqueues them; `wp7-triggers-nudges` runs in parallel and owns them. This slice writes no outbox row of its own.
- Hosted tick database login - Reason: `wp0-hosted-jobs-db` gave the tick `ct_jobs` (6d416a4); the hosted completion step only runs once the 0012 grants are applied by David's migration step.

Phase complete: Research
Artifact: .rpi-tracking/research/2026-12-30/wp5-miss-rescue-weekclose-research.md
Next: review this research, then /clear and run /rpi-plan wp5-miss-rescue-weekclose in a new conversation.
