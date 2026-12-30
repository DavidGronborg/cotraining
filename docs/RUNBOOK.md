# Operating CoTraining (hosted demo)

How the hosted stack is released, rolled back and watched, as `docs/DEPLOY.md` describes it: `infra/main.bicep` with `infra/main.dev.bicepparam` in `rg-cotraining` (Sweden Central), deployed by the manual `.github/workflows/deploy.yml`. Every action here is David's: an agent never runs `az`, `gh`, `eas` or a deploy, never signs in to a store, and never changes the running environment. Under D6 there are no real users: only David and synthetic test accounts.

What is in the stack (`docs/DEPLOY.md` step 6): the app `ca-cotraining-api`, the jobs `caj-cotraining-tick` (every five minutes), `caj-cotraining-moment`, `caj-cotraining-media` and `caj-cotraining-migrate`, the server `psql-cotraining`, the storage account, Key Vault, `log-cotraining` and `id-cotraining`. The iOS app reaches the API through TestFlight internal testing. The Android app will reach it through the Play internal track once the follow-up slice in `docs/RELEASE-ANDROID.md` (Prerequisite: the application id) lands; until then an Android build fails.

## Release

**The API and jobs** (one image, `ghcr.io/<owner>/cotraining-api:<12-character tag>`), in this order (`docs/DEPLOY.md`):

1. Run the **image** workflow for the commit to release; note the tag the run summary names.
2. If the release needs a new Key Vault secret, create it first (`scripts/hosting-secrets.ps1`, `docs/DEPLOY.md`, "Identity, database and migrations" step 1): a missing reference fails the revision.
3. Run **deploy** with `mode: what-if` and the tag; read the change list. Then `mode: deploy` with the same tag. The first deploy with new vault references may fail once; run it again.
4. When the release adds a migration revision, run **deploy** with `mode: migrate`. It waits up to 12 minutes and fails on any status but `Succeeded`.
5. **Check:**
   - `GET https://<apiFqdn>/health` answers 200 with `{"status":"ok"}`.
   - `GET https://<apiFqdn>/v1/me` without a token answers 401 (not 503: 503 means the database URL or signing key does not reach the api).
   - A `caj-cotraining-tick` execution after the deploy shows no failed step (Container Apps job, *Execution history*, its logs).
   - Open the app on the phone: the home and Today screens load against the hosted API.

**The apps:** iOS `docs/RELEASE-IOS.md` (TestFlight internal testing), Android `docs/RELEASE-ANDROID.md` (Play internal track, each upload a draft released by hand). A preview or production build always points at the hosted API in `apps/mobile/eas.json`; if the environment is redeployed to a new address, change both profiles and build again (`docs/RELEASE-IOS.md` step 9).

Before releasing an app beyond internal testing, the D8 test sign-in is off (`docs/RELEASE-IOS.md` step 11) and the store answers are given again (`docs/STORE-METADATA.md`).

## Rollback

- **API and jobs:** run **deploy** with `mode: deploy` and the previous image tag (the `image_tag` input of `deploy.yml`). Take the tag from the previous deploy run's summary. Then run the checks of Release step 5.
- **Schema:** migrations are expand-contract (a column or table is added before the code reads it, and dropped in a later release), so the previous image runs against the newer schema. There is no downgrade job: `caj-cotraining-migrate` only upgrades to head. A revision that cannot run under the previous image is a release error to fix forward, with a written recovery path in the slice that adds it.
- **Data:** PostgreSQL point-in-time restore, inside the 7-day backup retention (`infra/main.bicep`, `backupRetentionDays: 7`, geo-redundant backup off). A restore creates a new server; the api's database URLs then have to point at it. **VERIFY (David):** the restore steps have never been run here; rehearse them before any real user exists.
  - **Mandatory step:** before a restored server goes into use, re-apply every account deletion made since the restore point. A backup is never restored into use without it (platform `RETENTION.md`, "Erasure and backups, stated honestly").
- **iOS app:** a TestFlight build is not rolled back; build and submit a newer one (EAS owns the build number and it only goes up, `appVersionSource: remote`). Expire the bad build in App Store Connect, *TestFlight*, so no tester installs it.
- **Android app:** build and submit a newer one: EAS raises the version code on each production build (`appVersionSource: remote`, `android.autoIncrement`), and Play never accepts a version code it has already seen. Re-releasing an earlier build is possible only while that release is still held on the track in the Play Console. Until the application id lands (`docs/RELEASE-ANDROID.md`, Prerequisite) there is no Android build to roll back. **VERIFY (David):** the Play Console steps for an earlier release.

## Incident

**Signals:**

- the health check or `GET /v1/me` fails (Release step 5);
- identity routes answer 503 (a vault reference, the database URL or the signing key);
- `caj-cotraining-tick` executions fail or log a failed step;
- the budget alert on `rg-cotraining` (200 DKK a month, `docs/DEPLOY.md` step 1);
- a tester's report;
- a user report, which arrives only in the admin report queue (On-call basics).

**First look:**

