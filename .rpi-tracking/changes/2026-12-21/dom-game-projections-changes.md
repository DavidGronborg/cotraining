<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: implement:dom-game-projections -->
# Changes: dom-game-projections (XP, levels, reliability and badges as pure folds)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-game-projections-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended; nobody could be asked)

Repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/dom-game-projections`, branch `run/dom-game-projections`, base `4440ada`. Commands came from the repository's `CLAUDE.md` and `services/api/AGENTS.md`. Nothing in the platform repository was edited. No commit was made; this slice's source files are staged (`git add`), as the task's verification requires. The `Agent` tool was not available to this stage, so the work ran in one context. Provenance: `rpi-implement` and `rpi-conventions` (v1.1.11, e98bc35f780e) as loaded match `SKILLS.lock.json`; `fabrik-data` was preloaded but not run, because its condition (`schemaChange`) does not hold: the slice adds settings keys and pure modules, no database schema.

## Summary

The slice adds four pure modules under `services/api/cotraining/domain/`: `game_facts.py` (the input facts and their `(at, seq)` ordering), `xp.py` (pact XP per the Brief's XP table and `level_for`, level N at `100 x N^1.5` XP, exact integer arithmetic; AC-6.1), `reliability.py` (verified over resolved planned sessions in the rolling `reliability_window_weeks` window, a floored integer 0 to 100; AC-6.2) and `badges.py` (the five Brief badges, each awarded once per owner on its trigger; AC-6.3). Every number comes from 14 new settings keys in one contiguous block of `cotraining.settings`. Every fold deduplicates its input and orders by `(at, seq)` (weeks by `week_start`), so folding twice, in any order or with every fact replayed again gives the same result. D8 holds: a manual check-in (verified with zero snaps) is a verified session for every rule. Tests were written red first, with hand-written expectations from the Brief; `docs/DECISIONS.md` gains the W3 section with 15 items.

Rework round 2 (review `.rpi-tracking/reviews/2026-12-21/dom-game-projections-review.md`, 1 major and 4 minor findings, all fixed): `level_for` reads the exponent from its decimal text, so a non-dyadic `level_exponent` such as 1.3 no longer hangs (F-M1); the streak run resets on a gap between closed weeks (F-m1); every fold now reads `game_facts.resolved`, one fact per subject with the later by `(at, seq)` winning, so XP, reliability and badges settle a conflict the same way (F-m2); conflicts are tested in both arrival orders (F-m3); badge thresholds and the reliability scale are tested through non-default `Settings`, with a negative control each for reliability and badges (F-m4). 24 tests added (907 passed in the full suite).

## Changes

### Added

- `services/api/cotraining/domain/game_facts.py` — `SessionVerifiedFact`, `SessionMissedFact`, `WeekClosedFact`, `PactCompletedFact` (frozen, slotted, kw_only; each with `seq` and an `at` property), the `GameFact` alias and `ordered()` (distinct facts in `(at, seq)` order, `repr` as the final tie-break); round 2 adds `Subject`, `subject()` and `resolved()` (one fact per subject, the later by `(at, seq)`).
- `services/api/cotraining/domain/xp.py` — `XpKind`, `XpEntry`, `PactXp`, `level_for(xp, settings)`, `fold_xp(events, settings) -> Mapping[str, PactXp]` (read-only mapping).
- `services/api/cotraining/domain/reliability.py` — `reliability(events, user_id, as_of, settings) -> int`.
- `services/api/cotraining/domain/badges.py` — `Badge`, `BadgeOwner`, `BadgeAward`, `fold_badges(events, settings) -> frozenset[BadgeAward]`.
- `services/api/tests/domain/game_samples.py` — synthetic fact builders (`pact-demo-1`, `pact-demo-2`, `user-synthetic-a/b/c`, fixed UTC instants in December 2026). Not a test module.
- `services/api/tests/domain/test_game_xp.py` — AC-6.1: level boundaries, every XP row, auto-approval, D8, rescue, perfect week, completion, per-pact attribution, duplicate credit (25 tests).
- `services/api/tests/domain/test_game_reliability.py` — AC-6.2: empty, 75, floored 66, 0, window edges, rescue, auto and D8, other users, window from settings, duplicates (11 tests).
- `services/api/tests/domain/test_game_badges.py` — AC-6.3: each badge's trigger, non-trigger and once-only cases (19 tests).
- `services/api/tests/domain/test_game_replay.py` — one fixed 51-fact history; hand-written XP total 588 and level 3 for `pact-demo-1`, reliability (100, 76, 83), the badge set; each fold equal twice, reversed, rotated three ways, interleaved and replayed twice (28 tests).

### Modified

- `services/api/cotraining/settings.py` — one added block of 14 keys before `# --- Operational (W0)`, each with a Brief or AC source comment; no line removed.
- `services/api/tests/test_settings.py` — 14 `EXPECTED` rows in one block before `# Operational (W0)`; key count 40 to 54.
- `docs/DECISIONS.md` — new section `## W3 decisions (slice dom-game-projections, 2026-12-21)` (items 1 to 15) directly before `## David's decisions`.

