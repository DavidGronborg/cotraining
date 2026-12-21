<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: plan:dom-moment-draw-r2 -->
# Implementation Plan: dom-moment-draw round 2 (W2 union review F-m1, F-m3)

**Research:** `.rpi-tracking/research/2026-12-21/dom-moment-draw-r2-research.md`
**Date:** 2026-12-21
**Task kind:** change - two documentation edits closing two union-review minors; no behaviour changes
Recurrence verdict: DOWN - docs that claim a module order or count go stale as parallel slices land; the overview names no order or count and the duplicate guard gets a written merge target and follow-up owner

Planning ran unattended (af-planner in /wf-wave). The research artefact's Start Gates record shows nothing blocking (Already shipped NO, Premise CONFIRMED, Task kind change). The platform-path predecessor `.rpi-tracking/research/2026-12-21/dom-moment-draw-r2-research.md` in the platform repository does not exist; the worktree copy was read. Verification commands come from the worktree's own `CLAUDE.md` (lines 36-38), not the platform's.

## Overview

Rewrite the overview of `services/api/AGENTS.md` so it claims no domain-module order or count, and add a DECISIONS entry naming `zone_time.require_aware` as the merge target of the duplicated timezone-aware guard, for a follow-up slice after W2 lands.

## Objectives

### User Requirements

- "F-m1: services/api/AGENTS.md:5 names moment_draw as the package's first domain module ... Rewrite the overview so it does not claim an order or a count: describe the domain package generally, naming moment_draw as one module." — Source: STAGE-INPUT task (W2 union review F-m1)
- "F-m3: ... Leave the code, and update this slice's DECISIONS entry (decision 9 or whichever names the merge) so it names zone_time.require_aware as the target and a follow-up slice after W2 lands, not a file this wave deletes." — Source: STAGE-INPUT task (W2 union review F-m3)
- "Change nothing else unless check.mjs fails on this rebased tree." — Source: STAGE-INPUT task
- "`node scripts/check.mjs` exits 0; the 10 000-draw test still passes." — Source: STAGE-INPUT task (Verification)

### Derived Objectives

- Add a new decision 10 rather than amend decision 9 or 8, because no existing entry names the guard merge (decision 9 is about placement tests, decision 8 about UTC normalisation) — Derived from: research §Research Questions, §Alternatives Evaluated A
- Do not name `zone_time`, `planning_rules` or machine modules as present in AGENTS.md: they are on other branches and would make the file false until W2 lands — Derived from: research §Selected Approach

## Root Cause and Fix

N/A - change task: a documentation correction, not a defect fix.

## Context

### Files this plan touches

- `services/api/AGENTS.md` — modify (line 5, the Overview paragraph)
- `docs/DECISIONS.md` — modify (append item 10 after line 106, in "W2 decisions (slice dom-moment-draw, 2026-12-21)")
- `services/api/cotraining/domain/moment_draw.py` — read-only reference (`_require_aware` at lines 39-41)
- `services/api/tests/domain/test_moment_draw.py` — read-only reference (`DRAWS = 10_000` at line 18; must still pass)
- `CLAUDE.md`, `AGENTS.md` — read-only reference (install and check commands)

### Standards to follow

- Worktree `CLAUDE.md` — install with `uv sync --project services/api` and `npm ci`, verify with `node scripts/check.mjs`
- `docs/DECISIONS.md` W2 section convention — numbered item, bold lead phrase, reason, follow-up stated (DECISIONS.md:98-106)
- `services/api/AGENTS.md` Boundaries — `cotraining.domain` is pure functions and dataclasses (no clock, random or I/O)
- D6 bounds — pure and synthetic only; no secrets; no cloud; no git remote

### External dependencies

- None.

## Adjacent Code

- `services/api/cotraining/domain/moment_draw.py:39-41` — `_require_aware`, the duplicated guard; does not change (task: "Leave the code").
- `zone_time.require_aware` (dom-time-rules branch) — the merge target; not in this worktree, not read, does not change here.
- `docs/DECISIONS.md:105` (decision 8) — the nearest entry, about UTC normalisation; does not change, so decisions cited by number in round 1's review and changes log stay stable.
- `services/api/AGENTS.md:15-24` (Boundaries) — already describes `cotraining.domain` generally; does not change.

