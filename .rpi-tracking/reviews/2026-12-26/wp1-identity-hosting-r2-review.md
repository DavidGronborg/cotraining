<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-hosting-r2 | agent: review:wp1-identity-hosting-r2 -->
# Review: wp1-identity-hosting-r2 (round 2 of wp1-identity-hosting: migrations as the non-superuser admin, F-M1, minors)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-identity-hosting-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp1-identity-hosting-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-r2-research.md`
**Reviewed at commit:** 53f0672d4dbafed6c1a11c101d39f8a02984e46a (plus the staged round-2 files, working tree of C:/dev/af-wt/wp1-identity-hosting-r2)
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

Repository: the external repository C:/dev/cotraining, worktree C:/dev/af-wt/wp1-identity-hosting-r2, branch run/wp1-identity-hosting-r2. Commands come from the worktree's CLAUDE.md and services/api/AGENTS.md; the rpi skills and SKILLS.lock.json were read in the platform. Loaded skill headers: rpi-review v1.0.8 | 1e94c1dec59a, rpi-conventions v1.1.13 | 67c025802547 (both equal to the lock). No Agent tool: all checks ran in this context.

F-C1 is fixed and I reproduced its negative control myself: with HEAD's revisions 0001 and 0002 written back, the full-upgrade admin test fails with must be able to SET ROLE ct_owner; restored from the index, both files hash to the STAGE-INPUT values and the test is green. F-M1 is fixed, and a plant in a workflow-level env block is reported by the new check. The one unmet verification, check.mjs --full exiting 0, fails only on the secret scan of two round-1 tracking files committed in 53f0672, a documented blocker whose fix is a landing step (RT5, Outstanding).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- **F-m1 (RT1):** the password-reference regex matches one spelling only — scripts/deploy-workflow.test.mjs:17 — Confidence: 90/100. I confirmed in memory that a workflow-level env entry written with the bracket form secrets['PG_ADMIN_PASSWORD'] gives jobEnv empty and total 2, so it passes the check. GitHub accepts that form. Match on secrets and the name, whatever the spacing or bracket form.
- **F-m2 (RT2):** the workflow-level env branch of passwordHolders has no planted case — scripts/deploy-workflow.test.mjs:73 — Confidence: 90/100. The branch works (my in-memory plant of a top-level env entry was reported, total 3), but only the job-level entry and an extra step are planted, so a regression in the workflow-level branch would pass.
- **F-m3 (RT3):** the strip-guard test is skipped when Postgres is unreachable — services/api/tests/db/test_migration_admin.py:176 — Confidence: 85/100. The autouse fixture in services/api/tests/db/conftest.py:48-51 skips every test in the directory. Under check.mjs --full COTRAINING_REQUIRE_DB=1 is set, so it runs there; only a database-less run loses it.
- **F-m4 (RT4):** no control pins INHERIT TRUE — services/api/tests/db/test_migration_admin.py:144 — Confidence: 80/100. The docstring at 0001_domain_events.py:158 says INHERIT is what lets the admin create the triggers and grants after the ownership change; the controls strip whole lines, so a regression to INHERIT FALSE is not shown to fail.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 145, pinned always) picked; security dropped (score 0, no critical path)
Findings log: written

The fidelity check's one unmet requirement (check.mjs --full exit 0) is re-verified below as RT5: I ran scripts/secret-scan.mjs and its 6 findings are all in .rpi-tracking/plans/2026-12-26/wp1-identity-hosting-plan.md and .rpi-tracking/research/2026-12-26/wp1-identity-hosting-research.md, committed in 53f0672, and are placeholders, not secrets. No staged round-2 file is reported. The fix is to leave those two files out of the cotraining commit at landing, which is the main session's step, so it is deferred as deploy-step. Second opinion B's SUGGEST on a precheck for roles created by another login is dismissed (RT9): on such a role the upgrade stops earlier, in the password step at 0001_domain_events.py:143-152, with a message that names the role, not with a generic grant error.

