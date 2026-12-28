<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp8-a11y-pass-2 | agent: union-review:wp8-a11y-pass-2 -->
# Review: W9a union review of wp8-a11y-pass-2

**Related plan:** the slice's own plan under its worktree, .rpi-tracking/plans/2026-12-28/wp8-a11y-pass-2-plan.md
**Changes log:** the slice's own changes log under its worktree, .rpi-tracking/changes/2026-12-28/wp8-a11y-pass-2-changes.md
**Research:** the slice's own research under its worktree, .rpi-tracking/research/2026-12-28/wp8-a11y-pass-2-research.md (records commit 844fb5cdee98abe31887ecf72b8c6503748dff72)
**Reviewed at commit:** slice 844fb5cdee98abe31887ecf72b8c6503748dff72 plus its staged changes (worktree C:/dev/af-wt/wp8-a11y-pass-2); cotraining main 844fb5cdee98abe31887ecf72b8c6503748dff72
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Scope: one review over the one slice of this wave, wp8-a11y-pass-2, diffed from 844fb5c (the commit its research records) in its own worktree, and against cotraining `main`, which has not moved since: `main` is still 844fb5c. With one slice and an unmoved `main`, no second slice in this wave shares a file with it, and the slice applies to `main` as it stands. The slice's own review (`.rpi-tracking/reviews/2026-12-28/wp8-a11y-pass-2-review.md` in its worktree) reads Complete with four minor findings; this review does not repeat them, and looks only at integration: the slice against `main`, against the shared pieces it changes, and against other open runs on the same repository.

Rules applied: the repository's own `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md` (STAGE-INPUT `repo`). Skill texts read in the platform directory: `rpi-review` v1.0.8 (1e94c1dec59a) and `rpi-conventions` v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`; the preloaded `rpi-conventions` copy carries the same header. The `Agent` tool is not available to this role, so every check ran in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Integration checks made, each without a finding:

- File ownership. The 25 changed source and doc paths and the three tracking files all sit inside the slice's declared list. The declared but unchanged paths (`features/rescue/RescueOffers.tsx`, `RescueRowItem.tsx`, `features/plan/CheckInEntry.tsx`, `lib/testing/a11y.ts`) are untouched, as the changes log says. `package-lock.json` and `services/api/uv.lock` are unchanged (`git diff 844fb5c --stat` on both is empty).
- Shared pieces the slice changes for other screens. `components/PactBand.tsx` now exports `useStreakWords`; that is additive, and its only new caller is the recap. The added `flexWrap` and `flexShrink` on the chip and band rows reach every screen that shows them, and their tests (PactBand, TodayStreak, StreakScreen, RecapScreen, the two route tests) pass. The new `a11y` catalogue block sits between `recap` and `cast` in both catalogues, and `lib/i18n/catalogues.test.ts` passes (same keys, no unused key).
- The one camera announcement on `/`. Every new `useAnnounce` speaks only after a pressed Retry recovers, so a mount says nothing. `components/CameraLivePill.routes.test.tsx` still asserts 1, then 2 announcements on `/`, and passes.
- `app/_layout.tsx` serves every route. The change only names the startup overlay, with an existing key (`loading`). Both route tests render every route through the real layout with `checkEachTest`, and pass.

## Review team

Posture: union
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:676 | The open run wp4-spike-s2-hosted-r3 also inserts a decisions section before the David decisions heading; whichever lands second meets a conflict or a re-aligned hunk there
- RT2 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/components/PactBand.tsx:44 | useStreakWords is now exported and joined into the recap name; a later change to the chip words also changes the recap spoken name, covered by RecapScreen tests

## Lower-confidence notes (below report threshold)

Confidence 50 to 79. These are surfaced for the record and not filed as findings.

- Landing order with the open spike run (RT1) — `docs/DECISIONS.md:676` — Confidence: 70/100 — `wp4-spike-s2-hosted-r3` (worktree `C:/dev/af-wt/wp4-spike-s2-hosted-r3`, base 0619c42, not part of this wave) adds `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` at its base's line 660, and this slice adds `## W9 decisions` at line 676 of 844fb5c. Both end just above `## David's decisions`. That run must rebase over 844fb5c anyway (pass 1's W8 section landed there), so whichever lands second resolves it by keeping both sections. A resolution that keeps both sides' lines byte for byte reads `rebased` to the seal. Any other resolution reads `integration-edit`, and the slice is reviewed again. Not a defect of this slice; recorded for the landing session.
- The shared streak words (RT2) — `apps/mobile/components/PactBand.tsx:44` — Confidence: 55/100 — It is an intended coupling (one source for the chip's words, changes log deviation 4), noted only because a future copy change in `pact.state.*` or `pact.weeks` now reaches three spoken names: the chip, Today's streak link and the recap's streak change.

## Documented Deviations (not findings)

- None at union level. The slice's own deviations (the Retry state holds the error it answered, the pact Retry covers the nothing-cached error, the weaker English label in name, the exported `useStreakWords`, the `pact-band-words` testID, the recap's own mutations, the added Today mutation, the routes test asking for a header) are listed and judged in the slice review.

## Outstanding (not findings)

- The slice review's four minor findings (its RT1, RT2, RT3, RT6 and RT7) stand. The landing session or a follow-up slice can tidy them; none blocks landing.
- The VoiceOver and TalkBack pass on a TestFlight build in Danish and English, and the Danish word "Opdateret": David's hand step (E8-6), from the slice's changes log.
- Commit, rebase, seal checks and the fast-forward into `C:/dev/cotraining`: this repository is a client pipeline with no remote, so the merge is David's A10 action.

## Validation Re-run (if performed)

- `npm test -w @cotraining/mobile -- features/today features/plan features/streak features/recap components lib/i18n features/pact/routes.test.tsx` in the slice worktree — pass (28 suites, 447/447)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `git -C C:/dev/cotraining log -1 main` — 844fb5c, the slice's base: no rebase needed
- `node scripts/check.mjs`: not re-run. Its pytest step uses the shared local Postgres, and another run on this repository (the spike r3 slice) may hold it. The slice's changes log records it green with the slice staged (all 18 steps).

## Follow-Up Work

### Deferred from scope (planned)

- `features/home/HomeScreen.tsx` clean-up. Source: the slice's plan, Out of Scope, and W9 decision 4.

### Discovered during review (new)

- None beyond RT1: land this slice and the spike r3 run one at a time, and keep both decisions sections when the second rebases. Severity: note.

## Iteration Path

- ✅ Complete → review done. The landing session may commit and merge after clearing the items under "Outstanding": the device check is David's, and the fast-forward into this client repository is David's A10 action.
