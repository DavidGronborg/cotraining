<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: research:wp10-runbook-release-config -->
# Research: wp10-runbook-release-config (store metadata, Play internal track, operations runbook)

**Commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14
**Branch:** run/wp10-runbook-release-config
**Repo:** cotraining (worktree C:/dev/af-wt/wp10-runbook-release-config of C:/dev/cotraining)
**Date:** 2026-12-28

W10 slice, pulled forward from W17/W18 by cotraining-D9 (platform `delivery/cotraining/decisions/2026-12-28-1.md`). It writes docs and config only: store listing text (da, en), privacy-label and data-safety answers, the Android submit profile for the Play internal track, and the operations runbook for the hosted stack. WAVE-PLAN change 6 (`build/WAVE-PLAN.md:24`) already moved the iOS EAS profiles into `wp0-mobile-shell`; this slice keeps "the store metadata and the runbook". The repo has no CLAUDE.md gap: its commands come from `CLAUDE.md` (`node scripts/check.mjs`).

## Scope and Success Criteria

- Scope in: new `docs/STORE-METADATA.md` (listings, privacy label, data safety, VERIFY marks), `submit.production.android` in `apps/mobile/eas.json`, new `docs/RUNBOOK.md` (release, rollback, incident, on-call), a Play section in `docs/RELEASE-IOS.md`'s sibling (see Selected Approach), a test that pins the new config, a `docs/DECISIONS.md` entry, AGENTS.md/CLAUDE.md doc-table rows.
- Scope out: `services/`, `scripts/spikes/`, feature code, `app.config.ts` behaviour, any deploy, `az`, `gh`, `eas` or store call, any remote, `/admin/metrics` and crash reporting (`wp10-admin-metrics-crash`, W17), legal review (AC-9.4).
- Assumptions:
  - The Play application id is not decided. `app.config.ts` has no `android` block (grep `android` in `apps/mobile/app.config.ts`: no match). I assume the slice documents it as a David decision and does not edit `app.config.ts`.
  - Store text describes the app as built (manual loop, no camera, D6), with the camera loop marked as a later release; counsel's drafts are not final (`docs/legal/README.md:3`).
  - Danish is the primary language (RELEASE-IOS step 3), English secondary.
- Success criteria:
  - The planner can write every file without re-investigating the data inventory, the EAS Android schema or the hosted topology.
  - Each fact the record does not settle is a named VERIFY item for David.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp10-runbook-release-config --repo <worktree> --term RUNBOOK --term serviceAccountKeyPath --term "store metadata"` exited 1 with hits. Dispositioned: `f958906 wp0-mobile-shell` (pickaxe "store metadata"; related: shipped the iOS EAS profiles and `docs/RELEASE-IOS.md`, not this slice); `7b7266a wp4-spike-s2-hosted` and its `.rpi-tracking` files (unrelated: a spike runbook `docs/spikes/S-2.md`, not an operations runbook); `.rpi-tracking` hits for "store metadata" are wp0-mobile-shell's own artefacts (related). No same-change hit in branches, worktrees or STATUS. A hand `git grep` of `docs`, `apps/mobile/eas.json`, `scripts` for `runbook|serviceAccount|data safety|privacy label` found only the S-2 runbook and the RELEASE-IOS line 5 deferral to W18.
- Task kind: new - STAGE-INPUT taskKind (`task` says new); nothing like store metadata, an Android submit profile or an operations runbook exists.
- Premise: N/A - new work; there is no behaviour to confirm. The one stated fact it leans on, that `eas.json` has `submit.production: {}` and the iOS profiles are in place, is confirmed at `apps/mobile/eas.json:39-41`.

## Research Questions

1. What is the exact `eas.json` shape for an Android internal-track submit that holds no credential? Answered below (E1).
2. What does `app.config.test.ts` pin about `eas.json` that the edit must keep? Answered (E2).
3. Which hosted facts can the runbook state, and which need VERIFY? Answered (E3).
4. What does the design's data inventory say the privacy label and data safety forms must declare, for the app as built and as planned? Answered (E4).
5. What is the copy voice for the listings? Answered (E5).
6. Where do the new docs hook into the check chain? Answered (E6).
7. What does Play need that the repo lacks? Answered (E7): an Android application id.

## Selected Approach

Three docs/config artefacts, one new test, no feature code.

1. **`apps/mobile/eas.json`**: add `submit.production.android = { "track": "internal", "releaseStatus": "draft" }`. No `serviceAccountKeyPath`, so Expo Submit uses the key assigned to the app on expo.dev (E1). Leave `submit.production.ios` as is (`{}`) and every build profile untouched.
2. **`docs/STORE-METADATA.md`** (new): App Store and Play listings in da and en (name, subtitle or short description, long description, keywords, what's-new, reviewer notes), App Store privacy-label answers, Play data-safety answers, content rating notes, and a VERIFY table. Every unsettled fact is marked `VERIFY (David)`.
3. **`docs/RUNBOOK.md`** (new): release (iOS pointer to RELEASE-IOS.md, Play internal steps, API deploy pointer to DEPLOY.md), rollback, incident, on-call basics. Docs only, built from `docs/DEPLOY.md` and `infra/main.bicep`. The Play hand steps go in a new section `## Play internal track` in `docs/RELEASE-IOS.md`? Rejected: that file is named iOS. Put them in `docs/RELEASE-ANDROID.md` (new, short), linked from the runbook and from RELEASE-IOS's scope line.
4. **Test**: `apps/mobile/eas-submit.test.ts` (new), reading `eas.json` and asserting: android submit track is `internal`; no `serviceAccountKeyPath`, no `.json` key path, no `ascAppId`/`appleId`/`appleTeamId` anywhere in `submit`; no `eas.json` string matches a key-file pattern; and `EXPO_PUBLIC_DEV_SIGNIN` stays unset outside `development` (already pinned at `app.config.test.ts:176-182`; the new test does not duplicate it, it only calls the existing rule out in a comment). Negative control for the changes log: remove `track`, or add `serviceAccountKeyPath`, and the test fails.
5. **Doc rows**: `docs/DECISIONS.md` "W10 decisions" entry; `CLAUDE.md` and `AGENTS.md` docs table rows for the new files.

