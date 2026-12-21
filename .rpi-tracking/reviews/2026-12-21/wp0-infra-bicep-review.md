<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: review:wp0-infra-bicep -->
# Review: wp0-infra-bicep (hosted environment Bicep, parameter file, manual OIDC deploy)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp0-infra-bicep-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp0-infra-bicep-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp0-infra-bicep-research.md`
**Reviewed at commit:** a979753e880c549ae4fc044909fd6bc64908a1ee (working tree, slice changes uncommitted), round 2
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

Round 2 is the re-review after rework round 2. Every round 1 finding on the work list (F-M1, F-M2, F-m1 to F-m7) is fixed, and the reviewer checked each fix in the tree. No confirmed BLOCK or REQUEST_CHANGES stands. The team raised five minor hardening points. None of them stops the slice from meeting the task or AC-0.3. They are listed under Minor and carried to Follow-Up for David at the gate. Validation re-ran green: the build and build-params gave 0 diagnostics, the self-test passed 18 of 18, the input guard was checked both ways, `check.mjs` exited 0, and the forbidden files are untouched. Nothing was deployed and no cloud call ran.

Repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp0-infra-bicep`. The repository's rules come from its `CLAUDE.md`, `AGENTS.md` and `infra/AGENTS.md`. The skill texts were read from the platform: rpi-review v1.0.8 `1e94c1dec59a` and rpi-conventions v1.1.11 `e98bc35f780e`, and both match `SKILLS.lock.json`.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None. Both round 1 majors are fixed:
- F-M1 (RT1, RT21): in the compiled JSON, the firewall rule depends on the database and the TLS configuration depends on the firewall rule (`infra/main.bicep:224-258`).
- F-M2 (RT20): `deploy.yml:52-55` lower-cases the owner into `CT_IMAGE`, and `verify.mjs --inputs` refuses an image that is not lower case.

### Minor

These are hardening points. Each one asks for less than a rework round, and none blocks the task's requirements. They are recommended for the next slice that touches these files (see Follow-Up).

- **F-m1 (RT25): the deploy environment has no branch restriction** — `docs/DEPLOY.md:10`, `:14` — Confidence: 85/100. The federated subject is `environment:hosted`. Step 3 creates `hosted` with no deployment-branch policy and no required reviewer, so a manual run from any branch gets the deploy identity's roles. The zero-context reviewer rated this REQUEST_CHANGES; the lead lowers it to Minor. Using it takes write access to the repository, which only David has. No remote exists yet. `main` has no branch protection either, so the environment rule alone would not close the path. Fix: one line in DEPLOY.md step 3 that restricts `hosted` to `main` and, optionally, requires David as reviewer.
- **F-m2 (RT26, RT34): nothing runs the self-test automatically** — `infra/verify.mjs:139`, `.github/workflows/deploy.yml:66` — Confidence: 90/100. `--self-test` is the proof that the secret scan, the warning rule and the input guard still fire, and it runs only by hand. Add a `node infra/verify.mjs --self-test` step to deploy.yml before the input check. `check.mjs` and CI belong to `wp0-ci-secretscan` (W1a decision 7).
- **F-m3 (RT27): verify.mjs exports functions but acts when it loads** — `infra/verify.mjs:55-61`, `:244-283` — Confidence: 85/100. Importing the module parses argv, which exits 2 on a test runner's flags, then spawns Bicep and calls `process.exit`. Nothing imports it today. Either guard the top-level code with an is-main check or drop the exports.
- **F-m4 (RT28): vault secret names are used as Container Apps secret names** — `infra/main.bicep:349` — Confidence: 80/100. Container Apps secret names must be lower-case alphanumerics and `-`, while Key Vault also accepts upper case. A W2 name such as `JwtKey` would pass the build and fail at deploy. W2 can lower-case the name, or verify.mjs can check its shape.
- **F-m5 (RT32, RT33): the zero-warning rule depends on the date and the compiler version** — `infra/bicepconfig.json:13`, `.github/workflows/deploy.yml:64` — Confidence: 80/100. `use-recent-api-versions` flags an API version that is more than 730 days old when a newer one exists, and verify now fails on any warning. `az bicep install` also takes the latest CLI, which brings newer type data. A deploy can therefore start failing with no code change. Pin the Bicep version in deploy.yml, or put the rule in `ALLOWED_WARNINGS` with a DECISIONS entry. The test lens said identity `2024-11-30` is already past the limit. That is true by date, but it does not fire today because 0.43.8 knows no newer stable version (0 diagnostics).

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); the fidelity check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). The lead covered security itself:
- no secret literal and no GUID is in the workflow, DEPLOY.md or the parameter file;
- the password is now step-level env on What-if and Deploy only, and the guard sees only a boolean;
- outputs are names and hosts.
Findings log: written

Round 2 changes the status of rows RT1 to RT24 only; their other fields are unchanged.
- **Fixed, each verified in the tree:** RT1, RT2, RT3, RT4, RT5, RT10, RT11, RT17, RT18, RT19, RT20, RT21 and RT22.
- **RT7 stays confirmed:** warnings now fail verify, but the self-test still runs only by hand (see RT26).

No member raised a BLOCK. The lead fact-checked every second-opinion claim:
- **RT43 is dismissed.** The tick job's `replicaTimeout` is 240 s against a 300 s cron period, so it does not equal the period. A timeout below the period is what keeps two runs from overlapping.
- **RT44 is dismissed** on the same ground as RT23. The vault copy is the only readable copy of a write-only GitHub secret.
- **RT41 is confirmed:** no file in the repository reads `CT_STORAGE_ACCOUNT`, `CT_PG_HOST` or `CT_KEY_VAULT_URI` yet.
- **RT42 is confirmed:** `verify.mjs:130` checks the password flag in both modes.
- **RT39 is confirmed:** `main.bicep:46-48` derives the vault name from the resource group id, and DEPLOY.md:25 covers the retention.

RT25 is recorded at SUGGEST, not the zero-context reviewer's REQUEST_CHANGES, for the reason given under F-m1.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | infra/main.bicep:225 | PostgreSQL TLS configuration, database and firewall rule have no ordering, so ARM writes them in parallel and the flexible server is likely to refuse with ServerIsBusy on the first deploy
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | .github/workflows/deploy.yml:45 | PG_ADMIN_PASSWORD is job-level env, so every step receives it; only the What-if and Deploy steps need it
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | infra/main.dev.bicepparam:15 | An unset password secret yields an empty password that nothing stops before Azure validation at what-if or deploy time
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | .github/workflows/deploy.yml:26 | The image_tag input says never latest, but nothing rejects latest or a malformed tag before sign-in
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | infra/main.dev.bicepparam:18 | The decommission placeholder 2099-01-01 can reach a real deploy, which defeats the 90-day teardown tag
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | infra/main.bicep:244 | The allow-Azure-services rule leaves the admin password and TLS as the only barrier; recorded as W1a decision 3
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:176 | Linter warnings never fail verify, and the self-test runs only by hand
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:74 | The secret-literal scan is line-based and does not parse Bicep; enough for the current file, not a full guarantee
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | infra/main.bicep:371 | No health probes on the api app, so the hosted app uses the default TCP check while local compose uses the health route
- RT10 | SUGGEST | fixed | - | af-reviewer | test | infra/verify.mjs:159 | Warning lines are counted but never fail the check, so the no-unjustified-warnings rule has no failing check
- RT11 | SUGGEST | fixed | - | af-reviewer | test | infra/main.dev.bicepparam:15 | An empty password default passes the scan; add a guard or minLength plus a self-test case
- RT12 | NOTE | confirmed | - | af-reviewer | test | infra/AGENTS.md:40 | verify runs only by hand and in deploy.yml until wp0-ci-secretscan wires it into the check script
- RT13 | NOTE | confirmed | - | af-reviewer | test | infra/verify.mjs:180 | The self-test checks secure-param detection on an in-memory template, not on main.bicep
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | infra/main.bicep:54 | Built-in role definition ids are written from knowledge and confirmed by David in the what-if output (decision 9)
- RT15 | NOTE | confirmed | - | af-crosscheck | fidelity | .github/workflows/deploy.yml:47 | Actions are pinned by major tag, not by commit SHA (decision 8)
- RT16 | NOTE | confirmed | - | af-crosscheck | fidelity | infra/main.bicep:365 | The Log Analytics shared key is read with listKeys at deploy time and stored nowhere (decision 14)
- RT17 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | infra/main.bicep:341 | Vault secrets become Container Apps secrets but no env entry references them; DEPLOY.md overstates what the hook does
- RT18 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | infra/main.dev.bicepparam:15 | An empty password fallback fails late at PostgreSQL or Key Vault; a guard step in deploy.yml would fail it early
- RT19 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | infra/main.bicep:371 | Vault references depend on a role assignment that can lag behind dependsOn; the first deploy with secret names may need a rerun
- RT20 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | .github/workflows/deploy.yml:43 | The image path takes the repository owner in its original case; ghcr references must be lower case, so the pull or the create fails
- RT21 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | infra/main.bicep:225 | The PostgreSQL children have no ordering; the flexible server takes one child operation at a time, so parallel creation commonly fails
- RT22 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | infra/main.dev.bicepparam:12 | The fallbacks owner-not-set, tag-not-set and an empty password let a what-if or deploy proceed with nonsense values
- RT23 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | infra/main.bicep:272 | necessity: the pg-admin-password vault secret has no consumer; dismissed, it is the only readable copy of a write-only GitHub secret
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:54 | Role definition ids from memory; the reviewer recognises all three, and DEPLOY.md step 6 covers the check
- RT25 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DEPLOY.md:10 | The OIDC subject trusts the hosted environment, which has no deployment-branch policy, so a manual run from any branch gets the deploy roles; restrict hosted to main in step 3
- RT26 | SUGGEST | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:139 | No automated step runs the self-test, so a regression in the secret scan, warning rule or input guard would pass the deploy silently
- RT27 | SUGGEST | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:55 | The module exports its checks but parses flags, spawns Bicep and exits at load time, so importing it in a test would end the test process
- RT28 | SUGGEST | confirmed | - | af-reviewer | zero-context | infra/main.bicep:349 | Vault secret names double as Container Apps secret names, which must be lower case; a mixed-case W2 name would pass the build and fail at deploy
- RT29 | NOTE | confirmed | - | af-reviewer | zero-context | infra/main.bicep:237 | The allow-Azure-services firewall rule admits any Azure tenant; password and TLS remain the barrier, as W1a decision 3 records
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:64 | A multi-line decorator between the secure marker and the param line would reset the secure state; latent, not triggered by the template
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | infra/verify.mjs:264 | The no-CLI message lists the lookup order with az first, but the code tries the standalone CLI first; cosmetic
- RT32 | SUGGEST | confirmed | - | af-reviewer | test | infra/bicepconfig.json:13 | The date-based recent-API-versions rule plus a zero-warning verify can fail a later deploy with no code change
- RT33 | SUGGEST | confirmed | - | af-reviewer | test | .github/workflows/deploy.yml:64 | The workflow installs the latest Bicep CLI while the evidence ran on 0.43.8; pin the version so CI runs the same rule set
- RT34 | SUGGEST | confirmed | - | af-reviewer | test | .github/workflows/deploy.yml:66 | No automated path runs the verify self-test; deploy.yml could run it before the real check
- RT35 | NOTE | confirmed | - | af-reviewer | test | .github/workflows/deploy.yml:57 | The guard step wiring is proven only by a local simulation with synthetic values; the first real what-if is the live check
- RT36 | NOTE | confirmed | - | af-crosscheck | fidelity | infra/main.bicep:54 | Built-in role definition ids come from memory; DECISIONS 9 and DEPLOY step 6 tell David to confirm them in the what-if
- RT37 | NOTE | confirmed | - | af-crosscheck | fidelity | .github/workflows/deploy.yml:49 | Actions are pinned by major tag, not by commit SHA, as DECISIONS 8 discloses
- RT38 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:54 | Role ids and pinned API versions were not confirmed offline; the what-if in DEPLOY.md is the real check
- RT39 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:48 | The vault name is derived from the group id and purge protection is on, so recreating the group within retention collides on the name
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/main.bicep:349 | Vault secret references stay inert until W2 adds env entries that use them, consistent with the plan
- RT41 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | infra/main.bicep:329 | No code reads the three CT env names yet; W2 settings must adopt these exact names
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | .github/workflows/deploy.yml:60 | The password-set flag is checked in what-if mode too, so a preview needs the real secret
- RT43 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | infra/main.bicep:439 | Tick job timeout against the 5-minute cron; dismissed, 240 s is below the 300 s period, which prevents overlapping runs
- RT44 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | infra/main.bicep:280 | necessity: the pg-admin-password vault secret has no consumer until W2; dismissed as RT23, it is the only readable copy

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: recorded here, not filed as findings. Anything below 50 is left out.

- The `0.2` GB daily cap on Log Analytics may cut off logs during a busy demo day — `infra/main.bicep:72` — Confidence: 55/100 — it fits the cost target; whether it is too low is a question of usage.

## Re-review 2

Every item on the round 1 work list was checked against the tree:
- **F-M1:** the compiled JSON shows `databases` depending on the server, `firewallRules` depending on `databases/cotraining`, and `configurations` depending on `firewallRules/AllowAllAzureServices`.
- **F-M2:** a lower-case step, and the `IMAGE_REF` check (`verify.mjs:50`).
- **F-m1:** step-level env (`deploy.yml:78-79`, `:88-89`).
- **F-m2, F-m3 and F-m4:** `checkDeployInputs` (`verify.mjs:122-137`), with self-test cases.
- **F-m5:** `unjustifiedWarnings` with an empty `ALLOWED_WARNINGS` (`verify.mjs:45`, `:103-110`, `:234-238`).
- **F-m6 and F-m7:** DEPLOY.md:28-29.
- **Decisions:** W1a decisions 15 to 18 record what was decided.

No change outside the work list was found.

### Re-review 2 status

✅ Complete

## Documented Deviations (not findings)

- `verify.mjs` tries the standalone Bicep CLI first and `az bicep` last — Rationale: the session's permission layer denied `az`, and on Windows `az` is a `.cmd` that needs a shell (W1a decision 11).
- `deploy.yml` adds `az bicep install` and runs verify before sign-in.
- The deploy-input guard is `verify.mjs --inputs` and not an inline shell step — Rationale: this way it has self-test cases (W1a decision 17).
- `@minLength` on `pgAdminPassword` was not used — Rationale: `build-params` must keep passing offline with the variable unset (W1a decision 17).
- Explicit API versions, and a Key Vault reference URL built from the vault name — Rationale: the linter's recent-version rule and BCP182.
- `npm ci --offline --ignore-scripts` created the gitignored `node_modules/` in the worktree so the `contracts` step of `check.mjs` could run. No tracked file changed.

## Outstanding (not findings)

- AC-0.3: the what-if against `rg-cotraining` and the confirmation of the three role definition ids are David's hand steps in `docs/DEPLOY.md`. W1a forbids cloud calls (D6).
- David must decide on purge protection (W1a decision 4) and confirm the B1ms price before the first deploy.
- The YAML shape and triggers of `deploy.yml` get a human check once a remote exists.
- The changes log lists four manual criteria as pending human verification, and they still are.

## Validation Re-run (if performed)

- `node infra/verify.mjs` (standalone Bicep CLI 0.43.8, `~/.azure/bin/bicep.exe`) — pass: build 0 diagnostics, build-params 0 diagnostics, secret-literal scan 0 findings, exit 0
- `node infra/verify.mjs --self-test` — pass, 18 of 18 cases, exit 0
- `--inputs` with synthetic values, mode deploy and the placeholder date — fail as intended, exit 1, 1 problem (the placeholder)
- `--inputs` with synthetic values, mode what-if — pass, exit 0
- `node scripts/check.mjs` — pass, `check: all 7 steps ok (--fast)`, exit 0
- `git diff --stat a979753 -- scripts/check.mjs package.json package-lock.json .github/workflows/ci.yml` — empty
- GUID grep over `.github/`, `docs/DEPLOY.md` and `infra/main.dev.bicepparam` — no match
- `git status --short` — only the eight slice files and `.rpi-tracking/`
- The research commit `a979753` equals HEAD, so no citation has drifted.
- The reviewer did not re-run the planted-secret and planted-warning negative controls on the real files, because this stage may not write those paths. The implementer's before and after hashes are the evidence.

## Follow-Up Work

### Deferred from scope (planned)

- Wire `node infra/verify.mjs` and `--self-test` into `scripts/check.mjs` and CI — Source: W1a decision 7, slice `wp0-ci-secretscan`
- Pin the actions to commit SHAs — Source: W1a decision 8
- Map the W2 secrets to env through `secretRef`, and decide on health probes for the api app — Source: W2 `wp2-event-store-roles`

### Discovered during review (new)

- Restrict the `hosted` environment to `main` in DEPLOY.md step 3 (RT25) — Reason: the OIDC subject trusts the environment, not a branch. Severity: minor
- Run `--self-test` in deploy.yml before the input check (RT26, RT34) — Reason: the guards' proof otherwise runs only by hand. Severity: minor
- Guard verify.mjs's top-level code, or drop the exports (RT27) — Severity: minor
- Lower-case or check the vault secret names before they become Container Apps secret names (RT28), in W2 — Severity: minor
- Pin the Bicep CLI version in deploy.yml, or allow and justify `use-recent-api-versions` (RT32, RT33) — Severity: minor
- Health probes on `ca-cotraining-api` against the `/health` route (RT9) — Severity: note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