### Removed

- None.

## Validation

### Phase 1: Environment and baseline

- `uv sync --project services/api` — pass (exit 0).
- `npm ci` — pass (exit 0).
- `uv run --directory services/api pytest` (unchanged tree) — pass: 786 passed, 59 skipped (database tests skip: compose Postgres not running).

### Phase 2: Settings block

- Step 2.1 red: `pytest tests/test_settings.py -q` — fail as intended: `test_exactly_the_expected_keys` and the 14 new `test_each_key_has_its_type_and_default[...]` cases.
- Step 2.2: `pytest tests/test_settings.py -q` — pass; `python -m tools.scan` — pass (`scan: clean`); `git diff --stat settings.py` — 16 insertions, 0 deletions.

### Phase 3: Facts and XP

- Step 3.3 red: `pytest tests/domain/test_game_xp.py` — fail as intended (collection error: `cotraining.domain.xp` missing).
- Step 3.4: `pytest tests/domain/test_game_xp.py` — pass (25); `python -m tools.scan` — pass; `mypy` — pass after typing two test lists as `list[GameFact]`.

### Phase 4: Reliability

- Step 4.1 red: `pytest tests/domain/test_game_reliability.py` — fail as intended (`ModuleNotFoundError: cotraining.domain.reliability`).
- Step 4.2: `pytest tests/domain/test_game_reliability.py tests/domain/test_game_xp.py` — pass (36); scan — pass; mypy — pass.

### Phase 5: Badges

- Step 5.1 red: `pytest tests/domain/test_game_badges.py` — fail as intended (`ModuleNotFoundError: cotraining.domain.badges`).
- Step 5.2: `pytest tests/domain/test_game_badges.py` — pass (19); scan — pass; mypy — pass.

### Phase 6: Replay properties

- `pytest tests/domain/test_game_replay.py` — first run 27 passed, 1 failed: the shape test's hand count was 52 and the history holds 51 (36 + 15; a counting slip in the test, not the fold). Corrected to 51; pass (28). The hand-written totals (588, level 3; reliability 100, 76, 83; six badge awards) passed on the first run.

### Phase 7: Decisions record

- `grep -c "W3 decisions (slice dom-game-projections, 2026-12-21)" docs/DECISIONS.md` — 1.

### Phase 8: Project-wide validation

- `uv run --directory services/api ruff check` — pass after `ruff check --fix` sorted the import blocks of the four test files (I001).
- `uv run --directory services/api ruff format --check` — pass (78 files already formatted).
- `uv run --directory services/api mypy` — pass (75 source files).
- `uv run --directory services/api pytest` — pass: 883 passed, 59 skipped (baseline 786 + 97 new: 14 settings cases + 83 game tests).
- `uv run --directory services/api python -m tools.scan` — pass (`scan: clean (clock/random guard and literal scan)`).
- Negative control (Step 8.2): `xp_session_verified` set to 11 in `settings.py` → `pytest tests/domain/test_game_xp.py`: 10 failed, 15 passed. Restored to 10 by edit (`git diff -U0` shows `xp_session_verified: int = 10`) → `pytest tests/domain/test_game_xp.py tests/test_settings.py`: 84 passed.
- Step 8.3: the 12 slice files staged with `git -C C:/dev/af-wt/dom-game-projections add <paths>` (no commit); `node scripts/check.mjs` — exit 0, `check: all 14 steps ok (--fast)` (secret scan 289 files 0 findings, infra verify ok, pytest 883 passed, mobile 206 passed).

### Rework 2: validation

