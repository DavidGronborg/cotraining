<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: implement:wp9-erasure-export-retention-r3 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: implement:wp9-erasure-export-retention-r3 -->
# Changes: wp9-erasure-export-retention-r3 (rework round 3: pact renewal, concurrent deletion, failed export deletes, bookkeeping guard, coverage probes)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-erasure-export-retention-r3-plan.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-erasure-export-retention-r3-research.md`
**Work list (read-only):** `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-r2-review.md` (F-M3, F-m8 to F-m11); round 1's `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-review.md` for the fixes to keep
**Implementation date:** 2026-12-29
**Cadence:** run-to-handoff (unattended. STAGE-INPUT autonomy `pause` is the workflow's gate setting, and nobody was present, so no per-phase pause was taken)

Run notes (unattended): I worked in worktree `C:/dev/af-wt/wp9-erasure-export-retention-r3` of the external repository `C:/dev/cotraining` (branch `run/wp9-erasure-export-retention-r3`, HEAD 94c4633, rounds 1 and 2 staged). The commands came from the worktree's `CLAUDE.md`. I read the skill texts in the platform: rpi-implement v1.0.4 fc18a1a671ed, rpi-conventions v1.1.13 67c025802547 (the project copy and the preloaded personal copy carry the same header) and fabrik-data v1.0.1 960379dedae6. Each one equals `SKILLS.lock.json`. fabrik-data ran because the round changes a schema: revision 0010 is edited in place to add `data_exports.delete_attempted_at`. There was no Agent tool, so everything ran in this context. I made no commit, push, stash or reset. The round's files are staged (`git add -- services docs`), as rounds 1 and 2 were. No file under `apps/`, `infra/`, `scripts/spikes/` or `packages/contracts/` changed. I made no deploy, az, gh, eas or remote call, and used synthetic data only. Migrations and DB tests ran only against the compose Postgres on 127.0.0.1:4711. Docker Desktop was not running at the start, so I started it and brought up `cotraining-postgres-1` (`docker compose -f infra/compose.yaml up -d --wait postgres`). Starting Docker Desktop also restarted other local containers that have restart policies (hum-hollow, lampeshop, mssql). They are local, and this round did not touch them. No SQLSTATE XX000 on `ct_owner` happened.

Merge confirmation (task): `services/api/AGENTS.md` line 5 (Overview) is main 87bda29's text in full, ending "proven by `tests/http/test_spike_s2_uvicorn.py`.", with this slice's sentence "Since W10 (`wp9-erasure-export-retention`) it serves account deletion ... (see "Erasure, export and retention" below)." appended. Confirmed. `grep -n "<<<<<<<\|>>>>>>>\|^=======" services/api/AGENTS.md docs/DECISIONS.md` prints nothing.

## Summary

This round fixes every finding of the round-2 review and keeps every earlier fix:

- **F-M3, renewal.** `PactService.renew` now refuses with the existing `partner_left` code when a current member's deletion is requested or done.
- **F-M3, open pacts.** `open_pacts` counts `active` and `paused` memberships only, in SQL and in the fake. A pending pact, which nobody can sign for the user, no longer blocks completion. DECISIONS A2's premise and the tick docstring are corrected.
- **F-m8, concurrent deletion.** A concurrent second deletion maps the open-request unique violation to the new port exception `ErasureRequestTaken` and answers the open request's id instead of a 500.
- **F-m9, failed export deletes.** A failed export file delete sets `data_exports.delete_attempted_at` (revision 0010, edited in place, with `ct_jobs` UPDATE on the column). The retention step orders `delete_attempted_at NULLS FIRST, expires_at, id`, so stuck files rotate behind untried ones.
- **F-m10, bookkeeping guard.** The erasure tick's failure-handler bookkeeping write is guarded: its class is counted and the beat goes on.
- **F-m11, coverage probes.** The coverage guard's text-array branch (`_bpchar`, `_text`) and citext branch (`citext`, `_citext`) each get a probe. The citext probe ran on the compose Postgres and did not skip.

`legal_hold` is still read through the port, with `NoLegalHoldYet` wired. The wiring over sibling 0009 is named as a follow-up in DECISIONS item 16. Each fix has a negative control, N1 to N6 below, and each one failed with its fix removed. `node scripts/check.mjs` exits 0 with the slice staged.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-29/wp9-erasure-export-retention-r3-changes.md`: this log

### Modified

- `services/api/cotraining/app/pact/commands.py`: `renew` reads each current member's user row and refuses with `partner_left` when `erasure_requested_at` is set (or the row is missing), before anything is written. Docstring extended (F-M3).
- `services/api/cotraining/app/erasure/commands.py`: `request_erasure` catches `ErasureRequestTaken`, re-reads the open request in a fresh unit and answers its id; it re-raises if none is found. The module and method docstrings name the race and the active-or-paused rule (F-m8, F-M3).
- `services/api/cotraining/app/erasure/tick.py`: the failure handler's `_mark_waiting` call is wrapped in `try`/`except`, and the class goes into `failures` (F-m10). The module docstring's A2 premise is corrected, the F-m10 sentence is added, and the `_complete` docstring now says "active or paused".
- `services/api/cotraining/app/ports.py`: new `ErasureRequestTaken`. `ErasureStore.insert_request` is documented, and the `open_pacts` docstring says active or paused only. New `RetentionStore.mark_delete_failed`.
- `services/api/cotraining/adapters/db/erasure.py`: `_OPEN_PACTS` is now `NOT IN ('pending', 'completed', 'ended')`, with its comment. `insert_request` maps the unique violation to `ErasureRequestTaken` (pattern of `adapters/db/pacts.py` `insert_member`).
- `services/api/cotraining/adapters/db/retention.py`: `_DUE[DATA_EXPORT]` orders `delete_attempted_at NULLS FIRST, expires_at, id`. New `_MARK_DELETE_FAILED` and `SqlRetentionUnit.mark_delete_failed`. The module docstring names the column grant.
- `services/api/cotraining/app/retention/tick.py`: with a sink, the export step marks the rows whose delete failed (`free` minus the rows that went) before `remove` and `commit`. Without a sink it marks nothing. Module and `_delete_files` docstrings updated (F-m9).
- `services/api/alembic/versions/0010_erasure_export_retention.py`: edited in place (unmerged). Adds `delete_attempted_at timestamptz` (nullable) to `data_exports`, changes the grant to `GRANT UPDATE (status, delete_attempted_at) ON data_exports TO ct_jobs`, and adds docstring lines. The revision number and `down_revision` (0008) are unchanged. The downgrade is unchanged (it drops the table).
- `services/api/cotraining/adapters/db/grants.py`: the `data_exports` `JOBS` column UPDATE set is now `{"status", "delete_attempted_at"}`. Docstring updated.
- `services/api/tests/fakes.py`: `open_pacts` excludes `pending`. `insert_request` raises `ErasureRequestTaken`. `RetentionRow.attempted_at` added. `InMemoryRetentionUnit.due` sorts as the SQL does, and `mark_delete_failed` is staged and applied on `commit`.
- `services/api/tests/app/test_pact_commands.py`: new `test_renew_is_refused_when_a_member_has_requested_deletion`.
- `services/api/tests/app/test_erasure_commands.py`: new `test_two_concurrent_requests_answer_the_open_request_id`.
- `services/api/tests/app/test_erasure_tick.py`: `test_a_pending_pact_blocks_and_a_completed_one_does_not` is replaced by `test_a_pending_pact_does_not_block_and_an_active_one_does` (its expectation flips by design). New `test_a_renewal_after_the_request_is_refused_and_the_request_completes`, `test_a_renewal_after_the_completion_is_refused_and_adds_no_pseudonym` and `test_a_failing_bookkeeping_write_does_not_stop_the_requests_behind`.
- `services/api/tests/app/test_retention_tick.py`: new `test_failed_export_deletes_rotate_behind_a_fresh_export`.
- `services/api/tests/db/test_erasure_store.py`: the `open_pacts` loop is now pending → `[]`, paused → `[pact]`, completed → `[]` (pending flips by design). New `test_a_second_open_request_raises_erasure_request_taken`. Module docstring updated.
- `services/api/tests/db/test_retention_store.py`: new `test_a_failed_export_delete_sorts_behind_untried_rows`, run as `ct_jobs`.
- `services/api/tests/db/test_erasure_coverage.py`: `_schema_columns` takes an optional connection (new helper `_columns_on`). Probe (c) adds `flags char(1)[]` and `words text[]`. New `test_a_new_citext_column_is_reported`, which runs in one rolled-back transaction and skips with its reason if citext is unavailable.
- `docs/DECISIONS.md`: item 14's A2 premise sentence is corrected. New item 16, "Rework round 3", inside "W10 decisions (slice wp9-erasure-export-retention, 2026-12-28)".
- `services/api/AGENTS.md`: the "Pact commands" bullet names the renewal refusal. The "Erasure, export and retention" bullet now covers the concurrent-request answer, the active-or-paused blocking rule, the guarded bookkeeping and the export retry marker. Line 5 (Overview) is left as resolved.

### Removed

- None. The round-2 test `test_a_pending_pact_blocks_and_a_completed_one_does_not` was replaced in place (see Modified).

## Validation

### Phase 0: Install and characterise

- `uv sync --project services/api`: pass. `npm ci`: pass.
- First characterisation run: every DB test skipped because the compose Postgres was unreachable (Docker Desktop was stopped). I started Docker Desktop and `docker compose -f infra/compose.yaml up -d --wait postgres` (healthy), then reran.
- `uv run pytest tests/app tests/http tests/db/test_erasure_store.py tests/db/test_retention_store.py tests/db/test_erasure_coverage.py tests/db/test_export_store.py tests/test_tick.py -p no:cacheprovider` (from `services/api`), before any edit: **558 passed** in 109 s.

### Phase 1: F-M3, renewal refusal

- `pytest tests/app/test_pact_commands.py`: 30 passed.
- `pytest tests/app/test_erasure_tick.py`: failed only on the pending-pact test before Phase 2 (expected), then 18 passed.

### Phase 2: F-M3, a pending pact does not block

- `pytest tests/app/test_erasure_tick.py`: 18 passed.
- `pytest tests/db/test_erasure_store.py`: 5 passed (6 after step 3.5).
- `grep -rn "joined in flight" services/api/cotraining docs/DECISIONS.md` after step 7.1: no match (exit 1). Item 14's sentence was rewritten, and the phrase now appears only in test comments under `tests/`.

### Phase 3: F-m8

- `pytest tests/app/test_erasure_commands.py`: 7 passed. `pytest tests/db/test_erasure_store.py`: 6 passed.

### Phase 4: F-m9

- `pytest tests/db/test_erasure_migration.py tests/db/test_migration.py tests/db/test_grants.py`: 38 passed. No literal needed an edit, so step 4.3 changed no file.
- `pytest tests/app/test_retention_tick.py`: 9 passed. `pytest tests/db/test_retention_store.py`: 3 passed.

### Phase 5: F-m10

- `pytest tests/app/test_erasure_tick.py`: 19 passed.

### Phase 6: F-m11

- `pytest tests/db/test_erasure_coverage.py -rs`: 9 passed, **0 skipped**. The citext probe ran: the compose Postgres let the test role create the extension inside the rolled-back transaction.

### Negative controls (N1 to N6)

A scratch script ran every control. It applied each patch with an exact count-1 replace, asserted that the file's sha256 changed (so no control can be a silent no-op), ran the named tests, and restored the original bytes with a sha256 check. After all controls, `git diff --stat` (working tree against index) was empty: every restore matched the staged file.

| Control | Fix removed | Tests run | Result with the fix removed |
|---|---|---|---|
| N1 (F-M3 renewal) | `renew`'s `if user is None or user.erasure_requested_at is not None` → `if False` | the three renewal tests | 3 FAILED: `Failed: DID NOT RAISE PactConflict` (×3) |
| N2 (F-M3 open pacts) | `'pending'` removed from the fake filter and from `_OPEN_PACTS` | `test_a_pending_pact_does_not_block_and_an_active_one_does`, `test_open_pacts_names_only_an_active_membership` | 2 FAILED: fake `assert (0, 1) == (1, 0)` (blocked); SQL `AssertionError: pending`, `assert [UUID('01a297ef-…')] == []` |
| N3 (F-m8) | the `except ErasureRequestTaken` branch in `request_erasure` | `test_two_concurrent_requests_answer_the_open_request_id` | FAILED: `cotraining.app.ports.ErasureRequestTaken: ux_erasure_requests_open` |
| N4 (F-m9 tick) | the `await unit.mark_delete_failed(failed, now)` call | `test_failed_export_deletes_rotate_behind_a_fresh_export` | FAILED: `assert [None, None, None] == [datetime(2026, 12, 28, 3, 0, …), …]`. No mark was written, so beat 2 would take the same two stuck rows again |
| N4sql (F-m9 SQL order) | `ORDER BY delete_attempted_at NULLS FIRST, expires_at, id` → `ORDER BY expires_at, id` | `test_a_failed_export_delete_sorts_behind_untried_rows` | FAILED (the marked row sorts first again) |
| N5 (F-m10) | the `try`/`except` around the handler's `_mark_waiting` | `test_a_failing_bookkeeping_write_does_not_stop_the_requests_behind` | FAILED: `RuntimeError: synthetic bookkeeping failure` escapes `complete_due` |
| N6 (i) | `'_bpchar'` removed from `_TEXT_COLUMNS` | `tests/db/test_erasure_coverage.py` | only `test_a_new_varchar_or_json_column_is_reported` FAILED: `('zz_probe_text', 'flags')` missing from the report |
| N6 (ii) | `'_text'` removed | same | only the probe (c) test FAILED: `('zz_probe_text', 'words')` missing |
| N6 (iii) | `OR udt_name = 'citext'` removed | same | only `test_a_new_citext_column_is_reported` FAILED: `('zz_probe_citext', 'nick')` missing |
| N6 (iv) | `'_citext'` removed | same | only the citext test FAILED: `('zz_probe_citext', 'nicks')` missing |

N4sql is an extra control beyond the plan's list. It covers the SQL half of F-m9, as N2 covers the SQL half of F-M3.

### Phase 8: Project-wide validation (slice staged)

- `uv run --directory services/api ruff check`: three E501 docstring lines from this round were rewrapped, then pass.
- `uv run --directory services/api ruff format --check`: pass (245 files already formatted).
- `uv run --directory services/api mypy`: pass (234 source files).
- `node scripts/check.mjs`, first run: exit 1. Only `mobile test` failed, with `components/PactBand.test.tsx` "StreakChip … draws {"state":"building","weeks":3}" `Exceeded timeout of 5000 ms`. That is a jest timeout in `apps/mobile`, which this round does not touch, and it happened while Docker Desktop had just restarted a dozen local containers. Every other step passed, including pytest 2005 passed.
- `node scripts/check.mjs`, rerun with nothing changed: **exit 0**, "check: all 18 steps ok (--fast)". pytest 2005 passed. Mobile tests 1362 passed. Contracts ok, which shows the contract did not change.
- Scope (step 8.5): `git status --short` shows no round change under `apps/`, `scripts/spikes/`, `infra/` or `packages/contracts/`. The round changed 19 paths, all listed in the plan's "Files this plan touches".

### Manual verification (pending human)

- Each negative control N1 to N6 failed before its restore. How to verify: read the table above, or rerun any control by removing the named text and running the named test. Status: **pending human verification**.
- DECISIONS A2 (item 14) and item 16 read true against the code. How to verify: read `docs/DECISIONS.md` items 14 and 16 beside `adapters/db/erasure.py` `_OPEN_PACTS` and `app/pact/commands.py` `renew`. Status: **pending human verification**.
- Every file the round wrote is in the plan's list. How to verify: `git -C C:/dev/af-wt/wp9-erasure-export-retention-r3 status --short` against the plan's "Files this plan touches". Status: **pending human verification**.
- Refusing (not skipping) the renewal is what David wants. How to verify: David reads the plan's Open Decision 1 and DECISIONS item 16. Status: **pending human verification**.

## Rework 3

| Finding | Files changed | Note |
|---|---|---|
| F-M3 (RT23, RT24, RT39) | `app/pact/commands.py`, `adapters/db/erasure.py`, `app/erasure/tick.py`, `app/ports.py`, `tests/fakes.py`, `tests/app/test_pact_commands.py`, `tests/app/test_erasure_tick.py`, `tests/db/test_erasure_store.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md` | The renewal refuses an erasing member with `partner_left`. A pending pact no longer blocks completion; active and paused still do. The A2 premise is corrected. Both orders are tested (N1, N2). |
| F-m8 (RT27) | `app/ports.py`, `adapters/db/erasure.py`, `app/erasure/commands.py`, `tests/fakes.py`, `tests/app/test_erasure_commands.py`, `tests/db/test_erasure_store.py` | `ErasureRequestTaken`. A second racing call answers the open id (N3). |
| F-m9 (RT35, RT34) | `alembic/versions/0010_erasure_export_retention.py`, `adapters/db/grants.py`, `adapters/db/retention.py`, `app/retention/tick.py`, `app/ports.py`, `tests/fakes.py`, `tests/app/test_retention_tick.py`, `tests/db/test_retention_store.py` | `delete_attempted_at` marker, `NULLS FIRST` order, `ct_jobs` column grant (N4, N4sql). |
| F-m10 (RT38, RT37) | `app/erasure/tick.py`, `tests/app/test_erasure_tick.py` | Guarded bookkeeping write; the class is counted and the beat goes on (N5). |
| F-m11 (RT32) | `tests/db/test_erasure_coverage.py` | Probes for `char[]`, `text[]`, `citext` and `citext[]`, each failing its own control (N6 i to iv). |

Earlier fixes are kept: all round-1 and round-2 tests stay green. Two expectations flipped by design: the pending-pact case in `tests/app/test_erasure_tick.py` (the replaced round-2 F-m6 test) and in `tests/db/test_erasure_store.py`. Stray paths: none found, and I touched no path that was dirty at the start other than the ones listed above.

## Plan step status

The plan is read-only after its gate. Every step's mark is recorded here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| 0.1 | `[x]` | `uv sync`, `npm ci` |
| 0.2 | `[x]` | 558 passed after starting the compose Postgres |
| 1.1 | `[x]` | `app/pact/commands.py` `renew` |
| 1.2 | `[x]` | `tests/app/test_pact_commands.py` |
| 1.3 | `[x]` | two tests in `tests/app/test_erasure_tick.py` |
| 2.1 | `[x]` | `adapters/db/erasure.py` `_OPEN_PACTS` |
| 2.2 | `[x]` | `tests/fakes.py`, `app/ports.py` docstring |
| 2.3 | `[x]` | replaced test in `tests/app/test_erasure_tick.py` (pending via `world.joined`, see deviations) |
| 2.4 | `[x]` | `tests/db/test_erasure_store.py` loop |
| 2.5 | `[x]` | `app/erasure/tick.py` docstring |
| 3.1 | `[x]` | `app/ports.py` `ErasureRequestTaken` |
| 3.2 | `[x]` | `adapters/db/erasure.py` `insert_request` |
| 3.3 | `[x]` | `app/erasure/commands.py` |
| 3.4 | `[x]` | fake raises; `tests/app/test_erasure_commands.py` |
| 3.5 | `[x]` | `tests/db/test_erasure_store.py` |
| 4.1 | `[x]` | 0010 in place: column, grant, docstring |
| 4.2 | `[x]` | `adapters/db/grants.py` |
| 4.3 | `[x]` | 38 passed; no literal to edit |
| 4.4 | `[x]` | `adapters/db/retention.py`, `app/ports.py` |
| 4.5 | `[x]` | `app/retention/tick.py` |
| 4.6 | `[x]` | `tests/fakes.py`, `tests/app/test_retention_tick.py` |
| 4.7 | `[x]` | `tests/db/test_retention_store.py` |
| 5.1 | `[x]` | `app/erasure/tick.py` guard |
| 5.2 | `[x]` | `tests/app/test_erasure_tick.py` |
| 6.1 | `[x]` | `_schema_columns(db, conn=None)` + `_columns_on` |
| 6.2 | `[x]` | `flags char(1)[]`, `words text[]` |
| 6.3 | `[x]` | citext probe ran (no skip) |
| 6.4 | `[x]` | N6 i to iv, restores sha-verified |
| 7.1 | `[x]` | DECISIONS item 14 A2 sentence |
| 7.2 | `[x]` | DECISIONS item 16 |
| 7.3 | `[x]` | `services/api/AGENTS.md`; no conflict marker |
| 8.1 | `[x]` | `node scripts/check.mjs` exit 0 on the rerun |
| 8.2 | `[x]` | three E501 rewraps |
| 8.3 | `[x]` | this log |
| 8.4 | `[x]` | nothing beyond minor |
| 8.5 | `[x]` | scope confirmed |

## Additional or Deviating Changes

- `renew` also refuses when a member's user row is missing (`user is None`), not only when `erasure_requested_at` is set.
  - Reason: a member with no user row cannot sign a new pact either. Refusing is the safe reading, and it writes nothing. The FK makes the case unreachable today.
  - Trace: Step 1.1
- Step 2.3 makes the pending membership through `world.joined(a, c)` after the request, not by inserting into `world.pact_store` directly.
  - Reason: it gives the same pending, unsigned membership through the service path that the replaced round-2 test used, and so needs no hand-built records.
  - Trace: Step 2.3
- Negative control N4sql was added (the SQL order of F-m9).
  - Reason: the plan's N4 covered the tick's call only. The SQL `ORDER BY` needs its own control, as N2 has an SQL half.
  - Trace: Steps 4.4 and 4.7
- N4 fails at the marker assertion (`attempted_at` still `None` after beat 1), before the rotation assertion the plan named.
  - Reason: the test checks the mark first. With no mark the order cannot change, so beat 2 would take the same stuck rows.
  - Trace: Step 4.6
- Extra docstring corrections for the active-or-paused rule: the `ErasureService` module docstring ("waits while an active or paused pact still holds the user") and `ErasureTick._complete`.
  - Reason: after F-M3, both still said "a pact that has not ended".
  - Trace: Steps 2.5 and 3.3
- Docker Desktop and the compose Postgres were started locally to run the DB tests (see Run notes).
  - Reason: the plan's DB validation needs the compose Postgres on 4711.
  - Trace: Step 0.2

## Blockers

None.

## Release Summary

The round touches 19 files: 9 source files, 8 test files and 2 docs, all staged in the worktree, plus this log. Schema: revision 0010 is still unmerged and was edited in place. It adds the nullable `data_exports.delete_attempted_at timestamptz` and the `ct_jobs` column grant `UPDATE (status, delete_attempted_at)`. The downgrade is unchanged: it drops `data_exports`, so the column needs no reversal of its own, and the existing guard that refuses while erasures exist still stands. Expand only, no backfill: a NULL marker means untried, and every pre-existing row sorts first, as before. Nothing is applied beyond the local compose Postgres. No contract change: `partner_left` is an existing 409 code, and `npm run check -w @cotraining/contracts` is green.

Follow-up for the integrator, as named in DECISIONS item 16: whichever of this slice and sibling `wp9-report-block-admin-r3` (revision 0009) lands second wires the real `LegalHold` adapter, classifies `reports.target_id` and `holds.subject_id` in `PERSONAL_DATA_MAP`, re-points 0010's `down_revision` to 0009 and sets `HEAD_REVISION` in `tests/db/support.py`.

Other follow-ups are unchanged: a partner notifier for a pending pact left holding an erased pseudonym, and a deadline alarm for a blocked request.
