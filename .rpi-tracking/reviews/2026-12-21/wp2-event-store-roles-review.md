<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: review:wp2-event-store-roles -->
# Review: wp2-event-store-roles (Alembic base, domain_events with its trigger, ct_* roles, one-event-per-command helper)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp2-event-store-roles-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-research.md`
**Reviewed at commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4 (worktree C:/dev/af-wt/wp2-event-store-roles of C:/dev/cotraining, branch run/wp2-event-store-roles, uncommitted slice changes, round 2 after rework)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4 (one of them deferred as a deploy step)

Round 2 verdict. Every round-1 finding the rework took on is fixed, and this round verified each fix against the code and an independent test rerun (RT1 to RT5, RT9, RT11 to RT14, RT20, RT23, RT24, RT27, RT28). The major finding, RT1, is closed: revision 0001 imports nothing from `cotraining`, and the rerun negative control shows a widened matrix now fails the grant-matrix test. This round found no new critical or major finding. Four minor rows remain. The one David should know about before a hosted migration is RT29. Revision 0001 still cannot be run end to end by a CREATEROLE admin that is not a superuser, because `ALTER ... OWNER TO ct_owner` needs SET on ct_owner on PostgreSQL 16. I reproduced the failure, and the whole transaction rolled back. DECISIONS W2 decision 6 and services/api/AGENTS.md:49 say that admin can run the revision. The fix belongs with the hosted migration step that W2 decision 12 defers, so the row is deferred (`deploy-step`). It is not a rework item for this local-only slice.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None open. Round 1's F-M1 (RT1) is fixed and was verified in round 2 (see Re-review 2).

### Minor

- **F-m11 (RT29, deferred: deploy-step): A CREATEROLE admin that is not a superuser cannot run revision 0001 end to end** — `services/api/alembic/versions/0001_domain_events.py:175` (and :178) — Confidence: 100/100. Reproduced on a throwaway postgres:16.16. Role `rv_admin` has LOGIN and CREATEROLE and owns database `rv_db`. `alembic upgrade head` as rv_admin passes the role setup and then fails with `must be able to SET ROLE "ct_owner"`. Afterwards there are 0 `ct_*` roles and no table, so the transaction rolled back. DECISIONS W2 decision 6 ("an admin that is not a superuser ... can run it") and services/api/AGENTS.md:49 ("hosted, an admin login with CREATEROLE") overstate what works, and so does research assumption A3. The fix goes with the hosted migration step (W2 decision 12): grant the admin SET on ct_owner before the ownership change, or set `createrole_self_grant`, add a test that runs the whole upgrade as such an admin, and correct both documents.
- **F-m12 (RT30): Role setup does not narrow REPLICATION or the memberships of a role that already exists** — `services/api/alembic/versions/0001_domain_events.py:125` — Confidence: 90/100. `_ensure_role_sql` checks rolcanlogin, rolsuper, rolcreatedb, rolcreaterole and rolbypassrls, but not rolreplication or pg_auth_members. A `ct_*` role that already exists with REPLICATION or a wide membership keeps it.
- **F-m13 (RT33): If `begin()` raises, `SqlUnitOfWork.__aenter__` leaks the connection it opened** — `services/api/cotraining/adapters/db/uow.py:47` — Confidence: 90/100. `async with` does not call `__aexit__` when `__aenter__` raises, so the connection from line 46 is never closed.
- **F-m14 (RT37): The test of the downgrade's role drop degrades to a tautology on a shared server** — `services/api/tests/db/test_migration.py:133` — Confidence: 85/100. `kept` is computed from the same server. When another database uses the roles, `kept` holds all five and the test passes without anything being dropped. Negative control (f) shows the test fails on an unshared server. Asserting that `kept` is empty under COTRAINING_REQUIRE_DB=1 would close the gap.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test score 0 pinned always (ran); security dropped (no critical path)
Findings log: written

