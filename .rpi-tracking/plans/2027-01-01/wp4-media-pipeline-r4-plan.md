<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-media-pipeline-r4 | agent: plan:wp4-media-pipeline-r4 -->
# Implementation Plan: wp4-media-pipeline round 4 (round 3's open review findings)

**Research:** `.rpi-tracking/research/2027-01-01/wp4-media-pipeline-r4-research.md`
**Date:** 2027-01-01
**Task kind:** change - STAGE-INPUT `taskKind`; rework of round 3's open findings (tests and one type)
Recurrence verdict: DOWN - the class "a probe time bound no test makes decisive" goes down because each bound gets a one-sided test proven by a recorded negative control, and the duck-typed report read is replaced by a mypy-checked `MediaReport` type

## Overview

Close round 3's open findings F-M3, F-m4 and F-m5 with two probe tests made decisive one bound at a time, a typed `MediaRun.run_once -> MediaReport` without `_count`, and one DECISIONS line; confirm F-M1, F-M2, F-m1, F-m2, F-m3 stay present and tested.

## Objectives

### User Requirements

- "Major F-M3 (RT30): add a probe test that makes the lower time bound uploaded_at >= fire_at decisive (an earlier moment's pair must not count for a later moment; the test must fail if the bound is deleted)." — Source: task
- "Minor F-m4 (RT31): make the half-open boundary test move one side at a time so an inclusive span end would fail it." — Source: task
- "Minor F-m5 (RT46): type MediaRun.run_once as returning MediaReport and drop _count's duck-typing branch." — Source: task
- "Also confirm round 3's fixes for F-M1, F-M2, F-m1, F-m2 and F-m3 are present and tested; fix any that are not." — Source: task
- "Record round 4 in one line in the slice's DECISIONS section." — Source: task
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: task
- Bounds: no real users, synthetic only, no secrets, no deploy/az/gh/eas call, no git remote; do not edit `apps/` or `scripts/spikes/`; no new dependency; migration 0016 stays on 0015; settings count stays 136; no SKU, replica, retention or size raised. — Source: task

### Derived Objectives

- Each new or split probe test is shown to fail under its negative control (bound deleted, or `<` made `<=`), and the tree is restored by `git checkout --` and checked by hash. — Derived from: research §Implementation impact; memory "verify the verification step" (research §Conventions Observed)
- `tests/db` runs on a throwaway local Postgres on a free port (not compose project `cotraining`), because the fast `check.mjs` skips it without 127.0.0.1:4711. — Derived from: research §Open Decisions; r3 changes log lines 77, 95, 103

## Root Cause and Fix

N/A - change: test and typing rework of review findings; the probe SQL (`captures.py:35-36`) is correct and is not changed.

## Context

### Files this plan touches

- `services/api/tests/db/test_capture_probe.py` — modify: add the F-M3 case; split `test_a_pair_before_fire_at_or_at_the_span_end_is_not_captured` (lines 119-127) into three one-sided cases
- `services/api/cotraining/app/snaps/warm.py` — modify: import `MediaReport`, `MediaRun.run_once -> MediaReport` (line 51), delete `_count` (lines 58-60), read `report.errors` / `report.retried` in `_run` (lines 126-129); update the module docstring only if it mentions `_count` (it does not today)
- `services/api/tests/app/test_warm_media.py` — modify: `FakeRun.run_once` annotation `-> object` to `-> MediaReport` (line 41)
- `docs/DECISIONS.md` — modify: add item 23 after item 22 in `## W14a decisions (slice wp4-media-pipeline, 2026-12-31)` (item 22 near line 1278)
- `services/api/cotraining/adapters/db/captures.py` — read-only reference (the probe SQL, lines 30-37; edited only transiently for negative controls, then restored)
- `services/api/cotraining/app/snaps/processor.py` — read-only reference (`MediaReport`, lines ~59-70)
- `services/api/cotraining/app/moment/service.py`, `services/api/cotraining/adapters/azure/config.py`, `services/api/cotraining/composition.py`, `services/api/tests/app/test_moment_service.py` — read-only reference (confirmation of F-M1, F-M2, F-m1, F-m2)
- `services/api/tests/db/conftest.py`, `services/api/tests/db/support.py` — read-only reference (`COTRAINING_TEST_DB_PORT`, skip rule)

### Standards to follow

