<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: implement:dom-state-machines -->
# Changes: dom-state-machines (CoTraining W2, five pure state machines)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-state-machines-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended `/wf-wave` stage; nobody to pause for)

Repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/dom-state-machines`, branch `run/dom-state-machines` at 50b18a6. Commands are taken from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. The rpi skills were read in the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`). No Agent tool is held: every step ran in this context. Nothing was committed, pushed or deployed.

## Summary

Added five pure, table-driven state machines under `services/api/cotraining/domain/` (pact, pact week, planned session with `live`, snap moment, media asset) and a shared core, `state_machine.py`. Each machine declares a `RULES` table mapping every `(status, command kind)` pair to an `Allow` (pure apply function with guards) or a `Deny` (typed `RefusalReason`); `decide` returns `Transitioned` with exactly one event or `Refused` with the input state unchanged, and an undeclared pair raises `UndeclaredPairError`. Written test first (each red run recorded below): a test per legal transition, per guard refusal and per declared refusal, an exhaustive table test over all 160 pairs, a terminal-status test and 100 seeded random walks. Numbers come from `Settings` by parameter; the three missing keys (re-proof limit, pact length, media retry bound) are a parameter or caller-supplied and recorded in `docs/DECISIONS.md` under `## W2 decisions (slice dom-state-machines, 2026-12-21)`. `node scripts/check.mjs` exits 0 (626 pytest, was 133).

**Rework 2** (review `.rpi-tracking/reviews/2026-12-21/dom-state-machines-review.md`, Needs Rework, 3 Major and 7 Minor): fixed all three Majors and the six actionable Minors, test first. Start and the re-proof are refused `window_closed` at or after `day_ends_at` (F-M1); Renew takes a member, records `renewed_at` and refuses a repeat `already_renewed` (F-M2); a failed media asset expires after `media_retention_days` (F-M3); Rescue's acceptance of every missed reason is recorded and tested (F-m1); naive state datetimes raise `ValueError` in the core (F-m2); a hand-written pinned table of every machine replaces RULES as the oracle for reasons (F-m3, F-m4); Trigger is documented server-only (F-m5); an automatic Resume with no `paused_until` is refused (F-m6). `node scripts/check.mjs` exits 0 (649 pytest).

## Changes

### Added

- `services/api/cotraining/domain/state_machine.py` — `RefusalReason`, `Transitioned`, `Refused`, `Decision`, `Allow`, `Deny`, `Rule`, `UndeclaredPairError`, `require_aware`, `expect`, `decide_by_table`
- `services/api/cotraining/domain/pact.py` — pact machine: 5 statuses x 7 commands, 10 transitions
- `services/api/cotraining/domain/pact_week.py` — week machine: 4 x 2, 2 transitions; `WeekOutcome` supplied by the caller
- `services/api/cotraining/domain/planned_session.py` — planned-session machine with `live`: 8 x 9, 10 transitions; `decide(..., *, reproof_limit)`
- `services/api/cotraining/domain/snap_moment.py` — snap-moment machine: 4 x 5, 5 transitions; `fire_at` with `repr=False`
- `services/api/cotraining/domain/media_asset.py` — media-asset machine: 5 x 5, 5 transitions
- `services/api/tests/domain/test_state_machine.py` — core tests on a toy table (8)
- `services/api/tests/domain/test_pact.py` — pact tests (54)
- `services/api/tests/domain/test_pact_week.py` — week tests (12)
- `services/api/tests/domain/test_planned_session.py` — session tests (94)
- `services/api/tests/domain/test_snap_moment.py` — snap-moment tests (26)
- `services/api/tests/domain/test_media_asset.py` — media tests (28)
- `services/api/tests/domain/machine_samples.py` — test helper: one `MachineCase` per machine with sample states and commands
- `services/api/tests/domain/test_state_machine_tables.py` — completeness (5), every pair (160), terminal statuses (5), 160-pair count (1), seeded walks (5 machines x 20 seeds x 200 steps)

### Modified

- `docs/DECISIONS.md` — new section `## W2 decisions (slice dom-state-machines, 2026-12-21)` (12 items) inserted before `## David's decisions`

