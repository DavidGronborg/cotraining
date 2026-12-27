<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: plan:wp0-hosted-jobs-db -->
# Implementation Plan: give the hosted tick job its database URL (wp0-hosted-jobs-db)

**Research:** `.rpi-tracking/research/2026-12-27/wp0-hosted-jobs-db-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind` (authoritative); research Start Gates record the same
Recurrence verdict: DOWN - the class "a hosted job whose code needs a secret the template never gives it" goes down because a per-job verify check (TICK-JOB) fails `node scripts/check.mjs` whenever the tick job loses its database secretRef or another job gains one
**Repo:** cotraining, worktree `C:/dev/af-wt/wp0-hosted-jobs-db`, branch `run/wp0-hosted-jobs-db`, base 58b2d7a. Commands come from the repo's `CLAUDE.md` (`node scripts/check.mjs`), not the platform's.

Start gates (research `### Start Gates`): already shipped NO, task kind new, premise checked and holding. Nothing blocks. Run unattended (wf-wave, autonomy pause): the open decisions below are taken on the recommendation and logged; the plan gate (af-gate) is next. No `Agent` tool in this role: the planning was done in this context.

## Overview

Wire a `ct_jobs` database URL (`database-url-jobs`) from Key Vault into the hosted tick job only, have `scripts/hosting-secrets.ps1` create it, guard it with a per-job check in `infra/verify.mjs`, and record the change in DEPLOY.md, the AGENTS files and a new W7 decisions section.

## Objectives

### User Requirements

- "give the tick job (and only the jobs that do database work today; check each job's code) its database URL through a Key Vault secretRef as the least-privilege role the jobs already use locally (ct_jobs ...), following how the api gets database-url-api" — Source: task text
- "extend scripts/hosting-secrets.ps1 to create database-url-jobs (as ct_jobs with db-password-ct-jobs) the same way, idempotent, printing names never values" — Source: task text
- "update docs/DEPLOY.md (the order: secrets, deploy, migrate) and infra/verify.mjs and its tests if they enumerate secret references" — Source: task text
- "record a new W7 decision superseding W4 hosting decision 5 for the tick job" — Source: task text
- "No SKU, replica, retention or schedule change (cost stays as is)"; no deploy, no az/gh/cloud call, no remote, no secret value in any file; do not edit `apps/` — Source: task text (Bounds, File ownership)
- Negative control: removing the tick job's database secretRef makes a verify test fail — Source: task text (Verification)

### Derived Objectives

- Only the tick gets the secret: moment and media have no database code (`services/api/cotraining/jobs/moment.py:7-10`, `media.py:7-10`) — Derived from: research §Research Questions 1
- A per-job check, not only a count, so the negative control is meaningful — Derived from: research §Research Questions 5, Alternative D
- The script/template name-equality test follows the new `kv*` var (8 to 9) — Derived from: research §Research Questions 4 (`scripts/hosting-secrets.test.mjs:158`)
- Docs that say the hosted tick is an idle heartbeat with no database secret are corrected — Derived from: research §Open Decisions 1; repo rule "docs ship with the code"

## Root Cause and Fix

N/A - new work: the tick's database steps were added by W6/W7 with the infra wiring explicitly deferred to an `infra/` slice (DECISIONS W4 5, W6 14, W7 14); this is that slice, not a defect fix.

## Context

### Files this plan touches