Round 2. Rows RT1 to RT28 are round 1's: their reviewer, lens, citation and summary are unchanged, and only the status changed where this round verified a fix. The lead re-verified each fix: by reading the code, by rerunning the suite (201 passed with COTRAINING_REQUIRE_DB=1 on a throwaway postgres:16.16), and with the probe below. The probe shows RT3's attribute fix holds: a CREATEROLE non-superuser got through the role setup. RT6, RT7, RT8, RT10, RT15 to RT19 stay confirmed NOTE rows; their causes are documented or unchanged. Round 2 raised no BLOCK, so none needed re-verifying. Changes to the members' severities and citations: the zero-context reviewer rated RT29 REQUEST_CHANGES with necessity set. It is not a necessity option. It is filed as SUGGEST, consistent with round 1's RT3 on the same admin path, and deferred as a deploy step. RT36's citation is corrected from events.py:292 to events.py:74, because the file has 95 lines. RT44's citation gains the services/api prefix. Dismissed after fact-check: RT42, because SqlUnitOfWork.connection is read by append at uow.py:64, so it is not unused; RT43, because the view's counters back the swallowed-refusal guard at events.py:84, which test_handler_swallowing_the_append_refusal_still_fails covers. A narrower Protocol would give only a static guarantee. Duplicates kept as their own rows: RT49 repeats RT16 and RT50 repeats RT18 (test lens, still open). The test lens again got an empty lensFiles (RT39, a tooling note) and reviewed the test files from team.files.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:142 | Revision 0001 grants from live GRANTS and ALL_ROLES, so later edits change it on new databases only and the grant-matrix test cannot catch a widened matrix
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/grants.py:29 | Table-level INSERT lets ct_api and ct_jobs set seq with OVERRIDING SYSTEM VALUE, reproduced; grant INSERT on the non-seq columns only
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:98 | ALTER ROLE naming NOSUPERUSER, NOCREATEDB or NOBYPASSRLS fails for a non-superuser CREATEROLE admin, reproduced on postgres 16
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:104 | A failing dynamic ALTER ROLE PASSWORD returns the password literal in the plpgsql error context, reproduced with a synthetic value
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/tests/db/test_uow.py:87 | The second-append DB test never writes a first row, and no test covers a handler that swallows EventCountError
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/events.py:81 | The handler view has no connection, so no handler can write projections in the command transaction yet; DECISIONS 11 defers this
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/pyproject.toml:44 | mypy files leave out alembic, so the migration holding the trigger, role and grant logic is never type-checked
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:179 | The downgrade also drops a ct role that existed before the upgrade and was only adopted by it
- RT9 | NOTE | fixed | - | af-reviewer | zero-context | services/api/AGENTS.md:49 | The docs say the owner login may run migrations, but ct_owner is NOCREATEROLE and cannot run 0001
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/events.py:91 | A rollback that raises inside the except block replaces the original exception, which survives only as context
- RT11 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_migration.py:88 | No test asserts that the downgrade drops the roles; the session migrated_db keeps them alive, and only the hand round trip shows the drop
- RT12 | SUGGEST | fixed | - | af-reviewer | test | services/api/alembic/versions/0001_domain_events.py:47 | The trigger guard against ct_erasure changing seq, pact_id, type or occurred_at is never exercised, because column grants refuse first
- RT13 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_trigger.py:148 | The erasure other-columns test passes on a privilege error with the same SQLSTATE, so it does not show what its name claims
- RT14 | SUGGEST | fixed | - | af-reviewer | test | scripts/check.mjs:125 | Every worktree shares compose project cotraining and port 4711, so one run's down -v can stop a sibling's database
- RT15 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_trigger.py:107 | The TRUNCATE trigger has no negative control of its own
- RT16 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/fakes.py:59 | FakeUnitOfWork marks itself rolled back on exit, so the unit tests cannot detect a missing explicit rollback
- RT17 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_events.py:74 | No unit test covers a handler calling rollback itself; only commit is tested
- RT18 | NOTE | confirmed | - | af-reviewer | test | scripts/check.mjs:101 | The new check.mjs full-mode behaviour has no scripts test; the only evidence is the manual runs
- RT19 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/conftest.py:47 | Under the fast check the DB tests skip when Postgres is down, so a slice that is green on fast may never have run them
- RT20 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/events.py:3 | The docstring says projection writes share the transaction, but the handler view gives no write access
- RT21 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0001_domain_events.py:127 | The owner can disable the trigger; DECISIONS W2 item 12 already records it
- RT22 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | scripts/check.mjs:95 | The require-db variable reaches the steps, because spawnSync without an env option reads process.env when each step runs
- RT23 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/events.py:3 | The handler cannot reach the projection connection; this is a documented deferral, so the docstring claim must be corrected
- RT24 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/ports.py:34 | The UnitOfWork port has no accessor for projection writes; name the slice that adds one
- RT25 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0001_domain_events.py:158 | necessity: the conditional role drop is plan decision D4 and lets a single-database round trip end empty
- RT26 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0001_domain_events.py:30 | Append-only does not hold against the owner; DECISIONS W2 item 12 already records it
- RT27 | NOTE | fixed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-21/wp2-event-store-roles-changes.md:174 | The plan's matrix negative control did not behave as written, because the migration grants from the matrix; see RT1
- RT28 | NOTE | fixed | - | af-crosscheck | fidelity | scripts/check.mjs:95 | The postgres-up step is built at module load even in fast mode; it runs only in full mode, so this is harmless
- RT29 | SUGGEST | deferred | deploy-step | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:175 | OWNER TO ct_owner needs SET on ct_owner, so a CREATEROLE non-superuser admin cannot run 0001 end to end, reproduced; DECISIONS 6 and AGENTS.md say it can
- RT30 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:125 | Role setup does not narrow REPLICATION or the existing memberships of a pre-existing ct role
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:67 | The trigger lets ct_erasure set actor_id to any value, not only null or a tombstone; payload redaction works on top-level keys only
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:155 | The bound password can reach server logs when statement or duration logging is on; the hosted runbook should keep it off during the migration
- RT33 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/uow.py:47 | If begin raises after connect, the open connection leaks, because aexit never runs when aenter raises
- RT34 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/check.mjs:121 | With full and keep-going, a refused postgres up still runs the DB tests with the require-db flag against another run's Postgres
- RT35 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0001_domain_events.py:218 | The downgrade keep check counts dependencies in every database, while its notice and the test predicate say another database only
- RT36 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/events.py:74 | The handler is typed as receiving a UnitOfWork but gets a view that can neither read nor write
- RT37 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_migration.py:133 | The drop test passes without a drop when another database uses the roles; assert nothing is kept under the require-db flag
- RT38 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_migration.py:250 | The cannot-narrow test accepts any DBAPIError with no SQLSTATE or message check
- RT39 | NOTE | confirmed | - | af-reviewer | test | - | Tooling gap: the test lens globs match no pytest file named test_x.py, so lensFiles was empty for a slice whose evidence is all pytest
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/alembic/versions/0001_domain_events.py:67 | The trigger lets ct_erasure change actor_id to any value and drop or null any payload key; DECISIONS 5 leaves the key rule to WP9
- RT41 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/check.mjs:101 | Full refuses to start when project cotraining already runs, so parallel slices and a hand-started stack see a refusal, as DECISIONS 10 intends
- RT42 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/uow.py:46 | necessity: the connection property is documented for projection adapters that do not exist yet and nothing reads it
- RT43 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/events.py:45 | necessity: the handler view counters only raise on misuse; a narrower handler Protocol would give the same guarantee with less code
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0001_domain_events.py:60 | The trigger lets ct_erasure drop or null any payload key and set any actor_id; ADR-05 names only PERSONAL_KEYS, documented as W2 decision 5
- RT45 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0001_domain_events.py:176 | The downgrade role-drop logic is the least exercised path; the keep-role branch has no test of its own
- RT46 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/events.py:5 | AC-X2 projection writes in the same transaction have no path yet; the docstring and W2 decision 11 defer them to wp1-identity-api
- RT47 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/check.mjs:85 | check.mjs was edited although the task discourages it; the change is limited to full mode and its reason is DECISIONS 10
- RT48 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/alembic/versions/0001_domain_events.py:17 | Revision 0001 uses its own literals for roles and grants, and a test compares them with the grants matrix, so drift fails that test
- RT49 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/fakes.py:59 | Still open from round 1: the fake marks itself rolled back on exit, and no test has a handler calling rollback itself
- RT50 | NOTE | confirmed | - | af-reviewer | test | scripts/check.mjs:110 | The new full-mode stack guard has only a manual control and no scripts test; the keep-going smoke skip was read, not run

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Root CLAUDE.md does not mention the new `--full` behaviour — `CLAUDE.md:39` — Confidence: 65/100 — Its Commands line still says "verify + compose smoke". services/api/AGENTS.md and the check.mjs header carry the new behaviour (carried from round 1).