- Worktree `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `infra/AGENTS.md` — all edits; install as CLAUDE.md says (`uv sync --frozen` in `services/api`)
- ruff (check + format) and mypy strict, run by `scripts/check.mjs` — every Python edit
- Negative control per decisive test, restored with `git checkout -- <file>` and confirmed by `git hash-object` — test steps (research §Conventions Observed)

### External dependencies

- Postgres 16 (a throwaway `postgres:16.16` container on 127.0.0.1, a free port such as 4793) — `tests/db` only; no new Python dependency

## Adjacent Code

- `services/api/tests/db/test_capture_probe.py:160-166` `test_the_next_moments_pair_does_not_count_for_this_one` — the upper-bound case; kept unchanged, the F-M3 case is its mirror for the lower bound
- `services/api/tests/db/test_capture_probe.py:137-157` status table with `EXPIRED` (F-m3) — unchanged
- `services/api/cotraining/app/snaps/processor.py:88` `MediaProcessor.run_once -> MediaReport` — already matches the new Protocol; unchanged
- `services/api/cotraining/app/retention/tick.py:167`, `tests/test_tick.py:596,729` — other `run_once` methods of unrelated Protocols; unchanged
- `services/api/cotraining/composition.py` wiring of `WarmMedia(processor, wakeup=...)` — passes a `MediaProcessor`; still type-checks; unchanged

## Simplest Version Considered

The smallest change is one new probe test for the lower bound and the `-> MediaReport` annotation. This plan adds the split of the half-open test into one-sided cases (required by F-m4), the removal of `_count` (required by F-m5, since with a typed report the branch is dead), the fake's annotation (mypy strict fails without it), and negative controls (the task says the test must fail if the bound is deleted, which only a run with the bound deleted shows).

## Implementation Checklist

### [ ] Phase 1: Probe tests (F-M3, F-m4)

<!-- parallelizable: true -->

- [ ] Step 1.1: Add `test_an_earlier_moments_pair_does_not_count_for_the_next_one` to `services/api/tests/db/test_capture_probe.py`, directly after `test_the_next_moments_pair_does_not_count_for_this_one` (line 166). Body: `a, _b, session, _theirs = await _started(rig)`; `(first, first_at), (second, second_at), *_rest = await _moments(rig, session)`; `assert second_at - first_at > SPAN` (the pair sits outside the second moment's span only if the gap exceeds it); `await _pair(rig, a, session, first_at + SECOND)`; `assert await _probe(rig).captured(second) is False`; `assert await _probe(rig).captured(first) is True`.
  - Why: F-M3 / RT30 (task; research §Implementation impact): only `uploaded_at >= fire_at` rejects this pair for `second`, since `first_at + 2s < second_at + SPAN`
  - Success: the case passes on the unmodified tree; with `captures.py` line `"AND s.uploaded_at >= m.fire_at "` deleted it fails on `captured(second) is False` (Step 3.2)
  - Validation: `COTRAINING_TEST_DB_PORT=<port> uv run --frozen pytest tests/db/test_capture_probe.py -k earlier_moments` (in `services/api`)
- [ ] Step 1.2: Replace `test_a_pair_before_fire_at_or_at_the_span_end_is_not_captured` (`test_capture_probe.py:119-127`) with three tests, each its own function so each gets a fresh `rig` (fresh database) and no earlier rows leak:
  - `test_a_back_at_the_span_end_is_not_captured`: front at `fire_at + SECOND`, back at `fire_at + SPAN`; assert `captured(moment) is False`
  - `test_a_front_before_fire_at_is_not_captured`: front at `fire_at - SECOND`, back at `fire_at + SECOND`; assert `captured(moment) is False`
  - `test_a_pair_at_fire_at_and_just_before_the_span_end_is_captured`: front at `fire_at`, back at `fire_at + SPAN - SECOND`; assert `captured(moment) is True` (keep the comment "the span is half-open: fire_at counts")
  - Why: F-m4 / RT31 (task; research §Implementation impact): each case moves one side only, so `<` made `<=` fails the first and a deleted lower bound fails the second
  - Success: all three pass on the unmodified tree; negative controls in Step 3.2 and 3.3 fail the named case
  - Validation: `COTRAINING_TEST_DB_PORT=<port> uv run --frozen pytest tests/db/test_capture_probe.py`

### [ ] Phase 2: Typed media report (F-m5)

<!-- parallelizable: true -->

- [ ] Step 2.1: In `services/api/cotraining/app/snaps/warm.py`: add `from cotraining.app.snaps.processor import MediaReport`; change `MediaRun.run_once` (line 51) to `async def run_once(self) -> MediaReport: ...`; delete `_count` (lines 58-60); in `_run` (lines 126-129) use `if report.errors:` and `elif report.retried:`, comments kept.
  - Why: F-m5 / RT46 (task); research §Implementation impact: `processor.py` does not import `warm`, so no cycle
  - Success: `grep -n "_count\|getattr" services/api/cotraining/app/snaps/warm.py` prints nothing; mypy strict passes
  - Validation: `uv run --frozen mypy` and `uv run --frozen pytest tests/app/test_warm_media.py` (in `services/api`)
- [ ] Step 2.2: In `services/api/tests/app/test_warm_media.py:41` change `async def run_once(self) -> object:` to `-> MediaReport:` (`MediaReport` is already imported, line 13).
  - Why: mypy strict would flag the fake against the new Protocol (research §Implementation impact)
  - Success: `uv run --frozen mypy` exits 0; the re-wake tests (`test_warm_media.py:152,187,197,206,216`) pass unchanged
  - Validation: `uv run --frozen pytest tests/app/test_warm_media.py`

### [ ] Phase 3: Negative controls and confirmation

<!-- parallelizable: false -->

- [ ] Step 3.1: Start a throwaway `postgres:16.16` container on 127.0.0.1 at a free port (e.g. 4793), synthetic data only, not compose project `cotraining`; record its name and port in the changes log.
  - Why: research §Open Decisions (tests/db is skipped without a database; David's deploy session may use compose)
  - Success: `COTRAINING_TEST_DB_PORT=<port> uv run --frozen pytest tests/db/test_capture_probe.py` collects and runs, not skips, every case
  - Validation: the pytest summary shows passed, 0 skipped
- [ ] Step 3.2: Negative control A: record `git hash-object services/api/cotraining/adapters/db/captures.py`; delete the line `"AND s.uploaded_at >= m.fire_at "`; run the probe tests; expect `test_an_earlier_moments_pair_does_not_count_for_the_next_one` and `test_a_front_before_fire_at_is_not_captured` to fail; record every failing name; `git checkout -- services/api/cotraining/adapters/db/captures.py`; confirm the hash matches.
  - Why: task ("the test must fail if the bound is deleted"); research §Implementation impact
  - Success: both named cases fail under the control, the hash is restored
  - Validation: `COTRAINING_TEST_DB_PORT=<port> uv run --frozen pytest tests/db/test_capture_probe.py` (expected red), then `git hash-object` equal
- [ ] Step 3.3: Negative control B: change `"AND s.uploaded_at < m.fire_at + "` to `<=` in `captures.py`; run the probe tests; expect `test_a_back_at_the_span_end_is_not_captured` to fail; restore with `git checkout --`, confirm by hash.
  - Why: F-m4 ("an inclusive span end would fail it")
  - Success: the named case fails under the control, the hash is restored
  - Validation: as Step 3.2
- [ ] Step 3.4: Confirm round 3's fixes without editing them: F-M1 (`warm.py` `process` returns at once, `settle(until)` abandons at `until`; `service.py` `MomentPass.run_once` calls `settle(deadline)`), F-M2 (`_run` / `_abandon` re-wake; `test_warm_media.py:152,187,197,206,216`), F-m1 (`adapters/azure/config.py:46` `credential(environ)`; `composition.py:167`), F-m2 (`test_moment_service.py:1052`), F-m3 (`test_capture_probe.py` `EXPIRED` row). Run `uv run --frozen pytest tests/app/test_warm_media.py tests/app/test_moment_service.py tests/test_composition.py` and the probe file; list each fix with its file:line and test in the changes log. If one is missing, fix it and say so.
  - Why: task ("confirm ... present and tested; fix any that are not"); research §Confirmation of round 3's fixes
  - Success: each of the five has a cited line and a passing test
  - Validation: the pytest command above exits 0

### [ ] Phase 4: DECISIONS line

<!-- parallelizable: false -->

- [ ] Step 4.1: Add item 23 to `docs/DECISIONS.md` after item 22 of `## W14a decisions (slice wp4-media-pipeline, 2026-12-31)`, one line: `23. **Rework round 4** (slice wp4-media-pipeline-r4, 2027-01-01): round 3's review findings closed: each probe time bound has a one-sided Postgres test shown to fail when the bound is deleted or the span end made inclusive (F-M3 / RT30, F-m4 / RT31), and `MediaRun.run_once` returns `MediaReport`, so the duck-typed `_count` is gone (F-m5 / RT46); F-M1, F-M2, F-m1 to F-m3 confirmed unchanged.`
  - Why: task ("Record round 4 in one line in the slice's DECISIONS section")
  - Success: `grep -n "Rework round 4" docs/DECISIONS.md` prints one line, numbered 23, inside the W14a section
  - Validation: `grep -n "^23\. \*\*Rework round 4" docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run project-wide validation with the slice staged
  - Commands: stage the four edited files beside round 3's staged work (`git -C C:/dev/af-wt/wp4-media-pipeline-r4 add <file>`, no commit), then run `node scripts/check.mjs` from the worktree root; then `COTRAINING_TEST_DB_PORT=<port> uv run --frozen pytest tests/db` in `services/api` (the fast check skips it); remove the throwaway container afterwards
  - On a failure only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load: wait, rerun up to 12 times, note each retry in the changes log (task)
- [ ] Step 5.2: Fix minor issues inline (ruff format, lint, a type annotation)
- [ ] Step 5.3: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `node scripts/check.mjs` exits 0 — Command: `node scripts/check.mjs` (worktree root) — Traces to: task Verification
- The probe suite passes on a real Postgres — Command: `COTRAINING_TEST_DB_PORT=<port> uv run --frozen pytest tests/db/test_capture_probe.py` — Traces to: F-M3, F-m4
- Lower-bound deletion fails the two lower-bound cases — Command: Step 3.2 — Traces to: F-M3
- Inclusive span end fails the span-end case — Command: Step 3.3 — Traces to: F-m4
- No duck-typing in warm.py — Command: `grep -cE "_count|getattr" services/api/cotraining/app/snaps/warm.py` prints 0 — Traces to: F-m5
- The whole database suite passes — Command: `COTRAINING_TEST_DB_PORT=<port> uv run --frozen pytest tests/db` — Traces to: research §Open Decisions
- Settings count unchanged at 136 — Command: `uv run --frozen pytest tests/test_settings.py` — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The changes log lists each negative control with the failing test names and the restored hash — How to verify: read the log's verification section — Traces to: F-M3, F-m4
- Only the four files in "Files this plan touches" (modify) changed, nothing under `apps/` or `scripts/spikes/` — How to verify: `git -C C:/dev/af-wt/wp4-media-pipeline-r4 status --short` against bf2f5fb plus round 3's staged set — Traces to: task Bounds

## Testing

Characterisation: the existing probe cases (inside span, one side, other session, status table, next moment's pair, `ct_api` 42501) and `test_warm_media.py` re-wake cases stay and must pass unchanged before and after. New: one lower-bound case (F-M3) and three one-sided boundary cases replacing the combined one (F-m4). Negative controls: deleted lower bound (Step 3.2), inclusive upper bound (Step 3.3), each restored with `git checkout --` and checked by hash. Suites: `tests/db` on a throwaway Postgres, `tests/app`, mypy strict and ruff through `check.mjs`.

Why it was not caught: N/A - change; review RT30/RT31 found the tests non-decisive, and this round makes them decisive.

## Falsifiable Verification

- The F-M3 case makes the lower bound decisive. Fails when: with the `>= m.fire_at` line deleted, `test_an_earlier_moments_pair_does_not_count_for_the_next_one` still passes
- The span end is exclusive and tested on one side. Fails when: with `<` made `<=`, `test_a_back_at_the_span_end_is_not_captured` still passes
- `fire_at` itself counts. Fails when: `test_a_pair_at_fire_at_and_just_before_the_span_end_is_captured` fails on the unmodified tree
- The warm run reads a typed report. Fails when: `mypy` reports an error in `warm.py` or `test_warm_media.py`, or `grep -cE "_count|getattr" warm.py` prints non-zero
- Nothing else regressed. Fails when: `node scripts/check.mjs` exits non-zero after the allowed retries, or `pytest tests/db` reports a failure

## Bug Class and Guard

N/A - change: test and typing rework, not a bug fix; the new decisive tests are themselves the guard for the probe's bounds.

## Risks

- The gap between the first two moments is not larger than `SPAN` in some seed — Mitigation: the new case asserts `second_at - first_at > SPAN` first, so a failure names the premise rather than passing silently; `capture_span` stays below `snap_min_gap_minutes` (`tests/domain/test_snaps.py`)
- A negative-control edit left in place — Mitigation: restore by `git checkout --` and compare `git hash-object` before and after (memory "verify the verification step")
- The throwaway Postgres collides with David's deploy session — Mitigation: a container name and port outside compose project `cotraining`; removed at the end
- `check.mjs` flakes under the parallel wave W16b's load — Mitigation: the retry rule of the task, each retry logged

## Open Decisions (resolve before implementing)

- Where `tests/db` runs — Recommended: a throwaway `postgres:16.16` on 127.0.0.1 at a free port (e.g. 4793), as round 3 did; assumed because nobody can be asked. Impact if deferred: the probe cases are skipped by the fast check and the negative controls cannot run.

## Out of Scope

- Binding `snaps.moment_id` (RT38) — Reason: a grants revision, David's; DECISIONS W14a item 22
- One queue token path (RT16, RT37) — Reason: waits for S-2's hosted VERIFY
- `SnapService.complete`-to-probe round trip (RT15), outbox-row test (RT14), span-below-min-gap validator (RT33) — Reason: noted, not filed this round
- Any change to `captures.py` SQL, migration 0016, settings, infra or dependencies — Reason: task Bounds; the SQL is correct (research §Selected Approach)
- `apps/`, `scripts/spikes/` — Reason: task Bounds; W16b owns `apps/mobile`