## Simplest Version Considered

The smallest change is deleting the word "first" in AGENTS.md:5 and appending one sentence to an existing decision. Deleting "first" alone still reads as moment_draw being the only domain module, which is the count claim F-m1 rejects, so the sentence is reworded to describe the package and name moment_draw as one module. A sentence appended to decision 8 or 9 would hide the follow-up under an unrelated subject (research §Alternatives A), so it is a new item 10. Nothing else is added.

## Implementation Checklist

### [ ] Phase 1: Documentation edits

<!-- parallelizable: true -->

- [ ] Step 1.1: Reword the Overview sentence at `services/api/AGENTS.md:5`. Replace the clause "and has its first domain module, `cotraining.domain.moment_draw` (W2: the AC-4.6 moment draw and the AC-4.7 capture window)" with a clause that says the pure domain rules live in the package `cotraining.domain`, one of whose modules is `cotraining.domain.moment_draw` (the AC-4.6 moment draw and the AC-4.7 capture window). Keep every other sentence of the paragraph (`GET /health`, `cotraining.settings`, idle heartbeat jobs) unchanged. Use no ordinal ("first", "second") and no count ("one module", "two modules", "only"), and name no module that is not on this branch.
  - Why: user requirement F-m1; research §Selected Approach (a)
  - Success: line 5 names `cotraining.domain.moment_draw` as one module of `cotraining.domain`; `grep -n "first domain module" services/api/AGENTS.md` prints nothing; no other line of the file differs (`git diff --stat` shows the one file, one line changed)
  - Validation: `grep -nE "first domain|only domain|zone_time|planning_rules" services/api/AGENTS.md` prints nothing; `git -C C:/dev/af-wt/dom-moment-draw-r2 diff -- services/api/AGENTS.md`
- [ ] Step 1.2: Append item 10 to the "W2 decisions (slice dom-moment-draw, 2026-12-21)" list in `docs/DECISIONS.md`, directly after item 9 (line 106), before "## David's decisions". Lead phrase in bold, e.g. "**The timezone-aware guard is duplicated for now.**" Content: `_require_aware` in `cotraining.domain.moment_draw` and `zone_time.require_aware` (slice dom-time-rules, another W2 branch) make the same check; they cannot be merged on this branch because `zone_time` is not on it; the target is `zone_time.require_aware`, and a follow-up slice after W2 lands makes `moment_draw` import it and removes `_require_aware`; no file in this wave deletes the local guard (W2 union review F-m3).
  - Why: user requirement F-m3; research §Selected Approach (b), §Research Questions (no existing entry names the merge)
  - Success: `docs/DECISIONS.md` has an item 10 in the W2 dom-moment-draw section naming `zone_time.require_aware` as the target and a follow-up slice after W2 lands; items 1-9 are byte-identical
  - Validation: `grep -n "zone_time.require_aware" docs/DECISIONS.md` prints one line inside the W2 dom-moment-draw section; `git -C C:/dev/af-wt/dom-moment-draw-r2 diff -- docs/DECISIONS.md` shows only added lines

### [ ] Phase 2: Validation

<!-- parallelizable: false -->

- [ ] Step 2.1: Install per the worktree's `CLAUDE.md` (fresh worktree): `uv sync --project services/api` and `npm ci`, from `C:/dev/af-wt/dom-moment-draw-r2`
  - Why: STAGE-INPUT task ("The worktree is fresh: install what CLAUDE.md says before running checks")
  - Success: both commands exit 0
  - Validation: the commands' exit codes
- [ ] Step 2.2: Run `node scripts/check.mjs` from the worktree root
  - Why: user requirement (Verification)
  - Success: exit 0, pytest included
  - Validation: `node scripts/check.mjs; echo $?`
