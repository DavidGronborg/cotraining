<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: plan:dom-game-projections -->
# Implementation Plan: dom-game-projections (XP, levels, reliability and badges as pure folds)

**Research:** `.rpi-tracking/research/2026-12-21/dom-game-projections-research.md`
**Date:** 2026-12-21
**Task kind:** change - adds pure game projections to the landed domain and settings (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "game numbers hard-coded in code or kept as mutable counters that drift from the Brief" goes down because every XP, level, reliability and badge number becomes a settings key under the AC-X1 literal scan, and every projection is a replay-checked pure fold with order- and duplicate-independence tests

Repository: `C:/dev/cotraining`, worktree `C:/dev/af-wt/dom-game-projections`, branch `run/dom-game-projections` at `4440ada`. Paths below are relative to the worktree; `services/api/` paths are written in full. The platform delivery record (`C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`) is read only. Commands come from the repository's `CLAUDE.md` and `services/api/AGENTS.md`.

Run note (unattended): nobody could be asked. Every open decision below is taken on its recommendation for the build and recorded in `docs/DECISIONS.md`; the plan gate (af-gate) lets David override any of them. The `Agent` tool was not available to this stage; the plan was written in one context.

## Overview

Add four pure modules under `services/api/cotraining/domain/` (`game_facts.py`, `xp.py`, `reliability.py`, `badges.py`) that fold an event sequence into pact XP and level (AC-6.1), a user's reliability score (AC-6.2) and the five Brief badges (AC-6.3), with every number in one new settings block, tests per AC with hand-written expectations, and a W3 decisions section.

## Objectives

### User Requirements

- "build it in parallel so we finish faster" — Source: the user request relayed by the harness. This slice runs beside `dom-week-close-streak-verdict`; its files are kept disjoint from that slice's (see Risks).
- XP per the Brief's XP table, where proof submitted means a verified session — Source: task; SPEC AC-6.1 (`SPEC.md:187`), `BRIEF.md:75-82`.
- Level N needs `100 x N^1.5` XP — Source: task; AC-6.1, `BRIEF.md:69`.
- Reliability is verified over planned sessions in a rolling `reliability_window_weeks` window, an integer 0 to 100 — Source: task; AC-6.2 (`SPEC.md:188`).
- Each of the five Brief badges is awarded once, on its trigger — Source: task; AC-6.3 (`SPEC.md:189`), `BRIEF.md:71`.
- All values come from `cotraining.settings` — Source: task; AC-6.1, AC-X1 (`SPEC.md:104`).
- Folds take an ordered event sequence and return the projection state; folding twice or in replayed order gives the same result — Source: task; AC-6.6 (`SPEC.md:192`), `BRIEF.md:84`.
- D8: a manually checked-in session (verified with zero snaps) counts as a verified session, recorded in DECISIONS — Source: task; cotraining-D8.
- File ownership: new domain modules and tests, one contiguous settings block, a `W3 decisions (slice dom-game-projections, 2026-12-21)` section; no edit to landed domain modules — Source: task.
- Verification: `node scripts/check.mjs` exits 0 with this slice's files staged; tests per AC with expectations independent of the module's tables; negative control on one XP value — Source: task.

### Derived Objectives

- Fold inputs are a closed set of small frozen fact dataclasses, because the landed state-machine events lack owner, pact, `is_rescue`, `due_at` and the submit and start instants — Derived from: research §Evidence (`planned_session.py:182-237`), §Alternatives A.
- Folds are order-independent and duplicate-independent, not merely deterministic for one order, because `domain_events.seq` has gaps and is not commit order (W2 decision 9 of `wp2-event-store-roles`, `docs/DECISIONS.md`) — Derived from: research §Selected Approach and DECISIONS.
- Level computed with exact integer arithmetic from `Fraction(settings.level_exponent)` — Derived from: research §Level arithmetic, §Alternatives D.
- `services/api/tests/test_settings.py` gains the new keys and count, or the settings test fails — Derived from: research §Evidence (`tests/test_settings.py:15-68`).

## Root Cause and Fix

N/A - change, not a bug: the slice adds projections that do not exist yet.

## Context

### Files this plan touches

- `services/api/cotraining/settings.py` — modify: one contiguous block of 14 new keys at the end of `Settings`, before the `Operational (W0)` block.
- `services/api/tests/test_settings.py` — modify: one contiguous block of 14 `EXPECTED` rows before `# Operational (W0)`, and the count assertion `40` becomes `54` with its comment.
- `services/api/cotraining/domain/game_facts.py` — add: the fact types.
- `services/api/cotraining/domain/xp.py` — add: `level_for`, `fold_xp`.
- `services/api/cotraining/domain/reliability.py` — add: `reliability`.
- `services/api/cotraining/domain/badges.py` — add: `fold_badges`.
- `services/api/tests/domain/game_samples.py` — add: synthetic fact builders shared by the four test files (not a test module).
- `services/api/tests/domain/test_game_xp.py` — add: AC-6.1 tests.
- `services/api/tests/domain/test_game_reliability.py` — add: AC-6.2 tests.
- `services/api/tests/domain/test_game_badges.py` — add: AC-6.3 tests.
- `services/api/tests/domain/test_game_replay.py` — add: order, duplicate and twice-folded equality for all three folds.
- `docs/DECISIONS.md` — modify: new section `## W3 decisions (slice dom-game-projections, 2026-12-21)` inserted directly before `## David's decisions`.
- Read-only references: `services/api/cotraining/domain/pact_week.py`, `planned_session.py`, `pact.py`; `services/api/tools/scan.py`, `tools/scan_allowlist.py`; `services/api/tests/domain/test_pact_week.py`; `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`; platform `delivery/cotraining/BRIEF.md`, `SPEC.md`.

### Standards to follow

- `services/api/AGENTS.md` Boundaries — `cotraining.domain` is pure: no I/O, clock, random or framework import; numbers arrive in a `Settings` argument.
- `services/api/AGENTS.md` Conventions — test first, run red, then the code; synthetic names only (`user-synthetic-a`, `pact-demo-1`).
- AC-X1 literal scan (`services/api/tools/scan.py:169-205`) — no int or float literal under `cotraining/` equal to a settings default except 0, 1 and -1; after this slice 2, 3, 4, 5, 10, 20, 25, 30, 50, 100 and 1.5 are all defaults. Arithmetic uses `Fraction`, floor division and settings fields only.
- Module shape of `services/api/cotraining/domain/pact_week.py:1-70` — module docstring citing SPEC ids and decisions, `from __future__ import annotations`, `@dataclass(frozen=True, slots=True, kw_only=True)`, `StrEnum` kinds.
- Settings shape of `services/api/cotraining/settings.py:50-107` — one key per line, typed, with a source comment; a commented block header.
- DECISIONS sections: numbered items, each marked as taken unattended on the plan's recommendation (`docs/DECISIONS.md` W2 sections).
- ruff, ruff format and mypy `--strict` as configured in `services/api/pyproject.toml`.

### External dependencies

- Python 3.12 standard library only: `dataclasses`, `datetime`, `enum`, `fractions`, `collections.abc`. No new dependency; `hypothesis` is the sibling slice's addition to `pyproject.toml` and this slice does not use it.
- Toolchain per `CLAUDE.md`: `uv sync --project services/api` and `npm ci` before `node scripts/check.mjs`; `infra/verify.mjs` inside the check needs the Bicep CLI.

## Adjacent Code

- `services/api/cotraining/domain/planned_session.py:182-237` — the landed session events (`SessionVerified(by=None)` is auto-approval). Not changed (task forbids it); the facts carry what the folds need, and a later `app` mapper joins events and state into facts.
- `services/api/cotraining/domain/pact.py:201-213` — `PactCompleted` versus `PactEnded`. Not changed; `PactCompletedFact` stands for a pact completed at full length.
- `services/api/cotraining/domain/pact_week.py:41-66` — `WeekOutcome` comes from the caller that counted the week (the sibling slice). Not changed and not imported; `WeekClosedFact.succeeded` is a plain bool so this slice does not depend on the sibling's unlanded modules.
- Sibling `dom-week-close-streak-verdict` (`week_close.py`, `streak.py`, `verdict.py`) — computes the live streak count and `streak_state`. Not read or imported; the 10-week streak badge counts consecutive succeeded closed weeks itself (decision 12 below).
- `services/api/cotraining/settings.py:111-126` `settings_default_values()` — picks up the new keys by itself; no change.
- `services/api/tools/scan_allowlist.py` — no change expected: the folds need no literal but 0 and 1.

## Simplest Version Considered

The smallest version is one `game.py` with three functions over the landed events and literal numbers. It fails the requirements: the landed events lack the fields the rules need (research §Alternatives A), literals fail AC-X1, and one combined state couples three projections with different owners (research §Alternatives B). This plan adds, over the smallest version that does meet them: a shared fact module (needed for the fields), 14 flat settings keys (needed for AC-X1 and AC-6.1 "from config"), and a replay test file (needed for the "folding twice or in replayed order" requirement). Nothing else: no `game.py` facade, no projection tables, no mapper, no streak-state logic.

## Implementation Checklist

### [ ] Phase 1: Environment and baseline

<!-- parallelizable: false -->

- [ ] Step 1.1: Install the toolchain in the fresh worktree: `uv sync --project services/api` and `npm ci` from the worktree root.
  - Why: task ("The worktree is fresh: install what CLAUDE.md says"); `CLAUDE.md` Commands.
  - Success: both exit 0.
  - Validation: `uv run --directory services/api pytest -q` exits 0 on the unchanged tree (baseline count recorded in the changes log).

### [ ] Phase 2: Settings block

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/tests/test_settings.py`, insert one contiguous block of `EXPECTED` rows directly before the `# Operational (W0)` comment, headed `# BRIEF Gamification: game projections (E6-1 to E6-3)`, with these rows: `xp_session_verified (int, 10)`, `xp_fast_proof_bonus (int, 5)`, `fast_proof_minutes (int, 30)`, `xp_verification_given (int, 3)`, `fast_verification_hours (int, 2)`, `xp_rescue_session (int, 20)`, `xp_perfect_week (int, 25)`, `xp_pact_completed (int, 100)`, `level_xp_base (int, 100)`, `level_exponent (float, 1.5)`, `reliability_scale (int, 100)`, `badge_pact_weeks (int, 4)`, `badge_streak_weeks (int, 10)`, `badge_verifications_given (int, 50)`. Change `assert len(names) == 40  # 39 spec keys + job_heartbeat_seconds` to `== 54` with the comment `# 39 spec keys + 14 game keys + job_heartbeat_seconds`.
  - Why: research §Proposed settings keys; §Evidence `tests/test_settings.py:15-68`; test first.
  - Success: `uv run --directory services/api pytest tests/test_settings.py -q` fails (red) naming the missing keys; red output recorded in the changes log.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q`
- [ ] Step 2.2: In `services/api/cotraining/settings.py`, insert the 14 keys as one contiguous block directly before `# --- Operational (W0)`, headed `# --- BRIEF Gamification: game projections (E6-1 to E6-3; SPEC AC-6.1 to AC-6.3) ---`, same names, types and defaults as Step 2.1, each with a source comment: `BRIEF:77` session verified; `BRIEF:78` fast-proof bonus and its 30 minutes; `BRIEF:79` verification XP and its 2 hours; `BRIEF:80` rescue; `BRIEF:81` perfect week; `BRIEF:82` pact completed; `BRIEF:69, AC-6.1` level base and exponent; `AC-6.2` reliability scale ("integer 0 to 100"); `BRIEF:71` the three badge thresholds. `reliability_window_weeks` stays where it is (it exists).
  - Why: task (settings keys in one contiguous block); research §Proposed settings keys; AC-X1.
  - Success: `tests/test_settings.py` passes; `git diff services/api/cotraining/settings.py` shows one added hunk and no removed line.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q` and `uv run --directory services/api python -m tools.scan` (exit 0: no landed file holds a literal 30, 100 or 1.5).

### [ ] Phase 3: Facts and XP (AC-6.1)

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/cotraining/domain/game_facts.py`: module docstring citing AC-6.1 to AC-6.3, AC-6.6, cotraining-D8 and the reason facts exist (research §Evidence `planned_session.py:182-237`). Frozen, slotted, kw_only dataclasses, each with `seq: int` and ids as `str`, instants as aware `datetime`:
  - `SessionVerifiedFact`: `seq`, `pact_id`, `session_id`, `owner_id`, `verifier_id: str | None` (`None` = auto-approval, AC-5.3), `is_rescue: bool`, `due_at: datetime` (the planned slot start; for a rescue the instant it was planned), `started_at`, `submitted_at`, `verified_at`, `snap_count: int` (carried, never read: D8).
  - `SessionMissedFact`: `seq`, `pact_id`, `session_id`, `owner_id`, `due_at`, `missed_at`.
  - `WeekClosedFact`: `seq`, `pact_id`, `week_start: date`, `closed_at: datetime`, `succeeded: bool`, `rescue_count: int`.
  - `PactCompletedFact`: `seq`, `pact_id`, `length_weeks: int`, `completed_at`.
  - `GameFact` type alias: the union of the four.
  - Each fact class exposes a read-only `at` property returning its instant (`verified_at`, `missed_at`, `closed_at`, `completed_at`) so folds order by `(at, seq)`.
  - Why: research §Selected Approach (`game_facts.py`), with `pact_id` added to the session facts because XP is pact-owned (`BRIEF.md:69`) and the research list lacked it; `SessionPlannedFact` dropped (decision 5 counts only resolved sessions, so verified and missed facts suffice).
  - Success: module imports; `mypy` clean on it.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.2: Add `services/api/tests/domain/game_samples.py`: builder functions `verified(...)`, `missed(...)`, `week_closed(...)`, `pact_completed(...)` with keyword defaults (synthetic ids `pact-demo-1`, `user-synthetic-a`, `user-synthetic-b`, fixed aware UTC datetimes in December 2026) so tests state only what matters.
  - Why: pattern `tests/domain/machine_samples.py`; `services/api/AGENTS.md` (synthetic names).
  - Success: imported by the test files below.
  - Validation: `uv run --directory services/api ruff check`
- [ ] Step 3.3: Add `services/api/tests/domain/test_game_xp.py` (red first). Every expected number is written by hand in the test from the Brief table, never read from `DEFAULTS` or from `xp.py`; tests pass `DEFAULTS` as the settings argument. Cases:
  - `level_for`: 0 and 99 give 0; 100 gives 1; 282 gives 1; 283 gives 2; 799 gives 3; 800 gives 4; 2699 gives 8; 2700 gives 9 (research §Level arithmetic).
  - A verified session started 31 minutes after `due_at`, verified by the partner 3 hours after submit: pact total 10.
  - Started exactly 30 minutes after `due_at`: total 15 (10 + 5); started before `due_at`: 15.
  - Verified by the partner exactly 2 hours after submit: total 13 (10 + 3), and the entry's `earned_by` is the verifier; 2 hours and 1 second: 10.
  - Auto-approved (`verifier_id=None`) within 2 hours: 10, no verification entry (decision 9).
  - Manual check-in, `snap_count=0`, otherwise as the 15 case: 15 (D8, decision 1).
  - Rescue session verified: 30 (10 + 20), no fast-proof bonus even when started at `due_at` (decision 10).
  - Week closed succeeded with `rescue_count=0`: 25; succeeded with 1 rescue: 0; failed: 0.
  - `PactCompletedFact`: 100.
  - Missed session: 0.
  - Two pacts: XP lands on each fact's own pact only.
  - A pact reaching 100 XP has level 1 in the returned state.
  - Why: AC-6.1; task ("tests per AC with expectations independent of the module's tables").
  - Success: red run (import error or failures) recorded in the changes log.
  - Validation: `uv run --directory services/api pytest tests/domain/test_game_xp.py -q`
- [ ] Step 3.4: Add `services/api/cotraining/domain/xp.py`:
  - `class XpKind(StrEnum)`: `session_verified`, `fast_proof`, `verification_given`, `rescue_session`, `perfect_week`, `pact_completed`.
  - `XpEntry` (frozen, slotted, kw_only): `kind: XpKind`, `subject_id: str` (session id, `f"{pact_id}:{week_start.isoformat()}"` for a week, pact id for completion), `xp: int`, `earned_by: str | None` (session owner, verifier, or `None` for pact-level entries).
  - `PactXp`: `pact_id`, `total: int`, `level: int`, `entries: tuple[XpEntry, ...]` sorted by `(kind, subject_id)`.
  - `level_for(xp: int, settings: Settings) -> int`: `e = Fraction(settings.level_exponent)`; the largest `n >= 0` such that `settings.level_xp_base ** e.denominator * n ** e.numerator <= xp ** e.denominator` (no literal but 0 and 1; loop `n` upward from 0).
  - `fold_xp(events: Iterable[GameFact], settings: Settings) -> Mapping[str, PactXp]`: build a dict keyed by `(pact_id, kind, subject_id)`, so a repeated fact credits once; rules: verified session → `xp_session_verified`; not rescue and `started_at <= due_at + timedelta(minutes=fast_proof_minutes)` → `xp_fast_proof_bonus`; `verifier_id` not `None` and `verified_at - submitted_at <= timedelta(hours=fast_verification_hours)` → `xp_verification_given`; `is_rescue` → `xp_rescue_session`; `WeekClosedFact` with `succeeded` and `rescue_count == 0` → `xp_perfect_week`; `PactCompletedFact` → `xp_pact_completed`; `SessionMissedFact` → nothing. Return a read-only mapping (`types.MappingProxyType` over a dict built in sorted pact order) of `PactXp`.
  - Module docstring cites AC-6.1, `BRIEF.md:69-82`, D8, and decisions 1, 7 to 10.
  - Why: research §Selected Approach (`xp.py`), §Level arithmetic, §Open Decisions 7 to 9; decision 8 below for the start instant.
  - Success: `test_game_xp.py` passes; `python -m tools.scan` exits 0.
  - Validation: `uv run --directory services/api pytest tests/domain/test_game_xp.py -q` and `uv run --directory services/api python -m tools.scan`

### [ ] Phase 4: Reliability (AC-6.2)

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `services/api/tests/domain/test_game_reliability.py` (red first), hand-written expectations, `as_of` a fixed aware instant, settings `DEFAULTS` (window 8 weeks):
  - No session for the user: 100 (decision 3).
  - 3 verified, 1 missed in the window: 75. 2 verified, 1 missed: 66 (floor, decision 4). 0 verified, 2 missed: 0.
  - A session due 8 weeks and 1 second before `as_of` is outside; one due exactly 8 weeks before is outside and one due 1 second later inside (window `(as_of - 8 weeks, as_of]`, decision 5); one due after `as_of` is ignored.
  - A rescue session verified for the user does not enter numerator or denominator; the partner's missed session that it rescued still lowers the partner's score (`BRIEF.md:50`).
  - Auto-approved verified session counts as verified; manual check-in with `snap_count=0` counts as verified (D8).
  - Another user's sessions do not change the score.
  - With `Settings(reliability_window_weeks=1)` a session due 2 weeks back drops out (window read from settings).
  - Why: AC-6.2; research §Open Decisions 3 to 5.
  - Success: red run recorded.
  - Validation: `uv run --directory services/api pytest tests/domain/test_game_reliability.py -q`
- [ ] Step 4.2: Add `services/api/cotraining/domain/reliability.py`: `reliability(events: Iterable[GameFact], user_id: str, as_of: datetime, settings: Settings) -> int`. Keep `SessionVerifiedFact` (not rescue) and `SessionMissedFact` whose `owner_id == user_id` and `as_of - timedelta(weeks=settings.reliability_window_weeks) < due_at <= as_of`; collect them in a dict keyed by `session_id` (a duplicate counts once; if one session id has both a verified and a missed fact, the fact with the larger `(at, seq)` wins). `planned = len(...)`; `verified = count of verified`; return `settings.reliability_scale` when `planned == 0`, else `verified * settings.reliability_scale // planned`. Docstring cites AC-6.2, `BRIEF.md:50,70`, D8, decisions 3 to 6.
  - Why: research §Selected Approach (`reliability.py`), §Open Decisions 3 to 5.
  - Success: `test_game_reliability.py` passes; scan exits 0.
  - Validation: `uv run --directory services/api pytest tests/domain/test_game_reliability.py -q` and `uv run --directory services/api python -m tools.scan`

### [ ] Phase 5: Badges (AC-6.3)

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/tests/domain/test_game_badges.py` (red first), hand-written thresholds in the tests (4, 10, 50), settings `DEFAULTS`:
  - `first_verified_session`: user badge for the session owner, awarded at the earliest verified fact by `(verified_at, seq)`; a second verified session awards nothing more; a manual check-in with zero snaps triggers it (D8); a missed session does not.
  - `first_rescue`: pact badge on the first verified rescue session in the pact; a second rescue awards nothing more.
  - `pact_completed_4_weeks`: pact badge on `PactCompletedFact(length_weeks=4)` and on `length_weeks=8`; none on `length_weeks=3`.
  - `streak_10_weeks`: pact badge when 10 consecutive closed weeks (ordered by `week_start`) succeeded, awarded on the 10th week's fact; 9 succeeded, 1 failed, 9 succeeded: none; 9, failed, 10: awarded on the last; 20 succeeded: awarded once, on week 10.
  - `verifications_given_50`: user badge for the verifier on the 50th distinct session verified by that user (any speed), at that fact; 49: none; 50 including one auto-approval: none (auto-approval gives no verification, decision 9).
  - Every badge appears at most once per owner in the result (AC-6.3).
  - Why: AC-6.3; `BRIEF.md:71`; research §Open Decisions 9 to 11.
  - Success: red run recorded.
  - Validation: `uv run --directory services/api pytest tests/domain/test_game_badges.py -q`
- [ ] Step 5.2: Add `services/api/cotraining/domain/badges.py`:
  - `class Badge(StrEnum)`: `first_verified_session`, `pact_completed_4_weeks`, `streak_10_weeks`, `first_rescue`, `verifications_given_50` (the five Brief badges; the values name the Brief milestone, the thresholds come from settings).
  - `class BadgeOwner(StrEnum)`: `pact`, `user`.
  - `BadgeAward` (frozen, slotted, kw_only): `badge`, `owner_kind`, `owner_id`, `at: datetime`, `seq: int`.
  - `fold_badges(events: Iterable[GameFact], settings: Settings) -> frozenset[BadgeAward]`: deduplicate the input (`set`), sort once by `(at, seq)`, then apply the triggers of Step 5.1: first verified per owner; first verified rescue per pact; first `PactCompletedFact` per pact with `length_weeks >= settings.badge_pact_weeks`; per pact, closed weeks deduplicated by `week_start` and sorted by it, a run counter reset on a failed week, award at the first week where the run reaches `settings.badge_streak_weeks`; per verifier, distinct session ids with `verifier_id` not `None`, award at the fact where the count reaches `settings.badge_verifications_given`. Each `(badge, owner_kind, owner_id)` is awarded once.
  - Docstring cites AC-6.3, `BRIEF.md:71`, D8, decisions 9 to 12.
  - Why: research §Selected Approach (`badges.py`), §Open Decisions 10, 11.
  - Success: `test_game_badges.py` passes; scan exits 0.
  - Validation: `uv run --directory services/api pytest tests/domain/test_game_badges.py -q` and `uv run --directory services/api python -m tools.scan`

### [ ] Phase 6: Replay properties (AC-6.6 shape)

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `services/api/tests/domain/test_game_replay.py`: one fixed synthetic history (two pacts, three users, about 60 facts including rescues, an auto-approval, a manual check-in, 10 succeeded weeks, a failed week and a completion, built with `game_samples`). For each of `fold_xp`, `reliability` (two users, one `as_of`) and `fold_badges`, assert the result is equal for: the history; the history folded a second time; `reversed(history)`; three fixed rotations and an interleaving (even then odd indices); `history + history` (duplicate replay). Also assert one hand-written total for the history (the XP total and level of `pact-demo-1`) so the property cannot pass on an empty fold. Uses no `random` (fixed permutations only).
  - Why: task ("folding twice or in replayed order gives the same result"); AC-6.6; DECISIONS W2 decision 9 (`seq` not commit order).
  - Success: passes.
  - Validation: `uv run --directory services/api pytest tests/domain/test_game_replay.py -q`

### [ ] Phase 7: Decisions record

<!-- parallelizable: false -->

- [ ] Step 7.1: Insert `## W3 decisions (slice dom-game-projections, 2026-12-21)` in `docs/DECISIONS.md` directly before `## David's decisions`, with an opening line that every item was taken unattended on the plan's recommendation and that David may override, then numbered items 1 to 14 matching the `Open Decisions` list of this plan (D8 first, then each decision with its reason in one to three sentences), plus one item naming the 14 settings keys and why they are new (SPEC names none of them, AC-6.1 and AC-X1 require config values).
  - Why: task (DECISIONS section; D8 recorded); research §Conventions Observed.
  - Success: the heading exists once; `grep -c "W3 decisions (slice dom-game-projections" docs/DECISIONS.md` prints 1.
  - Validation: `grep -n "W3 decisions (slice dom-game-projections, 2026-12-21)" docs/DECISIONS.md`

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run the package checks: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest -q`, `uv run --directory services/api python -m tools.scan`.
  - Why: `CLAUDE.md` Commands; plan rule "last phase is validation".
  - Success: each exits 0; pytest count is the Step 1.1 baseline plus this slice's tests.
- [ ] Step 8.2: Negative control: edit `xp_session_verified: int = 10` to `11` in `services/api/cotraining/settings.py`, run `uv run --directory services/api pytest tests/domain/test_game_xp.py -q`, record that it fails (the hand-written totals no longer match); restore `10` with an edit (not `git checkout`, which would drop the uncommitted block) and show `uv run --directory services/api pytest tests/domain/test_game_xp.py tests/test_settings.py -q` passes and `git -C C:/dev/af-wt/dom-game-projections diff -U0 services/api/cotraining/settings.py` shows `= 10`.
  - Why: task (negative control).
  - Success: one red run and one green run recorded in the changes log.
- [ ] Step 8.3: Stage this slice's files (`git -C C:/dev/af-wt/dom-game-projections add` with the paths of `### Files this plan touches` that are added or modified; no commit) and run `node scripts/check.mjs` from the worktree root.
  - Why: task ("`node scripts/check.mjs` exits 0 with this slice's files staged"); the secret scan reads the staged diff.
  - Success: exit 0.
- [ ] Step 8.4: Fix minor issues inline (lint, format, type errors) and rerun Step 8.1 and 8.3.
- [ ] Step 8.5: For anything beyond minor (a scan hit in a landed file, a failing check unrelated to this slice such as a missing Bicep CLI): stop, record the exact output in the changes log, and hand back to Review; never weaken the scan or add an allowlist entry for a rule number.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The 14 keys exist with their types and defaults — Command: `uv run --directory services/api pytest tests/test_settings.py -q` — Traces to: task; research §Proposed settings keys.
- XP and level follow the Brief table and `100 x N^1.5` — Command: `uv run --directory services/api pytest tests/domain/test_game_xp.py -q` — Traces to: AC-6.1.
- Reliability is a floored integer 0 to 100 over the rolling window — Command: `uv run --directory services/api pytest tests/domain/test_game_reliability.py -q` — Traces to: AC-6.2.
- Each of five badges once on its trigger — Command: `uv run --directory services/api pytest tests/domain/test_game_badges.py -q` — Traces to: AC-6.3.
- Folds are equal twice, reversed, permuted and duplicated — Command: `uv run --directory services/api pytest tests/domain/test_game_replay.py -q` — Traces to: task; AC-6.6.
- No literal rule number and no clock or random in the domain — Command: `uv run --directory services/api python -m tools.scan` — Traces to: AC-X1, AC-X4.
- The whole verification passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task.
- Negative control fails on a changed XP value — Command: Step 8.2 sequence — Traces to: task.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The decisions taken unattended read correctly against the Brief — How to verify: David reads the `W3 decisions (slice dom-game-projections, 2026-12-21)` section of `docs/DECISIONS.md` at the plan or review gate — Traces to: task (D8 recorded); research §Open Decisions.
- The slow-verifier penalty gap (decision 6) is accepted as a gap for now — How to verify: David confirms or orders a slice — Traces to: research §Open Decisions 6.

## Testing

Test first per `services/api/AGENTS.md`: each test file is written and run red before its module (Steps 2.1, 3.3, 4.1, 5.1), and the red output is recorded in the changes log. There is no existing behaviour to characterise: the modules are new, and the only changed existing behaviour is the settings key set, pinned by `tests/test_settings.py` before `settings.py` changes. Expectations are hand-written numbers from the Brief (10, 15, 13, 30, 25, 100, level boundaries, 75, 66), never computed from `DEFAULTS` or the modules, so a wrong table fails. The suites run through `uv run --directory services/api pytest` and the whole chain through `node scripts/check.mjs`. Negative control: Step 8.2 (one XP value changed in settings makes `test_game_xp.py` fail). The replay file asserts one concrete total so equality cannot pass vacuously.

Why it was not caught: N/A - change, not a bug.

## Falsifiable Verification

- XP and level follow the Brief from config. Fails when: `pytest tests/domain/test_game_xp.py` reports a failed case, or still passes after `xp_session_verified` is set to 11 in Step 8.2.
- Reliability is verified over planned resolved sessions in the window, floored, 100 with no sessions. Fails when: `pytest tests/domain/test_game_reliability.py` reports a failure (for example 67 instead of 66, or a session due exactly 8 weeks back counted).
- Each badge is awarded once on its trigger. Fails when: `pytest tests/domain/test_game_badges.py` reports a failure, or a result holds two awards with the same `(badge, owner_kind, owner_id)`.
- The folds are order- and duplicate-independent. Fails when: `pytest tests/domain/test_game_replay.py` reports an inequality for any permutation or for `history + history`.
- The domain stays pure and literal-free. Fails when: `python -m tools.scan` prints a `LIT001` or clock/random finding.
- The slice passes the repository's verification. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - change, not a bug: no defect class is fixed, so no class count or guard decision applies.

## Risks

- The new defaults 30, 100 and 1.5 become forbidden literals under `cotraining/`, also in the sibling slice's unlanded modules — Mitigation: Step 2.2 runs the scan on this tree; the union review runs `python -m tools.scan` on both slices together, and a hit there is fixed in the sibling's code by reading settings, never by an allowlist entry.
- Shared files with the sibling `dom-week-close-streak-verdict`: both add a section to `docs/DECISIONS.md` before `## David's decisions`, and both add files under `cotraining/domain/` and `tests/domain/` (disjoint names). The sibling's research adds no settings key, so `settings.py` and `tests/test_settings.py` are expected to be this slice's alone; it adds `hypothesis` to `pyproject.toml`/`uv.lock`, which this slice does not touch — Mitigation: insert the DECISIONS section as one contiguous block; the union integration keeps both sections; if the sibling does add keys, the count line in `tests/test_settings.py` is resolved by hand to 54 plus its keys.
- The 10-week streak badge counts consecutive succeeded weeks itself, a second copy of the streak rule beside the sibling's `streak.py` — Mitigation: decision 12; the rule here is the Brief's one-line rule (+1 on a succeeded week, reset on a failed one) over closed weeks only; a later slice can switch the badge to the sibling's counter once both land.
- `node scripts/check.mjs` runs `infra/verify.mjs`, which needs the Bicep CLI — Mitigation: if it is missing, Step 8.5 records the output and the package checks of Step 8.1 as evidence; Implement never edits the check.
- The facts carry fields a later `app` mapper must fill correctly (`is_rescue`, `due_at`, `started_at`, `length_weeks`) — Mitigation: out of scope here; the fact docstrings state each field's meaning and source.
- Restoring the negative control with `git checkout` would revert the whole uncommitted settings block — Mitigation: Step 8.2 restores by edit and checks the diff.

## Open Decisions (resolve before implementing)

Each is taken on its recommendation for the build (nobody could be asked) and recorded in `docs/DECISIONS.md`; David may override at the plan gate.

1. D8: a manual check-in (verified with zero snaps) is a verified session for every XP, reliability and badge rule — Recommended: yes; no fold reads `snap_count`. Impact if deferred: none; the task states it.
2. Level at under 100 XP — Recommended: level 0 (largest N with its requirement met). Impact if deferred: the UI label of a new pact.
3. Reliability with no resolved planned session in the window — Recommended: 100 (no penalty without evidence; AC-6.2 requires an integer, so not `None`). Impact if deferred: profile and invite show an undefined score.
4. Reliability rounding — Recommended: floor (`verified * scale // planned`); never overstates, needs no literal. Impact if deferred: off-by-one against a half-up reading.
5. Reliability window and denominator — Recommended: `due_at` in `(as_of - reliability_window_weeks weeks, as_of]`; only resolved sessions (verified or missed), so a session in progress does not lower the score; rescue sessions excluded (extra, not planned: AC-5.6); auto-approved counts as verified. Impact if deferred: scores move while a session is live.
6. Slow-verifier reliability penalty (AC-5.3, `BRIEF.md:44`) — Recommended: not modelled here; no formula exists and it would be an automated penalty; recorded as a gap for David before WP5/WP6 wire-up. Impact if deferred: slow verifiers keep their score until a slice adds the rule.
7. XP ownership — Recommended: all XP is pact XP (`BRIEF.md:69`), the level is the pact's; `earned_by` keeps per-user attribution in each entry. Impact if deferred: none for this slice.
8. Fast-proof bonus instant — Recommended: measure `started_at <= due_at + fast_proof_minutes` (the session's Start, by hand for a manual check-in), not `submitted_at`. This deviates from research open decision 8, which named `submitted_at`: under D4 a session is submitted at its end, at least `session_min_minutes` after Start, so a session of 30 minutes or more could never earn the bonus by `submitted_at`; AC-6.1's "proof submitted now means a verified session" makes the bonus a verified session that began on time. Impact if deferred: the bonus is almost never earned.
9. Auto-approval (`verifier_id is None`) earns no verification XP and does not count toward 50 verifications given — Recommended: yes; nobody gave a verification. Impact if deferred: XP for no action.
10. Rescue session XP — Recommended: a verified rescue session earns `xp_session_verified + xp_rescue_session` (each Brief row is its own XP event) and no fast-proof bonus (it has no planned slot to be early for). Impact if deferred: 20 versus 30 per rescue.
11. Badge ownership and triggers — Recommended: first verified session: user (the owner); first rescue: pact; 4-week pact completed: pact, on `PactCompletedFact` with `length_weeks >= badge_pact_weeks` (`PactCompleted` is full length; early exit is `PactEnded`); 10-week streak: pact; 50 verifications given: user (the verifier). Impact if deferred: badge tables keyed on the wrong owner.
12. 10-week streak badge source — Recommended: the badge fold counts consecutive succeeded `WeekClosedFact`s per pact by `week_start` itself, rather than importing the sibling's unlanded streak module. Impact if deferred: this slice would wait for the sibling to land.
13. Fold ordering — Recommended: folds deduplicate their input and order "first" and "Nth" by `(at, seq)` (weeks by `week_start`), so the result does not depend on the input order (W2 decision 9: `seq` is not commit order). Impact if deferred: a replay in another order could award a badge at a different event.
14. Shared files with the sibling slice — Recommended: each slice keeps its DECISIONS section and its settings block contiguous; the union integration resolves an overlap by hand; no numbers pre-agreed across worktrees. Impact if deferred: none until the union merge.

## Out of Scope

- `pact_stats` streak count and `streak_state` (AC-6.7), week close and the verdict — Reason: the sibling slice `dom-week-close-streak-verdict`.
- Forfeit ledger (AC-6.4) and the recap card (AC-6.5) — Reason: not in this slice's task.
- Projection tables, the replay command and the seeded-dataset replay of AC-6.6 — Reason: need the database and an `app` slice.
- Mapping stored `domain_events` rows to the fact types — Reason: an `app` slice joins events with session and pact state; the domain stays pure.
- Any edit to landed domain modules (`planned_session.py`, `pact.py`, `pact_week.py`, others) — Reason: the task forbids it.
- `services/api/AGENTS.md` overview — Reason: outside the task's file ownership; its overview names an example module, not an inventory, and the sibling slice may touch it too; the next app slice that wires the projections updates it.
- A slow-verifier penalty — Reason: no rule is specified (decision 6).
- `hypothesis` property tests — Reason: the dependency is the sibling's `pyproject.toml` change; fixed permutations cover the replay requirement here.
- Anything in the platform repository, any remote, cloud or secret — Reason: task and D6 bounds.
