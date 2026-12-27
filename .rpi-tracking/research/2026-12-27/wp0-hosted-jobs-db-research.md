<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: research:wp0-hosted-jobs-db -->
# Research: give the hosted tick job its database URL (wp0-hosted-jobs-db)

**Commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6
**Branch:** run/wp0-hosted-jobs-db
**Repo:** cotraining (worktree C:/dev/af-wt/wp0-hosted-jobs-db)
**Date:** 2026-12-27

The hosted tick job `caj-cotraining-tick` (cron every 5 minutes) now has database work in its code (W6 plan-lock and auto-plan, W7 check-in steps), but `infra/main.bicep` gives it no database URL, so each step is skipped in Azure. This research settles how to wire a `ct_jobs` URL from Key Vault into the tick job only, and what has to change beside it. No code was written. Build and test commands come from the repo's CLAUDE.md (`node scripts/check.mjs`). Nothing here touches the cloud.

## Scope and Success Criteria

- Scope in: `infra/main.bicep` (tick job only), `infra/verify.mjs` (wiring, self-test, tick-job check), `scripts/hosting-secrets.ps1` and `scripts/hosting-secrets.test.mjs`, `docs/DEPLOY.md`, `infra/AGENTS.md` (secret list), a new `W7 decisions (slice wp0-hosted-jobs-db, 2026-12-27)` section in `docs/DECISIONS.md`. Out: `apps/`, any SKU, replica, retention or schedule change, deploy, cloud calls, `services/api` code.
- Assumptions: A1 the moment and media jobs stay without a database secret (no database code, below); A2 the new Key Vault name is `database-url-jobs`, by the `database-url-<role>` pattern (`infra/main.bicep:105-106`); A3 David runs the script, deploy and migrate in the order DEPLOY.md gives.
- Success criteria for this research:
  - the planner can name the exact lines in each file to change without re-investigating;
  - the selected approach is backed by citations, and the negative control named in the task is shown to be possible.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp0-hosted-jobs-db --term database-url-jobs --term wp0-hosted-jobs-db --term "tick job's database" --repo <worktree>` exited 1 with 23 hits. All dispositioned related or unrelated, none the same change: the pickaxe hits on `database-url-jobs` (40ab52c, 3807795, 53f0672, wp1-identity-hosting) are the W4 slice whose diff mentions the string only in prose (the name is absent from `main.bicep` and the script at HEAD, grep below); 39036b6 and bbbd103 are the W6 and W5 slices that wrote "tick job's database" in docs; the head-file and worktree-file hits are those slices' research and plan files copied into every worktree. No branch matches the slug, and `git worktree list` shows no worktree on this change.
- Task kind: new - STAGE-INPUT `taskKind` (authoritative). The slice also extends the existing tick job and secrets script; the facts it rests on were checked anyway, below.
- Premise: N/A - new work, no behaviour to confirm. Checked regardless: (1) the tick job has no database URL: `infra/main.bicep:680-716` sets `secrets: vaultSecretRefs` (only `keyVaultSecretNames`, default `[]` at `:39`) and `env: sharedEnv` (`:391-408`). (2) The tick does database work only when `COTRAINING_DATABASE_URL` is set: `services/api/cotraining/composition.py:145-150`, `:165-168`, `adapters/db/config.py:14-15`, `jobs/tick.py:122-145`. (3) Its login is `ct_jobs`: `composition.py:128-129`, `jobs/tick.py:10`. (4) W4 decision 5 (`docs/DECISIONS.md:331`) and W6 decision 14 (`:464`) name an `infra/` slice as the fix. (5) `scripts/hosting-secrets.ps1:167-170` lists only the api and admin URLs. (6) `infra/verify.mjs:56-58` requires the database URL `secretRef` twice.

## Research Questions

1. Which jobs do database work today? Answer: only the tick. `services/api/cotraining/jobs/moment.py:7-10` and `jobs/media.py:7-10` import only `run_job` and `DEFAULTS`: no database code. `tick.py` calls `build_planning_tick`, `build_checkin_tick` (both need the URL) and `build_outbox_drainer(None)` (no sender, so no database yet; `composition.py:121-134`). The outbox drain, once a sender exists, uses the same URL and `ct_jobs` (`composition.py:128-129`, `AGENTS.md` line 28 of services/api), so one secret covers it.
2. How does the api get its URL, and can the tick mirror it? Answer: a fixed `kv` name var (`main.bicep:105`), included in a per-app secret-name list (`:422-427`), mapped to refs (`:428-434`), then an env entry with `secretRef` (`:452-455`). The tick can mirror each step.
3. How does the script make `database-url-api`? Answer: `$ApiUrlName` (`hosting-secrets.ps1:54`), the `$urls` table (`:167-170`) with `User` and `From`, `New-DatabaseUrl` (`:105-107`), then recompose, compare and set only on difference (`:171-188`), and the existence check over `$wanted` (`:141-146`). A third entry of the same shape gives the jobs URL.
4. Which checks enumerate secret references or names? Answer: `infra/verify.mjs:56-64` (`REQUIRED_SECRET_ENV` counts), `:153-177` (scans), its self-test `:291-331`; `scripts/hosting-secrets.test.mjs:153-163` asserts the script's names equal `main.bicep`'s eight `kv*` vars plus the dev passphrase (the count `8` is hard-coded at `:158`). `deploy-workflow.test.mjs` and `ci-workflow.test.mjs` do not read the bicep secret names (grep for `database-url|kvDbUrl|DATABASE_URL` in `scripts`, `.github` returns nothing outside the files above).
5. Can the negative control (remove the tick job's secretRef, a verify test fails) work as the checks stand? Answer: partly. Raising the required count to 3 makes `node infra/verify.mjs` fail with `WIRING missing secretRef for COTRAINING_DATABASE_URL`, but the count cannot tell which job lost it (removing the api's or the migrate job's would also fail, and moving the tick's to another job would pass). A per-job check is needed (see Selected Approach).
6. Ordering and failure behaviour when the secret or the role login is not ready? Answer in Evidence (DEPLOY.md and the W4 decisions).

## Selected Approach

Mirror the api's wiring for the tick job only, in a per-job list, and add a per-job verify check.

**Rationale:** it follows the existing, reviewed pattern (W4 decision 1: the URL is the secret, the script composes it, the template maps it with a `secretRef`; no `services/api` change), gives `ct_jobs` its URL by the least-privilege login the jobs already use, and keeps moment and media without database access (they have no database code, so a secret there would be unused privilege). The per-job verify check is what makes the task's negative control meaningful.

**Pattern reference:** `infra/main.bicep:105,422-434,452-455` (api); `scripts/hosting-secrets.ps1:54,167-188` (URL composing); `infra/verify.mjs:209-217` (`migrateJobProblems`, a per-job template check).

**Implementation impact (preview, not a plan):**

- `infra/main.bicep`: add `var kvDbUrlJobs = 'database-url-jobs'` beside `:105`. Add `tickSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)` and `tickSecretRefs` as the api's list does (`:422-434`; `union` keeps a duplicate in `keyVaultSecretNames` from producing two secrets of one name). Change the tick job's `secrets:` (`:696`) to `tickSecretRefs` and its `env:` (`:708`) to `concat(sharedEnv, [{ name: 'COTRAINING_DATABASE_URL', secretRef: kvDbUrlJobs }])` (a `tickEnv` var). Leave moment and media on `vaultSecretRefs`/`sharedEnv`. Rewrite the comment at `:410-411` (it cites W4 decision 5) and the header at `:5-9`. No `COTRAINING_ENVIRONMENT` is needed on the tick (nothing in `jobs/tick.py` reads it; grep returns none), so none is added.
- `scripts/hosting-secrets.ps1`: `$JobsUrlName = 'database-url-jobs'`; add it to `$wanted` (`:141`, so the soft-deleted check covers it) and a third `$urls` entry `@{ User = 'ct_jobs'; From = 'db-password-ct-jobs' }` (`:167-170`); update the header comment (`:13-16`) and the here-string hint. The value flows through the existing `New-DatabaseUrl`, `Set-VaultSecret` (temp file, read-back) and prints only names. `db-password-ct-jobs` is already generated (`:48`) and created before the URLs, so one run on an existing environment adds only the new URL ("unchanged" for the rest).
- `scripts/hosting-secrets.test.mjs`: the hard-coded `8` at `:158` becomes `9` and its message follows; the name comparison at `:159-162` needs no change (the regex already matches `database-url-`).
- `infra/verify.mjs`: `REQUIRED_SECRET_ENV` `COTRAINING_DATABASE_URL` from 2 to 3 (`:57`); a new exported `tickJobProblems(templateText)` that slices the `resource tickJob` block (to the next `\nresource `) and requires it to carry `secretRef: kvDbUrlJobs` (or the name `database-url-jobs`) and the env name `COTRAINING_DATABASE_URL`, and that the moment and media blocks do not; wire it in beside the migrate-job check (`:455-458`) with a line `verify: tick job ...`; add self-test cases for good, tick without ref, and moment with a ref (`:339-341` shape); update the header comment (`:22-31`). `envEntries` (`:138-150`) cannot see an entry inside a `concat(...)` var as a job's, which is why the check reads the job block and the `tickEnv` var by name.
- `docs/DEPLOY.md`: step 1 of "Identity, database and migrations" (`:29`) lists `database-url-jobs` (as `ct_jobs`); step 3 (`:31`) expects the tick job's new reference and env entry; the sentence at `:49` ("The three event jobs get no database secret") becomes "moment and media get none; the tick gets `database-url-jobs`"; the order stays secrets, image, deploy, migrate (a new paragraph says the tick logs the planning steps off, and the hosted tick does no database work, until migrate has bound `ct_jobs`' password); `:64` lists the name.
- `infra/AGENTS.md`: the Secrets row (`:14`) and the Boundaries bullet (`:21`) name the tick's reference.
- `docs/DECISIONS.md`: new section `## W7 decisions (slice wp0-hosted-jobs-db, 2026-12-27)`, below the W7 manual-check-in section, before "David's decisions". It supersedes W4 hosting decision 5 for the tick job only, and records the decisions in Open Decisions below.
- `services/api/AGENTS.md` line 5 ("as in compose and hosted today, it is the idle heartbeat") becomes false after this slice; see Open Decisions (owned only "if a job needs its settings key documented").

