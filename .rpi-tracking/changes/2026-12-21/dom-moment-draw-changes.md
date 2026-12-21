<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: implement:dom-moment-draw -->
# Changes: dom-moment-draw (the pure AC-4.6 moment draw)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-moment-draw-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended, af-implementer in `/wf-wave`; no subagent, one context)

Repository: external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/dom-moment-draw`, branch `run/dom-moment-draw` at `50b18a6`. Commands come from the worktree's `CLAUDE.md` "Commands". Nothing committed, pushed or deployed; no cloud call; nothing in the platform repository edited.

## Summary

Added `cotraining.domain.moment_draw`: `draw_moments(source, started_at, planned_minutes, settings)` draws the AC-4.6 snap moments as `fire_at` instants (ADR-01) from an injected `randbelow` source. It draws a count uniformly from `[snaps_per_session_min, snaps_per_session_max]` and clamps it to what the session fits. It places the moments with the shift construction, which is uniform over valid placements, makes a fixed number of random calls and works to the second. Both edge margins and the minimum gap are inclusive. When the session cannot fit the minimum count, the function raises `SessionTooShort` before any random call. Its message carries only counts. The W0 exemplar `snap_window.py` was absorbed (W0 decision 10): `window_end`/`in_window` moved unchanged into the new module, and their seven tests moved into the new test file. The tests were written first. The red run is recorded below. They include a seeded 10 000-draw property test over two settings objects. The negative control on the gap rule failed as expected, and the file was restored byte for byte (sha256 equal). `node scripts/check.mjs` exits 0 (14/14 steps).

**Rework 2** (review `.rpi-tracking/reviews/2026-12-21/dom-moment-draw-review.md`, Needs Rework: F-M1 major, F-m1 to F-m4 minor, plus note RT4). Placement is now a `count`-subset of `range(slack + count)` drawn without replacement (Floyd's algorithm) and shifted, which is exactly uniform over valid placements, so the docstring and W2 decision 4 are true (F-m2). `started_at` is normalised to UTC before any arithmetic (F-m1). Three tests were added first and run red: one moment must take every second of a one-minute slack, both margins included; two moments must reach both margins and sit exactly one gap apart at the uniform rate; and a synthetic zone with a spring-forward jump must keep the rules in absolute time (F-M1, F-m3). Six negative controls are recorded, each restored with an equal sha256 (F-m4). `node scripts/check.mjs` exits 0 (14/14, pytest 151 passed).

## Changes

### Added

- `services/api/cotraining/domain/moment_draw.py`: `RandomBelow` protocol, `SessionTooShort`, `draw_moments`, plus `_require_aware`, `window_end`, `in_window` absorbed from `snap_window.py`
- `services/api/tests/domain/test_moment_draw.py`: the 10 000-draw property test (defaults and a wide settings object), boundary, short-session, refusal, refusal-before-random, determinism and argument-validation tests, plus the seven absorbed window tests (22 tests)

### Modified

- `services/api/cotraining/domain/moment_draw.py` (rework 2): placement by Floyd's subset draw and shift, `started_at` normalised to UTC, docstring updated
- `services/api/tests/domain/test_moment_draw.py` (rework 2): `_offsets_seconds` helper, three new tests (single-moment spread, two-moment margins and uniformity, synthetic spring-forward zone); 25 tests
- `services/api/AGENTS.md`: Overview line 5, "has one exemplar domain function" becomes "has its first domain module, `cotraining.domain.moment_draw` (the AC-4.6 moment draw and the AC-4.7 capture window)"
- `docs/DECISIONS.md`: new section `## W2 decisions (slice dom-moment-draw, 2026-12-21)` with seven items (absorb, count clamp, inclusive bounds, shift construction, refusal exception, local protocol, two-settings property test), inserted after the W1b section and before `## David's decisions`. Rework 2: item 4 reworded to the exact construction, items 8 (UTC normalisation) and 9 (placement tests and negative controls) added
- `services/api/AGENTS.md` (rework 2): Overview line 5 no longer says "In W0" for a list that includes a W2 module (RT4)

### Removed

