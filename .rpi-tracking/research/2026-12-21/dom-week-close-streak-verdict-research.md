<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: research:dom-week-close-streak-verdict -->
# Research: dom-week-close-streak-verdict

**Commit:** 4440ada24763377be1ebf872aafde8188deaa174
**Branch:** run/dom-week-close-streak-verdict
**Repo:** cotraining (worktree C:/dev/af-wt/dom-week-close-streak-verdict)
**Date:** 2026-12-21

Pure domain functions for week close, the shared streak, `streak_state` and `auto_verdict`, built on the landed `pact_week` and `planned_session` state machines, with Hypothesis property tests for the AC-5.7 invariants. D8 (manual check-in with zero snaps) must hold. Paths are relative to the worktree unless they start `delivery/` (platform record, read only). The repo has a CLAUDE.md, so its commands are used (`node scripts/check.mjs`, `uv run --directory services/api ...`).

## Scope and Success Criteria

- Scope in: new modules under `services/api/cotraining/domain/` (`week_close.py`, `streak.py`, `verdict.py`), tests under `services/api/tests/domain/`, one contiguous settings block only if SPEC 6A names a key that is absent, `hypothesis` as a dev dependency in `services/api/pyproject.toml` and `uv.lock`, a `W3 decisions (slice dom-week-close-streak-verdict, 2026-12-21)` section in `docs/DECISIONS.md`.
- Scope out: the landed state-machine modules (import only), persistence, jobs, projections (`pact_stats` is `dom-game-projections`), the forfeit text and ledger (AC-5.8 text, E6-4), notifications, any I/O.
- Assumptions:
  - A-1 Targets are per member: `PactState.weekly_targets` is `(member_id, target)` pairs (`cotraining/domain/pact.py:75-82`).
  - A-2 A slot counts once toward a member's total. The caller classifies a slot as verified or rescued; a missed original goes `rescued` while its rescue session is a separate session whose own verification counts (`planned_session.py:12-16`, W2 decision 10).
  - A-3 Q9 is undecided, so `auto_verdict` applies to every submitted session whatever its missed count (SPEC AC-5.3, A10).
  - A-4 Unattended: every open decision below is taken at its recommendation.
