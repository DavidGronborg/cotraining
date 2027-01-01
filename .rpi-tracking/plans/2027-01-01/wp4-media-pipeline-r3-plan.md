<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-media-pipeline-r3 | agent: plan:wp4-media-pipeline-r3 -->
# Implementation Plan: wp4-media-pipeline round 3 (integration onto main bf2f5fb)

**Research:** `.rpi-tracking/research/2027-01-01/wp4-media-pipeline-r3-research.md`
**Date:** 2027-01-01
**Task kind:** change - round 3 integrates the staged slice with main and closes round 2's union-review findings RT1 to RT5
Recurrence verdict: DOWN - the class "a placeholder port wired until another slice lands, then never replaced" goes down because composition tests pin the snaps-backed probe and the warm adapter by class, and DECISIONS W15b items 7 and 8 point at the replacement

Repository rules: the worktree `C:/dev/af-wt/wp4-media-pipeline-r3` has a `CLAUDE.md`; every command below comes from it (`node scripts/check.mjs`, `uv run --directory services/api ...`). Paths are relative to the worktree. The plan was written unattended; nobody could be asked, and every assumption is logged under Open Decisions. The Agent tool was not available, so no subagent validation ran; the FACTS walk was done in this context.

## Overview

Resolve the twelve conflicted files keeping both sides whole, settle the `adapters/azure` design in DECISIONS (RT1), wire a snaps-backed `CaptureProbe` and a guarded single-flight `WarmProcessor` into the moment job (RT2), set the settings count to 136 (RT3), keep one definition of the two storage env names (RT4), fix the false Bicep comments (RT5), and record round 3 in one DECISIONS line.

## Objectives

### User Requirements

- "TWELVE FILES STILL HOLD CONFLICT MARKERS ... resolve every one, keeping both sides whole unless a design choice below says otherwise" - Source: task (STAGE-INPUT `task`)
- "docs/DECISIONS.md and docs/DEPLOY.md are resolved keep-both (check the order and wording)" - Source: task
- "tests/test_settings.py (the count becomes 136 = 103 + 5 push + 1 email + 10 moment + 7 live + 10 media; name every group in the comment, lines under 100 chars)" - Source: task
- F-M1 (RT1): "decide in DECISIONS which design the package follows, one docstring, one token path where feasible, both classes whole and both queues working" - Source: task; union review `.rpi-tracking/reviews/2026-12-31/wf-wave-wp4-media-pipeline-r2-union-review-carried.md:33`
- F-M2 (RT2): "wire a snaps-backed CaptureProbe over this slice's snaps table and decide WarmProcessor, with tests, so a moment whose snap pair was uploaded is not recorded missed; if that cannot be done safely, record why and name the follow-up" - Source: task; union review `:37`
- F-M3 (RT3): "the conflicts and the count" - Source: task; union review `:41`
- RT4: "one definition of STORAGE_ACCOUNT_ENV and CLIENT_ID_ENV" - Source: task; union review `:47`
- RT5: "the Bicep comment about the moment job's vaultSecretRefs is false on main: it uses tickSecretRefs and tickEnv" - Source: task; union review `:48`
- "Check the live channel's pg_notify and the moment job's outbox use do not collide with the media job" - Source: task
- "Record round 3 in one line in the slice's DECISIONS section" - Source: task
- Bounds: no apps/ or scripts/spikes/ edits; no dependency beyond round 2's; migration 0016 stays on 0015; no SKU, replica, retention or size raised; `apiMinReplicas` 0; `pushSender` as main has it; synthetic data only; no deploy, az, gh, eas or git remote call - Source: task
- Verification: "node scripts/check.mjs exits 0 with the slice staged and no conflict marker left" - Source: task

### Derived Objectives

- The probe reads only what `ct_jobs` may read (`snap_moments` whole, `snaps` whole) and needs no migration, setting or event - Derived from: research §Selected Approach 2
- The probe's time span is computed from settings and is shorter than `snap_min_gap_minutes`, pinned by a test - Derived from: research §Selected Approach 2
- The warm adapter never raises into `MomentService._keep_warm` and runs at most one `MediaProcessor.run_once` at a time - Derived from: research §Selected Approach 3, Alternative E
- `infra/verify.mjs` holds the merged truth (moment job on the tick lists, media job on its own lists) and its self-test passes - Derived from: research §Codebase (`infra/verify.mjs` conflicts)
- `vaultSecretRefs` is removed if it is unused and Bicep warns about it - Derived from: research §Codebase (`infra/main.bicep:453-457`, `:501-505`)

## Root Cause and Fix

N/A - change: an integration round, not a bug fix.

## Context

### Files this plan touches