- `services/api/cotraining/domain/snap_window.py`: absorbed into `moment_draw.py` (W0 decision 10)
- `services/api/tests/domain/test_snap_window.py`: its seven tests moved into `test_moment_draw.py`

Not changed: `services/api/cotraining/domain/__init__.py` (a docstring only, with no `snap_window` re-export), `settings.py`, `pyproject.toml`, `uv.lock`, `scripts/check.mjs`, `tools/scan_allowlist.py` (no `snap_window` entry existed).

## Validation

### Phase 1: Environment and baseline

- `uv sync --project services/api && npm ci`: pass (exit 0)
- `uv run --directory services/api pytest`: pass, 133 passed (baseline)
- `node scripts/check.mjs`: pass, exit 0, "all 14 steps ok (--fast)" (baseline, before any edit)

### Phase 2: Tests first (red)

- `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q`: fail, as intended: `ModuleNotFoundError: No module named 'cotraining.domain.moment_draw'`, "Interrupted: 1 error during collection"

### Phase 3: The domain module (green)

- `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q`: pass, 22 passed
- `uv run --directory services/api python -m tools.scan`: pass, "scan: clean (clock/random guard and literal scan)"
- `uv run --directory services/api mypy`: pass, "Success: no issues found in 30 source files" (`SeededRandom` accepted as `RandomBelow`)

### Phase 4: Retire snap_window and record the decisions

- `git grep -n snap_window -- services/api | grep -v snap_window_seconds`: no output
- `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q -k "window or naive"`: pass, 8 passed (the seven window tests plus the `naive` case of the validation test)
- `grep -c "## W2 decisions (slice dom-moment-draw, 2026-12-21)" docs/DECISIONS.md`: 1
- `grep -n exemplar services/api/AGENTS.md`: no output

### Phase 5: Project-wide validation

- `uv run --directory services/api pytest`: pass, 148 passed (133 - 7 removed + 22 new)
- Negative control (Step 5.2): sha256 before `11293a3db135fa4a048c99f7e6a653f5227d03b7aecdf4df95e0c92b8bb067fe`. Edited `(u + i * gap_s)` to `(u + i * (gap_s - 1))` and confirmed by grep at line 92. `pytest -k ten_thousand` failed in both parametrisations with `AssertionError: gap rule broken` at `tests\domain\test_moment_draw.py:50`. Reversed the edit. sha256 after is `11293a3db135fa4a048c99f7e6a653f5227d03b7aecdf4df95e0c92b8bb067fe` (equal). File re-run: 22 passed.
- `uv run --directory services/api ruff check`: first run failed on E501 (the `ids=` list in the new test file, 114 > 100) and `ruff format --check` wanted the same reformat. Fixed with `ruff format tests/domain/test_moment_draw.py` (minor, Step 5.4). The re-run gave "All checks passed!".
- `node scripts/check.mjs`: pass, exit 0. Secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck and mobile test were all ok: "all 14 steps ok (--fast)".

### Rework 2: validation

