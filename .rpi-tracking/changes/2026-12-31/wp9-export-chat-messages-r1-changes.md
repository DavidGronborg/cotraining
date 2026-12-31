<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-export-chat-messages-r1 | agent: implement:wp9-export-chat-messages-r1 -->
# Changes: wp9-export-chat-messages round 1 (snap_moments in the export registry, robust controls, planned_minutes)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp9-export-chat-messages-r1-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT `autonomy` pause applies to gates, not to plan phases)

Repository: cotraining, worktree `C:/dev/af-wt/wp9-export-chat-messages-r1` (branch run/wp9-export-chat-messages-r1, base main c34951f). Commands come from the worktree's `CLAUDE.md`. No Agent tool was available; all work ran in this agent's own context.

## Summary

Round 1 answers the carried union review (RT1 Critical, RT2 Minor). `snap_moments`, which main's dad4878 added to `PERSONAL_DATA_MAP`, is now in `NOT_EXPORTED`, with a reason marked VERIFY David and a named follow-up: the API role holds INSERT only on it (revision 0015), and an ended session's moments without `fire_at` can be exported once the moment job writes them. The six export-coverage negative controls now assert only the gap they plant (a set difference from the real tree's gaps), so a new mapped table fails only the real-tree guard, which names it. The planning `session` record now carries `planned_minutes` (RT2), and the db export test asserts it. Items 4 and 5 of the W12n DECISIONS section are updated and item 7 records round 1. No migration: the head stays 0015.

## Changes

### Added

- (none)

### Modified

- `services/api/cotraining/adapters/db/export.py`: `NOT_EXPORTED` gains `snap_moments` with its reason (VERIFY David, named follow-up); the planning `session` SELECT gains `planned_minutes`.
- `services/api/tests/test_export_coverage.py`: a new `_planted(...)` helper returns `set(_gaps(...)) - set(_gaps())`; the six negative controls assert `_planted(...) == {message}`; the section comment is reworded. The real-tree guard is unchanged.
- `services/api/tests/db/test_export_store.py`: asserts that every planning `session` record has a `planned_minutes` key.
- `docs/DECISIONS.md`, W12n section: item 4 now says the head is 0015 on main and this slice adds no revision; item 5 adds `snap_moments` to the excused list and names its follow-up ("the last five"); new item 7 is the round-1 line.

### Removed

- (none)

## Validation

### Characterisation (before the fix)

- `uv run pytest tests/test_export_coverage.py` with the old controls and no `snap_moments` entry gave **7 failed, 1 passed**. This is RT1 as the union review measured it. It ran after Step 1.1 by temporarily removing the new entry and restoring it (see Additional or Deviating Changes).

### Phase 1: Registry and export read

- `uv run --project services/api pytest services/api/tests/test_export_coverage.py`: pass (8 passed, with the Phase 2 controls).
- `uv run ruff format` / `ruff check` on the three Python files: pass ("3 files left unchanged", "All checks passed!").

### Phase 2: Tests

- `uv run pytest tests/test_export_coverage.py -rN --tb=no`: **8 passed**.
- Negative control of Step 2.1 (Step 4.2): with the `snap_moments` line removed from `NOT_EXPORTED`, the result was **1 failed, 7 passed**, and the one failure was `test_every_personal_data_table_is_exported_or_excused`. The file was restored from a copy taken just before, and `git diff` showed the entry back. A rerun gave 8 passed.
- `tests/db/test_export_store.py` runs inside `node scripts/check.mjs` against its compose database (Phase 4).

### Phase 3: Decisions

- Read the W12n section: item 4 no longer names 0014 as the head, item 5 names `snap_moments`, and item 7 comes directly after item 6.

### Phase 4: Project-wide validation

- `uv sync --project services/api`: pass. `npm ci`: pass.
- `ls services/api/alembic/versions`: the last file is `0015_snap_moments.py`, so there is no new revision. `tests/db/support.py` keeps `HEAD_REVISION = "0015"`.
- `node scripts/check.mjs` with the slice staged: **pass**, exit 0 on the first run with no retries ("check: all 18 steps ok (--fast)"), pytest 2552 passed, the db suites and `test_export_store.py` included

### Manual verification (pending human)

- David accepts `snap_moments` as NOT_EXPORTED with the named follow-up, instead of exporting an ended session's moments now. How to verify: read the `NOT_EXPORTED` reason in `export.py` and W12n items 5 and 7. Status: **pending human verification**
- David accepts `planned_minutes` as the user's own data in `planning.json`. How to verify: read W12n item 7. Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `export.py` `NOT_EXPORTED["snap_moments"]`, the plan's reason word for word |
| Step 1.2 | `[x]` | `export.py` planning `session` SELECT gains `planned_minutes` |
| Step 2.1 | `[x]` | `tests/test_export_coverage.py` `_planted` helper; six controls rewritten |
| Step 2.2 | `[x]` | `tests/db/test_export_store.py` asserts the `planned_minutes` key |
| Step 3.1 | `[x]` | `docs/DECISIONS.md` W12n item 4 |
| Step 3.2 | `[x]` | `docs/DECISIONS.md` W12n item 5 ("the last five") |
| Step 3.3 | `[x]` | `docs/DECISIONS.md` W12n item 7 |
| Step 4.1 | `[x]` | `uv sync`, `npm ci` |
| Step 4.2 | `[x]` | 1 failed / 7 passed with the entry removed; restored |
| Step 4.3 | `[x]` | four files staged; `node scripts/check.mjs` (see Validation) |
| Step 4.4 | `[x]` | ruff format and check: nothing to fix |
| Step 4.5 | `[x]` | no issue beyond minor |

## Additional or Deviating Changes

- The characterisation run came after Step 1.1, not before any edit.
  - Reason: the edit was made first by mistake. To reproduce the pre-fix state, the new `snap_moments` entry was removed temporarily, with the old controls still in place, and then restored from a copy taken just before. The result matches the union review's 7 failed / 1 passed.
  - Trace: plan §Testing ("Characterisation first").
- W12n item 5: the plan's text for Step 3.2 changes only the excused list and the follow-up sentence. I also changed "the reasons for the last four" to "the last five", because the list now has five VERIFY entries.
  - Reason: keeps the item consistent with its own list.
  - Trace: Step 3.2.
- The section comment in `test_export_coverage.py` is the plan's text, padded with dashes to 100 columns (ruff's line length), not to the old comment's width.
  - Reason: the new text is longer than the old line.
  - Trace: Step 2.1.

## Blockers

None.

## Release Summary

Four files: `services/api/cotraining/adapters/db/export.py`, `services/api/tests/test_export_coverage.py`, `services/api/tests/db/test_export_store.py` and `docs/DECISIONS.md`. Together with round 0's staged work, they are staged in the worktree. Nothing was committed. There is no migration, no grant change and no new dependency. The data export's `planning.json` `session` records gain a `planned_minutes` field, which is null for a Start without a length. `snap_moments` is not exported, as VERIFY David decides; exporting it is a named follow-up that needs a read path for the export role (revision 0016 or later). Nothing to deploy. Landing on main is David's (A10).