## Documented Deviations (not findings)

- Round 2: `migrated_db` is module-scoped, so the downgrade's role drop can run inside the suite. Each DB module migrates its own database.
- Round 2: the role tests use probe roles `probe_role_<letters>`, because roles are cluster-wide and other tests read every `ct_%` role.
- Round 2: the trigger's payload message names `current_user`, to keep the line under 100 columns. In that branch the user is always ct_erasure.
- Round 2: the `OWNER` docstring in `roles.py` no longer says the owner runs migrations (RT9).
- Round 1 deviations, unchanged: helpers in `tests/db/support.py`; the handler view refuses append, commit and rollback; grants are compared through the catalogs; `alembic.ini` path settings; the payload-object CHECK and the function REVOKE; the `scripts/check.mjs` change, with its reason in DECISIONS 10.

## Outstanding (not findings)

- The trigger function's `ct_erasure` branch against ADR-05 and the D3 split: pending human verification (changes log, Manual verification).
- Whether David accepts the `check.mjs` change and its reason (DECISIONS 10), including round 2's refusal of a stack that is already running: pending human verification.
- A read-through of the new `services/api/AGENTS.md` commands and variables: pending human verification. RT29 shows that line 49's hosted-admin sentence is inaccurate.

## Validation Re-run (if performed)

