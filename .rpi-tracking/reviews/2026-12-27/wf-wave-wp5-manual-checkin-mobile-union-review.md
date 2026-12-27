<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp5-manual-checkin-mobile | agent: union-review:wp5-manual-checkin-mobile -->
# Review: union review of wave wf-wave-wp5-manual-checkin-mobile (one slice, wp5-manual-checkin-mobile, against main as it now stands at 40c4f6c)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-manual-checkin-mobile-plan.md` in the slice worktree C:/dev/af-wt/wp5-manual-checkin-mobile
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp5-manual-checkin-mobile-changes.md` in the slice worktree
**Research:** `.rpi-tracking/research/2026-12-27/wp5-manual-checkin-mobile-research.md` in the slice worktree, recording commit b9eac95f51af99fd04e0e2f012ac1a6ff090b5b0
**Reviewed at commit:** slice staged and uncommitted on b9eac95f51af99fd04e0e2f012ac1a6ff090b5b0; main of repo cotraining (C:/dev/cotraining) is now 40c4f6c9d6f2a44547f1c0fa1fceffe6b0e02f84
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The wave has one slice, wp5-manual-checkin-mobile. Its own review (round 2, Complete, 0/0/3) read it on its base b9eac95. Since then main has moved five commits, to 40c4f6c, with four landed slices: wp0-hosted-jobs-db (6d416a4), wp8-copy-catalogue (2229f5a), wp8-streak-visuals (9490a58) and wp5-rescue-api-r2 (ec209be). The slice lands on that main, so the union reviewed here is the slice against main at 40c4f6c, not only against its base. The integration defects would sit in that gap.

Unattended run: nobody could be asked. The repository's rules come from the cotraining CLAUDE.md, AGENTS.md and `apps/mobile/AGENTS.md`. The procedure comes from the platform's `.claude/skills/rpi-review/SKILL.md` (1.0.8, 1e94c1dec59a) and `rpi-conventions` (1.1.13, 67c025802547). Both equal `SKILLS.lock.json`. This agent has no Agent tool, so the review ran in one context.

How the union was checked. I wrote nothing in the slice worktree or the repository. I built an integrated tree in a scratch directory: the slice's staged `apps/mobile`, every `apps/mobile` file main changed since b9eac95 and the slice did not touch, and a three-way `git merge-file` of `lib/i18n/da.ts` and `en.ts` (base b9eac95, slice, main). Both merged cleanly. I linked `node_modules` to the slice's install for the run and removed the link afterwards. On that tree I ran:

- the mobile suite;
- typecheck;
- lint;
- main's new catalogue test, `lib/i18n/catalogues.test.ts` (AC-8.6), with a negative control.

All results are under Validation Re-run.

Integration points checked:

- **The catalogue test (wp8-copy-catalogue, its W7 decision 7).** That test reads every key and every rendered literal in the tree as it stands. The slice adds the `checkin` and `verify` blocks and five new screens or components. On the integrated tree all 7 cases pass: same keys in da and en, no empty leaf, the same placeholders, no unused key, and no rendered literal. Negative control: I added one JSX literal to the scratch copy of `features/verify/PendingVerify.tsx`. The test then failed with that file and line. I restored the copy and compared it byte for byte with the slice's file.
- **The contract (wp5-rescue-api-r2).** `packages/contracts/src/schema.d.ts` on main only adds things: an optional `rescue_of` on `SessionResponse`, an optional `rescues` on `WeekResponse` and the `rescueSession` operation. That is its W7 decisions 10 and 14, written for exactly this case. The slice's `lib/testing/fixtures.ts` needs neither field. Typecheck passes.
- **Session states.** `rescued` is a status on main (`domain/planned_session.py:53`, `missed -> rescued` once the rescue row is verified). The slice already maps it: `verdict.ts:51`, and its W7 check-in-mobile decision 3 gives it a neutral line.
- **The week tally.** Main's rescue slice changes what a week counts. The slice's progress line does not follow it. See F-m1.
- **Refusal codes.** Main adds `owner_cannot_rescue`, `already_rescued`, `not_rescuable` and `no_rescue_available` (`app/checkin/model.py`). Only the rescue claim returns them. The slice never calls that route, so its `CHECKIN_CODES` (`lib/api/checkin.ts:55`) is still complete for the routes it calls (RT3).
- **Shared files.** The slice and main both change only four files: `apps/mobile/AGENTS.md`, `lib/i18n/da.ts`, `lib/i18n/en.ts` and `docs/DECISIONS.md`. The two catalogues merge cleanly. The other two conflict on rebase, and keeping both sides byte for byte resolves both conflicts (RT4).
- **Nothing else in common.** Main's `components/PactBand.tsx`, `streak-motion.tsx`, `useReducedMotion.ts` and `metrics.ts` are not touched by the slice. The slice changes nothing under `services/`, `packages/`, `infra/` or `apps/web`.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** Week progress counts only verified sessions, but main's week close now counts verified plus rescued — `apps/mobile/features/checkin/verdict.ts:138` — Confidence: 80/100
  - Why: union check of the two slices. `weekProgress` counts `status === 'verified'` against `weekly_target`. On main, wp5-rescue-api's W7 decision 8 makes a member's tally their planned sessions `verified` plus those `rescued` (`domain/rescue.py` `rescue_tallies`; `app/checkin/rescue.py:146-151`). After both land, a member whose missed session was rescued is counted toward the target by the server but not by "N of target approved this week". The slice's W7 check-in-mobile decision 8 (`docs/DECISIONS.md:535`) still cites check-in decision 10's tally, which had no rescues. It is not 100: no client can claim a rescue yet. The mobile rescue flow is out of this slice's scope, so `rescued` does not happen in practice until that flow exists.
  - Recommended action: count `rescued` toward the target (or show it on its own line) and say so in decision 8. Do it in this slice before the land, or in the mobile rescue slice, which has to read `week.rescues` anyway (RT2).

## Review team

Posture: union
Lenses: none (union review, no team)
Findings log: written

The union review ran alone, so every row's lens is `lead`.

- RT1 | SUGGEST | confirmed | - | af-reviewer | lead | apps/mobile/features/checkin/verdict.ts:138 | Week progress counts verified only, while main now tallies a member week as verified plus rescued, so a rescued slot shows as short of the target in the app
- RT2 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/features/checkin/verdict.ts:153 | Pending and verify read the plans only, never the new week rescues list, so the missed member cannot approve or dispute a rescue in the app; mobile rescue is out of scope
- RT3 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/lib/api/checkin.ts:55 | The four rescue refusal codes main adds are not in the mobile code list; only the rescue claim returns them and the slice never calls it
- RT4 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/AGENTS.md:11 | Rebase conflicts in this file and the decisions log; keep each side byte for byte, slice row 11 and main row 12, both W7 sections appended, so the seal reads rebased
- RT5 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:539 | Decision 12 says the hosted tick has no database yet; main wp0-hosted-jobs-db closes that once David runs the deploy steps, so the words age with that action
- RT6 | NOTE | confirmed | - | af-reviewer | lead | apps/mobile/components/streak-motion.test.tsx:1 | Two suites from main failed once in the first integrated full run under load and passed alone and in a full rerun; timing tests, not files this slice changes

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: listed for the record, not filed as findings. (Confidence below 50 is left out.)

- RT2, rescue rows are invisible to the app — `apps/mobile/features/checkin/verdict.ts:153` — Confidence: 70/100 — wp5-rescue-api's W7 decision 2 makes the missed member the one who approves or disputes a rescue row, and the row lives in `WeekResponse.rescues`. The slice reads `plans` only. Until a mobile rescue slice exists, a rescue row can only be auto-approved. That is the planned split: the slice plan's Out of Scope names rescue (AC-5.6).
- RT3, the mobile code list lacks the rescue codes — `apps/mobile/lib/api/checkin.ts:55` — Confidence: 60/100 — this matters only once the app calls `POST /v1/sessions/{id}/rescue`.
- RT5, the wording of decision 12 — `docs/DECISIONS.md:539` — Confidence: 55/100 — the words are true until David runs DEPLOY.md's steps for `database-url-jobs`.
- RT6, a flake under load — `apps/mobile/components/streak-motion.test.tsx`, `components/PactBand.test.tsx` — Confidence: 55/100 — both suites failed once in the first full run, alongside two rules suites that failed only because the scratch tree had no `settings.py` at first. Each passed alone, and the full rerun passed 1012 of 1012. If either fails on main after the land, that is a flake case for wp8-streak-visuals, not this slice.

## Documented Deviations (not findings)

- None at the union level. The slice's own deviations are in its review log, `.rpi-tracking/reviews/2026-12-27/wp5-manual-checkin-mobile-review.md`, and its changes log.

## Outstanding (not findings)

- These come from the slice review, and the land does not close them. The Danish `checkin` and `verify` copy waits for David's read. A device run of Start, End and the verify view against the local API is David's.
- Rebase resolution for the integrator (RT4). Two conflicts follow `git -C C:/dev/af-wt/wp5-manual-checkin-mobile rebase main`:
  - `apps/mobile/AGENTS.md`: the slice changes the `app/` row (line 11) and main changes the `components/` row (line 12). Keep the slice's line 11 and main's line 12, each unchanged.
  - `docs/DECISIONS.md`: both sides append W7 sections at the end. Keep main's four sections and then the slice's, each unchanged.

  With both kept as they were, the seal reads `rebased`. Any edited line reads `integration-edit` and needs a re-review.
- After the land, run `node scripts/check.mjs --full` on main, as the cotraining CLAUDE.md asks after each land. I could not run `check.mjs` on the integrated tree without writing a merge into a worktree. Its mobile steps (lint, typecheck, test) ran on the scratch tree.

## Validation Re-run (if performed)

On the scratch integrated tree (slice plus main 40c4f6c's `apps/mobile` changes, merged catalogues), in `apps/mobile`:

- `npx jest lib/i18n/catalogues.test.ts`: pass, 7 of 7.
- The same test with one synthetic JSX literal added to the scratch `features/verify/PendingVerify.tsx`: fail, naming `features/verify/PendingVerify.tsx:27`. The scratch copy was then restored, and `cmp` with the slice's file showed no difference.
- `npx jest` (first full run): 4 suites failed. Two were rules suites, which read `services/api/cotraining/settings.py`, and the scratch tree did not have that file yet. The other two were main's `streak-motion` and `PactBand` suites, which failed under load (RT6).
- `npx jest` on the four suites again, with main's `settings.py` copied in: pass, 68 of 68.
- `npx jest --ci` (second full run): pass, 66 suites, 1012 of 1012 tests.
- `npx tsc --noEmit`: pass. It resolved `@cotraining/contracts` through the slice's install, which is b9eac95's contract. Main's contract changes only add optional fields and one operation, so the slice code types the same against it.
- `npx eslint . --max-warnings 0`: pass.
- `git merge-file` of `da.ts` and `en.ts` (slice, base b9eac95, main): clean. `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` conflict, and keeping both sides resolves them (RT4).

## Follow-Up Work

### Deferred from scope (planned)

- A mobile rescue slice. It would offer the partner the claim, let the missed member approve or dispute the rescue row read from `WeekResponse.rescues`, map the four rescue refusal codes, and count `rescued` in week progress (RT1 to RT3). Source: the slice plan's Out of Scope (AC-5.6), and wp5-rescue-api's W7 decisions 2 and 8.

### Discovered during review (new)

- F-m1 (RT1): week progress and decision 8 against main's verified-plus-rescued tally. Reason: union check against wp5-rescue-api-r2. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