- Log Analytics workspace `log-cotraining` (30 days retention).
- The app's revisions and the jobs' *Execution history* in the portal.
- The latest deploy run in GitHub Actions: what was deployed, and when.

**Known causes** (`docs/DEPLOY.md`, "Before you deploy, know that"):

- the first deploy with new vault references fails once: run it again;
- 503 on identity routes until the secrets exist and `mode: migrate` has run;
- a slow first request after idle: `apiMinReplicas` is 0, so the api scales to zero. How slow is not measured (spike S-2 has not run, `docs/spikes/S-2.md`): VERIFY (David);
- `psql-cotraining` is a global name, and Key Vault purge protection keeps a deleted vault's name for 7 days.

**Containment:**

- Roll back the API (above).
- Turn the dev sign-in off: set `devSignin` to `'off'` in `infra/main.dev.bicepparam` and deploy (`docs/DEPLOY.md`), and delete `EXPO_PUBLIC_DEV_SIGNIN` on expo.dev before the next build.
- Stop the jobs or scale the api down in the portal if they cause harm or cost.
- Rotate the JWT signing key when it may have leaked: a new vault secret, `jwtPreviousKeySecretName` during the rotation (`docs/DEPLOY.md`, the api's settings).

**Personal data:** under D6 only synthetic accounts exist. A suspected breach of personal data, once real users exist, follows David's privacy procedure and its notification deadline (`docs/legal/` drafts, unreviewed): VERIFY (David).

**Afterwards:** write what happened, the cause and the fix into `docs/DECISIONS.md` or a follow-up slice.

## On-call basics

- **Who:** David alone. There is no roster, no pager and no status page.
- **Alerting:** none beyond the budget alert. `infra/main.bicep` has no metric alert; incidents are found by the checks below or a tester. Alerting rules are an open item.
- **Crash reporting:** the API reports each unhandled exception through the `CrashReporter` port (`wp10-admin-metrics-crash`, W12b): a closed event of exception class, route template, instant and release, no message or path. The only adapter is a no-op, so nothing is sent anywhere: the provider, its region and consent basis are open question Q-P8 for David; the mobile app reports nothing yet.
- **Beta metrics:** `GET /v1/admin/metrics` with an admin token (the admin sign-in below) answers the AC-10.2 metrics as counts and rates only, all-time; nudge conversion and snap-set completion read `available: false` until push and WP4. Source: wp10-admin-metrics-crash W12b decisions.
- **Report queue:** the hidden admin review queue at `/admin/reports` (screen 25, linked from nowhere) has a 24-hour review target: `due_at` is the filing time plus 24 hours (`report_review_hours`) and "overdue" is computed when the queue is read. Nothing pushes David, so the target holds only if he opens the queue, daily once any real user exists. It needs the admin sign-in (an Apple or Google ID token whose subject is in `COTRAINING_ADMIN_SUBJECTS`; the admin token lives 15 minutes, with no refresh); until that setting is wired in the hosted environment every admin sign-in answers 404. Closing a report needs an outcome (no action, action taken); a legal hold on a report's target is placed and released from the queue. Under D6 only synthetic accounts exist, so nothing is filed. Source: wp9-report-block-admin W10 decisions 4, 8, 10, 11.
- **Weekly:** the health check, the tick job's execution history (no failed step), the cost against the budget, and that the decommission date still stands. Daily once any real user exists: the report queue (above).
- **Decommission:** `2027-03-26` (`docs/DEPLOY.md` step 5). Tearing the group down leaves the Key Vault name reserved for 7 days (purge protection).
- **What never goes into the repository:** the secrets listed in `docs/DEPLOY.md` and the store credentials in `docs/RELEASE-IOS.md` and `docs/RELEASE-ANDROID.md`.

## Open items

- The Play Console first-upload and tester-list steps (`docs/RELEASE-ANDROID.md`, VERIFY).
- A point-in-time restore drill against `psql-cotraining`, including the re-applied deletions.
- Metric alerts on API 5xx and tick failures (an infra slice).
- The crash reporting provider (Q-P8; the API port and its no-op adapter exist, `wp10-admin-metrics-crash` W12b decision 9).
- The cold-start time after idle (spike S-2).
- The hosted `COTRAINING_ADMIN_SUBJECTS` wiring (a Key Vault value through `infra/`; wp9-report-block-admin left `infra/` untouched, its decision 8).
- A signal when a report waits or nears its due time; paging the admin queue and a rate limit on `POST /v1/reports` and the admin sign-in (wp9-report-block-admin follow-ups).
- The hosted erasure login: a Key Vault secret for `COTRAINING_DATABASE_URL_ERASURE` (the `ct_erasure` login), its wiring in `infra/main.bicep` and `infra/verify.mjs` (an infra slice). Until then the hosted tick logs `erasure step off` and no deletion completes hosted (wp9-erasure-export-retention decision 7).
- The weekly check reads the tick's `overdue=` count of erasure requests past their 30-day due date; nothing alerts on it yet (wp9-erasure-export-retention item 15).