### Removed

- none

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api` — pass (30 packages checked)
- `npm ci` — pass
- `node scripts/check.mjs` (baseline, before any edit) — pass: `check: all 14 steps ok (--fast)`; pytest `133 passed`; `scan: clean`; Bicep CLI 0.43.8 present, so `infra verify` passed

### Phase 1: Shared core

- Red: `uv run --directory services/api pytest tests/domain/test_state_machine.py` — fail as intended: `ModuleNotFoundError: No module named 'cotraining.domain.state_machine'`
- Green: same command — pass (8 passed); `mypy` on both files — pass (after one test fix: `RefusalReason.LIVE_SESSION.value == "live_session"`, mypy's comparison-overlap check)

### Phase 2: The five machines

- Pact red: `pytest tests/domain/test_pact.py` — fail as intended (collection error, module missing); green — 54 passed
- Week red: `pytest tests/domain/test_pact_week.py` — fail as intended (`ModuleNotFoundError: cotraining.domain.pact_week`); green — 12 passed
- Session red: `pytest tests/domain/test_planned_session.py` — fail as intended (`ModuleNotFoundError: cotraining.domain.planned_session`); green — 94 passed
- Snap moment red: `pytest tests/domain/test_snap_moment.py` — fail as intended (`ModuleNotFoundError: cotraining.domain.snap_moment`); green — 26 passed
- Media red: `pytest tests/domain/test_media_asset.py` — fail as intended (`ModuleNotFoundError: cotraining.domain.media_asset`); green — 28 passed
- After each module: `ruff format`, `ruff check --fix` (import order only), `mypy cotraining/domain tests/domain` — pass; after the last: `python -m tools.scan` — `scan: clean`

### Phase 3: Exhaustive table test and negative control

- `uv run --directory services/api pytest tests/domain/test_state_machine_tables.py` — pass (271 passed)
- Negative control on `services/api/cotraining/domain/planned_session.py`:
  - sha256 before: `fd6b1dbe222c30f5fc2a0698aa69cde76593c650251005fab89aecd55b616337`
  - removed the line `(_S.LIVE, _K.MARK_MISSED): Deny(reason=RefusalReason.LIVE_SESSION),  # AC-5.5` (sha256 then `b2f974d5…016f`)
  - table test: `22 failed, 249 passed` — `test_table_is_complete[planned_session]`, `test_pair[planned_session-live-mark_missed]` with `UndeclaredPairError: (live, mark_missed) is not declared in the transition table`, and the 20 `test_seeded_random_walk[*-planned_session]` cases
  - restored the line at its place; sha256 after: `fd6b1dbe222c30f5fc2a0698aa69cde76593c650251005fab89aecd55b616337` (equal); rerun — 271 passed

### Phase 4: Decisions record

- `grep -c "^## W2 decisions (slice dom-state-machines, 2026-12-21)" docs/DECISIONS.md` — `1`

### Phase 5: Project-wide validation

- `node scripts/check.mjs` — pass, exit 0: `check: all 14 steps ok (--fast)`; it runs ruff check (`All checks passed!`), ruff format --check (`43 files already formatted`), mypy strict (`no issues found in 42 source files`), pytest (`626 passed`), `python -m tools.scan` (`scan: clean`), secret scan (`137 files, 0 findings`), contracts, mobile lint, typecheck and tests (79 passed), infra verify
- `git -C C:/dev/af-wt/dom-state-machines status --porcelain` — only `docs/DECISIONS.md`, the 6 new modules under `services/api/cotraining/domain/`, the 8 new files under `services/api/tests/domain/` and `.rpi-tracking/` (the plan and research, untracked before this stage, plus this log). Plan and research blob hashes are unchanged (`ecc0a92c…`, `efbef25e…`)

### Rework 2: validation

