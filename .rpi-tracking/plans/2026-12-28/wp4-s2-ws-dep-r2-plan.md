<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-s2-ws-dep-r2 | agent: plan:wp4-s2-ws-dep-r2 -->
# Implementation Plan: wp4-s2-ws-dep re-review round 2 (confirm the rebase integration)

**Research:** `.rpi-tracking/research/2026-12-28/wp4-s2-ws-dep-r2-research.md`
**Date:** 2026-12-28
**Task kind:** change - STAGE-INPUT taskKind; a re-review round that confirms a both-sides rebase resolution and records it
Recurrence verdict: DOWN - integration edits landing unreviewed after a conflicted rebase go down because a fresh sealed review round re-reads every resolved hunk against main

## Overview

Confirm that the rebase of slice `wp4-s2-ws-dep` onto main (600ee3f, 503c803) kept both sides intact, change no source, and record round 2 as one numbered line in the slice's DECISIONS section.

## Objectives

### User Requirements

- "confirm the integration and change nothing else unless it is wrong: precondition 4 is main's (600ee3f) text and 5 is this slice's; the DECISIONS sections are both whole and in order; the open-question line 5 in S-2.md agrees; no other text was lost." — Source: task (STAGE-INPUT)
- "Fix only an integration defect you find." — Source: task
- "Record round 2 in the slice's DECISIONS section in one line." — Source: task
- "Verification: node scripts/check.mjs exits 0 with the slice staged; the new uvicorn test passes." — Source: task
- Bounds (D6): no deploy, az, gh or eas call; no external network (loopback is fine); no git remote; synthetic only; no secrets; do not edit apps/, packages/, infra/ or scripts/spikes/. — Source: task

### Derived Objectives

- No integration defect exists, so the only edit is the round 2 line — Derived from: research §Evidence 1-5, §Selected Approach.
- Make `node scripts/check.mjs` reach exit 0 without the network, or record exactly why it cannot here — Derived from: research §Evidence 6 (the contracts step fails on a missing root `node_modules`, not on the slice).

## Root Cause and Fix

N/A - change: no defect; the research found the integration correct (research §Premise CONFIRMED).

## Context

### Files this plan touches

