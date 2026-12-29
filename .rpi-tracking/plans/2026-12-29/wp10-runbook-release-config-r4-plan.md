<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: plan:wp10-runbook-release-config-r4 -->
# Implementation Plan: wp10-runbook-release-config, re-review round 4 (confirm on main 15ae3bd)

**Research:** `.rpi-tracking/research/2026-12-29/wp10-runbook-release-config-r4-research.md`
**Date:** 2026-12-29
**Task kind:** change - STAGE-INPUT taskKind; the round confirms an already staged docs-and-config slice on a new main and records it
Recurrence verdict: DOWN - the class "a slice landing on a base its review never saw" goes down because this round re-confirms the staged slice against main 15ae3bd and records the base in DECISIONS item 9, which the review seal then fingerprints

## Overview

Confirm that rounds 1 to 3 of wp10-runbook-release-config still hold on main 15ae3bd and add one line, item 9, for round 4 to the slice's W10 section in `docs/DECISIONS.md`; no other file changes.

## Objectives

### User Requirements

- "confirm the slice on the new main and change nothing unless it is an integration defect (main gained 15ae3bd, a one-line S-2 runbook change)" — Source: STAGE-INPUT task
- "Record round 4 in the slice's DECISIONS section in one line." — Source: STAGE-INPUT task
- "Docs and config only." / "Do not edit services/, apps/ code or scripts/spikes/." — Source: STAGE-INPUT task, Bounds
- "no real users; synthetic only; no secrets or key files; no deploy, az, gh, eas or store call; no git remote." — Source: STAGE-INPUT task, Bounds
- "node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT task, Verification

### Derived Objectives

- No integration defect exists to fix: the only delta 94c4633..15ae3bd is `docs/spikes/S-2.md` (1+/1-), which the slice does not stage, and the slice's two S-2 references (`docs/RUNBOOK.md:55`, `:85`) stay true — Derived from: research §Start Gates (Premise), §Evidence Codebase
- Leave union F-m1 (STORE-METADATA deletion lines) and F-m2 (RUNBOOK hosted erasure login) to the erasure integration round, and round 3's two Minors (STORE-METADATA:7, :184) to the next touch — Derived from: research §Alternatives A and B, task text
- State honestly whether `check.mjs` reached exit 0 and, if not, the environmental cause — Derived from: research §Verification state

## Root Cause and Fix

N/A - change task: no defect; the round confirms and records.

## Context

### Files this plan touches