## Evidence

### Codebase

- `infra/main.bicep:410-418` - `vaultSecretRefs` built from `keyVaultSecretNames` only, with the comment "The event jobs ... use no database yet (W4 decision 5)".
- `infra/main.bicep:680-716` - the tick job: schedule `*/5 * * * *`, `replicaTimeout: 240`, `secrets: vaultSecretRefs`, `env: sharedEnv`, args `['tick']`. Moment (`:718-772`) and media (`:774-828`) use the same two vars.
- `infra/main.bicep:391-408` - `sharedEnv` holds `AZURE_CLIENT_ID`, `CT_STORAGE_ACCOUNT`, `CT_PG_HOST`, `CT_KEY_VAULT_URI`; no database URL.
- `infra/main.bicep:422-434, 449-455` - the api's name list, refs and `COTRAINING_DATABASE_URL` `secretRef` set to `kvDbUrlApi`.
- `infra/main.bicep:436-444, 645-669` - the migrate job's refs and its `COTRAINING_DB_PASSWORD_CT_JOBS` (the secret `db-password-ct-jobs` exists in the vault by the script `:48`).
- `infra/main.bicep:374-382` - `id-cotraining` holds Key Vault Secrets User on the whole vault, so the tick job (same identity, `userAssigned` at `:539-544`) can read a new secret with no role change.
- `infra/main.bicep:105-112` - eight `kv*` vars today; the test counts them (`scripts/hosting-secrets.test.mjs:158`).
- `scripts/hosting-secrets.ps1:105-107` - `New-DatabaseUrl` builds `postgresql+asyncpg://<user>:<escaped password>@<host>/<db>?ssl=require`; `:167-188` the compose-compare-set loop; `:174` stops with a name (not a value) when the password secret is missing.
- `scripts/hosting-secrets.test.mjs:153-163` - the names test; `:165-168` the credential-URL-shape scan (a new literal in the script must follow the "built in parts" rule; a third `$urls` entry has no literal URL).
- `infra/verify.mjs:56-64` - required wiring counts; `:171-177` `missingSecretWiring`; `:291-331` the self-test builds `wired` from `REQUIRED_SECRET_ENV`, so raising the count to 3 keeps the "every required secretRef wired" case green automatically, and the "database URL wired once only" case (`:331`, which drops one entry) still expects 1.
- `services/api/cotraining/jobs/tick.py:122-145` and `composition.py:137-175` - the database steps and their `None` fallback; `tick.py:15-17` "With no drainer, planner or check-in the tick is the W0 idle heartbeat and needs no database secret."
- `services/api/cotraining/jobs/moment.py:7-10`, `media.py:7-10` - no database code.
- `docs/DECISIONS.md:329-331` (W4 3, 4, 5), `:464` (W6 14: "until an `infra/` slice gives it the `ct_jobs` login and `COTRAINING_DATABASE_URL`, no week locks"), `:501` (W7 14: "no session is auto-approved or missed and no week closes hosted until an `infra/` slice gives it one"), `:315` (W5 10: "The tick job's database secret and any `infra/` change: David's").
- `docs/DEPLOY.md:27-33` the order; `:35` unproven facts; `:49` the sentence to change; `:64-65` the secrets paragraph and the first-deploy note.
- Verified today: `node infra/verify.mjs` at this commit prints `all checks ok` (Bicep CLI 0.43.8), so the baseline is green; `node --test scripts/hosting-secrets.test.mjs` runs.

