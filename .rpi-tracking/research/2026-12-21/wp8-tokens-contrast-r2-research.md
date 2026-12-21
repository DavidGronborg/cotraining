<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: research:wp8-tokens-contrast-r2 -->
# Research: wp8-tokens-contrast round 2 (re-verification on the rebased tree)

**Commit:** 72a7a558eab5c85d6494f49e8ddbb0c4b6ddda17
**Branch:** run/wp8-tokens-contrast-r2
**Repo:** cotraining
**Date:** 2026-12-21

Round 2 of the W2 slice wp8-tokens-contrast (OKLCH tokens, sRGB conversion, WCAG AA contrast test). The round-1 review passed (`.rpi-tracking/reviews/2026-12-21/wp8-tokens-contrast-review.md`, Complete, 0 critical, 0 major, 4 minor). Main moved by two hosting commits. This research confirms the round-1 work still passes on the rebased branch and clears any Outstanding item that needs no device. It selects no code change.

## Scope and Success Criteria

- Scope in: re-run `node scripts/check.mjs`; confirm main's two new commits touch no slice file; clear the review's Outstanding items that need no device. Out: any code, test or doc change, the four minor findings (RT1, RT6, RT7, RT8) and the necessity options (RT14, RT16), which the task forbids ("Make no other change").
- Assumptions:
  - The Already shipped hits are this slice's own round-1 work (see below), so the gate records NO. A strict reading of "in progress in another branch" would block a round 2 of the same slice, which cannot be the intent.
  - The platform CSS under `delivery/cotraining/prototypes/duo/` in the AgentFabrikken repository may be read (read-only) for the transcription check; nothing there was edited.