- RT1 | SUGGEST | confirmed | - | af-reviewer | test | scripts/deploy-workflow.test.mjs:17 | PASSWORD_REF matches one spelling; the bracket form slips past the holder check and the total count, confirmed in memory
- RT2 | SUGGEST | confirmed | - | af-reviewer | test | scripts/deploy-workflow.test.mjs:73 | The workflow-level env branch of passwordHolders has no planted negative control; only the job-level entry and an extra step are planted
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_migration_admin.py:176 | The absent-line strip test needs no database yet the directory conftest skips it when Postgres is unreachable
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/tests/db/test_migration_admin.py:144 | No negative control shows that INHERIT TRUE, as opposed to SET TRUE, is needed, though the revision docstring claims it
- RT5 | REQUEST_CHANGES | deferred | deploy-step | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-26/wp1-identity-hosting-r2-changes.md:1 | The full check does not exit 0: the secret scan fails on two round-1 tracking files committed in 53f0672; the fix is leaving them out at landing
- RT6 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0001_domain_events.py:227 | Verified only locally; Azure accepting the WITH SET grant is pending the first hosted migrate
- RT7 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/tests/db/test_migration_admin.py:1 | Full-chain run 1 hit a cluster-wide role race against other worktrees on the shared server; not proven, worth watching
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:191 | The schema CREATE revoke is unconditional, so a CREATE that ct_owner held before the migration would be dropped; same in 0002
- RT9 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0001_domain_events.py:155 | A role made by another login fails earlier in the password step with a role-named message, not with a generic grant error
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:211 | The non-superuser path leaves membership rows of all five roles for the admin, a lasting difference from the superuser path; not a bypass
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | .github/workflows/deploy.yml:119 | With or-true a persistently failing status call polls the full 72 rounds before the step fails; latency only
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DEPLOY.md:35 | Two facts stay untestable offline: the admin owns the database and Azure accepts the grant; the first migrate shows a failure visibly
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0001_domain_events.py:164 | The WITH SET grant syntax needs PostgreSQL 16; the docstring says so and the superuser path skips it
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/tests/db/test_migration_admin.py:155 | The controls match PostgreSQL 16 error wording; a later server version could change it without a regression
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0002_identity.py:12 | Revision 0002 relies on 0001 having granted SET and INHERIT to the same admin; recorded as decision 15
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0002_identity.py:132 | No test covers a different admin upgrading from 0001 to 0002; the dependency is documented, not asserted
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/tests/db/test_migration_admin.py:176 | necessity: the absent-line refusal test repeats the assertion the strip helper already makes inside the parametrized controls

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Role race on the shared test server — services/api/tests/db/test_migration_admin.py:1 — Confidence: 60/100 — the changes log's run 1 errors fit a second worktree creating and dropping ct roles on 127.0.0.1:4711; my db run (106 tests, COTRAINING_REQUIRE_DB=1) was green, so not reproduced.
- The round-2 plan and research files are untracked and not yet scanned by the committed-tree scan — .rpi-tracking/research/2026-12-26/wp1-identity-hosting-r2-research.md — Confidence: 50/100 — a grep for the URL-credential pattern found nothing, but the scan runs only once they are tracked; leave them out of the cotraining commit with the round-1 pair.

## Documented Deviations (not findings)

- valueLeaks also reports a quoted-string line holding a value variable — Rationale: the same leak class as a bare variable line (changes log, Step 4.2).
- passwordHolders also covers a workflow-level env block — Rationale: it reaches every step, the same hole as F-M1 (Step 3.3).
- One more Migrate plant, a summary line printing another variable — Rationale: the summary rule had no plant otherwise (Step 3.5).
- services/api/AGENTS.md points at the real DEPLOY.md paragraph title — Rationale: part of the superseded sentence RT24 replaces (Step 5.2).
- DECISIONS 17 also records RT8 and RT14 — Rationale: the task asks for every minor left with its reason (Step 5.3).
- The characterisation baseline ran against HEAD's revisions restored temporarily, after the edit — Rationale: an ordering slip, same measurement (Step 0.2).
- check.mjs --full ended with its own compose teardown on the shared compose project cotraining, removing the local synthetic volume — Rationale: the verification command does this by design (W2 decision 10); for David.
- The test file is named test_migration_admin.py rather than the research's test_migration_nonsuperuser.py — the task allows a new file under services/api/tests/db/.

## Outstanding (not findings)

- check.mjs --full does not exit 0 on this branch: the secret scan fails on the two round-1 tracking files committed in 53f0672 (RT5) — from changes log §Blockers. At landing, leave both out of the cotraining commit (git rm --cached, keeping them in the platform's records), then rerun check.mjs --full before the merge.
- The F-C1 manual revert run and the F-M1 real-file plant — from changes log §Manual verification. I repeated the F-C1 revert myself (red with the SET ROLE message, restore hash-exact, green); the F-M1 real-file plant I checked in memory only.
- The hosted migrate completing as the Azure admin, which also proves the admin owns cotraining and that Azure accepts the WITH SET grant — David's first mode: migrate (docs/DEPLOY.md step 4).

## Validation Re-run (if performed)

- `docker compose -f infra/compose.yaml up -d --wait postgres` — pass (I took it down again afterwards, without -v)
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q -rs` — pass, nothing skipped
- F-C1 negative control: HEAD's 0001 and 0002 written back, `pytest tests/db/test_migration_admin.py -k full_upgrade` — fail as expected (must be able to SET ROLE ct_owner); `git checkout --` from the index, hashes 2538840d and f5bfbb8a equal STAGE-INPUT's; `pytest tests/db/test_migration_admin.py` — pass, 5
- `node --test scripts/deploy-workflow.test.mjs scripts/hosting-secrets.test.mjs` — pass, 22 of 22
- In-memory plants on passwordHolders: a workflow-level env entry is reported (total 3); the bracket form is not (RT1)
- `uv run --directory services/api ruff check .`, `ruff format --check .`, `mypy` — pass (124 source files)
- `node infra/verify.mjs` — pass
- `node scripts/secret-scan.mjs` — fail, 6 findings, all in the two round-1 tracking files (RT5)
- `node scripts/check.mjs --full` — not re-run: its teardown runs compose down -v on the compose project shared with other worktrees; the changes log's run 2 with --keep-going is the evidence for the mobile, web and smoke steps

## Follow-Up Work

### Deferred from scope (planned)

- RT9 of round 1 (verify.mjs scan of inline secrets values), RT13 (shuffle), RT14 (az stub test), RT11, RT15, RT18, RT20, RT21, RT22 — Source: plan §Out of Scope and DECISIONS 17.
- A dedicated migration role or Entra login — Source: plan §Out of Scope (W4 decision 3).

### Discovered during review (new)

- F-m1 to F-m4 (RT1 to RT4): test hardening, cheap, for the next touch of these files — Reason: surfaced by the test lens and the zero-context reviewer, Severity: minor.
- A secret-scan allowlist or a tracking-dir rule for placeholders in RPI artefacts committed to cotraining — Reason: RT5 recurs whenever plan or research files are committed there, Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
