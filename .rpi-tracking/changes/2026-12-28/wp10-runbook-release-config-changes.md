<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: implement:wp10-runbook-release-config -->
# Changes: wp10-runbook-release-config (store metadata, Play internal track, operations runbook)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp10-runbook-release-config-plan.md`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended `/wf-wave` stage; STAGE-INPUT autonomy `pause` governs the workflow's gates, not in-phase pauses)

Worktree `C:/dev/af-wt/wp10-runbook-release-config` of `C:/dev/cotraining`, branch `run/wp10-runbook-release-config`, base `313dd99`. Commands from the worktree's `CLAUDE.md`. No Agent tool was available or needed; every step ran in this context.

## Summary

Added the Play internal-track submit profile to `apps/mobile/eas.json` (`track: internal`, `releaseStatus: draft`, no key path) with a jest guard (`apps/mobile/eas-submit.test.ts`) that fails on another track or status, a credential or store-id key, a key-file name anywhere in `eas.json`, or an iOS submit profile. Wrote the store listing text in Danish and English with App Store privacy-label and Play data-safety answers in two columns (this build, planned) and a VERIFY (David) table (`docs/STORE-METADATA.md`), the Android hand steps naming where the service account key lives (`docs/RELEASE-ANDROID.md`), and the operations runbook for the hosted stack (`docs/RUNBOOK.md`: release, rollback, incident, on-call). The doc rows (`CLAUDE.md`, `apps/mobile/AGENTS.md`, `docs/RELEASE-IOS.md`) and a W10 decisions entry ship with them. Docs and config only; no feature code, no deploy, `az`, `gh`, `eas` or store call.

Rework round 2 (review `.rpi-tracking/reviews/2026-12-28/wp10-runbook-release-config-review.md`) fixed F-M1, F-m1 and F-m2 in docs only. `docs/RELEASE-ANDROID.md`, `docs/DECISIONS.md` (W10 decision 2) and `docs/RUNBOOK.md` now say that the production profile raises only the iOS build number. With `appVersionSource: remote`, Play would refuse a second Android upload until the follow-up slice adds the Android `autoIncrement` beside the application id. The runbook's stack overview no longer presents the Android path as working. `eas.json` is unchanged in this round, as the plan scopes it.

## Changes

### Added

- `apps/mobile/eas-submit.test.ts` — jest guard on the submit profiles (five tests; key names and suffixes only, no real id or path)
- `docs/RELEASE-ANDROID.md` — Play internal track hand steps: the application-id prerequisite, ten steps, where the service account key lives, the test sign-in, what never enters the repository
- `docs/STORE-METADATA.md` — App Store and Play listings (da, en), privacy label, data safety, content rating and audience, VERIFY (David) table
- `docs/RUNBOOK.md` — release, rollback (including the mandatory re-applied deletions after a restore), incident, on-call basics, open items
- `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-changes.md` — this log

### Modified

- `apps/mobile/eas.json` — `submit.production` gains `android: { track: internal, releaseStatus: draft }`; `cli` and every build profile unchanged
- `docs/RELEASE-IOS.md` — the scope line (line 5) links the three new docs; step 7's sentence says `submit.production` holds only the Android track and is guarded. No step renumbered
- `docs/DECISIONS.md` — new `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)`, six decisions, before `## David's decisions`
- `CLAUDE.md` — the `docs/` row of the Structure table names the five release, deploy, runbook and store docs
- `apps/mobile/AGENTS.md` — the `app.config.ts`, `eas.json` layout row names the submit profile and its guard; the eas-commands rule names `docs/RELEASE-ANDROID.md`
- Rework 2: `docs/RELEASE-ANDROID.md` (prerequisites section now names the application id and the version code increment; line 12 and step 7 match), `docs/DECISIONS.md` (W10 decision 2 names the increment), `docs/RUNBOOK.md` (stack overview qualifies Android; Android rollback names the version code), `docs/STORE-METADATA.md` (VERIFY table wording)

### Removed

- none

## Validation

### Phase 1: Android submit profile and its guard

- `node -e "const e=require('./apps/mobile/eas.json');console.log(JSON.stringify(e.submit))"` — pass: `{"production":{"android":{"track":"internal","releaseStatus":"draft"}}}`
- `git diff apps/mobile/eas.json` — pass: only the `submit` block changed (6 insertions, 1 deletion)
- `npm test -w @cotraining/mobile -- eas-submit app.config` — pass: 2 suites, 132 tests

### Negative controls

`apps/mobile/eas.json` (Step 1.1) was staged first, so `git checkout -- apps/mobile/eas.json` restored the staged version. Each mutation was made with `node -e` on the parsed JSON, its `git diff --stat` was confirmed non-empty before the run, and `npm test -w @cotraining/mobile -- eas-submit` was run:

