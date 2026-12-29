<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: plan:wp10-runbook-release-config -->
# Implementation Plan: wp10-runbook-release-config (store metadata, Play internal track, operations runbook)

**Research:** `.rpi-tracking/research/2026-12-28/wp10-runbook-release-config-research.md`
**Date:** 2026-12-28
**Task kind:** new - STAGE-INPUT taskKind; research start gates: nothing like store metadata, an Android submit profile or an operations runbook exists
Recurrence verdict: DOWN - release configuration that carries a credential, key-file path or store id goes down because a new jest guard (`apps/mobile/eas-submit.test.ts`, run by `node scripts/check.mjs`) fails the chain on any key path or store id in `eas.json`

Repo: worktree `C:/dev/af-wt/wp10-runbook-release-config` of `C:/dev/cotraining`, branch `run/wp10-runbook-release-config`, base `313dd99`. Commands come from the worktree's `CLAUDE.md` (`node scripts/check.mjs`). Start gates (research `### Start Gates`): Already shipped NO, Task kind new, Premise N/A; none blocks. Unattended run: no Agent tool was needed; the planner verified the research's key citations in place (`apps/mobile/eas.json`, `app.config.test.ts:169-182`, `docs/RELEASE-IOS.md:5,59,109-111`, `docs/DEPLOY.md`, `scripts/secret-scan.mjs` rules, `apps/mobile/jest.config.js`).

## Overview

Add the Play internal-track submit profile to `apps/mobile/eas.json` with a jest guard against committed credentials, and write the store metadata (da, en), the Android release steps and the operations runbook as docs, with every unsettled fact marked `VERIFY (David)`.

## Objectives

### User Requirements

