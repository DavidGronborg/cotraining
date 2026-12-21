<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: implement:dom-time-rules -->
# Changes: dom-time-rules (pure time rules for planning)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-time-rules-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT autonomy `pause` is the workflow's gate setting, no human present inside the stage)

Repository: worktree `C:/dev/af-wt/dom-time-rules` of `C:/dev/cotraining`, branch `run/dom-time-rules`, base 50b18a6. Commands from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. Nothing committed, pushed or deployed; no cloud call; synthetic instants only.

## Summary

Added two pure domain modules under `services/api/cotraining/domain/`: `zone_time.py` (wall-clock arithmetic in a pact zone passed as a `tzinfo`: fold-0 gap/overlap policy, half-open local weeks, next local midnight, weekday helpers) and `planning_rules.py` (plan lock instant and idempotent lock decision, auto-plan with truncation and shortfall, reschedule eligibility and resolution, and the deadlines slot overdue, day close, verify, rescue and week close). Every instant returned is aware UTC and every rule number comes from a `Settings` argument. Tests were written first and run red: a test-only rule-based `tzinfo` (`tests/domain/zones.py`) mirrors Europe/Copenhagen, Asia/Kolkata and Australia/Adelaide, because the project's uv environment has no tz database; a `ZoneInfo` cross-check skips there and passed against real tz data under the machine's Python 3.13. The nine unattended decisions are recorded in `docs/DECISIONS.md`. `node scripts/check.mjs` exits 0 (14 steps), and the negative control turned 26 tests red and was restored byte for byte. Rework round 2 (review `.rpi-tracking/reviews/2026-12-21/dom-time-rules-review.md`) closed F-M1 (an approval after a proposed earlier start no longer moves the slot), F-M2 (the reschedule week's lower bound is now pinned by a test) and F-m1 (the `ZoneInfo` cross-check also compares local-to-UTC for fold 0 and 1 on every transition day); `node scripts/check.mjs` exits 0 again.

## Changes

### Added

- `services/api/tests/domain/zones.py`: test-only `RuleZone(tzinfo)` with PEP 495 fold handling and an explicit `fromutc`; `COPENHAGEN`, `KOLKATA`, `ADELAIDE`, `ZONES`.
- `services/api/tests/domain/test_zones.py`: known offsets at published transition instants (both hemispheres), gap and overlap fold behaviour, and a `ZoneInfo` cross-check every half hour 2026-2028 (skips only on `ZoneInfoNotFoundError`).
- `services/api/tests/domain/test_zone_time.py`: 19 tests (gap/overlap table in Copenhagen, Kolkata and Adelaide; 168/167/169-hour weeks; Sunday 23:59:59 against Monday 00:00; local Monday while UTC Sunday in Kolkata and the reverse at UTC-5; 23 h and 25 h days; naive refusal).
- `services/api/tests/domain/test_planning_rules.py`: 39 tests for lock, auto-plan, reschedule and deadlines, including DST days, half-hour zones, ±1 s edges and `Settings` overrides.
- `services/api/cotraining/domain/zone_time.py`: `require_aware`, `as_utc`, `local_to_utc`, `local_date`, `weekday_of`, `date_in_week`, `week_start_date`, `week_start`, `week_end`, `next_day_start`.
- `services/api/cotraining/domain/planning_rules.py`: `LockDecision`, `plan_lock_at`, `decide_lock`; `SlotTemplate`, `PlacedSlot`, `AutoPlan`, `slot_template`, `auto_plan`; `RescheduleCheck`, `check_reschedule`, `resolve_reschedule`; `slot_overdue_at`, `day_close_at`, `verify_deadline`, `rescue_deadline`, `week_close_at`, `is_past`.

### Modified

- `docs/DECISIONS.md`: added `## W2 decisions (slice dom-time-rules, 2026-12-21)` (nine decisions) between the W1b section and `## David's decisions`. Rework 2: item 6 amended (approval before the earlier of the original and the new start); item 1's cross-check description and count updated (20/20).
- Rework 2: `services/api/cotraining/domain/planning_rules.py` (`resolve_reschedule` bound), `services/api/tests/domain/test_planning_rules.py` (two tests), `services/api/tests/domain/test_zones.py` (one parametrised test, `date` import).

### Removed

- None.

## Validation

### Phase 1: Test zones

- `uv run --directory services/api pytest tests/domain/test_zones.py -rs`: pass (14 passed, 3 skipped: "no tz database in this environment (DECISIONS W2 decision 1)").
- `uv run --directory services/api mypy`: pass.
- Out-of-band cross-check: `python -m pytest tests/domain/test_zones.py -p no:cacheprovider` with the machine's Python 3.13.14, which has tz data: 17 passed, so the rule zones agree with `ZoneInfo` on every half hour of 2026-2028 for all three keys.

### Phase 2: Zone arithmetic

- Red first: `uv run --directory services/api pytest tests/domain/test_zone_time.py`: `ModuleNotFoundError: No module named 'cotraining.domain.zone_time'` (collection error), before the module existed.
- Green: same command, 19 passed. `uv run --directory services/api python -m tools.scan`: clean.

### Phase 3: Planning rules

- Red first: `uv run --directory services/api pytest tests/domain/test_planning_rules.py`: `ModuleNotFoundError: No module named 'cotraining.domain.planning_rules'`, before the module existed.
- Green: `uv run --directory services/api pytest tests/domain`: 79 passed, 3 skipped. Scan clean; mypy clean.
- `ruff check` first flagged two E501 lines (one in `planning_rules.py`, one in the test); `ruff format` on the six new files fixed both; `ruff check` then passed.

### Phase 4: Decisions record

- `grep -c "^## W2 decisions (slice dom-time-rules, 2026-12-21)$" docs/DECISIONS.md`: `1`. `test_layout.py` passes in the full run.

### Phase 5: Project-wide validation

- `npm ci` (fresh worktree): exit 0. `uv sync --project services/api` had been run by research; `check.mjs` reran it.
- `node scripts/check.mjs`: exit 0, "check: all 14 steps ok (--fast)": secret scan, scripts tests, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy (34 files), pytest (205 passed, 3 skipped), scan clean, contracts, mobile lint, mobile typecheck, mobile test (79 passed).
- Negative control (Step 5.2): copied `zone_time.py` to the session scratchpad, sha256 `656e51b33554526a61367a39a5d4a33e391eb461abc364ebe71389055b6c78a5`; changed `local_to_utc` to `datetime.combine(..., tzinfo=UTC)` (naive UTC); `pytest tests/domain/test_planning_rules.py tests/domain/test_zone_time.py`: 26 failed, among them `test_lock_on_the_spring_forward_day_is_20_local`, `test_lock_on_the_fall_back_day_is_20_local`, `test_lock_in_adelaide_on_its_spring_forward_day`, `test_lock_in_kolkata`, `test_spring_forward_week_is_167_hours_and_ends_at_local_midnight`, `test_fall_back_week_is_169_hours_and_ends_at_local_midnight`, `test_monday_locally_while_sunday_in_utc`, `test_next_day_start_across_the_copenhagen_transition_days`, `test_auto_plan_places_a_gap_time_after_the_gap`, `test_day_close_on_the_copenhagen_transition_days_and_in_kolkata` and all six `test_local_to_utc` cases. Restored by copying the saved file back (untracked, so `git checkout --` could not); `sha256sum -c`: OK; rerun: 58 passed.
- `git status --porcelain --untracked-files=all`: only `docs/DECISIONS.md` (modified), the six new files under `services/api/`, and `.rpi-tracking/` files.

### Rework 2: review findings

- `uv run pytest tests/domain -q -rs` (services/api): 82 passed, 6 skipped (the two `ZoneInfo` cross-checks, three keys each, no tz database).
- `uv run ruff check tests/domain cotraining/domain`: pass. `uv run ruff format --check` first flagged one extra blank line in `test_planning_rules.py`; `uv run ruff format tests/domain/test_planning_rules.py` fixed it.
- Out of band, machine Python 3.13.14 with tz data: `python -m pytest -p no:cacheprovider tests/domain/test_zones.py tests/domain/test_zone_time.py tests/domain/test_planning_rules.py`: all pass, no skip; `test_zones.py` 20 passed (17 before plus the three new fold checks).
- Negative controls, `planning_rules.py` saved to the session scratchpad first (sha256 `34579230316829b41567d0253688a99b4e90b0d8aa852524a64bfa1ecb9e39f4`): (1) `< min(original, proposed)` reverted to `< original`: `test_resolve_reschedule_to_an_earlier_start_needs_approval_before_it` fails; (2) the lower bound `week_start(original, tz) <=` removed: `test_reschedule_into_a_future_week_has_a_lower_bound` fails. Restored after each; final sha256 equal to the saved one.
- `node scripts/check.mjs`: "check: all 14 steps ok (--fast)"; pytest 207 passed, 6 skipped; scan clean; mobile test 79 passed.

### Manual verification (pending human)

- The `ZoneInfo` cross-check passes against real tz data in the project environment. How to verify: after the integrator adds `tzdata` (W2 decision 1), run `uv run --directory services/api pytest tests/domain/test_zones.py -rs` and see no skip. Status: **pending human verification** (passed out of band under the machine's Python 3.13, which is not the project environment).
- The rule choices match David's intent (lock week, reschedule scope and quota counting, auto-plan shortfall, elapsed 24 h). How to verify: David reads the W2 decisions in `docs/DECISIONS.md`. Status: **pending human verification**.

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-21/dom-time-rules-review.md` (round 2). Deferred findings (RT1, RT10, RT16: `tzdata` in `pyproject.toml`/`uv.lock`) stay with the integrator; notes and dismissed items needed no change.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT2) | `services/api/cotraining/domain/planning_rules.py`, `services/api/tests/domain/test_planning_rules.py`, `docs/DECISIONS.md` | `resolve_reschedule` takes the new start only when approval is strictly before `min(original, new)`; new test `test_resolve_reschedule_to_an_earlier_start_needs_approval_before_it` (Wednesday 18:00 to 10:00 CET: approval 1 s before 10:00 moves it, at 10:00, 11:00 or just before 18:00 does not); DECISIONS item 6 amended |
| F-M2 (RT7) | `services/api/tests/domain/test_planning_rules.py` | new test `test_reschedule_into_a_future_week_has_a_lower_bound`: slot next week, new start 1 s before that week's local Monday 00:00 is `NEW_OUTSIDE_WEEK`, exactly Monday 00:00 is `ALLOWED`; fails with the lower bound removed |
| F-m1 (RT8) | `services/api/tests/domain/test_zones.py`, `docs/DECISIONS.md` | new `test_rule_zone_local_to_utc_agrees_with_zoneinfo_on_transition_days`: finds each transition day in 2026-2028 from `ZoneInfo` (six for Copenhagen and Adelaide) plus a plain day, and compares `wall.replace(tzinfo=zone, fold=f).astimezone(UTC)` for fold 0 and 1 every quarter hour; skips without tz data like its sibling |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `tests/domain/zones.py` |
| Step 1.2 | `[x]` | `tests/domain/test_zones.py`; cross-check skips here, passes under Python 3.13 with tz data |
| Step 2.1 | `[x]` | `tests/domain/test_zone_time.py`, red recorded |
| Step 2.2 | `[x]` | `cotraining/domain/zone_time.py`; scan clean |
| Step 3.1 | `[x]` | `tests/domain/test_planning_rules.py`, red recorded |
| Step 3.2 | `[x]` | `cotraining/domain/planning_rules.py`; scan clean |
| Step 4.1 | `[x]` | `docs/DECISIONS.md`, heading present once |
| Step 5.1 | `[x]` | `npm ci`; `node scripts/check.mjs` exit 0 |
| Step 5.2 | `[x]` | negative control: 26 red, restored, sha256 OK, 58 green |
| Step 5.3 | `[x]` | `ruff format` fixed two long lines |
| Step 5.4 | `[x]` | nothing beyond minor; no stop needed |
| Step 3.2 (rework 2, F-M1) | `[x]` | `resolve_reschedule` bound; see Rework 2 |
| Step 3.1 (rework 2, F-M2, F-M1) | `[x]` | two tests; see Rework 2 |
| Step 1.2 (rework 2, F-m1) | `[x]` | fold cross-check; see Rework 2 |

## Additional or Deviating Changes

- `week_close_at`'s first parameter is `week_end_at`, not `week_end`.
  - Reason: `week_end` is the `zone_time` function the module imports; the same name as a parameter would shadow it.
  - Trace: Step 3.2.
- `plan_lock_at` and `auto_plan` raise `ValueError` when `week_start_day` is not a Monday, and `slot_template` drops the fold of the local start time (`fold=0`); `local_to_utc` also resets any fold on the `time` it is given.
  - Reason: the plan's contract is a Monday week start and one fold-0 policy; a stray fold-1 time from a fall-back hour would otherwise reach `datetime.combine`.
  - Trace: Steps 2.2 and 3.2; tests `test_lock_needs_a_monday`, `test_auto_plan_needs_a_monday`, `test_local_to_utc_ignores_the_fold_of_the_time_given`.
- `check_reschedule` treats a new start before the original slot's week start as `NEW_OUTSIDE_WEEK` as well, not only one at or after the next Monday.
  - Reason: "the new start stays in the same pact week" (plan Open Decisions, reschedule) is a two-sided interval; a slot in a future week could otherwise move into an earlier week while still lying after `now`.
  - Trace: Step 3.2.
- Added tests beyond the plan's list: `test_decide_lock_compares_instants_not_wall_times` (fall-back hour, fold 1 against fold 0, proving the UTC normalisation), `test_auto_plan_keeps_local_time_across_the_dst_change`, `test_reschedule_week_is_the_local_week_in_kolkata`, `test_as_utc_normalises_to_utc`.
  - Reason: they pin the plan's Risk "aware datetimes sharing one non-UTC tzinfo compare as wall times" and the half-hour week edge.
  - Trace: Steps 2.1 and 3.1.
- DECISIONS item 9 (`snap_window._require_aware` not reused) added beside the plan's eight.
  - Reason: records the plan's Adjacent Code note for the integrator.
  - Trace: Step 4.1.
- No `delivery/<slug>/STATUS.json` was written: the delivery record lives in the platform repository, which this task forbids editing, and the worktree has none.
  - Trace: out-of-band (agent procedure step 6).

## Release Summary

Seven paths (unchanged by rework 2, which edited three of them and DECISIONS): six new files under `services/api/` (two domain modules, one test-only zone module, three test files) and an appended section in `docs/DECISIONS.md`. No dependency, settings key, schema, migration, route or contract change; the domain imports neither `zoneinfo` nor any I/O. Operator note: before any handler calls these rules with a `ZoneInfo` in the API or tick job, the integrator must add `tzdata` as a runtime dependency (W2 decision 1); the image and the uv environment have no tz database today, and `ZoneInfo('Europe/Copenhagen')` raises there.

## Blockers

None.