### External

- None used. The Container Apps `secrets` with `keyVaultUrl` and `identity` shape is already in the template and unchanged; no new Azure behaviour is claimed. The three role-and-reference facts that stay unproven offline are those in `docs/DEPLOY.md:35`.

### Conventions Observed

- Key Vault names are fixed `kv*` vars, hyphenated, never parameters - `main.bicep:103-112`, W4 decision 2.
- A secret URL is composed by the script from a role and its password secret, recomposed each run and set only when different - `hosting-secrets.ps1:166-188`, W4 decision 1.
- A secret reaches a container only as a `secretRef`; verify refuses a secret-named env with a value - `verify.mjs:53,153-168`, `infra/AGENTS.md:21`.
- A per-job template check reads the job's name and its fields - `verify.mjs:209-217`.
- Each `verify.mjs` rule has self-test cases with a planted mutation - `verify.mjs:291-341`, W4 decision 17 (RT6).

## Alternatives Evaluated

### Alternative A: Give all three event jobs the URL (reuse `vaultSecretRefs`/`sharedEnv`)

- Summary: add the secret to `vaultSecretRefs` and the env to `sharedEnv`.
- Pros: smallest template diff; one place.
- Cons: moment and media have no database code (`moment.py:7-10`), so they would hold a `ct_jobs` login they never use; the task says "only the jobs that do database work today".
- Rejected because: least privilege (task text, CLAUDE.md "least-privilege role") and W4 decision 5's own reasoning ("the slice that gives one database work adds its URL secret").

