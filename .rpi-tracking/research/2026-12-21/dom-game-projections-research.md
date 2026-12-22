<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: research:dom-game-projections -->
# Research: dom-game-projections (XP, levels, reliability and badges as pure folds)

**Commit:** 4440ada24763377be1ebf872aafde8188deaa174
**Branch:** run/dom-game-projections
**Repo:** cotraining (worktree C:/dev/af-wt/dom-game-projections of C:/dev/cotraining)
**Date:** 2026-12-21

W3 slice of the CoTraining BUILD (decisions cotraining-D6, cotraining-D8). It adds the pure game projections of SPEC WP6 E6-1 to E6-3 (AC-6.1 to AC-6.3): XP and level, reliability, and the five Brief badges, each a fold over an ordered event sequence. Streak state (AC-6.7) and week close belong to the sibling slice `dom-week-close-streak-verdict`. Paths below are relative to `services/api/` in the worktree unless prefixed `delivery/` (platform, read only: `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`). The repo's CLAUDE.md, AGENTS.md and `services/api/AGENTS.md` were read; build and test commands come from CLAUDE.md (`node scripts/check.mjs`). The worktree needs `uv sync --project services/api` (and `npm ci` for the full check) before checks run.

## Scope and Success Criteria

- Scope in: new pure modules under `cotraining/domain/` (XP and level, reliability, badges, and the input-fact types they share), their tests under `tests/domain/`, one contiguous block of new settings keys, the matching update of `tests/test_settings.py`, and a `W3 decisions (slice dom-game-projections, 2026-12-21)` section in `docs/DECISIONS.md`.
- Scope out: the `pact_stats` projection and `streak_state` (AC-6.7), week close, forfeit ledger (AC-6.4), recap (AC-6.5), the replay command and projection tables (AC-6.6, needs the database), mapping stored `domain_events` rows to fold inputs (an `app` slice), and any edit to a landed domain module.
- Assumptions:
  - Nobody can be asked; the open decisions below are taken on the recommendation and recorded in DECISIONS.
  - The fold's input is a closed set of small frozen dataclasses defined in this slice (facts), not the state-machine event classes, which lack fields the folds need (see Evidence).
  - Week-close facts (succeeded or failed, rescue count) and pact completion arrive as inputs; the sibling slice produces the verdict, and this slice does not import it.
- Success criteria for this research:
  - The planner can begin without re-investigating the XP table, the settings keys, the scan constraints or the event shapes.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dom-game-projections --repo C:/dev/af-wt/dom-game-projections` with terms `reliability`, `badge`, `game.py`, `dom-game-projections` exited 1 with 47 hits. Every hit is a tracking markdown file (research and review logs of other slices mentioning "reliability", and `wp2-event-store-roles-research.md` mentioning the slug as a wave entry), replicated across worktrees at the same commit 4440ada; none is code. The pickaxe hits are the same words in older commits' text. Disposition: unrelated or related prose, not the same change. Direct check: `cotraining/domain/` holds no game, xp, reliability or badge module, and `git -C C:/dev/cotraining branch -a --list "*game*"` shows only this slice's own branch.
- Task kind: change - STAGE-INPUT `taskKind` is `change`; the slice adds to the existing pure domain and settings.
- Premise: CONFIRMED - the task rests on four claims, each confirmed. (1) Settings carry `reliability_window_weeks = 8` and no XP, level or badge key: `cotraining/settings.py:66`, and `grep -n -i -E "xp|reliab|badge|level" cotraining/settings.py` returns only line 66. (2) The domain has no game module: directory listing at the recorded commit shows `media_asset, moment_draw, pact, pact_week, planned_session, planning_rules, snap_moment, state_machine, zone_time`. (3) The AC-X1/AC-X4 constraints exist: `tools/scan.py:169-205` fails a literal equal to any settings default, `AGENTS.md` boundaries section. (4) The XP table, level rule, reliability rule and five badges are as the task says: `delivery/cotraining/BRIEF.md:62-84`, `SPEC.md:187-189`.

## Research Questions

1. What exactly does the Brief fix (XP table, level rule, reliability, badges), and what does it leave open?
2. What must the settings change look like, given the literal scan and `tests/test_settings.py`?
3. Which inputs do the folds need, and do the landed state-machine events supply them?
4. How is "folding twice or in replayed order gives the same result" achieved and tested?
5. How is D8 (a manual check-in is a verified session) honoured?

## Selected Approach

Three small pure modules plus one shared fact module, flat settings keys, and tests whose expected values are hand-written, never read from the settings or from the module's tables.

- `cotraining/domain/game_facts.py`: frozen, slotted, kw_only input facts, each carrying `seq: int` (the event store's order key) and `at: datetime`, ids as `str`. Facts: `SessionVerifiedFact` (session_id, owner_id, partner_id, verifier_id or `None` for auto, is_rescue, due_at, submitted_at, verified_at, snap_count), `SessionMissedFact`, `SessionPlannedFact` (session_id, owner_id, due_at, is_rescue), `WeekClosedFact` (pact_id, week_start, succeeded, rescue_count), `PactCompletedFact` (pact_id, full_length: bool) and `PactActivatedFact`/length data only if the planner needs it.
- `cotraining/domain/xp.py`: `fold_xp(events, settings) -> XpState` (pact XP total, per-source ledger entries keyed by `(kind, subject_id)`, level) and `level_for(xp, settings) -> int` using exact integer arithmetic (see Evidence).
- `cotraining/domain/reliability.py`: `reliability(events, user_id, as_of, settings) -> int` over the rolling window.
- `cotraining/domain/badges.py`: `fold_badges(events, settings) -> BadgeState` (frozenset of `(owner_kind, owner_id, badge)` with the awarding event's `seq` and `at`).
- Settings: one contiguous block `# --- SPEC 6A / BRIEF Gamification: game projections (E6-1 to E6-3) ---` inside `Settings`, flat keys (keys proposed below), plus `tests/test_settings.py` updated in step (new rows in `EXPECTED`, the count assertion).