- Red on the round-1 modules (index copies of the four domain modules put in place, then the round-2 files copied back and compared with `cmp`): `pytest tests/domain/test_game_reliability.py tests/domain/test_game_badges.py tests/domain/test_game_xp.py -k "not non_dyadic and not configured_exponent"` — 5 failed (the two gap tests, verified-then-missed for badges and for XP, the re-closed week for XP); `timeout 20 uv run python -c "...level_for(247, Settings(level_exponent=1.3))"` — exit 124 (did not finish).
- Green on round 2: the five game and settings test files — 166 passed.
- Negative control, reliability: `reliability_scale` set to 99 in `settings.py` → `pytest tests/domain/test_game_reliability.py`: 9 failed, 5 passed. Restored to 100 (`git diff --quiet cotraining/settings.py` against the staged file: no difference).
- Negative control, badges: `badge_streak_weeks` set to 9 → `pytest tests/domain/test_game_badges.py`: 8 failed, 18 passed. Restored to 10 (`git diff --quiet`: no difference).
- `uv run ruff check` — pass after wrapping two docstring lines (E501); `uv run ruff format --check` — pass after `ruff format tests/domain/test_game_badges.py`; `uv run mypy` — pass (75 source files); `uv run python -m tools.scan` — pass (`scan: clean`).
- The eight round-2 files staged with `git -C <worktree> add` (no commit); `node scripts/check.mjs` — exit 0, `check: all 14 steps ok (--fast)`; pytest 907 passed, 59 skipped (883 + 24 new); mobile 206 passed.

### Manual verification (pending human)

- The decisions taken unattended read correctly against the Brief — How to verify: David reads `## W3 decisions (slice dom-game-projections, 2026-12-21)` in `docs/DECISIONS.md` — Status: **pending human verification**
- The slow-verifier penalty gap (decision 6) is accepted as a gap for now — How to verify: David confirms or orders a slice — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | uv sync, npm ci; baseline 786 passed, 59 skipped |
| Step 2.1 | `[x]` | `tests/test_settings.py`; red recorded |
| Step 2.2 | `[x]` | `cotraining/settings.py`; one block, scan clean |
| Step 3.1 | `[x]` | `cotraining/domain/game_facts.py` (also holds `ordered()`, see deviations) |
| Step 3.2 | `[x]` | `tests/domain/game_samples.py` |
| Step 3.3 | `[x]` | `tests/domain/test_game_xp.py`; red recorded |
| Step 3.4 | `[x]` | `cotraining/domain/xp.py` |
| Step 4.1 | `[x]` | `tests/domain/test_game_reliability.py`; red recorded |
| Step 4.2 | `[x]` | `cotraining/domain/reliability.py` |
| Step 5.1 | `[x]` | `tests/domain/test_game_badges.py`; red recorded |
| Step 5.2 | `[x]` | `cotraining/domain/badges.py` |
| Step 6.1 | `[x]` | `tests/domain/test_game_replay.py` (51 facts) |
| Step 7.1 | `[x]` | `docs/DECISIONS.md` W3 section, 15 items |
| Step 8.1 | `[x]` | ruff, format, mypy, pytest, scan all pass |
| Step 8.2 | `[x]` | negative control red (10 failed) then green (84 passed) |
| Step 8.3 | `[x]` | files staged; `node scripts/check.mjs` exit 0 |
| Step 8.4 | `[x]` | import order fixed with `ruff check --fix`; mypy list annotations |
| Step 8.5 | `[x]` | nothing beyond minor arose; no scan or allowlist change |
| Rework 2: F-M1 (added) | `[x]` | `xp.py` exponent from decimal text; tests for 1.3 and 1.6 |
| Rework 2: F-m1 (added) | `[x]` | `badges.py` gap resets the run; two tests |
| Rework 2: F-m2 (added) | `[x]` | `game_facts.resolved` read by all three folds |
| Rework 2: F-m3 (added) | `[x]` | conflict tests in both arrival orders |
| Rework 2: F-m4 (added) | `[x]` | non-default `Settings` tests; reliability and badge negative controls |

## Additional or Deviating Changes

- `ordered()` (dedupe and sort by `(at, seq, repr)`) lives in `game_facts.py`, shared by the three folds, rather than inside `xp.py`.
  - Reason: reliability and badges need the same order-independent ordering; one copy.
  - Trace: Steps 3.1, 3.4, 4.2, 5.2.
- `fold_xp` applies facts in `(at, seq)` order and keeps the first entry per `(pact, kind, subject)`; `reliability` lets the later fact by `(at, seq)` win per session id; `fold_badges` keeps the later `WeekClosedFact` per `(pact, week_start)`.
  - Reason: the plan asks for duplicate- and order-independence; these make conflicting facts for one key resolve the same way in every input order (decision 13).
  - Round 2 (review F-m2): replaced by one rule for all three folds, `game_facts.resolved` (the later fact per subject by `(at, seq)` wins); XP no longer keeps the first.
  - Trace: Steps 3.4, 4.2, 5.2.