- Red first: after the new tests and before any module edit, `uv run pytest tests/domain` failed as intended (the three failed-media expiry tests, the media reason test, every Renew test with `TypeError: unexpected keyword 'member_id'`, the pact declared-refusal tests built on `Renew(member_id=…)`, `test_automatic_resume_without_paused_until_is_refused`, `test_start_at_the_day_end_is_refused`, `test_reproof_at_the_day_end_is_refused`, `test_a_late_start_cannot_beat_mark_missed`, `test_naive_state_instant_is_refused`, `test_rules_match_the_pinned_table[media_asset]`)
- Green: `uv run pytest tests/domain` — 523 passed; `ruff format`, `ruff check` (`All checks passed!`), `mypy cotraining/domain tests/domain` (`no issues found in 18 source files`); no `type: ignore` added
- Negative control 1 (removed refusal) on `services/api/cotraining/domain/planned_session.py`, sha256 `99f474c8a3845469aba8ae8aadc5da4d616a82685e890f28440faaa85adf61cf`: deleted the line `(_S.LIVE, _K.MARK_MISSED): Deny(reason=RefusalReason.LIVE_SESSION),  # AC-5.5` (sha256 then `4f57bc7a…eea6`); `pytest tests/domain/test_state_machine_tables.py` — `23 failed, 254 passed`: `test_table_is_complete[planned_session]`, `test_rules_match_the_pinned_table[planned_session]`, `test_pair[planned_session-live-mark_missed]` and the 20 seeded walks; restored from a scratch copy, sha256 `99f474c8…61cf` (equal); rerun 277 passed
- Negative control 2 (changed, not removed, refusal: the F-m4 gap): rewrote that rule's reason to `ILLEGAL_TRANSITION` (sha256 `161764ed…8571`); table test — `1 failed, 276 passed`, `test_rules_match_the_pinned_table[planned_session]`; restored, sha256 `99f474c8…61cf` (equal); `pytest tests/domain` 523 passed
- `node scripts/check.mjs` — pass, exit 0 (captured with `$?`, not through a pipe): `check: all 14 steps ok (--fast)`; ruff check, ruff format, mypy strict (`no issues found in 42 source files`), pytest `649 passed`, `scan: clean`, secret scan `137 files, 0 findings`, contracts, mobile lint, typecheck and tests (79 passed)
- `git status --porcelain` — the same 15 slice paths plus `.rpi-tracking/`; nothing outside `services/api` but `docs/DECISIONS.md`

### Manual verification (pending human)

- The transition tables match SPEC 6A and BRIEF:252-259 — How to verify: read each `RULES` against SPEC.md:310-318 and the pact and week rows; check each `Allow` pair has a spec source — Status: **pending human verification**
- The public names suit `dom-week-close-streak-verdict` — How to verify: read `PactWeekState`, `WeekOutcome`, `WeekStatus`, `SessionStatus`, `PlannedSessionState` against WAVE-PLAN W2 item 3 — Status: **pending human verification**

## Rework 2

