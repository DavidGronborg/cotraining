<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: plan:wp10-runbook-release-config-r2 -->
# Implementation Plan: wp10-runbook-release-config, rework round 2

**Research:** `.rpi-tracking/research/2026-12-28/wp10-runbook-release-config-r2-research.md`
**Date:** 2026-12-28
**Task kind:** change - STAGE-INPUT `taskKind`; a docs-and-config rework of the slice's latest review
Recurrence verdict: DOWN - store declarations and the release config drifting from the app's real behaviour go down because a jest rule pins the Android version-code increment and the no-iOS rule now covers every submit profile, each proven by a negative control

Unattended run (wf-wave): no question was asked. Assumptions are logged under Open Decisions with the recommendation acted on. The Agent tool is not available to this role, so the plan was written in this context. The research's start gates hold no blocking value: already shipped NO (the hit is this slice's round 1), task kind change, premise CONFIRMED. The plan re-read the staged lines it cites in the worktree on 2026-12-28 (`eas.json`, `eas-submit.test.ts`, `STORE-METADATA.md:115-184`, `RUNBOOK.md:5,32`, `RELEASE-ANDROID.md:12-26,43`, `RELEASE-IOS.md:10`, `apps/mobile/AGENTS.md:34`, `DECISIONS.md:765-773`). One correction to the research: `docs/RUNBOOK.md:5` names "the application id and the version code" as the follow-up's prerequisites, so once the increment lands it must name the application id only (the task's minor item); it is not yet fully fixed.

## Overview

Fix the latest review's findings in docs and config: classify session records as fitness data (VERIFY, David) on both stores, add the Android version-code increment to `eas.json` with the docs and a test to match, widen the no-iOS submit test to every profile, and record the round in `docs/DECISIONS.md`.

## Objectives

### User Requirements

- "the App Store privacy label must not state fitness data is not collected: sessions record training; give the classification the data inventory supports and mark it VERIFY for David, consistently with the Play data-safety answers" — Source: STAGE-INPUT task (major); review RT13 / F-M2
- "the Android versionCode increment under remote versioning in eas.json and in RELEASE-ANDROID and RUNBOOK rollback" — Source: STAGE-INPUT task (major, earlier pass)
- "the no-iOS submit check covers every submit profile" — Source: STAGE-INPUT task (minor); review RT19 / F-m3
- "the runbook overview says the Play internal track waits for the application id follow-up" — Source: STAGE-INPUT task (minor)
- "the VERIFY table wording slip" — Source: STAGE-INPUT task (minor); already fixed in round 1 (`docs/STORE-METADATA.md:172` reads "step 11 and the Configuration section"), keep it
- "Record the round in the slice's DECISIONS section as rework round 2. Docs and config only." — Source: STAGE-INPUT task
- "keep round 1's fixes" — Source: STAGE-INPUT task
- "node scripts/check.mjs exits 0 with the slice staged; any changed config test fails with its rule removed (negative control in the changes log)" — Source: STAGE-INPUT task, Verification

### Derived Objectives

- Every sentence that says the production profile raises only the iOS build number changes with `eas.json`, so no doc contradicts the config — Derived from: research §Selected Approach 2, §Evidence (RELEASE-ANDROID, RUNBOOK, DECISIONS, RELEASE-IOS, apps/mobile AGENTS.md)
- The application id stays the one Android build blocker, named as such everywhere — Derived from: research §Selected Approach 2
- The `eas` type in the test covers `build` and every `submit` profile — Derived from: research §Selected Approach 3

## Root Cause and Fix

N/A - change task: review findings on docs and config, not a defect with a runtime root cause.

## Context

### Files this plan touches

