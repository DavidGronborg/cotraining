<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: implement:dom-time-rules-r2 -->
# Changes: dom-time-rules round 2 (slice-qualify "W2 decision N" references)

**Related plan:** `.rpi-tracking/plans/2026-12-21/dom-time-rules-r2-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy `pause` gates the stage, not each plan phase)

## Summary

W2 union review F-m2: the two `pytest.skip` messages in `test_zones.py` cited "DECISIONS W2 decision 1", which is ambiguous now that the merged `docs/DECISIONS.md` has four W2 sections, each numbered from 1. Both now read "(docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1)", the form `planning_rules.py:7` uses. The `zones.py` docstring was rewrapped so the line the grep hits carries the slice name; its words are unchanged. F-m4: DECISIONS.md W2 (slice dom-time-rules) decision 1 no longer asks the integrator for `tzdata`. It now says that slice wp2-event-store-roles-r2 adds it, because that slice owns `pyproject.toml` and `uv.lock`. Nothing else changed: no behaviour, no dependency, no lockfile.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-21/dom-time-rules-r2-changes.md`: this log

### Modified

- `services/api/tests/domain/test_zones.py`: both skip messages (formerly :61 and :79) are now split into two literals that name the slice; the test logic is unchanged
- `services/api/tests/domain/zones.py`: module docstring lines 3-5 rewrapped so line 4 holds the whole slice-qualified reference; the words are unchanged
- `docs/DECISIONS.md`: W2 (slice dom-time-rules) decision 1, where the "integrator adds `tzdata`" sentence now says that wp2-event-store-roles-r2 adds it and this slice does not

### Removed

- none

## Validation

### Phase 0: Setup

- `uv sync --project services/api`: pass (exit 0)
- `npm ci`: pass (exit 0; npm printed its usual audit notice)

### Phase 1: Wording edits

- Negative control before editing: `grep -rn "W2 decision" services/api` showed the unqualified `test_zones.py:61` and `:79`, plus a `zones.py:3` line that ended at "W2 decisions for slice" with the name on the next line
- After editing, `grep -rn "W2 decision" services/api`: pass. It found 4 lines, each containing `W2 decisions for slice dom-time-rules`: `planning_rules.py:7`, `test_zones.py:63`, `test_zones.py:84` and `zones.py:4`
- `grep -n "wp2-event-store-roles-r2 adds" docs/DECISIONS.md`: pass, with one hit at line 98. `grep -n "integrator adds" docs/DECISIONS.md` found nothing

### Phase 2: Project-wide validation

- `node scripts/check.mjs`: pass, exit 0, "all 14 steps ok (--fast)". It reported: ruff check ok, ruff format ok (35 files already formatted), mypy ok, pytest 207 passed and 6 skipped (the `ZoneInfo` cross-checks, which have no tz database), scan clean, contracts ok, mobile lint, typecheck and test ok (79 passed)
- `git diff --stat`: only `docs/DECISIONS.md`, `services/api/tests/domain/test_zones.py` and `services/api/tests/domain/zones.py` changed, and neither `pyproject.toml` nor `uv.lock` is among them (F-m4 is left to wp2-event-store-roles-r2)

### Manual verification (pending human)

- The reworded DECISIONS.md decision 1 should read correctly in context: the bold lead, then the owner sentence, then the "Until then" sentence. How to verify: read the docs/DECISIONS.md section "W2 decisions (slice dom-time-rules, 2026-12-21)", item 1. Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | uv sync and npm ci exit 0 |
| Step 1.1 | `[x]` | test_zones.py, both skip messages |
| Step 1.2 | `[x]` | zones.py, docstring rewrap only (plan's Open Decision taken as recommended) |
| Step 1.3 | `[x]` | docs/DECISIONS.md:98 |
| Step 2.1 | `[x]` | check.mjs exit 0; the grep shows only slice-qualified lines |
| Step 2.2 | `[x]` | nothing to fix; ruff format was already clean |
| Step 2.3 | `[x]` | not triggered: check.mjs passed |

## Additional or Deviating Changes

- None. The plan's two open decisions (the zones.py rewrap and the exact wording) were taken as recommended, because nobody was present to ask. David may reword.

## Blockers

None.

## Release Summary

Three files changed: one doc and two test files. Production code, dependencies and the lockfile are untouched. The `test_zones.py` cross-checks keep skipping until wp2-event-store-roles-r2 lands `tzdata`. After that, the skip and the "Until then" sentence can be revisited in a later round. No deployment or migration notes.