**Rationale:** The landed domain is flat functions and frozen dataclasses with settings passed as an argument (`cotraining/domain/pact_week.py:1-70`, `moment_draw.py`), and every number must live in `settings.py` or the scan fails (`tools/scan.py:187-203`). A fold over a closed fact type is the shape AC-6.6 and the Brief ("A rule change is a replay", BRIEF.md:84) require, and it keeps this slice independent of the sibling's unlanded streak module. Separate modules keep the three concerns testable per AC.

**Pattern reference:** `cotraining/domain/pact_week.py:1-70` (module docstring citing SPEC ids, frozen slotted kw_only dataclasses, `StrEnum` kinds, pure functions); `tests/domain/test_pact_week.py:1-40` (synthetic ids, fixed aware datetimes, `PINNED`-style independent expectations per W2 decision 16 of the state-machine slice).

**Implementation impact (preview, not a plan):**

- New: `cotraining/domain/game_facts.py`, `xp.py`, `reliability.py`, `badges.py`; `tests/domain/test_game_xp.py`, `test_game_reliability.py`, `test_game_badges.py`, `test_game_replay.py` (names indicative).
- Edit: `cotraining/settings.py` (one block), `tests/test_settings.py` (EXPECTED rows, key count), `docs/DECISIONS.md` (new section), `services/api/AGENTS.md` overview line naming the new modules (docs ship with code).
- No change to `tools/scan_allowlist.py` is expected: the folds need no literal other than 0 and 1.

**Proposed settings keys (all defaults from the Brief; a number appears only here):**

| Key | Default | Source |
|---|---|---|
| `xp_session_verified` | 10 | BRIEF.md:77 |
| `xp_fast_proof_bonus` | 5 | BRIEF.md:78 |
| `fast_proof_minutes` | 30 | BRIEF.md:78 |
| `xp_verification_given` | 3 | BRIEF.md:79 |
| `fast_verification_hours` | 2 | BRIEF.md:79 |
| `xp_rescue_session` | 20 | BRIEF.md:80 |
| `xp_perfect_week` | 25 | BRIEF.md:81 |
| `xp_pact_completed` | 100 | BRIEF.md:82 |
| `level_xp_base` | 100 | BRIEF.md:69-70, AC-6.1 |
| `level_exponent` | 1.5 | BRIEF.md:69-70, AC-6.1 |
| `reliability_scale` | 100 | AC-6.2 ("integer 0 to 100") |
| `badge_pact_weeks` | 4 | BRIEF.md:72 (4-week pact completed) |
| `badge_streak_weeks` | 10 | BRIEF.md:72 (10-week streak) |
| `badge_verifications_given` | 50 | BRIEF.md:71 |

