<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: implement:wp0-hosted-jobs-db -->
# Changes: give the hosted tick job its database URL (wp0-hosted-jobs-db)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp0-hosted-jobs-db-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, wf-wave; no pause-per-phase was asked for)
**Repo:** cotraining, worktree `C:/dev/af-wt/wp0-hosted-jobs-db`, branch `run/wp0-hosted-jobs-db`, base 58b2d7a. Commands are the repo's (`CLAUDE.md`: `uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`), not the platform's.

## Summary

The hosted tick job `caj-cotraining-tick` now gets `COTRAINING_DATABASE_URL` by Key Vault `secretRef` to a new vault secret `database-url-jobs`, composed as `ct_jobs` with `db-password-ct-jobs`, through its own `tickSecretRefs` and `tickEnv` in `infra/main.bicep`, mirroring the api's wiring. The moment and media jobs are unchanged: their code has no database work, so they keep no database secret. `scripts/hosting-secrets.ps1` composes the new URL the same way it composes the api's (idempotent, names only). `infra/verify.mjs` requires the database URL reference three times and gains a per-job rule, TICK-JOB, with planted-mutation self-tests, so the negative control named in the task fails exactly on the tick job. DEPLOY.md, `infra/AGENTS.md`, `services/api/AGENTS.md` and a new W7 decisions section (superseding W4 hosting decision 5 for the tick only) record it. Rework round 2 (review `.rpi-tracking/reviews/2026-12-27/wp0-hosted-jobs-db-review.md`) adds a test that pins each database URL to its own role and password and one that ties the URL map to the soft-deleted guard list, widens the TICK-JOB database-access check on the moment and media jobs to the api's and migrate job's references, env and every database-URL or role-password name, and adds planted cases for the tick-env branch and the media job. No SKU, replica, timeout, retention, cpu, memory or schedule change; no deploy, no `az`/`gh` or cloud call, no secret value anywhere.

## Changes

### Added

- `docs/DECISIONS.md` section `## W7 decisions (slice wp0-hosted-jobs-db, 2026-12-27)`: decisions 1-6 (tick gets `database-url-jobs` as `ct_jobs`, superseding W4 hosting decision 5 for the tick; composed by the script; order secrets, image, deploy, migrate; TICK-JOB rule; cost unchanged; what it closes), inserted before `## David's decisions`. Round 2: decision 4 names what counts as database access on the moment and media jobs.

### Modified