- Success criteria for this research:
  - The planner can write the modules without re-investigating the machines' command and event shapes.
  - Where the landed machines leave a gap (Close has no timing guard), the gap and its handling are named.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --repo <worktree> --slug dom-week-close-streak-verdict --term week_close --term auto_verdict --term streak_state` exited 1 with 61 hits, all dispositioned: the pickaxe, head-file and worktree-file hits are prior slices' RPI artefacts and commit messages (dom-state-machines, dom-time-rules, wp2-event-store-roles) that mention the names in prose (`docs/DECISIONS.md:148,153` says this slice will count the outcome); related, not the same change. No `week_close.py`, `streak.py` or `verdict.py` exists in `services/api/cotraining/domain/` (directory listing at the recorded commit), no branch or worktree other than this one carries the slice, and `dom-game-projections` is a sibling slice for XP, levels, reliability and badges.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - (1) the week machine is `planning -> locked -> succeeded|failed` and takes the outcome from the caller: `cotraining/domain/pact_week.py:41-45,118-130,153-157`; (2) the planned-session machine has `AutoApprove`, refused `too_early` before `ended_at + verify_timeout_hours`, with Approve/Dispute refused `window_closed` from the same instant: `planned_session.py:346-376` and W2 decision 10 (`docs/DECISIONS.md:149`); (3) `Rescue` takes `rescue_available` from the caller: `planned_session.py:165-170,418-427`; (4) the settings keys exist: `rescues_per_week`, `rescue_window_hours`, `verify_timeout_hours`, `streak_risk_hours`, `streak_milestones` at `cotraining/settings.py` (the BRIEF block and `streak_risk_hours: int = 24`, `streak_milestones: tuple[int, ...] = (2, 4, 8, 12, 26, 52)`); (5) deadline helpers `verify_deadline`, `rescue_deadline`, `week_close_at`, `is_past` exist in `cotraining/domain/planning_rules.py:208-228`; (6) `hypothesis` is absent from `services/api/pyproject.toml` (dev group, lines 17-24).

## Research Questions

- Q1. What do the week and session machines expose that week close, the streak and the verdict can build on, and what do they leave out?
- Q2. Which settings keys exist, and is any new key needed?
- Q3. How does the literal scan constrain the new modules?
- Q4. How are the AC-5.7 invariants expressed as properties over random event sequences?
- Q5. How does `streak_state` (AC-6.7) get computed so both partners see the same state?
- Q6. How does D8 (zero snaps) stay true?

Answers are in Evidence; the short forms:

- A1. The week machine's `Close` has no timing guard and no knowledge of counts (`pact_week.py:118-130`), so readiness (week end or last rescue deadline) and the outcome both belong to the new code. A repeated `Close` is refused `terminal_state` (`pact_week.py:146-149`), which gives idempotence for free.
- A2. No new key is needed. The re-proof limit and retry bound lack keys but this slice uses neither.
- A3. Domain int/float literals equal to any settings default fail the scan, except 0, 1 and -1 (`tools/scan_allowlist.py` ALLOWED_VALUES). A literal 2, 24, 4 or 8 would fail. Rules come from `Settings`.
- A4 to A6: see Selected Approach.

## Selected Approach

Three small pure modules, each taking `Settings` and aware datetimes as arguments, composing with the landed machines through their public `decide` functions and never editing them.

**Rationale:** The machines deliberately leave exactly these facts to this slice: `WeekOutcome` is "supplied by the caller that counted the week" (`pact_week.py:41-45`, DECISIONS 9), `Rescue.rescue_available` is "supplied by the caller, which counts `rescues_per_week`" (`planned_session.py:165-170`), and `pact_week.decide` took no settings as "a shape change for `dom-week-close-streak-verdict`" (DECISIONS 14). Splitting by concern (counting, streak, verdict) mirrors how `planning_rules.py` groups pure rules and keeps the sibling slice's settings block and modules disjoint.

**Pattern reference:** `cotraining/domain/planning_rules.py:198-228` (small pure functions over `Settings` and aware datetimes through `as_utc`); `cotraining/domain/state_machine.py` (`Transitioned`, `Refused`, `decide_by_table`) for returning typed decisions; `tests/fakes.py` and `tests/domain/zones.py` for tests.

**Implementation impact (preview, not a plan):**

- `cotraining/domain/week_close.py`
  - `MemberTally(member_id, target, verified, rescued)` (frozen, slots, kw_only); `total = verified + rescued`.
  - `rescue_available(rescues_used, settings) -> bool` (`rescues_used < settings.rescues_per_week`), the value callers pass to `Rescue`.
  - `week_outcome(tallies, settings) -> WeekOutcome`: SUCCEEDED only if there is at least one member and every `total >= target`. Raises `ValueError` on an empty tally list, a negative count, or `sum(rescued) > settings.rescues_per_week` (a caller bug the invariant forbids). Also `members_short(tallies)` for AC-5.8's "member who missed".
  - `week_close_ready_at(week_end_at, rescue_deadlines)` delegating to `planning_rules.week_close_at`; `close_week(state, tallies, now, settings, week_end_at, rescue_deadlines)` returns `Refused(too_early)` before that instant, else `pact_week.decide(state, Close(outcome=..., at=now))`. A second call returns the machine's terminal refusal with state unchanged.
- `cotraining/domain/streak.py`
  - `next_streak(count, outcome) -> int`: `count + 1` on SUCCEEDED, `0` on FAILED (the literals 0 and 1 are allowed).
  - `StreakState` StrEnum: `building`, `at_risk`, `rescued`, `lost`, `milestone`; `streak_state(...)` a pure function of pact-level inputs only (streak count, last closed outcome, whether the week used a rescue, whether the current week is open, owed items' deadlines, `now`, `Settings`), with no viewer argument, so both partners get the same value (AC-6.7).
  - `at_risk`: a session or rescue is owed and `now >= deadline - streak_risk_hours` and `now < deadline`, where the deadline is the earlier of week end and the open rescue deadline, built with `planning_rules.is_past` and timedelta.
  - Precedence (decision D-2): `lost > milestone > rescued > at_risk > building`.
- `cotraining/domain/verdict.py`
  - `auto_verdict(state, now, settings) -> SessionDecision`: for a `submitted` state, calls `planned_session.decide(state, AutoApprove(at=now), settings, reproof_limit=...)`; the machine already refuses before the deadline. A thin `verdict_due(state, now, settings) -> bool` uses `planning_rules.verify_deadline(state.ended_at, settings)` and `is_past`, so the job asks "is it due" and the machine remains the one source of the boundary (F-M4: at the deadline Approve/Dispute are `window_closed` and AutoApprove is allowed, exact complements).
  - Nothing reads `snap_count`: `PlannedSessionState` has no such field (`planned_session.py:91-103`) and `AutoApprove` takes only `at`. A small `snap_counts_consistent(snap_count, missed_count, drawn)` states the AC-5.7 last invariant, valid for `0 + 0 == 0` (manual check-in).
- Tests under `services/api/tests/domain/`: `test_week_close.py`, `test_streak.py`, `test_verdict.py`, `test_week_close_properties.py` (Hypothesis). Settings: no new key. `pyproject.toml` and `uv.lock`: add `hypothesis` to the dev group only. `docs/DECISIONS.md`: the W3 section.
- Property tests (Hypothesis, `st.lists` of events with a model of rescues, sessions and targets; `@settings(derandomize=True)` or a fixed profile so the chain is reproducible):
  1. success iff every member's `verified + rescued >= target`;
  2. with `rescue_available` gated by `rescues_used`, a replayed sequence never accepts more than `rescues_per_week` rescues, and the week's `rescued` sum never exceeds it;
  3. idempotence: the week-close step and the verdict step applied twice give the same state, the second returning a refusal with no event;
  4. streak: `next_streak` is `+1` on success and `0` on failure over any outcome sequence, and equals a reference fold;
  5. `missed_count + snap_count == drawn`, including drawn 0.
  Negative control: change `rescue_available` to `<=`, show property 2 fails, restore with `git checkout --`.

## Evidence

### Codebase

- `cotraining/domain/pact_week.py:41-45` - `WeekOutcome` {succeeded, failed} "supplied by the caller that counted the week"; module docstring (lines 1-8) names this slice as the counter.
- `cotraining/domain/pact_week.py:118-130` - `_close` applies unconditionally for a `locked` week: no check of `at` against week end, no counts. Readiness must be enforced by this slice (finding F-1).
- `cotraining/domain/pact_week.py:145-157` - `(locked, close)` allowed; `(succeeded|failed, close)` terminal refusal; `decide(state, command)` takes no settings.
- `cotraining/domain/planned_session.py:346-376` - `_verify_deadline`, `_auto_approve`: refused `too_early` when `at < ended_at + verify_timeout_hours`, else `verified` with `by=None`.
- `cotraining/domain/planned_session.py:91-103` - state fields: no snap or moment counts, so verdict logic is independent of snaps by construction (D8).
- `cotraining/domain/planned_session.py:165-170,418-427` - `Rescue` and `_rescue`: `rescue_available` from the caller; refused `window_closed` at `missed_at + rescue_window_hours`.
- `cotraining/domain/planned_session.py:515-530` - `decide(state, command, settings, *, reproof_limit)`; callers pass 1 (DECISIONS decision 2).
- `cotraining/domain/planning_rules.py:208-228` - `verify_deadline`, `rescue_deadline`, `week_close_at(week_end_at, rescue_deadlines)`, `is_past` (true at the deadline).
- `cotraining/domain/pact.py:75-82` - `weekly_targets: tuple[tuple[str, int], ...]`, per member.
- `cotraining/settings.py` - keys used: `rescues_per_week=1`, `rescue_window_hours=24`, `verify_timeout_hours=24`, `streak_risk_hours=24`, `streak_milestones=(2,4,8,12,26,52)`.
- `tools/scan.py:169-195` and `tools/scan_allowlist.py` - literal scan; ALLOWED_VALUES are 0, 1, -1 only; no inline waivers.
- `services/api/pyproject.toml:17-24` - dev group lacks `hypothesis`; mypy is strict over `cotraining`, `tools`, `tests` (line 46-48), ruff selects E,F,W,I,B,UP,S with S101 ignored in tests.
- `docs/DECISIONS.md:148-153` - W2 decisions 9, 10, 14 (the caller-supplied facts and the F-M4 boundary).
- Platform record (read only): SPEC AC-5.2, 5.3, 5.5 to 5.8, 6.7 (`delivery/cotraining/SPEC.md:176-183,193`), 6A config (`:345-360`); WAVE-PLAN change 8 (`delivery/cotraining/build/WAVE-PLAN.md:27`) for D8.
- Tooling: `uv 0.13.3` is installed; the worktree is fresh, so run `uv sync --project services/api` and `npm ci` before checks.

### External

- None used. Hypothesis API knowledge is not cited as a claim; the plan should confirm the version `uv add --dev hypothesis` resolves and that it supports Python 3.12 (check the lock output).

### Conventions Observed

- Frozen, slots, kw_only dataclasses and StrEnums for states, commands and events - `planned_session.py:91-103`, `pact_week.py:58-64`.
- Functions return `Transitioned`/`Refused` rather than raising for domain refusals; `ValueError` only for malformed input (naive datetimes) - `state_machine.py` docstring, DECISIONS 13.
- Instants go through `as_utc`/`require_aware` - `planning_rules.py:198-228`.
- Docstring header names the SPEC criteria and ends "Pure: no I/O, no clock, no random" - all domain modules.
- Decisions recorded in a numbered `W<n> decisions (slice ..., date)` section, "taken unattended on the plan's recommendation" - `docs/DECISIONS.md:94,136`.

## Alternatives Evaluated

### Alternative A: One module `week.py` holding all three concerns

- Summary: put counting, streak and verdict in one file.
- Pros: one import.
- Cons: the verdict (a session concern) and the streak (a projection concern consumed by `dom-game-projections`) are different consumers; one big file invites merge overlap with the sibling slice.
- Rejected because: the three consumers differ (week-close job, `pact_stats` projection, verify job) and `planning_rules.py` already splits by rule family.

### Alternative B: Extend `pact_week.py` to count and to guard `Close` timing

- Summary: add counts and a timing check to the week machine.
- Pros: the guard lives with the table.
- Cons: the task forbids editing the landed machines except to import; `pact_week.decide` has no settings and its table is pinned by `tests/domain/test_state_machine_tables.py` (DECISIONS 13).
- Rejected because: the task's file ownership and the pinned table test. The timing guard is therefore in `close_week`, a wrapper. If the reviewer wants the guard in the machine, that is a change to a landed module and must stop and be said (task instruction).

### Alternative C: Hand-rolled randomised tests instead of Hypothesis

- Summary: use `random.Random(seed)` loops.
- Pros: no dependency.
- Cons: the task and AC-5.7 say Hypothesis; no shrinking.
- Rejected because: the requirement names Hypothesis; adding a dev dependency is allowed by the file ownership list.

## Open Decisions for the User

None blocks the build; each is taken unattended at its recommendation and recorded in the W3 DECISIONS section.

- D-1 Counting model - options: (a) the caller supplies `verified` and `rescued` per member, a rescue session's verification counted once as `rescued`; (b) the domain folds sessions itself. Recommend (a): the domain gets no session list shape that the projection slice may want differently.
- D-2 `streak_state` precedence when states overlap (a rescued week that reaches a milestone; at_risk while a rescue is open) - recommend `lost > milestone > rescued > at_risk > building`, milestone wins once so AC-8.9's single celebration holds. Spec silent.
- D-3 How long `lost` shows - recommend until the next week closes or the current week has any verified session; spec says "the week failed this period". Spec silent; the projection slice may refine.
- D-4 A tally with more rescues than `rescues_per_week` - recommend `ValueError` (caller bug), not a silent clamp.
- D-5 AC-5.8 forfeit entry and text - recommend only `members_short` here; the forfeit text and ledger are E6-4 (AC-6.4) and not in this task's file list.
- D-6 Q9 (auto-approve a session with missed snaps) stays open as in AC-5.3; the verdict applies to every submitted session, including the zero-snap manual check-in (D8). Reported, not decided.
- D-7 Empty member list or a zero target: recommend refuse with `ValueError`; `weekly_target_range` min is 1 (`settings.py`), so a 0 target is outside the pact rules.
- AC-X12 stop conditions: none applies (no money, no new personal data, no pact rule change, no camera change).

## Potential Next Research

- Hypothesis profile and CI time in `check.mjs` - Reason: property tests lengthen the pytest step; set `max_examples` and a deadline so the chain stays quick. Reference: `scripts/check.mjs`.
- Where the week-close job reads its inputs (`rescue_deadlines`, tallies) - Reason: the job and event store wiring belong to later slices (W5/W6, `wp5-manual-checkin-api`). Reference: WAVE-PLAN change 8.
- A timing guard inside the week machine - Reason: only if reviewers want the guard in the table; a change to a landed module. Reference: `pact_week.py:118-130`.