**Rationale:** the `eas.json` Android options are small and documented (E1), and leaving out the key path is both the credential rule and Expo's documented default. The test mirrors the guard style already used for the dev sign-in flag (E2). A separate Android release doc avoids growing an iOS-named file and keeps `RELEASE-IOS.md`'s step numbering that tests and DECISIONS cite.

**Pattern reference:** `app.config.test.ts:169-182` (reads `./eas.json` with `require` and asserts a rule); `docs/DEPLOY.md` (hand-steps in order, "Every step is David's"); `docs/RELEASE-IOS.md:109-111` ("What never goes into the repository").

**Implementation impact (preview, not a plan):**

- `apps/mobile/eas.json` (submit block only)
- `apps/mobile/eas-submit.test.ts` (new; the jest config matches `*.test.ts` beside `app.config.test.ts`, see E6)
- `docs/STORE-METADATA.md`, `docs/RUNBOOK.md`, `docs/RELEASE-ANDROID.md` (new)
- `docs/RELEASE-IOS.md` line 5 (replace "are W18" with a link), `docs/DECISIONS.md`, `CLAUDE.md`/`AGENTS.md` tables
- Not touched: `app.config.ts`, `services/`, `scripts/spikes/`, `infra/`

## Evidence

### Codebase

- `apps/mobile/eas.json:6-37` - three build profiles; each sets `COTRAINING_IOS_BUNDLE_ID`, `COTRAINING_EAS_PROJECT_ID` and `COTRAINING_BUILD_PROFILE`; preview and production set `EXPO_PUBLIC_API_BASE_URL` to the hosted address; only `development` sets `EXPO_PUBLIC_DEV_SIGNIN` (`off`, line 14). `production` has `distribution: store` and `ios.autoIncrement`.
- `apps/mobile/eas.json:39-41` - `"submit": { "production": {} }`, empty on purpose (`docs/RELEASE-IOS.md:59`).
- `apps/mobile/app.config.test.ts:169-182` - the two eas.json guards: development sets `off`; no other profile sets the variable at all.
- `apps/mobile/app.config.test.ts:134-154` - D6: no camera, microphone, photo or push declaration in the shell. This fixes what the store forms can truthfully say about the current build.
- `apps/mobile/app.config.ts:127-130` - name `CoTraining`, slug `cotraining`, version `0.1.0`. No `android` block anywhere in the file.
- `docs/DECISIONS.md:219` - the web association step reads `COTRAINING_ANDROID_PACKAGE` and `COTRAINING_ANDROID_CERT_SHA256` (placeholder `invalid.cotraining.placeholder` when unset), so the Android package name already has a variable, but only the web side reads it.
- `docs/RELEASE-IOS.md:5` - "Store metadata, screenshots and privacy labels are W18"; `:59` the submit profile is empty so no id is committed; `:81` EXPO_PUBLIC_DEV_SIGNIN must stay out of eas.json; `:85` the test sign-in must be off before any release beyond internal testing; `:109-111` the never-in-repo list (extend it with the Play service account key).
- `docs/DEPLOY.md:3` - hosted environment is `infra/main.bicep` + `main.dev.bicepparam`, deployed into `rg-cotraining` by `.github/workflows/deploy.yml`, manual only; `:9-19` the hand steps; `:19` the resource list; `:31-34` what-if, deploy, migrate; `:33` the check (`GET /v1/me` 401 without a token); `:51-57` how to switch the dev sign-in off; `:61-66` landmines (Key Vault purge protection, public Postgres endpoint, first deploy may fail once).
- `.github/workflows/deploy.yml:22-34` - `workflow_dispatch` with modes `what-if`, `deploy`, `migrate` and an image tag input; `:106` the migrate step starts `caj-cotraining-migrate` and waits.
- `infra/main.bicep:44` `apiMinReplicas` default 0 (scale to zero, so a cold start after idle); `:606` app `ca-cotraining-api`, `:636-637` min from the parameter, max 2; `:662` `caj-cotraining-migrate`; `:725-736` `caj-cotraining-tick` on `*/5 * * * *`; `:763` `caj-cotraining-moment`; `:819` `caj-cotraining-media`.
- `infra/main.bicep:141-144` Log Analytics retention 30 days; `:286-288` PostgreSQL backup retention 7 days, geo-redundant backup disabled; `:335-348` Key Vault soft delete 7 days with purge protection.
- `scripts/check.mjs:1-12` - the one verification entry; mobile lint, typecheck and test steps run the workspace bins, so a new `apps/mobile/*.test.ts` joins the chain without editing `check.mjs`.
- `docs/legal/README.md:3` - all legal drafts are unreviewed and unpublished; the store privacy text must not claim otherwise.

