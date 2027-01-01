<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-media-pipeline-r2 | agent: implement:wp4-media-pipeline-r2 -->
# Changes: wp4-media-pipeline-r2 (integration round 2 of the media pipeline on main 9d8cb16)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-media-pipeline-r2-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, af-implementer inside wf-wave; STAGE-INPUT autonomy `pause` gates are the workflow's, not phase pauses)

Unattended run: nobody was asked; assumptions are logged below. The Agent tool is not available to this role, so the plan's work ran in this context. Repo rules come from the worktree's `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`; the verification command is `node scripts/check.mjs`.

## Summary

Round 1's staged tree and its five hand-made conflict resolutions were re-confirmed and kept as they are. Running the suite found a **semantic** integration break that the textual merge hid: main's wp4-mobile-start-live (W15a) makes a camera Start without `consent_version` refuse `consent_required`, and round 1's shared test helper `tests/app/snaps_support.camera_live` started camera sessions without one, so 52 media tests (processor, snap commands, media routes and membership, media job) failed on the rebased tree. The helper now passes the synthetic `checkin_support.CONSENT`; no production code changed for it. The carried Minors are fixed: F-m1, the false premise that "completion erases again", is corrected at its four sites (three in `app/erasure/commands.py`, one test comment) and its residual is recorded in DECISIONS W14a item 20; F-m2, the media job's capped re-wake with a released snap (`jobs/media.py:87-88`), gains a test that fails under its negative control. Round 2 is recorded as DECISIONS W14a item 21 in one line.

## Changes

### Added

- `services/api/tests/test_media_job.py` — `test_a_run_capped_with_a_released_snap_rewakes_after_the_backoff` (F-m2, RT42): a batch-capped run whose one claim released a snap posts its re-wake delayed by `media_retry_backoff_seconds` (`delays == [0, backoff]`).
- `.rpi-tracking/changes/2026-12-31/wp4-media-pipeline-r2-changes.md` — this log.

### Modified

- `services/api/cotraining/app/erasure/commands.py` — comments only (F-m1, RT40): the module docstring, the `request_erasure` docstring and the inline comment of the best-effort second erase no longer claim the completion step erases again; they name the residual (W14a item 20).
- `services/api/tests/app/test_erasure_commands.py` — comment only (F-m1, RT41): `test_a_raising_second_erase_still_answers_the_request` no longer claims a later erase.
- `services/api/tests/app/snaps_support.py` — `camera_live` passes `**CONSENT` (`tests.app.checkin_support.CONSENT`, synthetic `s1-1`/`en`) to `checkin.start`, as W15a's camera Start requires; module and function docstrings say so. Integration fix, see Additional or Deviating Changes.
- `docs/DECISIONS.md` — W14a item 20 gains the F-m1 correction and residual; item 21 records round 2 in one line.

### Removed

- None.

## Validation

### Phase 1: Re-confirm the merge resolutions and install

