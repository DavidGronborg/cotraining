<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-hosting | agent: review:wp1-identity-hosting -->
# Review: wp1-identity-hosting (hosted API wiring: Key Vault secrets, manual migrate job, identity variables, dev sign-in off)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-identity-hosting-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp1-identity-hosting-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-research.md`
**Reviewed at commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563 plus the staged slice, worktree C:/dev/af-wt/wp1-identity-hosting, branch run/wp1-identity-hosting, repository cotraining
**Review date:** 2026-12-26

## Overall Status

🚫 Blocked

- Critical: 1
- Major: 1
- Minor: 7

The slice's own files are sound and every check passes. The migrate job cannot finish its first run, though. Revision 0001 fails when a PostgreSQL 16 admin that is not a superuser runs it, and that is exactly how the job signs in. I proved this locally with the slice's image. The fix belongs in `services/api/alembic/versions/0001_domain_events.py` and its tests. The task's file ownership excludes those files, so David has to decide where the fix goes (see F-C1). Nothing in this slice deploys, so landing it as it is harms nothing. But DEPLOY.md's hand step 4 would then fail on David's first run.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- **F-C1 (RT1):** The hosted migration fails at revision 0001 when it runs as the non-superuser admin login. Evidence: `services/api/alembic/versions/0001_domain_events.py:175` (`ALTER TABLE domain_events OWNER TO ct_owner`), reached through `infra/main.bicep:614-645` (the migrate job signs in as `database-url-admin`) — Confidence: 85/100
  - Why (checks 4 and 2): An Azure Flexible Server admin has `CREATEROLE` and is not a superuser (W2 decision 6, `docs/DECISIONS.md:166`). On PostgreSQL 16, a role created by a non-superuser `CREATEROLE` role grants its creator ADMIN only, with no SET and no INHERIT (`createrole_self_grant` is empty by default). `ALTER ... OWNER TO` requires the caller to be able to SET ROLE to the new owner. I reproduced this locally against a throwaway `postgres:16` container on localhost, with synthetic placeholder passwords. The admin was a `LOGIN CREATEROLE CREATEDB` role that owned the database `cotraining`. `docker run --entrypoint alembic cotraining:dev upgrade head` ran revision 0001 and stopped with `InsufficientPrivilegeError: must be able to SET ROLE "ct_owner"`. A smaller probe showed a second wall behind the first. Even with the self-grant set, the ownership change then fails with `permission denied for schema public`, because `ct_owner` has no CREATE on `public`. The CREATE TRIGGER and GRANT statements after line 175 would then need the admin to inherit `ct_owner`. The existing test `test_role_setup_runs_as_a_non_superuser_admin` (`services/api/tests/db/test_migration.py:222`) covers only the role statements, not the full upgrade. Compose and pytest run the migration as the superuser, so `check.mjs --full` stays green. The 15 points short of certain cover one gap: Azure's server defaults were not checked, because a cloud read is out of bounds. Even if Azure presets the self-grant, the schema-CREATE wall remains.
  - Recommended action: this is David's decision, because the fix lies outside the slice's file ownership. One option widens this slice's ownership to `services/api/alembic/versions/0001_domain_events.py` and `services/api/tests/db/test_migration.py` in a rework round. When `current_user` is not a superuser, the revision would grant each created role to `current_user` WITH SET and INHERIT, and grant `ct_owner` CREATE on schema `public`, before the ownership changes. A test would run the full `upgrade head` as a `CREATEROLE` non-superuser. Revision 0001 is applied nowhere hosted, so it can still be edited in place (W3 decision 11 sets the same rule for 0002). The other option cuts a fix slice that lands before David runs DEPLOY.md step 4. A dedicated migration role (the tightening in W4 decision 3) would hit the same wall.

### Major

- **F-M1 (RT2):** The password-holder test misses the job-level env. `scripts/deploy-workflow.test.mjs:80` scans only the steps, so a `PG_ADMIN_PASSWORD` added under the job's `env:` (`.github/workflows/deploy.yml:51`) would reach the Migrate step and the test would still pass — Confidence: 90/100
  - Why (test lens, confirmed by reading `steps()` at line 29 and the job `env:` block): The assertion `holders == ['What-if', 'Deploy']` only looks at text that the step parser attributes to a step.
  - Recommended action: also assert that the whole file holds exactly two `secrets.PG_ADMIN_PASSWORD }}` references, and add a planted-mutation negative control.

### Minor

