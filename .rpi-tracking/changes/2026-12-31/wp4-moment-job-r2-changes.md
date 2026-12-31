<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-moment-job-r2 | agent: implement:wp4-moment-job-r2 -->
# Changes: wp4-moment-job-r2 (integration round 2 of the moment job, E4-5; W15j)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-moment-job-r2-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy` pause applies to gates, not to phase pauses)

Skill texts loaded: rpi-implement 1.0.4 | fc18a1a671ed and rpi-conventions 1.1.13 | 67c025802547, read in the platform checkout (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); both equal `SKILLS.lock.json`. fabrik-data did not run: no schema change, no migration. Repository rules: `C:/dev/af-wt/wp4-moment-job-r2/CLAUDE.md` (install `npm ci`, `uv sync --project services/api`; verify `node scripts/check.mjs`). No Agent tool is held; all work ran in this context.

## Summary

Round 1's staged, hand-resolved tree is kept as it was. The one break the integration caused, main's W15a consent rule refusing a camera Start without `consent_version`, is fixed in the two moment test helpers that start a camera session. Three cheap Minors from the carried round-1 review are fixed: RT36 (the tick's any-due read now ignores an ended session's moment; the pass's due read is unchanged), RT28 (the job's stale `except` comment), and RT31/RT32 (tests for a failing relay read and a failing give-up). RT29 is left and noted. Round 2 is recorded in one paragraph under the slice's DECISIONS section. `node scripts/check.mjs` exits 0 with the slice staged, after two reruns for shared-database and socket-load flakes in files this slice does not touch.

## Changes

### Added

- (none: every new test lives in an existing file)

### Modified

- `services/api/tests/app/test_moment_service.py` — the rig's camera Start passes `consent_version="s1-1", consent_locale="da"`; new `test_a_failed_give_up_is_named_by_class_and_the_run_goes_on` (parametrised over the foreground-ack and window-close give-ups, RT32); new `BreaksAfter` store fake and `test_a_failed_relay_read_is_named_by_class_and_rings_nothing` (RT31)
- `services/api/tests/db/test_moment_job_store.py` — `_started` passes consent on its camera Start; new `test_an_ended_session_moment_does_not_ring_the_tick` (RT36)
- `services/api/cotraining/adapters/db/moment_jobs.py` — `_ANY` adds `AND s.ended_at IS NULL`; `_FROM_DUE` and `_DUE` unchanged; module docstring says what `any_due` ignores
- `services/api/cotraining/jobs/moment.py` — the `except` comment now says it is a last-resort guard because `run_once` catches read failures itself; exit codes unchanged
- `docs/DECISIONS.md` — "### Integration round 2 (W15j, wp4-moment-job-r2)" with one paragraph, under the W15b section

### Removed

- (none)

## Validation

### Resolutions (task: check these first)