- `docs/DECISIONS.md` — modify: add item 9 after item 8 (currently line 794), before `## David's decisions` (line 796)
- `docs/RUNBOOK.md` — read-only reference (S-2 lines 55, 85; report-queue line 74; open items 85-86)
- `docs/STORE-METADATA.md` — read-only reference
- `docs/spikes/S-2.md` — read-only reference (main's 15ae3bd change)
- `apps/mobile/eas.json`, `apps/mobile/eas-submit.test.ts`, `docs/RELEASE-ANDROID.md`, `docs/RELEASE-IOS.md`, `apps/mobile/AGENTS.md`, `CLAUDE.md` — read-only: staged by rounds 1 to 3, unchanged here
- `.rpi-tracking/changes/2026-12-29/wp10-runbook-release-config-r4-changes.md` — add (the implement stage's own log)

### Standards to follow

- Worktree `CLAUDE.md` (cotraining) — `node scripts/check.mjs` is the one verification entry point; Repeat threshold: 3
- `docs/DECISIONS.md:783-794` — round entries are one numbered paragraph naming the round, its cause and its branch
- rpi-conventions — provenance line on the changes log; never commit, push or stash

### External dependencies

- None new. `check.mjs` needs the root `node_modules` (`npm ci`) for `contracts` and the mobile steps, and a compose Postgres on 127.0.0.1:4711 for `services/api/tests/db/` (research §Verification state).

## Adjacent Code

- `docs/DECISIONS.md:794` item 8 — round 3's entry; it states the assumption that wp9-report-block-admin lands in the same wave. It does not change: the sibling wp9-report-block-admin-r4 is cut from the same 15ae3bd and lands beside this slice (task), so item 9 says the assumption still holds.
- Sibling worktree `C:/dev/af-wt/wp9-report-block-admin-r4` stages its own `docs/DECISIONS.md` and `apps/mobile/AGENTS.md` changes; round 3's union review (RT6) kept both slices' blocks byte for byte. Not edited here; a land-time concern only.

## Simplest Version Considered

The smallest change meeting the task is exactly this plan: one appended DECISIONS line plus the verification run. Nothing is added to it; folding in round 3's Minors or the erasure round's F-m1/F-m2 was rejected (research §Alternatives A, B).

## Implementation Checklist

### [ ] Phase 1: Re-confirm the base and record round 4

<!-- parallelizable: false -->

- [ ] Step 1.1: Confirm the base and the staged set in the worktree, read only: `git -C C:/dev/af-wt/wp10-runbook-release-config-r4 rev-parse HEAD` is `15ae3bd6383f59107d149eea39f456f2dcec6299`, `git -C ... diff --stat 94c4633 15ae3bd` lists only `docs/spikes/S-2.md`, and `git -C ... diff --cached --name-only` outside `.rpi-tracking/` lists the nine slice files and not `docs/spikes/S-2.md`
  - Why: research §Start Gates (Premise); user requirement "confirm the slice on the new main"
  - Success: all three outputs match; any other file in the main delta or the staged set is an integration question: stop and record it in the changes log, do not edit
  - Validation: the three git commands above
- [ ] Step 1.2: Add item 9 to `docs/DECISIONS.md` directly after item 8 (line 794), keeping the blank line before `## David's decisions`. One paragraph, this content: `9. **Re-review round 4 (wave W10d; branch \`run/wp10-runbook-release-config-r4\`, cut from main 15ae3bd).** Rounds 1 to 3 re-confirmed unchanged on the new main: main's only change since round 3, \`docs/spikes/S-2.md\`, does not touch this slice, and the RUNBOOK's S-2 lines stay true. No other file changed. The erasure integration round updates the STORE-METADATA deletion lines (union F-m1) and the RUNBOOK open items on the hosted erasure login (union F-m2); item 8's assumption holds because wp9-report-block-admin lands beside this slice.`
  - Why: user requirement "Record round 4 in the slice's DECISIONS section in one line"; research §Selected Approach and pattern reference `docs/DECISIONS.md:783-794`
  - Success: `grep -n "^9\. \*\*Re-review round 4" docs/DECISIONS.md` prints one line between line 794 and `## David's decisions`; `git diff -- docs/DECISIONS.md` (unstaged vs staged) shows exactly one added line and one blank line at most
  - Validation: `git -C C:/dev/af-wt/wp10-runbook-release-config-r4 diff -- docs/DECISIONS.md`
- [ ] Step 1.3: Stage nothing else; confirm `git -C ... diff --name-only` (unstaged) lists only `docs/DECISIONS.md` (plus the changes log under `.rpi-tracking/`)
  - Why: user requirement "change nothing unless it is an integration defect"; Bounds
  - Success: no file under `services/`, `apps/` or `scripts/spikes/` in `git status --short` beyond the round 1-3 staged entries
  - Validation: `git -C C:/dev/af-wt/wp10-runbook-release-config-r4 status --short`

### [ ] Phase 2: Validation

<!-- parallelizable: false -->

- [ ] Step 2.1: Run `node scripts/check.mjs` in the worktree with the slice staged (one DB-test run at a time across the machine)
  - Why: user requirement "node scripts/check.mjs exits 0 with the slice staged"
  - Success: exit 0
- [ ] Step 2.2: If it fails on `contracts` with "openapi-typescript is not installed", run `npm ci` at the worktree root (lockfile unchanged, `node_modules` gitignored) and rerun Step 2.1
  - Why: research §Verification state, Run 2
  - Success: `contracts` and the mobile steps (lint, typecheck, test, including `apps/mobile/eas-submit.test.ts`) pass; `git status --short` shows no lockfile change
- [ ] Step 2.3: If `pytest` fails only in `services/api/tests/db/` with the `ct_owner` password error (SQLSTATE XX000), do not reset or recreate the shared compose Postgres (shared state, other slices use it). Cite the research's recorded identical red on main (`services/api/tests/db/test_trigger.py` in C:/dev/cotraining at 15ae3bd, research §Verification state Run 1) rather than run another DB-test run on the shared database, then rerun the check with `COTRAINING_TEST_DB_PORT=4799` so the DB tests skip, as round 3 ran, and record both runs and their causes in the changes log
  - Why: research §Verification state, Run 1 and Open Decisions item 1
  - Success: the changes log names each failing step, its cause and the matching red on main; every other step is ok
- [ ] Step 2.4: Fix minor issues inline only in `docs/DECISIONS.md` item 9 (wording, Markdown); anything else that fails because of the slice is not minor: stop, document it in the changes log, hand back to Review
  - Success: the changes log's `## Plan step status` marks each step `[x]` or `[?]` with its evidence

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The worktree is on main 15ae3bd and the main delta is only `docs/spikes/S-2.md` — Command: `git -C C:/dev/af-wt/wp10-runbook-release-config-r4 rev-parse HEAD` and `git -C ... diff --stat 94c4633 15ae3bd` — Traces to: research §Start Gates
- DECISIONS item 9 exists once in the W10 section — Command: `grep -n "^9\. \*\*Re-review round 4" docs/DECISIONS.md` — Traces to: user requirement "Record round 4"
- Only `docs/DECISIONS.md` changed in this round outside `.rpi-tracking/` — Command: `git -C ... diff --name-only` — Traces to: user requirement "change nothing"
- The verification passes — Command: `node scripts/check.mjs` (exit 0) — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- If `check.mjs` cannot reach exit 0 in the worktree for environmental reasons only (shared Postgres role state), the lander runs it once on a clean compose Postgres before landing — How to verify: David or the lander runs `node scripts/check.mjs` after `npm ci` with the compose stack in a clean state and compares any `tests/db/` red with main — Traces to: research §Open Decisions item 1
- The docs' statements about wp9-report-block-admin (decisions 4, 8, 10, 11; the 24-hour target; the 404 on an unset allow-list) still match the sibling r4 tree — How to verify: the reviewer compares `C:/dev/af-wt/wp9-report-block-admin-r4` staged content with `docs/RUNBOOK.md:74-75` and `docs/STORE-METADATA.md:122, 134, 145, 161, 184-185`, read only — Traces to: research §Open Decisions item 2

## Testing

No behaviour changes, so no new characterisation is needed: the slice's own guard, `apps/mobile/eas-submit.test.ts`, already characterises `eas.json` and runs inside `check.mjs`'s mobile test step. The suite is `node scripts/check.mjs` (secret scan, scripts tests, infra verify, Python lint, type and tests, contracts, mobile lint, typecheck, test). Negative control: none added; this round adds a sentence of prose, which no test reads.

Why it was not caught: N/A - change task, no defect.

## Falsifiable Verification

- The slice is staged on main 15ae3bd with no overlap with main's delta. Fails when: `git rev-parse HEAD` prints anything but 15ae3bd6383f..., or `git diff --cached --name-only` lists `docs/spikes/S-2.md`.
- Round 4 is recorded in one line. Fails when: `grep -c "^9\. \*\*Re-review round 4" docs/DECISIONS.md` prints 0 or 2, or the line sits outside the W10 section (after `## David's decisions`).
- Nothing else changed. Fails when: `git diff --name-only` lists any path other than `docs/DECISIONS.md` outside `.rpi-tracking/`.
- The check passes with the slice staged. Fails when: `node scripts/check.mjs` exits non-zero on any step whose failure is not the documented environmental cause matched on main.

## Bug Class and Guard

N/A - change task: no defect class is fixed; the round confirms a staged slice.

## Risks

- `check.mjs` red in the worktree for environmental reasons (shared Postgres role state, missing `node_modules`) reads like a slice failure — Mitigation: Steps 2.2 and 2.3 isolate each cause, compare with main, and record it; the shared Postgres is never reset by this slice.
- `npm ci` rewrites `package-lock.json` — Mitigation: `npm ci` never writes the lockfile; Step 2.2 checks `git status` for it anyway.
- Sibling wp9-report-block-admin-r4 also edits `docs/DECISIONS.md` and `apps/mobile/AGENTS.md` — Mitigation: each slice adds its own block; the union review checks they survive byte for byte, as RT6 did in round 3.

## Open Decisions (resolve before implementing)

- `check.mjs` may not reach exit 0 in this worktree because of the shared compose Postgres role state — Recommended: skip the DB tests with `COTRAINING_TEST_DB_PORT=4799` as round 3 did, record the matched red on main, and have the lander run one clean check before landing; never reset the shared database from this slice. Impact if deferred: the slice's verification requirement stays partly manual. (Assumed unattended.)
- Whether the sibling r4 changed any statement the docs make about it — Recommended: the review stage compares read only (Manual criteria above); this plan changes no such line. Impact if deferred: a wrong cross-slice statement could land, caught at the union review at the latest.

## Out of Scope

- Union F-m1 (STORE-METADATA deletion lines) and F-m2 (RUNBOOK hosted erasure login) — Reason: the erasure integration round updates them with its code (task; research §Alternative B).
- Round 3's two Minors (STORE-METADATA:7 Status list, :184 UGC VERIFY row) — Reason: not integration defects; deferred to the next touch (research §Alternative A).
- Any edit under `services/`, `apps/` code or `scripts/spikes/`; any deploy, az, gh, eas or store call; any git remote, commit or push — Reason: task Bounds; the main session owns commits.
- Resetting the shared compose Postgres — Reason: shared state across slices; it is the lander's or David's.
