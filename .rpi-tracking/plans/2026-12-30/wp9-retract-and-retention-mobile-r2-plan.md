<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile-r2 | agent: plan:wp9-retract-and-retention-mobile-r2 -->
# Implementation Plan: wp9-retract-and-retention-mobile round 2 (confirm round 1 on main ea24027, record it in one line)

**Research:** `.rpi-tracking/research/2026-12-30/wp9-retract-and-retention-mobile-r2-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; this round confirms the staged round-1 slice on the new main and records the confirmation; no code changes unless a defect shows
Recurrence verdict: DOWN - the class "an unreviewed round carried onto a moved main without a recorded re-check" goes down by a written re-confirmation against main's routes plus a full check.mjs run on the rebased tree

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp9-retract-and-retention-mobile-r2`, branch `run/wp9-retract-and-retention-mobile-r2`, base ea24027. Every path below is relative to the worktree. Build, test and lint commands come from the worktree's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`), never the platform's. Unattended run: the research's Selected Approach is planned as recommended; nothing new needed asking. This plan was written in the planner's own context (no Agent tool). Round 1's plan (`.rpi-tracking/plans/2026-12-29/wp9-retract-and-retention-mobile-plan.md`) stays the contract for the staged slice files; this plan adds only round 2's step.

## Overview

Confirm that round 1's staged slice (Settings: Download my data and Delete my account) is correct on main ea24027 against its plan and against `services/api/cotraining/http/me.py`, change no code, and add one line (item 12) to the slice's `## W11 decisions` section in `docs/DECISIONS.md` recording round 2.

## Objectives

### User Requirements

- "confirm round 1 on the new main against its plan and against the API on main (services/api erasure and export routes, read-only), and change nothing unless it is a defect or an integration defect." — Source: STAGE-INPUT `task`
- "Then record round 2 in the slice's DECISIONS section in one line." — Source: STAGE-INPUT `task`
- "The plan must list every file it writes." — Source: STAGE-INPUT `task`
- Bounds (D6): no camera, media, push or realtime I/O; no real users; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote; no edit to `services/`, `scripts/spikes/` or `infra/`. — Source: STAGE-INPUT `task`
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT `task`

### Derived Objectives

- No slice source file changes: research found no defect or integration defect (routes, shapes, statuses and settings numbers equal round 1's assumptions; main's two commits reach no file under `apps/mobile`, `packages/contracts` or `me.py`) — Derived from: research §Selected Approach, §Evidence
- The round 2 line is item 12 of the existing W11 section, not a new section — Derived from: research A3, §Alternatives B
- The full chain runs on ea24027 (round 1 ran it on b9c0a5e only) — Derived from: research §Evidence "The full chain on ea24027 has not been run by this stage"

## Root Cause and Fix

N/A - a change (a confirmation round), not a bug: round 1 stopped on a tooling fault (empty conformance baseline), not a code fault.

## Context

### Files this plan touches

Written by this round:

- `docs/DECISIONS.md` — modify: add item 12 at the end of `## W11 decisions (slice wp9-retract-and-retention-mobile, 2026-12-29)`, directly before `## David's decisions`
- `.rpi-tracking/changes/2026-12-30/wp9-retract-and-retention-mobile-r2-changes.md` — add: the implementer's changes log (the implement stage's own artefact)

Read-only references (staged by round 1, unchanged by this plan unless Step 2.1 finds a defect):