- `infra/AGENTS.md` - modify (conflict at :21)
- `infra/main.bicep` - modify (conflicts at :453, :501; RT5; `vaultSecretRefs` at :464 possibly removed)
- `infra/verify.mjs` - modify (conflicts at :37, :332, :362, :526, :703; composed resolution)
- `services/api/AGENTS.md` - modify (conflicts at :5, :29, :42)
- `services/api/cotraining/adapters/azure/__init__.py` - modify (add/add docstring)
- `services/api/cotraining/adapters/azure/queue.py` - modify (add/add; both classes in one module)
- `services/api/cotraining/adapters/azure/config.py` - read-only reference (the one definition of `STORAGE_ACCOUNT_ENV`, `CLIENT_ID_ENV`, `STORAGE_SCOPE`)
- `services/api/cotraining/adapters/db/uow.py` - modify (docstring conflict at :12)
- `services/api/cotraining/adapters/db/captures.py` - add (`SqlCaptureProbe`)
- `services/api/cotraining/adapters/db/snaps.py` - read-only reference (`SqlMediaClaims`)
- `services/api/cotraining/adapters/db/moment_jobs.py` - read-only reference (SQL pattern)
- `services/api/cotraining/app/snaps/warm.py` - add (`WarmMedia`)
- `services/api/cotraining/app/snaps/processor.py` - read-only reference (`MediaProcessor.run_once`)
- `services/api/cotraining/app/moment/service.py` - modify (docstrings of `NoCaptureYet`, `NoWarmProcessing` only)
- `services/api/cotraining/app/ports.py` - read-only reference (`CaptureProbe`, `WarmProcessor` at :910-920)
- `services/api/cotraining/app/live/signals.py` - read-only reference (`MAPPED_TYPES`)
- `services/api/cotraining/domain/snaps.py` - modify (add pure `capture_span(settings)`)
- `services/api/cotraining/composition.py` - modify (conflicts at :137, :340; RT4 import; RT2 wiring in `build_moment_pass` at :571-604)
- `services/api/cotraining/settings.py` - read-only reference (timing keys at :89-118)
- `services/api/tests/fakes.py` - modify (conflicts at :10, :1378, :1423)
- `services/api/tests/http/conftest.py` - modify (conflict at :140)
- `services/api/tests/test_composition.py` - modify (conflict at :311; RT2 wiring tests)
- `services/api/tests/test_settings.py` - modify (conflict at :199; count 136)
- `services/api/tests/db/test_capture_probe.py` - add
- `services/api/tests/db/test_moment_job_store.py`, `services/api/tests/db/test_snaps_store.py`, `services/api/tests/db/support.py` - read-only reference (rig and seed helpers)
- `services/api/tests/app/test_warm_media.py` - add
- `services/api/tests/app/test_snap_commands.py` - modify (one collision test)
- `services/api/tests/domain/test_snaps.py` - modify (`capture_span` tests)
- `services/api/tests/azure/test_queue_wake.py`, `services/api/tests/test_azure_queue.py`, `services/api/tests/test_azure_blobs.py` - read-only (must pass unchanged)
- `services/api/tools/scan_allowlist.py` - modify only if `tools.scan` flags a literal the new code needs (expected: not needed)
- `docs/DECISIONS.md` - modify (check keep-both order and wording; RT1 decision; W15b items 7 and 8 pointer; W14a item 22)
- `docs/DEPLOY.md` - modify only if the order or wording check finds a fault
- `services/api/uv.lock` - not edited; `uv sync` in check.mjs must leave it unchanged

### Standards to follow

- `CLAUDE.md` (worktree) - commands, synthetic data, no secrets, AC-X12 stop list
- `AGENTS.md`, `services/api/AGENTS.md`, `infra/AGENTS.md` - package rules (read them before editing each package)
- A `ct_jobs` read is `text()` with `bindparam` types and one short `engine.connect()` per call - `cotraining/adapters/db/moment_jobs.py:55-90`
- Logs name a class, never a message or value (T7) - `cotraining/app/moment/service.py:236-238`
- Only `cotraining/adapters/azure` imports `azure.*` - `tests/test_azure_blobs.py:298-305`
- Integration-round shape (keep both; one DECISIONS line; count stated in the comment) - `docs/DECISIONS.md:1276` (W14a item 21)
- Lines under 100 characters (ruff)

### External dependencies

- None new. `azure-storage-blob==12.31.1` and `azure-identity==1.27.1` are round 2's (`services/api/pyproject.toml:16-17`, already in `uv.lock`). The Bicep CLI is needed by `infra/verify.mjs` (present on this machine per earlier rounds).

## Adjacent Code

- `services/api/cotraining/app/moment/service.py:219-246` - `MomentService` calls `warm.process` every wait step without a guard and `probe.captured` after `window_ends_at + grace`; it does not change: the new adapters carry the guard and the time rule.
- `services/api/cotraining/composition.py:538-553` (`build_media_job`) - builds `MediaProcessor` over `SqlMediaClaims`; the warm wiring reuses this construction, and `build_media_job` itself does not change.
- `services/api/cotraining/composition.py:608-625` (`_queue_wake`) - keeps `IDENTITY_ENDPOINT_ENV`, `IDENTITY_HEADER_ENV`, `WAKE_ENV`; only the two storage names become imports from `adapters/azure/config.py` (RT4).
- `services/api/cotraining/adapters/db/snaps.py:196-233` (`SqlMediaClaims`) - `FOR UPDATE SKIP LOCKED` claim; unchanged, it is what makes a warm run in the moment job safe beside the media job.
- `services/api/cotraining/app/live/signals.py:35,64` - `MAPPED_TYPES` excludes the snap event types, so no snap event reaches `pg_notify`; unchanged, pinned by one test.
- `services/api/cotraining/adapters/db/moment_jobs.py:37-42` - the moment job's outbox use (`snap_now:` dedupe keys); the media path writes no outbox row (`processor.py:26`); unchanged.
- `services/api/alembic/versions/0016_snaps.py` - unchanged (stays on 0015); `moment_id` stays unwritten.

