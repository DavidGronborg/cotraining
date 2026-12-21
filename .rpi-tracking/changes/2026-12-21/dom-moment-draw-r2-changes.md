<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: implement:dom-moment-draw-r2 -->
# Changes: dom-moment-draw round 2 (W2 union review F-m1, F-m3)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-moment-draw-r2-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended, af-implementer in /wf-wave)

## Summary

Two documentation edits closing the W2 union review's minors, and no code change. F-m1: the Overview of `services/api/AGENTS.md` no longer names `moment_draw` as the package's first domain module. It now says the pure domain rules live in `cotraining.domain` and that its modules include `cotraining.domain.moment_draw`, so it claims no order or count. F-m3: `docs/DECISIONS.md` gains W2 dom-moment-draw decision 10, which names `zone_time.require_aware` as the merge target of the duplicated guard `_require_aware`, assigns the merge to a follow-up slice after W2 lands, and says that no file in this wave deletes the local guard. Skill text loaded: rpi-implement v1.0.4 fc18a1a671ed, which equals SKILLS.lock.json. Verification commands came from the worktree's own `CLAUDE.md`.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-21/dom-moment-draw-r2-changes.md`: this log.

### Modified

- `services/api/AGENTS.md`: the Overview sentence on line 5 now describes `cotraining.domain` in general terms and names `moment_draw` as one of its modules (F-m1).
- `docs/DECISIONS.md`: item 10 appended to "W2 decisions (slice dom-moment-draw, 2026-12-21)". It covers the duplicated guard, the target `zone_time.require_aware` and the follow-up slice after W2 (F-m3).

### Removed

- None.

## Validation

### Phase 1: Documentation edits

- `grep -nE "first domain|only domain|zone_time|planning_rules" services/api/AGENTS.md`: pass (no output).
- `grep -n "zone_time.require_aware" docs/DECISIONS.md`: pass (one line, 107, item 10 inside the W2 dom-moment-draw section).
- `git diff --stat`: 2 files, 2 insertions and 1 deletion. Items 1-9 are unchanged.

### Phase 2: Project-wide validation

- `uv sync --project services/api`: pass (exit 0).
- `npm ci`: pass (exit 0).
- `node scripts/check.mjs`: pass (exit 0, "check: all 14 steps ok (--fast)"; pytest 151 passed, mobile tests 79 passed).
- `uv run --directory services/api pytest tests/domain/test_moment_draw.py -v`: pass (25 passed, including the two 10 000-draw property tests).
- `git status --short`: only `docs/DECISIONS.md`, `services/api/AGENTS.md` and tracking files. No code, test, lockfile or settings file changed.

### Manual verification (pending human)

- Check that the new AGENTS.md sentence stays true after dom-time-rules and dom-state-machines land. How to verify: read line 5 against the union of the W2 branches. Status: **pending human verification**
- Check that decision 10 does not imply this wave deletes the local guard. How to verify: read item 10. Status: **pending human verification**

## Plan step status

The plan is read-only after its gate. Every step's mark is kept here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | services/api/AGENTS.md line 5 |
| Step 1.2 | `[x]` | docs/DECISIONS.md item 10 |
| Step 2.1 | `[x]` | uv sync and npm ci, both exit 0 |
| Step 2.2 | `[x]` | check.mjs exit 0 |
| Step 2.3 | `[x]` | 25 passed |
| Step 2.4 | `[x]` | only the two docs and tracking files |
| Step 2.5 | `[x]` | no fix needed, because check.mjs passed |

## Additional or Deviating Changes

- None. The wording "whose modules include" was chosen to meet Step 1.1 because it uses no ordinal and no count.

## Blockers

None.

## Release Summary

Two documentation files changed, and there is no runtime change. Nothing needs deploying, migrating or configuring. The follow-up after W2 lands is to make `moment_draw` import `zone_time.require_aware` and delete `_require_aware` (decision 10). Nothing was pushed and no cloud call was made (D6).