- `infra/main.bicep` — `var kvDbUrlJobs = 'database-url-jobs'`; new `tickSecretNames` (`union([kvDbUrlJobs], keyVaultSecretNames)`), `tickSecretRefs`, `tickEnv` (`sharedEnv` + `COTRAINING_DATABASE_URL` `secretRef: kvDbUrlJobs`); the tick job's `secrets:` and `env:` point at them (only those two lines in its block); header and `vaultSecretRefs` comments updated.
- `infra/verify.mjs` — `REQUIRED_SECRET_ENV` `COTRAINING_DATABASE_URL` 2 to 3; new exported `tickJobProblems` (with a `topLevelBlock` helper; folds `\r\n`); main run prints `verify: TICK-JOB <p>` and `verify: tick job database wiring ok|FAIL`; six self-test cases; header comment names WIRING's third reader and TICK-JOB. Round 2: a `DB_ACCESS` pattern for the moment and media blocks (tick, api and migrate refs, names and env, `kvDbUrl*`, `kvRole*`, `database-url-`, `db-password-`, `COTRAINING_DATABASE_URL`, `COTRAINING_DB_PASSWORD_`), a `replaceLast` self-test helper and six more planted cases; header comment.
- `scripts/hosting-secrets.ps1` — `$JobsUrlName = 'database-url-jobs'`; added to `$wanted` (soft-deleted check); third `$urls` entry `@{ User = 'ct_jobs'; From = 'db-password-ct-jobs' }`; header names three URLs; the closing hint names the tick job's references.
- `scripts/hosting-secrets.test.mjs` — the kv-name count 8 to 9 (`'main.bicep declares nine kv* names'`). Round 2: `urlEntries` and `unguardedUrls` helpers and four tests (each URL's role and password; a planted swap to the api role or password; every `$urls` key in `$wanted`; a planted drop from `$wanted`); header comment.
- `docs/DEPLOY.md` — intro names the tick's URL and states the order secrets, image, deploy, migrate with its reasons; step 1 lists the three URLs and the rerun-creates-only-`database-url-jobs` note; step 3's what-if expectation; step 5's tick log check; the "event jobs get no database secret" sentence replaced; the Secrets bullet names the tick job's references.
- `infra/AGENTS.md` — Secrets row (three URLs), Boundaries bullet (which apps get database secrets; TICK-JOB), the `verify.mjs` command comment.
- `services/api/AGENTS.md` — line 5 and line 24: the hosted tick has `database-url-jobs` as `ct_jobs` (docs only; no code or code comment changed).

### Removed

- None.

## Validation

### Characterisation (before any edit, clean worktree at 58b2d7a)

- `node infra/verify.mjs` — pass (`all checks ok`, Bicep CLI 0.43.8, `secret wiring ok (0 missing)`, `migrate job ok`)
- `node --test scripts/hosting-secrets.test.mjs` — pass (12/12)

### Phase 1: Template wiring

- `grep -c "^var kv" infra/main.bicep` — 9
- `git diff -U0 infra/main.bicep` — tick block: only `secrets:` and `env:` lines changed; no hunk in `resource momentJob` (line 742) or `resource mediaJob` (line 798)

### Phase 2: Secrets script and its test

- `node --test scripts/hosting-secrets.test.mjs` — pass (12/12, including the name-set equality, the credential-URL-shape scan and the PowerShell parse test)

### Phase 3: Verify rule

- `node infra/verify.mjs --self-test` — pass; new cases: `tick job wired` 0/0, `tick env without the database secretRef` 1/1, `tick job on the shared refs` 1/1, `tickSecretNames without the jobs URL` 1/1, `moment job given the tick env` 1/1, `no tick job` 6/6; `database URL wired once only` still 1/1
- `node infra/verify.mjs` — pass (`secret wiring ok (0 missing)`, `tick job database wiring ok (0 problem(s))`, `all checks ok`)

### Phase 5: Project-wide validation

- Installed per CLAUDE.md: `uv sync --project services/api` and `npm ci` — exit 0
- Slice staged (`git add -A -- infra scripts docs services/api/AGENTS.md`; staged, not committed), then `node scripts/check.mjs` — **exit 0**, `check: all 18 steps ok (--fast)`: secret scan ok, scripts test ok, infra verify self-test ok, infra verify ok, ruff, mypy, pytest (1523 passed, 184 skipped), scan, contracts, mobile lint/typecheck/test (715 passed), web lint/typecheck/test/build ok
- Negative control 1: removed the `COTRAINING_DATABASE_URL` entry from `var tickEnv` (diff 1+/6-) — `node infra/verify.mjs` exit 1 with `verify: WIRING missing secretRef for COTRAINING_DATABASE_URL` and `verify: TICK-JOB tickEnv has no COTRAINING_DATABASE_URL secretRef kvDbUrlJobs`. Restored with `git checkout -- infra/main.bicep`; `git diff infra/main.bicep` empty.
- Negative control 2: tick job `secrets: tickSecretRefs` back to `vaultSecretRefs` (diff 1+/1-) — exit 1 with `verify: TICK-JOB tick job: secrets is not tickSecretRefs` (3 checks failed: the Bicep build also flags the then-unused `tickSecretRefs`). Restored with `git checkout -- infra/main.bicep`; diff empty; `node infra/verify.mjs` `all checks ok`.
- Cost grep: `git diff main -- infra/main.bicep | grep -E "^[-+].*(sku|replica|retention|cronExpression|cpu|memory)"` — prints nothing
- `apps/`: `git diff --name-only 58b2d7a -- apps` and `git status --short -- apps` — nothing (a diff against the current `main` lists `apps/mobile/*`: that is wp3-mobile-plan, landed on `main` after this worktree's base, not this slice)
- Secret check: the staged diff holds vault names and role names only; no password, credential URL or key value (the repository secret scan over the staged diff is green)

### Rework 2: validation

- `node --test scripts/hosting-secrets.test.mjs` — pass (16/16, four new; PowerShell parse test ran)
- `node infra/verify.mjs --self-test` — pass; new cases `tick job on the shared env` 1/1, `media job given the tick env` 1/1, `moment job given the api refs` 1/1, `media job given the api env` 1/1, `media job given the migrate refs` 1/1, `moment job given a role password` 1/1; every earlier case unchanged
- `node infra/verify.mjs` — pass (`tick job database wiring ok (0 problem(s))`, `all checks ok`): the wider pattern finds nothing in main.bicep's moment and media blocks
- Slice staged (`git add` of the three round-2 files; not committed), then `node scripts/check.mjs` — **exit 0**, `check: all 18 steps ok (--fast)`
- Negative control (task): replaced the tick's `COTRAINING_DATABASE_URL` / `secretRef: kvDbUrlJobs` entry in `var tickEnv` (patch asserted to apply, diff 2+/2-) — `node infra/verify.mjs` exit 1 with `verify: WIRING missing secretRef for COTRAINING_DATABASE_URL` and `verify: TICK-JOB tickEnv has no COTRAINING_DATABASE_URL secretRef kvDbUrlJobs`. Restored with `git checkout -- infra/main.bicep` (to the staged slice version); `git diff infra/main.bicep` empty; `node infra/verify.mjs` exit 0.
- The F-M1 and F-m1 tests were proved failing by in-memory plants inside the tests themselves (the file's existing style); no file was mutated for them.

### Manual verification (pending human)

- The hosted tick runs its database steps — How to verify: David runs DEPLOY.md's steps (script, image, what-if, deploy, migrate), then reads a `caj-cotraining-tick` execution's logs: no failed planning or check-in step — Status: **pending human verification**
- The what-if shows only the expected change — How to verify: David's `mode: what-if` lists the tick job's new secret reference `database-url-jobs` and env entry, and nothing for moment, media, SKUs or schedules — Status: **pending human verification**

## Rework 2

Work list: the review log's open findings (F-M1 major; F-m1 to F-m5 minor). The findings log was read, not edited.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `scripts/hosting-secrets.test.mjs` | `urlEntries` parses the `$urls` block, resolving `$ApiUrlName`/`$JobsUrlName`/`$AdminUrlName`/`$AdminPwName`; a test pins `database-url-jobs` to `ct_jobs` + `db-password-ct-jobs` and `database-url-api` to `ct_api` + `db-password-ct-api` (admin to `$PgAdminLogin` + `pg-admin-password`); an in-memory planted swap of the jobs user and of its password to the api's, and of the api user, is caught |
| F-m1 (RT2) | `scripts/hosting-secrets.test.mjs` | `unguardedUrls` lists `$urls` keys missing from `$wanted`; empty today; a planted drop of `$JobsUrlName` from `$wanted` reports it |
| F-m2 (RT4) | `infra/verify.mjs`, `docs/DECISIONS.md` | moment/media check now uses `DB_ACCESS` (tick, api and migrate refs, names and env, `kvDbUrl*`, `kvRole*`, the two secret-name prefixes, the two env names); self-tests for api refs, api env, migrate refs and a role password; the header comment and W7 decision 4 say what counts |
| F-m3 (RT5) | `infra/verify.mjs` | planted cases `tick job on the shared env` (the `env is not tickEnv` branch) and `media job given the tick env` (via `replaceLast`, so the media block, not the moment block, is mutated) |
| F-m4 (RT13) | none | the review asks no change: TICK-JOB stays text-based, in the migrate-job rule's style |
| F-m5 (RT6) | none beyond F-M1 | closed by F-M1's test |

NOTE items RT7 and RT9 (pre-existing `-Overwrite db-password-ct-jobs` after migrate; the `build_planning_tick` docstring in `services/api/cotraining/composition.py`) were not worked: the review files them as follow-ups, and the docstring is outside this slice's ownership.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `infra/main.bicep` `var kvDbUrlJobs` after `kvDbUrlAdmin` |
| Step 1.2 | `[x]` | `tickSecretNames`, `tickSecretRefs`, `tickEnv` after `migrateSecretRefs` |
| Step 1.3 | `[x]` | tick job `secrets: tickSecretRefs`, `env: tickEnv`; nothing else in the block |
| Step 1.4 | `[x]` | header (`:5-9`, `:14-15`) and `vaultSecretRefs` comment |
| Step 2.1 | `[x]` | `$JobsUrlName` |
| Step 2.2 | `[x]` | `$wanted` includes `$JobsUrlName` |
| Step 2.3 | `[x]` | third `$urls` entry, `ct_jobs` / `db-password-ct-jobs` |
| Step 2.4 | `[x]` | header "three URLs"; closing hint names the tick job's references |
| Step 2.5 | `[x]` | `scripts/hosting-secrets.test.mjs:158` 8 to 9 |
| Step 3.1 | `[x]` | `REQUIRED_SECRET_ENV` 3 and its comment |
| Step 3.2 | `[x]` | `tickJobProblems` (+ `topLevelBlock` helper) |
| Step 3.3 | `[x]` | wired after the migrate-job check |
| Step 3.4 | `[x]` | six self-test cases on a synthetic `tickTpl` |
| Step 3.5 | `[x]` | header comment: WIRING and TICK-JOB |
| Step 4.1 | `[x]` | `docs/DEPLOY.md` intro, steps 1, 3, 5 |
| Step 4.2 | `[x]` | `docs/DEPLOY.md:49` sentence, Secrets bullet |
| Step 4.3 | `[x]` | `docs/DECISIONS.md` new W7 section before `## David's decisions` |
| Step 4.4 | `[x]` | `infra/AGENTS.md` Secrets row, Boundaries bullet, verify comment |
| Step 4.5 | `[x]` | `services/api/AGENTS.md` lines 5 and 24 |
| Step 5.1 | `[x]` | `uv sync`, `npm ci` exit 0 |
| Step 5.2 | `[x]` | `node scripts/check.mjs` exit 0, slice staged |
| Step 5.3 | `[x]` | both negative controls fail as expected; restored, diff empty, verify green |
| Step 5.4 | `[x]` | staged diff holds names only |
| Step 5.5 | `[x]` | no fix needed |
| Rework 2: F-M1, F-m1 (added) | `[x]` | `scripts/hosting-secrets.test.mjs` |
| Rework 2: F-m2, F-m3 (added) | `[x]` | `infra/verify.mjs`, `docs/DECISIONS.md` decision 4 |

## Additional or Deviating Changes

- `tickJobProblems` also refuses `database-url-jobs` (the literal name) in the moment and media blocks, and adds a case `tickSecretNames without the jobs URL`, beyond the plan's listed cases.
  - Reason: a literal name there would be database access the token list otherwise misses; the extra case exercises the `tickSecretNames` rule, which had no self-test in the plan.
  - Trace: Step 3.2, Step 3.4
- The `topLevelBlock` helper ends a block at any top-level `resource|var|param|output|module|func|type` line, not only `resource`/`var`.
  - Reason: a block followed by an `output` or `module` would otherwise run on; same intent as the plan.
  - Trace: Step 3.2
- `infra/AGENTS.md` `verify.mjs` command comment also names "tick job database wiring".
  - Reason: the comment enumerates the checks; docs ship with the code.
  - Trace: Step 4.4
- The script's closing here-string now names the tick job's references in the what-if step.
  - Reason: plan Step 2.4 "if the closing here-string ... lists the URLs"; it listed the api's references.
  - Trace: Step 2.4

- Rework 2: the media-job planted cases use a `replaceLast` helper in `infra/verify.mjs` rather than a second synthetic template.
  - Reason: the synthetic `tickTpl` puts the media block last, so the last `env: sharedEnv` / `secrets: vaultSecretRefs` is the media job's; one helper keeps the cases one line each.
  - Trace: F-m3

## Blockers

None.

## Release Summary

Eight files: `infra/main.bicep`, `infra/verify.mjs`, `infra/AGENTS.md`, `scripts/hosting-secrets.ps1`, `scripts/hosting-secrets.test.mjs`, `docs/DEPLOY.md`, `docs/DECISIONS.md`, `services/api/AGENTS.md` (240 insertions, 28 deletions after rework round 2). No code in `services/api/cotraining/` and nothing in `apps/` changed.

Operator notes (all David's, in this order, per `docs/DEPLOY.md`): run `pwsh -File scripts/hosting-secrets.ps1` first (on the existing environment it creates only `database-url-jobs`); then image, what-if (expect the tick job's new reference and env entry only), deploy, `mode: migrate`. A deploy before the script fails the tick revision on the missing reference. Until migrate has bound `ct_jobs`' password the tick logs failed steps by class name and keeps beating. Cost is unchanged.

Landing note: `main` (b9eac95) has moved past this worktree's base 58b2d7a and added `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)` in `docs/DECISIONS.md`, also before `## David's decisions`; the rebase may conflict there. Keep both sections as they are (no line edited), which the seal reports as `rebased`. No other file this slice changes moved on `main`.