- The replay history holds 51 facts (plan: "about 60"), and asserts the badge set and the three reliability scores by hand as well as the XP total.
  - Reason: 51 covers every listed case (rescues, an auto-approval, a manual check-in, 10 succeeded weeks, a failed week, a completion); the extra hand values make each fold's equality non-vacuous.
  - Trace: Step 6.1.
- The DECISIONS section has 15 items (14 open decisions plus the settings-keys item, per Step 7.1); item 14 records the facts-not-events choice and item 6 the slow-verifier gap. Brief references are given by section name, not line number, in DECISIONS.
  - Trace: Step 7.1.
- Three new files were written with CRLF line endings by the Windows tooling; git normalises them to LF in the index (warning at `git add`). No content effect.
  - Trace: out-of-band.
- `services/api/AGENTS.md` overview was not updated (plan Out of Scope: outside the task's file ownership).

## Blockers

- None.

## Rework 2

Work list: the open findings of `.rpi-tracking/reviews/2026-12-21/dom-game-projections-review.md` (F-M1, F-m1 to F-m4). The review's NOTE items (RT8 no default case in `_entries`, RT10 missed rescue fact, RT9/14/15 the key count at union, RT17, RT19, RT20) are not findings and were left as they are. No path dirty at the start was restored or reverted; every edit below addresses a listed finding.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 | `services/api/cotraining/domain/xp.py`, `services/api/tests/domain/test_game_xp.py`, `docs/DECISIONS.md` (item 2) | `Fraction(str(settings.level_exponent))`: 1.3 is 13/10, 1.6 is 8/5. New tests: hand-computed boundaries for 1.3 (246/247, 417/418, 1995/1996) and 1.6 (303/304, 579/580) and a fold at 1.3. On the round-1 module the 1.3 call did not finish (`timeout 20` exit 124). DECISIONS records that the exponent is set with few decimal places. |
| F-m1 | `services/api/cotraining/domain/badges.py`, `services/api/tests/domain/test_game_badges.py`, `docs/DECISIONS.md` (item 12) | The run resets when two closed weeks are not `timedelta(weeks=1)` apart (1 is an allowed literal). Tests: 9 weeks, a gap, 1 week gives nothing; 5 weeks, a gap, 10 weeks awards on the tenth after the gap. Both failed on the round-1 module. |
| F-m2 | `services/api/cotraining/domain/game_facts.py`, `xp.py`, `reliability.py`, `badges.py`, `docs/DECISIONS.md` (items 5, 13) | One rule: `resolved()` keeps one fact per subject (session id; pact week; pact completion), the later by `(at, seq)`, and all three folds read it. XP no longer keeps the first fact; badges ignore a session whose later fact is missed. |
| F-m3 | `services/api/tests/domain/test_game_xp.py`, `test_game_reliability.py`, `test_game_badges.py` | Verified then later missed and missed then later verified, each in both arrival orders, for XP and reliability; verified then missed for the first-verified badge; a perfect week re-closed failed for XP (both orders, and the reverse seq) and for the streak badge. The XP and badge cases failed on the round-1 modules; the reliability cases passed there (reliability already let the later fact win) and now pin it. |
| F-m4 | `services/api/tests/domain/test_game_reliability.py`, `test_game_badges.py` | `Settings(reliability_scale=10)` (7 and 10), `Settings(badge_streak_weeks=3)`, `Settings(badge_verifications_given=2)`, `Settings(badge_pact_weeks=6)`. Negative controls recorded under Validation, Rework 2. |

## Release Summary

Round 2 changed 8 of them (4 domain modules, 3 test files, `docs/DECISIONS.md`); `settings.py`, `tests/test_settings.py`, `game_samples.py` and `test_game_replay.py` are unchanged since round 1. Behaviour change for the reviewer: XP now lets the later fact for a subject win, as reliability and badges do. 12 files: 9 added (4 domain modules, 1 test helper, 4 test files), 3 modified (`settings.py`, `tests/test_settings.py`, `docs/DECISIONS.md`); staged, not committed. No dependency, migration, schema, route or contract change; nothing deploys. New settings defaults 30, 100 and 1.5 join the literal-scan set for every module under `cotraining/`: the union review should run `python -m tools.scan` with the sibling `dom-week-close-streak-verdict` merged in. Expected merge points with the sibling: `docs/DECISIONS.md` (both insert a section before `## David's decisions`) and, if the sibling adds settings keys, the count line in `tests/test_settings.py` (54 plus its keys). The folds are not yet wired: an `app` slice must map stored events and state to the fact types and write the projection tables (AC-6.6).