Run by the lead in the worktree. `--full` was not re-run: it uses the shared compose project `cotraining`, which sibling W2 worktrees may hold. The DB suite ran against a throwaway `postgres:16.16` container on 127.0.0.1:47721, which was stopped afterwards with no `ct_test_*` database and no `ct_*` or probe role left.

- `COTRAINING_TEST_DB_PORT=47721 COTRAINING_REQUIRE_DB=1 uv run --frozen pytest -q` (services/api): pass, 201 tests, none skipped
- `uv run --frozen ruff check`: pass
- `uv run --frozen ruff format --check`: pass (49 files)
- `uv run --frozen mypy`: pass (46 source files)
- `uv lock --check`: pass
- `uv run --frozen python -m tools.scan`: pass (clean)
- `node scripts/secret-scan.mjs`: pass (137 files, 0 findings)
- Probe (RT29): `alembic upgrade head` as rv_admin (LOGIN CREATEROLE, non-superuser, owner of database rv_db) failed with `must be able to SET ROLE "ct_owner"` after the role setup; afterwards there were 0 `ct_*` roles and no table (rolled back)
- `node scripts/check.mjs --full`: not re-run, for the reason above. The implementer's round-2 run is at changes log line 124 (201 passed, all 16 steps ok)

## Re-review 2

Plan coverage: every step from 1.0 to 7.5 and the added Rework 2 row are `[x]` in the changes log's Plan step status. Each of the 11 round-1 work items maps to files in the Rework 2 table. Research fidelity: HEAD is still 50b18a6, the research commit, so no citation can have drifted. The rework keeps the selected approach. Making revision 0001 frozen history is a correction under the project's migration convention, not a new pattern. Convention: ruff, format and mypy are green. DECISIONS 6, 8 and 10 and services/api/AGENTS.md were updated with the code, apart from RT29's overstatement. Validation: rerun independently (above), and the round-2 negative controls (b) to (f) are recorded with their red results at changes log lines 116 to 121. Scope: the only new file is `services/api/tests/test_alembic_revisions.py`, under owned paths. Nothing under `domain/`, `packages/`, `apps/` or `.github/` changed. Fidelity: aligned.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- A hosted migration step, and copying `alembic/` into the image. Source: plan Out of Scope; DECISIONS 12. It must carry RT29's fix: SET on ct_owner for the admin, or `createrole_self_grant`, a test that runs the whole upgrade as a CREATEROLE non-superuser, and corrected wording in DECISIONS 6 and services/api/AGENTS.md:49. RT32's log setting belongs in its runbook too.
- `PERSONAL_KEYS` and the real erasure command (WP9). Source: plan Out of Scope; research D3. RT31, RT40 and RT44 note that the trigger does not limit which keys or actor values ct_erasure may change.
- Compose project isolation per worktree. Source: research Potential Next Research; DECISIONS 10; RT34.

### Discovered during review (new)

- A projection port beside `UnitOfWork` before the first projection slice (RT6, RT36, RT46). Reason: AC-X2's same-transaction projection writes have no path yet. Severity: minor.
- Narrow REPLICATION and refuse unexpected memberships in the role setup (RT30). Reason: a pre-existing role keeps them. Severity: minor.
- Close the connection when `begin()` fails in `SqlUnitOfWork.__aenter__` (RT33). Reason: connection leak. Severity: minor.
- Make the role-drop test strict under COTRAINING_REQUIRE_DB=1 (RT37), and check the SQLSTATE in the cannot-narrow test (RT38). Reason: tests that can pass vacuously. Severity: minor.
- Platform: the test lens globs miss pytest files named `test_*.py` (RT39). Reason: the external repo's tests never reach the lens automatically. Severity: minor (platform tooling).

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
