<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: research:wp10-runbook-release-config-r2 -->
# Research: wp10-runbook-release-config, rework round 2

**Commit:** 09966081dc4bbc1d09c171593acfd3a3f0854799 (round 1 is staged on top, uncommitted)
**Branch:** run/wp10-runbook-release-config-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp10-runbook-release-config-r2)
**Date:** 2026-12-28

Rework round 2 of CoTraining slice W10b. The latest review (`.rpi-tracking/reviews/2026-12-28/wp10-runbook-release-config-review.md`, status Needs Rework) has one major (F-M2/RT13: the App Store privacy label says fitness data is not collected) and one minor (F-m3/RT19: the no-iOS check reads only `submit.production`). The task adds three items: the Android versionCode increment in `eas.json` (the earlier pass's major), the runbook overview wording (already fixed as RT6) and the VERIFY table wording slip (already fixed as RT4). Docs and config only. No repo commands beyond reads were run; the repository's CLAUDE.md was not re-read in full here, so the verification command comes from the task (`node scripts/check.mjs`) and the review's re-run list (`npx jest --ci eas-submit app.config` in `apps/mobile`, `node scripts/secret-scan.mjs`).

## Scope and Success Criteria

- Scope in: `docs/STORE-METADATA.md` privacy and data-safety classification; `apps/mobile/eas.json` Android `autoIncrement`; `docs/RELEASE-ANDROID.md`, `docs/RUNBOOK.md`, `docs/DECISIONS.md` W10 decision 2 wording to match; `apps/mobile/eas-submit.test.ts` (all submit profiles, versionCode rule); `apps/mobile/AGENTS.md` and `docs/RELEASE-IOS.md` line 10 where they describe the production profile; the DECISIONS section "rework round 2".
- Scope out: `services/`, `scripts/spikes/`, `infra/`, the application id wiring (`android.package`), any store, EAS, az or gh call.
- Assumptions: A1 round 1's staged files are the base to edit (the task says keep round 1's fixes). A2 `build.production.android.autoIncrement: true` is valid EAS config under `appVersionSource: remote` (see External). A3 David decides the sessions classification; the doc only states the likely class and marks it VERIFY.
- Success criteria:
  - The planner can edit without re-reading the stores' definitions: the proposed classification and the exact lines are named.
  - Each item of the task maps to a cited line and a verification.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --repo` failed (exit 128, it read a stale worktree path, `wp9-report-block-admin`, not a git repo), so the search was run by hand: `git log --all --grep=wp10`, `git branch -a --list "*wp10*"`, `git worktree list`. Hits: `run/wp10-runbook-release-config` (worktree `C:/dev/af-wt/wp10-runbook-release-config`, 313dd99) is round 1 of this same slice, whose staged files this worktree carries; this task is its named rework, so it is dispositioned as the same slice's earlier round, not a competing shipment. Nothing is merged on main (no `docs/RUNBOOK.md` at 0996608, since all of round 1 shows `A` in staging).
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - each claim checked in the staged tree: (1) the privacy label lists fitness as not collected, `docs/STORE-METADATA.md:131`, while sessions are filed under "User content: other user content" at `:122` and under App activity at `:142`, no Fitness row in `:137-147`, and the VERIFY table `:165-184` has no sessions row; (2) `eas.json` `build.production` has `ios.autoIncrement` only (`apps/mobile/eas.json:28-31`) with `cli.appVersionSource: remote` (`eas.json:4`), so no Android version code increment exists; (3) the no-iOS test reads only `eas.submit.production` (`apps/mobile/eas-submit.test.ts:66-68`, type at `:12-14`); (4) the runbook overview already qualifies Android (`docs/RUNBOOK.md:5`) and the VERIFY wording already reads "step 11 and the Configuration section" (`docs/STORE-METADATA.md:172`), so those two are fixed in round 1 and need no edit.

## Research Questions

1. What does the data inventory support for session records, and how should both store declarations read? Answer below (Evidence, Selected Approach).
2. Is the Android version code increment fixed in `eas.json` yet, and what is the config? Not yet; `android.autoIncrement`.
3. What must the no-iOS check become, and which negative controls does it need? Iterate `Object.values(eas.submit)`.
4. Which docs repeat the "iOS only" production profile statement and must change together? Listed in Evidence.
5. Are the remaining minor wording items already done? Yes (premise item 4).

## Selected Approach

Three small edits, one per finding, plus the round record.

1. **Privacy label (RT13).** In `docs/STORE-METADATA.md`, remove "health and fitness data in Apple's sense" and the HealthKit justification from line 131's "Not collected" list. Add a row to the Apple table, or split line 122, so that the session records (when and how long someone trained, the weekly plan of training) carry the classification "Health and fitness: Fitness (Apple) or User content: other user content" marked **VERIFY (David)**, and the Play table gets the same: "Health and fitness: Fitness info, or App activity: other user-generated content" marked VERIFY (David). State the likely default as the cautious one: declare Fitness, since both stores define the type by what the data is, and a manual workout log is exercise data (review RT13, the listing's own category Health & Fitness at `:85`/`:110`). Add one VERIFY table row ("Whether session records are Fitness data on Apple and Fitness info on Play", source "This doc and `DATA-MAP.md`", decide by "App record creation"). Keep the two stores consistent: Apple Fitness and Play Fitness info are the same answer; the mapping must not differ between the tables.
2. **Android version code (earlier major).** Add `"android": { "autoIncrement": true }` beside `ios` in `build.production` (`eas.json:28-30`). Update every sentence that says the increment is missing: `docs/RELEASE-ANDROID.md:12,24-26,43`, `docs/RUNBOOK.md:32`, `docs/DECISIONS.md` W10 decision 2 (and the "leaves build profiles unchanged" clause), `docs/RELEASE-IOS.md:10`, `apps/mobile/AGENTS.md:34`. The application id remains the one thing missing; the first-build step keeps "fails until the application id is set". Rollback in `RUNBOOK.md:32` becomes: "build and submit a newer one (EAS raises the version code, `appVersionSource: remote`); Play never accepts a lower or repeated version code, so re-rolling out an earlier release is an alternative only for a release still held in the console. VERIFY (David)". Keep the VERIFY on the Play Console steps (RT14).
3. **Tests (RT19, plus the new rule).** In `eas-submit.test.ts`: type `submit` as `Record<string, {android?, ios?, ...}>` and replace the no-iOS test with a loop over `Object.values(eas.submit)`; keep the android track and draft tests on `production`. Add a test "raises the Android version code on every production build": `eas.build.production.android?.autoIncrement === true`. The `eas` type gains `build`. Negative controls recorded in the changes log: (e) add `submit.preview.ios` and see the loop test fail; (f) remove `build.production.android.autoIncrement` and see the new test fail; re-run (a) to (d) of round 1 are unchanged.
4. **Round record.** Add "Rework round 2" to the W10 section of `docs/DECISIONS.md`, as item 7 after item 6, listing the three changes and that decisions 1 and 2 changed wording only where the increment is concerned.

**Rationale:** Review RT13 and the task both name the fix as a VERIFY mark and consistent classification, not a final answer; the stores define Fitness by the data (RT13). `eas.json` has the iOS key only (`eas.json:28-30`), and Expo's build config accepts the Android counterpart (External). The test gap is the same shape as RT7/RT19, closed by iteration the review itself proposes.

**Pattern reference:** `apps/mobile/eas.json:28-30` (`ios.autoIncrement`, mirrored for Android); `apps/mobile/eas-submit.test.ts:16-27,56-64` (key-name loop, `keysOf`/`stringsOf` helpers); VERIFY table rows at `docs/STORE-METADATA.md:165-184`.

**Implementation impact (preview, not a plan):**

- `docs/STORE-METADATA.md` (lines 122, 131, 142, the VERIFY table)
- `apps/mobile/eas.json` (production profile)
- `apps/mobile/eas-submit.test.ts`
- `docs/RELEASE-ANDROID.md`, `docs/RUNBOOK.md`, `docs/RELEASE-IOS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`
- `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-changes.md` (rework round 2 entry, negative controls)

## Evidence

### Codebase

- `docs/STORE-METADATA.md:122` - Apple row "User content: other user content" lists "sessions (when and how long)" among pact, plan, approvals, rescues.
- `docs/STORE-METADATA.md:131` - "Not collected, now or planned: location, contacts, health and fitness data in Apple's sense (no HealthKit; the app records only when and how long someone trains), ..." This is the F-M2 defect.
- `docs/STORE-METADATA.md:137-147` - the Play table has no Health and fitness row; sessions sit in the App activity row at `:142`.
- `docs/STORE-METADATA.md:85,110` - category Health & Fitness; `:23,55` - "fitness" keyword (per review RT13; not re-opened here beyond `:110`).
- `docs/STORE-METADATA.md:161-184` - VERIFY table, 20 rows, none about the sessions classification; line 168 covers only the category and Play's health-app declaration.
- `docs/STORE-METADATA.md:172` - already reads "step 11 and the Configuration section" (RT4 fixed).
- `docs/RUNBOOK.md:5` - overview already says Android reaches the API through the Play internal track once the follow-up lands, until then a build fails (RT6 fixed).
- `docs/RUNBOOK.md:32` - Android rollback: "A newer build needs a higher version code, which the production profile does not raise yet".
- `docs/RELEASE-ANDROID.md:12,24-26,43` - state that production raises only the iOS number and that the second upload is refused.
- `docs/DECISIONS.md` W10 decision 2 (item 2 under "W10 decisions", about line 765) - "the same slice adds the Android version code increment ... This slice leaves the build profiles unchanged".
- `docs/RELEASE-IOS.md:10` - "`production` (store, iOS build number incremented by EAS)"; `:49` - EAS owns the build number, `appVersionSource: remote`, `autoIncrement`.
- `apps/mobile/AGENTS.md:34` - the config row for `eas.json`.
- `apps/mobile/eas.json:4` - `"appVersionSource": "remote"`; `:28-30` - `"ios": {"autoIncrement": true}` under `build.production`; `:41-48` - the `submit.production.android` block with `track: internal`, `releaseStatus: draft`.
- `apps/mobile/eas-submit.test.ts:12-14` - the `eas` type (submit only, no `build`); `:56-59` credential key loop, `:61-64` key-file loop, `:66-68` no-iOS check on `submit.production` only (F-m3).
- Data inventory: platform `DATA-MAP.md` is not in this repository (review RT16); the repository evidence for sessions is `services/api/cotraining/app/checkin/commands.py` and `adapters/db/stats.py` (session records with a start and a duration; located by grep, not read in full). The classification therefore rests on the doc's own table (`:122`) and stays VERIFY.

### External

- Expo documentation, `eas.json` build reference (`ios.autoIncrement`, `android.autoIncrement`, `appVersionSource: remote`): not fetched in this run (no network tool call made). RELEASE-ANDROID.md already cites Expo's docs "checked 2026-12-28". Treat A2 as unverified here: the planner re-checks the key name `android.autoIncrement` at https://docs.expo.dev/build-reference/eas-json/ before editing, and records the date. If the key proves different, the change is one line in `eas.json` and in the new test.
- Apple's and Google's definitions of Fitness data / Fitness info: not fetched; the claim rests on the review's reading (RT13), which is why the doc marks it VERIFY (David) and does not assert either answer as final.

### Conventions Observed

- Every unsettled fact carries "VERIFY (David)" in the line and a row in the VERIFY table - `docs/STORE-METADATA.md:110,111,119,126-129,149,151,156-158,165-184`.
- Negative controls recorded in the changes log with letters (a) to (d) - review "Documented Deviations".
- Config guarded by a jest test beside the config - `apps/mobile/eas-submit.test.ts`, `app.config.test.ts`.
- Docs ship with the change; no ids, keys or paths in the repository - `apps/mobile/eas-submit.test.ts:3-8`.

## Alternatives Evaluated

### Alternative A: Classify sessions as definitely not fitness data

- Summary: keep line 131 and add only a VERIFY mark.
- Pros: smallest diff.
- Cons: still asserts a classification the record does not settle; wrong answer is the error store review acts on.
- Rejected because: review RT13 and the task require the classification given as the supportable one and marked VERIFY, consistently on both stores.

### Alternative B: Declare sessions as Fitness on both stores, as settled

- Summary: add the Fitness rows without a mark.
- Pros: cautious over-declaration.
- Cons: same defect in the other direction; the task says mark VERIFY.
- Rejected because: the stores' treatment of a manual log is a judgement call (RT13 confidence note).

### Alternative C: Leave the version code to the follow-up slice (round 1 position)

- Summary: keep eas.json unchanged and the docs as they are.
- Pros: no config change; matches DECISIONS W10 decision 2.
- Cons: the task now explicitly requires the increment in `eas.json`; the gap is one line.
- Rejected because: STAGE-INPUT task names `eas.json` among the fix locations; the increment is independent of the application id.

### Alternative D: Add the Android increment through `build.production.autoIncrement` for both platforms

- Summary: one key replaces `ios.autoIncrement`.
- Pros: shorter.
- Cons: edits the working iOS line; the iOS build path was proven (`docs/RELEASE-IOS.md:49`).
- Rejected because: an untested iOS change for no benefit; the separate `android` key is additive.

## Open Decisions for the User

- Sessions classification - options: Fitness (Apple) and Fitness info (Play); or other user content and App activity. Recommendation: declare Fitness / Fitness info as the working answer, marked VERIFY (David), since both stores classify by the data and the listing sits in Health & Fitness.
- Whether `android.autoIncrement` ships before the application id lands (an Android build still fails without the id) - recommendation: yes, it is inert until then and prevents a repeated version code.
- Whether to drop the "no iOS submit profile" policy test (RT30: policy guard, not a task requirement) - recommendation: keep it, now over every profile.

## Potential Next Research

- The application id and `android.package` wiring - Reason: the one remaining Android build blocker. Reference: `docs/RELEASE-ANDROID.md:18-22`.
- Platform `DATA-MAP.md` against the privacy and data-safety answers - Reason: manual criterion pending David. Reference: review "Outstanding".
- Whether Play allows an earlier version code on a track (RT14) - Reason: rollback wording. Reference: `docs/RUNBOOK.md:32`.