### Alternative B: Use `keyVaultSecretNames` (the existing hook) plus an env entry

- Summary: pass `database-url-jobs` through the parameter file and the shared refs.
- Pros: no new variable.
- Cons: it reaches all three jobs (same list), and moves a required secret into a parameter file where it is optional and unchecked; `infra/main.bicep:38` says the hook is for later slices' extras.
- Rejected because: wiring identity and database secrets by fixed name is the convention (`main.bicep:38`, DEPLOY.md `:64`).

### Alternative C: Compose the URL in the job from `CT_PG_HOST` and the `db-password-ct-jobs` secret

- Summary: set the host and password separately; the code builds the URL.
- Pros: no extra vault secret.
- Cons: needs a `services/api` change, outside the slice's ownership, and adds a second configuration path.
- Rejected because: W4 decision 1 already rejected it for the api.

### Alternative D: A count-only verify change (3 required references), no per-job check

- Summary: change only `REQUIRED_SECRET_ENV`.
- Pros: one-line.
- Cons: cannot tell which job holds the third reference; the named negative control (remove the tick's) would pass if another job gained one.
- Rejected because: it would not protect the tick wiring. Kept as a second layer beside the per-job check.

## Open Decisions for the User

Taken unattended on the recommendation; David may override each.

- `services/api/AGENTS.md` line 5 and line 24 (and the comment in `composition.py:145-148`, `tick.py:15-17`) say the hosted tick is an idle heartbeat. Option 1: edit only `AGENTS.md` (one sentence, docs ship with code, inside "settings key documented" ownership at the edge); option 2: leave all and let the new DECISIONS section supersede W6 decision 14 and W7 decision 14. Recommendation: option 1 for `AGENTS.md` only; leave code comments (no code edit allowed here, and they say "which has no database login" in the past tense of W4).
- Operational consequence: the tick is a loop until its 240 s timeout (`beat_loop`, `job_heartbeat_seconds` 5) and cron fires every 5 minutes; with a database it now writes every beat. Cost is the same (no replica or schedule change), but the B1ms server now sees a login every 5 minutes. Recommendation: accept; record in the W7 section; a cleaner exit (run once) is a later slice.
- The first deploy after this change references `database-url-jobs`, so David must run `scripts/hosting-secrets.ps1` before that deploy (a missing reference fails the revision, DEPLOY.md `:27`), and `mode: migrate` must have bound `ct_jobs`' password and reached head `0006` (W4 decision 4) before the tick can sign in; until then the tick logs a failed step by class name (`tick.py:61-62`) and keeps beating. Recommendation: say this in DEPLOY.md exactly in that order.

## Potential Next Research

- A tick that runs once and exits (cron semantics) instead of a loop to the replica timeout - Reason: `replicaTimeout: 240` ends every execution by kill, which Container Apps may report as failed. Reference: `main.bicep:689`, `jobs/tick.py:85-102`.
- Entra (managed-identity) authentication so no job holds a password - Reason: W4 decision 3's "tighten before real users". Reference: `docs/DECISIONS.md:329`.
- Real-run proof of the three unproven hosted facts - Reason: David's first deploy. Reference: `docs/DEPLOY.md:35`.