- [ ] Step 2.3: Run the 10 000-draw tests on their own and record their pass lines
  - Why: user requirement ("the 10 000-draw test still passes")
  - Success: every test in `tests/domain/test_moment_draw.py` passes
  - Validation: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -v`
- [ ] Step 2.4: Confirm the diff touches only the two planned files: `git -C C:/dev/af-wt/dom-moment-draw-r2 status --short` lists `services/api/AGENTS.md`, `docs/DECISIONS.md` and tracking files only
  - Why: user requirement ("Change nothing else")
  - Success: no code, test, lockfile or settings file changed
  - Validation: the `git status --short` output
- [ ] Step 2.5: If `check.mjs` fails, fix only the failure's cause on this rebased tree and record it in the changes log; anything beyond a minor fix stops and goes back to Review
  - Why: user requirement ("unless check.mjs fails on this rebased tree")
  - Success: the cause is named in the changes log, or no fix was needed

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The repo's check passes — Command: `node scripts/check.mjs` (exit 0) — Traces to: user requirement (Verification)
- The 10 000-draw property tests pass — Command: `uv run --directory services/api pytest tests/domain/test_moment_draw.py -v` — Traces to: user requirement (Verification)
- AGENTS.md claims no order or count — Command: `grep -nE "first domain|only domain" services/api/AGENTS.md` prints nothing — Traces to: F-m1
- DECISIONS names the target — Command: `grep -n "zone_time.require_aware" docs/DECISIONS.md` prints one line — Traces to: F-m3
- Only the two docs changed — Command: `git -C C:/dev/af-wt/dom-moment-draw-r2 status --short` — Traces to: "Change nothing else"

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The new AGENTS.md sentence stays true after dom-time-rules and dom-state-machines land — How to verify: read line 5 against the union of the W2 branches — Traces to: F-m1
- Decision 10 does not imply that this wave deletes the local guard — How to verify: read item 10 — Traces to: F-m3

## Testing

No behaviour changes, so no characterisation test is added: the existing suite is the characterisation and must stay green unchanged. `node scripts/check.mjs` runs ruff, mypy, pytest (including the two 10 000-draw property tests in `tests/domain/test_moment_draw.py`) and the other chain checks. Negative control for the docs edits: before the edit, `grep -n "first domain module" services/api/AGENTS.md` prints line 5 and `grep -n "zone_time" docs/DECISIONS.md` prints nothing; after it, the reverse.

Why it was not caught: N/A - change task, not a defect.

## Falsifiable Verification

- AGENTS.md no longer claims an order or count of domain modules. Fails when: `grep -nE "first domain|only domain" services/api/AGENTS.md` prints a line.
- DECISIONS records the merge target and the follow-up. Fails when: `grep -n "zone_time.require_aware" docs/DECISIONS.md` prints nothing, or the matching line is outside the W2 dom-moment-draw section.
- No code changed. Fails when: `git -C C:/dev/af-wt/dom-moment-draw-r2 status --short` lists any path under `services/api/cotraining/` or `services/api/tests/`.
- The tree is still green. Fails when: `node scripts/check.mjs` exits non-zero or pytest reports a failure in `test_moment_draw.py`.

## Bug Class and Guard

N/A - change task: two documentation edits, no defect class to count or guard.

## Risks

- `zone_time.require_aware`'s name is taken from the task and union review, not read (it is on another branch) — Mitigation: decision 10 names it as the review gives it; the union review after W2 lands checks the name.
- A fresh-worktree install could fail for reasons unrelated to the slice (network, uv version) — Mitigation: Step 2.5 records the cause; an environmental failure goes back to Review rather than being worked around.
- The rebased tree could fail `check.mjs` on round-1 code — Mitigation: fix only that cause, record it (Step 2.5).

## Open Decisions (resolve before implementing)

- Which DECISIONS entry to update — Recommended: a new item 10, because no existing entry names the merge (decision 9 concerns placement tests). Taken unattended; the task's "decision 9 or whichever names the merge" allows it. Impact if deferred: none; it is decided here.

## Out of Scope

- Merging `_require_aware` into `zone_time.require_aware` — Reason: `zone_time` is on another branch; the task says leave the code (follow-up slice after W2 lands).
- `window_end`/`in_window` local-zone arithmetic (decision 8 follow-up) — Reason: round-1 follow-up, not under review here.
- Naming `zone_time`, `planning_rules` or machine modules in AGENTS.md — Reason: not on this branch; the union of W2 can describe them when it lands.
- Any edit in the platform repository — Reason: task bound.