### E1 External

- WebFetch `https://docs.expo.dev/eas/json.md` (verified 2026-12-28): Android submit options `serviceAccountKeyPath` (path to a Google service account key JSON; environment variables supported; when omitted Expo Submit uses the key assigned to the app on Expo servers), `track` (`production`, `beta`, `alpha`, `internal`), `releaseStatus` (`completed`, `draft`, `halted`, `inProgress`), `changesNotSentForReview` (boolean, default false), `applicationId` (usually autodetected). The `submit/eas-json` page's own example is `"android": { "track": "internal" }` (verified 2026-12-28).
- Not verified (no fetch run): Play's rule that the first upload of an app must be made by hand in the Play Console before the API accepts one. Marked VERIFY in the runbook.

### E2 Conventions Observed

- Config guards are jest tests that `require('./eas.json')` and assert on it (`app.config.test.ts:170`, `:177`).
- Synthetic ids in tests only (`app.config.test.ts:3-6`); the new test must not name a real key file or id.
- Docs name David as the actor for every credentialed step and list what never enters the repo (`RELEASE-IOS.md:3`, `:109`; `DEPLOY.md:3`).

### E3 Hosted stack facts the runbook can state (all from the cited files)

- Release surfaces: API image `ghcr.io/<owner>/cotraining-api:<12-char sha>` built by the image workflow, deployed by `deploy` (what-if, then deploy), migrations by `deploy` mode `migrate` (`DEPLOY.md:17-19,31-32`).
- Rollback options that exist today: redeploy the previous image tag (mode `deploy` with the old tag, `deploy.yml:34`); migrations are expand-contract and reversible or with a written recovery path (platform CLAUDE.md rule 6), and no downgrade job exists in `infra/main.bicep` (only `caj-cotraining-migrate`, upgrade to head, `DEPLOY.md:32`): a data rollback is a PostgreSQL point-in-time restore inside the 7-day window (`main.bicep:287`), which is a VERIFY item (restore steps not exercised; RETENTION.md:34 requires re-applying deletions made since a restore, quoted below). App rollback: a TestFlight build is replaced by a new build, since `autoIncrement` only goes up (`eas.json:28-30`); Play internal can promote an earlier release (VERIFY).
- Incident basics: logs are in `log-cotraining` (30 days); the dashboard for execution logs is Container Apps job Execution history (`DEPLOY.md:32,33`); the API check is `GET /health` (`scripts/check.mjs:API_HEALTH`, `RELEASE-IOS.md:67`) and `GET /v1/me` answering 401.
- Cold start: `apiMinReplicas` 0 means the first request after idle is slow; the S-2 spike (`docs/spikes/S-2.md`) measures it and was not run (DECISIONS.md:699-701), so no number is stated: VERIFY.
- Cost guard: budget alert 200 DKK a month (`DEPLOY.md:11`); decommission date `2027-03-26` (`DEPLOY.md:18`).
- Not in the record, so VERIFY: any on-call roster (David is the only user and decider, platform CLAUDE.md), alerting rules (`infra/main.bicep` grep for `alert` found no metric alert, only the portal budget alert in DEPLOY), a status page, and a crash reporting provider (Q-P8 open; `wp10-admin-metrics-crash` W17).

