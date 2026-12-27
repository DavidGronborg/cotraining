<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile-r2 | agent: plan:wp6-streak-recap-mobile-r2 -->
# Implementation Plan: wp6-streak-recap-mobile, rework round 2 (integrated tree)

**Research:** `.rpi-tracking/research/2026-12-27/wp6-streak-recap-mobile-r2-research.md`
**Date:** 2026-12-27
**Task kind:** change - rework round 2 of a reviewed slice after a hand-resolved rebase (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - duplicate client mirrors of one server setting go down because the app keeps a single `rescue_window_hours` mirror with one drift test, and recap counts drifting from week close go down because the sum lives in the tested pure view

All paths below are relative to the worktree `C:/dev/af-wt/wp6-streak-recap-mobile-r2`; `apps/mobile/` is written `m/` in the checklist for brevity only (the real path is `apps/mobile/`). Repo rules: `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`. Verification command from the repo's `CLAUDE.md`: `node scripts/check.mjs`.

## Overview

Prove the hand merge of round 1 onto main (bc9880e, wp5-rescue-mobile) with the full check and named negative controls, take the streak view's rescue window from `features/rescue/rules.ts` (union F-m1), and make the recap count verified plus rescued against the target (union F-m2), recorded as rework round 2 in the slice's W8 decisions section.

## Objectives

### User Requirements

- "(1) verify the hand merge: every rescue behaviour from main and every streak/recap behaviour from round 1 is present once (no duplicate declarations, no dropped test, both guards and both camera-live route cases), and fix anything the merge got wrong." — Source: STAGE-INPUT `task`
- "(2) Round 1 union F-m1: features/streak/view.ts takes the rescue window from main's features/rescue/rules.ts; drop the streak copy of RESCUE_WINDOW_HOURS and its drift row, so the app has one mirror of rescue_window_hours." — Source: STAGE-INPUT `task`
- "(3) Round 1 union F-m2: the recap shows verified plus rescued against the target, as main's WeekProgress and week close count, keeping the rescued line as the breakdown; adjust the copy if 'verified' no longer describes the number (da and en, catalogue test green)." — Source: STAGE-INPUT `task`
- "Record both in the W8 decisions section of wp6-streak-recap-mobile, as rework round 2." — Source: STAGE-INPUT `task`
- "File ownership: apps/mobile and that DECISIONS.md section only. Do not edit services/, packages/, infra/ or apps/web." — Source: STAGE-INPUT `task`
- "Verification: `node scripts/check.mjs` exits 0 with the slice staged; negative controls: a streak_state with no screen state fails its test; an open week's recap route reachable fails its test; a recap of a week met through a rescue reads met (fails before the F-m2 change); the modal guard and camera-live route test cover /rescue, /streak and /recap." — Source: STAGE-INPUT `task`

### Derived Objectives

- Install before checking (`npm ci`, `uv sync --project services/api`): the worktree has no `node_modules` — Derived from: research §Scope (assumptions), repo `CLAUDE.md:36-37`.
- One computed `counted` number per recap member in the pure view, not inline arithmetic in the component — Derived from: research §Alternatives B (rejected) and §Selected Approach.
- The default `weekRecap` fixture exercises a week met through a rescue (2 verified + 1 rescued of 3) — Derived from: research §Open Decisions (fixture).
- `apps/mobile/AGENTS.md` rows for `features/streak/` and `features/recap/` describe the new state (docs ship with the code) — Derived from: research §Implementation impact; platform CLAUDE.md rule 7.

## Root Cause and Fix

N/A - change: two review findings and a merge verification, not a defect with a root cause.

## Context

### Files this plan touches

- `apps/mobile/features/streak/view.ts` — modify (import `RESCUE_WINDOW_HOURS` from `../rescue/rules`; header comment)
- `apps/mobile/features/streak/rules.ts` — modify (delete `RESCUE_WINDOW_HOURS` and its doc line)
- `apps/mobile/features/streak/rules.test.ts` — modify (drop the `RESCUE_WINDOW_HOURS` row)
- `apps/mobile/features/recap/view.ts` — modify (`MemberLine.counted`)
- `apps/mobile/features/recap/view.test.ts` — modify (counted assertion, negative control 3 at unit level)
- `apps/mobile/features/recap/RecapScreen.tsx` — modify (counted against target, new copy keys)
- `apps/mobile/features/recap/RecapScreen.test.tsx` — modify (negative control 3 on screen; English line)
- `apps/mobile/lib/i18n/en.ts` — modify (`recap.countedOf`, `counted_one/_other`, "approved")
- `apps/mobile/lib/i18n/da.ts` — modify (key rename only; text stays "godkendt")
- `apps/mobile/lib/testing/fixtures.ts` — modify (`weekRecap` member A: `verified: 2, rescued: 1, target: 3`)
- `apps/mobile/AGENTS.md` — modify (`features/streak/` and `features/recap/` rows)
- `docs/DECISIONS.md` — modify (W8 wp6-streak-recap-mobile section only: item 13, rework round 2)
- `apps/mobile/app/_layout.tsx`, `apps/mobile/components/CameraLivePill.routes.test.tsx`, `apps/mobile/components/modal-guard.test.ts`, `apps/mobile/features/pact/routes.test.tsx`, `apps/mobile/features/plan/PlanScreen.test.tsx`, `apps/mobile/features/today/TodayScreen.tsx`, `apps/mobile/features/today/TodayScreen.test.tsx`, `apps/mobile/features/streak/StreakScreen.test.tsx`, `apps/mobile/features/rescue/rules.ts`, `apps/mobile/features/rescue/rules.test.ts`, `apps/mobile/features/checkin/verdict.ts`, `apps/mobile/lib/api/stats.ts`, `apps/mobile/lib/api/stats.test.ts`, `apps/mobile/lib/i18n/catalogues.test.ts` — read-only (merge check, negative controls, pattern references); edited only if Step 1.2 finds a merge defect

### Standards to follow

- `apps/mobile/AGENTS.md` rules (`:102` streak copy numbers by interpolation; one mirror per setting with a drift test) — every step.
- `features/rescue/rules.ts:1-11` — the one mirror of `rescue_window_hours`.
- `lib/i18n/catalogues.test.ts` (AC-8.6) — every key in both catalogues, no digit outside placeholders.
- Repo `CLAUDE.md` — install and verify commands; source-text tests fold `\r\n`.
- D6 bounds: synthetic only, no secrets, no cloud, no remote, no camera/push/media/realtime code, no `eas`.

### External dependencies

- None new. Node 22.13+, npm workspaces, uv/Python 3.12 for the API half of `check.mjs`, local compose Postgres for pytest `tests/db` (shared with other slices).

## Adjacent Code

- `apps/mobile/features/rescue/rules.ts:11` and `rules.test.ts:19-27` — the mirror F-m1 points at; unchanged, it becomes the only one.
- `apps/mobile/features/rescue/RescueScreen.tsx:43,105,127` — reads the rescue mirror already; unchanged.
- `apps/mobile/features/streak/view.test.ts:52-58` — the past-week-end case uses the window's value, not the import; keeps passing (both 24), unchanged.
- `apps/mobile/features/checkin/verdict.ts:142-153` (`weekProgress`) — the sum the recap now matches; unchanged (needs session rows the recap lacks, research §Alternatives C).
- `apps/mobile/lib/api/stats.ts:93-96` (`rescuedOf`) — absent `rescued` reads 0, so `counted = verified` for such members; unchanged.
- `apps/mobile/lib/api/stats.test.ts:41-42,81` — round-trip the `weekRecap` fixture, so the fixture change is transparent to them; unchanged.
- `apps/mobile/components/CameraLivePill.routes.test.tsx:83-87` — mocks `getWeekRecap` with the fixture and asserts only the testID; unchanged.

## Simplest Version Considered

The smallest change: swap one import in `streak/view.ts`, delete the constant and its row, and in `RecapScreen.tsx` pass `line.verified + line.rescued` to the existing `verifiedOf` key. This plan adds three things to it: the sum lives in `recap/view.ts` as `counted` so it is unit-tested beside `rescuedOf` (research §Alternatives B); the copy keys become `countedOf`/`counted_*` with English "approved" because "verified" no longer describes a number that includes rescued sessions (user requirement 3); and the default fixture becomes 2 verified + 1 rescued of 3 so the screen test is the negative control the task asks for.

## Implementation Checklist

### [ ] Phase 1: Install and verify the hand merge

<!-- parallelizable: false -->

- [ ] Step 1.1: Install from the worktree root: `npm ci` then `uv sync --project services/api`
  - Why: research §Scope (no `node_modules`); repo `CLAUDE.md:36-37`
  - Success: both exit 0; `apps/mobile/node_modules` or root `node_modules` populated; `package-lock.json` unchanged (`git -C <worktree> diff --stat package-lock.json` empty)
  - Validation: `git -C C:/dev/af-wt/wp6-streak-recap-mobile-r2 status --short package-lock.json`
- [ ] Step 1.2: Re-run the merge scans over the seven conflicted files: conflict markers (`grep -rnE '^(<<<<<<<|=======|>>>>>>>)' apps/mobile docs/DECISIONS.md`), duplicate imports and duplicate `it`/`describe` titles in `m/features/today/TodayScreen.tsx`, `m/features/plan/PlanScreen.test.tsx`, `m/features/pact/routes.test.tsx`, `m/components/CameraLivePill.routes.test.tsx` (`sort | uniq -d`), and read `m/app/_layout.tsx:21-51` and the `apps/mobile/AGENTS.md` rows `:11,:20-23` whole. Fix in place only what is wrong; record each fix (or "none") in the changes log
  - Why: user requirement 1; research §Evidence (Merge check found it clean; this re-confirms on the installed tree)
  - Success: no marker; each scan prints nothing; one `Stack.Protected guard={signedIn && hasPact}` holding `rescue/[session]`, `streak`, `recap/[week]` once each; `CameraLivePill.routes.test.tsx` lists `/rescue/synthetic-1`, `/streak`, `/recap/synthetic-1` once each; `PlanScreen.test.tsx` holds the `Plan week: rescue (wp5-rescue-mobile)` describe block and the recap-link block
  - Validation: the grep/uniq commands above (outputs pasted into the changes log)
- [ ] Step 1.3: Run the mobile tests on the merged tree before any edit: `npm test -w @cotraining/mobile` (or the mobile test step `check.mjs` runs) and the typecheck `npm run typecheck -w @cotraining/mobile` if the workspace defines it (else the mobile typecheck step of `node scripts/check.mjs`)
  - Why: user requirement 1 (characterisation of the integrated tree before the F-m1/F-m2 edits); research §Evidence "Not checked by this phase"
  - Success: tsc clean, jest all green; the count recorded in the changes log (round 1's orchestrator saw 1271/1271). A single failure is rerun alone and recorded, per task note
  - Validation: the commands above

### [ ] Phase 2: F-m1, one mirror of rescue_window_hours

<!-- parallelizable: true -->

- [ ] Step 2.1: In `m/features/streak/view.ts:14` replace `import { RESCUE_WINDOW_HOURS, STREAK_RISK_HOURS } from './rules';` with `import { RESCUE_WINDOW_HOURS } from '../rescue/rules';` and `import { STREAK_RISK_HOURS } from './rules';`; in the header comment (`:5-9`) say the rescue window is `features/rescue/rules.ts`'s mirror
  - Why: user requirement 2; research §Evidence F-m1 (`view.ts:14,35` is the only consumer)
  - Success: `view.ts` imports the window from `../rescue/rules`; `view.test.ts` passes unchanged
  - Validation: `npx jest features/streak` from `apps/mobile`
- [ ] Step 2.2: In `m/features/streak/rules.ts` delete lines 8-9 (`RESCUE_WINDOW_HOURS` and its doc comment); amend the header (`:1-4`) to say it mirrors `streak_risk_hours` only and that the rescue window is mirrored once, in `features/rescue/rules.ts`
  - Why: user requirement 2
  - Success: `grep -rn RESCUE_WINDOW_HOURS apps/mobile/features/streak` matches only `view.ts` (import and use)
  - Validation: `grep -rn RESCUE_WINDOW_HOURS apps/mobile --include=*.ts --include=*.tsx`
- [ ] Step 2.3: In `m/features/streak/rules.test.ts:20` drop the `['RESCUE_WINDOW_HOURS', rules.RESCUE_WINDOW_HOURS, 'rescue_window_hours']` row; keep the `STREAK_RISK_HOURS` row and update the header comment to the single number
  - Why: user requirement 2 ("drop … its drift row")
  - Success: the test has one row and passes; `rescue/rules.test.ts` still holds the `rescue_window_hours` row
  - Validation: `npx jest features/streak/rules features/rescue/rules` from `apps/mobile`
- [ ] Step 2.4: In `apps/mobile/AGENTS.md:22` (`features/streak/` row) change "`rules.ts` (the numbers mirrored from `cotraining.settings`; …)" to name `STREAK_RISK_HOURS` as its one mirrored number and say the rescue window comes from `features/rescue/rules.ts`
  - Why: derived objective (docs ship with the code)
  - Success: the row names one streak mirror; no other AGENTS line names a streak copy of the rescue window
  - Validation: `grep -n "RESCUE_WINDOW\|rescue window" apps/mobile/AGENTS.md`

### [ ] Phase 3: F-m2, the recap counts verified plus rescued

<!-- parallelizable: true -->

- [ ] Step 3.1: In `m/features/recap/view.ts` add `counted: number` to `MemberLine` (after `verified`, with a doc comment: "verified plus rescued, what week close counts against the target (services/api … tick.py; `weekProgress`)") and set `counted: m.verified + rescuedOf(m)` in `memberLine` (compute `rescuedOf(m)` once into a local)
  - Why: user requirement 3; research §Selected Approach and §Alternatives B
  - Success: `recapView(weekRecap(), …)` member A has `counted === 3` with the new fixture
  - Validation: `npx jest features/recap/view` from `apps/mobile`
- [ ] Step 3.2: In `m/lib/i18n/en.ts:58-60` rename `verifiedOf` to `countedOf: '{{counted}} of {{target}} approved'` and `verified_one/_other` to `counted_one/_other: '{{count}} approved'`; in `m/lib/i18n/da.ts:57-59` the same renames with the text kept (`'{{counted}} af {{target}} godkendt'`, `'{{count}} godkendt'`). `rescued_*` and `missed_*` stay
  - Why: user requirement 3 ("adjust the copy if 'verified' no longer describes the number"); research §Open Decisions (wording matches `checkin.progress`, `en.ts:361`, `da.ts:363`)
  - Success: no `recap.verified` key remains in either catalogue; `catalogues.test.ts` green
  - Validation: `npx jest lib/i18n` from `apps/mobile`; `grep -rn "recap.verified" apps/mobile --include=*.ts --include=*.tsx` empty
- [ ] Step 3.3: In `m/features/recap/RecapScreen.tsx:84-87` show `t('recap.counted', { count: line.counted })` when `target === null`, else `t('recap.countedOf', { counted: line.counted, target: line.target })`; keep the missed line and the rescued line (`line.rescued > 0`) as the breakdown
  - Why: user requirement 3 ("keeping the rescued line as the breakdown")
  - Success: tsc clean; the screen reads "3 af 3 godkendt" and "1 reddet" for the default fixture
  - Validation: `npx jest features/recap/RecapScreen` from `apps/mobile`
- [ ] Step 3.4: In `m/lib/testing/fixtures.ts:219` change `weekRecap` member A to `{ user_id: USER_A, target: 3, verified: 2, missed: 0, reliability: 90, rescued: 1 }`
  - Why: research §Open Decisions (fixture); turns the existing screen assertion `RecapScreen.test.tsx:107` ("3 af 3 godkendt") into negative control 3
  - Success: `stats.test.ts` (round-trip) and `CameraLivePill.routes.test.tsx` (testID only) still green
  - Validation: `npx jest lib/api/stats components/CameraLivePill.routes` from `apps/mobile`
- [ ] Step 3.5: In `m/features/recap/view.test.ts` extend the "puts me first…" case (or add "counts verified plus rescued against the target, as week close does") to assert `[userId, counted, rescued]` = `[USER_B, 2, 0]`, `[USER_A, 3, 1]`
  - Why: user requirement (negative control 3, unit level)
  - Success: passes after Step 3.1; fails when `counted` is set to `m.verified`
  - Validation: `npx jest features/recap/view` from `apps/mobile`
- [ ] Step 3.6: In `m/features/recap/RecapScreen.test.tsx` rename the succeeded case's comment/title to say the week was met through a rescue (keep the `'3 af 3 godkendt'`, `'1 reddet'` assertions at `:107-109`), and in "says it in English too" (`:139-148`) add `expect(screen.getByText('3 of 3 approved')).toBeTruthy();` and `expect(screen.getByText('1 rescued')).toBeTruthy();`
  - Why: user requirement (negative control 3, "a recap of a week met through a rescue reads met") and the en copy change
  - Success: green after Phase 3; with `RecapScreen.tsx` passing `line.verified` instead of `line.counted`, the case fails reading "2 af 3 godkendt"
  - Validation: `npx jest features/recap/RecapScreen` from `apps/mobile`
- [ ] Step 3.7: In `apps/mobile/AGENTS.md:23` (`features/recap/` row) add to `view.ts`'s description "the recap rows, each counting verified plus rescued against the target, as week close and `weekProgress` do"
  - Why: derived objective (docs ship with the code)
  - Success: the row names the counted rule
  - Validation: `grep -n "verified plus rescued" apps/mobile/AGENTS.md`

### [ ] Phase 4: Record the round

<!-- parallelizable: false -->

- [ ] Step 4.1: In `docs/DECISIONS.md`, section `## W8 decisions (slice wp6-streak-recap-mobile, 2026-12-27)`, add item 13 **Rework round 2 (after the rebase onto wp5-rescue-mobile, bc9880e).** covering: the hand merge kept both sides and was re-verified (Step 1.2 result); F-m1, `features/streak/view.ts` takes `RESCUE_WINDOW_HOURS` from `features/rescue/rules.ts`, the streak copy and its drift row are gone, one mirror of `rescue_window_hours`; F-m2, the recap shows verified plus rescued against the target (`MemberLine.counted`), the rescued line stays as the breakdown, keys `recap.countedOf`/`counted_*`, English "approved" (as `checkin.progress`), Danish unchanged "godkendt". Amend item 1's "plus `rescue_window_hours`" only if it names the streak mirror. No other section is edited
  - Why: user requirement 4; file ownership bound
  - Success: `git -C <worktree> diff docs/DECISIONS.md` touches only lines between `:643` and the `## David's decisions` heading
  - Validation: `git -C C:/dev/af-wt/wp6-streak-recap-mobile-r2 diff -U0 docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run project-wide validation from the worktree root with the slice staged (`git -C <worktree> add -A apps/mobile docs/DECISIONS.md .rpi-tracking`, never commit)
  - Commands: `node scripts/check.mjs` (exit 0). If pytest `tests/db` fails with `setting the password of role ct_owner failed (SQLSTATE XX000)`, wait a few minutes and rerun; record it. A single mobile jest failure is rerun alone and recorded
- [ ] Step 5.2: Negative controls, each a temporary edit restored with `git -C <worktree> checkout -- <file>` (or the staged blob via `git -C <worktree> restore --source=:0 <file>` for staged files) and confirmed restored with `git diff --stat` empty against the index:
  - NC1 streak_state with no screen state: add `'synthetic_state'` to `STREAK_STATES` in `m/lib/api/stats.ts` → `npx jest features/streak/StreakScreen` (and/or tsc on the `never` default) fails
  - NC2 open week's recap reachable: make `isClosedWeek` in `m/features/recap/view.ts` return `true` → `npx jest features/recap/RecapScreen` fails (negative control 2)
  - NC3 met through a rescue: in `m/features/recap/view.ts` set `counted: m.verified` → `npx jest features/recap` fails ("2 af 3 godkendt" and the unit case)
  - NC4 route coverage: (a) `grep -n "/rescue/synthetic-1\|/streak\|/recap/synthetic-1" apps/mobile/components/CameraLivePill.routes.test.tsx` shows all three in the route list and the render assertions; (b) move the `rescue/[session]`, then `streak`, then `recap/[week]` `Stack.Screen` in `m/app/_layout.tsx` out of the `hasPact` guard, one at a time → `npx jest features/pact/routes` fails each time; (c) add `import { Modal } from 'react-native'` with a `<Modal />` render to `m/features/streak/StreakScreen.tsx`, `m/features/recap/RecapScreen.tsx` and `m/features/rescue/RescueScreen.tsx` in turn → `npx jest components/modal-guard` fails each time
- [ ] Step 5.3: Fix minor issues inline (lint, formatting, obvious type errors) and rerun Step 5.1
- [ ] Step 5.4: For anything beyond minor (a merge defect outside `apps/mobile`, a failing API test not caused by the concurrent run): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Full check green with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (Verification)
- One mirror of the rescue window — Command: `grep -rn "RESCUE_WINDOW_HOURS =" apps/mobile` prints only `features/rescue/rules.ts` — Traces to: user requirement 2
- No old recap key left — Command: `grep -rn "recap.verified" apps/mobile --include=*.ts --include=*.tsx` prints nothing — Traces to: user requirement 3
- Catalogues complete — Command: `npx jest lib/i18n` (from `apps/mobile`) — Traces to: user requirement 3 ("catalogue test green")
- NC1-NC4 fail as described and pass once restored — Command: Step 5.2 commands — Traces to: user requirement (negative controls)
- DECISIONS diff confined to the wp6 section — Command: `git -C C:/dev/af-wt/wp6-streak-recap-mobile-r2 diff -U0 docs/DECISIONS.md` — Traces to: user requirement 4, file ownership
- No edit outside ownership — Command: `git -C C:/dev/af-wt/wp6-streak-recap-mobile-r2 status --short services packages infra apps/web` prints nothing — Traces to: file ownership bound

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The English "N of M approved" reads naturally beside "1 rescued" and "0 missed" on screen 20 — How to verify: read the recap block in the English render or the strings in `en.ts` — Traces to: user requirement 3
- The Danish native read of the recap block stays open (UX-SPEC 11) — How to verify: a Danish speaker reads `da.ts` `recap` — Traces to: wp6 decision 12

## Testing

Characterisation first: Step 1.3 runs tsc and jest on the integrated tree before F-m1 and F-m2 touch it, so a merge defect shows as red before any edit and is not confused with the rework. Suites: the mobile jest suite (streak, recap, rescue, today, plan, pact routes, camera-live routes, modal guard, catalogues), mobile lint and typecheck, and the rest of `node scripts/check.mjs` (secret scan, API ruff/mypy/pytest, contracts), which must stay green though this slice touches none of it. Negative controls: NC1 (streak_state without screen state), NC2 (open week's recap reachable), NC3 (a week met through a rescue reads met; fails before F-m2 because the fixture shows 2 verified), NC4 (modal guard and camera-live route test cover `/rescue`, `/streak`, `/recap`), each a temporary edit restored with git.

Why it was not caught: N/A - change, not a bug fix.

## Falsifiable Verification

- The app has one mirror of `rescue_window_hours`. Fails when: `grep -rn "RESCUE_WINDOW_HOURS =" apps/mobile` prints a line outside `features/rescue/rules.ts`, or `features/streak/rules.test.ts` still names `rescue_window_hours`.
- The streak's at-risk bound still uses the 24-hour window. Fails when: `features/streak/view.test.ts` "past the end of a locked week, counts to the end of the rescue window" is red.
- A recap of a week met through a rescue reads met. Fails when: the succeeded case in `RecapScreen.test.tsx` cannot find "3 af 3 godkendt" (it finds "2 af 3 godkendt"), or NC3 passes with `counted: m.verified`.
- The rescued line stays as the breakdown. Fails when: "1 reddet" / "1 rescued" is absent from the succeeded recap render.
- The merge kept both sides once. Fails when: Step 1.2's scans print a duplicate title, import or marker, or the route tests miss one of `/rescue/synthetic-1`, `/streak`, `/recap/synthetic-1`.
- An open week's recap is unreachable and an unknown streak state is an error. Fails when: NC2 or NC1 leaves its test green.
- Catalogues stay complete in both languages. Fails when: `catalogues.test.ts` reports a key in one catalogue only or a digit outside a placeholder.
- The whole tree is green. Fails when: `node scripts/check.mjs` exits non-zero after the concurrent-DB rerun rule.

## Bug Class and Guard

N/A - change: rework of two review findings, not a defect fix; the existing drift test in `features/rescue/rules.test.ts` already guards the one mirror.

## Risks

- A concurrent slice's pytest run makes `tests/db` fail (`SQLSTATE XX000`) — Mitigation: wait and rerun, record it in the changes log (task note).
- A mobile jest test flakes under load — Mitigation: rerun it alone, record it; a second failure is real.
- Renaming copy keys misses a use — Mitigation: `grep -rn "recap.verified"` empty and tsc (typed `t` keys if the catalogue is typed) plus `catalogues.test.ts`.
- The fixture change breaks a test that read member A's `verified: 3` — Mitigation: research grep found only `stats.test.ts` round-trips and the recap tests; Step 3.4's validation runs them.
- A negative control's temporary edit is not restored (staged files) — Mitigation: restore from the index (`git restore --source=:0`), then `git diff --stat` empty; never `/tmp` copies (memory: verify the verification step).
- The hand merge hides a defect only tsc/jest show — Mitigation: Step 1.3 before any edit.

## Open Decisions (resolve before implementing)

- Copy keys: rename `recap.verifiedOf`/`verified_*` to `recap.countedOf`/`counted_*` (placeholder `{{counted}}`), English "approved", Danish text unchanged — Recommended: rename (taken unattended; the key names the number it holds, and the English word matches `checkin.progress`). Impact if deferred: none blocking; keeping the old keys would leave a key called "verified" showing a sum that includes rescues.
- Fixture: `weekRecap` member A becomes 2 verified + 1 rescued of 3 — Recommended: change it (taken unattended, research §Open Decisions), so every recap test exercises F-m2. Impact if deferred: NC3 would need its own fixture.
- Nothing blocks the plan; David may override either at the gate.

## Out of Scope

- Round 1's other minor findings (5 slice-review, the remaining union minors) — Reason: task names F-m1 and F-m2 only (research §Open Decisions).
- The pact profile's placeholder band (wp6 decision 3) — Reason: follow-up, research §Potential Next Research.
- An API deadline field for an exact at-risk time — Reason: `services/` is outside file ownership.
- Any edit in `services/`, `packages/`, `infra/`, `apps/web`, other DECISIONS sections, or the platform repository — Reason: file ownership bound.
- Committing, pushing or merging — Reason: the main session owns commits; a merge on a client repo is David's A10 action.
