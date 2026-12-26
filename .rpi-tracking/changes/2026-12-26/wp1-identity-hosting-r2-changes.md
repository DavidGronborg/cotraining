<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-hosting-r2 | agent: implement:wp1-identity-hosting-r2 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp1-identity-hosting-r2 | agent: implement:wp1-identity-hosting-r2 -->
# Changes: wp1-identity-hosting-r2 (round 2: revisions 0001 and 0002 as a non-superuser admin, F-M1, minors)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-identity-hosting-r2-plan.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended, STAGE-INPUT autonomy `pause` has no human present inside the stage)

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-identity-hosting-r2`, branch `run/wp1-identity-hosting-r2`, base HEAD `53f0672`. Commands come from the worktree's `CLAUDE.md`. The rpi skills were read in the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); rpi-conventions there is `v1.1.13 | 67c025802547`, equal to the preloaded copy and to `SKILLS.lock.json`. fabrik-data ran because this change alters revisions 0001 and 0002 (flag `schemaChange`). No Agent tool was available; all work ran in this context.

## Summary

F-C1 is fixed: revisions 0001 and 0002 now complete as a LOGIN CREATEROLE CREATEDB non-superuser that owns the database, which is what the Azure Flexible Server admin is. When `current_user` is not a superuser, 0001 grants the five roles to `current_user WITH SET TRUE, INHERIT TRUE` after the role loop, and both revisions grant `ct_owner` CREATE on `public` just before their `OWNER TO` statements and revoke it right after. The superuser path skips every new block, so its behaviour is unchanged (101 database tests before and after). The new `services/api/tests/db/test_migration_admin.py` runs `upgrade head`, a rerun and `downgrade base` as such an admin, with three in-suite negative controls (one grant line stripped from a copy of the revisions each, guarded against a no-op strip). A manual revert to HEAD's revisions turned the test red with `must be able to SET ROLE "ct_owner"`. F-M1 is fixed in `scripts/deploy-workflow.test.mjs` (job-level and workflow-level env, a total count, planted cases, and a red run with the line planted in the real file), as are RT3 to RT7, RT10, RT17 and RT24. The other minors are recorded in DECISIONS 17 with a reason each. `check.mjs --full --keep-going` passes every step except the secret scan, which fails only on two tracking files that round 1 committed (see Blockers).

## Changes

### Added

- `services/api/tests/db/test_migration_admin.py`: full `upgrade head`, rerun and `downgrade base` as a database-owning LOGIN CREATEROLE CREATEDB non-superuser (`probe_admin_<letters>`, password `support.PLACEHOLDER`, dropped in `finally`), and three parametrized negative controls on stripped copies of `alembic/` plus a test that a strip of an absent line is refused.

### Modified

- `services/api/alembic/versions/0001_domain_events.py`: docstring paragraph (non-superuser path, PG16, in-place edit); `_grant_roles_to_admin_sql()` and the constants `_SCHEMA_CREATE_GRANT`, `_SCHEMA_CREATE_REVOKE`; three `op.execute` lines in `upgrade()`. The downgrade is unchanged.
- `services/api/alembic/versions/0002_identity.py`: docstring paragraph; the two constants as literals (frozen history); two `op.execute` lines around the owner loop.
- `scripts/deploy-workflow.test.mjs`: parsers take the text as an argument; `steps()` starts a step at any `      - <key>:` line (RT5); exported `passwordHolders()` covers the job-level and workflow-level `env:` and counts every reference (F-M1); exported `migrateProblems()` with a new `|| true` rule (RT3) and planted cases for every rule (RT6); planted job-env and extra-step cases (F-M1).
- `.github/workflows/deploy.yml`: the poll's status call ends `-o tsv || true)"` (RT3). One line.
- `scripts/hosting-secrets.test.mjs`: `valueLeaks` also reports a bare value line (or a bare string holding one), the braced `${name}` form and here-string body lines (RT7), with planted cases; `defaultDrift()` compares the script's `PgServer`, `PgAdminLogin` and `Database` defaults with `main.bicep` (RT4), with planted drifts in either file.
- `docs/DEPLOY.md`: a fresh environment needs one deploy before the secret script (RT17, RT12); rerun the script with `-Overwrite database-url-admin` after an admin password change (RT10); the unproven-facts paragraph grows to five facts (the admin owns `cotraining`; Azure accepts the `WITH SET` grant).
- `services/api/AGENTS.md`: the migration sentence names the non-superuser grants and the new test; the dev sign-in enabling paragraph names the four template parameters and `-DevPassphrase` instead of a manual `secretRef` mapping, and points at the existing DEPLOY.md paragraph by its real title (RT24).
- `docs/DECISIONS.md`: round-2 block with decisions 13 to 17 in `## W4 decisions (slice wp1-identity-hosting, 2026-12-26)`.

