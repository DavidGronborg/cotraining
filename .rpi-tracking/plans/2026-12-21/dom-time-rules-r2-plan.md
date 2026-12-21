<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: plan:dom-time-rules-r2 -->
# Implementation Plan: dom-time-rules round 2 (slice-qualify "W2 decision N" references)

**Research:** `.rpi-tracking/research/2026-12-21/dom-time-rules-r2-research.md`
**Date:** 2026-12-21
**Task kind:** change - STAGE-INPUT taskKind; a wording fix from the W2 union review (F-m2), no behaviour change
Recurrence verdict: DOWN - ambiguous decision references across merged slice sections go down because every W2 reference names its slice, matching the planning_rules.py:7 convention a grep can check

## Overview

Qualify the two unqualified "DECISIONS W2 decision 1" skip messages in `test_zones.py` with the slice name, keep the one docstring reference grep-visible as qualified, and reword DECISIONS.md W2 (dom-time-rules) decision 1 so it says wp2-event-store-roles-r2 adds `tzdata`.

## Objectives

### User Requirements

- "Qualify every such reference with the slice name, as planning_rules.py:7 already does." — Source: task (W2 union review F-m2)
- "F-m4 (tzdata) is handled by wp2-event-store-roles-r2 ... do not add it here, and update the DECISIONS.md entry that asked the integrator for it to say so." — Source: task
- "Change nothing else unless check.mjs fails on this rebased tree." — Source: task
- Verification: `node scripts/check.mjs` exits 0; `grep -rn "W2 decision" services/api` shows only slice-qualified references. — Source: task

### Derived Objectives

- Keep each edited Python line within ruff's `line-length = 100` (`services/api/pyproject.toml:27`) so `ruff format --check` in check.mjs stays green. — Derived from: research §Selected Approach
- Each grep hit line carries the slice name on that line, so the task's grep verification is readable line by line. — Derived from: task verification; research §Evidence (zones.py:3 currently breaks the slice name onto line 4)

## Root Cause and Fix

N/A - change: a wording fix, not a defect in behaviour. (Context: four W2 sections in the merged docs/DECISIONS.md each number from 1, so an unqualified "W2 decision 1" is ambiguous.)

## Context

### Files this plan touches