### E4 Data inventory for privacy label and data safety (platform `DATA-MAP.md`, `SUB-PROCESSORS.md`, `RETENTION.md`)

Declared-collection candidates (DATA-MAP section 1): email, display name, avatar; auth identity (Apple, Google subject); timezone, locale; age confirmation; device row with push token, os and app version; pact, plan, sessions (when and how long a person trains); snap moments; snap images front and back, chat messages and chat snaps; reports and blocks; reliability, XP and streak; domain events; notification outbox; product analytics (pseudonymised id, PostHog EU, basis OPEN Q-P8); crash reports (provider not chosen, OPEN); logs with IP addresses (30 days); invite codes.

What the current build actually does under D6: no camera, microphone, photo or push capability (`app.config.test.ts:134-154`); no analytics or crash SDK is installed (no provider chosen, SUB-PROCESSORS.md "Crash reporting provider: Not chosen"; Analytics port is W16). So the listing for the build that ships now collects account data (email or Apple/Google identity, name), pact and session records, and chat is not built yet. Store answers must describe the build submitted, and the planned set (camera, snaps, push, analytics) is a column to be re-answered at each submission. Both columns go in the doc.

Facts the record does not settle (each becomes `VERIFY (David)`): the data controller name and contact address on the listing; the privacy policy URL (drafts are unpublished, `docs/legal/README.md:3`); the support URL and email; age rating answers (16+ is the brief's rule, minors Q-P5 open); whether "Data linked to you" or "used to track you" applies to analytics (Q-P8 basis OPEN); the crash provider and its data; whether Sign in with Apple obliges account deletion in-app (store UGC and deletion checklist ticks belong to AC-9.4); the export compliance answer (`RELEASE-IOS.md:51` already marks the encryption declaration as David's); the Play target audience and content questionnaire; Play data safety "encrypted in transit" (HTTPS only, `app.config.test.ts:96-112`, confirmed for production by the https rule) and "deletion request" mechanism (`DELETE /me` is AC-9.2, built by `wp9-erasure-export-retention`, same wave, not yet landed).
- `RETENTION.md:34` (quoted for the runbook): "A backup is never restored into use without re-applying deletions made since (a restore runbook step, WP10)." The runbook must carry that step.

### E5 Copy voice

- `define/BACKLOG.md:132` (platform): "the tone is direct, warm, a little cheeky, never shaming."
- `apps/mobile/lib/i18n/da.ts` is the native Danish source (streak states `Båndet holder`, `I fare`, `Reddet`, `Ingens skyld`; `da.ts:25-31`). The listing reuses the product's own words ("båndet", "uge", "aftale") and the audit's note that the catalogue is native and plain (platform `design-rounds/2026-12-28-mobile-redesign/AUDIT.md:97`).
- Forbidden word in user copy: "capture" (DECISIONS.md:266, UX-SPEC 11): the store text says "snap".
- Store length limits (App Store name 30, subtitle 30, keywords 100; Play title 30, short 80, full 4000) are from knowledge, not verified today: the plan should state them as VERIFY and the test may enforce them only if David confirms.

### E6 Check chain

- `scripts/check.mjs` mobile steps run jest for the workspace; a root `apps/mobile/*.test.ts` is found by the existing jest config (`app.config.test.ts` sits in the same place, `ls apps/mobile` at the recorded commit). The plan should confirm `jest.config.js` testMatch before the test is written.
- Docs rule: `CLAUDE.md` Structure table row for `docs/` lists named files; the new files go there (platform non-negotiable 7: docs ship with the code).

### E7 Gap: Play needs an application id

