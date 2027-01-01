<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-media-pipeline-r4 | agent: implement:wp4-media-pipeline-r4 -->
# Changes: wp4-media-pipeline round 4 (round 3's open review findings)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-media-pipeline-r4-plan.md`
**Implementation date:** 2027-01-01
**Cadence:** run-to-handoff (unattended, STAGE-INPUT `autonomy: pause` applies to gates, no human present for per-phase pauses)

## Summary

Round 4 closes round 3's open review findings in the carried review `.rpi-tracking/reviews/2027-01-01/wp4-media-pipeline-r3-review-carried.md`. F-M3 (RT30): a new Postgres probe test puts the first moment's pair inside the first span and asserts that the second moment is not captured, so only `uploaded_at >= fire_at` rejects it. F-m4 (RT31): the combined half-open test is split into three one-sided tests, one for the span end, one for the start and one positive case. F-m5 (RT46): `MediaRun.run_once` returns `MediaReport`, and `_count`'s `getattr` duck-typing is gone. Two recorded negative controls show each bound is decisive, and `captures.py` was restored and checked by hash each time. Round 3's F-M1, F-M2, F-m1, F-m2 and F-m3 are present and tested, and none needed a fix. DECISIONS W14a gains item 23. `node scripts/check.mjs` exits 0 with the slice staged. The probe SQL, migration 0016, settings, infra and dependencies are unchanged.

## Changes

### Added

- (none: every edit is to a file round 3 already staged)

### Modified

- `services/api/tests/db/test_capture_probe.py` — `test_a_pair_before_fire_at_or_at_the_span_end_is_not_captured` replaced by `test_a_back_at_the_span_end_is_not_captured`, `test_a_front_before_fire_at_is_not_captured` and `test_a_pair_at_fire_at_and_just_before_the_span_end_is_captured` (F-m4); `test_an_earlier_moments_pair_does_not_count_for_the_next_one` added after the next-moment case (F-M3)
- `services/api/cotraining/app/snaps/warm.py` — imports `MediaReport`; `MediaRun.run_once -> MediaReport`; `_count` deleted; `_run` reads `report.errors` / `report.retried` (F-m5)
- `services/api/tests/app/test_warm_media.py` — `FakeRun.run_once` annotated `-> MediaReport`
- `services/api/tests/app/test_moment_service.py` — `HeldRun.run_once` annotated `-> MediaReport`, `MediaReport` imported (see Additional or Deviating Changes)
- `docs/DECISIONS.md` — item 23 "Rework round 4" in `## W14a decisions (slice wp4-media-pipeline, 2026-12-31)`, line 1279

### Removed

- (none; `_count` was removed inside `warm.py`, listed above)

## Validation

### Phase 1: Probe tests (F-M3, F-m4)

- Throwaway Postgres: container `ct-wp4-r4-pg`, image `postgres:16.16`, `127.0.0.1:4793`, the compose file's local placeholder credential (not a secret), synthetic data only. It is not compose project `cotraining`, and it was removed at the end.
- `COTRAINING_TEST_DB_PORT=4793 COTRAINING_REQUIRE_DB=1 uv run --frozen pytest -rA tests/db/test_capture_probe.py` — pass: 17 passed, 0 skipped (the 4 new or split cases included)

### Phase 2: Typed media report (F-m5)

- `grep -cE "_count|getattr" services/api/cotraining/app/snaps/warm.py` — `0`
- `uv run --frozen mypy` — first run: fail, 1 error (`tests/app/test_moment_service.py:1059`, `HeldRun` is not a `MediaRun`); after the `HeldRun` annotation: pass, no issues in 373 source files
- `uv run --frozen ruff check .` and `ruff format --check .` — pass
- `uv run --frozen pytest tests/app/test_warm_media.py tests/app/test_moment_service.py tests/test_composition.py` — pass

### Phase 3: Negative controls and confirmation

- **Control A: lower bound deleted.** `captures.py` hash before: `e97734fec03ee1424787812bb59e7896df678582`. I deleted the line `"AND s.uploaded_at >= m.fire_at "`, and grep then found 0 occurrences. Result: 2 failed, 15 passed. The failures were `test_a_front_before_fire_at_is_not_captured` and `test_an_earlier_moments_pair_does_not_count_for_the_next_one`, as the plan expected. I restored the file with `git checkout --`, and the hash after was `e97734fec03ee1424787812bb59e7896df678582`, equal to the hash before.
- **Control B: span end made inclusive.** I changed `"AND s.uploaded_at < m.fire_at + "` to `<=`, and grep then found 1 occurrence. Result: 1 failed, 16 passed. The failure was `test_a_back_at_the_span_end_is_not_captured`, as expected. I restored the file with `git checkout --`, and the hash was again `e97734fec03ee1424787812bb59e7896df678582`. `git status` shows `captures.py` as `A` (staged, unchanged).
- Confirmation of round 3's fixes (Step 3.4), none edited:
  - F-M1: `WarmMedia.process` starts the run as a task and returns at once (`warm.py` `process`), and `settle(until)` abandons the run at `until`. `MomentService.settle` is at `service.py:246-252`, and `MomentPass.run_once` calls `settle(deadline)` at `service.py:447`. Tests: `test_warm_media.py:138` (process returns while held), `:152` and `:168` (settle abandons at the deadline). Pass.
  - F-M2: `_run` re-wakes after the lease on `errors` and after the backoff on `retried`, and `_abandon` re-wakes after the lease. Composition passes `wakeup=media.wakeup` at `composition.py:602`. Tests: `test_warm_media.py:152,187,197,206,216`. Pass.
  - F-m1: `credential(environ)` is at `adapters/azure/config.py:46-51` (`CLIENT_ID_ENV` at `:22`), and `composition.py:167` calls `azure_config.credential(environ)`. Test: `tests/test_composition.py:445` `test_an_injected_environment_decides_the_identity_too`. Pass.
  - F-m2: `test_moment_service.py:1053` `test_a_held_warm_run_neither_delays_the_window_nor_outlives_the_pass`. Pass.
  - F-m3: the status table includes `(SnapStatus.EXPIRED, False)` at `test_capture_probe.py:159`, and the `[expired-False]` case passes.

