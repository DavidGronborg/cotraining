<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles-r4 | agent: plan:wp2-event-store-roles-r4 -->
# Implementation Plan: wp2-event-store-roles round 4 (verify and review)

**Research:** `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r4-research.md`
**Date:** 2026-12-21
**Task kind:** change - STAGE-INPUT taskKind; a verify-and-review round of an existing change slice
Recurrence verdict: DOWN - tracking artefacts that reproduce a secret-shaped constant go down because the secret scan runs with every round artefact staged before the round closes

## Overview

Re-verify the rebased round-3 tree (secret scan 0 findings, `node scripts/check.mjs --full` exit 0, DECISIONS.md and services/api/AGENTS.md readable and in order) and record round 4's changes log, with no source edit unless a check fails.

## Objectives

### User Requirements

- "confirm `node scripts/secret-scan.mjs` reports 0 findings on the tracked tree and that `node scripts/check.mjs --full` exits 0 on this rebased tree" — Source: STAGE-INPUT task
- "check docs/DECISIONS.md, which the rebase joined by keeping both sides, reads correctly and in order for every W2 section; check services/api/AGENTS.md still reads correctly" — Source: STAGE-INPUT task
- "Fix only what fails, within this slice's files." — Source: STAGE-INPUT task
- "Every artefact this round writes must pass the scan once committed: describe the constant, never quote it." — Source: STAGE-INPUT task
- "Do not touch services/api/cotraining/domain/." and "synthetic only, no secrets, no cloud call, no git remote" — Source: STAGE-INPUT task (D6 bounds)

### Derived Objectives

- Make no source, doc or config edit: research found all four checks passing — Derived from: research §Selected Approach, §Evidence
- Keep the allowlist entry in scripts/secret-scan.mjs unchanged — Derived from: research §Alternatives B; docs/DECISIONS.md:176 (decision 16)

## Root Cause and Fix

N/A - change task: a verification round, no defect to fix (research §Evidence shows every check green).

## Context

### Files this plan touches