## Simplest Version Considered

The smallest change that meets the letter of the task is the textual merge plus the count, with `NoCaptureYet` and `NoWarmProcessing` left wired and a follow-up named (research Alternative D). It leaves F-M2's defect in place: every hosted moment records `moment_missed` even when its pair was uploaded. This plan adds the probe, because it can be done safely with existing grants (research §Selected Approach 2), and the warm adapter, because the moment job already has the image, env and identity it needs and the claim is single-writer (§Selected Approach 3). The warm adapter has a recorded fallback (keep `NoWarmProcessing`) if its tests cannot pass. It does not unify the two token paths (Alternative A, rejected) and does not bind `snaps.moment_id` (Alternative C, needs a migration).

## Implementation Checklist

### [ ] Phase 1: Textual conflicts in docs and infra

<!-- parallelizable: false -->

- [ ] Step 1.1: Resolve `infra/AGENTS.md:21` keeping both sides' facts; reword any sentence that names only one job's lists so it says the moment job uses `tickSecretRefs`/`tickEnv` and the media job `mediaSecretRefs`/`mediaEnv`.
  - Why: research §The 12 files (`infra/AGENTS.md`); user requirement (resolve every conflict)
  - Success: no marker in the file; both jobs named with their lists
  - Validation: `git grep -n -e '^<<<<<<< ' -e '^=======$' -e '^>>>>>>> ' -- infra/AGENTS.md` prints nothing
- [ ] Step 1.2: Resolve the two comment conflicts in `infra/main.bicep` (:453-462 and :501-505). First comment: the media job and the moment job do not receive `vaultSecretRefs`; the tick and moment jobs use the tick references (W7 decision 1, W15b decision 13); the media job has its own list with the database URL and no push token (W14a). Second comment: the tick's references are used by the plan-lock, auto-plan and check-in steps and by the moment job; the media job has its own lists below. Drop every sentence that says a job "keeps vaultSecretRefs" (RT5).
  - Why: RT5; research §Codebase (`infra/main.bicep:453-457`, `:501-505`)
  - Success: no marker; no comment claims a job uses `vaultSecretRefs`
  - Validation: `grep -n "vaultSecretRefs" infra/main.bicep` shows only the definition (and its users, if any)
- [ ] Step 1.3: Decide `vaultSecretRefs` at `infra/main.bicep:464`: grep for users; if no resource uses it, run `node infra/verify.mjs` once; if Bicep reports `no-unused-vars` for it, delete the variable (and its now-orphan comment); if Bicep is silent, keep it and say so in the changes log. Do not change any other Bicep value.
  - Why: research §Codebase (`infra/verify.mjs:10-11,94-95` fails on any warning); bounds (no SKU, replica, retention, size change)
  - Success: `node infra/verify.mjs` reports no warning about `vaultSecretRefs`
  - Validation: `node infra/verify.mjs`
- [ ] Step 1.4: Resolve `infra/verify.mjs`'s five hunks as a composed merge, not a textual union: header (:37) states moment job = tick lists, media job = its own lists with the DB URL and no push token, plus theirs's STORAGE rule; `tickJobProblems` doc (:332) and body (:362) keep ours's moment-job branch (requires `momentJob` on `tickSecretRefs`/`tickEnv`) and theirs's media-job branch (requires `mediaSecretNames`/`mediaEnv`/`mediaJob` on its own lists), dropping both "has no DB access" claims; the self-test template (:526) holds both jobs in the merged shape; the self-test rows (:703) keep both sides' rows with each expected count recomputed against the merged template (the self-test strings naming `vaultSecretRefs` as text stay, research `:701-734`).
  - Why: research §Codebase (`infra/verify.mjs` conflicts, "riskiest file"); RT3
  - Success: no marker; `node infra/verify.mjs --self-test` (or the self-test mode check.mjs calls; read `scripts/check.mjs` for the exact flag) passes, and `node infra/verify.mjs` passes
  - Validation: the infra self-test step and infra verify step of `node scripts/check.mjs`, run alone first as `node infra/verify.mjs` with the self-test flag check.mjs uses
- [ ] Step 1.5: Resolve `services/api/AGENTS.md` (:5, :29, :42) keeping both sides' adapter and module lines; the `adapters/azure` line states the RT1 design (Step 2.1's wording).
  - Why: research §The 12 files; RT1
  - Success: no marker; one `adapters/azure` line naming both queue classes and the SDK-for-blobs rule
  - Validation: `git grep -n '^<<<<<<< ' -- services/api/AGENTS.md` prints nothing
- [ ] Step 1.6: Read the keep-both resolutions of `docs/DECISIONS.md` and `docs/DEPLOY.md`: sections in date order (W15b/W15f/W14e/W15k sections as main has them, W14a where round 2 put it), no duplicated paragraph, no sentence that one side's merge made false (in particular any DEPLOY.md sentence about which job uses which secret list or queue). Fix only what is wrong.
  - Why: user requirement ("check the order and wording")
  - Success: each section appears once, in order; no sentence says the moment job uses `vaultSecretRefs` or that the media job has no database access
  - Validation: `grep -n "^## " docs/DECISIONS.md` shows the order; `grep -n "vaultSecretRefs\|no database" docs/DEPLOY.md docs/DECISIONS.md` reviewed (manual)