### Phase 4: DECISIONS line

- `grep -n "^23\. \*\*Rework round 4" docs/DECISIONS.md` — one line, 1279, inside the W14a section (item 22 at 1278, `## David's decisions` follows)

### Phase 5: Project-wide validation

- `node scripts/check.mjs` (worktree root, slice staged), first run: exit 1. Only `contracts` failed: "openapi-typescript is not installed: run `npm ci` at the repository root". The worktree had not had CLAUDE.md's install step `npm ci`. I ran `npm ci`, and it changed no tracked file. This was an environment gap, not a flake retry.
- `node scripts/check.mjs`, second run: exit 0, "all 18 steps ok (--fast)". pytest 2811 passed and 390 skipped (`tests/db` is skipped without 127.0.0.1:4711). Mobile jest: 130 suites, 2017 tests passed. ruff, mypy, scan, contracts, infra verify, mobile and web all ok. Flake retries: 0.
- `COTRAINING_TEST_DB_PORT=4793 COTRAINING_REQUIRE_DB=1 uv run --frozen pytest tests/db` — pass: 390 passed, 0 skipped (605.8 s); no XX000 or deadlock, 0 retries
- `uv run --frozen pytest tests/test_settings.py` — pass: 148 passed (settings count stays 136, `settings.py` untouched this round)

### Manual verification (pending human)

- The changes log lists each negative control with its failing test names and the restored hash. How to verify: read Phase 3 above. Status: **pending human verification**
- Only the planned files changed (plus `test_moment_service.py`, see the deviation), and nothing under `apps/` or `scripts/spikes/`. How to verify: `git -C C:/dev/af-wt/wp4-media-pipeline-r4 diff --cached --stat bf2f5fb -- apps scripts/spikes` is empty. Compare `git diff --cached` against round 3's staged set. Status: **pending human verification**

## Rework 4

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M3 (RT30) | `services/api/tests/db/test_capture_probe.py` | new `test_an_earlier_moments_pair_does_not_count_for_the_next_one`; asserts `second_at - first_at > SPAN`; fails under control A |
| F-m4 (RT31) | `services/api/tests/db/test_capture_probe.py` | split into three one-sided cases, each on a fresh rig; span-end case fails under control B, start case under control A |
| F-m5 (RT46) | `services/api/cotraining/app/snaps/warm.py`, `services/api/tests/app/test_warm_media.py`, `services/api/tests/app/test_moment_service.py` | `run_once -> MediaReport`, `_count` removed, both fakes retyped |
| F-M1, F-M2, F-m1, F-m2, F-m3 | (none) | confirmed present and tested; cited in Phase 3 |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `test_capture_probe.py`: lower-bound case added |
| Step 1.2 | `[x]` | `test_capture_probe.py`: half-open case split in three |
| Step 2.1 | `[x]` | `warm.py`: typed Protocol, `_count` gone |
| Step 2.2 | `[x]` | `test_warm_media.py:41` |
| Step 2.3 (added) | `[x]` | `test_moment_service.py` `HeldRun` retyped; see Additional or Deviating Changes |
| Step 3.1 | `[x]` | `ct-wp4-r4-pg` on 127.0.0.1:4793 |
| Step 3.2 | `[x]` | control A: 2 named cases failed; hash restored |
| Step 3.3 | `[x]` | control B: span-end case failed; hash restored |
| Step 3.4 | `[x]` | five fixes confirmed, no edit |
| Step 4.1 | `[x]` | `docs/DECISIONS.md:1279` |
| Step 5.1 | `[x]` | staged; `check.mjs` exit 0; `tests/db` on 4793 |
| Step 5.2 | `[x]` | no inline lint fix needed; `npm ci` install |
| Step 5.3 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- `services/api/tests/app/test_moment_service.py`: `HeldRun.run_once` is now annotated `-> MediaReport` (it was `-> object`), and `MediaReport` is imported.
  - Reason: this second fake of `MediaRun` (F-m2's test, line 1059) is not in the plan's file list. mypy strict rejected it against the typed Protocol. The fake never returns, because it hangs and then raises, so only its annotation changed.
  - Trace: Step 2.2 (same fix as `FakeRun`)
- `npm ci` at the worktree root before the second `check.mjs`.
  - Reason: CLAUDE.md's install step had not been run in this worktree, so `contracts` could not find `openapi-typescript`. It installs gitignored `node_modules` only, and no tracked file changed.
  - Trace: Step 5.1

## Blockers

None.

## Release Summary

Five files are modified on top of round 3's staged work: one test module with four new cases, `warm.py` with the typed Protocol, two test fakes and one DECISIONS line. No production behaviour changed: the probe SQL is byte-identical (hash `e97734fe...`), and `_run`'s branches read the same fields of the same fixed `MediaReport`. There is no migration (0016 stays on 0015), no setting (136), no infra, SKU or dependency change and no deploy. Nothing under `apps/` or `scripts/spikes/` changed. The throwaway Postgres `ct-wp4-r4-pg` was removed after the run.