### Removed

- None.

## Validation

### Phase 0: Set up the worktree

- `uv sync --project services/api` — pass; `npm ci` — pass (npm audit notice only).
- Docker Desktop was already running (other local compose projects up); nothing was restarted (RT23). `docker compose -f infra/compose.yaml up -d --wait postgres` — pass (healthy on 127.0.0.1:4711).
- Characterisation baseline on HEAD's revisions (the edited 0001/0002 were copied to the scratchpad, `git checkout --` restored HEAD's, then the copies were put back and matched by sha256): `uv run --directory services/api pytest tests/db -q` — pass, 101 tests.

### Phase 1: Revisions 0001 and 0002

- `uv run --directory services/api ruff check alembic` — first fail (S608 on the new f-string block), fixed with the file's existing `# noqa: S608` pattern; then pass. `ruff format --check` — pass.
- `uv run --directory services/api pytest tests/db -rs` — pass, 101 passed (same count as the baseline; superuser path unchanged, `test_grants.py` included).
- `git diff` of 0001 and 0002: `upgrade()` gains exactly the five `op.execute` lines below; downgrades untouched.

```
+    op.execute(_grant_roles_to_admin_sql())
+    op.execute(_SCHEMA_CREATE_GRANT)
+    op.execute(_SCHEMA_CREATE_REVOKE)
+    op.execute(_SCHEMA_CREATE_GRANT)
+    op.execute(_SCHEMA_CREATE_REVOKE)
```

### Phase 2: Full-upgrade test and its negative controls

- `uv run --directory services/api pytest tests/db/test_migration_admin.py -rs` — pass, 5 passed (full upgrade/rerun/downgrade; three stripped cases each failing with their message; absent-line strip refused).
- Manual negative control (Step 2.5): fixed revisions copied to the scratchpad (sha256 0001 `3a8743d2…24e4`, 0002 `fec682b8…b127`); `git checkout -- services/api/alembic/versions/0001_domain_events.py services/api/alembic/versions/0002_identity.py`; `pytest tests/db/test_migration_admin.py -k full_upgrade` — **red**: `sqlalchemy.exc.ProgrammingError: (sqlalchemy.dialects.postgresql.asyncpg.ProgrammingError) must be able to SET ROLE "ct_owner"`. Copies put back; sha256 of the restored files `3a8743d2…24e4` and `fec682b8…b127`, equal to the scratch copies; rerun — green.
- `ruff check`, `ruff format --check`, `mypy` (strict, 124 files) — pass after adding `# noqa: S608 - generated letters only` on two queries.

### Phase 3: Deploy workflow test and the poll

- `node --test scripts/deploy-workflow.test.mjs` — pass, 10 tests.
- Each planted Migrate mutation reports exactly its rule (checked by printing `migrateProblems` per plant): secret → "the step reads a secret"; `while true` → "the poll is not bounded"; `-o json` → "the step prints more than the status"; no `|| true` → "one failed status call aborts the poll"; `$RG` in the summary → "summary prints more than name and status".
- F-M1 manual control (Step 3.7): `      PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}` planted under the job's `    env:` in the real `deploy.yml` (after RT3 was applied; the RT3 version was copied aside first) — **red**: "What-if and Deploy stay gated … holders of the password" failed with `actual: { steps: ['What-if','Deploy'], jobEnv: ['      PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}'], total: 3 }`. The RT3 copy was put back; `git diff -- .github/workflows/deploy.yml` shows only the RT3 line.
- `git diff --stat -- .github/workflows/deploy.yml` — 1 line changed.

### Phase 4: Secret-script test

- `node --test scripts/hosting-secrets.test.mjs` — pass, 12 tests (pwsh parse included, not skipped). `valueLeaks` on the real script is empty; each planted form is reported; a clean here-string is not.

### Phase 5: Docs and decisions

- `git diff` of `docs/DEPLOY.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md` — only the planned additions; no other section changed.

### Phase 6: Project-wide validation

