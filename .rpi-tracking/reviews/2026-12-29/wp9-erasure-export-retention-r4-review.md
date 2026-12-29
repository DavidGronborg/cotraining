<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-erasure-export-retention-r4 | agent: review:wp9-erasure-export-retention-r4 -->
# Review: wp9-erasure-export-retention-r4 (integration beside wp9-report-block-admin)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-erasure-export-retention-r4-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-erasure-export-retention-r4-changes.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-erasure-export-retention-r4-research.md`
**Reviewed at commit:** 6059f15aade5403bab44e70632fda507fc128b34 (cotraining, branch run/wp9-erasure-export-retention-r4, rounds 1 to 4 and rework 2 staged)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Re-review 2 (after rework round 2). The round-1 Major F-M1 and the four Minors F-m1 to F-m4 are fixed, and I verified each against the code and by re-running the tests. One new Minor stays open (F-m5, a narrower wiring test than it could be); it does not block. No conflict marker remains in the tree or the index, 0010 is the one head, and ruff, ruff format, mypy and the round's tests pass on re-run.

Run notes (unattended): I worked in the worktree `C:/dev/af-wt/wp9-erasure-export-retention-r4` of the external repository `C:/dev/cotraining`, with its CLAUDE.md for commands. Skill texts read in the platform: rpi-review v1.0.8 1e94c1dec59a, rpi-conventions v1.1.13 67c025802547; both equal `SKILLS.lock.json`, and the preloaded rpi-conventions copy carries the same header. No Agent tool: every check ran in this context. Research commit equals the review commit (6059f15), so no stale-citation drift.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

- **F-M1 (RT1):** Fixed in rework round 2, verified in re-review 2. No test downgraded 0010 to 0009, so the two hold REVOKEs were unverified — `services/api/tests/db/test_erasure_migration.py:108` — Confidence: 95/100
  - Why: check 1 and check 4 (round 1). Plan Step 2.2's Success and the plan's Falsifiable Verification name the downgrade-to-0009 check.
  - Resolution: `test_the_downgrade_to_0009_revokes_the_legal_hold_grants` at `services/api/tests/db/test_erasure_migration.py:224`. I re-ran its negative control myself (deleted the `ct_jobs` REVOKE at 0010:179): exactly that test fails at line 235; the file was restored with `git checkout --` and its diff is empty.

### Minor

- **F-m1 (RT2):** Fixed, verified. The two downgrade tests are renamed for the two steps they take (`test_erasure_migration.py:109`, `:165`) and the module docstring names both downgrades.
- **F-m2 (RT3, RT6):** Fixed, verified. `services/api/tests/app/test_trust_legal_hold.py` runs `TrustLegalHold` with a planning store against the SQL adapter's cases, including the session-owner branch and a restored planning snapshot; 6 pass.
- **F-m3 (RT4):** Fixed, verified. `test_retention_as_ct_jobs_skips_a_user_held_by_a_legal_holds_row` (`services/api/tests/db/test_retention_store.py:238`) runs retention as `ct_jobs` with `SqlLegalHold(jobs)` over a real `legal_holds` row, then the release.
- **F-m4 (RT5):** Fixed, verified. `HOLD_USER` lives at `services/api/cotraining/app/ports.py:1187`; the adapter (`legal_hold.py:29`), the retention tick (`retention/tick.py:39`) and the fake (`tests/fakes.py:15`) import it from there.
- **F-m5 (RT23):** The tick builders' choice of hold is not asserted — `services/api/tests/test_tick.py:668` — Confidence: 80/100. `test_tick.py` checks only that `build_erasure_tick` and `build_retention_tick` return their tick type; the seam test (`tests/test_legal_hold_seam.py:46`) checks the `composition.legal_hold` factory. Both builders call that factory today (`composition.py:273`, `:291`), so this is not a defect, only a gap: a builder that wired a stub directly would pass. Add an `isinstance(tick.legal_hold, SqlLegalHold)` assertion in a later round.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path). In both rounds the test lens member received an empty lensFiles list and reviewed the round's test files in team.files instead, which I accept: the lens is pinned.
Findings log: written

Lead verification, round 1. No member raised a BLOCK. I re-checked the test lens's REQUEST_CHANGES against the code and the plan and confirm it (F-M1). Second opinion B's two citations at `legal_hold.py:582` and `:556` lie beyond the file's 67 lines (diff-output numbering); the claims hold against the code, so I record them at the lines that bear them (`legal_hold.py:35` and `:16`). Second opinion B's SUGGEST that a test should combine a blocked pair with a requested deletion is dismissed: `tests/app/test_pact_commands.py:560` is that test. Fidelity's eight requirements I spot-checked at 0010:65, legal_hold.py:62, 0010:169-179, model.py:114-127, DECISIONS:876, STORE-METADATA:155 and RUNBOOK:88-89; all hold.