| Control | Mutation (diff stat) | Result | Failing test |
| --- | --- | --- | --- |
| (a) | `delete submit.production.android.track` (1 deletion) | 1 failed, 4 passed | submits Android to the Play internal track |
| (b) | `submit.production.android.serviceAccountKeyPath = './play-key.json'` (2 insertions, 1 deletion) | 2 failed, 3 passed | names no credential, key path or store id anywhere under submit; names no key file anywhere in eas.json |
| (c) | `submit.production.ios = {}` (2 insertions, 1 deletion) | 1 failed, 4 passed | has no iOS submit profile: the Apple answers stay interactive |
| (d) (added) | `submit.production.android.releaseStatus = 'completed'` (1 insertion, 1 deletion) | 1 failed, 4 passed | lands each Android upload as a draft, released by hand in the Play Console |

After each: `git checkout -- apps/mobile/eas.json`; `git diff --quiet apps/mobile/eas.json` was clean against the index and the staged diff was Step 1.1's; the rerun was green (5 passed).

### Phase 2: Release and store docs

- `node scripts/secret-scan.mjs` (slice staged) — pass: 956 files, 0 findings
- `git grep -n -i "capture" -- docs/STORE-METADATA.md docs/RUNBOOK.md docs/RELEASE-ANDROID.md` — pass: no match
- Character counts of every limited field (scratch `node` count, not committed): App Store name 10/30, subtitle da 25/30, en 30/30, promotional da 139/170, en 150/170, keywords da 85/100, en 94/100; Play title 10/30, short da 65/80, en 68/80. Descriptions far under 4000. The limits themselves are VERIFY (David)

### Phase 3: Doc rows and decisions

- `git diff --stat docs/RELEASE-IOS.md` — pass: 2 lines changed (lines 5 and 59), no step number touched
- `git grep -n "W10 decisions (slice wp10-runbook-release-config" docs/DECISIONS.md` — pass: one match
- `git grep -n "RUNBOOK.md" CLAUDE.md` — pass
- `git diff --stat apps/mobile/AGENTS.md` — pass: 2 lines changed

### Phase 4: Project-wide validation

- Install: `npm ci` — pass (1430 packages); `uv sync --project services/api` — pass
- `node scripts/check.mjs` (slice staged) — pass on the second run: `check: all 18 steps ok (--fast)`, mobile `Tests: 1365 passed, 1365 total`. The first run failed one test outside this slice: `components/PactBand.test.tsx` › StreakChip › draws {"state":"building","weeks":3} timed out at jest's 5000 ms (cold first jest run after `npm ci`, while pytest took 191 s). `npm test -w @cotraining/mobile -- PactBand` alone passed 42/42, and the full rerun passed every step. Recorded as a load flake, not fixed (the file is outside the slice); a second case would earn a fix slice
- `git diff --cached --name-only -- services scripts/spikes infra apps/mobile/app.config.ts` — pass: nothing listed

### Rework 2: validation

- `git diff --cached --stat -- apps/mobile/eas.json` — unchanged since round 1 (6 insertions, 1 deletion: the submit block only)
- `git grep -n -i prerequisite -- docs CLAUDE.md apps/mobile/AGENTS.md` — every reference names the renamed "Prerequisites" section
- `node scripts/check.mjs` (slice staged) — first three runs FAIL on the `pytest` step only, every failure and error under `services/api/tests/db/` (`setting the password of role ct_owner failed (SQLSTATE XX000)`, `IntegrityError` on `ALTER ROLE ct_owner`). The cause is a shared compose postgres on 127.0.0.1:4711 (`cotraining-postgres-1`, up 3 hours, not started by this run) that other runs were testing against at the same time: roles are cluster-wide. This slice changes no Python and nothing under `services/`. No non-DB test failed. The counts differed on every run (3/11, 22/48, 25/101 failed/errors), which points to contention rather than a code fault. The fourth run, `node scripts/check.mjs --keep-going`, exited 0: `check: all 18 steps ok (--fast)`, pytest 1863 passed, mobile 1365 passed (86 suites, including `eas-submit.test.ts`). The plain command's verdict on this tree is the same as `--keep-going`'s when no step fails.

### Manual verification (pending human)

- Listing text reads in the catalogue's voice and fits the stated limits — How to verify: read da and en per field in `docs/STORE-METADATA.md`, count characters against the stores' current limits — Status: **pending human verification**
- Privacy-label and data-safety answers match DATA-MAP and the D6 build — How to verify: compare each row with platform `delivery/cotraining/DATA-MAP.md` section 1 and the D6 guard in `apps/mobile/app.config.test.ts` — Status: **pending human verification**
- Every fact the record does not settle is in the VERIFY table — How to verify: compare with research E4 "Facts the record does not settle" and the plan's Open Decisions — Status: **pending human verification**
- Runbook facts match `docs/DEPLOY.md`, `deploy.yml` and `infra/main.bicep` — How to verify: open each cited section — Status: **pending human verification**