- `uv run --directory services/api pytest tests/db -rs` — pass, 106 passed (101 + 5 new), none skipped.
- `node --test scripts/deploy-workflow.test.mjs scripts/hosting-secrets.test.mjs` — pass, 22.
- Staged this slice's nine files only (`git add`, no plan or research file, RT16).
- `node scripts/check.mjs --full` — first refused: the compose project was running (the postgres this stage had started); `docker compose -f infra/compose.yaml down` (no `-v`), then rerun — **fail at the secret scan**, 6 findings, all in `.rpi-tracking/plans/2026-12-26/wp1-identity-hosting-plan.md` and `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-research.md`, which round 1 committed in `53f0672` (none in a staged or edited file of this round). See Blockers.
- `node scripts/check.mjs --full --keep-going`, run 1 — secret scan FAIL (as above) and pytest FAIL: `DROP ROLE ct_owner` refused with "9 objects in database ct_test_…" and then `Key (rolname)=(ct_owner) already exists` errors in `test_trigger.py` setups. Run 2, unchanged tree — every step ok except the secret scan: scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1321 passed), scan, contracts, mobile lint/typecheck/test, web lint/typecheck/test/build, compose smoke (`/health` 200). Then three more `COTRAINING_REQUIRE_DB=1 pytest` runs of the whole suite — all green. Run 1's errors look like a second process creating and dropping the cluster-wide `ct_*` roles on the shared 127.0.0.1:4711 server at the same time: other W4 slices' worktrees exist (`wp2-pact-api`, `wp1-mobile-signin-profile`), and a role created between the downgrade's dependency check and its `DROP ROLE` fits both messages. Not proven; recorded for Review.
- Scope (`git status --short`): the nine slice files, plus the untracked round-2 plan and research. Nothing under `services/api/cotraining/` or `apps/`.

### Manual verification (pending human)

- The F-C1 manual revert run is red, the restore is byte-exact, the rerun is green. How to verify: read Phase 2 above (failure line, the two hash pairs, the green rerun). Status: **pending human verification**.
- The F-M1 real-file plant is red and the restore leaves only the RT3 line in the diff. How to verify: Phase 3 above and `git diff -- .github/workflows/deploy.yml`. Status: **pending human verification**.
- The hosted migrate completes as the Azure admin. How to verify: David's first `mode: migrate` (`docs/DEPLOY.md` step 4); it also proves that the admin owns `cotraining` and that Azure accepts `GRANT … WITH SET TRUE, INHERIT TRUE`. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci` |
| Step 0.2 | `[x]` | postgres up; Docker was already running; baseline 101 passed on HEAD's revisions |
| Step 1.1 | `[x]` | `_grant_roles_to_admin_sql()` in 0001 |
| Step 1.2 | `[x]` | `_SCHEMA_CREATE_GRANT`, `_SCHEMA_CREATE_REVOKE` in 0001 |
| Step 1.3 | `[x]` | three `op.execute` lines in 0001 `upgrade()` |
| Step 1.4 | `[x]` | 0001 docstring |
| Step 1.5 | `[x]` | 0002 constants, two lines, docstring |
| Step 1.6 | `[x]` | 101 passed, same as baseline |
| Step 2.1 | `[x]` | `test_migration_admin.py` helpers; imports `_error_texts`, `_roles_used_elsewhere`, `_rows`, `_superuser` from `test_migration.py` |
| Step 2.2 | `[x]` | `_database_owner_admin()` async context manager; the test asserts the admin role is gone afterwards |
| Step 2.3 | `[x]` | full upgrade, rerun, downgrade test |
| Step 2.4 | `[x]` | three stripped cases plus the absent-line refusal |
| Step 2.5 | `[x]` | manual revert red, restore byte-exact, green |
| Step 3.1 | `[x]` | parsers take the text |
| Step 3.2 | `[x]` | RT5 id-first step |
| Step 3.3 | `[x]` | F-M1 `passwordHolders` |
| Step 3.4 | `[x]` | F-M1 planted job-env and extra-step cases |
| Step 3.5 | `[x]` | RT6 `migrateProblems` and planted cases |
| Step 3.6 | `[x]` | RT3 `|| true` in `deploy.yml` and its rule |
| Step 3.7 | `[x]` | real-file plant red, restored to the RT3 version |
| Step 4.1 | `[x]` | RT4 `defaultDrift` and planted drifts |
| Step 4.2 | `[x]` | RT7 widened `valueLeaks` and planted cases |
| Step 5.1 | `[x]` | DEPLOY.md |
| Step 5.2 | `[x]` | services/api/AGENTS.md |
| Step 5.3 | `[x]` | DECISIONS 13 to 17 |
| Step 6.1 | `[x]` | focused suites green |
| Step 6.2 | `[?]` | `check.mjs --full` red only on the secret scan of two committed round-1 tracking files (Blockers); every other step green with `--keep-going` |
| Step 6.3 | `[x]` | scope matches |
| Step 6.4 | `[x]` | S608 noqa fixes |
| Step 6.5 | `[x]` | the chain-run-1 role race and the scan finding are recorded for Review |