- `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r4-changes.md` — add (implement's changes log)
- `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-r4-research.md` — read-only reference (already written)
- `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-r4-plan.md` — read-only after gate (this file)
- `docs/DECISIONS.md` — read-only reference (re-check order; edit only if a check fails)
- `services/api/AGENTS.md` — read-only reference (re-check; edit only if a check fails)
- `scripts/secret-scan.mjs` — read-only reference (run; allowlist entry stays)
- `scripts/check.mjs` — read-only reference (run with `--full`)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` of the cotraining worktree — commands and conventions
- docs/DECISIONS.md:175 convention — artefacts name the prefix constant's identifier, never its value
- D6 bounds — synthetic data only, no secrets, no cloud call, no git remote

### External dependencies

- Node (scripts), uv/Python (pytest, ruff), npm (mobile tests), Docker (compose smoke of `--full`) — as installed in the worktree (`npm ci`, `uv sync` already run per research §Scope assumption 2)

## Adjacent Code

- `scripts/secret-scan.test.mjs` — quotes every allowlist value entry; not this slice's file, does not change (research §Alternatives B)
- `services/api/cotraining/domain/` — dom-state-machines' code beside this slice; forbidden to this round, does not change
- docs/DECISIONS.md:136-155 — dom-state-machines' section, landed on main; read only to confirm it does not interleave with :157-176

## Simplest Version Considered

The smallest change: run the two commands and commit the round's artefacts. This plan adds only the re-run with the artefacts staged, because the round's own artefacts are new tracked text the scan must see, and the round-3 block came from exactly such an artefact.

## Implementation Checklist

### [ ] Phase 1: Re-confirm the tree

<!-- parallelizable: false -->

- [ ] Step 1.1: Confirm HEAD and cleanliness in `C:/dev/af-wt/wp2-event-store-roles-r4`: `git -C C:/dev/af-wt/wp2-event-store-roles-r4 log -1 --oneline` and `git -C C:/dev/af-wt/wp2-event-store-roles-r4 merge-base --is-ancestor main HEAD`
  - Why: research §Start Gates Premise (a), (d)
  - Success: HEAD is 7ebde70 or a descendant holding only round-4 tracking artefacts; ancestor check exits 0
  - Validation: the two commands above
- [ ] Step 1.2: Re-read `docs/DECISIONS.md` section headings and decision numbering for every W2 section, and grep for conflict markers (`^(<<<<<<<|=======|>>>>>>>)`)
  - Why: user requirement (DECISIONS.md order); research §Evidence lists :94, :108, :123, :136, :157 and numbering 1-9, 1-10, 1-8, 1-16, 1-16
  - Success: the same order and numbering; no conflict marker. If anything differs, fix only this slice's section (:157-176) and record it in the changes log
  - Validation: `git -C C:/dev/af-wt/wp2-event-store-roles-r4 grep -nE "^(<<<<<<<|=======|>>>>>>>)" -- docs/DECISIONS.md` (no output) and (manual verification) of headings
- [ ] Step 1.3: Re-read `services/api/AGENTS.md` (60 lines)
  - Why: user requirement; research §Evidence
  - Success: Overview, Boundaries, Commands and Conventions read as research recorded and contradict nothing in CLAUDE.md's Commands table; no edit
  - Validation: (manual verification)

### [ ] Phase 2: Record the round

<!-- parallelizable: false -->

- [ ] Step 2.1: Write `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-r4-changes.md`: no source edit, the commands run and their results, the step status. Name the revision-0001 prefix constant by its identifier or describe it; never write its value
  - Why: user requirement (artefacts pass the scan); research §Conventions Observed (DECISIONS.md:175)
  - Success: file exists; contains no copy of the constant's value
  - Validation: Step 3.2

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Stage every change including `.rpi-tracking`: `git -C C:/dev/af-wt/wp2-event-store-roles-r4 add -A .rpi-tracking` (plus any file Phase 1 fixed). Staging only; the main session commits
  - Why: STAGE-INPUT task Verification
  - Success: `git status --short` shows the round-4 artefacts staged
  - Validation: `git -C C:/dev/af-wt/wp2-event-store-roles-r4 status --short`
- [ ] Step 3.2: Run `node scripts/secret-scan.mjs` in the worktree with the artefacts staged
  - Why: user requirement; STAGE-INPUT Verification
  - Success: prints `0 findings`, exit 0
  - Validation: `node scripts/secret-scan.mjs`
- [ ] Step 3.3: Run `node scripts/check.mjs --full` in the worktree (Docker running locally; no cloud call)
  - Why: user requirement; research §Evidence
  - Success: exit 0, last line `check: all 16 steps ok (--full)`
  - Validation: `node scripts/check.mjs --full`
- [ ] Step 3.4: Fix minor issues inline only within this slice's files; anything beyond minor, or any failure in a file not this slice's: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Secret scan clean with round-4 artefacts staged — Command: `node scripts/secret-scan.mjs` — Traces to: user requirement (scan 0 findings)
- Full check green on the rebased tree — Command: `node scripts/check.mjs --full` — Traces to: user requirement (check exits 0)
- No conflict marker in DECISIONS.md — Command: `git grep -nE "^(<<<<<<<|=======|>>>>>>>)" -- docs/DECISIONS.md` (no output) — Traces to: user requirement (DECISIONS.md reads correctly)
- No change under the forbidden domain directory — Command: `git diff --cached --stat main -- services/api/cotraining/domain/` matches what main holds (empty for this slice) — Traces to: user requirement (do not touch domain)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- W2 sections of docs/DECISIONS.md in order, each numbered without gap — How to verify: read headings :94-:176 — Traces to: user requirement
- services/api/AGENTS.md reads correctly — How to verify: read the file — Traces to: user requirement

## Testing

No behaviour changes, so no characterisation is added. The suites are those `node scripts/check.mjs --full` runs: ruff, pytest (845 at research time, with `COTRAINING_REQUIRE_DB=1` so database tests cannot skip silently), mobile Jest, and the compose smoke. The negative control for the scan is the round-3 history itself: the scan flagged the quoted constant in the r2 research artefact until it was reworded, so a quoted value in a round-4 artefact would show as a finding in Step 3.2.

Why it was not caught: N/A - change task, nothing failed

## Falsifiable Verification

- The tracked tree plus round-4 artefacts carries no secret-shaped value. Fails when: `node scripts/secret-scan.mjs` prints a finding count above 0 or exits non-zero.
- The rebased tree passes the full repository check. Fails when: `node scripts/check.mjs --full` exits non-zero or its last line is not `check: all 16 steps ok (--full)`.
- The rebase join of DECISIONS.md left no conflict. Fails when: the conflict-marker grep prints any line, or a W2 section's decision numbering repeats or skips.

## Bug Class and Guard

N/A - change task; no defect class is fixed in this round.

## Risks

- A round-4 artefact quotes the constant and fails the scan once committed — Mitigation: Step 2.1 rule plus Step 3.2 run with the artefacts staged
- Docker unavailable makes `--full` fail on the compose smoke, which reads like a slice failure — Mitigation: record it in the changes log as environment, do not edit code for it; hand back to Review
- A flaky test in the full check — Mitigation: rerun once; record both results; no code change for a flake

## Open Decisions (resolve before implementing)

- None blocking. Dropping the allowlist entry stays for a later slice that owns `scripts/secret-scan.test.mjs` — Recommended: keep it (decision 16). Impact if deferred: none for this round.
- Stale directory `C:/dev/af-wt/wp2-event-store-roles-r3` breaks the platform's already-shipped search — Recommended: David removes it at the next worktree tidy. Impact if deferred: that start-gate check stays untrusted for this slice.

## Out of Scope

- Any edit under `services/api/cotraining/domain/` — Reason: forbidden by the task; dom-state-machines owns it
- Removing the scan allowlist entry or editing `scripts/secret-scan.test.mjs` — Reason: decision 16; file not this slice's
- Style edits to DECISIONS.md or services/api/AGENTS.md — Reason: fix only what fails (research §Alternatives A)
- Commit, push, merge — Reason: the main session owns commits; a merge on the client repo is David's (A10)
- Any cloud call or git remote — Reason: D6 bounds