- `docs/STORE-METADATA.md` — modify (Apple table sessions row, "Not collected" line, Play table, VERIFY table row)
- `apps/mobile/eas.json` — modify (`build.production.android.autoIncrement`)
- `apps/mobile/eas-submit.test.ts` — modify (type, no-iOS loop, version-code test)
- `docs/RELEASE-ANDROID.md` — modify (line 12, prerequisites section 14-26, step at line 43)
- `docs/RUNBOOK.md` — modify (overview line 5, Android rollback line 32)
- `docs/RELEASE-IOS.md` — modify (line 10, production profile description)
- `apps/mobile/AGENTS.md` — modify (line 34, `eas.json` row)
- `docs/DECISIONS.md` — modify (W10 decision 1 last clause, decision 2, new item 7)
- `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-r2-changes.md` — add (the implement stage's changes log: step status, negative controls (e) and (f), command output)
- `.rpi-tracking/reviews/2026-12-28/wp10-runbook-release-config-review.md` — read-only reference
- `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-changes.md` — read-only reference (round 1 negative controls (a) to (d))
- `CLAUDE.md`, `AGENTS.md`, `docs/DEPLOY.md` — read-only reference
- `services/`, `scripts/spikes/` — not touched (task bound)

### Standards to follow

- `CLAUDE.md` (cotraining) — `node scripts/check.mjs` is the one verification; repeat threshold 3; no secrets, ids or key paths beyond what `eas.json` already holds
- `apps/mobile/AGENTS.md` — config guarded by a jest test beside the config
- `docs/STORE-METADATA.md` convention — every unsettled fact carries "VERIFY (David)" inline and a row in the VERIFY table
- Changes-log convention — negative controls lettered; round 1 used (a) to (d), this round adds (e) and (f)

### External dependencies

- EAS build config: `build.<profile>.android.autoIncrement` (boolean; with `cli.appVersionSource: remote` it raises the version code EAS stores) — https://docs.expo.dev/build-reference/eas-json/ and https://docs.expo.dev/build-reference/app-versions/ ; not fetched in this run (research §External A2). The implementer records it as known from Expo's reference and marks the docs' existing VERIFY on the first two Android builds; no network call is required to make the edit.
- Apple App Privacy "Health and fitness: Fitness" and Google Play data safety "Health and fitness: Fitness info" — definitions not fetched; the doc states them as the working answer marked VERIFY (David).

## Adjacent Code

- `apps/mobile/eas.json:28-30` — `build.production.ios.autoIncrement: true`; stays unchanged (research Alternative D: no edit to the proven iOS path)
- `apps/mobile/eas.json:4` — `cli.appVersionSource: remote`; unchanged, it is what makes `autoIncrement` act on EAS's stored version code
- `apps/mobile/eas.json:41-48` — `submit.production.android`; unchanged, the existing track and draft tests keep reading it
- `apps/mobile/app.config.test.ts` — guards the build profiles' env (EXPO_PUBLIC_DEV_SIGNIN, https); not changed, `autoIncrement` is not an env value
- `docs/STORE-METADATA.md:168` — VERIFY row on category and Play's health-app declaration; kept, the new sessions row sits beside it
- `docs/RELEASE-IOS.md:49` — EAS owns the build number; unchanged
- `docs/DECISIONS.md:41` — W1 decision 6 (EAS owns the iOS build number); historical, unchanged

## Simplest Version Considered

The smallest change: edit line 131 to drop the fitness claim, add `android.autoIncrement` to `eas.json`, and change the test's `production` lookup to a loop. This plan adds the matching doc sentences (five files repeat "iOS only"), the VERIFY table row and Play row so both stores give the same answer, one jest rule for the increment (the task requires a negative control for a changed config rule), and the DECISIONS round record the task requires.

## Implementation Checklist

### [ ] Phase 1: Store privacy classification

<!-- parallelizable: true -->

- [ ] Step 1.1: In `docs/STORE-METADATA.md`, Apple table row at line 122 ("User content: other user content"), remove "sessions (when and how long)" from its "What it is" cell, and add a new row directly below it: `| Health and fitness: fitness | Sessions: when and how long someone trained, against the weekly plan (a manual log; no HealthKit, no sensor) | Yes | Yes | Yes | No | App functionality. VERIFY (David): Fitness, or other user content |`
  - Why: task major item; review RT13; research §Selected Approach 1 (declare Fitness as the cautious working answer)
  - Success: the Apple table has one Health and fitness row naming sessions with VERIFY (David); line 122 no longer lists sessions
  - Validation: `grep -n "Health and fitness" docs/STORE-METADATA.md` shows the row
- [ ] Step 1.2: In `docs/STORE-METADATA.md` line 131, delete "health and fitness data in Apple's sense (no HealthKit; the app records only when and how long someone trains), " from the "Not collected" list, and append to the sentence: "Health data (HealthKit, Health Connect, body measurements) is not collected; session records are declared above as fitness data."
  - Why: task major item ("must not state fitness data is not collected")
  - Success: no line says fitness data is not collected
  - Validation: `grep -n "fitness data in Apple" docs/STORE-METADATA.md` returns nothing
- [ ] Step 1.3: In the Play table, change line 142 to "App activity: other user-generated content (pact, plan, dispute reasons)" and add a row below it: `| Health and fitness: fitness info (sessions: when and how long someone trained) | Collected | Collected | Required | App functionality. VERIFY (David): Fitness info, or other user-generated content, as on Apple |`
  - Why: task ("consistently with the Play data-safety answers"); research §Selected Approach 1
  - Success: sessions sit under Fitness info on Play and Fitness on Apple, both VERIFY (David)
  - Validation: `grep -n "fitness info" docs/STORE-METADATA.md`
- [ ] Step 1.4: Add a VERIFY table row after the "Category (Health & Fitness) …" row (line 168): `| Whether session records are Fitness (Apple) and Fitness info (Play), or other user content | Declared as fitness on both stores, the cautious answer; a manual log with no HealthKit | This doc; platform `DATA-MAP.md` | App record creation |`
  - Why: STORE-METADATA convention (every VERIFY has a table row); research §Selected Approach 1
  - Success: the VERIFY table holds 21 rows, one naming the sessions classification
  - Validation: (manual verification) read the table

### [ ] Phase 2: Android version code increment

<!-- parallelizable: true -->

- [ ] Step 2.1: In `apps/mobile/eas.json` `build.production`, add `"android": { "autoIncrement": true },` directly after the `ios` block (after line 30), leaving `ios` untouched
  - Why: task major item (earlier pass); research §Selected Approach 2
  - Success: `build.production.android.autoIncrement === true`; JSON parses
  - Validation: `node -e "console.log(require('./apps/mobile/eas.json').build.production.android.autoIncrement)"` prints `true`
- [ ] Step 2.2: In `apps/mobile/eas-submit.test.ts`: widen the `eas` type to `{ build: { production: { android?: Record<string, Json>; ios?: Record<string, Json> } & Record<string, Json> } & Record<string, Json>; submit: Record<string, { android?: Record<string, Json>; ios?: Json } & Record<string, Json>> }`, keep the track and draft tests on `eas.submit.production`, replace the no-iOS test body with a loop asserting no profile in `Object.entries(eas.submit)` has an `ios` key (collect offending profile names, `expect(found).toEqual([])`), rename it "has no iOS submit profile in any submit profile: the Apple answers stay interactive", and add `it('raises the Android version code on every production build (appVersionSource: remote)', …)` asserting `eas.build.production.android?.autoIncrement` is `true`. Update the header comment's rule line to name the increment
  - Why: task minor item (RT19) and the version-code rule; research §Selected Approach 3
  - Success: `npx jest --ci eas-submit` in `apps/mobile` passes with 6 tests
  - Validation: `npm test -w @cotraining/mobile -- --ci eas-submit`
- [ ] Step 2.3: In `docs/RELEASE-ANDROID.md`: line 12 becomes "… They set no Android variable yet; `production` raises the iOS build number and the Android version code (`ios.autoIncrement`, `android.autoIncrement`)"; rename the section at line 14 to "Prerequisite: the application id" with its intro "An Android build needs one thing the configuration does not hold yet: the application id. A follow-up slice adds it."; rewrite the "The version code increment" subsection (line 24-26) to say `build.production` sets `autoIncrement` under both `ios` and `android`, so with `appVersionSource: remote` EAS raises the stored Android version code on each production build and Play accepts each new upload, guarded by `apps/mobile/eas-submit.test.ts`; keep "**VERIFY (David):** EAS's remote version code behaviour on the first two Android builds"; and at line 43 drop "a second build cannot be uploaded until the version code increment is set", keeping "Fails until the application id above is set."
  - Why: task major item names RELEASE-ANDROID; research §Selected Approach 2
  - Success: no sentence in the file says the Android version code is not raised
  - Validation: `grep -n "ios. only\|raises only\|cannot be uploaded until" docs/RELEASE-ANDROID.md` returns nothing
- [ ] Step 2.4: In `docs/RUNBOOK.md` line 5, change "(Prerequisites: the application id and the version code)" to "(Prerequisite: the application id)"; line 32 Android rollback becomes: "**Android app:** build and submit a newer one: EAS raises the version code on each production build (`appVersionSource: remote`, `android.autoIncrement`), and Play never accepts a version code it has already seen. Re-releasing an earlier build is possible only while that release is still held on the track in the Play Console. Until the application id lands (`docs/RELEASE-ANDROID.md`, Prerequisite) there is no Android build to roll back. **VERIFY (David):** the Play Console steps for an earlier release."
  - Why: task minor (overview) and major (RUNBOOK rollback); research §Selected Approach 2; RT14 VERIFY kept
  - Success: overview names only the application id; rollback names the increment and keeps VERIFY
  - Validation: `grep -n "does not raise yet\|and the version code)" docs/RUNBOOK.md` returns nothing
- [ ] Step 2.5: In `docs/RELEASE-IOS.md` line 10, change "`production` (store, iOS build number incremented by EAS)" to "`production` (store; EAS raises the iOS build number and the Android version code)"
  - Why: research §Evidence (RELEASE-IOS:10 repeats the profile statement)
  - Success: the line names both increments
  - Validation: `grep -n "Android version code" docs/RELEASE-IOS.md`
- [ ] Step 2.6: In `apps/mobile/AGENTS.md` line 34, change "the EAS build profiles;" to "the EAS build profiles (production raises the iOS build number and the Android version code, guarded by `eas-submit.test.ts`);"
  - Why: research §Evidence (AGENTS.md:34 describes `eas.json`); docs ship with the config
  - Success: the row names the increment and its guard
  - Validation: `grep -n "Android version code" apps/mobile/AGENTS.md`

### [ ] Phase 3: Round record

<!-- parallelizable: false -->

- [ ] Step 3.1: In `docs/DECISIONS.md` W10 decision 1, change "and on an iOS submit profile" to "and on an iOS key in any submit profile, and on a production build profile without `android.autoIncrement`"; in decision 2, replace from "The same slice adds the Android version code increment:" to the end of the item with "The Android version code increment is not deferred: `build.production` sets `autoIncrement` under `android` as under `ios` (rework round 2), so with `appVersionSource: remote` each production build carries a new version code (`docs/RELEASE-ANDROID.md`, Prerequisite)."
  - Why: research §Selected Approach 2 and 4
  - Success: decision 2 no longer says the build profiles are unchanged
  - Validation: `grep -n "leaves the build profiles unchanged" docs/DECISIONS.md` returns nothing
- [ ] Step 3.2: Add item 7 after W10 decision 6: "7. **Rework round 2 (review of 2026-12-28, wave W10b).** Session records are declared as fitness data, Fitness on Apple and Fitness info on Play, marked VERIFY (David): the earlier label said fitness data was not collected, while sessions record training (`docs/STORE-METADATA.md`). `build.production.android.autoIncrement: true` raises the Android version code under remote versioning; decision 2 changed to match, and `RELEASE-ANDROID.md`, `RUNBOOK.md` (overview and rollback), `RELEASE-IOS.md` and `apps/mobile/AGENTS.md` say so. `eas-submit.test.ts` checks every submit profile for an iOS key and the production profile for the Android increment. Docs and config only."
  - Why: task ("Record the round in the slice's DECISIONS section as rework round 2")
  - Success: item 7 exists under W10 decisions
  - Validation: `grep -n "Rework round 2 (review of 2026-12-28" docs/DECISIONS.md`

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Negative control (e): add `"preview": { "ios": {} }` under `submit` in `apps/mobile/eas.json`, run `npm test -w @cotraining/mobile -- --ci eas-submit`, record that the no-iOS test fails naming `preview`, then restore with `git -C <worktree> diff` checked empty against the Step 2.1 state (re-apply by hand, never `git checkout` the staged file, which would drop round 1)
  - Why: task Verification (negative control); research §Selected Approach 3
  - Success: the failing output is in the changes log; the file is back to its Step 2.1 content
- [ ] Step 4.2: Negative control (f): delete `build.production.android` from `apps/mobile/eas.json`, run the same jest command, record that the version-code test fails, restore the block
  - Why: task Verification; research §Selected Approach 3
  - Success: failing output recorded; `node -e` from Step 2.1 prints `true` again
- [ ] Step 4.3: Run project-wide validation with the slice staged (`git -C <worktree> add` the changed files)
  - Commands: `node scripts/check.mjs` (exit 0), `node scripts/secret-scan.mjs`, `npm test -w @cotraining/mobile -- --ci eas-submit app.config`
- [ ] Step 4.4: Fix minor issues inline (lint, formatting, type errors in `eas-submit.test.ts`)
- [ ] Step 4.5: For anything beyond minor (for example `check.mjs` red on a part the slice does not touch, such as `infra/verify.mjs` without a Bicep CLI): stop, record the output in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `node scripts/check.mjs` exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- The submit and build-profile tests pass — Command: `npm test -w @cotraining/mobile -- --ci eas-submit app.config` — Traces to: task minor (RT19) and major (version code)
- No fitness "not collected" claim remains — Command: `grep -n "fitness data in Apple" docs/STORE-METADATA.md` (no output) — Traces to: task major (RT13)
- No doc says the Android version code is not raised — Command: `grep -rn "raises only the iOS\|does not raise yet\|leaves the build profiles unchanged\|cannot be uploaded until the version code" docs apps/mobile/AGENTS.md` (no output) — Traces to: task major (version code)
- No secret or key path added — Command: `node scripts/secret-scan.mjs` — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Negative controls (e) and (f) each show a failing jest run in the changes log — How to verify: read the changes log's negative-control section — Traces to: task Verification
- Sessions are classified the same way on both stores and marked VERIFY (David) — How to verify: read the Apple and Play tables and the VERIFY table in `docs/STORE-METADATA.md` — Traces to: task major (RT13)
- The fitness classification is right for the stores — How to verify: David checks Apple's and Google's definitions at app record creation — Traces to: VERIFY row (Step 1.4)
- `android.autoIncrement` raises the version code on EAS — How to verify: David's first two Android builds, after the application id lands — Traces to: RELEASE-ANDROID VERIFY

## Testing

Characterisation first: before editing, run `npm test -w @cotraining/mobile -- --ci eas-submit app.config` on the staged round 1 tree and record 5 passing `eas-submit` tests in the changes log. Then the two new or changed rules each get a negative control: (e) an `ios` key under a non-production submit profile fails the loop test; (f) removing `build.production.android` fails the version-code test. Round 1's controls (a) to (d) cover the unchanged rules and are not re-run beyond the full suite. Docs are checked by the grep criteria above. `node scripts/check.mjs` runs the whole chain, including mobile lint and typecheck over the widened test type.

Why it was not caught: N/A - change task; the earlier rule read one profile by design, and the review caught the gap

## Falsifiable Verification

- The production build profile raises the Android version code. Fails when: `eas-submit` jest output shows "raises the Android version code" failing, or `node -e` on `build.production.android.autoIncrement` prints anything but `true`
- No submit profile carries an iOS block. Fails when: negative control (e) shows the loop test passing with `submit.preview.ios` present
- The version-code test guards the rule. Fails when: negative control (f) shows the test passing with `build.production.android` removed
- The privacy label no longer says fitness data is not collected. Fails when: `grep -n "fitness data in Apple" docs/STORE-METADATA.md` prints a line
- Both stores give sessions the same classification. Fails when: the Apple table's sessions row and the Play table's sessions row name different types (Fitness against other user content)
- The slice is green. Fails when: `node scripts/check.mjs` exits non-zero

## Bug Class and Guard

N/A - change task: rework of review findings on docs and config, not a bug fix.

## Risks

- `android.autoIncrement` has a different key or behaviour under remote versioning — Mitigation: Expo's eas.json reference documents `android.autoIncrement`; the RELEASE-ANDROID VERIFY on the first two builds stays; a wrong key is a one-line change in `eas.json` and the test
- Declaring Fitness over-declares if the stores treat a manual log as other user content — Mitigation: marked VERIFY (David) on both rows and in the VERIFY table; over-declaring is the cautious error for store review
- A negative-control restore drops round 1's staged changes — Mitigation: restore by re-editing the file, never `git checkout --` or `git restore --staged` on a staged round 1 file; confirm with `git -C <worktree> diff --cached --stat`
- `check.mjs` red on an environment part (Bicep CLI, uv) unrelated to the slice — Mitigation: Step 4.5 records it and hands back; never weaken a check
- Labelling clash: the round 1 changes log already has a "Rework 2" section — Mitigation: the DECISIONS item names its review date and wave (W10b) so it reads unambiguously

## Open Decisions (resolve before implementing)

- Sessions classification on the stores — Recommended: Fitness (Apple) and Fitness info (Play), marked VERIFY (David), as research recommends; acted on unattended. Impact if deferred: none for the build; David settles it at app record creation
- Ship `android.autoIncrement` before the application id lands — Recommended: yes; inert until an Android build exists and it prevents a repeated version code (research Open Decisions); acted on. Impact if deferred: the docs keep a known blocker the task asks to remove
- Keep the no-iOS policy test (RT30 called it a policy guard, not a requirement) — Recommended: keep, now over every profile; acted on. Impact if deferred: none
- The VERIFY-table wording slip and the overview wording are partly fixed in round 1 — Recommended: keep line 172 as is, and edit RUNBOOK line 5 only to drop "and the version code" (Step 2.4). Impact if deferred: the overview would name a prerequisite this round removes

## Out of Scope

- The Android application id (`android.package`, `COTRAINING_ANDROID_PACKAGE` wiring) — Reason: deferred to David and a follow-up slice (W10 decision 2)
- Any EAS, store, az, gh or deploy call, and any git remote — Reason: task Bounds
- `services/`, `scripts/spikes/`, `infra/` — Reason: task Bounds; docs and config only
- Fetching and transcribing Apple's and Google's data-type definitions — Reason: the classification is VERIFY (David); no network call in this slice
- Changing `ios.autoIncrement` or moving `autoIncrement` up to the profile — Reason: research Alternative D, the proven iOS path stays untouched
- Editing the round 1 changes log or the review log — Reason: earlier rounds' records; this round writes its own changes log
