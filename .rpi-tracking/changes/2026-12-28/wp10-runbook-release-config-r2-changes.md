<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: implement:wp10-runbook-release-config-r2 -->
# Changes: wp10-runbook-release-config, rework round 2

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp10-runbook-release-config-r2-plan.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp10-runbook-release-config-r2-research.md`
**Review worked:** `.rpi-tracking/reviews/2026-12-28/wp10-runbook-release-config-review.md` (Re-review 2: F-M2/RT13, F-m3/RT19)
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended, wf-wave; no question asked)
**Worktree:** `C:/dev/af-wt/wp10-runbook-release-config-r2` of `C:/dev/cotraining`, branch `run/wp10-runbook-release-config-r2`, base 0996608, round 1 staged on top. Commands come from that repository's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`).

## Summary

Rework round 2 fixes the latest review's findings in docs and config only, and keeps round 1's fixes. Session records are now declared as fitness data on both stores: "Health and fitness: fitness" on Apple and "Health and fitness: fitness info" on Play. Both rows are marked VERIFY (David), and a VERIFY table row names the open question. The "Not collected" line no longer says fitness data is not collected (F-M2/RT13). `apps/mobile/eas.json` `build.production` now sets `android.autoIncrement: true`, so under `cli.appVersionSource: remote` EAS raises the Android version code on each production build. `RELEASE-ANDROID.md`, `RUNBOOK.md` (overview and rollback), `RELEASE-IOS.md`, `apps/mobile/AGENTS.md` and W10 decisions 1 and 2 now say the same, and the application id is named as the one Android prerequisite left. `eas-submit.test.ts` checks every submit profile for an iOS key (F-m3/RT19) and pins the Android increment. Each changed rule fails with its rule removed: negative controls (e) and (f). The round is recorded as W10 decision 7, "Rework round 2". `node scripts/check.mjs` exits 0 with the slice staged.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-r2-changes.md`: this log.

### Modified

- `docs/STORE-METADATA.md`: the Apple table's "other user content" row no longer lists sessions. A new row "Health and fitness: fitness" covers sessions (VERIFY (David): Fitness, or other user content). The "Not collected" line drops the fitness claim and says that health data (HealthKit, Health Connect, body measurements) is not collected while session records are declared as fitness data. The Play table moves sessions to a new "Health and fitness: fitness info" row (VERIFY (David), as on Apple). The VERIFY table gains a row on the sessions classification (now 21 rows).
- `apps/mobile/eas.json`: `build.production.android.autoIncrement: true`, after the unchanged `ios` block.
- `apps/mobile/eas-submit.test.ts`: the `eas` type now covers `build.production` and every `submit` profile. The no-iOS test loops over `Object.entries(eas.submit)` and names any offending profile. A new test, "raises the Android version code on every production build", was added. The header's rule line names both rules. 6 tests.
- `docs/RELEASE-ANDROID.md`: the "already holds" bullets name the widened test and say `production` raises both the iOS build number and the Android version code. The section is now "Prerequisite: the application id", with a one-thing intro. "The version code increment" describes the config that exists, its guard and its VERIFY on the first two Android builds. Step 7 drops "a second build cannot be uploaded…".
- `docs/RUNBOOK.md`: the overview reads "(Prerequisite: the application id)". The Android rollback is now: build and submit a newer one (EAS raises the version code). Re-releasing an earlier build is possible only while it is held on the track, and there is no Android build until the application id lands. The VERIFY on the Play Console steps is kept.
- `docs/RELEASE-IOS.md`: line 10's production profile reads "store; EAS raises the iOS build number and the Android version code".
- `apps/mobile/AGENTS.md`: the `eas.json` row names the production increments and their guard.
- `docs/DECISIONS.md`: W10 decision 1 names the widened test rules. Decision 2 says the version code increment is not deferred. New decision 7 records "Rework round 2 (review of 2026-12-28, wave W10b)".

### Removed

- None.

## Validation

### Characterisation (before the test edit)

- `npm test -w @cotraining/mobile -- --ci eas-submit` with round 1's test file: pass, 5 of 5. This run came after the Step 2.1 `eas.json` edit (see Additional or Deviating Changes). Round 1's rules do not read `build`, so the run characterises round 1's rules unchanged.

### Phase 1: Store privacy classification

- `grep -n "fitness data in Apple" docs/STORE-METADATA.md`: no output (pass).
- `grep -n "Health and fitness" docs/STORE-METADATA.md`: the Apple row and the Play row, both marked VERIFY (David).

### Phase 2: Android version code increment

- `node -e "console.log(require('./apps/mobile/eas.json').build.production.android.autoIncrement)"`: `true`.
- `npm test -w @cotraining/mobile -- --ci eas-submit`: pass, 6 of 6.
- `grep -rn "raises only the iOS\|does not raise yet\|leaves the build profiles unchanged\|cannot be uploaded until the version code\|and the version code)" docs apps/mobile/AGENTS.md`: no output (pass).

### Negative controls (this round: (e) and (f); round 1's (a) to (d) are in `wp10-runbook-release-config-changes.md`)

The copy of `eas.json` from after Step 2.1 was kept in the session scratchpad. Each mutation was written with `node -e`, and the file was restored by copying it back. `cmp` and `git hash-object` confirmed the file was identical to the Step 2.1 state. No `git checkout` or `git restore` was used, so round 1's staged changes stayed intact.

- **(e)** Added `"preview": { "ios": {} }` under `submit`. `npm test -w @cotraining/mobile -- --ci eas-submit`: **fail**, 1 failed, 5 passed. `● eas.json submit profiles › has no iOS submit profile in any submit profile: the Apple answers stay interactive`, with Received `Array [ "preview" ]`. Restored: identical.
- **(f)** Deleted `build.production.android`. Same command: **fail**, 1 failed, 5 passed. `● eas.json submit profiles › raises the Android version code on every production build (appVersionSource: remote)`: Expected `true`, Received `undefined`. Restored: identical, and `node -e` prints `true`.

### Phase 4: Project-wide validation (slice staged with `git add`)

- `npm ci`: pass (installed per `CLAUDE.md`; `uv sync` runs inside `check.mjs`).
- `node scripts/check.mjs`, first run: **exit 1**. Only `mobile test` failed: `components/PactBand.test.tsx:46` "draws %j with its words and its own mark" exceeded jest's 5000 ms timeout on the first, cold jest run (1365 of 1366 passed). That file is outside the slice, which changed no component. `npm test -w @cotraining/mobile -- --ci PactBand` alone: 42 of 42 passed.
- `node scripts/check.mjs`, second run: **exit 0**, `check: all 18 steps ok (--fast)`. Mobile test: 1366 of 1366.
- `node scripts/secret-scan.mjs`: 974 files, 0 findings.
- `npm test -w @cotraining/mobile -- --ci eas-submit app.config`: 133 of 133.

### Manual verification (pending human)

- Negative controls (e) and (f) each show a failing jest run. How to verify: read the section above. Status: **pending human verification**
- Sessions are classified the same way on both stores and marked VERIFY (David). How to verify: read the Apple, Play and VERIFY tables in `docs/STORE-METADATA.md`. Status: **pending human verification**
- The fitness classification is right for the stores. How to verify: David checks Apple's and Google's definitions at app record creation. Status: **pending human verification**
- `android.autoIncrement` raises the version code on EAS. How to verify: David's first two Android builds, after the application id lands. Status: **pending human verification**

## Rework 2

The review (`.rpi-tracking/reviews/2026-12-28/wp10-runbook-release-config-review.md`) records its rounds as Re-review 2. This round's work list is that review's open findings plus the task's items.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M2 (RT13), major: the privacy label says fitness data is not collected | `docs/STORE-METADATA.md`, `docs/DECISIONS.md` | Sessions are declared Fitness (Apple) and Fitness info (Play). Both rows are VERIFY (David), with a VERIFY table row. The "Not collected" claim was removed |
| Earlier pass's major: the Android versionCode increment under remote versioning | `apps/mobile/eas.json`, `apps/mobile/eas-submit.test.ts`, `docs/RELEASE-ANDROID.md`, `docs/RUNBOOK.md`, `docs/RELEASE-IOS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` | Added `build.production.android.autoIncrement: true` with a jest rule (control (f)). The docs and the rollback match |
| F-m3 (RT19), minor: the no-iOS check reads only `submit.production` | `apps/mobile/eas-submit.test.ts` | The check now loops over every submit profile (control (e)) |
| Task minor: the runbook overview names the application id follow-up | `docs/RUNBOOK.md` | Round 1 (RT6) had qualified the overview. This round makes it name only the application id |
| Task minor: the VERIFY table wording slip | none | Fixed in round 1 (RT4). `docs/STORE-METADATA.md` still reads "step 11 and the Configuration section". Kept |

No path that was dirty at the start was restored, reverted or deleted. Round 1's staged files were edited only where the steps above say.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `docs/STORE-METADATA.md`, Apple table: the sessions row is split out as "Health and fitness: fitness" |
| Step 1.2 | `[x]` | `docs/STORE-METADATA.md`, "Not collected" line |
| Step 1.3 | `[x]` | `docs/STORE-METADATA.md`, Play table: new fitness info row |
| Step 1.4 | `[x]` | `docs/STORE-METADATA.md`, VERIFY table row |
| Step 2.1 | `[x]` | `apps/mobile/eas.json` |
| Step 2.2 | `[x]` | `apps/mobile/eas-submit.test.ts`, 6 tests |
| Step 2.3 | `[x]` | `docs/RELEASE-ANDROID.md`, including the "already holds" test bullet (see Additional) |
| Step 2.4 | `[x]` | `docs/RUNBOOK.md`, lines 5 and 32 |
| Step 2.5 | `[x]` | `docs/RELEASE-IOS.md`, line 10 |
| Step 2.6 | `[x]` | `apps/mobile/AGENTS.md`, line 34 |
| Step 3.1 | `[x]` | `docs/DECISIONS.md`, W10 decisions 1 and 2 |
| Step 3.2 | `[x]` | `docs/DECISIONS.md`, W10 decision 7 |
| Step 4.1 | `[x]` | Negative control (e): fails naming `preview`; restored |
| Step 4.2 | `[x]` | Negative control (f): fails, Received undefined; restored |
| Step 4.3 | `[x]` | `check.mjs` exit 0 on its second run; secret scan 0 findings; 133 of 133 |
| Step 4.4 | `[x]` | Nothing to fix: lint and typecheck were green |
| Step 4.5 | `[x]` | Nothing beyond minor. The first run's unrelated PactBand timeout is recorded above |

## Additional or Deviating Changes

- The characterisation run came after the `eas.json` edit, not before any edit.
  - Reason: `npm ci` was still installing when the doc and config edits were made. Round 1's test file was kept until the run, and its rules read only `submit`, so the 5-of-5 result characterises the round 1 rules that are unchanged.
  - Trace: plan §Testing.
- `docs/RELEASE-ANDROID.md`'s "already holds" bullet now names the widened test rules (an iOS key in any submit profile; the production profile losing the Android increment).
  - Reason: the bullet described the test's rules, and leaving it unchanged would contradict the test. This is a one-sentence doc match.
  - Trace: Step 2.3, plan §Derived Objectives (no doc contradicts the config).
- The new header comment in `eas-submit.test.ts` was rewrapped to the file's line width.
  - Reason: formatting only.
  - Trace: Step 2.2.

## Blockers

None. Every plan step is `[x]`; nothing stopped progress. David's open answers (the sessions classification on both stores, EAS's remote version code behaviour on the first two Android builds) are VERIFY items for the gate, not blockers.

## Release Summary

Changed files: 8 (`docs/STORE-METADATA.md`, `docs/RELEASE-ANDROID.md`, `docs/RUNBOOK.md`, `docs/RELEASE-IOS.md`, `docs/DECISIONS.md`, `apps/mobile/AGENTS.md`, `apps/mobile/eas.json`, `apps/mobile/eas-submit.test.ts`), plus this log. They are staged with round 1, and nothing is committed. Nothing was built, submitted or deployed, and no EAS, store, az or gh call and no git remote was used. `android.autoIncrement` stays inert until the follow-up slice adds the Android application id. David's open answers are the sessions classification on both stores (VERIFY table) and EAS's remote version code behaviour on the first two Android builds.