- Success criteria for this research:
  - The planner can begin without re-investigating whether round 1 still passes.
  - Each Outstanding item is dispositioned as cleared or still open, with evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-tokens-contrast --term wp8-tokens-contrast --term clippedTokens --term oklch --repo C:/dev/af-wt/wp8-tokens-contrast-r2` exited 1 with 52 hits. Every commit-bearing hit is the round-1 commit 72a7a55 on this branch (`git branch --contains 72a7a55` lists only run/wp8-tokens-contrast-r2); the worktree hits are the round-1 worktree `C:/dev/af-wt/wp8-tokens-contrast` and tracking notes in other slices' worktrees that name it. Main (017fc39) holds none of it: `git diff --name-only main HEAD` lists only the slice's files and tracking. Disposition: same change, but it is this round's own predecessor, not a duplicate.
- Task kind: change - STAGE-INPUT taskKind; round 2 re-verifies and extends the shipped round-1 work.
- Premise: CONFIRMED - the claims the task rests on, each checked today: (1) round-1 work is committed on this branch, `git log` shows 72a7a55 above 017fc39; (2) the merge-base with main is 017fc39, main's tip (`git merge-base main HEAD` = 017fc399e5...); (3) main's two newer commits touch no slice file: 10af598 and 017fc39 are the hosting commits, and `git diff --name-only main HEAD` outside `.rpi-tracking` lists exactly the slice paths (apps/mobile/AGENTS.md, lib/theme.ts, lib/theme.test.ts, lib/tokens/*, docs/DECISIONS.md); (4) check.mjs exits 0 (below).

## Research Questions

- Does round 1 still pass on the rebased tree? Yes: `node scripts/check.mjs` (after `npm ci`) exited 0, "all 14 steps ok (--fast)": secret scan, scripts tests, infra verify, ruff, mypy, 133 pytest, scan, contracts, mobile lint, mobile typecheck, mobile test (10 suites, 170 tests, 0 failures). Log: `C:/dev/af-wt/check-wp8r2.log`.
- Does the secret scan now read the slice's files? Yes. The review's third Outstanding item asked for a rerun after commit, because the scan reads tracked and staged files only. The slice is committed in 72a7a55 and the scan step passed on this tree. Cleared.
- Do the transcribed OKLCH values match the platform CSS value for value (review Outstanding item 1)? Yes. A read-only script (scratchpad `xcheck.mjs`, outside the worktree) parsed `tokens.base.css` and `tokens.take.css`, resolved `var(--neutral-N)`, `var(--brand-N)`, `var(--hue-brand)` and `light-dark()`, and compared every entry of `colorSource` in both themes against `source.ts`: 110 entries compared (55 tokens x light and dark), 0 mismatches, every token has a CSS counterpart. This clears the item the review marked "Partly covered". Tolerance 1e-9, so it covers L, C, h and alpha.
- Is David's look at a dev build clearable without a device? No. It stays open.

## Selected Approach

No code change: record round 2 as a re-verification with nothing to change.

**Rationale:** The check passes on the rebased tree, the two new main commits touch no slice file, and the one clearable Outstanding item (the value-for-value transcription check) found 0 mismatches. The task says "If nothing needs changing, record that in the changes log" and "Make no other change". The four minor review findings are test hardening and a necessity option; the task excludes them, so they stay carried forward as Follow-Up Work.

**Pattern reference:** `.rpi-tracking/reviews/2026-12-21/wp8-tokens-contrast-review.md` "Outstanding (not findings)" and "Follow-Up Work".

**Implementation impact (preview, not a plan):**

- No source, test, AGENTS.md or DECISIONS change.
- The changes log `.rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md` records: nothing changed; the check.mjs result; the transcription result; the two Outstanding items cleared and the one left open.
- The slice's seal is written by the review stage, not here.

## Evidence

### Codebase

- `apps/mobile/lib/tokens/source.ts:76-189` (at 72a7a55) - `colorSource` holds light and dark tuples for 55 token names; the check script compared all of them.
- `apps/mobile/lib/tokens/index.ts:15-30` - `derive()` converts the source at module load; `clippedTokens` is exported (RT1 concerns its missing test; out of scope).
- `docs/DECISIONS.md:94` - the slice's "W2 decisions" section, the slice's own text; unchanged.
- `delivery/cotraining/prototypes/duo/tokens.base.css` and `tokens.take.css` (AgentFabrikken platform repository, read only) - the CSS the source is transcribed from; the semantic layer and take layer values matched.
- Command: `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 status --short` is empty after the run (node_modules is ignored), so the worktree is clean.
- Command: `git diff --name-only main HEAD` - slice files and tracking only.

### External

- None.

### Conventions Observed

- Verification entry point is `node scripts/check.mjs` (= --fast), per `CLAUDE.md` Commands.
- Source-text comparison folds `\r\n` first (CLAUDE.md Rules); the check script does.

## Alternatives Evaluated

### Alternative A: Also widen the tests (RT1, RT6, RT7, RT8)

- Summary: pin `clippedTokens`, widen the contrast.md cross-check to all rows, show a ui row and a dark row going red.
- Pros: closes four minor findings.
- Cons: edits the slice's test files, which the task forbids ("Make no other change"); it would invalidate round-1's review seal and need a new review.
- Rejected because: the task text bounds round 2 to re-verification; the findings are Minor and recorded as Follow-Up Work.

### Alternative B: Trim unused tokens (RT14, RT16)

- Summary: remove motion, easing, edge and similar exports with no consumer.
- Pros: smaller surface.
- Cons: the round-1 research scoped them in; removal is a design choice, not re-verification.
- Rejected because: out of the task's bounds, and the review called it an option, not a defect.

## Open Decisions for the User

- David's look at the home screen in the Duo palette on a dev build (round 1 Outstanding) needs a device: leave open, owner David. Recommendation: do it with the TestFlight build already pending.
- Whether to schedule the minor test-hardening (RT1, RT6, RT7, RT8) as a later slice, together with dark status values before dark mode ships (RT5/RT13). Recommendation: yes, bundle them with the useTheme() slice.

## Potential Next Research

- Dark status pairs (dark danger-solid on the dark page is 2.77:1, success-solid 3.20:1) - Reason: must be fixed before a useTheme hook ships dark. Reference: review RT5, RT13; DECISIONS W2 item 5.
- A CI diff of the tokens against the platform CSS - Reason: the transcription is manual; the check run here is a one-off script. Reference: DESIGN-SYSTEM section 2; review RT17.