## Evidence

### Codebase

- `cotraining/settings.py:66` — `reliability_window_weeks: int = 8  # BRIEF:302`, the only game-related key today; `settings.py:46-126` is a frozen slotted kw_only dataclass with a comment per key citing its source line; keys are grouped in commented blocks (`:50`, `:69`, `:83`, `:97`).
- `cotraining/settings.py:111-126` — `settings_default_values()` flattens every default; `1.5`, `100`, `10`, `5`, `3`, `20`, `25`, `30`, `2`, `4`, `50` will all become scan-forbidden literals under `cotraining/` (existing values 2, 3, 5, 20, 24, 50, 60, 90, 120 already are).
- `tools/scan.py:169-205` — `scan_literals` flags every int or float `ast.Constant` equal to a settings default unless in `ALLOWED_VALUES` (`tools/scan_allowlist.py:13-17`: only 0, 1, -1) or `ALLOWED_SITES`. Consequence: module code cannot write `2`, `3`, `100` or `1.5`. This forbids half-up rounding with `2*x`; the module must use floor division and `Fraction`/integer arithmetic fed from settings. A grep of `cotraining/` outside `settings.py` finds no existing literal equal to the new defaults (command run today, only docstring false positives).
- `tests/test_settings.py:15-62,65-68` — `EXPECTED` pins every key; `test_exactly_the_expected_keys` asserts the sorted names equal `EXPECTED` and `len(names) == 40`. Adding keys fails this test, so the slice must edit it (a contiguous block of rows, and the count). The sibling slice must edit the same lines: a merge conflict is certain on the count line and likely on the `EXPECTED` tail.
- `cotraining/domain/planned_session.py:182-237` — landed events: `SessionStarted(session_id, reproof, at)`, `SessionSubmitted(session_id, at)`, `SessionVerified(session_id, by: str | None, at)` (`by is None` is the auto-approval, AC-5.3), `SessionMissed(session_id, reason, at, dispute_reason)`, `SessionRescued(session_id, at)`. None carries owner, partner, `is_rescue`, `due_at`, the submit instant or snap count; state has `owner_id`, `partner_id`, `due_at`, `started_at`, `ended_at` (`:91-102`). So the folds need their own fact type, and the later `app` mapper joins events to state. This is the reason for `game_facts.py`.
- `cotraining/domain/pact.py:129-131,201-213` — `Complete(at)` command and `PactCompleted(pact_id, at)` event, versus `PactEnded(pact_id, member_id, at)` for Leave: completion is distinct from an early end, so a `PactCompleted` can stand for "completed at full length" (BRIEF.md:81). The state's `ends_at` is set by the caller (`pact.py:76`), no settings key.
- `cotraining/domain/pact_week.py:49-52,59-66` — `WeekOutcome` and `WeekClosed` are supplied by the caller that counted the week; the count belongs to the sibling slice (`pact_week.py:1-8`). Perfect week (both hit target, zero rescues) and the 10-week streak therefore come in as `WeekClosedFact(succeeded, rescue_count)`.
- `cotraining/app/events.py:30-37` — `NewEvent.payload` carries ids, never names (AC-X2, T9); fact types hold ids and instants only, so the folds are safe under erasure replay (ARCHITECTURE 297).
- `tests/fakes.py:1-40` — `FixedClock`, `SeededRandom`; folds take no clock (instants come in the facts, `as_of` is an argument), so neither is needed.

### Platform records (read only)