### [ ] Phase 2: The azure package (RT1, RT4)

<!-- parallelizable: false -->

- [ ] Step 2.1: Replace the add/add docstring of `services/api/cotraining/adapters/azure/__init__.py` with one docstring: the only package under `cotraining` that imports `azure.*`; queues are REST over the standard library (`queue.py`: `AzureQueueWake`, async, the `moment-fires` doorbell with the Container Apps identity endpoint, W15b; `AzureQueueWakeup`, blocking, the `media-jobs` wake-up with an `azure.core` credential, W14a); blobs use the SDK because user-delegation SAS needs it (`blobs.py`); `config.py` holds the storage account and identity names.
  - Why: RT1; research §Selected Approach 1
  - Success: no marker; one docstring; `ruff check` clean
  - Validation: `uv run --directory services/api ruff check cotraining/adapters/azure`
- [ ] Step 2.2: Merge `services/api/cotraining/adapters/azure/queue.py` into one module with both classes whole: one module docstring naming both queues, both wires (`QUEUE_API_VERSION = "2021-08-06"` for the doorbell, `API_VERSION = "2023-11-03"` for the wake-up, each with the reason and the S-2 VERIFY note) and both token paths; the union of imports; main's constants, `QueueTransport`, `QueueWakeError`, `allowed_url`, `UrllibQueueTransport`, `AzureQueueWake` unchanged; the slice's `QUEUE`, `API_VERSION`, `RECEIVE_MAX`, `_WAKE_BODY`, `NotHttps`, `_open`, `AzureQueueWakeup` unchanged except that its local `type Opener = Callable[[Request, float], bytes]` is renamed `RequestOpener` (and its uses), because main imports `Opener` from `cotraining.adapters.push.transport`. Where both sides define the storage resource (`STORAGE_RESOURCE` vs `config.STORAGE_SCOPE`), keep both names and state in a comment that they name one resource (the scope is the resource plus `/.default`); do not change either value.
  - Why: RT1 ("both classes whole and both queues working"); research §The 12 files (`queue.py`), Alternative B rejected
  - Success: `tests/azure/test_queue_wake.py` and `tests/test_azure_queue.py` pass unchanged; mypy strict clean
  - Validation: `uv run --directory services/api pytest tests/azure/test_queue_wake.py tests/test_azure_queue.py` and `uv run --directory services/api mypy`
- [ ] Step 2.3: In `services/api/cotraining/composition.py:561-565`, delete the local `STORAGE_ACCOUNT_ENV` and `CLIENT_ID_ENV` and import them from `cotraining.adapters.azure.config`; `IDENTITY_ENDPOINT_ENV`, `IDENTITY_HEADER_ENV` and `WAKE_ENV` stay in composition, built from the imported names.
  - Why: RT4
  - Success: `git grep -n 'STORAGE_ACCOUNT_ENV = \|CLIENT_ID_ENV = ' -- services/api/cotraining` shows only `adapters/azure/config.py`; existing wake tests pass
  - Validation: `uv run --directory services/api pytest tests/test_composition.py -k wake`

### [ ] Phase 3: Python keep-both conflicts and the count (RT3)

<!-- parallelizable: false -->

- [ ] Step 3.1: Resolve `services/api/cotraining/adapters/db/uow.py:12` as one docstring sentence naming both the live channel's `notify` buffer and the `snaps` store; no code change (both members sit outside the markers).
  - Why: research §Codebase (`uow.py` docstring only)
  - Success: no marker; `SqlUnitOfWork` still exposes `snaps` and `notify`
  - Validation: `uv run --directory services/api pytest tests/db/test_uow.py tests/db/test_live_notify.py tests/db/test_snaps_store.py`