Lead verification, round 2. No member raised a BLOCK or a REQUEST_CHANGES. RT1 to RT6 are re-verified fixed (see Re-review 2). The test lens's SUGGEST on the tick builders is confirmed at `test_tick.py:668` (RT23, F-m5); its companion NOTE on the seam test is confirmed (RT24). Second opinion B's SUGGEST on `reports.pact_id` is dismissed (RT25): that column has a foreign key to `pacts`, not to `users`, so the coverage guard, which requires every key to `users (id)` and every unkeyed uuid (`tests/db/test_erasure_coverage.py:3-4`), rightly does not ask for it. The zero-context NOTE on dispute texts is confirmed as a note (RT26): `model.py:90` clears every dispute text in the erased user's pacts, so a held partner's own dispute text in a shared pact goes too; this is a VERIFY question, not a round-4 regression. The repeated pre-transaction race notes from every member are the RT7 follow-up and get no new row.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/db/test_erasure_migration.py:108 | No test downgrades 0010 to 0009, so the legal_holds REVOKEs are unverified although plan Step 2.2 and its falsifiable check name that test
- RT2 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_erasure_migration.py:105 | The downgrade tests now pass through 0010 and 0009 but their names and docstrings still describe a single 0010 step
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/tests/fakes.py:1603 | The fake hold session-owner branch never runs because its only caller passes no planning store, and no shared contract test runs both implementations
- RT4 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_retention_store.py:145 | Retention skipping a held subject is tested only through the stub hold, never through the real SQL hold as ct_jobs
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/legal_hold.py:29 | The adapter imports the user kind constant from the retention tick module instead of from the port module
- RT6 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/fakes.py:1585 | The fake hold copies the SQL rule by hand with no shared contract test, duplicate of RT3 from the test lens
- RT7 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/legal_hold.py:20 | The hold check runs before the erasure transaction, so a hold placed in the same beat does not stop that completion, named as a follow-up in item 17
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:876 | V1 to V5 stay pending David verification and are listed as manual items, not a defect
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/legal_hold.py:16 | The hold check uses its own connection before the completion transaction, a real gap where a hold exists to stop the erasure, documented as a follow-up
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:59 | The payload sweep strips trust event ids naming the erased user once a hold is released, so only the legal_holds row keeps the link, marked VERIFY
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:60 | An admin whose own deletion is requested keeps a valid admin token for up to the admin token lifetime, documented as VERIFY and untested
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/alembic/versions/0010_erasure_export_retention.py:160 | Retention prunes a held user's expired magic links since they carry no user id, harmless for credentials but outside the hold rule
- RT13 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/http/test_erasure_access.py:57 | For hidden admin routes the test expects the 404 any member token gets, so it cannot fail for an erasure reason
- RT14 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_migration_admin.py:272 | A comment says nothing of 0001 to 0009 is left behind although the chain now runs through 0010
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/grants.py:40 | The grants docstring says ct_jobs and ct_erasure get nothing in 0009, accurate as history beside the round 4 sentence
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/legal_hold.py:42 | The session clause relies on the ct_jobs table-wide planned_sessions read from 0005, so a later narrowing would break the retention hold check
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/legal_hold.py:21 | The pre-transaction hold check race again, already a named follow-up
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/legal_hold.py:35 | The report_target round trip holds on reading: 0009 writes that kind with the target id and the adapter reads exactly it
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/alembic/versions/0010_erasure_export_retention.py:180 | The three-column legal_holds SELECT matches the grants matrix and the downgrade REVOKEs, and the planned_sessions read is covered for both roles
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/legal_hold.py:16 | The pre-transaction hold check race, already named in the module docstring and item 17
- RT21 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:516 | A test combining a blocked pair with an erased member was suggested, but test_pact_commands.py line 560 already is that test
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/model.py:128 | Reports and blocks keep user keys as pseudonyms with no ct_erasure grant, consistent with the migration and the guard, marked VERIFY
- RT23 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/test_tick.py:668 | The tick builder tests check only the tick type, so a builder wiring a stub hold directly would still pass; assert the hold is the SQL adapter
- RT24 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/test_legal_hold_seam.py:46 | The seam wiring test covers the composition hold factory only; both builders call it today, so it is narrower than a defect
- RT25 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/erasure/model.py:101 | reports.pact_id was flagged as missing from the erasure map, but it keys pacts, not users, so the coverage guard rightly does not require it
- RT26 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/erasure/model.py:90 | Erasing a member clears every dispute text in shared pacts, including a held partner's own, so a hold does not freeze that evidence; a VERIFY question
- RT27 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-29/wp9-erasure-export-retention-r4-changes.md:123 | The first full check run failed on one mobile jest timeout in code this round does not touch, and the rerun passed

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings.

- The erasure access test was edited outside the plan's file list — `services/api/tests/http/test_erasure_access.py:57` — Confidence: 60/100 — documented as a deviation with a clear cause (main's hidden admin routes), so not a scope finding; its 404 expectation is weak evidence, as RT13 says.