- `infra/main.bicep` — modify: new `kvDbUrlJobs` var, `tickSecretNames`/`tickSecretRefs`/`tickEnv` vars, tick job `secrets:` and `env:`, comments at `:5-9` and `:410-411`
- `infra/verify.mjs` — modify: `REQUIRED_SECRET_ENV` count, new exported `tickJobProblems`, wiring into the main run, self-test cases, header comment
- `scripts/hosting-secrets.ps1` — modify: `$JobsUrlName`, `$wanted`, third `$urls` entry, header comment, closing hint text if it lists the URLs
- `scripts/hosting-secrets.test.mjs` — modify: the kv-name count `8` to `9` and its message (`:158`)
- `docs/DEPLOY.md` — modify: step 1, step 3, step 5, the sentence at `:49`, the Secrets bullet at `:64`
- `docs/DECISIONS.md` — modify: add `## W7 decisions (slice wp0-hosted-jobs-db, 2026-12-27)` after the `wp5-manual-checkin-api` W7 section, before `## David's decisions` (`:501`)
- `infra/AGENTS.md` — modify: Secrets row (`:14`) and the "No secret literal" Boundaries bullet (`:21`)
- `services/api/AGENTS.md` — modify: one clause on line 5 ("as in compose and hosted today") and the end of line 24 (Open Decision 1)
- `services/api/cotraining/jobs/tick.py`, `composition.py`, `adapters/db/config.py`, `jobs/moment.py`, `jobs/media.py` — read-only reference
- `infra/compose.yaml` — read-only reference (local tick has no database URL; unchanged)

### Standards to follow

- `C:/dev/af-wt/wp0-hosted-jobs-db/CLAUDE.md` — verification `node scripts/check.mjs`; install `uv sync --project services/api` and `npm ci` first; Repeat threshold 3
- `infra/AGENTS.md` — secrets only as Key Vault `secretRef`; Key Vault names fixed `kv*` vars; no cloud call, no deploy
- `docs/DECISIONS.md` W4 decisions 1 and 2 — the URL is the secret, composed by the script; hyphenated vault names, script and template name the same set
- `infra/verify.mjs` convention — each rule has self-test cases with a planted mutation (W4 decision 17)
- Git stores LF, Windows tree CRLF: any new text parsing in `verify.mjs` folds `\r\n` first (as `migrateJobProblems` does)

### External dependencies

- Bicep CLI (already installed, 0.43.8 per research) — used by `node infra/verify.mjs`; no new Azure behaviour claimed
- PowerShell 7 (`pwsh`) — the existing "PowerShell parses the script" test

## Adjacent Code

- `infra/main.bicep:410-418` `vaultSecretRefs` — shared by tick, moment, media; stays unchanged so moment and media keep only `keyVaultSecretNames` (least privilege); only its comment changes.
- `infra/main.bicep:391-408` `sharedEnv` — shared by all jobs and the api; unchanged (adding the URL here would reach moment and media and the api twice).
- `infra/main.bicep:422-434` `apiSecretNames`/`apiSecretRefs` — the pattern mirrored; unchanged.
- `infra/main.bicep:436-444` migrate job refs — already hold `db-password-ct-jobs`; unchanged.
- `infra/main.bicep:374-382` `id-cotraining` Key Vault Secrets User on the whole vault — covers the new secret; no role change.
- `infra/main.bicep:718-828` moment and media jobs — unchanged; the new verify check asserts they stay without the URL.
- `infra/verify.mjs:138-150` `envEntries` — scans every `name:`/`secretRef:` pair in the text, including entries inside a `var tickEnv = concat(...)`; so the count rule sees the tick's entry, but cannot attribute it to a job, hence the per-job check.
- `infra/verify.mjs:209-217` `migrateJobProblems` — the per-job check shape mirrored; unchanged.
- `scripts/hosting-secrets.ps1:105-107` `New-DatabaseUrl` and `:171-188` the compose-compare-set loop — reused unchanged by the new `$urls` entry.
- `services/api/cotraining/jobs/tick.py:122-145`, `composition.py:137-175` — read `COTRAINING_DATABASE_URL`; unchanged (no code edit in this slice).

## Simplest Version Considered

The smallest change is three lines: add `database-url-jobs` to `vaultSecretRefs` and a `COTRAINING_DATABASE_URL` secretRef to `sharedEnv`, plus one `$urls` entry. It is rejected because it hands moment and media (no database code) a `ct_jobs` login, against the task's "only the jobs that do database work today", and because `sharedEnv` also feeds the api, which would get a second `COTRAINING_DATABASE_URL`. This plan adds a tick-only var set (mirroring the api's), and a per-job verify check (TICK-JOB) because a count-only rule cannot tell which job lost the reference, so the task's negative control would not prove the tick wiring (research Alternative D).

## Implementation Checklist