## Rework 2

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 | `docs/RELEASE-ANDROID.md`, `docs/DECISIONS.md`, `docs/RUNBOOK.md` | Prerequisites now name the Android version code increment (`build.production.android.autoIncrement`, or `autoIncrement` on `build.production`) beside `android.package`. Line 12 no longer says "as for iOS", step 7 says a second build cannot be uploaded without it, DECISIONS W10 decision 2 says the same, and the runbook's Android rollback notes that a newer build needs a higher version code. `eas.json` build profiles unchanged (plan scope) |
| F-m1 | `docs/RUNBOOK.md` | Stack overview: Android reaches the API through the Play internal track once the follow-up slice in `docs/RELEASE-ANDROID.md` lands; until then an Android build fails |
| F-m2 | `docs/STORE-METADATA.md` | "steps 11, Configuration" now reads "step 11 and the Configuration section" |

The review's NOTE rows (RT2, RT5, RT7 to RT12) are not on the work list and were left as they are. `.rpi-tracking/findings/…jsonl` and the review log are the reviewer's; untouched.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `apps/mobile/eas.json` submit block |
| Step 1.2 | `[x]` | `apps/mobile/eas-submit.test.ts`, five tests |
| Step 1.3 | `[x]` | controls (a) to (c) as planned, plus (d); see Negative controls |
| Step 2.1 | `[x]` | `docs/RELEASE-ANDROID.md` |
| Step 2.2 | `[x]` | `docs/STORE-METADATA.md` |
| Step 2.3 | `[x]` | `docs/RUNBOOK.md` |
| Step 3.1 | `[x]` | `docs/RELEASE-IOS.md` two sentences |
| Step 3.2 | `[x]` | `docs/DECISIONS.md` W10 section |
| Step 3.3 | `[x]` | `CLAUDE.md` docs row |
| Step 3.4 | `[x]` | `apps/mobile/AGENTS.md` two lines |
| Step 4.1 | `[x]` | install, stage, `node scripts/check.mjs` |
| Step 4.2 | `[x]` | no minor issue needed a fix |
| Step 4.3 | `[x]` | nothing beyond minor |
| Rework 2 (added) | `[x]` | F-M1, F-m1, F-m2; see Rework 2 |

## Additional or Deviating Changes

- Negative control (d), `releaseStatus: completed`, added.
  - Reason: test 2 had no control in the plan; the task asks that any test added fails with its rule removed.
  - Trace: Step 1.3.
- The Danish listing uses the catalogue's "pagt" (and "partner", "makker"), not "aftale" as the plan's Step 2.2 example listed.
  - Reason: `apps/mobile/lib/i18n/da.ts` says "pagt" throughout (`pact.*`, `invite.lead`); the plan asked to reuse catalogue words, and "aftale" is not one.
  - Trace: Step 2.2.
- The listing does not mention snaps or the camera at all, rather than naming them as a later release.
  - Reason: the plan asks to describe only what the build does; a store listing that promises a future feature to a reviewer is the overclaim the plan's Alternative D rejects. Whether to list the shell before the camera loop is a row of the VERIFY table.
  - Trace: Step 2.2.
- `docs/RELEASE-IOS.md` step 7's sentence also names the guard (`apps/mobile/eas-submit.test.ts`).
  - Reason: one clause, so the reader of RELEASE-IOS knows the rule is enforced.
  - Trace: Step 3.1.
- The DECISIONS entry's decision 3 says the config's error text names `RELEASE-IOS.md` (it names the file, not step numbers) and the decisions cite its step numbers.
  - Reason: accuracy against `app.config.ts`'s error text.
  - Trace: Step 3.2.

## Blockers

None. Every plan step is `[x]`; the open items for David (the Android application id, the Play service account key's placement, the VERIFY (David) rows, the unrehearsed restore) are listed under Release Summary and are decisions at submission, not blockers to this slice.

## Release Summary

Ten files: four added (`apps/mobile/eas-submit.test.ts`, `docs/RELEASE-ANDROID.md`, `docs/STORE-METADATA.md`, `docs/RUNBOOK.md`), five modified (`apps/mobile/eas.json`, `docs/RELEASE-IOS.md`, `docs/DECISIONS.md`, `CLAUDE.md`, `apps/mobile/AGENTS.md`), plus this log. Nothing deploys and nothing runs differently: `eas.json`'s submit block is read only by `eas submit`, which only David runs.

For the operator (David):

- An Android build still fails until a follow-up slice sets `android.package` from `COTRAINING_ANDROID_PACKAGE` (recommended `dk.dsgit.cotraining`, permanent in Play). Choose the id first. The same slice must add the Android version code increment: without it Play refuses every upload after the first (`docs/RELEASE-ANDROID.md`, Prerequisites).
- Three `check.mjs` runs went red on DB tests while another run used the shared compose postgres on port 4711. Run DB tests one tree at a time.
- The Play service account key goes to Google Cloud and expo.dev (the project's Android credentials), never to the repository or a CI variable (`docs/RELEASE-ANDROID.md`).
- Every store answer and Play step marked VERIFY (David) is his to settle at submission; `docs/STORE-METADATA.md` ends with the full table.
- A data restore must re-apply every deletion made since the restore point before use (`docs/RUNBOOK.md`); the restore itself has never been rehearsed.
