<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp8-a11y-pass-1 | agent: union-review:wp8-a11y-pass-1 -->
# Review: union review of wave wf-wave-wp8-a11y-pass-1 (one slice, wp8-a11y-pass-1)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp8-a11y-pass-1-plan.md` (in C:/dev/af-wt/wp8-a11y-pass-1)
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md` (in C:/dev/af-wt/wp8-a11y-pass-1)
**Research:** `.rpi-tracking/research/2026-12-27/wp8-a11y-pass-1-research.md` (in C:/dev/af-wt/wp8-a11y-pass-1)
**Reviewed at commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 (slice staged, uncommitted); main of C:/dev/cotraining at 0619c42dff762115f301cc293351e806e755b3aa
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, so no two slices of this wave can collide. The integration edge that matters is `main`. It moved two commits past the slice's base (d5c9e20 to 0619c42) when wp6-streak-recap-mobile-r2 landed, at 61125cd. That sibling adds the Streak and Recap screens and changes Today, Plan week and the root layout. Those screens use the components this slice changed: `ScreenHeader`, `ErrorText`, the shared `ui` styles and `AccountBar` with its new `TextLink`.

I simulated the merge with `git merge-tree` and changed no ref, index or working tree. I ran the mobile chain on the merged tree, and it is green: 84 suites and 1316 tests, tsc and eslint. This closes the slice review's Outstanding item, which asked for the sibling's tests to be rerun after both slices land. The one textual conflict is two appended sections in `docs/DECISIONS.md`. Keeping both sides resolves it, and nothing in the code conflicts.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

## Review team

Posture: union
Findings log: written (the writer ran and reported no findings rows, so it wrote no file)

No member team runs in a union review. The lead's checks found nothing at 80 or more, so this section has no rows.

## Lower-confidence notes (below report threshold)

- In the first full run on the merged tree, one PactBand case failed: `apps/mobile/components/PactBand.test.tsx`, StreakChip, the building state with 3 weeks. The suite took 10 s in that run. It passed alone (40 of 40), and the next full run was green (1316 of 1316). Confidence: 60/100. This matches the cold-start flakes under the parallel chain that the slice review records (RT9, RT15, RT31). It does not look like an integration defect.
- The merged `apps/mobile/AGENTS.md` (the slice's accessibility rule, line 108 of the merged file) says every screen test calls `checkEachTest()`. The Streak and Recap screen tests that main just gained do not, and neither do the Today and Plan tests. Confidence: 70/100. The slice's plan puts Today, Plan week, streak and recap out of scope and hands them to pass 2. The rule describes where the code is heading, so pass 2 should add those calls or the rule should name its exceptions.

## Documented Deviations (not findings)

- The slice adds `apps/mobile/features/auth/ui.test.tsx`, which the wave's declared list leaves out. The round-2 rework added it for round-1 F-M3 (RT12), and the slice review records it. Several declared paths have no change, for example `AgeScreen.tsx`, `RescueOffers.tsx`, `PendingVerify.tsx` and the two i18n catalogues. The changes log says every accessible name reuses visible catalogue text. Neither is an integration defect.

## Outstanding (not findings)

- **Rebase conflict, docs only:** `docs/DECISIONS.md:643`. On main, `## W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)` sits at line 643. The slice's `## W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)` is appended at the same point, after rescue decision 11. Resolve it by keeping both sections as they are, main's first, so that the seal reads `rebased`, not `integration-edit`. `apps/mobile/AGENTS.md` merges automatically.
- The slice review's manual checks still stand, and they are David's: the largest text size in da and en, and VoiceOver on a device. The device pass should also cover the Streak and Recap screens, which now inherit the uncapped `ScreenHeader` title, the `ErrorText` announcement on mount and the `TextLink` in `AccountBar`.
- The slice is staged and not committed. The landing session commits it with its `.rpi-tracking/`, then rebases and runs `merge-slice.mjs` with `--require review,union-review`. On this client repository, the fast-forward is an A10 action that David accepts first.

## Validation Re-run (if performed)

I extracted the merged tree (merge-tree result f41071e) into the session scratchpad. It reads its dependencies from the slice worktree's `node_modules`, and package files are unchanged on both sides. I ran from `apps/mobile`:

- `npx jest --ci`, first run: 1 failed and 1315 passed (PactBand, see Lower-confidence notes).
- `npx jest --ci components/PactBand.test.tsx`: pass, 40 of 40.
- `npx jest --ci`, second run: pass, 84 suites and 1316 tests.
- `npx tsc --noEmit`: pass.
- `npx eslint . --max-warnings 0`: pass.
- I scanned the merged mobile sources for `numberOfLines`, `allowFontScaling`, `maxFontSizeMultiplier`, `adjustsFontSizeToFit` and `LINK_SLOP` outside tests. There are no hits. The one `hitSlop` left is the `ScreenHeader` back button, which already has `minWidth` and `minHeight` of `MIN_TARGET`, so its floor does not depend on slop.
- Research commit d5c9e20 equals the slice's HEAD. There is no citation drift inside the slice, and main's later changes are covered by the merged-tree run.

## Follow-Up Work

### Deferred from scope (planned)

- Pass 2 of the accessibility work: Today, Plan week, Streak, Recap, `app/_layout.tsx`, the route tests and `features/home/HomeScreen.tsx`, with `checkEachTest()` in their screen tests. Source: the slice plan's Out of Scope and the changes log's Pass 2 input.

### Discovered during review (new)

- A jest worker cap or a longer first-test timeout in the mobile chain, so that cold-start flakes like the PactBand and Rescue cases stop showing up. Reason: one more instance on the merged tree. Severity: minor. It is outside this slice.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