### [ ] Phase 1: Template wiring (infra/main.bicep)

<!-- parallelizable: true -->

- [ ] Step 1.1: Add `var kvDbUrlJobs = 'database-url-jobs'` directly after `var kvDbUrlAdmin = 'database-url-admin'` at `infra/main.bicep:106`, in the exact form `var kv<Name> = '<name>'` on one line.
  - Why: research §Selected Approach; W4 decision 2 (fixed `kv*` names); the name test's regex `^var kv[A-Za-z]+ = '([^']+)'$`
  - Success: the file declares nine `kv*` vars
  - Validation: `grep -c "^var kv" infra/main.bicep` prints 9
- [ ] Step 1.2: After the migrate job's `migrateSecretRefs` block (`infra/main.bicep:~436-444`), add a commented block: `var tickSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)`, `var tickSecretRefs = [for secretName in tickSecretNames: { name, keyVaultUrl, identity }]` (same body as `apiSecretRefs`), and `var tickEnv = concat(sharedEnv, [ { name: 'COTRAINING_DATABASE_URL' secretRef: kvDbUrlJobs } ])` written multi-line with `name:` and `secretRef:` on consecutive lines (the shape `envEntries` reads). Comment: the tick's references, its database URL as `ct_jobs` (W7 wp0-hosted-jobs-db decision 1) plus the extra names; moment and media keep `vaultSecretRefs`.
  - Why: research §Selected Approach (mirror `:422-434,452-455`); user requirement "only the jobs that do database work today"
  - Success: the three vars exist; `union` keeps a duplicate name in `keyVaultSecretNames` from producing two secrets of one name
  - Validation: `node infra/verify.mjs` (Bicep build) — run in Phase 4
- [ ] Step 1.3: In `resource tickJob` (`infra/main.bicep:680-716`) change `secrets: vaultSecretRefs` (`:696`) to `secrets: tickSecretRefs` and `env: sharedEnv` (`:708`) to `env: tickEnv`. Touch nothing else in the block: schedule `*/5 * * * *`, `replicaTimeout: 240`, `replicaRetryLimit: 0`, cpu `0.25`, memory `0.5Gi`, args `['tick']` stay as they are.
  - Why: user requirement (tick gets the URL; no SKU, replica, retention or schedule change)
  - Success: `git diff infra/main.bicep` shows in the tick block only those two lines changed; moment and media blocks unchanged
  - Validation: `git -C C:/dev/af-wt/wp0-hosted-jobs-db diff -U0 infra/main.bicep` (manual read)
- [ ] Step 1.4: Rewrite the comment above `vaultSecretRefs` (`infra/main.bicep:410-411`) to: moment and media receive only `keyVaultSecretNames` (no database code); the tick has its own refs below (W7 wp0-hosted-jobs-db decision 1, superseding W4 decision 5 for the tick). Update the header (`:5-9`) from "the two database URLs" to "the three database URLs (api as ct_api, the tick as ct_jobs, the migrate job as admin)", and add "tick job database wiring" to the verify list at `:14-15`.
  - Why: research §Selected Approach; docs ship with code
  - Success: no comment in `main.bicep` still says the event jobs use no database
  - Validation: `grep -n "W4 decision 5" infra/main.bicep` finds only a "superseding" mention, if any

### [ ] Phase 2: Secrets script and its test

<!-- parallelizable: true -->

- [ ] Step 2.1: In `scripts/hosting-secrets.ps1` add `$JobsUrlName = 'database-url-jobs'` after `$AdminUrlName` (`:55`).
  - Why: research §Research Questions 3; user requirement (create `database-url-jobs`)
  - Success: the literal `'database-url-jobs'` appears once, as that assignment
  - Validation: `grep -n "database-url-jobs" scripts/hosting-secrets.ps1`
- [ ] Step 2.2: Append `$JobsUrlName` to the `$wanted` list (`:141`, `@($ApiUrlName, $AdminUrlName)` becomes `@($ApiUrlName, $JobsUrlName, $AdminUrlName)`) so the soft-deleted check covers it.
  - Why: research §Selected Approach (existence/soft-delete check over `$wanted`)
  - Success: a soft-deleted `database-url-jobs` stops the run before any write, by name
  - Validation: (manual verification) read the line; no cloud call allowed
- [ ] Step 2.3: Add the `$urls` entry `$JobsUrlName = @{ User = 'ct_jobs'; From = 'db-password-ct-jobs' }` between the api and admin entries (`:167-170`). No other loop change: the value flows through `Read-VaultSecret`, `New-DatabaseUrl`, compare, `Set-VaultSecret`, and only names are printed.
  - Why: user requirement (as ct_jobs with db-password-ct-jobs, idempotent, names never values); research §Research Questions 3
  - Success: a rerun on an existing vault prints `unchanged    database-url-jobs`; a first run prints `created`; no new literal URL in the script
  - Validation: `node --test scripts/hosting-secrets.test.mjs` (credential-URL-shape test stays green)
- [ ] Step 2.4: Update the header comment (`:13-16`): add the line `#   database-url-jobs    the tick job's URL, as ct_jobs with db-password-ct-jobs`, and "The two URLs" becomes "The three URLs"; if the closing here-string or any message lists the URLs, add the jobs URL there too.
  - Why: research §Selected Approach; docs ship with code
  - Success: the header names three URLs
  - Validation: `grep -n "URLs" scripts/hosting-secrets.ps1`
- [ ] Step 2.5: In `scripts/hosting-secrets.test.mjs:158` change `assert.equal(fromBicep.size, 8, 'main.bicep declares eight kv* names')` to `9` and `'nine kv* names'`. The name comparison (`:159-162`) is unchanged.
  - Why: research §Research Questions 4 (hard-coded count)
  - Success: the test passes with both files changed, and fails if either side lacks `database-url-jobs`
  - Validation: `node --test scripts/hosting-secrets.test.mjs`

### [ ] Phase 3: Verify rule (infra/verify.mjs)

<!-- parallelizable: false -->

- [ ] Step 3.1: Raise `REQUIRED_SECRET_ENV` `COTRAINING_DATABASE_URL` from 2 to 3 (`infra/verify.mjs:57`) and its comment at `:55` to "the api, the tick job and the migrate job read the URL". The self-test cases at `:325-331` need no change (`wired` is built from the map; "wired once only" still drops one and expects 1).
  - Why: research §Research Questions 4-5; Alternative D kept as a second layer
  - Success: removing any one of the three entries prints `verify: WIRING missing secretRef for COTRAINING_DATABASE_URL`
  - Validation: `node infra/verify.mjs`
- [ ] Step 3.2: Add exported `tickJobProblems(templateText)` after `migrateJobProblems` (`:209-217`). It folds `\r\n`, then returns a list of problem strings:
  - `block(re)`: the text from a match of `^resource <name> ` (or `^var <name> =`) to the next line starting `resource ` or `var `, or end of text;
  - the `resource tickJob` block contains `secrets: tickSecretRefs` and `env: tickEnv`, else `tick job: secrets is not tickSecretRefs` / `tick job: env is not tickEnv`;
  - the text has `var kvDbUrlJobs = 'database-url-jobs'`, else `no var kvDbUrlJobs = 'database-url-jobs'`;
  - the `var tickSecretNames` line includes `kvDbUrlJobs`, else `tickSecretNames lacks kvDbUrlJobs`;
  - the `var tickEnv` block has `name: 'COTRAINING_DATABASE_URL'` followed (next non-blank line) by `secretRef: kvDbUrlJobs`, else `tickEnv has no COTRAINING_DATABASE_URL secretRef kvDbUrlJobs`;
  - the `resource momentJob` and `resource mediaJob` blocks contain none of `tickSecretRefs`, `tickEnv`, `kvDbUrlJobs`, `COTRAINING_DATABASE_URL`, else `<job>: has database access`;
  - a missing tick, moment or media block is itself a problem (`no resource tickJob`, ...).
  - Why: research §Selected Approach (per-job check, `migrateJobProblems` shape); user requirement (negative control)
  - Success: on the real template it returns `[]`
  - Validation: `node infra/verify.mjs`
- [ ] Step 3.3: Call it in the main run after the migrate-job check (`:455-458`) in the same shape: each problem printed `verify: TICK-JOB <p>`, then `verify: tick job database wiring ok|FAIL (<n> problem(s))`, `failed += 1` on any.
  - Why: research §Selected Approach
  - Success: `node infra/verify.mjs` prints the `tick job database wiring ok` line and `all checks ok`
  - Validation: `node infra/verify.mjs`
- [ ] Step 3.4: Add self-test cases beside the migrate-job cases (`:339-341`), built from a small synthetic template string `tickTpl` (with `var kvDbUrlJobs = 'database-url-jobs'`, `var tickSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)`, a `var tickEnv` block with the env entry, and `resource tickJob`, `resource momentJob`, `resource mediaJob` blocks): `tick job wired` 0; `tick env without the database secretRef` (entry renamed) 1; `tick job on the shared refs` (`tickSecretRefs` replaced by `vaultSecretRefs` in the tick block) 1; `moment job given the tick env` (`env: sharedEnv` replaced by `env: tickEnv` in the moment block) 1; `no tick job` (empty text) a fixed count equal to what the function returns for `''` (write the number the function gives and state it in the case name's comment). Use the existing `Q` trick if any quoted literal could trip the repository secret scan (none expected: the only literal is a vault name).
  - Why: W4 decision 17 (each rule has a planted-mutation self-test); research §Conventions Observed
  - Success: the self-test passes and each mutation case returns its expected count
  - Validation: `node infra/verify.mjs` (the self-test runs first; check.mjs also runs it)
- [ ] Step 3.5: Update the header comment (`:27-31`): WIRING lists "the api's, the tick job's and the migrate job's database URL"; add `TICK-JOB: the tick job without its own database URL secretRef (database-url-jobs, as ct_jobs), or moment or media with database access`.
  - Why: docs ship with code
  - Success: the header names the new rule
  - Validation: `grep -n "TICK-JOB" infra/verify.mjs`

### [ ] Phase 4: Docs and decisions

<!-- parallelizable: true -->

- [ ] Step 4.1: `docs/DEPLOY.md` "Identity, database and migrations": in the intro (`:27`) say the tick job reads `COTRAINING_DATABASE_URL` too; step 1 (`:29`) lists "the three URLs `database-url-api` (as `ct_api`), `database-url-jobs` (as `ct_jobs`, the tick job's) and `database-url-admin`"; add one sentence that on an existing environment a rerun creates only `database-url-jobs` and leaves the rest `unchanged`; step 3 (`:31`) expects also "the tick job's new secret reference and env entry"; step 5 (`:33`) adds: after migrate, the tick's planning and check-in steps run every beat (its execution logs show no failed step); before migrate has bound `ct_jobs`' password, the tick logs each failed step by class name and keeps beating. Keep the order secrets, image, deploy, migrate, check, and state why: the deploy fails a revision on a missing reference, and `ct_jobs` can sign in only after migrate (W4 decision 4).
  - Why: user requirement (DEPLOY.md, the order secrets, deploy, migrate); research §Open Decisions 3
  - Success: DEPLOY.md names `database-url-jobs` in steps 1 and 3 and the order sentence
  - Validation: `grep -n "database-url-jobs" docs/DEPLOY.md`
- [ ] Step 4.2: `docs/DEPLOY.md:49`: replace "The three event jobs get no database secret: they do no database work yet (W4 hosting decision 5)." with "The tick job gets `COTRAINING_DATABASE_URL` from `database-url-jobs` (as `ct_jobs`); moment and media get no database secret, having no database code (W7 wp0-hosted-jobs-db decision 1)." In the Secrets bullet (`:64`) add "the tick job's" to the wired-by-name list.
  - Why: research §Selected Approach
  - Success: no DEPLOY.md sentence says the tick has no database secret
  - Validation: `grep -n "no database secret" docs/DEPLOY.md`
- [ ] Step 4.3: `docs/DECISIONS.md`: insert `## W7 decisions (slice wp0-hosted-jobs-db, 2026-12-27)` after the `wp5-manual-checkin-api` section and before `## David's decisions` (`:501`). Opening line: taken unattended on the plan's recommendation; David may override; no deploy, no script run, no cloud call. Decisions: (1) **The tick job gets its database URL; this supersedes W4 hosting decision 5 for the tick only.** `database-url-jobs`, as `ct_jobs` with `db-password-ct-jobs`, by `secretRef` through `tickSecretRefs`/`tickEnv`; moment and media keep no database secret (no database code, least privilege); the outbox drain, once it has a sender, uses the same URL and login. (2) **Composed by the script like the api's** (W4 decision 1): third `$urls` entry, recomposed each run, set only when different, names printed never values. (3) **Order: secrets, image, deploy, migrate**: a deploy before the script fails the revision on the missing reference; before migrate binds `ct_jobs`' password the tick logs failed steps by class and keeps beating (no crash, no retry change). (4) **A per-job verify rule (TICK-JOB)** beside the count, because a count cannot say which job holds a reference. (5) **Cost unchanged**: no SKU, replica, timeout, retention or schedule change; the B1ms server now sees the tick's connections each beat during each 240 s execution every 5 minutes; a run-once tick is a later slice. (6) **What it closes**: W6 decision 14 and W7 decision 14's "until an `infra/` slice gives it" hold until David runs DEPLOY.md's steps; then plan-lock, auto-plan, auto-approve, missed and week close run hosted.
  - Why: user requirement (record a new W7 decision superseding W4 hosting decision 5 for the tick job); research §Open Decisions 2-3
  - Success: the section exists with that exact heading, in that place
  - Validation: `grep -n "^## W7 decisions (slice wp0-hosted-jobs-db, 2026-12-27)" docs/DECISIONS.md`
- [ ] Step 4.4: `infra/AGENTS.md`: Secrets row (`:14`) "the two database URLs" becomes "the three database URLs (api, tick job, migrate job)"; Boundaries bullet (`:21`) "the identity and database ones by fixed name in `main.bicep`" adds "(the api's, the tick job's and the migrate job's; moment and media get none)" and that `verify.mjs` checks the tick job's wiring (TICK-JOB).
  - Why: research §Selected Approach (`infra/AGENTS.md` secret list)
  - Success: infra/AGENTS.md names the tick's reference
  - Validation: `grep -n "tick" infra/AGENTS.md`
- [ ] Step 4.5: `services/api/AGENTS.md`: on line 5 change "with neither, as in compose and hosted today, it is the idle heartbeat" to "with neither, as in compose, it is the idle heartbeat (hosted, the tick has `database-url-jobs` as `ct_jobs` since W7 wp0-hosted-jobs-db, and no push sender)"; at the end of line 24 add "; hosted, `infra/main.bicep` gives the tick that URL (`database-url-jobs`)". No code or comment in `services/api/cotraining/` changes.
  - Why: research §Open Decisions 1 (option 1, AGENTS.md only); docs ship with code
  - Success: no sentence in services/api/AGENTS.md says the hosted tick has no database
  - Validation: `grep -n "hosted today" services/api/AGENTS.md` returns nothing

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Install per CLAUDE.md if not yet done in this worktree: `uv sync --project services/api` and `npm ci`.
- [ ] Step 5.2: Run project-wide validation with the slice staged: `git -C C:/dev/af-wt/wp0-hosted-jobs-db add -A -- infra scripts docs services/api/AGENTS.md` then `node scripts/check.mjs` (from the worktree root). It must exit 0, including the scripts tests, the infra verify self-test and `node infra/verify.mjs` (Bicep build, `secret wiring ok`, `tick job database wiring ok`, `all checks ok`). Staging is not committing; the main session owns commits.
- [ ] Step 5.3: Negative control: delete the `secretRef: kvDbUrlJobs` env entry (the `name: 'COTRAINING_DATABASE_URL'` object) from `var tickEnv` in `infra/main.bicep`; run `node infra/verify.mjs`; expect exit 1 with `verify: TICK-JOB tickEnv has no COTRAINING_DATABASE_URL secretRef kvDbUrlJobs` and `verify: WIRING missing secretRef for COTRAINING_DATABASE_URL`. Second control: change the tick job's `secrets: tickSecretRefs` back to `vaultSecretRefs`; expect `TICK-JOB tick job: secrets is not tickSecretRefs`. Restore each with `git -C C:/dev/af-wt/wp0-hosted-jobs-db checkout -- infra/main.bicep` (with the slice staged, checkout restores the staged version), then confirm `git diff infra/main.bicep` is empty and `node infra/verify.mjs` prints `all checks ok`. Record both outputs in the changes log.
- [ ] Step 5.4: Secret check: `git -C C:/dev/af-wt/wp0-hosted-jobs-db diff --cached` contains no password, URL with credentials or key value; only vault names. (check.mjs's secret scan covers the staged diff.)
- [ ] Step 5.5: Fix minor issues inline (format, a self-test count); for anything beyond minor, stop, document in the changes log and hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full check passes with the slice staged — Command: `node scripts/check.mjs` (exit 0) — Traces to: task Verification
- The template builds and every verify rule passes, including the new one — Command: `node infra/verify.mjs` prints `verify: tick job database wiring ok` and `verify: all checks ok` — Traces to: research §Selected Approach
- The script and template name the same nine vault names plus the dev passphrase — Command: `node --test scripts/hosting-secrets.test.mjs` — Traces to: user requirement (script creates database-url-jobs); W4 decision 2
- Negative control fails — Command: Step 5.3 edits, then `node infra/verify.mjs` exits 1 with the `TICK-JOB` and `WIRING` lines — Traces to: task Verification
- Moment and media are unchanged — Command: `git -C C:/dev/af-wt/wp0-hosted-jobs-db diff main -- infra/main.bicep` shows no line inside `resource momentJob` or `resource mediaJob` — Traces to: user requirement (only jobs that do database work)
- No cost-bearing field changed — Command: `git -C C:/dev/af-wt/wp0-hosted-jobs-db diff main -- infra/main.bicep | grep -E "^[-+].*(sku|replica|retention|cronExpression|cpu|memory)"` prints nothing — Traces to: user requirement (cost stays as is)
- `apps/` untouched — Command: `git -C C:/dev/af-wt/wp0-hosted-jobs-db diff --name-only main -- apps` prints nothing — Traces to: task File ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The hosted tick runs its database steps — How to verify: David runs DEPLOY.md's steps (script, image, what-if, deploy, migrate), then reads a `caj-cotraining-tick` execution's logs: no failed planning or check-in step — Traces to: task Problem; research §Potential Next Research (unproven hosted facts)
- The what-if shows only the expected change — How to verify: David's `mode: what-if` lists the tick job's new secret reference and env entry and nothing for moment, media, SKUs or schedules — Traces to: user requirement (cost stays as is)

## Testing

Characterisation first: before any edit, run `node infra/verify.mjs` and `node --test scripts/hosting-secrets.test.mjs` on the clean worktree and record that both pass (research measured `all checks ok` at 58b2d7a). They pin the behaviour to preserve: existing wiring counts, the api and migrate references, the secret-literal scans, the dev sign-in default and the name-set equality. The new behaviour is tested by the TICK-JOB self-test cases (good template, tick env without the reference, tick on the shared refs, moment given the tick env, empty template), by the raised wiring count, and by the 9-name assertion. Negative controls: Step 5.3's two template mutations, restored with `git checkout --` and confirmed restored by an empty diff and a green verify (a restore that silently no-ops is checked by the diff). The PowerShell script itself is not executed (it calls `az`); its parse test and the name and URL-shape tests cover it offline.

Why it was not caught: N/A - new work; the gap was a deliberate deferral recorded in W4 5, W6 14 and W7 14, not a missed test.

## Falsifiable Verification

- The tick job carries a `COTRAINING_DATABASE_URL` secretRef to `database-url-jobs`. Fails when: `node infra/verify.mjs` prints `verify: TICK-JOB ...` or `verify: WIRING missing secretRef for COTRAINING_DATABASE_URL`, or exits non-zero.
- Moment and media hold no database access. Fails when: `node infra/verify.mjs` prints `verify: TICK-JOB momentJob: has database access` or the same for `mediaJob`, or the `git diff main` of `main.bicep` shows a changed line in either block.
- The verify rule detects the tick losing its reference (negative control). Fails when: after deleting the tick's database env entry, `node infra/verify.mjs` still exits 0 or prints no `TICK-JOB` line.
- The script creates `database-url-jobs` as `ct_jobs` from `db-password-ct-jobs` and prints only names. Fails when: `node --test scripts/hosting-secrets.test.mjs` fails (name sets differ, a credential-URL-shaped literal appears, or the script does not parse), or `grep -n "ct_jobs" scripts/hosting-secrets.ps1` shows no `$urls` entry with `From = 'db-password-ct-jobs'`.
- Cost is unchanged. Fails when: the cost grep in Success Criteria prints any line.
- The whole slice is green. Fails when: `node scripts/check.mjs` exits non-zero with the slice staged.

## Bug Class and Guard

N/A - new work, not a bug fix; the slice adds a mechanical guard (TICK-JOB) as part of the feature, not under the repeat-threshold rule.

## Risks

- A deploy before the script runs fails the tick revision on the missing `database-url-jobs` reference — Mitigation: DEPLOY.md step 1 and the order sentence; the script is idempotent and a rerun on an existing environment only adds the new URL.
- Before migrate binds `ct_jobs`' password, the tick's database steps fail each beat — Mitigation: the tick logs a failed step by class name and keeps beating (`tick.py:61-62`); DEPLOY.md says to run migrate right after the deploy; recorded in W7 decision 3.
- The tick now opens database connections every execution on B1ms — Mitigation: one job, parallelism 1, as the api already does; recorded in W7 decision 5; a run-once tick is a named follow-up.
- The text-sliced verify check could miss a reference written in another shape (for example the secretRef as a literal `'database-url-jobs'`) — Mitigation: the check names its expected shape in its messages and self-test; the wiring count is a second layer; the implementer writes the template in exactly the checked shape.
- `git checkout --` restore with the slice staged restores the staged version, not main's — Mitigation: intended; Step 5.3 confirms with an empty `git diff` and a green verify.
- Editing `services/api/AGENTS.md` sits at the edge of the slice's ownership — Mitigation: one clause on two lines, docs only, no code; recorded as an assumption and Open Decision 1.

## Open Decisions (resolve before implementing)

Taken unattended on the recommendation (nobody present); David may override each at the plan gate.

- Edit `services/api/AGENTS.md` lines 5 and 24, which would otherwise say the hosted tick is an idle heartbeat? — Recommended: yes, docs only (Step 4.5); leave the code comments in `composition.py` and `tick.py` (no code edit in this slice). Impact if deferred: one AGENTS file states a hosted fact this slice makes false.
- Accept the tick's per-beat database connections on B1ms with no schedule or timeout change? — Recommended: accept and record (W7 decision 5); a run-once tick is a later slice. Impact if deferred: none for cost; the task forbids a schedule change here.
- Change `scripts/hosting-secrets.test.mjs` (the hard-coded `8`), which the task does not list by name? — Recommended: yes; it is the script's own test and must follow the ninth `kv*` name, or `node scripts/check.mjs` fails. Impact if deferred: the check cannot pass.

## Out of Scope

- Deploying, running `scripts/hosting-secrets.ps1`, the image workflow, what-if or migrate — Reason: Bounds (no deploy, no az or gh call); every step is David's (DEPLOY.md).
- A database secret for moment or media — Reason: no database code in `jobs/moment.py` or `jobs/media.py`; least privilege.
- Any SKU, replica, timeout, retention, cpu, memory or schedule change, and a run-once tick — Reason: task ("cost stays as is"); research §Potential Next Research.
- Entra (managed-identity) database authentication — Reason: W4 decision 3's later tightening; a separate slice.
- `services/api` code or comment changes, and a local compose database URL for the tick — Reason: file ownership; compose behaviour is unchanged.
- `apps/` — Reason: file ownership.
- Proving the hosted facts in DEPLOY.md `:35` — Reason: needs David's real run.