- "store metadata (App Store and Play listing text in da and en, from the copy catalogue's voice, privacy-label and data-safety answers drawn from the design's data inventory, each fact the record does not settle marked VERIFY for David)" — Source: STAGE-INPUT task
- "the Play internal track configuration (eas.json submit profile for Android, with no credential or key file in the repo: name where David's service account key lives, never commit it)" — Source: STAGE-INPUT task
- "the operations runbook (release, rollback, incident, on-call basics for the hosted stack as docs/DEPLOY.md describes it)" — Source: STAGE-INPUT task
- "Keep apps/mobile/eas.json rules already tested by app.config.test.ts (EXPO_PUBLIC_DEV_SIGNIN never in eas.json). Docs and config only; no feature code." — Source: STAGE-INPUT task
- "no real users; synthetic only; no secrets; no deploy, az, gh, eas or store call; no git remote. Do not edit services/ or scripts/spikes/." — Source: STAGE-INPUT task (D6 bounds)
- "node scripts/check.mjs exits 0 with the slice staged; any test you add for the config fails with its rule removed (negative control in the changes log)." — Source: STAGE-INPUT task
- AC-10.1: "Release builds install on a clean iPhone (TestFlight) and a clean Android phone (Play internal track) (E10-1; needs David's developer accounts)." — Source: platform `delivery/cotraining/SPEC.md:226`; this slice ships the repo half only (the hand steps are David's)

### Derived Objectives

- Store answers describe the build that is submitted (manual loop, no camera, mic, photo or push under D6), with the planned set as a second column — Derived from: research E4, Alternative D
- The Android key lives on expo.dev (the app's Android credentials), never in the repo: `serviceAccountKeyPath` is left out — Derived from: research E1, Alternative A
- Android steps go in a new `docs/RELEASE-ANDROID.md`, so `RELEASE-IOS.md`'s cited step numbers stay stable — Derived from: research Alternative B
- The runbook carries the restore step "re-apply deletions made since" — Derived from: research E4 (`RETENTION.md:34`)
- Docs ship with the code: `CLAUDE.md` docs row, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` W10 entry — Derived from: research Selected Approach item 5; repo `AGENTS.md:50`

## Root Cause and Fix

N/A - new work (task kind new); there is no defect.

## Context

### Files this plan touches

- `apps/mobile/eas.json` — modify (the `submit` block only)
- `apps/mobile/eas-submit.test.ts` — add (jest guard)
- `docs/STORE-METADATA.md` — add
- `docs/RELEASE-ANDROID.md` — add
- `docs/RUNBOOK.md` — add
- `docs/RELEASE-IOS.md` — modify (line 5 scope sentence; line 59 "`submit.production` ... is empty on purpose" sentence)
- `docs/DECISIONS.md` — modify (new `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)` section, inserted before `## David's decisions`, line 751)
- `CLAUDE.md` — modify (`docs/` row of the Structure table)
- `apps/mobile/AGENTS.md` — modify (layout table row `app.config.ts`, `eas.json`; rule at line 54 names `docs/RELEASE-ANDROID.md` beside `docs/RELEASE-IOS.md`)
- `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-changes.md` — add (Implement's log, with the negative controls)
- Read-only references: `apps/mobile/app.config.test.ts:169-182`, `apps/mobile/app.config.ts`, `apps/mobile/jest.config.js`, `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts`, `docs/DEPLOY.md`, `.github/workflows/deploy.yml`, `infra/main.bicep`, `scripts/check.mjs`, `scripts/secret-scan.mjs`, `docs/legal/README.md`, platform `delivery/cotraining/` (`SPEC.md`, `DATA-MAP.md`, `SUB-PROCESSORS.md`, `RETENTION.md`, `define/BACKLOG.md:132`) read-only

### Standards to follow

- Worktree `CLAUDE.md` Rules — no secrets, synthetic data only, D6 bounds, stop for David (AC-X12)
- `apps/mobile/AGENTS.md:54` — an agent never runs `eas login`, `eas init`, `eas build` or `eas submit`
- `docs/RELEASE-IOS.md` / `docs/DEPLOY.md` style — numbered hand steps, "Every step is David's", a "What never goes into the repository" list
- Copy voice: "direct, warm, a little cheeky, never shaming" (platform `define/BACKLOG.md:132`); reuse catalogue words from `lib/i18n/da.ts`; never the word "capture" in user copy (`docs/DECISIONS.md:266`)
- `scripts/secret-scan.mjs` rules — no doc or test line may match a rule (notably `generic-assignment`: a `token`/`secret`/`password`-named key followed by `:` or `=` and an 8+ character literal); write examples as prose or `<placeholder>`
- Worktree LF / Windows CRLF: the test parses JSON through `require`, so no line-ending fold is needed

### External dependencies

- EAS Submit Android options (`track`, `releaseStatus`, `serviceAccountKeyPath`) — `https://docs.expo.dev/eas/json.md`, `https://docs.expo.dev/submit/eas-json/` (research E1, verified 2026-12-28)
- jest-expo (`apps/mobile/jest.config.js`, preset `jest-expo`, default testMatch picks up `apps/mobile/*.test.ts`, as it does `app.config.test.ts`)

## Adjacent Code

- `apps/mobile/app.config.test.ts:169-182` — reads `./eas.json` and pins `EXPO_PUBLIC_DEV_SIGNIN` (`development` sets `off`, no other profile sets it). It reads `build` only; the `submit` edit does not touch it, and it does not change. The new test does not duplicate it.
- `apps/mobile/eas.json:6-37` — the three build profiles; unchanged (the Android package variable is an Open Decision, not this slice).
- `apps/mobile/app.config.ts:127-130` — no `android` block; unchanged (Alternative C rejected).
- `docs/RELEASE-IOS.md:59` — states `submit.production` is empty on purpose; must change with the edit or it becomes false.
- `docs/DECISIONS.md:219` — the web association reads `COTRAINING_ANDROID_PACKAGE`; unchanged, cited in `RELEASE-ANDROID.md` as the variable a follow-up slice wires into the app config.
- `scripts/secret-scan.mjs` — scans the tracked tree and staged diff; unchanged; the new docs and test must produce no finding.

## Simplest Version Considered

The smallest change: `submit.production.android = { "track": "internal" }` in `eas.json` and one doc with listing text. This plan adds: `releaseStatus: "draft"` (each upload needs David's release click, research Open Decisions), a jest guard (the task requires a test that fails with its rule removed, and it is the recurrence mechanism), a separate `RELEASE-ANDROID.md` (keeps RELEASE-IOS's cited numbering), and `RUNBOOK.md` (a task requirement). Nothing beyond the task's three deliverables plus the doc rows non-negotiable 7 asks for.

## Implementation Checklist

### [ ] Phase 1: Android submit profile and its guard

<!-- parallelizable: false -->

- [ ] Step 1.1: In `apps/mobile/eas.json` replace `"submit": { "production": {} }` with `"submit": { "production": { "android": { "track": "internal", "releaseStatus": "draft" } } }`. Add no `ios` key, no `serviceAccountKeyPath`, no `applicationId`; leave `cli` and every `build` profile byte-identical.
  - Why: research Selected Approach 1, E1; user requirement "no credential or key file in the repo"
  - Success: `git diff apps/mobile/eas.json` shows only the `submit` block changed; the file parses as JSON
  - Validation: `node -e "const e=require('./apps/mobile/eas.json');console.log(JSON.stringify(e.submit))"` prints `{"production":{"android":{"track":"internal","releaseStatus":"draft"}}}`
- [ ] Step 1.2: Add `apps/mobile/eas-submit.test.ts` (jest, `require('./eas.json')` cast as in `app.config.test.ts:170`), a `describe('eas.json submit profiles')` with these tests:
  1. `submit.production.android.track` is `'internal'`.
  2. `submit.production.android.releaseStatus` is `'draft'`.
  3. walking the whole `submit` tree, no key is one of `serviceAccountKeyPath`, `ascApiKeyPath`, `ascApiKeyId`, `ascApiKeyIssuerId`, `appleId`, `appleTeamId`, `ascAppId`, `companyName` (credentials and store ids live on expo.dev, `docs/RELEASE-IOS.md:59`, `docs/RELEASE-ANDROID.md`).
  4. walking the whole of `eas.json`, no string value ends in `.json`, `.p8`, `.p12`, `.pem`, `.jks` or `.keystore` (case-insensitive): no key file is named anywhere in the config.
  5. `submit.production` has no `ios` key (iOS submit answers stay interactive, RELEASE-IOS step 7).
  A top comment names the rule and points at `app.config.test.ts` for the `EXPO_PUBLIC_DEV_SIGNIN` guard. Use no real id or key path in the test; the deny-list holds key names and suffixes only.
  - Why: research Selected Approach 4, E2; user requirement "any test you add for the config fails with its rule removed"
  - Success: the five tests pass; `node scripts/secret-scan.mjs` reports nothing for the file
  - Validation: `npm test -w @cotraining/mobile -- eas-submit app.config`
- [ ] Step 1.3: Run the negative controls and record them in the changes log under `## Negative controls`: (a) delete `"track": "internal"` from `eas.json` — tests 1 fails; (b) add `"serviceAccountKeyPath": "./play-key.json"` to `submit.production.android` — tests 3 and 4 fail; (c) add `"ios": {}` to `submit.production` — test 5 fails. First stage Step 1.1 (`git -C C:/dev/af-wt/wp10-runbook-release-config add apps/mobile/eas.json`), so `git checkout -- apps/mobile/eas.json` restores Step 1.1's version from the index and not the base. Record each command and its failing test names, restore with `git checkout -- apps/mobile/eas.json`, and rerun to green.
  - Why: user requirement "negative control in the changes log"; memory note "verify the verification step" (a patch can silently no-op: confirm the diff before each run)
  - Success: each control shows a red run naming the expected test, then a green rerun; `git diff apps/mobile/eas.json` after restore equals Step 1.1's diff
  - Validation: `npm test -w @cotraining/mobile -- eas-submit` (red per control, green after restore)

### [ ] Phase 2: Release and store docs

<!-- parallelizable: true -->

- [ ] Step 2.1: Add `docs/RELEASE-ANDROID.md` — "Releasing the Android app to the Play internal track". Opening: every step is David's; an agent never signs in to Google Play, Google Cloud or Expo and never runs `eas build` or `eas submit`. Sections:
  - `## Prerequisite: the application id` — `app.config.ts` has no `android.package`; an Android build fails until a follow-up slice wires `COTRAINING_ANDROID_PACKAGE` (the variable the web association already reads, `docs/DECISIONS.md:219`) into the config and every `eas.json` profile; the id is permanent in Play; recommended `dk.dsgit.cotraining`, `VERIFY (David)`.
  - `## Hand steps, in order` — numbered: Play Console developer account; create the app (default language Danish); store listing from `docs/STORE-METADATA.md`; data safety and content rating from the same doc; Google Cloud service account with Play Console API access; its JSON key uploaded to expo.dev under the project's Android credentials (Credentials, Android, Google Service Account Key) and deleted from the local disk; `eas build -p android --profile production`; first upload made by hand in Play Console if Play requires it (`VERIFY (David)`, research E1 not verified); `eas submit -p android --profile production --latest` (lands as a draft on the internal track, `releaseStatus: draft`); release the draft and add testers (synthetic or David only under D6).
  - `## Where the service account key lives` — Google Cloud (the service account) and expo.dev (the uploaded key); never the repo, never a CI variable unless a CI submit is decided later.
  - `## The test sign-in` — `EXPO_PUBLIC_DEV_SIGNIN` is never in `eas.json` outside `development` (pinned by `app.config.test.ts`), and must be off before any release beyond internal testing (`docs/RELEASE-IOS.md:85`).
  - `## What never goes into the repository` — service account JSON key, upload keystore (`.jks`/`.keystore`) and its passwords, Play Console credentials, Expo access token.
  - Why: research Selected Approach 3, E1, E7, Alternative B; user requirement "name where David's service account key lives, never commit it"
  - Success: file exists with the five sections; every unverified Play step carries `VERIFY (David)`
  - Validation: `node scripts/secret-scan.mjs`; (manual verification) read against research E1/E7
- [ ] Step 2.2: Add `docs/STORE-METADATA.md`. Sections:
  - `## Status` — draft listing text for the manual-loop build (D6: no camera, microphone, photo or push); the camera loop is a later release; legal drafts are unreviewed and unpublished (`docs/legal/README.md:3`); every unsettled fact is `VERIFY (David)` and collected in the table at the end.
  - `## App Store listing` with `### Dansk` and `### English`: name (`CoTraining`), subtitle, promotional text, description, keywords, what's new (0.1.0), App Review notes (internal testing build; manual check-in; synthetic test account through the D8 sign-in only when David turns it on, `docs/DEPLOY.md`; no passphrase in the doc).
  - `## Google Play listing` with `### Dansk` and `### English`: title, short description, full description, release notes.
  - Text in the catalogue's voice (direct, warm, a little cheeky, never shaming; reuse `da.ts` words such as "båndet", "aftale", "uge"); never "capture"; describe only what the build does (pact, plan the week, start and end a session, partner approves or disputes, rescue, streak, recap). State the known character limits (App Store name 30, subtitle 30, keywords 100, promotional 170; Play title 30, short 80, full 4000) as `VERIFY (David)` and write every field within them.
  - `## App Store privacy label` — a table, one row per data type from DATA-MAP section 1 (contact info: email, name; identifiers: user id, Apple/Google subject; user content: pact, plan, sessions, later snaps and chat; usage data and diagnostics: later, provider not chosen), columns: "Collected in this build", "Planned", "Linked to the user", "Used for tracking", "Purpose". Tracking: No, with the analytics basis (Q-P8) `VERIFY (David)`.
  - `## Google Play data safety` — the same inventory as Play's categories (personal info, app activity, photos later, app info and performance later), shared with third parties (sub-processors per `SUB-PROCESSORS.md`, hosting in Sweden Central), encrypted in transit (yes: HTTPS only, pinned for production by `app.config.test.ts:96-112`), deletion request (`DELETE /me` is AC-9.2, `wp9-erasure-export-retention`, not yet landed: `VERIFY (David)`).
  - `## Content rating and audience` — 16+ (brief rule), minors Q-P5 open, UGC (chat and snaps planned, not in this build), questionnaire answers `VERIFY (David)`.
  - `## VERIFY (David)` — one table, one row per unsettled fact (research E4 list plus limits, export compliance per `RELEASE-IOS.md:51`, the application id, whether to list the shell before the camera loop), columns: fact, what the record says, source, decide by (submission).
  - Why: research Selected Approach 2, E4, E5, Alternative D; user requirement "store metadata … each fact the record does not settle marked VERIFY for David"
  - Success: both stores have da and en text for every field; the privacy and data-safety tables have both columns; every unsettled fact appears in the VERIFY table; no real person, email or URL that is not a `<placeholder>` or `VERIFY`
  - Validation: `node scripts/secret-scan.mjs`; `git grep -n -i "capture" -- docs/STORE-METADATA.md` prints nothing; (manual verification) character counts per field
- [ ] Step 2.3: Add `docs/RUNBOOK.md` — "Operating CoTraining (hosted demo)". Opening: every action is David's; agents never run `az`, `gh`, `eas` or a deploy; no real users under D6. Sections:
  - `## Release` — app: iOS `docs/RELEASE-IOS.md`, Android `docs/RELEASE-ANDROID.md`; API: `docs/DEPLOY.md` order (image workflow, deploy `what-if`, deploy `deploy` with the 12-character tag, deploy `migrate` when the slice adds a revision), then the checks `GET https://<apiFqdn>/health` and `GET /v1/me` without a token answering 401, and a `caj-cotraining-tick` execution with no failed step.
  - `## Rollback` — API: rerun deploy `mode: deploy` with the previous image tag (`deploy.yml:34`); schema: migrations are expand-contract, there is no downgrade job (only `caj-cotraining-migrate`, upgrade to head), so an old image runs against the newer schema; data: PostgreSQL point-in-time restore within the 7-day backup retention (`infra/main.bicep:286-288`), steps not exercised (`VERIFY (David)`), and the mandatory step: re-apply every deletion made since the restore point before the restored server goes into use (`RETENTION.md:34`); app: TestFlight is replaced by a newer build (build numbers only go up), Play internal can roll out an earlier release (`VERIFY (David)`).
  - `## Incident` — signals (health check fails, 503 on identity routes, tick executions failing, budget alert at 200 DKK, a tester report); first look (Log Analytics `log-cotraining`, 30 days; Container Apps job Execution history); known causes from `docs/DEPLOY.md` "Before you deploy, know that" (first deploy with vault references fails once; 503 until secrets and migrate; cold start after idle with `apiMinReplicas` 0, number not measured, S-2 not run); containment (scale or stop the api, turn the dev sign-in off by deploy); a suspected personal-data breach goes to David's privacy procedure (`docs/legal/` drafts, deadline `VERIFY (David)`); write the incident into `docs/DECISIONS.md` or a follow-up slice.
  - `## On-call basics` — David alone, no roster, no alerting rule (no metric alert in `infra/main.bicep`), no status page, no crash reporting yet (`wp10-admin-metrics-crash`, W17); what to watch weekly (health, tick history, budget); decommission date `2027-03-26` (`docs/DEPLOY.md` step 5) and Key Vault purge protection on teardown.
  - `## Open items` — the research's next-research list: Play first-upload steps, a PITR drill, alerting rules, crash provider.
  - Why: research Selected Approach 3, E3, E4 (`RETENTION.md:34`); user requirement "the operations runbook (release, rollback, incident, on-call basics …)"
  - Success: file has the four required sections plus open items; every fact cites `docs/DEPLOY.md`, `deploy.yml`, `infra/main.bicep` or is `VERIFY (David)`
  - Validation: `node scripts/secret-scan.mjs`; (manual verification) each citation against the cited line

### [ ] Phase 3: Doc rows and decisions

<!-- parallelizable: false -->

- [ ] Step 3.1: In `docs/RELEASE-IOS.md` line 5 replace "Store metadata, screenshots and privacy labels are W18 (WAVE-PLAN change 6)." with a sentence linking `docs/STORE-METADATA.md` (listing text, privacy label), `docs/RELEASE-ANDROID.md` and `docs/RUNBOOK.md`, screenshots still to come. At line 59 change "`submit.production` in `eas.json` is empty on purpose" to say it holds only the Android track (`internal`, `draft`) and no Apple ID, team id or app id. Change no step number.
  - Why: research Selected Approach 5 / Implementation impact; Adjacent Code (`RELEASE-IOS.md:59` would become false)
  - Success: `git diff docs/RELEASE-IOS.md` touches those two sentences only; numbered steps unchanged
  - Validation: `git diff --stat docs/RELEASE-IOS.md`
- [ ] Step 3.2: Add `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)` to `docs/DECISIONS.md`, before `## David's decisions`: (1) Android submit `track: internal`, `releaseStatus: draft`, no `serviceAccountKeyPath` (key on expo.dev), guarded by `eas-submit.test.ts`; (2) Android application id deferred to David and a follow-up slice (`COTRAINING_ANDROID_PACKAGE`), recommended `dk.dsgit.cotraining`; (3) Android steps in `RELEASE-ANDROID.md`, not in `RELEASE-IOS.md`; (4) store answers in two columns, as built and planned, re-answered at each submission; (5) on-call is David alone with no alerting rule; (6) slice pulled forward to W10 by cotraining-D9.
  - Why: research Selected Approach 5; repo `AGENTS.md:50`
  - Success: the section exists with the six numbered decisions
  - Validation: `git grep -n "W10 decisions (slice wp10-runbook-release-config" docs/DECISIONS.md`
- [ ] Step 3.3: In `CLAUDE.md` extend the `docs/` row: "the release guides (`RELEASE-IOS.md`, `RELEASE-ANDROID.md`), the deploy guide and the operations runbook (`DEPLOY.md`, `RUNBOOK.md`), the store listing and privacy answers (`STORE-METADATA.md`)"; keep the rest of the row.
  - Why: research Selected Approach 5, E6; non-negotiable 7
  - Success: the row names all five docs
  - Validation: `git grep -n "RUNBOOK.md" CLAUDE.md`
- [ ] Step 3.4: In `apps/mobile/AGENTS.md`: the layout row `app.config.ts`, `eas.json` gains "the submit profile (Android internal track, no credential; guarded by `eas-submit.test.ts`)"; line 54 adds `docs/RELEASE-ANDROID.md` beside `docs/RELEASE-IOS.md`.
  - Why: repo rule "Every package directory has its own AGENTS.md"; non-negotiable 7
  - Success: both lines changed, nothing else in the file
  - Validation: `git diff --stat apps/mobile/AGENTS.md`

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Install per `CLAUDE.md` if not already installed in this worktree (`npm ci`, `uv sync --project services/api`), stage the slice (`git -C C:/dev/af-wt/wp10-runbook-release-config add -A -- apps/mobile docs CLAUDE.md .rpi-tracking`), then run project-wide validation.
  - Commands: `node scripts/check.mjs` (secret scan over the staged diff, mobile lint, typecheck and test included)
  - Success: exit 0; record the summary lines in the changes log
- [ ] Step 4.2: Fix minor issues inline (lint, formatting, a secret-scan false positive caused by doc wording: reword it, never add an allowlist entry).
- [ ] Step 4.3: For anything beyond minor (a check step failing outside this slice's files, a missing Bicep CLI): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The Android submit profile is internal and draft — Command: `npm test -w @cotraining/mobile -- eas-submit` — Traces to: user requirement "Play internal track configuration"
- No credential, key file or store id in `eas.json`, and the guard fails when one is added — Command: negative controls (a)-(c) of Step 1.3, recorded red then green — Traces to: user requirement "no credential or key file in the repo"; "fails with its rule removed"
- The existing `EXPO_PUBLIC_DEV_SIGNIN` guards still pass — Command: `npm test -w @cotraining/mobile -- app.config` — Traces to: user requirement "Keep apps/mobile/eas.json rules already tested"
- The new docs carry no secret-shaped string — Command: `node scripts/secret-scan.mjs` — Traces to: CLAUDE.md "No secrets"
- The whole chain is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement "Verification"
- No forbidden path changed — Command: `git -C C:/dev/af-wt/wp10-runbook-release-config diff --cached --name-only -- services scripts/spikes infra apps/mobile/app.config.ts` prints nothing — Traces to: D6 bounds, research Scope out

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Listing text reads in the catalogue's voice and fits the stated limits — How to verify: read da and en per field, count characters — Traces to: research E5
- Privacy-label and data-safety answers match DATA-MAP and the D6 build — How to verify: compare each row with platform `DATA-MAP.md` section 1 and `app.config.test.ts:134-154` — Traces to: research E4
- Every fact the record does not settle is in the VERIFY table — How to verify: compare with research E4 "Facts the record does not settle" and Open Decisions — Traces to: user requirement "each fact … marked VERIFY"
- Runbook facts match `docs/DEPLOY.md`, `deploy.yml` and `infra/main.bicep` — How to verify: open each cited line — Traces to: research E3

## Testing

No behaviour exists to characterise: the slice adds config and docs; the one changed config file keeps its existing guards (`app.config.test.ts:169-182`), which run unchanged as the characterisation of the build profiles. The new suite `apps/mobile/eas-submit.test.ts` runs in the mobile jest step of `node scripts/check.mjs`. Negative controls (Step 1.3): remove `track` (test 1 red), add `serviceAccountKeyPath` with a `.json` path (tests 3 and 4 red), add `submit.production.ios` (test 5 red); each restored from the staged Step 1.1 version with `git checkout -- apps/mobile/eas.json` and rerun green, all recorded in the changes log. Docs are checked by the secret scan and by review against their citations.

Why it was not caught: N/A - new work; no defect escaped a test.

## Falsifiable Verification

- `eas.json` submits Android to the internal track as a draft. Fails when: `npm test -w @cotraining/mobile -- eas-submit` reports test 1 or 2 failing, or the Step 1.1 `node -e` print differs from `{"production":{"android":{"track":"internal","releaseStatus":"draft"}}}`.
- The guard rejects a committed key path. Fails when: negative control (b) leaves `npm test -w @cotraining/mobile -- eas-submit` green.
- The guard rejects a removed track. Fails when: negative control (a) leaves the suite green.
- The build profiles and the dev sign-in rule are unchanged. Fails when: `git diff apps/mobile/eas.json` shows a line outside `submit`, or `npm test -w @cotraining/mobile -- app.config` fails.
- The slice adds no secret-shaped text. Fails when: `node scripts/secret-scan.mjs` prints any finding.
- The slice stays inside docs and config. Fails when: `git diff --cached --name-only` lists a path under `services/`, `scripts/spikes/`, `infra/` or `apps/mobile/app.config.ts`.
- The chain is green. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - new work (task kind new): no defect class is being fixed. The guard this slice adds (`eas-submit.test.ts`) is a requirement of the task, not a recurrence response to a counted class.

## Risks

- A doc phrase trips the secret scan's `generic-assignment` rule (e.g. "token: …") — Mitigation: write examples as prose or `<placeholder>`; Step 4.2 rewords, never allowlists.
- Expo's credential flow or Play's first-upload rule differs from the doc — Mitigation: marked `VERIFY (David)`; the doc says the hand steps are unproven until David runs them.
- Store text overclaims (camera, snaps) for a build without them — Mitigation: two columns, "as built" is the submission answer (Alternative D).
- Test 4's suffix rule flags a future legitimate value (e.g. a `.json` config path) — Mitigation: the test comment names the rule's purpose; a future slice changes it with a DECISIONS entry.
- `RELEASE-IOS.md` step numbers drift — Mitigation: Step 3.1 changes two sentences only; review checks numbering.
- The mobile check needs `npm ci` in a fresh worktree — Mitigation: Step 4.1 installs per CLAUDE.md first.

## Open Decisions (resolve before implementing)

None blocks implementation; each is recorded in the docs as `VERIFY (David)` and the plan proceeds on the recommendation.

- Android application id (`android.package`) — Recommended: `dk.dsgit.cotraining`, wired by a follow-up slice through `COTRAINING_ANDROID_PACKAGE` in `app.config.ts` and every profile. Impact if deferred: no Android build can run; AC-10.1's Android half stays open after this slice.
- Service account key location — Recommended: Google Cloud service account granted in Play Console, its JSON key uploaded to expo.dev under the app's Android credentials, deleted locally. Impact if deferred: `eas submit -p android` prompts for a key.
- `releaseStatus` — Recommended: `draft` now; `completed` once David trusts the path. Impact if deferred: none (draft is the safe default).
- Unsettled store facts (controller and support contact, privacy policy URL, age rating, analytics and crash declarations, character limits, export compliance, whether to list the shell before the camera loop) — Recommended: ship the text with the VERIFY table, decide at submission. Impact if deferred: none until a store submission.
- On-call — Recommended: David alone, three signals (health, tick history, budget alert), no alerting rule yet. Impact if deferred: incidents are found by hand.

## Out of Scope

- `apps/mobile/app.config.ts` `android` block and `COTRAINING_ANDROID_PACKAGE` in `eas.json` profiles — Reason: edits the tested config module and needs David's permanent id first (research E7, Alternative C).
- `services/`, `scripts/spikes/`, `infra/` — Reason: STAGE-INPUT bounds; docs and config only.
- Any `eas`, `az`, `gh`, store or deploy call, and any git remote — Reason: D6 bounds; every such step is David's.
- Screenshots and store graphics — Reason: not in the task; need a real build.
- `/admin/metrics`, crash reporting, analytics — Reason: `wp10-admin-metrics-crash` (W17).
- Legal review of the privacy text (AC-9.4) — Reason: counsel's work; drafts are unpublished.
- Alerting rules, a PITR drill — Reason: infra changes and live-environment actions; listed as runbook open items.
- A test enforcing store character limits — Reason: the limits are unverified (research E5); only if David confirms them.