- Red first: with the three new tests and the round 1 code, `uv run --directory services/api pytest tests/domain/test_moment_draw.py -q` failed 2: `test_two_moments_reach_both_margins_and_are_uniform_over_placements` ("placement is not uniform": 150 pairs exactly one gap apart, expected about 323) and `test_non_utc_start_keeps_the_rules_in_absolute_time` (moments not in UTC). The single-moment spread test passed on round 1 code, as it should: that code did spread a single moment; it fails on the offset mutants below.
- Green: same command after the code change, 25 passed.
- Negative controls (F-m4), run by a scratchpad script that patches `cotraining/domain/moment_draw.py` in place, runs the test file and writes the original bytes back. sha256 before `1daa0dd7088da44091d28fe3f24e5c224173c6af54e3b4d51a860d7cb2a6ca72`, after every control the same (equal):
  - offset pinned to zero (`(c - i + i * gap_s)` to `(i * gap_s)`, the review's RT1 mutant): fail, the single-moment spread test and the two-moment test
  - offset capped one second short of the slack (the review's RT7 mutant): fail, the same two tests
  - end margin dropped from the span (`- margin - margin` to `- margin`): fail, both parametrisations of the 10 000-draw test (`moments[-1] <= end - margin`), the two placement tests, the spring-forward test and the boundary and refusal tests
  - round 1's construction (sorted independent draws, with replacement): fail, only the two-moment uniformity test
  - UTC normalisation removed (`start = started_at`): fail, only the spring-forward test
  - gap one second short (`i * gap_s` to `i * (gap_s - 1)`, the task's gap control re-run on the new code): fail, both parametrisations of the 10 000-draw test ("gap rule broken"), the two-moment test and the boundary tests
- `node scripts/check.mjs`: pass, "all 14 steps ok (--fast)"; ruff check, ruff format, mypy (strict) and the scan clean; pytest 151 passed (148 + 3); mobile 79 passed.

### Manual verification (pending human)

- The negative control actually broke and actually restored the gap rule. How to verify: read the recorded failing output (gap assertion) and the two equal sha256 values above. Status: **pending human verification**
- The refusal and the module never expose an instant. How to verify: read `SessionTooShort.__init__` and every `raise` in `moment_draw.py`. No message should format a `datetime`. Status: **pending human verification**

## Rework 2

Work list: the open findings of `.rpi-tracking/reviews/2026-12-21/dom-moment-draw-review.md` (round 2). No path dirty at start was restored, reverted or deleted.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT6) | `services/api/tests/domain/test_moment_draw.py` | Two seeded 10 000-draw placement tests: a single moment takes every second of its slack, two moments reach both margins and spread; the offset-zero mutant fails both |
| F-m1 (RT2) | `services/api/cotraining/domain/moment_draw.py`, `services/api/tests/domain/test_moment_draw.py`, `docs/DECISIONS.md` | `started_at.astimezone(UTC)` first; moments are UTC. Test with a synthetic spring-forward `tzinfo` (no tzdata needed), 200 seeds, rules checked in UTC and equal to the UTC-start draw. W2 decision 8 |
| F-m2 (RT3, RT9) | `services/api/cotraining/domain/moment_draw.py`, `docs/DECISIONS.md` | Made the claim true rather than rewording it: Floyd's subset draw without replacement, still a fixed number of random calls (`1 + count`). Docstring and W2 decision 4 describe it. The two-moment test tells it apart from round 1's construction |
| F-m3 (RT7) | `services/api/tests/domain/test_moment_draw.py` | Both placement tests assert that the end margin is reached exactly; the cap-short mutant fails both |
| F-m4 (RT8) | this log | Six negative controls recorded under Rework 2: validation |
| RT4 (note) | `services/api/AGENTS.md` | Overview sentence reworded to the current state |

Not addressed, as the review marks them notes and not findings: RT5/RT13 (draw-then-clamp, W2 decision 2), RT10/RT12 (W2 decision 3, David's SPEC question), RT14, RT15, RT16, RT11.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `uv sync` + `npm ci` exit 0 |
| Step 1.2 | `[x]` | baseline 133 passed; check exit 0, 14/14 |
| Step 2.1 | `[x]` | `tests/domain/test_moment_draw.py` created |
| Step 2.2 | `[x]` | `_assert_valid` helper |
| Step 2.3 | `[x]` | 10 000-draw test, two settings objects (see deviation 1) |
| Step 2.4 | `[x]` | boundary, short-session, refusal, no-random refusal, determinism, validation tests |
| Step 2.5 | `[x]` | seven window tests copied, import changed only |
| Step 2.6 | `[x]` | red run recorded (ModuleNotFoundError) |
| Step 3.1 | `[x]` | `moment_draw.py`: `RandomBelow`, `SessionTooShort` |
| Step 3.2 | `[x]` | `_require_aware`, `window_end`, `in_window` moved unchanged |
| Step 3.3 | `[x]` | `draw_moments` per steps 1-6; scan clean |
| Step 4.1 | `[x]` | `snap_window.py` and its test deleted; `__init__.py` unchanged |
| Step 4.2 | `[x]` | seven window tests pass |
| Step 4.3 | `[x]` | `services/api/AGENTS.md:5` |
| Step 4.4 | `[x]` | `docs/DECISIONS.md` W2 section, seven items |
| Step 5.1 | `[x]` | 22 / 148 passed |
| Step 5.2 | `[x]` | negative control failed on the gap, restored with equal sha256 |
| Step 5.3 | `[x]` | `node scripts/check.mjs` exit 0 |
| Step 5.4 | `[x]` | ruff format on the new test file |
| Step 5.5 | `[x]` | nothing beyond minor; no pre-existing failure |
| Rework 2: F-M1, F-m3 (added) | `[x]` | placement tests, see `## Rework 2` |
| Rework 2: F-m1 (added) | `[x]` | UTC normalisation and its test |
| Rework 2: F-m2 (added) | `[x]` | exact-uniform construction |
| Rework 2: F-m4 (added) | `[x]` | six negative controls |
| Rework 2: RT4 (added) | `[x]` | `services/api/AGENTS.md:5` |

## Additional or Deviating Changes

- The "every count occurred" assertion in the 10 000-draw test collects counts over every draw whose session fits `snaps_per_session_max`, not only over draws at the single longest session (240 minutes).
  - Reason: with the wide settings (6 counts), the longest session gets only about 42 of the 10 000 draws. Pooling every session that fits `max` covers the same claim (every count from `min` to `max` occurs when nothing clamps) without depending on a lucky seed.
  - Trace: Step 2.3
- `_first_fit(s)` was added as a test helper. It finds the smallest planned length that fits `min` for each settings object.
  - Reason: Step 2.3 needs "the smallest session that fits `min`" per settings object, and the plan named no way to compute it.
  - Trace: Step 2.3
- The refusal test also asserts `":" not in message` and the exception's `fits`/`minimum` attributes, on top of the plan's `"2026" not in message`.
  - Reason: the plan asked for "no `:`-formatted time". These assertions make that check explicit.
  - Trace: Step 2.4
- The W2 decisions section sits before `## David's decisions`, not at the end of the file. That keeps the W-sections in order. It has a seventh item on the two-settings property test, in place of the plan's item 7 ("nothing deployed"), which went into the intro line as the W1b section does.
  - Reason: the existing layout of the file and the existing intro pattern.
  - Trace: Step 4.4

- Rework 2 changed the placement construction instead of rewording its claim (F-m2 offered both).
  - Reason: an exact uniform draw costs the same number of random calls and keeps the docstring and W2 decision 4 honest; the seeded test pins it.
  - Trace: rework 2, F-m2
- Rework 2's spring-forward test uses a synthetic `tzinfo` subclass in the test file, not `zoneinfo`.
  - Reason: this Windows Python has no tzdata (the review hit `ZoneInfoNotFoundError`), and adding `tzdata` would be a new dependency, which the task forbids.
  - Trace: rework 2, F-m1

## Blockers

None. The slice is complete. W2 decision 3 (the 15-minute minimum session gives two fixed moments) is open for David to decide. It does not block this slice.

## Release Summary

Six files affected in `C:/dev/cotraining` (worktree `C:/dev/af-wt/dom-moment-draw`): two added (`services/api/cotraining/domain/moment_draw.py`, `services/api/tests/domain/test_moment_draw.py`), two modified (`services/api/AGENTS.md`, `docs/DECISIONS.md`), two deleted (`snap_window.py`, `test_snap_window.py`). The domain is pure: no I/O, clock, queue or camera, and no new dependency (`pyproject.toml`/`uv.lock` unchanged). Nothing is wired: the Start route, the `fire_at` column, the scheduler and the mapping of `SessionTooShort` to a response belong to `wp4-session-start-draw`. Nothing to deploy. W2 decision 3 is open for David: the 15-minute minimum session draws two fixed instants, at 5 and 10 minutes, so it has no randomness. The main session owns the commit; on the client repo, the merge is David's (A10).

After rework 2 the same six files are affected; `moment_draw.py` now returns UTC instants whatever zone `started_at` carries, and placement is exactly uniform. Follow-up, not this slice: `window_end`/`in_window` keep wall-clock arithmetic in a non-UTC zone (review §Discovered during review).