- `delivery/cotraining/BRIEF.md:62-86` — the Gamification table. Streak: pact, +1 per week both hit target. XP and level: pact, sum of XP events, level N needs `100 x N^1.5`. Reliability: user, rolling 8 weeks, verified sessions over planned sessions, 0 to 100. Badges, "Pact or user": first verified session, 4-week pact completed, 10-week streak, first rescue, 50 verifications given. XP events: session verified 10; proof submitted within 30 min of slot start +5; verification given within 2 hours 3; rescue session 20; perfect week (both hit target, zero rescues) 25; pact completed at full length 100. BRIEF.md:84: all are projections, never mutable counters; a rule change is a replay.
- `delivery/cotraining/SPEC.md:187-189` — AC-6.1 (proof submitted now means a verified session; all values from config), AC-6.2 (integer 0 to 100, rolling window), AC-6.3 (each of five badges awarded once on its trigger). `SPEC.md:192` AC-6.6 (replay reproduces identical stats; no counter columns); `SPEC.md:178` AC-5.3 (auto-approval after `verify_timeout_hours`, slow verifier's reliability drops).
- `delivery/cotraining/BRIEF.md:50` — "the rescuer earns bonus XP and the rescued partner's reliability still drops": a rescue session earns the rescue XP for the rescuer and the missed original still counts as planned and not verified.
- D8 (task text, cotraining-D8): a manually checked-in session (verified with zero snaps) counts as a verified session; hence `snap_count` plays no part in any rule here.

### Level arithmetic (verified by hand, not by running code)

Level N needs `100 x N^1.5` cumulative XP, so N=1 needs 100, N=2 needs 282.84, N=4 needs 800, N=9 needs 2700. The largest N with `100 x N^1.5 <= xp` is decided exactly by `base^2 x N^3 <= xp^2` for exponent 3/2, using `Fraction(level_exponent)` (1.5 is exactly representable in binary, so `Fraction(1.5) == Fraction(3, 2)`) and integer comparison, avoiding float error at the boundaries (N=4: 800 gives level 4, 799 gives level 3). Hand-written test boundaries independent of the module: 0 and 99 give level 0; 100 gives 1; 282 gives 1; 283 gives 2 (since 282.84 rounds the requirement up); 799 gives 3; 800 gives 4; 2700 gives 9.

### Conventions Observed

- Pure domain: no I/O, clock, random or framework import; settings as an argument — `AGENTS.md` Boundaries, `services/api/AGENTS.md` Boundaries; guarded by `tools/scan.py:100-165`.
- Frozen slotted kw_only dataclasses and `StrEnum` kinds — `cotraining/domain/pact_week.py:30-70`, `planned_session.py:45-102`.
- Test first, red run recorded, synthetic names (`user-synthetic-a`, `pact-demo-1`), aware fixed datetimes — `services/api/AGENTS.md` Conventions, `tests/domain/test_pact_week.py:22-40`.
- Module docstring names SPEC ids and decisions; each settings key carries a source comment — `settings.py:50-67`.
- DECISIONS sections are titled `W<n> decisions (slice <slug>, <date>)` with numbered items, each marked as taken unattended on the plan's recommendation — `docs/DECISIONS.md` W2 sections.

## Alternatives Evaluated

### Alternative A: fold directly over the landed state-machine events

- Summary: take `SessionVerified`, `SessionSubmitted`, `PactCompleted` and friends as the fold input.
- Pros: no new fact type; one vocabulary.
- Cons: the events lack owner, partner, `is_rescue`, `due_at`, submit time and snap count (`planned_session.py:182-237`); the folds could not decide the 30-minute bonus, the rescue XP or the verifier. Week outcome and rescue count do not exist as events until the sibling lands.
- Rejected because: it either needs edits to landed modules (forbidden) or forces joins into the pure fold, which belong to the app mapper.

### Alternative B: one module `game.py` with all three folds

- Summary: single file with a combined `GameState`.
- Pros: one entry point, one pass over the sequence.
- Cons: the three projections have different owners (pact XP, user reliability, pact-or-user badges) and different inputs (reliability needs planned sessions and `as_of`); a combined state invites cross-coupling.
- Rejected because: separate modules map 1:1 to AC-6.1, AC-6.2, AC-6.3 and to the projection tables `pact_stats`, `user_reliability`, `pact_badges`, `user_badges` (BRIEF/SPEC 6A: `delivery/cotraining/BRIEF.md:250`). A thin `game.py` facade can be added later by the app slice.

### Alternative C: nested settings dataclass (`GameSettings`) instead of flat keys

- Summary: add one field `game: GameSettings`.
- Pros: only one new key in `Settings`; fewer merge conflicts with the sibling in `test_settings.py`.
- Cons: breaks the flat one-key-one-line shape in `settings.py:50-107` and `EXPECTED`; `_numbers` flattening does cover nested dataclasses (`settings.py:99-107`), so the scan would still work, but `PlanLock` and `IntRange` nesting exists only for structured values.
- Rejected because: the flat convention is uniform and the conflict is on lines that must change anyway; reconsider only if the union merge proves painful.

### Alternative D: float arithmetic for levels (`xp ** (1/1.5)`)

- Rejected because: boundary values (800 giving level 4, 2700 giving level 9) are exact and a float root can land one below; the integer comparison above is exact.

## Open Decisions for the User

Each is taken on its recommendation for the build and recorded in DECISIONS; David may override.

1. **D8 recorded.** A manual check-in (verified, zero snaps) is a verified session and earns every XP, reliability and badge benefit of one. Recommendation: yes (as the task states); the folds never read `snap_count`.
2. **Level at 0 XP.** Level is the largest N with its requirement met, so 0 below 100 XP. Options: level 0 (recommended, a literal reading of "level N needs 100 x N^1.5") or a floor of level 1. Recommend level 0; the UI can label it.
3. **Reliability with no planned sessions.** Options: 100 (recommended: no penalty without evidence, and the AI-RISK prohibition on automated reliability penalties argues against inventing one), 0, or `None`. AC-6.2 says an integer, so `None` is out. Recommend 100 for a user with no planned session in the window.
4. **Reliability rounding.** Floor (`verified x scale // planned`), recommended, because the scan forbids the literal 2 for half-up rounding and floor never overstates a score. Alternative: add a settings key. Recommend floor.
5. **Reliability denominator.** Planned sessions whose `due_at` falls in the `reliability_window_weeks` weeks ending at `as_of`, excluding rescue sessions (they are extra, not planned: AC-5.6), and counting only sessions already resolved (verified or missed) so a session still in progress does not lower the score. Auto-approved sessions count as verified. Recommend this; confirm.
6. **Slow-verifier penalty (AC-5.3, BRIEF.md:44).** The Brief says the slow verifier loses reliability; AC-6.2 defines reliability only as verified over planned. Recommend not modelling a verifier penalty in this slice (no formula is specified, and it would be an automated penalty); record as a gap for David. Needs his decision before WP5/WP6 wire-up.
7. **Perfect week and pact completed XP are pact XP** credited once per week and once per pact; verification XP goes to the pact too (XP is pact-owned, BRIEF.md:69). Per-user XP attribution is kept in the ledger entry (`earned_by`) but the level is the pact's. Recommend this.
8. **Fast-proof bonus clock for manual check-ins.** The +5 bonus uses `submitted_at - due_at <= fast_proof_minutes`; for a manual check-in the fact's `submitted_at` is the check-in instant. Recommend no special case.
9. **Auto-approval earns no verification XP** (nobody gave a verification; `by is None`), and does not count toward the "50 verifications given" badge. Recommend yes.
10. **Pact completion.** `PactCompleted` is taken as "completed at full length" because early exit is `PactEnded` (`pact.py:201-213`); the "4-week pact completed" badge fires on `PactCompleted` of a pact whose configured length is at least `badge_pact_weeks`, carried as `length_weeks` on the fact. Recommend this; the length field is the fact mapper's duty.
11. **Badge ownership.** First verified session: user (the owner of the session). First rescue: pact (the rescue is a pact event; one badge per pact). 4-week pact completed and 10-week streak: pact. 50 verifications given: user. This reads "Pact or user" (BRIEF.md:71). Confirm.
12. **Shared-file collision with the sibling slice.** Both slices edit `settings.py` and `tests/test_settings.py` (key count line 66). Recommend each keeps one contiguous block at the end of its own area, and that the union integration resolves the count by hand (40 plus both blocks); do not pre-agree numbers across worktrees.

## Potential Next Research

- App-layer mapper from `domain_events` rows to the fact types, and the replay command — Reason: AC-6.6 needs the database and the sibling's week-close events. Reference: `delivery/cotraining/SPEC.md:192`, `cotraining/app/events.py:30-37`.
- Slow-verifier reliability penalty formula — Reason: open decision 6, Brief and AC-6.2 disagree. Reference: `delivery/cotraining/BRIEF.md:44`, `SPEC.md:178,188`.
- Streak milestone badge versus `streak_milestones` — Reason: the 10-week badge threshold is not in `(2, 4, 8, 12, 26, 52)`; the sibling's streak counter may be reusable by the badge fold after both land. Reference: `cotraining/settings.py:67`, `SPEC.md:193`.