- `uv sync --project services/api` — pass ("Checked 56 packages").
- `npm ci` — pass (audit notice only).
- `git status --short services/api/uv.lock package-lock.json` — `M  services/api/uv.lock` (staged round 1 change only; no unstaged lockfile change).
- `git grep -nE "^(<<<<<<<|=======|>>>>>>>)"` — no output (no conflict marker anywhere).
- `grep -c ACCESS_TOKEN_ENV scripts/secret-scan.mjs` — `1`; the single entry (`scripts/secret-scan.mjs:91-97`) carries one merged reason naming W14c and W15e.
- `grep -n "len(names) == 119" services/api/tests/test_settings.py` — `177:    assert len(names) == 119`.
- `grep -n "cotraining.adapters.auth\|cotraining.adapters.azure" services/api/AGENTS.md` — `:30` sign-in's line with two `EmailSender`s (logging and `AcsEmailSender`), `:31` the media pipeline's `cotraining.adapters.azure` line.
- `grep -n down_revision services/api/alembic/versions/0016_snaps.py` — `48:down_revision ... = "0015"`; `git diff -- services/api/alembic` (unstaged) — empty.
- `composition.py:71-81` — the `cotraining.app.ports` import is the union: AssetRetention, BlobEraser, Clock, CrashReporter, EmailSender, ExportSink, LegalHold, MediaWakeup, PushSender.
- `test_composition.py:17-33` — both sections' imports present (`AcsEmailSender`, `LoggingEmailSender`; `AzureBlobEraser`, `AzureQueueWakeup`, `NoBlobsYet`, `SqlAssetRetention`, `SnapService`, `MediaProcessor`).
- `uv run --frozen pytest tests/test_composition.py tests/test_settings.py` — pass (all dots).
- `uv run --frozen pytest tests/test_composition.py --collect-only` — all six named tests collected: `test_the_logging_sender_is_the_default`, `test_acs_with_its_companions_gives_the_acs_sender`, `test_a_misconfigured_sender_makes_the_graph_unavailable` (5 params), `test_without_storage_no_media_is_wired`, `test_with_storage_the_azure_adapters_are_wired_without_connecting`, `test_the_media_job_needs_a_database_too`. (The plan's `-q --collect-only` prints only per-file counts here because `addopts = "-q"` doubles it; the plain form was used.)
- `git diff --cached --stat 9d8cb16 -- services/api/pyproject.toml services/api/uv.lock` before Phase 2 — `pyproject.toml | 3 +`, `uv.lock | 181 +` (round 1's dependency change; the baseline for Step 4.2).

### Phase 2: Fix the carried Minors

- `grep -rn "erases again\|erases the blobs again" services/api --include=*.py` — before: 4 hits (`commands.py:23`, `:89`, `:139`, `test_erasure_commands.py:125`); after: none.
- `uv run --frozen ruff check` and `ruff format --check` on the three edited Python files — pass ("All checks passed!", "3 files already formatted"); no line over 100.
- `uv run --frozen pytest tests/app/test_erasure_commands.py` — pass (9 tests).
- First run of `uv run --frozen pytest tests/test_media_job.py` — **fail**, also on round 1's own tests (`consent_required` from `checkin.start` in `snaps_support.camera_live`); the non-db suite showed 52 media failures. Fixed by Step 2.7 (added), below.
- After Step 2.7: `uv run --frozen pytest tests --ignore=tests/db` — pass, `2531 passed in 140.04s` (an earlier attempt of the same command hit one `WinError 10055` socket-buffer error in `tests/http/test_spike_s2_uvicorn.py` under machine load; the rerun was clean).
- `uv run --frozen pytest tests/test_media_job.py` — pass, `13 passed`.
- Negative control (Step 2.6): `jobs/media.py:88` mutated to `rewake = 0`; `pytest tests/test_media_job.py -k released_snap_rewakes_after` — **fails as required**: `assert [0, 0] == [0, 30]` / `At index 1 diff: 0 != 30`, `1 failed`. Restored to `rewake = backoff if waiting else 0`; `git diff -- services/api/cotraining/jobs/media.py` — empty; the file's tests then `13 passed`.

### Phase 3: Record the round

- `grep -c "^21\. \*\*Integration round 2" docs/DECISIONS.md` — `1`, at the line after item 20 and before `## David's decisions`, one line.
- `grep -n "proofs. rule, the same accepted class" docs/DECISIONS.md` — line 1221 (item 20).

### Phase 4: Project-wide validation

The five edited files were staged (`git add`); nothing was committed.

- `node scripts/check.mjs`, run 1 — fail in `pytest` only, `2 failed, 2888 passed in 918.91s`; every other step ok (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy). Failures, both outside the slice's code:
  - `tests/db/test_migration_admin.py::test_upgrade_as_the_admin_fails_without_the_fix[0010-without-schema-create]` — `setting the password of role ct_owner failed (SQLSTATE 42501)`: the cluster-wide `ct_owner` role contended by the parallel slices' db tests (the task's ct_owner contention class).
  - `tests/db/test_planning_migration.py::test_upgrade_creates_the_planning_tables_owned_by_ct_owner` — `OSError: [WinError 10055]` (no socket buffer space): machine load from three parallel check runs.
  - Both rerun alone: `tests/db/test_migration_admin.py` + the planning test — `15 passed in 25.85s`.
- Retry 1 — fail in `pytest` only, `1 failed, 2889 passed in 837.48s`: `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner` — `assert set() == {'ct_api', ... 'ct_readonly'}`: the cluster roles (`ct_owner`, `ct_api`, `ct_jobs`, `ct_erasure`, `ct_readonly`) read as absent while a parallel run was dropping and recreating them; same ct_owner contention class.
- Retry 2 — **pass, exit 0**: `check: all 18 steps ok (--fast)`; pytest `2890 passed in 578.15s`; scan, contracts, mobile lint, mobile typecheck, mobile test (`130` suites, `2017` tests), web lint, web typecheck, web test and web build all ok.
- Retries used: 2 of 12. The `WinError 10055` in run 1 is a load error, not literally on the task's retry list (XX000 on `ct_owner`, a deadlock, a jest timeout); it came in the same run as a `ct_owner` contention failure, so that run was retryable anyway, and the test passed alone and in both later runs.

- Step 4.2 bounds: `git diff --cached --name-only 9d8cb16 -- apps scripts/spikes` — empty; `git diff --cached --stat 9d8cb16 -- services/api/pyproject.toml services/api/uv.lock` — `3 +` / `181 +`, identical to the Phase 1 baseline (no new dependency); `git diff -- infra services/api/alembic` (unstaged) — empty; `infra/main.bicep:44` `param apiMinReplicas int = 0`, unchanged.

### Manual verification (pending human)

- Whether the F-m1 residual is acceptable or should be closed in code (an erase in the completion step, research Alternative A) — How to verify: David reads DECISIONS W14a items 19-20 — Status: **pending human verification**
- The hosted checks of item 18 (delegation SAS upload and read, KEDA wake, the delayed Put Message) — How to verify: `docs/DEPLOY.md` "First hosted media check", on the hosted dev environment — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `uv sync` and `npm ci` ok; no unstaged lockfile change |
| Step 1.2 | `[x]` | every resolution check gave its stated output (Validation, Phase 1) |
| Step 2.1 | `[x]` | `commands.py` module docstring: no later erase, names the residual (item 20) |
| Step 2.2 | `[x]` | `request_erasure` docstring corrected |
| Step 2.3 | `[x]` | `commands.py:139` inline comment, shortened wording (see Deviating Changes) |
| Step 2.4 | `[x]` | `test_erasure_commands.py:125` comment corrected |
| Step 2.5 | `[x]` | new test in `test_media_job.py`; literals as planned, all observed |
| Step 2.6 | `[x]` | red under `rewake = 0` (`[0, 0] != [0, 30]`), green after restore, empty diff |
| Step 2.7 (added) | `[x]` | `snaps_support.camera_live` passes the synthetic consent W15a requires |
| Step 3.1 | `[x]` | item 20 gains the F-m1 correction and residual |
| Step 3.2 | `[x]` | item 21, one line |
| Step 4.1 | `[x]` | `node scripts/check.mjs` exit 0 with the slice staged, on retry 2 (both earlier failures `tests/db` cluster-role contention or load) |
| Step 4.2 | `[x]` | bounds hold |
| Step 4.3 | `[x]` | nothing minor left to fix (ruff clean) |
| Step 4.4 | `[x]` | the only beyond-minor finding was the consent break, handled as Step 2.7 and recorded below |

## Additional or Deviating Changes

- Step 2.7 (added): `services/api/tests/app/snaps_support.py` `camera_live` now passes `**CONSENT` to `checkin.start`.
  - Reason: wp4-mobile-start-live (0c4407e, W15a) makes a camera Start without `consent_version` refuse `consent_required` (`app/checkin/commands.py:409-427`). Round 1's helper predates that, so the rebased tree failed 52 media tests. The merge was textually clean, so neither the task's resolution list nor the research (which ran only the composition and settings tests) saw it, and the plan's Testing section expected round 1's suite to run unchanged. The fix is test-only and uses main's own synthetic fixture (`tests/app/checkin_support.CONSENT`), as main's check-in tests do. No production code, route, setting or contract changed, and the HTTP media tests build their sessions through the same helper. Treated as "the plan is missing a step the work clearly needs", not "the plan is wrong": the approach is unchanged and the step is required for the integration the round exists to do. Reviewer: confirm that passing consent in the helper, rather than any product change, is the right integration.
  - Trace: Step 4.1 (the round's verification), the task's "Check these resolutions first".
- Step 2.3 wording: the inline comment reads `# best-effort: committed; no later erase (W14a item 20)` instead of the plan's `# best-effort: the request is committed; no later step erases (W14a item 20)`.
  - Reason: the plan's text puts the line over ruff's 100-character limit (the plan itself asks to keep within it).
  - Trace: Step 2.3.
- Step 2.2 wording: the docstring ends `the residual is W14a item 20's (F-m8, F-m1).`, which keeps round 1's F-m8 reference beside the new F-m1 one.
  - Trace: Step 2.2.
- Step 3.2: item 21 also names the `camera_live` consent fix (Step 2.7) so that the round's one line records everything the round changed.
  - Trace: Step 3.2.
- Step 1.2: `--collect-only` was run without `-q`; `addopts = "-q"` already applies it, and doubling it prints only per-file counts.
  - Trace: Step 1.2.
- Assumption (unattended): `fabrik-data` was not run: this round changes no schema; migration 0016 is round 1's, untouched and on 0015, and `schemaChange` is not raised for this stage.

## Blockers

None.

## Release Summary

Round 2 touches 5 files on top of round 1's staged tree (36 insertions, 11 deletions): `docs/DECISIONS.md`, `services/api/cotraining/app/erasure/commands.py` (comments only), `services/api/tests/app/snaps_support.py`, `services/api/tests/app/test_erasure_commands.py` (comment only) and `services/api/tests/test_media_job.py`. They are staged and not committed. No behaviour, route, contract, setting, migration, infra or dependency change: migration 0016 is round 1's, on 0015, and `apiMinReplicas` stays 0. The main session commits. Because round 1's rebase conflicted, the seals need a fresh review and union review of this tree. Nothing is deployed. Item 18's hosted checks stay David's.