- **F-m1 (RT3):** `.github/workflows/deploy.yml:118`: the poll's `status="$(az ...)"` runs under GitHub's default `bash -e`. One transient CLI error, or an execution that is not visible yet, aborts the step before the summary line is written, instead of retrying — Confidence: 85/100
- **F-m2 (RT4):** `scripts/hosting-secrets.ps1:30`: `PgAdminLogin`, `PgServer` and `Database` repeat main.bicep's values as defaults, and the test does not check them. A changed admin login would silently build a wrong `database-url-admin` — Confidence: 85/100
- **F-m3 (RT5):** `scripts/deploy-workflow.test.mjs:31`: `steps()` recognises only `- name:` or `- uses:` as the first line of a step. A step that starts with `id:` escapes every step assertion — Confidence: 85/100
- **F-m4 (RT6):** `scripts/deploy-workflow.test.mjs:71`: no case in the file shows a planted mutation making its assertion fail. `hosting-secrets.test.mjs` does show one — Confidence: 85/100
- **F-m5 (RT7):** `scripts/hosting-secrets.test.mjs:22`: `valueLeaks` checks one line at a time, and only for the output cmdlets and throw. It misses a bare variable line, the braced form and here-string bodies. The script has none of these today — Confidence: 80/100
- **F-m6 (RT8):** `infra/main.bicep:430`: a deploy fails when a referenced secret is missing from the vault. DEPLOY.md gives the order, but it does not name this failure mode — Confidence: 80/100
- **F-m7 (RT9):** `infra/verify.mjs:134`: the template env scan reads only `name:` entries followed by `value:` or `secretRef:`. A secret with an inline value in a `secrets:` array would not be scanned. This is optional hardening — Confidence: 80/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 156.5, pinned always) picked; security dropped (score 0, no critical path). The lead covered secrets itself: no literal anywhere in the diff, and every secret env entry is a secretRef (verify.mjs re-run green).
Findings log: written

Fact-check of second-opinion claims: every claim in A and B held against the code. The env names match `services/api/cotraining/adapters/auth/config.py:14-24`, `adapters/db/config.py:10` and `entrypoints.py:27`. `alembic.ini:7` resolves `script_location` relative to `/app`. `Dockerfile:37` puts the venv on PATH. The `migrateJobName` output exists. None was dismissed. The fidelity verdict says aligned. That still holds for what the task asked, but F-C1 shows the approved design (the admin login) cannot complete the migration as revision 0001 is written today.

- RT1 | BLOCK | confirmed | - | af-reviewer | lead | services/api/alembic/versions/0001_domain_events.py:175 | Revision 0001 fails as a non-superuser CREATEROLE admin on PG16 (must be able to SET ROLE ct_owner, then no CREATE on schema public); reproduced locally with the slice image
- RT2 | REQUEST_CHANGES | confirmed | - | af-reviewer | test | scripts/deploy-workflow.test.mjs:80 | The password-holder check scans steps only; a PG_ADMIN_PASSWORD in the job-level env would reach the Migrate step and the test still passes
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | .github/workflows/deploy.yml:118 | Under bash -e one transient CLI error in the poll aborts the step before the summary line, instead of retrying
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/hosting-secrets.ps1:30 | Admin login, server and database defaults repeat the template values unchecked; a changed admin login would build a wrong admin URL
- RT5 | SUGGEST | confirmed | - | af-reviewer | test | scripts/deploy-workflow.test.mjs:31 | The step parser drops a step whose first line is not name or uses, so such a step escapes every step assertion
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | scripts/deploy-workflow.test.mjs:71 | No case in the deploy workflow test shows a planted mutation making its assertion fail
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | scripts/hosting-secrets.test.mjs:22 | The value-leak check misses a bare variable line, the braced form and here-string bodies; none occurs in the script today
- RT8 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:430 | A deploy before the secret script fails on the missing vault references; the docs give the order but do not name this failure mode
- RT9 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | infra/verify.mjs:134 | The template env scan reads only name entries with value or secretRef; an inline value in a secrets array would not be scanned
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/hosting-secrets.ps1:169 | The admin URL copies the admin password; after an admin password change the script must run again, and DEPLOY.md does not say so
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | infra/main.bicep:640 | The alembic command, the working directory and the admin rights are unproven offline; the docs list them as facts the first run proves
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | infra/main.bicep:422 | A fresh environment cannot deploy the api before the script, and the script needs a vault an earlier deploy creates
- RT13 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/hosting-secrets.ps1:62 | The random value always fixes its first three characters as upper, lower, digit; negligible entropy cost, a shuffle would avoid it
- RT14 | NOTE | confirmed | - | af-reviewer | test | scripts/hosting-secrets.test.mjs:61 | Idempotency is checked only by line order; nothing asserts that the skip branch writes nothing or that Overwrite validation throws first
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | infra/main.bicep:645 | Three Azure and asyncpg facts are unverified offline and recorded as assumptions for the first runs to prove
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-26/wp1-identity-hosting-changes.md:143 | The plan and research files trip the repository secret scan when staged (false positives); keep them out of the cotraining commit
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DEPLOY.md:30 | The order relies on the vault and the admin password existing from the first deploy; a fresh environment needs a deploy first
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:640 | The migrate job runs the last deployed image tag; an image older than the alembic copy lines fails until a new deploy
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .github/workflows/deploy.yml:136 | The outputs step queries migrateJobName, which main.bicep declares, so the query resolves
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:348 | The URL round trip holds; the api login works only after the first migrate run binds the ct_api password, and the docs order covers that
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:609 | necessity: the migrate job uses the admin login, a test-environment choice David approved on 2026-12-22, to tighten before real users
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:100 | necessity: the event jobs get no database secrets, which fits their current scope
- RT23 | NOTE | confirmed | - | af-reviewer | lead | .rpi-tracking/changes/2026-12-26/wp1-identity-hosting-changes.md:136 | The implementer started Docker Desktop locally, which also restarted three unrelated local compose projects on David's machine
- RT24 | NOTE | confirmed | - | af-reviewer | lead | .rpi-tracking/changes/2026-12-26/wp1-identity-hosting-changes.md:153 | The services/api AGENTS file still describes the manual dev sign-in mapping; DEPLOY.md supersedes it, and the update is left to a follow-up

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The `GET /v1/me` check in DEPLOY.md step 5 assumes the api answers 401 before it touches the database or the key — `docs/DEPLOY.md` step 5 — Confidence: 55/100 — I did not trace the route's dependency order. The dev sign-in call stays the real check.

