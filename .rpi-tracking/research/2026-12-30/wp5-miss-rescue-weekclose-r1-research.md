<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp5-miss-rescue-weekclose-r1 | agent: research:wp5-miss-rescue-weekclose-r1 -->
# Research: wp5-miss-rescue-weekclose, re-review round 1 (land-ready on main a961e6a)

**Commit:** a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7 (HEAD, with the round-0 slice staged in the index)
**Branch:** run/wp5-miss-rescue-weekclose-r1
**Repo:** cotraining (worktree C:/dev/af-wt/wp5-miss-rescue-weekclose-r1; its CLAUDE.md governs, verification `node scripts/check.mjs`)
**Date:** 2026-12-30

Round 0 (W12a, reviewed Complete: 0 Critical, 0 Major, 5 Minor, `.rpi-tracking/reviews/2026-12-30/wp5-miss-rescue-weekclose-review.md`) was staged here with `git apply --3way` on main a961e6a, which has W12b (admin metrics, the Analytics port, the recap screen) since round 0's base ea24027. This research confirms the staged slice on the new main and names what a land-ready pass must still change. It adds no scope. The platform's rpi skills were read in the platform repository; the worktree has its own CLAUDE.md.

## Scope and Success Criteria

- Scope in: integration of the staged slice with `wp10-admin-metrics-crash`, `wp10-metrics-analytics` and `wp6-mobile-recap`; whether the new tick step or pact completion should emit an analytics event; migration 0012 with `down_revision` 0010 and `HEAD_REVISION` 0012; the known RT1 interaction with `wp7-triggers-nudges`; any Major.
- Scope out: snap misses, notifications, `wp5-pause-freeze`, anything under `apps/`, `scripts/spikes/`, `infra/`. No deploy, az, gh or eas call, no remote, no secret.
- Assumptions: the round-0 review's findings stand where the code did not move (W12b touched none of the slice's files except `composition.py`, `AGENTS.md` and `DECISIONS.md`, all merged cleanly); 0011 stays unused as the task says.
- Success criteria for this research:
  - the planner can list the remaining edits without re-investigating;
  - the analytics question has a cited answer;
  - the verification state of `node scripts/check.mjs` on a961e6a is recorded with evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --repo C:/dev/af-wt/wp5-miss-rescue-weekclose-r1 --slug wp5-miss-rescue-weekclose-r1 --term complete_ended --term pact_completion_grants` found 2 hits, both `worktree-file` in C:/dev/af-wt/w12a-union (the W12a union review log and its findings jsonl naming `pact_completion_grants`). They are this same slice's round-0 review evidence, not a second copy of the change; commits 0, pickaxe 0, branches 0, head-file 0, so nothing of it is on main. Hand check: `git log --all -i -F --grep=complete_ended`, `git log --all -S complete_ended -- services` and `git branch -a --list "*wp5-miss*"` return no commit and only this branch. The unmerged branch run/wp5-miss-rescue-weekclose (round 0) is the predecessor of this round, not a rival.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - each claim about today's behaviour the task rests on, at a961e6a:
  - 0011 is absent and 0012 is the only file after 0010: `ls services/api/alembic/versions` lists 0001 to 0010 and 0012; `0012_pact_completion_grants.py:28-29` sets `revision "0012"`, `down_revision "0010"`; main's `0010_erasure_export_retention.py:64-65` is `0010` revising `0009`; `tests/db/support.py:41` has `HEAD_REVISION = "0012"`. The DB suite passed (below), so alembic resolves one head.
  - The Analytics catalogue is closed and does not name pact completion or week close: `cotraining/app/analytics.py:38-46` lists `session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`, `rescue_claimed`.
  - The analytics slice records only from the manual-loop command handlers: `cotraining/app/checkin/commands.py:94-98` (`_ANALYTICS_EVENT`) and `:312-316` (`_record`); `CheckInTick` has no recorder (`app/checkin/tick.py:103-116` takes uow factory, clock, ids, settings only).
  - The analytics slice names the tick as a follow-up: `docs/DECISIONS.md:931` (decision 7: "the tick's machine transitions (auto-end, verify timeout, missed)").
  - The slice still does what round 0 reviewed: the staged diff of `app/checkin/tick.py`, `jobs/tick.py`, `app/pact/commands.py`, `app/pact/model.py` and `composition.py` is the one reviewed; `git diff ea24027 a961e6a --name-only -- services/api` touches `composition.py`, `AGENTS.md` and `tests/test_composition.py` among the slice's files, and the staged result resolves them.

## Research Questions

1. Does the slice still pass `node scripts/check.mjs` on a961e6a with the slice staged?
2. Does the new tick step (per-candidate isolation, `complete_ended`) or pact completion emit, or need to emit, an event of the analytics catalogue?
3. Is migration 0012 correctly placed (`down_revision` 0010, `HEAD_REVISION` 0012) and what text still claims otherwise?
4. Did W12b change anything the slice's grants or tick depend on?
5. Which round-0 findings are still open, and does any reach Major?
6. How is the RT1 interaction with `wp7-triggers-nudges` to be recorded?

## Selected Approach

Confirm the staged slice as it is, and land-ready it with a documentation-and-comment-only pass; add no code path and no analytics event.

**Rationale:** The Python half of `node scripts/check.mjs` is green on a961e6a with the slice staged (ruff, format, mypy, pytest all ok; see Evidence). The analytics catalogue has no event for completion or week close, and its own slice put the tick's transitions on a follow-up list (`docs/DECISIONS.md:931`), so emitting one here would widen the closed event set and wire a recorder into the tick, which is scope. Nothing the review found is Major. What is stale is text: DECISIONS decision 4 and the 0012 docstring say 0011 is reserved and the landing order re-points `down_revision`, but 0012 now lands first with 0010 as its parent and 0011 unused.

**Pattern reference:** `docs/DECISIONS.md:931` (the analytics slice's named follow-up for tick transitions); `services/api/cotraining/app/checkin/commands.py:94-98` (analytics recorded only in command handlers).

**Implementation impact (preview, not a plan):**

- `docs/DECISIONS.md` W12a section: decision 4 (0012 lands first on 0010, 0011 unused, no re-point; drop "reserved by parallel slices"); decision 3 or 7 (the F-m4/RT8/RT9 sentence: a week whose lock is refused `plan_incomplete` or `plan_mismatch` stays `planning`, so its pact never completes; the unwired `expire_pauses` reference should say decision 5); a new item, "Known interactions", with RT1 (the final week's `week_closed` reminder after pact completion belongs to `wp7-triggers-nudges`, which lands after this slice and fixes it there) and the analytics note (no completion or tick-miss event; the analytics slice's follow-up covers them).
- `services/api/alembic/versions/0012_pact_completion_grants.py:19-20`: docstring says 0010 is the parent because 0011 is unused and this revision lands first; drop the re-point sentence.
- `services/api/cotraining/app/pact/commands.py:564-565` (F-m1): cite decision 5, not 3, for `expire_pauses`.
- `services/api/tests/app/test_rescue_tick.py:300` (F-m3): fix the comment on what `beat(world)` runs.
- `services/api/tests/db/support.py:41`, `tests/db/test_pact_completion_migration.py:32-33` (RT19): comment that 0010 is the landed predecessor, not a placeholder.
- Optional minors if cheap: the `complete_ended` isolation negative control (F-m2, mutate and record in the changes log); `failures` assertion in the `weeks_open` app test (RT5).

## Evidence

### Codebase

- `.rpi-tracking/reviews/2026-12-30/wp5-miss-rescue-weekclose-review.md:11-19` - round 0 Complete, 0 Critical, 0 Major, 5 Minor; verification rerun green on ea24027.
- `services/api/alembic/versions/0012_pact_completion_grants.py:28-29` - `revision "0012"`, `down_revision "0010"`; `:19-20` docstring still says 0011 and 0013 to 0016 are reserved and the landing order re-points it.
- `services/api/alembic/versions/0010_erasure_export_retention.py:64-65` - 0010 revises 0009; the versions directory has no 0011.
- `services/api/tests/db/support.py:41` - `HEAD_REVISION = "0012"`.
- `services/api/cotraining/app/analytics.py:38-46` - the closed `AnalyticsEvent` set; no completion, no week close.
- `services/api/cotraining/app/checkin/commands.py:94-98, 312-316, 569` - the recorder is called from handlers only, after `run_command` returned.
- `services/api/cotraining/app/checkin/tick.py:103-139` (staged) - `CheckInTick` holds no recorder; its `_attempt` now counts a raising candidate in `take_failures()`.
- `services/api/cotraining/jobs/tick.py` (staged) - `_complete` after `_check_in`, before retention; `failures=` on the `tick: pacts` line.
- `services/api/cotraining/app/pact/commands.py:124-134, 604-621` (staged) - `_weeks_closed` guard under the pact lock, `complete_ended`, `complete_due` as a wrapper.
- `docs/DECISIONS.md:931` - the analytics slice's follow-up list names "the tick's machine transitions (auto-end, verify timeout, missed)".
- `git diff ea24027 a961e6a --stat -- services docs`: 36 files, none of them `adapters/db/grants.py`, `app/checkin/tick.py`, `jobs/tick.py`, `app/pact/*` or `tests/db/support.py`; `composition.py` (analytics wiring at `:21, :168`) merged without touching `build_pact_tick`. The metrics store (`adapters/db/metrics.py`) is a new reader and does not change `ct_jobs` grants.

### Verification run (read-only, in the worktree, no `ct_test_*` database existed beforehand, so 0 retries)

- Run 1, `node scripts/check.mjs --keep-going`, 7 min: secret scan, scripts test, infra verify (self-test and real), uv sync, ruff check, ruff format, mypy, pytest (389 s), scan all ok. contracts, mobile (lint, typecheck, test), web (lint, typecheck, test, build) failed with `Cannot find module ...` because this fresh worktree has no `node_modules`; the slice stages no file under `apps/` (`git diff --cached --name-only | grep -c ^apps/` is 0). Log: scratchpad `check-r1.log`.
- I created a directory junction `node_modules` -> `C:\dev\cotraining\node_modules` in the worktree (git-ignored, `git status` unchanged) and reran. Run 2: all the Python steps ok again (pytest 379 s), plus contracts, mobile lint, mobile typecheck, web lint, web typecheck, web test ok. Two steps still failed:
  - mobile test: 1 of 1446 failed, `components/PactBand.test.tsx` "StreakChip ... building" `Exceeded timeout of 5000 ms` under load; rerun alone `npx jest components/PactBand.test.tsx`: 42 passed in 2.2 s. A timing flake unrelated to the slice (no `apps/` file staged).
  - web build: Turbopack cannot resolve `next/package.json` through a junction that points outside the workspace root. An environment limit of the junction, not of the slice.
- Consequence: exit 0 of `node scripts/check.mjs` is not yet shown in this worktree. The Python half, which is the slice's whole surface, is green twice. The implementer needs `node_modules` that Turbopack accepts (a real install inside the worktree, or the main checkout's) and a rerun with the mobile test retried once.
- The junction remains in the worktree. Remove it by unlinking (`cmd //c rmdir node_modules`), never `rm -rf`, which would follow it into the main checkout's `node_modules`.

### Conventions Observed

- One `run_command` and one event per command; analytics after commit, in handlers only - `app/checkin/commands.py:312-316`.
- F-M1 isolation per candidate, class names only in logs - `docs/DECISIONS.md` W10 and W12a decision 2; `app/checkin/tick.py` `_attempt`.
- A decision section per slice, "VERIFY (David)" for product rules, named follow-ups in the last item - `docs/DECISIONS.md` W12a and W12b sections.
- Re-pointing a migration at landing is written in the changes log and the DECISIONS item - round 0 review "Outstanding".

## Alternatives Evaluated

### Alternative A: emit `session_missed` from the tick's mark-missed

- Summary: give `CheckInTick` an `AnalyticsRecorder` and record `session_missed` for a miss the tick found.
- Pros: the catalogue already has the name.
- Cons: the analytics slice deliberately recorded only a command's actor after commit (`commands.py:312-316`, decision 2) and named the tick as a follow-up (`DECISIONS.md:931`); a tick miss has an actor the recorder can use only through the owner's id; it changes `CheckInTick`'s constructor and composition. This slice's new tick work (isolation, completion) does not add a miss path, so the event is not part of it.
- Rejected because: it widens the slice beyond its task and pre-empts a follow-up that the analytics slice owns; the task allows an event only when the catalogue already names it for the new step, and it names none for completion or isolation.

### Alternative B: add `pact_completed` and `week_closed` to `AnalyticsEvent`

- Summary: extend the closed set so completion and week close are product events.
- Pros: funnel visibility.
- Cons: the set is closed on purpose ("a new name is a code change, reviewed", `analytics.py:38-46`); no consent source exists, so nothing would be sent (`NoConsentYet`, `analytics.py:88-97`); it would edit the analytics slice's files.
- Rejected because: not in the catalogue today, so a named follow-up at most.

### Alternative C: re-point 0012 at 0011 or renumber

- Summary: keep a 0011 placeholder or renumber 0012 to 0011.
- Pros: no gap.
- Cons: the task fixes `down_revision` 0010 and `HEAD_REVISION` 0012; `HEAD_REVISION` and the migration tests already use 0012.
- Rejected because: the task states it, and a renumber breaks the round-0 seal's evidence for no gain.

## Open Decisions for the User

- Web build and mobile test evidence - the worktree has no usable `node_modules`. Recommendation: the implement stage supplies a real install or copy local to the worktree (no network call is needed if the main checkout's tree is copied), reruns `node scripts/check.mjs`, and retries the PactBand flake once; if the implementer cannot, the integrator reruns it from the main checkout after landing.
- Optional minors (F-m2 negative control, RT5 assertion) - recommendation: do F-m1, F-m3, F-m4/RT8/RT9 and the stale-0011 text, which are text only; do F-m2 if it is a one-mutation check, else leave it as a named follow-up. None is a Major.
- Hosted 0012 apply is David's A10 step, as in round 0; nothing here does it.

## Potential Next Research

- `wp7-triggers-nudges` fix of RT1: the final week's `week_closed` reminder after pact completion - Reason: `complete_ended` moves the pact to completed after the last week closes, and the trigger's pact-active guard then drops it. Reference: W12a union review `C:/dev/af-wt/w12a-union/.rpi-tracking/reviews/2026-12-30/wf-wave-wp6-projections-replay-ledger-union-review.md` RT1 (read by path in the task, not re-read here).
- Analytics for tick transitions (auto-end, verify timeout, missed) and pact completion - Reason: `docs/DECISIONS.md:931` names it as a follow-up; needs the consent source first.
- `wp5-pause-freeze`, and a terminal path for a week whose lock is refused (F-m4, F-m5) - Reason: such a week never closes, so its pact never completes. Reference: `app/planning/tick.py:248-257`, review F-m4.