- No conflict marker: `git grep -nE "^(<<<<<<<|=======|>>>>>>>)" -- . ":!**/node_modules/**"` — pass (no output)
- `grep -c "ACCESS_TOKEN_ENV" scripts/secret-scan.mjs` — 1 (one allowlist entry, main's)
- `services/api/tests/test_settings.py:181` asserts 119 — pass (`uv run pytest tests/test_settings.py`)
- `test_composition.py` imports and sections, `AGENTS.md` lines, DECISIONS sections: verified by research (Codebase 2-5); `ruff check` (F811, F401) passes on the merged tree
- Start's `consent_version` change and the moment draw: production code unaffected (no moment-job path calls `start`); the two test Starts fixed in Phase 1

### Phase 1: Integration fix

- `cd services/api && uv run pytest tests/app/test_moment_service.py tests/test_moment_job.py tests/test_settings.py -q` — pass (no `consent_required` setup error)
- `uv run pytest tests/db/test_moment_job_store.py tests/db/test_migration_admin.py -q` — pass (19)

### Phase 2: Cheap Minors

- `uv run ruff format tests cotraining` then `uv run ruff check .` — pass
- `uv run pytest tests/app/test_moment_service.py -q -k "give_up or relay_read"` — pass (3)
- Negative control RT36: removed `AND s.ended_at IS NULL` from `_ANY` by hand, ran `-k ring_the_tick` — FAILED at the `any_due ... is False` assertion as expected; re-added the term by hand, `git diff --stat` empty (back to the staged bytes), test passes

### Phase 4: Project-wide validation

- `node scripts/check.mjs` (slice staged), run 1 — fail: 1 failed, 2765 passed. `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner`: the cluster-wide `ct_*` roles reported kept at downgrade were gone by the next query, a race with parallel slices on the shared Postgres. The test passed alone. Retry 1 of 12.
- `node scripts/check.mjs`, run 2 — fail: 4 failed, 2762 passed, in `tests/db/test_erasure_coverage.py` (2), `test_erasure_migration.py`, `test_erasure_store.py`: `OSError: [WinError 10055]` (socket buffer exhausted under load) and a `zz_probe` column set mismatch from a concurrent run. The three files passed alone (24). Retry 2 of 12.
- `node scripts/check.mjs`, run 3 — **pass**: all 18 steps ok (--fast); pytest 2766 passed; mobile jest 2017 passed; secret scan, infra verify, ruff, mypy, contracts, web all ok.
- `git diff --cached --stat -- apps services/api/migrations` — nothing (no `apps/` edit, no migration)

### Manual verification (pending human)

- The DECISIONS line reads as one round-2 record under the slice's own section — How to verify: read `docs/DECISIONS.md` around :1196-1223 — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `tests/app/test_moment_service.py` rig Start passes consent |
| Step 1.2 | `[x]` | `tests/db/test_moment_job_store.py` `_started` passes consent |
| Step 2.1 | `[x]` | `adapters/db/moment_jobs.py` `_ANY` plus docstring |
| Step 2.2 | `[x]` | `test_an_ended_session_moment_does_not_ring_the_tick`; negative control done |
| Step 2.3 | `[x]` | `jobs/moment.py` comment only |
| Step 2.4 | `[x]` | `test_a_failed_relay_read_is_named_by_class_and_rings_nothing` with `BreaksAfter` |
| Step 2.5 | `[x]` | `test_a_failed_give_up_is_named_by_class_and_the_run_goes_on[True/False]` |
| Step 3.1 | `[x]` | `docs/DECISIONS.md:1221` |
| Step 4.1 | `[x]` | check.mjs green on run 3 after 2 flake retries |
| Step 4.2 | `[x]` | ruff format applied to the new tests; nothing else needed |
| Step 4.3 | `[x]` | nothing beyond minor; settings count 119 unchanged |

## Additional or Deviating Changes

- RT31's fake makes every due read fail once the last admitted moment (`tail`) has fired, not only the relay's closing read.
  - Reason: the store cannot tell the relay read from a linger re-read; the loop's own `except` catches the re-reads, so the relay's `except` is what keeps `run_once` from raising. A working relay would ring for the after-deadline moment (as `test_a_failed_relay_is_named_by_class_only` shows), so `wake.rings == []` and `relayed == 0` prove the relay read failed and was caught. The test asserts `set(failures) == {"ConnectionError"}`, not an exact count.
  - Trace: Step 2.4
- RT32's foreground-ack case logs two failed outbox calls (the ack give-up and the window-close give-up both raise); the window-only case logs one. The test asserts those counts.
  - Trace: Step 2.5
- Installed per CLAUDE.md: `npm ci` and `uv sync --project services/api` (no new dependency; lockfiles unchanged).
  - Trace: out-of-band, task ("install what CLAUDE.md says")
- Staged my five edited files with `git add` so check.mjs's staged-diff secret scan covers them ("with the slice staged"). The r2 research and plan files stay untracked as the earlier stages left them. Nothing committed.
  - Trace: Step 4.1

## Blockers

None.

## Release Summary

Five files changed on top of round 1's staged tree: three test or comment edits and one SQL term in `moment_jobs.py` (the any-due read only), plus one DECISIONS paragraph. No migration, no dependency, no infra, no `apps/` change, no settings key (count stays 119 against main 9d8cb16; whichever of media-pipeline-r2 and live-channel-r2 lands later re-counts). Operator note: after this round, the tick no longer rings the moment job for a moment whose session has ended; the pass still reads and skips such a moment, so nothing that used to fire stops firing. Round 1's seals cover round 1's tree only, so this round goes to review again before the integrator's seal check.