## Documented Deviations (not findings)

- `tests/http/test_erasure_access.py` expects 404 for the hidden `/v1/admin/` routes — Rationale: main's admin routes depend on `require_admin` and hide with 404 (report-block decision 9) (from changes log, Additional or Deviating Changes).
- `tests/app/erasure_support.py` passes the world's trust store to each unit — Rationale: the merged renewal's block check and `TrustLegalHold` must read the same rows.
- `TrustLegalHold` takes the stores rather than the tables — Rationale: a rolled-back fake unit swaps the tables object, so a table reference goes stale.
- `test_reports_migration.py` drops the `count(*)` refusal on `legal_holds` — Rationale: Postgres allows a column-free query when any column is granted.
- Rework round 2: `retention/tick.py` keeps `USER = HOLD_USER` as an alias — Rationale: the module's existing callers keep their name while the constant's home moves to the port (changes log, Modified (rework round 2)).

## Outstanding (not findings)

- V1 to V5 and the admin-token note in DECISIONS item 17 — pending David's verification (changes log, Manual verification).
- STORE-METADATA deletion bullet and row and the two RUNBOOK open items read correctly for a store submission — pending David's verification.
- Landing on the client repository's `main` is an A10 action David accepts first.

## Validation Re-run (if performed)

- `git grep -n -E '^(<<<<<<<|>>>>>>>)'` and its `--cached` form — print nothing.
- No unstaged change in the tree outside `.rpi-tracking/` (`git diff --stat` empty).
- `uv run alembic heads` — `0010 (head)`, one line.
- `uv run ruff check` — pass; `uv run ruff format --check` — 263 files already formatted; `uv run mypy` — no issues in 251 source files.
- `uv run pytest -q` over `tests/app/test_trust_legal_hold.py`, `tests/db/test_erasure_migration.py`, `test_retention_store.py`, `test_legal_hold_store.py`, `test_grants.py`, `test_reports_migration.py`, `test_erasure_coverage.py`, `tests/test_legal_hold_seam.py`, `tests/test_tick.py`, `tests/app/test_erasure_tick.py`, `tests/app/test_pact_commands.py` — pass (compose Postgres on 127.0.0.1:4711; no SQLSTATE XX000).
- Negative control N7, re-run by me: with the `ct_jobs` REVOKE on `legal_holds` deleted from 0010, exactly `test_the_downgrade_to_0009_revokes_the_legal_hold_grants` fails; restored with `git checkout --`, diff empty.
- `node scripts/check.mjs` — not re-run (about 7 minutes); the changes log records exit 0 for rework round 2, all 18 steps, pytest 2128 passed.

## Follow-Up Work

### Deferred from scope (planned)

- The race between the hold check and the completion transaction; the `media_asset` mapping once WP4 widens `reports.target_kind`; reports and blocks in the data export — Source: DECISIONS item 17, named follow-ups.
- The hosted erasure login in `infra/` and an alert on `overdue=` — Source: plan, Out of Scope; RUNBOOK open items.

### Discovered during review (new)

- Narrowing `ct_jobs`'s table-wide `planned_sessions` read would silently break the retention hold check (RT16) — Reason: now a named follow-up in DECISIONS item 17, Severity: minor.
- Assert the hold each tick builder wires (RT23, F-m5) — Reason: the builder tests check only the tick type, Severity: minor.
- Whether a hold on one member should keep that member's dispute texts when the partner erases (RT26) — Reason: a VERIFY question for David beside V1 to V5, Severity: note.

## Re-review 2

Work list: this log's round-1 findings RT1 to RT6. Changes read: the changes log's `## Rework 2`, `### Rework round 2` and the staged files it names.

- RT1 (F-M1): fixed. `test_erasure_migration.py:224-245` upgrades, asserts exactly the six column SELECTs, downgrades to `"0009"`, asserts `alembic_version` is 0009, no column privilege for either role, and a refused read, then upgrades again and asserts the grants return. Negative control re-run by me.
- RT2 (F-m1): fixed. Names at `:109` and `:165`, docstring at `:4-6`.
- RT3 and RT6 (F-m2): fixed. `tests/app/test_trust_legal_hold.py` builds the fake with a planning store and covers profile, session, released, other-kind and restored-snapshot cases.
- RT4 (F-m3): fixed. `test_retention_store.py:238` seeds a profile report and hold, runs the tick with `SqlLegalHold(jobs)`, and cleans the trust rows in `finally` so the module downgrade is not refused.
- RT5 (F-m4): fixed. `HOLD_USER` at `ports.py:1187`, imported by the adapter, the tick and the fake.
- Scope: rework 2 touched only the files its table names, plus DECISIONS item 17; no schema change (0010 unchanged since round 4, confirmed by the clean negative-control restore and the changes log).

### Re-review 2 status

✅ Complete

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