`apps/mobile/app.config.ts` declares `ios.bundleIdentifier` only. A Play build needs `android.package`. Adding it means editing `app.config.ts` and its tested strict-mode rules (`COTRAINING_ANDROID_PACKAGE` would join the build env in every `eas.json` profile). That is a config change but also a code change to the tested config module, and the id is permanent once uploaded, like O1. The task says "docs and config only; no feature code". I treat the `app.config.ts` edit as out of this slice and list it as an Open Decision; the slice documents it as a prerequisite in `RELEASE-ANDROID.md` and still ships the submit profile. An Android build in this state would fail in EAS's config step, which is consistent with `RELEASE-IOS.md` (strict config refuses a missing id).

## Alternatives Evaluated

### Alternative A: Put `serviceAccountKeyPath` in eas.json as an env-var reference

- Summary: `"serviceAccountKeyPath": "$GOOGLE_PLAY_KEY_PATH"`-style (the docs say environment variables are supported).
- Pros: explicit; works in a local shell.
- Cons: invites a local key file; the secret scan and the never-in-repo rule then depend on where the file sits; names a location in the repo.
- Rejected because: E1 says omitting it uses the key assigned to the app on Expo's servers, which needs no path and nothing to scan; `RELEASE-IOS.md:59` already does the same for Apple. The task says "name where David's service account key lives, never commit it": the doc names expo.dev (the app's Android credentials) and Google Cloud/Play Console API access as the places.

### Alternative B: Extend `docs/RELEASE-IOS.md` with the Android steps

- Summary: one release doc.
- Pros: fewer files.
- Cons: the file is named for iOS and numbered steps are cited by the config's error text (`docs/RELEASE-IOS.md` named in `app.config.test.ts:54`) and DECISIONS; renumbering risks drift.
- Rejected because: a sibling `RELEASE-ANDROID.md` leaves the cited doc stable.

### Alternative C: Add `android.package` to `app.config.ts` now

- Summary: make Android builds possible in this slice.
- Pros: closes AC-10.1's Android half end to end.
- Cons: edits the tested config module, creates a permanent id nobody has chosen, spans `eas.json` env in all profiles (E7).
- Rejected because: out of the "docs and config only" bound and needs David's id choice first; recorded as an Open Decision.

### Alternative D: Write store text for the full planned app (camera, snaps, push)

- Summary: one listing for the finished product.
- Pros: reusable at W18.
- Cons: store forms must describe what the submitted build does; the shell has no such capabilities (`app.config.test.ts:134-154`); a claim of camera capture to a reviewer for a build without it is wrong.
- Rejected because: two columns (as built now, planned) cover both without misleading either.

## Open Decisions for the User

- Android application id (`android.package`) - recommend reusing the iOS id's shape, `dk.dsgit.cotraining` (the iOS id at `eas.json:11`), then a follow-up slice adds `COTRAINING_ANDROID_PACKAGE` to `app.config.ts` and every profile. It is permanent in Play. Until chosen, no Android build can run.
- Service account key location - recommend: create the Google Cloud service account, grant it in Play Console, and upload the JSON key to expo.dev under the app's Android credentials (never the repo, never CI variables unless a CI submit is added). VERIFY: this is from Expo's documented default (E1), the console steps are from knowledge.
- `releaseStatus` - recommend `draft` for the internal track so each upload needs a manual release in Play Console; alternative `completed` once David trusts the path.
- Store facts the record does not settle (each marked VERIFY in the doc): controller and support contact, privacy policy URL, age rating answers, analytics and crash declarations, character limits, export compliance, whether the shell version should be listed at all before the camera loop exists. Recommend: ship the text with the VERIFY table and decide at submission.
- On-call: David alone. Recommend the runbook says so plainly and lists the three signals he would watch (health check, the tick job's execution history, budget alert), and records that no alerting rule exists yet.

## Potential Next Research

- Play Console first-upload and internal-track tester list steps - Reason: not verified here (E1). Reference: Google Play Console help, to be fetched at W18.
- PostgreSQL point-in-time restore drill against `psql-cotraining` - Reason: rollback of data is only a documented option, never run. Reference: `infra/main.bicep:286-288`, `RETENTION.md:34`.
- Alerting rules (metric alerts on API 5xx and tick failures) - Reason: none exist (E3). Reference: `infra/main.bicep`, a later infra slice.
- Crash provider choice - Reason: the data safety form depends on it. Reference: `SUB-PROCESSORS.md`, Q-P8, `wp10-admin-metrics-crash`.
