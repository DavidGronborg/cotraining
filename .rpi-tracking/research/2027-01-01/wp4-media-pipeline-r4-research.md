<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r4 | agent: research:wp4-media-pipeline-r4 -->
# Research: wp4-media-pipeline round 4 (rework of round 3's open findings)

**Commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (slice staged on top; the tree is round 3's whole work)
**Branch:** run/wp4-media-pipeline-r4
**Repo:** wp4-media-pipeline-r4 (worktree of C:/dev/cotraining)
**Date:** 2027-01-01

Round 3's review (`.rpi-tracking/reviews/2027-01-01/wp4-media-pipeline-r3-review-carried.md`) ended Needs Rework with one Major (F-M3 / RT30) and two Minors (F-m4 / RT31, F-m5 / RT46). All three are test or typing work. This research confirms round 3's earlier fixes are present and picks the approach for the three open ones. Repository rules read: the worktree's CLAUDE.md, AGENTS.md, services/api/AGENTS.md and infra/AGENTS.md are named by the task and apply; verification is `node scripts/check.mjs`. No Agent tool: every check ran in this context.

## Scope and Success Criteria

- Scope in: `services/api/tests/db/test_capture_probe.py` (F-M3, F-m4), `services/api/cotraining/app/snaps/warm.py` (F-m5), one line in `docs/DECISIONS.md` W14a section (round 4). Out: `apps/`, `scripts/spikes/`, migration 0016 (stays on 0015), settings count (136), infra SKUs, dependencies, the deferred RT16/RT37/RT38.
- Assumptions: the slice DECISIONS section is `## W14a decisions (slice wp4-media-pipeline, ...)` (`docs/DECISIONS.md:1249`), whose last item is 22 (`:1278`); round 4 is a new item 23. `tests/db` needs a Postgres; the plan must say how it runs (compose, or a throwaway local server as round 3 did, RT12/RT34).
- Success criteria:
  - the planner can write the three edits and the negative controls without re-investigating;
  - each round-3 fix the task asks to confirm has a cited file and test.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` is absent in this checkout, so the search ran by hand: `git log --all -S"wp4-media-pipeline-r4"` returned nothing; `git branch -a --list "*r4*"` shows only this slice's own branch for the slug; `git worktree list` shows this worktree and `w16c-media-r4-union` (the wave's union worktree, detached at bf2f5fb, same wave). No merged or parallel change does F-M3, F-m4 or F-m5.
- Task kind: change - STAGE-INPUT `taskKind` (`change`).
- Premise: CONFIRMED - (1) the lower bound `s.uploaded_at >= m.fire_at` exists at `services/api/cotraining/adapters/db/captures.py:35`; no test isolates it: `test_the_next_moments_pair_does_not_count_for_this_one` (`test_capture_probe.py:160-166`) probes the first moment with a pair after the second, so the upper bound (`captures.py:36`) alone stops it; the half-open test (`:119-127`) moves front before `fire_at` and back to `fire_at + SPAN` together. (2) `MediaRun.run_once` is typed `-> object` (`warm.py:51`) and `_count` duck-types with `getattr`, `isinstance(int)`, `isinstance(tuple)` (`warm.py:58-60`). (3) `MediaReport` is a frozen dataclass with `retried: int` and `errors: tuple[str, ...]` (`processor.py:65-70` region, class at ~`:58`).

## Research Questions

1. What does the probe SQL bind, and which test case makes each bound decisive?
2. Can `MediaRun.run_once` be typed `-> MediaReport` without an import cycle or a broken fake?
3. Are round 3's F-M1, F-M2, F-m1, F-m2, F-m3 fixes present and tested?

## Selected Approach

Test-only for the probe, a one-line typing change for warm.py, one DECISIONS line.

**Rationale:** the probe code is correct; only tests are missing (review F-M3). The media report type is already a fixed dataclass, so the duck-typing has no caller that needs it.

**Pattern reference:** `test_capture_probe.py:160-166` (two-moment case using `_moments`, `_pair`, `_probe`), `:119-127` (half-open case); `tests/app/test_warm_media.py:13,32,41` (fake run already returns `MediaReport`).

**Implementation impact (preview, not a plan):**

- F-M3 (RT30): in `test_capture_probe.py` add a case. Put a pair inside the first moment's span (`first_at + SECOND`); probe the second moment and assert `False`, the first and assert `True`. The second moment's own span is not entered, so only `uploaded_at >= fire_at` can reject the pair (the upper bound `< second_at + SPAN` passes). Requires `second_at - first_at > SPAN`; the existing case asserts `>= snap_min_gap_minutes` (`:163`) and `capture_span` is below that gap (`captures.py:12-13`), so the case should assert it too. Negative control: delete line `captures.py:35`, show the new case fail (and that no other probe case fails, proving the gap), restore with `git checkout --` and confirm by hash.
- F-m4 (RT31): split `:119-127` into two-step halves that each move one side only: (a) front inside the span, back at exactly `fire_at + SPAN`: not captured (fails if `<` becomes `<=`); (b) front just before `fire_at` (`fire_at - SECOND`), back inside the span: not captured (a one-sided check of the lower bound, complementary to F-M3); keep the positive half-open check (front at `fire_at`, back at `fire_at + SPAN - SECOND`: captured). Each case uses a fresh session or fresh rows so leftovers do not leak (the current case reuses rows across its two asserts; the split must not let the first half's rows satisfy the second). Negative control: change `<` to `<=` at `captures.py:36`, show the end case fail, restore.
- F-m5 (RT46): in `warm.py` import `MediaReport` from `cotraining.app.snaps.processor`, type `run_once(self) -> MediaReport`, and replace `_count` with direct reads `report.errors` and `report.retried` (`warm.py:100-103` region). `processor.py` imports only `app.ports`, `app.snaps.images`, `domain.snaps` and `settings` (`processor.py:33-56`), not `warm`, so no cycle. Drop the `_count` function; `report.errors` is a tuple (truthy when non-empty) and `report.retried` an int. mypy strict must stay green; `FakeRun.run_once` returns `object` today (`test_warm_media.py:41`) and must be retyped `-> MediaReport` or the check fails. Check other fakes of `MediaRun` in tests (`grep run_once tests`).
- `docs/DECISIONS.md`: one line, item 23, "Round 4 (slice wp4-media-pipeline-r4, 2027-01-01): ...", after item 22.

## Evidence

### Codebase

- `services/api/cotraining/adapters/db/captures.py:28-36` - the probe query: `count(DISTINCT s.side) = 2`, statuses in `CAPTURED_STATUSES`, `uploaded_at >= m.fire_at` (`:35`), `uploaded_at < m.fire_at + span` (`:36`).
- `services/api/tests/db/test_capture_probe.py:28-29` - `SPAN = capture_span(DEFAULTS)`, `SECOND`; `:62` `_snap`, `:87` `_probe`, `:92` `_pair` (front at `at`, back at `at + SECOND`).
- `test_capture_probe.py:110-116` (one side), `:119-127` (half-open), `:130-134` (other session), `:137-157` (status table including `(SnapStatus.EXPIRED, False)` at `:146`), `:160-166` (next moment's pair).
- `services/api/cotraining/app/snaps/warm.py:51,58-60,100-103` - the untyped run and `_count`.
- `services/api/cotraining/app/snaps/processor.py:58-70` - `MediaReport`; `:33-56` imports (no cycle with `warm.py`).
- `services/api/tests/app/test_warm_media.py:13,25-52` - `FakeRun` imports and returns `MediaReport`, but `run_once` is annotated `-> object` (`:41`).

### Confirmation of round 3's fixes (task list)

- F-M1 (warm run time-bounded within the pass deadline and window close): present. `WarmMedia.process` starts the run with `asyncio.ensure_future` and returns at once (`warm.py:92-96`); `settle(until)` waits on the injected clock and abandons the run at `until` (`warm.py:98-118`); `MomentService.settle` (`service.py:147`, `:246-252`) calls it; `MomentPass.run_once` calls `settle(deadline)` after the gather (`service.py:447`). Test: `test_moment_service.py:1052` `test_a_held_warm_run_neither_delays_the_window_nor_outlives_the_pass`.
- F-M2 (delayed re-wake for a released snap): present. `_run` re-wakes after `media_claim_lease_seconds` on `errors` and after `media_retry_backoff_seconds` on `retried` (`warm.py:126-129` region); `_abandon` re-wakes after the lease. Composition passes `media.wakeup` (`composition.py:602` per review). Tests: `test_warm_media.py:152,187,197,206,216`.
- F-m1 (credential reads `AZURE_CLIENT_ID` from the injected environ): present. `credential(environ)` at `adapters/azure/config.py:46`, constant `CLIENT_ID_ENV` at `:22`; composition calls `azure_config.credential(environ)` at `composition.py:167`.
- F-m2 (MomentService-level test with a slow warm run): present at `test_moment_service.py:1052`.
- F-m3 (status table includes EXPIRED): present at `test_capture_probe.py:146`.

All five are present and tested; none needs a fix this round. Not run here: the DB-backed cases need a Postgres (see Open Decisions).

### Conventions Observed

- Negative control recorded per test, restore with `git checkout --` (DECISIONS item 22 of wp1-identity-api-r3, `docs/DECISIONS.md:300`; memory note "verify the verification step").
- Probe tests seed snaps as the superuser with chosen `uploaded_at` (`test_capture_probe.py:62-84`), not through `SnapService.complete` (RT15, a noted limit, left).

## Alternatives Evaluated

### Alternative A: make the pair-for-later-moment case by moving the first pair only, without asserting the gap

- Summary: reuse the existing next-moment case. Pros: no new case. Cons: that case is the one RT30 shows passes with the lower bound deleted. Rejected because it is the gap itself.

### Alternative B: keep `_count` and document it

- Summary: leave the duck-typing. Pros: zero diff. Cons: review RT46 (SUGGEST, confirmed) names it; the fixed `MediaReport` makes the branch dead. Rejected: the typed Protocol is smaller and the fake already returns `MediaReport`.

### Alternative C: test the bound through SQL in a unit test with a fake

- Summary: no; the bound is SQL text, only a real Postgres exercises it. Rejected, as RT32 says the SQL time rule needs a live negative control.

## Open Decisions for the User

- None blocking. Assumed: run `tests/db` on a throwaway local Postgres (as round 3 did, 127.0.0.1 on a free port, synthetic data, removed afterwards) when compose Postgres is not up, because David's deploy session may use project `cotraining`. Recommendation: keep that.
- Retry policy for `check.mjs` (XX000 on ct_owner, deadlock, jest timeout under load): rerun up to 12 times, note each retry in the changes log, as the task says.

## Potential Next Research

- Bind `snaps.moment_id` (RT38, a grants revision) - Reason: replaces the probe's time rule. Reference: plan r3 Out of Scope; David's.
- One queue token path after S-2's hosted VERIFY (RT16, RT37) - Reason: two token paths remain. Reference: `adapters/azure/__init__.py:14-16`.
- A round trip from `SnapService.complete` to the probe (RT15), an outbox-row test (RT14), a span-below-min-gap validator (RT33) - Reason: noted, not filed.