- `docs/DECISIONS.md` — modify: append item 6 to "W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)" after item 5 (currently line 776, just before `## David's decisions`)
- `docs/spikes/S-2.md` — read-only reference: preconditions 4 (line 38) and 5 (line 39), open question 5 (line 31)
- `services/api/tests/http/test_spike_s2_uvicorn.py` — read-only: run as verification
- `services/api/pyproject.toml`, `services/api/uv.lock`, `services/api/AGENTS.md` — read-only: staged round 1, unchanged
- `.rpi-tracking/reviews/2026-12-28/wp4-s2-ws-dep-review.md` — read-only reference (round 1, Complete)
- `.rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-r2-changes.md` — add (Implement's log)
- `package-lock.json`, root `node_modules/` — read / installed only if `npm ci --offline` succeeds from the local cache (gitignored install; the lockfile must not change)

### Standards to follow

- `CLAUDE.md` (worktree) — `node scripts/check.mjs` is the one verification entry; Repeat threshold: 3.
- `services/api/AGENTS.md` — Python commands run from `services/api` via `uv`.
- `docs/DECISIONS.md` convention — one `W9 decisions (slice <slug>, <date>)` section per slice, numbered bold-lead items (research §Conventions Observed).
- cotraining-D6 bounds (task).

### External dependencies

- `websockets==15.0.1`, uvicorn 0.58 — already locked; nothing new.
- npm local cache — `npm ci --offline` reads only the cache; no registry call.

## Adjacent Code

- `docs/DECISIONS.md:751-766` — main's two W9 sections (wp4-spike-s2-minors, wp6-pact-profile-streak); not changed, the new line goes only in the slice's own section after them.
- `docs/spikes/S-2.md:38` — main's precondition 4 (600ee3f); not changed (research §Evidence 1).
- `docs/spikes/S-2.md:31,39` — the slice's open question 5 and precondition 5; they agree (research §Evidence 4) and are not changed.

## Simplest Version Considered

Add the one round 2 line and run the uvicorn test. This plan adds only an offline attempt to make `check.mjs` reach exit 0 (`npm ci --offline` from the cache), because the task names its exit 0 as verification and research showed the one failing step is the missing install; it changes no tracked file.

## Implementation Checklist

### [ ] Phase 1: Re-confirm the integration

<!-- parallelizable: false -->

- [ ] Step 1.1: Re-read `git -C <worktree> diff --cached docs/spikes/S-2.md docs/DECISIONS.md` and confirm the hunks are exactly those research cites: S-2.md two hunks (line 31 open question 5, line 39 precondition 5) and none at line 38; DECISIONS one 10-line pure addition at 768-777, sitting after the wp6-pact-profile-streak section and before `## David's decisions`
  - Why: user requirement (confirm precondition 4/5, sections whole and in order, open question 5 agrees); research §Evidence 1-4
  - Success: the diff matches; if it does not, stop and record the defect in the changes log before any fix (a fix is allowed only for an integration defect)
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep-r2 diff --cached --numstat` shows deletions only in `docs/spikes/S-2.md` (2) and `services/api/AGENTS.md` (2)
- [ ] Step 1.2: Confirm no text was lost: compare the staged total deletions against research §Evidence 5 (4 in all)
  - Why: user requirement "no other text was lost"; research §Evidence 5
  - Success: 4 deletions, each one a line the slice deliberately replaced
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep-r2 diff --cached --numstat`

### [ ] Phase 2: Record round 2

<!-- parallelizable: false -->

- [ ] Step 2.1: Append item 6 to the "W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)" list in `docs/DECISIONS.md`, directly after item 5 ("uvicorn's ping defaults ...") and before the blank line preceding `## David's decisions`, one line: `6. **Round 2 (re-review after the rebase onto 600ee3f and 503c803).** The integration was read and holds: precondition 4 is main's 600ee3f text and 5 is this slice's, open question 5 agrees, both earlier W9 sections are whole and this one follows them; nothing was lost.`
  - Why: user requirement "Record round 2 in the slice's DECISIONS section in one line"; research §Implementation impact
  - Success: the DECISIONS staged/unstaged diff against HEAD is the round 1 hunk plus exactly one added line, no deletion
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep-r2 diff HEAD --numstat docs/DECISIONS.md` reads `11	0`
- [ ] Step 2.2: Stage the edit with `git -C <worktree> add docs/DECISIONS.md` so check.mjs runs "with the slice staged"
  - Why: user requirement (verification with the slice staged)
  - Success: `git diff` (unstaged) for `docs/DECISIONS.md` is empty
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep-r2 diff --quiet docs/DECISIONS.md`

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Run the new uvicorn test from `services/api`: `uv run --offline pytest tests/http/test_spike_s2_uvicorn.py -q`
  - Why: user requirement (the new uvicorn test passes); research §Evidence 6
  - Success: 3 passed
  - Validation: the command's exit 0
- [ ] Step 3.2: Install the root Node workspaces offline: `npm ci --offline` at the worktree root (cache only, no registry)
  - Why: research §Evidence 6 (contracts step needs `openapi-typescript`), §Alternative B (the registry is out of bounds, the cache is not)
  - Success: exit 0 and `git status --porcelain package-lock.json` empty; on a cache miss (ENOTCACHED) do not retry online, do not junction or copy `C:/dev/cotraining/node_modules`, record the error and go to Step 3.3 anyway
  - Validation: `test -x node_modules/.bin/openapi-typescript`
- [ ] Step 3.3: Run `node scripts/check.mjs` at the worktree root
  - Why: user requirement (check.mjs exits 0 with the slice staged)
  - Success: exit 0; if Step 3.2 failed, the only failing step is `contracts` (or a later mobile step) on the missing install, recorded verbatim in the changes log as an environment gap for the main session to rerun with its `node_modules`
  - Validation: the command's exit code, recorded
- [ ] Step 3.4: Fix minor issues inline only if they are in the round 2 line (wording, list numbering)
- [ ] Step 3.5: For anything beyond that (a failing slice test, an integration defect): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The uvicorn loopback test passes — Command: `uv run --offline pytest tests/http/test_spike_s2_uvicorn.py -q` (in `services/api`) — Traces to: user requirement (verification)
- The repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (verification); research §Evidence 6
- The only change beyond round 1 is one added DECISIONS line — Command: `git -C C:/dev/af-wt/wp4-s2-ws-dep-r2 diff --cached --numstat -- docs services` — Traces to: user requirement "change nothing else"
- No tracked file under apps/, packages/, infra/ or scripts/spikes/ changed — Command: `git -C C:/dev/af-wt/wp4-s2-ws-dep-r2 diff --cached --name-only -- apps packages infra scripts/spikes` (empty) — Traces to: task bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- If check.mjs could not reach exit 0 offline: the main session reruns `node scripts/check.mjs` with root `node_modules` installed before landing — How to verify: run it in a session with the dependencies — Traces to: research §Open Decisions (check.mjs exit 0)

## Testing

No behaviour changes in this round: the edit is one documentation line. The characterisation is the existing suite run whole by `check.mjs` (research: pytest 1866 passed) plus the slice's loopback test (3 passed). Negative control: Step 1.1 compares the staged diff with research's cited hunks; any extra hunk or deletion fails it.

Why it was not caught: N/A - change, not a bug.

## Falsifiable Verification

- Precondition 4 in `docs/spikes/S-2.md` is main's text. Fails when: `git diff --cached docs/spikes/S-2.md` shows a hunk touching line 38.
- The DECISIONS sections are whole and in order. Fails when: `git diff --cached docs/DECISIONS.md` shows any deleted line, or the slice's section header is not after `W9 decisions (slice wp6-pact-profile-streak` and before `## David's decisions` (`grep -n "^## " docs/DECISIONS.md`).
- No other text was lost. Fails when: `git diff --cached --numstat` sums to more than 4 deletions.
- The uvicorn test passes. Fails when: pytest reports any failure or error in `test_spike_s2_uvicorn.py`.
- check.mjs exits 0. Fails when: its exit code is non-zero, and the failing step is anything but the documented missing-install gap.

## Bug Class and Guard

N/A - change: no defect class; the research confirmed the integration.

## Risks

- `npm ci --offline` misses the cache — Mitigation: no online retry and no junction into the main checkout's `node_modules` (a junction removed carelessly deletes the target); record and hand check.mjs exit 0 to the main session.
- `npm ci` rewrites `package-lock.json` — Mitigation: `npm ci` never writes the lock; Step 3.2 checks `git status` on it anyway.
- The round 2 line itself reads as an integration edit to the seal — Mitigation: it is inside the slice's own section, an addition only; round 2's review seals the new tree.

## Open Decisions (resolve before implementing)

- check.mjs exit 0 needs root `node_modules`; offline install may fail here — Recommended: attempt `npm ci --offline`; if it fails, record it and let the main session rerun check.mjs with its dependencies before landing. Impact if deferred: the slice lands with check.mjs green only up to `contracts` in this worktree.

## Out of Scope

- Re-resolving either conflict differently — Reason: research §Alternative A; both sides are intact, and a changed line is an integration edit.
- Any change to apps/, packages/, infra/, scripts/spikes/ — Reason: task bounds.
- `npm ci` against the registry, any deploy, az, gh or eas call, any git remote — Reason: cotraining-D6.
- Committing, rebasing or sealing — Reason: the main session owns commits and seals.