Work list: the open findings of `.rpi-tracking/reviews/2026-12-21/dom-state-machines-review.md` (round 2 of this run). The review, research, plan and findings log were not edited.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `services/api/cotraining/domain/planned_session.py`, `services/api/tests/domain/test_planned_session.py`, `docs/DECISIONS.md` | `_start` and `_reproof` refuse `window_closed` when `at >= day_ends_at`; tests for both refusals, both last-second Starts, and a late Start followed by `MarkMissed`; the declared-refusal sample Start moved to `DAY_ENDS_AT - 1s`; DECISIONS item 10 |
| F-M2 (RT2) | `services/api/cotraining/domain/state_machine.py`, `services/api/cotraining/domain/pact.py`, `services/api/tests/domain/test_pact.py`, `services/api/tests/domain/machine_samples.py`, `services/api/tests/domain/test_state_machine.py`, `docs/DECISIONS.md` | `Renew(member_id, at)`; `PactState.renewed_at`; non-member refused `not_a_member`; second Renew refused with the new `RefusalReason.ALREADY_RENEWED`; `PactRenewed` carries `member_id`; pact stays terminal; DECISIONS item 5 |
| F-M3 (RT3, RT16) / F-m7 | `services/api/cotraining/domain/media_asset.py`, `services/api/tests/domain/test_media_asset.py`, `docs/DECISIONS.md` | `(failed, expire)` is now `Allow(_expire)`: legal at `captured_at + media_retention_days`, `too_early` before; legal, refusal and setting-follows tests; DECISIONS item 4 (a stale `pending_upload` still has no expiry: recorded there as the media job's) |
| F-m1 (RT6) | `services/api/cotraining/domain/planned_session.py` (docstring), `services/api/tests/domain/test_planned_session.py`, `docs/DECISIONS.md` | kept deliberate: Rescue accepts every missed reason; one test per `SessionMissedReason`; DECISIONS item 10 |
| F-m2 (RT7) | `services/api/cotraining/domain/state_machine.py`, `services/api/tests/domain/test_state_machine.py`, `docs/DECISIONS.md` | `decide_by_table` checks every datetime field of a dataclass state (`ValueError: state.<field> must be timezone-aware`); two core tests on a timed toy state; DECISIONS item 13 |
| F-m3 (RT13), F-m4 (RT20) | `services/api/tests/domain/test_state_machine_tables.py` | `PINNED`: every machine's full table written out by hand from SPEC 6A, BRIEF and the W2 decisions; `test_rules_match_the_pinned_table` per machine; negative control 2 shows a changed reason now fails. The per-machine declared-refusal tests still read reasons from `RULES`; the pinned table is now the independent oracle for them |
| F-m5 (RT21) | `services/api/cotraining/domain/snap_moment.py` | module and `Trigger` docstrings: Trigger is server-only and its `too_early` refusal must never reach a client; DECISIONS item 13. The reason itself is kept, since the scheduler needs it |
| F-m6 (RT18) | `services/api/cotraining/domain/pact.py`, `services/api/tests/domain/test_pact.py` | `Resume(member_id=None)` with `paused_until is None` refused `too_early` ("the pause has no end date"); test |

NOTE rows (RT4, RT5, RT8 to RT12, RT14, RT15, RT17, RT19, RT24) and the dismissed RT22, RT23 asked for no change and were left as they are. No stray paths: every dirty path at the start of this round was this slice's own.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci` |
| Step 0.2 | `[x]` | baseline green, 14 steps, 133 passed |
| Step 1.1 | `[x]` | `tests/domain/test_state_machine.py`, red recorded |
| Step 1.2 | `[x]` | `cotraining/domain/state_machine.py` (see deviations 1-3) |
| Step 2.1 | `[x]` | `pact.py` + `test_pact.py` |
| Step 2.2 | `[x]` | `pact_week.py` + `test_pact_week.py` |
| Step 2.3 | `[x]` | `planned_session.py` + `test_planned_session.py` |
| Step 2.4 | `[x]` | `snap_moment.py` + `test_snap_moment.py` |
| Step 2.5 | `[x]` | `media_asset.py` + `test_media_asset.py` |
| Step 3.1 | `[x]` | `tests/domain/machine_samples.py` |
| Step 3.2 | `[x]` | `tests/domain/test_state_machine_tables.py` |
| Step 3.3 | `[x]` | negative control: 22 failed, restored by hash, green |
| Step 4.1 | `[x]` | `docs/DECISIONS.md` W2 section, 12 items |
| Step 5.1 | `[x]` | `node scripts/check.mjs` exit 0 |
| Step 5.2 | `[x]` | minor fixes only: ruff import order, one mypy comparison in a test |
| Step 5.3 | `[x]` | nothing beyond minor arose |
| Step 5.4 | `[x]` | diff is owned files only |
| Rework 2 (added) | `[x]` | F-M1 to F-M3 and F-m1 to F-m7; see `## Rework 2` |

## Additional or Deviating Changes

- `Allow.apply` takes a third argument, the machine's context (`Callable[[S, C, X], Decision]`), and `decide_by_table(rules, state, command, context)` passes it.
  - Reason: the plan's `Callable[[S, C], Decision]` cannot reach `Settings` or `reproof_limit`; the plan's Risks section names `Callable[[State, Command, Settings], Decision]` as the mitigation. The context is `Settings` for four machines and a private `_Context(settings, reproof_limit)` for the session.
  - Trace: Step 1.2
- `decide_by_table` types `rules` as `Mapping[Any, Rule[...]]`.
  - Reason: `Mapping` is invariant in its key, so the core cannot name every machine's `(Status, CommandKind)` key; documented in the docstring. No `type: ignore` anywhere.
  - Trace: Step 1.2
- Added `expect(value, cls)` to the core: narrows the command union to the class a rule's kind declares, raising `TypeError` on a mismatch (production code cannot use `assert`, ruff S101).
  - Reason: mypy strict needs the narrowing inside each apply function.
  - Trace: Step 1.2
- `decide_by_table` checks that `command.at` is aware (`ValueError` otherwise), so every machine refuses naive time in one place.
  - Trace: Step 1.2 (`require_aware`)
- Each module also exports `TERMINAL` (frozenset of terminal statuses) and a `<Name>EventKind` StrEnum used as every event's `kind`; the session adds `SessionMissedReason` (`below_minimum`, `day_ended`, `disputed_again`, `dispute_expired`) and the moment `MomentMissedReason`.
  - Reason: the plan names `missed_reason` and event `kind` fields without fixing their type; the terminal test needs the terminal set.
  - Trace: Phase 2 shape, Step 3.2
- Event names chosen where the plan named none: `SessionBecameDue`, `SessionStarted(reproof)`, `SessionSubmitted`, `SessionVerified(by: str | None)`, `SessionDisputed`, `SessionMissed(reason, dispute_reason)`, `SessionRescued`; `MomentTriggered(window_ends_at)` (no `fire_at`), `MomentCaptured`, `MomentMissed(reason)`; `MediaUploaded`, `MediaReady(expires_at)`, `MediaFailed`, `MediaRetried`, `MediaExpired`; `WeekLocked`, `WeekClosed(outcome)`.
  - Reason: one event per transition (AC-X2); a second dispute keeps the partner's text on `SessionMissed.dispute_reason` so it is not lost.
  - Trace: Steps 2.2-2.5
- Guards the plan did not spell out: `live + End` with `at < started_at` is refused `too_early`; `Dispute` by the owner is refused `owner_cannot_verify` and by anyone else `not_a_member` (the same rule as `Approve`); `active + RequestPause` while a request is pending replaces the requester. All are recorded in DECISIONS items 8 and 10.
  - Trace: Steps 2.1, 2.3
- `test_pair` calls `decide` before reading the rule, so an undeclared pair fails with `UndeclaredPairError` (as Step 3.3 expects) rather than a `KeyError` from the test's own lookup. The seeded walk resets to a random sample state with probability one half when it reaches a terminal status, so walks keep exercising non-terminal pairs, and asserts more than one status was visited.
  - Trace: Step 3.2
- `delivery/<slug>/STATUS.json` not written: the worktree is the external repository `C:/dev/cotraining`, which has no `delivery/` directory, and the task forbids edits outside `services/api` other than `docs/DECISIONS.md`.
  - Trace: out-of-band (agent procedure step 6)

## Blockers

None.

## Release Summary

15 files: 6 new domain modules, 8 new test files (one a helper), `docs/DECISIONS.md` modified. No dependency, settings key, lockfile, `domain/__init__.py`, `snap_window.py`, `scan_allowlist.py` or `check.mjs` change. Pure domain code: nothing to deploy, no migration, no schema. Public names (`PactWeekState`, `WeekOutcome`, `WeekStatus`, `PlannedSessionState`, `SessionStatus`, `decide`) are the contract `dom-week-close-streak-verdict` builds on; import by full path (`cotraining.domain.pact_week`, …). Callers of `planned_session.decide` must pass `reproof_limit=1` until a settings key exists. After rework 2: `pact.Renew` needs `member_id` and `PactRenewed` carries it; `PactState.renewed_at` is new and must be persisted so a second Renew is refused; `RefusalReason.ALREADY_RENEWED` is new for the HTTP mapping; the media job may expire failed assets; a snap moment's Trigger refusal must stay server-side. `docs/DECISIONS.md` may conflict textually with sibling W2 slices' sections at merge: keep both.