## Documented Deviations (not findings)

- Scalar `kv*` names instead of a `{ env, secret }` array, and the migrate job's five role entries written out — Rationale: the repository's `generic-assignment` scan rule, and the text-level wiring check (from changes log §Additional or Deviating Changes).
- The planted-literal self-test expects 2 findings — Rationale: both reasons fire on that line, which is intended.
- The passphrase env entry is emitted only when `devSignin` is on and a name is set — Rationale: it matches the secretRef condition.
- The grant hint is also printed on a failed write — Rationale: a read-only vault role can list secrets but not write them.
- DEPLOY.md adds a `GET /v1/me` 401 check as a lighter first sign; DECISIONS gains a twelfth item.
- Docker Desktop was started locally for the image steps and the compose smoke. No cloud contact (RT23).

## Outstanding (not findings)

- Landing: the plan and research artefacts fail the cotraining secret scan when staged (false positives). Commit the slice without them, or David decides an allowlist (changes log §Blockers).
- Manual criteria pending David: the script runs twice (created, then unchanged); what-if lists the job and the references; `mode: migrate` reads Succeeded (it will not until F-C1 is fixed); `POST /v1/auth/dev` with a synthetic address answers a token pair.

## Validation Re-run (if performed)

- `node infra/verify.mjs` — pass (build, build-params, secret-literal scan, template env scan, wiring, dev sign-in and migrate job all ok)
- `node infra/verify.mjs --self-test` — pass
- `node --test scripts/deploy-workflow.test.mjs scripts/hosting-secrets.test.mjs` — pass, 16 of 16; the pwsh parse case ran
- `node scripts/check.mjs --fast` — pass, all 18 steps ok
- Local probe, throwaway `postgres:16` on localhost, synthetic placeholder passwords: `alembic upgrade head` from `cotraining:dev` as a `CREATEROLE` non-superuser owning the database — fail, `must be able to SET ROLE "ct_owner"` (F-C1). The container was stopped and removed.
- Check 1 (plan coverage): every step 0.1 to 7.4 is marked `[x]` in the changes log, and each has its file. Check 2: the research commit equals HEAD (e4b5a902), so there is no citation drift; I spot-checked `0001_domain_events.py:38`, `adapters/db/config.py:10` and `alembic/env.py`. Check 3: follows the repo's CLAUDE.md and infra/AGENTS.md. Check 5: every path is inside the task's file ownership, and services/api is untouched.

## Follow-Up Work

### Deferred from scope (planned)

- Password rotation for the database roles, a dedicated migration role or Entra authentication, and `COTRAINING_FORWARDED_ALLOW_IPS` once the ingress address is known — Source: DECISIONS W4 decisions 3, 4 and 7.

### Discovered during review (new)

- Revision 0001 needs a non-superuser path and a full-upgrade test as a `CREATEROLE` admin — Reason: F-C1, Severity: Critical
- Update services/api/AGENTS.md's dev sign-in sentence — Reason: superseded by DEPLOY.md (RT24), Severity: Minor

## Iteration Path

- 🚫 Blocked → escalate to David: F-C1 needs his decision. Either widen this slice's ownership to revision 0001 and its migration test for a rework round (`/rpi-implement wp1-identity-hosting`), or land this slice and cut a fix slice before he runs DEPLOY.md step 4.