## Additional or Deviating Changes

- `valueLeaks` also reports a line that is only a double-quoted string holding a value variable (PowerShell prints it), beside the bare variable line the plan named.
  - Reason: the same leak class as a bare variable line, one alternative in the same regex.
  - Trace: Step 4.2 (RT7).
- `passwordHolders().jobEnv` also covers a top-level workflow `env:` block, not only the job-level one.
  - Reason: a workflow-level env reaches every step too, the same hole as F-M1.
  - Trace: Step 3.3 (F-M1).
- The Migrate planted cases add one more: a summary line printing another variable (`$RG`).
  - Reason: the summary rule had no planted case otherwise (RT6 asks for one per rule).
  - Trace: Step 3.5.
- `services/api/AGENTS.md`'s dev sign-in paragraph pointed at a DEPLOY.md section title that does not exist ("The identity API's variables and the dev sign-in"); it now names the real paragraph ("The dev sign-in for TestFlight testing").
  - Reason: part of the superseded sentence RT24 replaces.
  - Trace: Step 5.2.
- DECISIONS 17 also records RT14 (left: a behavioural test needs a PowerShell `az` stub) and RT8 (already covered by DEPLOY.md's "First deploy with vault references"), which the plan's Step 5.3 list named only indirectly.
  - Reason: the task says to record every minor left with its reason.
  - Trace: Step 5.3.
- The characterisation baseline ran after the revisions were edited, against HEAD's revisions restored temporarily (sha256-checked restore), not before the first edit.
  - Reason: an ordering slip; the result is the same measurement.
  - Trace: Step 0.2.
- This stage's `check.mjs --full` runs ended with `docker compose … down -v` (the check's own teardown) on compose project `cotraining`, which is shared with `C:/dev/cotraining` and any other worktree using port 4711. The local `cotraining_pgdata` volume (synthetic data only) was removed, and a parallel W4 slice running database tests at that moment would have lost its server.
  - Reason: the task's verification command does this by design (W2 decision 10).
  - Trace: Step 6.2; for David, like RT23.
- No `delivery/<slug>/STATUS.json` was written: this is an external repository with no `delivery/` directory, and STAGE-INPUT names no such file.

## Blockers

- `node scripts/check.mjs --full` cannot exit 0 on this branch. Its secret scan reads the tracked tree, and round 1's commit `53f0672` tracks `.rpi-tracking/plans/2026-12-26/wp1-identity-hosting-plan.md` and `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-research.md`, which have 6 placeholder false positives (review RT16). Both paths are in this stage's `forbid` list, and round 2's own files report nothing. Options: (a) at landing, the main session drops both files from the cotraining commit (`git rm --cached`, keeping them in the platform's records), then reruns `--full`; (b) add path allowlist entries with a reason to `scripts/secret-scan.mjs` (a scanner change outside this slice); (c) accept the run with `--keep-going` evidence. Recommended: (a), which is RT16's own instruction.

## Release Summary

Nine files in the cotraining repository: two migration revisions edited in place (allowed because neither has been applied anywhere hosted; DECISIONS 13), one new database test module, two script test files, one workflow line, and three docs. For an operator: the hosted `mode: migrate` now has the grants the Azure admin needs, provided Azure accepts `GRANT <role> TO <admin> WITH SET TRUE, INHERIT TRUE` and the admin owns `cotraining`. David's first `mode: migrate` proves both, and a failure rolls back in one transaction. The revisions require PostgreSQL 16 on the non-superuser path; compose and Azure both run 16. Nothing was deployed, no cloud, `az` or `gh` call was made, and no secret was written. Before landing, drop the round-1 plan and research files from the commit (Blockers) and rerun `check.mjs --full`.