- `apps/mobile/lib/api/account.ts`, `apps/mobile/lib/api/account.test.ts`, `apps/mobile/lib/api/http.ts`
- `apps/mobile/features/account/` (`rules.ts`, `rules.test.ts`, `view.ts`, `view.test.ts`, `export-file.ts`, `queries.ts`, `DeleteAccountPanel.tsx`, `DeleteAccountPanel.test.tsx`, `DownloadDataPanel.tsx`, `DownloadDataPanel.test.tsx`)
- `apps/mobile/features/settings/SettingsScreen.tsx`, `apps/mobile/features/settings/SettingsScreen.test.tsx`
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts`, `apps/mobile/AGENTS.md`, `docs/STORE-METADATA.md`
- `services/api/cotraining/http/me.py:32-40,128-133,219-302`, `services/api/cotraining/settings.py:171,173,180`, `packages/contracts/src/schema.d.ts:1146-1155` (API and contract on main; never edited)
- Round 1's tracking files under `.rpi-tracking/*/2026-12-29/` (never edited)

### Standards to follow

- `CLAUDE.md` (worktree) — `node scripts/check.mjs` is the verification; repeat threshold 3; the main session owns commits.
- `apps/mobile/AGENTS.md` — applies only if Step 2.1 finds a defect in mobile code.
- `docs/DECISIONS.md:899-910` — numbered items, each marked unattended and overridable; later-round findings land as numbered items in the same section (`:891-895`).

### External dependencies

- None new. `npm ci` from the worktree's lockfile (`package-lock.json` must stay unchanged).

## Adjacent Code

- `docs/DECISIONS.md:891-895` — main's W11b section (slice wp9-report-blocker-profile), directly above the W11 section; not changed: a different slice.
- `docs/DECISIONS.md` `## David's decisions` — directly below the W11 section; not changed: David's record only.
- `services/api/cotraining/app/trust/commands.py` — main's 8c423de change; reaches report routes only, not `/v1/me`; not changed (bounds).

## Simplest Version Considered

The smallest change that meets the task: one line appended to the W11 section, after the full chain confirms the staged slice on ea24027. This plan adds nothing beyond it; the defect branch (Step 2.1) exists only because the task allows a fix for a defect or an integration defect that the chain surfaces.

## Implementation Checklist

### [ ] Phase 1: Install and confirm the tree

<!-- parallelizable: false -->

- [ ] Step 1.1: Run `npm ci` in the worktree and confirm the staged set is round 1's
  - Why: CLAUDE.md install step; research §Start Gates Premise (2)
  - Success: `npm ci` exits 0; `git -C <worktree> status --short package-lock.json` prints nothing; `git -C <worktree> diff --cached --name-only` lists the 23 round-1 paths and no path under `services/`, `scripts/spikes/`, `infra/` or `packages/`
  - Validation: `npm ci && git status --short package-lock.json && git diff --cached --name-only`
- [ ] Step 1.2: Confirm nothing main changed since b9c0a5e reaches the slice
  - Why: research §Research Questions 1, §Evidence
  - Success: `git diff b9c0a5e HEAD --stat -- apps/mobile packages services/api/cotraining/http/me.py services/api/cotraining/settings.py docs/STORE-METADATA.md` prints nothing
  - Validation: that command

### [ ] Phase 2: Record round 2

<!-- parallelizable: false -->

- [ ] Step 2.1: Only if Phase 1 or Phase 3 shows a defect or integration defect in a round-1 file: stop, record it in the changes log under `## Blockers` with file:line and the failing output, and hand back to Review; do not silently patch beyond a one-line integration fix in an `apps/mobile` or `docs` file
  - Why: STAGE-INPUT `task` ("change nothing unless it is a defect or an integration defect"); research found none
  - Success: either no defect (step marked not needed in the changes log), or the defect is named with evidence
  - Validation: (manual verification) the changes log's `## Blockers`
- [ ] Step 2.2: Add item 12 at the end of the W11 section of `docs/DECISIONS.md`, after item 11 and before the blank line preceding `## David's decisions`, as one line:
  `12. **Round 2 (2026-12-30): confirmed on main ea24027, no code changed.** Round 1 stopped on a conformance tooling fault (an empty baseline), not a code fault, and was never reviewed; round 2 re-checked the staged slice against its plan and against \`me.py\`'s erasure and export routes, shapes and refusals and \`settings.py\`'s numbers on main, found no defect or integration defect, and ran \`node scripts/check.mjs\` with the slice staged.`
  - Why: STAGE-INPUT `task` ("record round 2 in the slice's DECISIONS section in one line"); research §Selected Approach, A3
  - Success: `grep -n "^12\. \*\*Round 2 (2026-12-30)" docs/DECISIONS.md` prints exactly one line, whose number is greater than the `## W11 decisions` heading's and smaller than `## David's decisions`'; `git diff -- docs/DECISIONS.md` (unstaged against the staged copy) shows one added line and nothing removed
  - Validation: `grep -n "^## W11 decisions\|^12\. \*\*Round 2\|^## David's decisions" docs/DECISIONS.md && git diff --numstat -- docs/DECISIONS.md`
- [ ] Step 2.3: Stage `docs/DECISIONS.md` (`git add docs/DECISIONS.md`) so the slice stays staged; never commit
  - Why: STAGE-INPUT verification "with the slice staged"; CLAUDE.md (main session owns commits)
  - Success: `git diff --name-only` prints nothing for `docs/DECISIONS.md`; `git log -1 --format=%H` still prints ea24027a1d2db131fb7b5aa926c95891bb849308
  - Validation: `git diff --name-only -- docs/DECISIONS.md && git log -1 --format=%H`

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Run project-wide validation with the slice staged
  - Commands: `node scripts/check.mjs` (from the worktree root)
  - Success: exit 0; the mobile step reports every suite passing (round 1: 97 suites, 1485 tests on b9c0a5e; the count may differ on ea24027, all must pass)
- [ ] Step 3.2: Fix minor issues inline (formatting of the one added line only)
- [ ] Step 3.3: For anything beyond minor: stop, document under `## Blockers` in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full chain passes with the slice staged on ea24027 — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT verification
- The round 2 line exists once inside the W11 section — Command: `grep -n "^## W11 decisions\|^12\. \*\*Round 2\|^## David's decisions" docs/DECISIONS.md` — Traces to: user requirement "record round 2 in one line"
- No forbidden path is touched and the lockfile is unchanged — Command: `git status --short -- services scripts/spikes infra packages package-lock.json` prints nothing — Traces to: bounds (D6)
- No commit was made — Command: `git log -1 --format=%H` prints ea24027a1d2db131fb7b5aa926c95891bb849308 — Traces to: CLAUDE.md (main session owns commits)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Round 1's open decisions (W11 items 2, 3, 5, 6, 7, 10) still read as David wants — How to verify: David reads `docs/DECISIONS.md` W11 at the gate — Traces to: research §Open Decisions
- Device check of the confirmation and the ready line (VoiceOver, TalkBack, largest text, da and en) — How to verify: David on a TestFlight build — Traces to: W11 item 11

## Testing

No behaviour changes this round, so no new characterisation is needed: round 1's tests are the characterisation of the slice (research ran 11 targeted suites, 111 tests, green on this tree). This round runs the whole chain (`node scripts/check.mjs`: secret scan, scripts tests, infra verify, ruff, mypy, pytest, contracts, mobile lint, typecheck and test) on ea24027 with the slice staged. Negative control: round 1's `rules.test.ts` drift test already fails if `settings.py`'s `erasure_completion_days` or `export_ttl_hours` change on main, so a main-side numeric drift would show red in Step 3.1.

Why it was not caught: N/A - a change, not a bug.

## Falsifiable Verification

- The staged slice is correct on ea24027. Fails when: `node scripts/check.mjs` exits non-zero, or any mobile suite under `features/account`, `features/settings` or `lib/api/account` reports a failure.
- Main's changes since b9c0a5e do not reach the slice. Fails when: `git diff b9c0a5e HEAD --stat -- apps/mobile packages services/api/cotraining/http/me.py services/api/cotraining/settings.py` prints any file.
- Round 2 is recorded in one line in the slice's section. Fails when: the grep in Step 2.2 prints zero or two `12. **Round 2` lines, or its line number falls outside the W11 section, or `git diff --cached --numstat -- docs/DECISIONS.md` against round 1's staged copy shows more than one added line.
- Nothing outside the bounds changed. Fails when: `git status --short -- services scripts/spikes infra packages package-lock.json` prints any path.

## Bug Class and Guard

N/A - a change (confirmation round), not a bug; no defect class is being fixed.

## Risks

- The full chain fails on something unrelated to the slice (an environment fault such as a missing Bicep CLI or Docker) — Mitigation: record the failing step and output in the changes log; compare by running `node scripts/check.mjs` on a clean ea24027 only if needed to tell slice from environment; do not patch outside the bounds.
- The added line conflicts with main's DECISIONS on a later rebase — Mitigation: it is appended inside the slice's own section, after main's W11b section; a keep-both resolution keeps the seal's `rebased` path.
- `npm ci` rewrites `package-lock.json` — Mitigation: Step 1.1 checks it prints nothing; if it changes, restore with `git checkout -- package-lock.json` and record it.

## Open Decisions (resolve before implementing)

- None new this round — Recommended: proceed. Round 1's open decisions stand (W11 items 2, 3, 5, 6, 7, 10), each overridable by David at the gate. Impact if deferred: none for this round.
- A note for the gate, not a decision: the slice is still uncommitted; the main session commits it with the review seals after round 2's review, and on this client repository the merge to main is David's (A10).

## Out of Scope

- Rewriting or polishing round 1's code or copy (the `accountData` name, wording, structure) — Reason: the task allows changes only for a defect; research §Alternatives A.
- A new `## W11c decisions` section — Reason: the task names the slice's existing section and one line; research §Alternatives B.
- The export file adapter (`expo-file-system`, `expo-sharing`, a development build) — Reason: new dependencies and a build are David's decision; W11 item 3.
- Screen 24 (retract a snap) — Reason: needs the media pipeline D6 holds and David's retract decision; W11 item 10.
- Any edit to `services/`, `scripts/spikes/`, `infra/`, `packages/`; any deploy, az, gh, eas or git remote call; any commit — Reason: bounds (D6), A10, CLAUDE.md.