- `services/api/tests/domain/test_zones.py` — modify: skip messages at :61 and :79
- `services/api/tests/domain/zones.py` — modify: docstring rewrap at :3-4 only (wording unchanged)
- `docs/DECISIONS.md` — modify: W2 (slice dom-time-rules) decision 1 at :98, the integrator/tzdata sentence only
- `services/api/cotraining/domain/planning_rules.py` — read-only reference: :7, the pattern to mirror
- `services/api/pyproject.toml` — read-only reference: :27 line length; never edited (owned by wp2-event-store-roles-r2)
- `scripts/check.mjs` — read-only: the verification entry point

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` in the worktree — install (`uv sync --project services/api`, `npm ci`) and verify (`node scripts/check.mjs`).
- Reference convention: "docs/DECISIONS.md, W2 decisions for slice dom-time-rules[, decision N]" (planning_rules.py:7, zones.py:3-4).

### External dependencies

- None. `tzdata` is explicitly not added here.

## Adjacent Code

- `services/api/cotraining/domain/planning_rules.py:7` — already qualified; does not change.
- `services/api/tests/domain/zones.py:3-4` — already qualified, but the slice name sits on line 4, so the grep line 3 reads "W2 decisions for slice" without a name; rewrapped so line 3 carries "slice dom-time-rules" (Step 1.2). Text unchanged.
- `services/api/cotraining/settings.py:99` — "W0 decision 5": a W0 reference, not W2; does not change (research §Evidence).
- `docs/DECISIONS.md:96` — "nothing was added to `settings.py`, `pyproject.toml` or `uv.lock`": stays true; does not change.
- The other three W2 sections of DECISIONS.md belong to other slices; not touched.

## Simplest Version Considered

The smallest change is the two skip-message strings plus the DECISIONS.md sentence. This plan adds only the zones.py docstring rewrap, because without it the task's own grep shows a line ("W2 decisions for slice") whose slice name is on the next line, which a line-based reader cannot tell is qualified. It is a whitespace/line-break change in a docstring of a file the slice owns (tests of zone_time.py).

## Implementation Checklist

### [ ] Phase 0: Setup

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the fresh worktree's dependencies from the worktree root: `uv sync --project services/api` and `npm ci`
  - Why: task ("The worktree is fresh: install what CLAUDE.md says"); CLAUDE.md Commands lines 36-37
  - Success: both commands exit 0
  - Validation: the exit codes

### [ ] Phase 1: Wording edits

<!-- parallelizable: true -->

- [ ] Step 1.1: In `services/api/tests/domain/test_zones.py:61` and `:79`, replace `pytest.skip("no tz database in this environment (DECISIONS W2 decision 1)")` with
  ```python
  pytest.skip(
      "no tz database in this environment "
      "(docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1)"
  )
  ```
  keeping the two implicit-concatenated literals so the second line carries the whole qualified reference. No test logic changes.
  - Why: task F-m2; research §Selected Approach; pattern planning_rules.py:7, zones.py:3-4
  - Success: both occurrences changed; the resulting message text is "no tz database in this environment (docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1)"; no line exceeds 100 characters
  - Validation: `grep -n "W2 decision" services/api/tests/domain/test_zones.py` shows two lines each containing `for slice dom-time-rules, decision 1`; `uv run --project services/api ruff format --check services/api` exits 0
- [ ] Step 1.2: In `services/api/tests/domain/zones.py:3-4`, rewrap the docstring so line 3 ends at or after "slice dom-time-rules, decision 1)" (for example, move "The project environment has no tz database" onto its own line or break before "(docs/DECISIONS.md"). Words unchanged; lines stay within 100 characters.
  - Why: task verification (grep shows only slice-qualified references); Derived Objective 2
  - Success: `grep -n "W2 decision" services/api/tests/domain/zones.py` prints one line containing `W2 decisions for slice dom-time-rules`
  - Validation: that grep; `uv run --project services/api ruff format --check services/api`
- [ ] Step 1.3: In `docs/DECISIONS.md:98` (W2 decisions, slice dom-time-rules, decision 1), replace the sentence "The integrator adds `tzdata` as a runtime dependency to `services/api/pyproject.toml` and regenerates `uv.lock` (outside this slice's files)." with "The slice wp2-event-store-roles-r2 adds `tzdata` as a runtime dependency to `services/api/pyproject.toml` and regenerates `uv.lock`, as it owns those files (W2 union review F-m4); this slice does not." Keep the bold lead and the following "Until then ..." sentence as they are.
  - Why: task ("update the DECISIONS.md entry that asked the integrator for it to say so"); research §Selected Approach
  - Success: `grep -n "integrator adds" docs/DECISIONS.md` prints nothing from the dom-time-rules section; `grep -n "wp2-event-store-roles-r2 adds" docs/DECISIONS.md` prints line 98
  - Validation: those two greps

### [ ] Phase 2: Validation

<!-- parallelizable: false -->

- [ ] Step 2.1: Run project-wide validation from the worktree root
  - Commands: `node scripts/check.mjs`; `grep -rn "W2 decision" services/api`
  - Success: check.mjs exits 0; every grep line contains `for slice dom-time-rules` (expected: planning_rules.py:7, zones.py:3, test_zones.py two lines)
- [ ] Step 2.2: Fix minor issues inline (ruff format of the edited literals only)
- [ ] Step 2.3: If check.mjs fails for any reason outside these three files, stop, record the failing step and output in the changes log, and hand back to Review; change nothing else unless the failure is this rebased tree's and within the slice's files (task)

## Success Criteria

### Automated (scriptable — Implement runs the command)

- check.mjs green — Command: `node scripts/check.mjs` (exit 0) — Traces to: task verification
- Only slice-qualified W2 references in code — Command: `grep -rn "W2 decision" services/api` (every line contains `for slice dom-time-rules`) — Traces to: task F-m2
- tzdata not added here — Command: `git -C <worktree> diff --name-only main` lists neither `services/api/pyproject.toml` nor `uv.lock` — Traces to: task F-m4
- DECISIONS.md names the owner — Command: `grep -n "wp2-event-store-roles-r2 adds" docs/DECISIONS.md` (one hit) — Traces to: task

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The reworded DECISIONS.md decision 1 reads correctly in context (bold lead, owner sentence, "Until then" sentence) — How to verify: read docs/DECISIONS.md W2 (slice dom-time-rules) section — Traces to: task

## Testing

No behaviour changes, so no characterisation test is added: the edits are a skip-message string, a docstring line break and documentation prose. The existing suite (pytest via check.mjs) is the regression check; `test_zones.py`'s two cross-checks still skip in the uv environment (no tz database) with the new message. Negative control: before editing, `grep -rn "W2 decision" services/api` shows the two unqualified lines (test_zones.py:61, :79); after, none.

Why it was not caught: N/A - change; round 1's review checked each slice alone, and the numbering clash appears only once four W2 sections merge into one DECISIONS.md.

## Falsifiable Verification

- Every W2 decision reference in `services/api` names its slice. Fails when: `grep -rn "W2 decision" services/api` prints a line without `for slice dom-time-rules`.
- The skip messages keep the cross-checks' behaviour. Fails when: `node scripts/check.mjs` reports a pytest failure or error in `tests/domain/test_zones.py`.
- The edited lines stay within the formatter. Fails when: the ruff format --check step of `node scripts/check.mjs` reports `test_zones.py` or `zones.py` would be reformatted.
- This slice does not add tzdata. Fails when: `git diff --name-only main` lists `services/api/pyproject.toml` or `uv.lock`.

## Bug Class and Guard

N/A - change: a wording fix, not a defect; no class count or guard applies (the grep in Success Criteria is this round's check).

## Risks

- ruff format may re-join or re-wrap the split literal — Mitigation: keep each literal under 100 characters as written; run `ruff format` on the two files if `--check` complains, then confirm the grep still shows the slice name on the hit line.
- DECISIONS.md may differ from the research's line numbers after the rebase — Mitigation: locate the sentence by text ("The integrator adds `tzdata`") within the "W2 decisions (slice dom-time-rules" section, not by line number.
- check.mjs may fail on this tree for reasons outside the slice (e.g. mobile or infra steps) — Mitigation: Step 2.3; stop and report rather than edit unowned files.

## Open Decisions (resolve before implementing)

- Rewrap zones.py:3-4 (Step 1.2) although the task says "change nothing else"? — Recommended: yes; it is a whitespace-only change in a slice-owned test file that makes the task's own grep verification hold line by line. Impact if deferred: the grep shows "W2 decisions for slice" on zones.py:3 with the name on line 4, which a reviewer may read as unqualified.
- Exact wording of the skip message and the DECISIONS.md sentence — Recommended: as in Steps 1.1 and 1.3. Impact if deferred: none; David may reword.

## Out of Scope

- Adding `tzdata` to `services/api/pyproject.toml` / regenerating `uv.lock` — Reason: owned by wp2-event-store-roles-r2 (task F-m4).
- Removing the skip in test_zones.py or the "Until then" sentence — Reason: only valid after wp2-event-store-roles-r2 lands tzdata (research §Potential Next Research).
- `services/api/cotraining/settings.py:99` "W0 decision 5" — Reason: a W0 reference, not W2.
- The other three W2 sections of DECISIONS.md and other slices' files — Reason: not this slice's files.
- Round-1 tracking logs that quote "W2 decision 1" — Reason: history, not code (research §Scope).