- [ ] Step 3.2: Resolve `services/api/cotraining/composition.py:137` and `:340`: the `Container` dataclass keeps both `live` and `snaps` optional fields (default `None`), then `Storage` and `storage()` as theirs has them; `build_container` passes both `live=` and `snaps=`; the module-top azure imports (`AzureBlobEraser`, `AzureBlobStore`, `blob_service`, `AzureQueueWakeup`) and the `TYPE_CHECKING` import of `AzureQueueWake` both stay.
  - Why: research §Codebase (`composition.py:43-44,102,137-170,340-360`)
  - Success: no marker; `python -c "import cotraining.composition"` under uv succeeds
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 3.3: Resolve `services/api/tests/fakes.py` (:10, :1378, :1423): the import list takes the union (incl. `Awaitable`); the `FakeUnitOfWork` constructor takes both `live` and `snaps`; the body keeps `_live`, `notified` and `_saved_snaps`; `commit` and `rollback` handle both the notify buffer and the snaps snapshot (read both sides' versions and keep every statement).
  - Why: research §The 12 files (`tests/fakes.py`)
  - Success: no marker; app tests of both sides pass
  - Validation: `uv run --directory services/api pytest tests/app`
- [ ] Step 3.4: Resolve `services/api/tests/http/conftest.py:140` passing both `live=` and `snaps=`.
  - Why: research §The 12 files
  - Success: no marker; http tests pass
  - Validation: `uv run --directory services/api pytest tests/http`
- [ ] Step 3.5: Resolve `services/api/tests/test_composition.py:311` keeping both test groups whole (ours: moment builders and wake; theirs: storage and media job).
  - Why: research §The 12 files
  - Success: no marker; every test of both groups present and passing
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 3.6: Resolve `services/api/tests/test_settings.py:199` as `assert len(names) == 136`, with the comment continuing the existing lines and naming every group, each line under 100 characters, e.g. `# + 5 push keys (W14c), + 1 email sender key (W14d), + 10 moment-job keys (W15b, W15f)` / `# + 7 live channel keys (W14e), + 10 media pipeline keys (W14a)`.
  - Why: RT3; user requirement (136 = 103 + 5 + 1 + 10 + 7 + 10)
  - Success: test passes; `EXPECTED` unchanged
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 3.7: Confirm no marker is left anywhere.
  - Why: user requirement ("no conflict marker left")
  - Success: empty output
  - Validation: `git -C C:/dev/af-wt/wp4-media-pipeline-r3 grep -n -e '^<<<<<<< ' -e '^>>>>>>> ' -e '^=======$'`

### [ ] Phase 4: The snaps-backed capture probe (RT2)

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `capture_span(settings) -> timedelta` to `services/api/cotraining/domain/snaps.py`: `moment_late_catchup_seconds + foreground_ack_seconds + snap_window_seconds + snap_upload_grace_seconds` (275 s with the defaults), documented as "a trigger is never earlier than `fire_at` nor later than the catch-up, and the window and grace follow it".
  - Why: research §Selected Approach 2; no new setting (the count must stay 136)
  - Success: pure function, no literal numbers (AC-X1 scan clean)
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 4.2: Add tests to `services/api/tests/domain/test_snaps.py`: `capture_span(DEFAULTS)` equals 275 s; and `capture_span(DEFAULTS) < timedelta(minutes=DEFAULTS.snap_min_gap_minutes)` (two moments of one session never share a snap).
  - Why: research §Open Decisions (the test pins the relation)
  - Success: both tests pass; the second fails if a timing default grows past the gap
  - Validation: `uv run --directory services/api pytest tests/domain/test_snaps.py`
- [ ] Step 4.3: Add `services/api/cotraining/adapters/db/captures.py` with `SqlCaptureProbe(engine, settings)` implementing `CaptureProbe`: one `engine.connect()` per call, a constant `text()` with `bindparam` (`moment_id` UUID, `span_seconds` float) in the shape of `moment_jobs.py:37-52`: `SELECT count(DISTINCT s.side) = 2 FROM snap_moments m JOIN snaps s ON s.planned_session_id = m.planned_session_id WHERE m.id = :moment_id AND s.status IN ('uploaded', 'processing', 'ready', 'failed') AND s.uploaded_at >= m.fire_at AND s.uploaded_at < m.fire_at + make_interval(secs => :span_seconds)`; `fire_at` is never returned or logged; `__repr__` names the class only. Module docstring: `ct_jobs` only (SELECT on `snap_moments` at `0015_snap_moments.py:94` and on `snaps` at `0016_snaps.py:98`), wired only by `build_moment_pass`; the time rule replaces a `moment_id` binding until the follow-up (DECISIONS W14a item 1).
  - Why: RT2; research §Selected Approach 2, Alternative C rejected
  - Success: mypy strict and ruff clean; no migration or grant change
  - Validation: `uv run --directory services/api mypy` and `uv run --directory services/api ruff check`
- [ ] Step 4.4: Add `services/api/tests/db/test_capture_probe.py` on the rig of `tests/db/test_moment_job_store.py` and the snap seeding of `tests/db/test_snaps_store.py` (synthetic users only), connecting as `ct_jobs`: (a) a front and a back `uploaded` inside the span is captured; (b) only one side is not; (c) a pair uploaded before `fire_at` or at `fire_at + span` is not; (d) a pair of another session is not; (e) a `rejected` or `pending_upload` side does not count, a `ready` or `failed` one does; (f) a pair uploaded for the session's next moment (`fire_at` + `snap_min_gap_minutes`) does not count for this one; (g) `ct_api` cannot run the read (no SELECT on `snap_moments.fire_at`).
  - Why: RT2 ("with tests"); research §Implementation impact
  - Success: seven cases pass
  - Validation: `uv run --directory services/api pytest tests/db/test_capture_probe.py` (tests/db retry rule applies)

### [ ] Phase 5: The guarded warm processor (RT2)

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/cotraining/app/snaps/warm.py` with `WarmMedia(processor: MediaProcessor, log: Callable[[str], None] = <the default logger `MomentService` uses for its `log` argument>)` implementing `WarmProcessor`: `process(moment_id)` returns at once if a run is in flight (an `asyncio.Lock` checked with `locked()`), else holds the lock for one `await processor.run_once()`; any `Exception` is caught and logged as `media: warm run failed <ClassName>` (class name only, T7) and never raised. No `azure` import.
  - Why: research §Selected Approach 3 and Alternative E (`_keep_warm` has no guard)
  - Success: mypy strict clean; `tests/test_azure_blobs.py`'s import guard still passes
  - Validation: `uv run --directory services/api pytest tests/test_azure_blobs.py`
- [ ] Step 5.2: Add `services/api/tests/app/test_warm_media.py` with a fake processor: (a) `process` runs `run_once` once; (b) a raising `run_once` is swallowed and logged by class name, with no message text in the log; (c) two concurrent `process` calls while one run is held open produce one `run_once`; (d) after the run ends, the next call runs again.
  - Why: RT2 ("decide WarmProcessor, with tests"); research §Implementation impact
  - Success: four tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_warm_media.py`
- [ ] Step 5.3: Amend the docstrings of `NoCaptureYet` and `NoWarmProcessing` in `services/api/cotraining/app/moment/service.py:128-140`: they are the fallbacks when `build_moment_pass` has no storage account (warm) and the test doubles; production uses `SqlCaptureProbe` and `WarmMedia` (W14a item 22). No code change.
  - Why: RT2; research §Implementation impact
  - Success: no "until wp4-media-pipeline" text left in `service.py`
  - Validation: `grep -n "until .wp4-media-pipeline" services/api/cotraining/app/moment/service.py` prints nothing

### [ ] Phase 6: Wiring and its tests (RT2)

<!-- parallelizable: false -->

- [ ] Step 6.1: In `build_moment_pass` (`services/api/cotraining/composition.py:571-604`): `probe=SqlCaptureProbe(engine, settings)` always (the database is already required); `warm=WarmMedia(MediaProcessor(claims=SqlMediaClaims(engine), blobs=media.blobs, clock=clock, settings=settings))` when `storage(clock, settings)` is not `None`, else `NoWarmProcessing()`. Remove the "PLACEHOLDER until wp4-media-pipeline" comment; update the docstring (capture from `snaps` by the time rule; warm processing only with a storage account, the media job stays the backstop). Nothing connects at build time.
  - Why: RT2; research §Selected Approach 2 and 3, pattern `composition.py:538-553`
  - Success: no socket or connection at build; mypy clean
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 6.2: Add to `services/api/tests/test_composition.py` (after the merged groups, same socket-forbidding `monkeypatch` style as `:313-330`): (a) with a database URL and no `CT_STORAGE_ACCOUNT`, the built pass's service has an `SqlCaptureProbe` probe and a `NoWarmProcessing` warm; (b) with a synthetic valid storage account name too, it has `WarmMedia`; (c) neither build opens a socket. Read the private attributes the existing moment-builder tests already read; if none exist, assert through `isinstance` on the attributes `MomentService.__init__` stores (`_probe`, `_warm`).
  - Why: RT2; derived objective (composition tests pin the classes: recurrence mechanism)
  - Success: three tests pass; they fail if a placeholder is wired back
  - Validation: `uv run --directory services/api pytest tests/test_composition.py -k "moment"`
- [ ] Step 6.3: Add one test to `services/api/tests/app/test_snap_commands.py`: every `SnapEventKind` value maps to no live signal (`signals_for` returns `()` for each snap event type), so the media path publishes nothing on `ct_live`.
  - Why: user requirement (collision check); research §Codebase (`signals.py:35,64`, `domain/snaps.py:73-75`)
  - Success: test passes; fails if a snap event is added to `MAPPED_TYPES`
  - Validation: `uv run --directory services/api pytest tests/app/test_snap_commands.py`

### [ ] Phase 7: Decisions

<!-- parallelizable: false -->

- [ ] Step 7.1: In `docs/DECISIONS.md`, W14a section, add item 22 (one line): "Integration round 3 on main bf2f5fb (slice wp4-media-pipeline-r3, 2027-01-01): keep-both merge with wp4-moment-job, push switch and wp4-live-channel; `adapters/azure` is stdlib REST for queues, SDK for blobs, two named token paths until S-2 verifies the doorbell (RT1); the moment job captures by `SqlCaptureProbe` (a front and back pair uploaded in `[fire_at, fire_at + capture_span)`, span < `snap_min_gap_minutes`) and warms by a single-flight, swallow-and-log `WarmMedia` with a storage account (RT2); 136 settings (RT3); one definition of the storage env names (RT4); Bicep comments corrected (RT5); no pg_notify or outbox collision (snap events are unmapped, the media path writes no outbox row); follow-ups: bind `snaps.moment_id` (grants revision, David), one token path after S-2."
  - Why: user requirements ("Record round 3 in one line", RT1 "decide in DECISIONS")
  - Success: one new numbered line in W14a; no other W14a line changed
  - Validation: `grep -n "^22\. \*\*Integration round 3" docs/DECISIONS.md`
- [ ] Step 7.2: Under W15b items 7 and 8 (`docs/DECISIONS.md:1206-1207`), append one pointer sentence each: "Replaced at integration by W14a item 22." Do not rewrite the items.
  - Why: research §Implementation impact; recurrence mechanism (the placeholder points at its replacement)
  - Success: both items carry the pointer
  - Validation: `grep -c "Replaced at integration by W14a item 22" docs/DECISIONS.md` prints 2

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Stage the slice (`git -C C:/dev/af-wt/wp4-media-pipeline-r3 add -A` over the edited paths only, never `.agentfabrikken/` or `data/`) and run project-wide validation.
  - Commands: `git -C C:/dev/af-wt/wp4-media-pipeline-r3 grep -n -e '^<<<<<<< ' -e '^>>>>>>> '` (empty), then `node scripts/check.mjs` from the worktree root. If it fails only in tests/db with XX000 on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun up to 12 times, noting each retry in the changes log.
- [ ] Step 8.2: Fix minor issues inline (ruff format, lint, mypy, line length, an allowlist entry in `services/api/tools/scan_allowlist.py` only if `tools.scan` flags a literal the new code truly needs).
- [ ] Step 8.3: For anything beyond minor (a `verify.mjs` self-test count that cannot be reconciled, a warm-adapter test that cannot pass, a probe case that reveals the time rule is wrong): stop, document, and hand back to Review. For the warm adapter the recorded fallback is to keep `NoWarmProcessing` wired and name the follow-up in item 22.
- [ ] Step 8.4: Confirm `services/api/uv.lock` and `services/api/pyproject.toml` are unchanged from round 2's staged state and no file under `apps/` or `scripts/spikes/` changed.
  - Commands: `git -C C:/dev/af-wt/wp4-media-pipeline-r3 diff --stat -- services/api/uv.lock services/api/pyproject.toml apps scripts/spikes services/api/alembic` (empty against the staged round-2 state)

## Success Criteria

### Automated (scriptable - Implement runs the command)

- No conflict marker left - Command: `git -C C:/dev/af-wt/wp4-media-pipeline-r3 grep -n -e '^<<<<<<< ' -e '^>>>>>>> '` prints nothing - Traces to: user requirement (RT3)
- The whole check passes - Command: `node scripts/check.mjs` exits 0 - Traces to: user requirement (Verification)
- The count is 136 - Command: `uv run --directory services/api pytest tests/test_settings.py` - Traces to: RT3
- Both queue adapters work unchanged - Command: `uv run --directory services/api pytest tests/azure/test_queue_wake.py tests/test_azure_queue.py` - Traces to: RT1
- The probe's seven cases - Command: `uv run --directory services/api pytest tests/db/test_capture_probe.py` - Traces to: RT2
- The warm adapter's four cases - Command: `uv run --directory services/api pytest tests/app/test_warm_media.py` - Traces to: RT2
- The wiring pins - Command: `uv run --directory services/api pytest tests/test_composition.py` - Traces to: RT2
- One definition of the env names - Command: `git -C C:/dev/af-wt/wp4-media-pipeline-r3 grep -n -e 'STORAGE_ACCOUNT_ENV = ' -e 'CLIENT_ID_ENV = ' -- services/api/cotraining` prints only `adapters/azure/config.py` - Traces to: RT4
- Infra verify and self-test - Command: `node infra/verify.mjs` (and its self-test mode as check.mjs runs it) - Traces to: RT5, research (`verify.mjs`)

### Manual (requires human verification - Review surfaces, Implement does not fake-pass)

- DECISIONS and DEPLOY read in order, no duplicated or falsified sentence - How to verify: read the W14a, W14e, W15b, W15f sections and DEPLOY's job and queue paragraphs side by side with main's `git show bf2f5fb:docs/DECISIONS.md` - Traces to: user requirement ("check the order and wording")
- The RT1 design decision reads as a decision (which design, why, follow-up) - How to verify: read W14a item 22 and the `adapters/azure/__init__.py` docstring - Traces to: RT1
- The hosted warm path (a real storage account, a real pair) - How to verify: next hosted run with David's devices (S-2 VERIFY list); not runnable here (no deploy) - Traces to: RT2, ADR-03

## Testing

Characterisation first: before any resolution, the existing tests of both sides are the characterisation. `tests/azure/test_queue_wake.py` (main's doorbell), `tests/test_azure_queue.py` (the slice's wake-up), the moment-service tests in `tests/app/test_moment_service.py` and the media tests (`tests/app/test_media_processor.py`, `tests/test_media_job.py`) must pass unchanged after the merge; none of their files is edited. New behaviour is covered by `tests/domain/test_snaps.py` (span and its relation to the gap), `tests/db/test_capture_probe.py` (the probe against Postgres as `ct_jobs`), `tests/app/test_warm_media.py` (guard and single-flight), `tests/test_composition.py` (wiring) and one collision test in `tests/app/test_snap_commands.py`. Negative controls: case (b), (c), (d), (f) of the probe must read not-captured; composition test (a) must see `NoWarmProcessing` without storage; temporarily wiring `NoCaptureYet()` back must make composition test (a) fail (run it once by hand, then re-apply Step 6.1's edit and rerun; never restore from a temp copy, and never `git checkout` a file that holds unstaged round-3 work). The infra self-test rows are the negative controls of `verify.mjs`. The suite runner is `node scripts/check.mjs`.

Why it was not caught: N/A - change, not a bug.

## Falsifiable Verification

- Every conflict is resolved. Fails when: `git grep -n '^<<<<<<< '` prints any line, or `node scripts/check.mjs` exits non-zero.
- A moment whose front and back snaps were uploaded inside its span is recorded captured, not missed. Fails when: `tests/db/test_capture_probe.py` case (a) reads `False`, or composition test (a) finds `NoCaptureYet` wired.
- Two moments of one session cannot share a snap. Fails when: `capture_span(DEFAULTS) >= timedelta(minutes=snap_min_gap_minutes)` in `tests/domain/test_snaps.py`, or probe case (f) reads `True`.
- The warm adapter never ends a moment's task and never runs two processors at once. Fails when: `tests/app/test_warm_media.py` case (b) sees an exception escape or case (c) counts two `run_once` calls.
- Both queue classes work as before. Fails when: any test in `tests/azure/test_queue_wake.py` or `tests/test_azure_queue.py` fails or had to be edited.
- The settings count is 136 with every group named. Fails when: `tests/test_settings.py` fails, or a comment line is 100 characters or more (ruff E501).
- The env names are defined once. Fails when: the grep in Success Criteria prints a second file.
- No Bicep comment claims a job uses `vaultSecretRefs`. Fails when: `grep -n "keeps vaultSecretRefs" infra/main.bicep` prints a line, or `node infra/verify.mjs` reports a warning.
- No snap event reaches `pg_notify`. Fails when: the collision test in `tests/app/test_snap_commands.py` finds a signal for a snap event.
- No bound was crossed. Fails when: `git diff` against round 2's staged state shows a change in `uv.lock`, `pyproject.toml`, `alembic/`, `apps/`, `scripts/spikes/`, or any Bicep SKU, replica, retention, size, `apiMinReplicas` or `pushSender` value.

## Bug Class and Guard

N/A - change: an integration round with review findings, not a bug fix.

## Risks

- `infra/verify.mjs` self-test counts do not reconcile after the composed merge - Mitigation: recompute each expected count against the merged template, run the self-test alone before check.mjs; if a row cannot hold, stop (Step 8.3).
- Bicep warns on an unused `vaultSecretRefs` - Mitigation: Step 1.3 deletes it only on a warning; no resource value changes.
- The probe's time rule misattributes a pair if timing defaults change - Mitigation: the domain test pins span < gap; the follow-up (bind `moment_id`) replaces it.
- A warm run in the moment job uses memory (Pillow) in a job sized for waiting - Mitigation: single-flight, one snap at a time as `run_once` already does; no size change is allowed, so if a hosted run shows pressure the fallback is `NoWarmProcessing` (recorded in item 22's follow-up); the media job stays the backstop.
- The warm adapter calls `run_once` every wait step (1 s), one claim query each - Mitigation: the claim with no candidate is an indexed read (`ix_snaps_status_claimed`); single-flight prevents stacking; acceptable for a 275 s window.
- Renaming the slice's `Opener` breaks a test import - Mitigation: research found `tests/test_azure_queue.py:16` imports `_open`, not `Opener`; grep for `Opener` in tests before renaming.
- `tests/db` flakes (XX000 on `ct_owner`, deadlock) or jest timeouts under David's parallel check.mjs - Mitigation: wait and rerun up to 12 times, note each retry.
- Importing `config.py` into composition at module top pulls `azure.identity` at import - Mitigation: composition already imports `adapters/azure` modules at top (`composition.py:43-44`); `test_import_reads_no_environment_and_opens_no_socket` must still pass.

## Open Decisions (resolve before implementing)

None blocks the plan; each was taken unattended and David may override any at the plan gate.

- Probe time rule instead of a `moment_id` binding (a front and a back snap with `uploaded_at` in `[fire_at, fire_at + capture_span)`) - Recommended: take it; exact while windows cannot overlap, pinned by a test. Impact if deferred: every hosted moment stays `moment_missed`. The binding is a grants revision (schema change), David's.
- Which statuses count as captured - Recommended: `uploaded`, `processing`, `ready`, `failed` (the user did capture; a processing failure is not a missed capture); exclude `pending_upload`, `rejected`, `expired`, `erased`. Impact if deferred: none; a narrower set would record a moment missed for a processing fault.
- Warm processing wired in the moment job (guarded, single-flight, only with a storage account) - Recommended: take it (ADR-03's warm path, AC-4.13's 10 s p90). Fallback: keep `NoWarmProcessing`; cost is the media job's KEDA cold start after the window.
- RT1: two token paths stay, each named; the package rule is stdlib REST for queues, SDK for blobs - Recommended: take it now; unify after S-2's hosted VERIFY (Alternative A rejected: it rewrites main's tested wire).
- One `queue.py` with both classes rather than a second module - Recommended: one module (keeps both sides' test imports); fallback Alternative B if the file is judged too long.
- `vaultSecretRefs` delete-or-keep - Recommended: delete only if Bicep warns.
- Carried from round 2: the F-m1 residual, the best-effort second erase, the item 18 hosted checks - David's, unchanged.

## Out of Scope

- Binding `snaps.moment_id` and a `moment_captured` event - Reason: needs a grants revision (0016 stays on 0015); named follow-up.
- Unifying the two queue token paths - Reason: rewrites main's tested class while S-2's VERIFY is open; named follow-up.
- The `moment.ack` producer (in-socket ack) - Reason: live-channel follow-up (DECISIONS W15b item 6).
- Any change under `apps/` or `scripts/spikes/` - Reason: task bounds.
- Any new dependency, migration or setting key - Reason: task bounds; the count must be 136.
- Any SKU, replica count, retention, size, `apiMinReplicas` or `pushSender` change - Reason: task cost bounds.
- Deploy, az, gh, eas, git remote, commit - Reason: task bounds; commits are the main session's, the merge is David's.
