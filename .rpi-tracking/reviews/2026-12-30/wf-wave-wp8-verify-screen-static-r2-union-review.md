<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp8-verify-screen-static-r2 | agent: union-review:wp8-verify-screen-static-r2 -->
# Review: union review of wave wf-wave-wp8-verify-screen-static-r2 (one slice, wp8-verify-screen-static-r2)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp8-verify-screen-static-r2-plan.md` (in the slice worktree C:/dev/af-wt/wp8-verify-screen-static-r2)
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-r2-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-30/wp8-verify-screen-static-r2-research.md` (slice worktree), Commit a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7
**Reviewed at commit:** a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7 (cotraining main; the slice staged and uncommitted on run/wp8-verify-screen-static-r2)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so there is no second slice to collide with: the integration check is the slice against cotraining main a961e6a, which is also the slice's base, its research commit and the integration worktree's HEAD (C:/dev/af-wt/w12c-union). No integration defect was found.

External repository C:/dev/cotraining. The slice was diffed in its own worktree with `git -C C:/dev/af-wt/wp8-verify-screen-static-r2 diff a961e6a`; this log and the findings log are written in the integration worktree, which holds none of the slice's changes. The rpi skills, `SKILLS.lock.json` and the platform scripts were read and run from the platform checkout. Ran unattended; no Agent tool is available to this role, so the checks were done in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- None.

## Review team

Posture: union
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:944 | The slice files its decisions under a W12b heading although it lands from wave W12c; accurate if the heading names the D10 group, worth a glance when David reads item 9

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence under 50 is omitted.)

- The decisions heading says W12b for a slice that lands from W12c — `docs/DECISIONS.md:944` — Confidence: 50/100 — the cotraining-D10 group was W12b and the rework round ran in a later wave; the file has no rule naming which.

## Documented Deviations (not findings)

- None for the union. The slice's own deviations (the round-2 line follows the plan template; RT29, RT33 and RT10 left as they are) are recorded in its review log.

## Outstanding (not findings)

- David reads the English and Danish verify copy, `verify.lead` and `verify.snaps.*` in `apps/mobile/lib/i18n/en.ts` and `da.ts`, including the round-2 mark for RT27 and RT28 (DECISIONS item 9) — pending human verification, carried from the slice review.
- Plate look and VoiceOver reading on a device (E8-6) — pending human verification, carried from the slice review.
- Landing the slice in C:/dev/cotraining is a client-repository merge: an A10 action David accepts first.

## Validation Re-run (if performed)

- Base: `git -C C:/dev/cotraining rev-parse main` gives a961e6a, equal to the slice's merge-base, its research commit and the integration worktree's HEAD. No drift since research.
- Union diff: `git -C C:/dev/af-wt/wp8-verify-screen-static-r2 diff a961e6a --stat`, 16 files: `apps/mobile/features/verify/` (SnapSet, snaps and their tests, VerifyScreen and its test), `apps/mobile/lib/i18n/da.ts` and `en.ts` (the `verify` object only), `apps/mobile/lib/testing/fixtures.ts` (`snapSlot`, additive), `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` (a new section after main's three W12b sections at :899, :921 and :933) and the slice's tracking files. No path under services, scripts, infra or packages.
- Shared surfaces against main: `git log -- apps/mobile/features/verify apps/mobile/lib/testing/fixtures.ts` shows no main commit on those paths since c1e5998, so main's W12b slices (admin metrics, analytics, recap) did not touch the verify screen or the fixture. The only consumers of the changed `verify.lead` and the new `verify.snaps` keys are the slice's own files (grep over apps, e2e, packages and docs); `en: typeof da` keeps the two catalogues' shapes equal under tsc.
- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp8-verify-screen-static-r2 --slug wp8-verify-screen-static-r2` — `HOLDS review fea60bd5d458`, sealed 09:32:08 UTC: the tree is byte for byte the one on which the slice review lead ran `node scripts/check.mjs` (exit 0, all 18 steps, pytest 2197 passed, mobile jest 94 suites and 1489 tests). With one slice on its own base, the union tree is that tree, so the chain was not run a third time.

## Follow-Up Work

### Deferred from scope (planned)

- The slice review's follow-ups stand: a per-run DB-test role or lock, the PactBand flake, and the snap viewer, media URL, proof read contract, re-proof and live screen 17 (DECISIONS W12b item 11).

### Discovered during review (new)

- Two slices running in other waves touch the same shared files: wp9-retract-and-retention-mobile-r3 changes `apps/mobile/AGENTS.md`, `lib/i18n/da.ts`, `lib/i18n/en.ts` and `docs/DECISIONS.md`, and wp5-miss-rescue-weekclose-r1 changes `docs/DECISIONS.md`. Whichever lands second rebases onto the first; a keep-both append reads `rebased`, any other resolution reads `integration-edit` and needs a re-review round — Reason: outside this wave's slices, found while checking shared surfaces, Severity: none (landing note).

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
