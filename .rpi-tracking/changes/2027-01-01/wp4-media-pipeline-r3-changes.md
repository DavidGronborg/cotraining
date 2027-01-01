<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-media-pipeline-r3 | agent: implement:wp4-media-pipeline-r3 -->
# Changes: wp4-media-pipeline round 3 (integration onto main bf2f5fb)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-media-pipeline-r3-plan.md`
**Implementation date:** 2027-01-01
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy `pause` is the workflow's gate setting, and this stage has no gate)

Repository rules: the worktree `C:/dev/af-wt/wp4-media-pipeline-r3` has a `CLAUDE.md` and `AGENTS.md`; every command came from them. Skill texts: rpi-implement v1.0.4 | fc18a1a671ed and rpi-conventions v1.1.13 | 67c025802547 (the platform copy, read at `## Running unattended`; the preloaded copy has the same header). Both match `SKILLS.lock.json`. fabrik-data v1.0.1 | 960379dedae6 was preloaded and not run: this round changes no schema (no migration, no grant; the probe reads with the existing `ct_jobs` grants). The Agent tool was not available; all work ran in this context.

## Summary

Round 3 resolves the twelve conflicted files keeping both sides whole and closes round 2's union-review findings. RT1: `adapters/azure` follows one rule, recorded in DECISIONS W14a item 22 and in one package docstring: queues are REST over the standard library, and the SDK is used only for blob signing. Both queue classes stay whole in one `queue.py`, with their two token paths named. RT2: the moment job's placeholders are replaced. `SqlCaptureProbe` is a `ct_jobs` read of `snaps` by a time rule, with `capture_span` below `snap_min_gap_minutes`. `WarmMedia` is a single-flight, never-raising warm run over `MediaProcessor.run_once`, wired only with a storage account. Both have tests, and the probe's tests ran against a real Postgres. RT3: the conflicts are gone and the settings count is 136, with every group named. RT4: `CT_STORAGE_ACCOUNT` and `AZURE_CLIENT_ID` are defined once, in `adapters/azure/config.py`. RT5: the false Bicep comments are rewritten, and the now-unused `vaultSecretRefs` is removed, because Bicep warned about it and `verify.mjs` fails on any warning. The collision check found none: no snap event is live-mapped (pinned by a test), and the media path writes no outbox row.

Rework 2 (the round-3 review, Needs Rework: F-M1, F-M2, F-m1 to F-m3) kept `WarmMedia` and fixed it rather than falling back to `NoWarmProcessing`. `process` now starts the run as a background task the adapter owns and returns at once, so no moment awaits a run (F-M1). A new port method, `WarmProcessor.settle(until)`, is called by `MomentPass` after its moments' gather with the pass deadline: it waits for a run in flight on the injected clock and abandons it at the deadline, leaving its claims to the lease. A warm run that released a snap re-wakes the media job after the retry backoff, and one that left a snap `processing` (a per-snap error or an abandoned run) after the claim lease, through the `AzureQueueWakeup` that `storage()` already built (F-M2, RT21). `credential(environ)` takes the client id from the same environment as the account (F-m1). A `MomentPass` test with a held warm run pins that the window give-up and the probe come on time and that the pass ends at its deadline with the run cancelled (F-m2). The probe's Postgres status table has an `expired` row (F-m3).

## Changes

### Added

- `services/api/cotraining/adapters/db/captures.py` — `SqlCaptureProbe` (`CaptureProbe`, `ct_jobs` only): a front and a back snap of the moment's session in `CAPTURED_STATUSES` with `uploaded_at` in `[fire_at, fire_at + capture_span)`; one boolean, no instant returned or logged
- `services/api/cotraining/app/snaps/warm.py` — `WarmMedia` (`WarmProcessor`): single flight (`asyncio.Lock`, a call returns at once while a run is in flight), any exception logged as `media: warm run failed <Class>` and swallowed; no `azure` import
- `services/api/tests/db/test_capture_probe.py` — the probe on Postgres as `ct_jobs`: pair inside the span; one side only; before `fire_at` / at the span's end (half-open); another session's pair; status table (uploaded, processing, ready, failed count; pending_upload, rejected, erased do not); the next moment's pair counts for it and not this one; `ct_api` cannot run the read (42501)
- `services/api/tests/app/test_warm_media.py` — runs once; a raise is swallowed and logged by class only; concurrent calls share one run; the next call runs again after a run (and after a raise)
- `.rpi-tracking/changes/2027-01-01/wp4-media-pipeline-r3-changes.md` — this log

### Modified

- `infra/AGENTS.md` — conflict resolved: the moment job on the tick's lists (`tickSecretRefs`, `tickEnv`, which carry the Expo token since W14c), the media job on its own lists; verify.mjs checks both, plus STORAGE
- `infra/main.bicep` — both comment conflicts resolved (RT5: no comment says a job keeps `vaultSecretRefs`); the unused `var vaultSecretRefs` removed (Bicep `no-unused-vars`); no other value changed
- `infra/verify.mjs` — composed resolution: header (moment on the tick lists, media on its own lists, STORAGE rule); `tickJobProblems` doc and body (main's moment branch, the slice's media branch, main's "media has no DB access" loop dropped); `storageAccessProblems` kept; self-test comment; self-test rows: main's moment rows (via `momentWith`) and the slice's media rows, with four rows dropped that no longer apply to the merged template (see Deviations) and one recomputed (`moment job given the media env`, 2)
- `services/api/AGENTS.md` — three conflicts resolved (overview: the media job processes snaps, the moment job probes `snaps`, the W14a media-pipeline sentence; both `jobs` bullets; the D6 bullet plus one media sentence); the `adapters/azure` line states the RT1 rule and names both queue classes; the Moment job bullet names `WarmMedia` and `SqlCaptureProbe`
- `services/api/cotraining/adapters/azure/__init__.py` — one docstring (RT1): the package rule, the two queue classes, blobs over the SDK, config as the one home of the env names, the follow-up
- `services/api/cotraining/adapters/azure/queue.py` — add/add merged: one module docstring naming both queues, the rule and both token paths; union of imports; main's doorbell code unchanged; the slice's wake-up code unchanged except `type Opener` renamed `RequestOpener` (main imports the push transport's `Opener`); a comment ties `STORAGE_RESOURCE` to `config.STORAGE_SCOPE`
- `services/api/cotraining/adapters/azure/config.py` — `storage_account(environ=None)` takes an optional environment mapping (default the process environment), so the moment pass's injected `environ` decides its warm wiring
- `services/api/cotraining/adapters/db/uow.py` — docstring conflict: one sentence naming `snaps` and `notify`
- `services/api/cotraining/composition.py` — `Container` keeps `live` and `snaps`, then `Storage`/`storage()`; `build_container` passes both; RT4 import of the two env names from `adapters/azure/config`; `storage(..., environ=None)`; `build_moment_pass` wires `SqlCaptureProbe(engine, settings)` and `WarmMedia(MediaProcessor(...))` with a storage account, else `NoWarmProcessing()`; the PLACEHOLDER comment removed and the docstring updated
- `services/api/cotraining/app/moment/service.py` — docstrings of `NoCaptureYet` and `NoWarmProcessing` only (test double / no-storage fallback; production wiring named)
- `services/api/cotraining/app/snaps/__init__.py` — docstring names `warm.WarmMedia`
- `services/api/cotraining/domain/snaps.py` — pure `CAPTURED_STATUSES` and `capture_span(settings)` (catch-up + ack + window + grace; 275 s with the defaults)
- `services/api/tests/fakes.py` — three conflicts: imports take `Awaitable`; `FakeUnitOfWork` takes `live` and `snaps`; keeps `_live`, `notified` and `_saved_snaps` (commit and rollback already handled both, outside the markers)
- `services/api/tests/http/conftest.py` — both `live=` and `snaps=`
- `services/api/tests/test_composition.py` — both test groups kept whole; two RT2 wiring tests (probe is `SqlCaptureProbe`, warm `NoWarmProcessing` without storage and `WarmMedia` with it, by the process environment and by an injected one; sockets refused)
- `services/api/tests/test_settings.py` — 136, the comment names every group, lines under 100 characters
- `services/api/tests/domain/test_snaps.py` — `capture_span` is 275 s, `capture_span` < `snap_min_gap_minutes`, the captured-status set
- `services/api/tests/app/test_snap_commands.py` — collision test: each `SnapEventKind` is outside `MAPPED_TYPES` and `signals_for` returns `()`
- `docs/DECISIONS.md` — W14a item 22 (round 3, one line; the RT1 decision, RT2 design, follow-ups); W15b items 7 and 8 end with "Replaced at integration by W14a item 22."
- `docs/DEPLOY.md` — the keep-both paragraphs contradicted each other ("the media job still gets no database secret" beside "the moment job gets no database secret"): one paragraph now states the tick, moment and media jobs' database wiring, the media paragraph keeps its own heading, and the moment paragraph states the probe and the warm run (no template change, the log line of a failed warm run)

### Removed

- `infra/main.bicep` `var vaultSecretRefs` — no resource used it after the merge; Bicep warned `no-unused-vars`, which `verify.mjs` refuses

## Validation

### Phase 1: Textual conflicts in docs and infra

- `git grep -n -e '^<<<<<<< ' -e '^=======$' -e '^>>>>>>> ' -- infra services/api/AGENTS.md` — pass (empty)
- `node infra/verify.mjs --self-test` — pass (every row ok)
- `node infra/verify.mjs` — first run FAIL: `Warning no-unused-vars: Variable "vaultSecretRefs" is declared but never used` (build and build-params); after removing the variable — pass ("all checks ok", bicep 0.43.8)
- `grep -n vaultSecretRefs infra/main.bicep` — only the comment noting its removal

### Phase 2: The azure package (RT1, RT4)

- `uv run --directory services/api ruff check` — one E501 in the merged docstring, fixed; then pass
- `uv run --directory services/api mypy` — pass (strict)
- `git grep -n -e 'STORAGE_ACCOUNT_ENV = ' -e 'CLIENT_ID_ENV = ' -- services/api/cotraining` — pass (only `adapters/azure/config.py`)

### Phase 3: Python conflicts and the count

- `git grep -n -e '^<<<<<<< ' -e '^>>>>>>> ' -e '^=======$'` (whole tree) — pass (empty)
- Characterisation, after the resolution and before any new code: `uv run pytest -q -x --ignore=tests/db` — pass (both sides' tests unchanged, incl. `tests/azure/test_queue_wake.py`, `tests/test_azure_queue.py`, `tests/app/test_moment_service.py`, `tests/app/test_media_processor.py`, `tests/test_media_job.py`, `tests/test_settings.py` at 136)

### Phase 4: Capture probe

- `uv run pytest tests/domain/test_snaps.py` — pass
- `COTRAINING_TEST_DB_PORT=4791 uv run pytest tests/db/test_capture_probe.py` — pass (13 cases), against a throwaway local `postgres:16.16` container on `127.0.0.1:4791` (synthetic, removed afterwards). The compose postgres on 4711 was not running, and the fast `check.mjs` skips `tests/db` without it. A separate port kept compose project `cotraining` free for David's session.

### Phase 5: Warm processor

- `uv run pytest tests/app/test_warm_media.py` — pass (4)
- `uv run pytest tests/test_azure_blobs.py` — pass (the `azure.*` import guard holds)

### Phase 6: Wiring

- `uv run pytest tests/test_composition.py tests/test_azure_queue.py tests/azure tests/test_azure_blobs.py tests/test_media_job.py tests/app/test_moment_service.py` — pass
- Negative control: wiring `probe=NoCaptureYet()` back into `build_moment_pass` made both new composition tests FAIL; the edit was reversed with the inverse `sed`, not a checkout or a temp copy (grep shows no `NoCaptureYet` in composition), and they pass again
- `uv run pytest tests/app/test_snap_commands.py` — pass (the collision test over all three snap event kinds)

### Phase 8: Project-wide validation

- `uv run --directory services/api python -m tools.scan` — pass ("clean")
- `node scripts/secret-scan.mjs` — pass (0 findings)
- `git -C C:/dev/af-wt/wp4-media-pipeline-r3 add -A -- docs infra services`, then `node scripts/check.mjs`. The first run FAILED at `contracts` ("openapi-typescript is not installed: run `npm ci`") with every earlier step ok (pytest 2800 passed, 386 skipped). `npm ci` at the root, as CLAUDE.md says to install, and the rerun passed: exit 0, "all 18 steps ok (--fast)" (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint/typecheck/test, web lint/typecheck/test/build). It ran with the slice staged and this log staged. No tests/db retry was needed: the fast check skips tests/db without the compose postgres.
- `COTRAINING_TEST_DB_PORT=4791 uv run pytest tests/db` (the whole database suite on the throwaway server, since the fast check skips it) — pass (exit 0, no failure and no retry)
- Bounds: `git diff --cached --stat bf2f5fb -- services/api/uv.lock services/api/pyproject.toml apps scripts/spikes services/api/alembic` shows only round 2's staged changes (pyproject +3, uv.lock, 0016): this round changed none of them; `uv sync` left `uv.lock` unchanged. The only non-comment Bicep change is the removed unused variable; no SKU, replica, retention, size, `apiMinReplicas` or `pushSender` value changed

### Rework 2

- `uv run pytest tests/app/test_warm_media.py tests/app/test_moment_service.py tests/test_composition.py` — first run: the new composition test FAILED (`TypeError: Unsupported credential` from a recorder that returned `object()`); the recorder now builds the real `DefaultAzureCredential`, which connects on first use only. The held-run pass test FAILED once with "a task waits on something other than the virtual clock": the re-wake post is a real thread the virtual clock cannot wait on, so that test runs with `wakeup=None` and the re-wake after an abandon is pinned in `test_warm_media.py`. Then pass; `tests/app/test_warm_media.py` and `tests/app/test_moment_service.py` re-run five times: 46 passed each time
- Negative control (F-M1): `await self._task` added after `ensure_future` in `WarmMedia.process` (the old inline behaviour); the held-run tests FAILED; the line was removed with `sed`, and `sha1sum` before and after matched (79dbd1fb)
- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` (strict) — pass, after one E501 in the `build_moment_pass` docstring and a mypy `attr-defined` (the test now imports `DefaultAzureCredential` from `azure.identity`) were fixed
- `COTRAINING_TEST_DB_PORT=4792 uv run pytest tests/db/test_capture_probe.py tests/db/test_moment_job_store.py` — pass (the probe: 14 cases, with `expired`), on a throwaway `postgres:16.16` container `ct-r3rw-probe-pg` on `127.0.0.1:4792`, with synthetic data only. It was removed afterwards. The compose project `cotraining` was left free for David's session
- `git add -A -- docs infra services`, then `node scripts/check.mjs` — pass: exit 0, "all 18 steps ok (--fast)" (pytest 2811 passed, 387 skipped; jest 2017 passed). No retry was needed
- `git grep -n -e '^<<<<<<< ' -e '^>>>>>>> ' -e '^=======$'` — pass (empty)
- Bounds: this rework touched no migration, setting key, dependency, Bicep, `apps/` or `scripts/spikes/` path (`git diff --cached --stat bf2f5fb` for those paths is unchanged from round 3's first pass)

### Manual verification (pending human)

- DECISIONS and DEPLOY read in order, with no duplicated or falsified sentence. How to verify: read W15b, W14e and W14a in DECISIONS, and DEPLOY's job paragraphs (lines 52-56), beside `git show bf2f5fb:docs/DECISIONS.md`. Status: **pending human verification**. (Implement checked the section order (W15b, W14e, W14a, each once), found no duplicated paragraph, and fixed the DEPLOY contradiction.)
- The RT1 decision reads as a decision: which design, why, and the follow-up. How to verify: read W14a item 22 and `adapters/azure/__init__.py`. Status: **pending human verification**
- The hosted warm path, with a real storage account and a real pair, including a warm re-wake on `media-jobs` from the moment job's identity. How to verify: the next hosted run with David's devices (S-2 VERIFY list). It cannot run here, because nothing is deployed. Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2027-01-01/wp4-media-pipeline-r3-review.md` (Needs Rework, 2 Major, 3 Minor). Fixed in place; the plan's recorded fallback (Step 8.3, `NoWarmProcessing`) was not needed.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT2, RT3, RT24) | `services/api/cotraining/app/snaps/warm.py`, `services/api/cotraining/app/ports.py`, `services/api/cotraining/app/moment/service.py`, `services/api/cotraining/composition.py`, `services/api/tests/app/test_warm_media.py`, `services/api/tests/app/test_moment_service.py` | `process` starts `run_once` as an owned background task (single flight kept) and never awaits it. `WarmProcessor` gains `settle(until)`: `NoWarmProcessing` does nothing, and `WarmMedia` waits in wait steps on the injected clock until the run ends or `until`, then cancels it. `MomentService.settle` delegates and logs a failure by class. `MomentPass.run_once` calls it with its deadline after the gather and before the relay. Residual, documented in `warm.py`: a blocking SDK call already in a worker thread cannot be stopped, so the process can outlive the pass by that one call; the replica timeout bounds it and the claim lease covers the snap |
| F-M2 (RT4, RT21) | `services/api/cotraining/app/snaps/warm.py`, `services/api/cotraining/composition.py`, `services/api/tests/app/test_warm_media.py`, `services/api/tests/test_composition.py` | `WarmMedia` takes `wakeup` (composition passes `storage().wakeup`, the `AzureQueueWakeup` on `media-jobs`). One wake-up per run, posted in `asyncio.to_thread`: delayed by `media_claim_lease_seconds` when the report has `errors` or the run was abandoned, else by `media_retry_backoff_seconds` when it has `retried`. A failed claim posts none, as in the media job. A failed post is logged `media: warm re-wake failed <Class>` |
| F-m1 (RT5, RT6, RT7) | `services/api/cotraining/adapters/azure/config.py`, `services/api/cotraining/composition.py`, `services/api/tests/test_composition.py` | `credential(environ=None)` reads `AZURE_CLIENT_ID` from the given environment, and `storage()` passes its `environ`. The default is unchanged (the process environment) |
| F-m2 (RT9, RT10) | `services/api/tests/app/test_moment_service.py` | `test_a_held_warm_run_neither_delays_the_window_nor_outlives_the_pass`: a `MomentPass` with a `WarmMedia` whose run never ends. One run; the row is given up `window_closed`; the probe is asked at the window plus the grace; `moment_missed` is written; the pass ends at its deadline with the run cancelled. `RecordingWarm` gains a no-op `settle` |
| F-m3 (RT11) | `services/api/tests/db/test_capture_probe.py` | `(SnapStatus.EXPIRED, False)` row added to the status table |
| Docs | `docs/DECISIONS.md` (W14a item 22, extended in the same line), `docs/DEPLOY.md` (moment job paragraph), `services/api/AGENTS.md` (Moment job bullet) | The rework recorded; an operator's log lines named |

No path that was dirty at this stage's start was restored, reverted or deleted. The `## Blockers` section the log carried unstaged at the start is kept as it was.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `infra/AGENTS.md` |
| Step 1.2 | `[x]` | `infra/main.bicep` comments (RT5) |
| Step 1.3 | `[x]` | `vaultSecretRefs` removed: Bicep warned `no-unused-vars` |
| Step 1.4 | `[x]` | `infra/verify.mjs` composed; self-test and verify pass |
| Step 1.5 | `[x]` | `services/api/AGENTS.md` |
| Step 1.6 | `[x]` | DECISIONS order fine; DEPLOY contradiction fixed |
| Step 2.1 | `[x]` | `adapters/azure/__init__.py` |
| Step 2.2 | `[x]` | `adapters/azure/queue.py`, `Opener` -> `RequestOpener` in the slice's class |
| Step 2.3 | `[x]` | `composition.py` imports the two names (RT4) |
| Step 3.1 | `[x]` | `adapters/db/uow.py` |
| Step 3.2 | `[x]` | `composition.py` `Container` and `build_container` |
| Step 3.3 | `[x]` | `tests/fakes.py` |
| Step 3.4 | `[x]` | `tests/http/conftest.py` |
| Step 3.5 | `[x]` | `tests/test_composition.py` |
| Step 3.6 | `[x]` | `tests/test_settings.py` 136 |
| Step 3.7 | `[x]` | no marker left |
| Step 4.1 | `[x]` | `domain/snaps.py` `capture_span` (+ `CAPTURED_STATUSES`) |
| Step 4.2 | `[x]` | `tests/domain/test_snaps.py` |
| Step 4.3 | `[x]` | `adapters/db/captures.py` |
| Step 4.4 | `[x]` | `tests/db/test_capture_probe.py` (seven cases; the status case parametrised) |
| Step 5.1 | `[x]` | `app/snaps/warm.py` |
| Step 5.2 | `[x]` | `tests/app/test_warm_media.py` |
| Step 5.3 | `[x]` | `app/moment/service.py` docstrings |
| Step 6.1 | `[x]` | `build_moment_pass` wiring |
| Step 6.2 | `[x]` | two composition tests (the plan's three cases; the no-socket case is in both) |
| Step 6.3 | `[x]` | `tests/app/test_snap_commands.py` collision test |
| Step 7.1 | `[x]` | DECISIONS W14a item 22 |
| Step 7.2 | `[x]` | W15b items 7 and 8 pointers (count 2) |
| Step 8.1 | `[x]` | staged; check.mjs (see Validation) |
| Step 8.2 | `[x]` | ruff fixes inline (import order, E501, S608 noqa placement, S105 name) |
| Step 8.3 | `[x]` | nothing beyond minor; the warm fallback was not needed |
| Step 8.4 | `[x]` | bounds confirmed |
| Step 1.7 (added) | `[x]` | `services/api/AGENTS.md` Moment job bullet and `adapters/azure` line updated for RT2/RT1 |
| Step 2.4 (added) | `[x]` | `adapters/azure/config.storage_account(environ)`; `composition.storage(..., environ)` |
| Rework 2: F-M1 (added) | `[x]` | `warm.py` background task and `settle`; `ports.WarmProcessor.settle`; `MomentPass` settles at its deadline |
| Rework 2: F-M2 (added) | `[x]` | `warm.py` re-wake; composition passes the wake-up |
| Rework 2: F-m1 (added) | `[x]` | `config.credential(environ)` |
| Rework 2: F-m2 (added) | `[x]` | `test_moment_service.py` held-run pass test |
| Rework 2: F-m3 (added) | `[x]` | `test_capture_probe.py` `expired` row |
| Rework 2: docs (added) | `[x]` | DECISIONS W14a item 22, DEPLOY, `services/api/AGENTS.md` |

## Additional or Deviating Changes

- `config.storage_account` and `composition.storage` take an optional `environ`.
  - Reason: `build_moment_pass` takes an injected `environ`, and its existing tests pass a mapping. If the warm decision read only `os.environ`, it would disagree with the doorbell decision in the same builder. The default is unchanged (the process environment), so every other caller behaves as before.
  - Trace: Step 6.1
- `domain.snaps.CAPTURED_STATUSES` added beside `capture_span`.
  - Reason: the probe's status set is a rule, so it lives in the domain and is tested there. The SQL builds its `IN` list from the enum values, which keeps text literals out of the adapter.
  - Trace: Step 4.3 (the plan's status list, from research's Open Decisions)
- `infra/verify.mjs`: four self-test rows dropped, one recomputed.
  - Reason: the rows no longer apply to the merged template. Main's `media job given the tick env`, `media job given the api env` and `media job given the migrate refs` used `replaceLast(..., 'env: sharedEnv' / 'secrets: vaultSecretRefs')`, and the media job no longer holds those lines, so the replacement would throw. The slice's `moment job given the tick env`, `moment job given the api refs` and `moment job given a role password` replaced `env: sharedEnv` / `secrets: vaultSecretRefs`, which the moment job no longer holds, so they would silently no-op and read 0. Each behaviour is still covered by the other side's row: `media job back on the tick env` (2), `media job given the api env` (2) and `media job given the migrate refs` (2) from the slice, and `moment job given the api refs` and `moment job given a role password` via `momentWith` from main. The slice's `moment job given the media env` is kept, rewritten on `momentWith`, and expects 2: not the tick env, plus database access beyond it.
  - Trace: Step 1.4 (the plan asked to recompute, not copy)
- `services/api/AGENTS.md`: the slice's lone "D6, as amended by cotraining-D12 ... Before D12:" bullet was folded into main's D6 bullet as one sentence about the media pipeline.
  - Reason: main's bullet already states the D12 amendment. Keeping both would state it twice, with a dangling "Before D12:".
  - Trace: Step 1.5
- `services/api/tests/app/test_warm_media.py` names its message `LEAKY_TEXT`.
  - Reason: ruff S105 flags a name containing "secret". The text is synthetic.
  - Trace: Step 8.2
- The throwaway Postgres container `ct-r3-probe-pg` on `127.0.0.1:4791` ran only for this stage's database tests and was removed.
  - Reason: this was the only way to run the new `tests/db` file, because the fast check skips the database suite. It ran on localhost with synthetic data only.
  - Trace: Step 4.4
- Rework 2: the `WarmProcessor` port (main's, W15b) gains `settle(until)`, and main's test double `RecordingWarm` in `tests/app/test_moment_service.py` gains a no-op `settle`.
  - Reason: the review asked that a warm run end or be abandoned by the pass deadline. Only the pass knows its deadline, and only the adapter owns the run, so the pass needs a way to reach it. A typed port method was chosen over a `getattr` probe. `NoWarmProcessing` implements it as a no-op, so a pass without storage behaves as before.
  - Trace: Rework 2, F-M1
- Rework 2: the held-run `MomentPass` test runs with no wake-up.
  - Reason: the re-wake post runs in a real thread (`asyncio.to_thread`), and the test's `VirtualTime` driver fails when a task waits on anything but its clock. The re-wake after an abandoned run is pinned in `tests/app/test_warm_media.py`, whose sleep is a short real one.
  - Trace: Rework 2, F-m2
- Rework 2: fabrik-data was preloaded and not run. The rework changes no schema, migration or grant; the probe test only gained a row.
  - Trace: out-of-band
- Carried from round 2, unchanged and David's: the F-m1 residual, the best-effort second erase, and the item 18 hosted checks.

## Blockers

None. Every step ran, and no conflict marker is left. The follow-ups named in the Release Summary are David's decisions, not blockers to this round.

## Release Summary

35 paths were touched this round: 4 added, 26 modified and 1 variable removed in `infra/main.bicep`, plus this log. There is no migration, grant, setting key, dependency, SKU, replica, retention or size change, and no change under `apps/` or `scripts/spikes/`. Deployment: after the merge, the moment job (same template, same `sharedEnv`) reads `snaps` before it records `moment_missed`. With `CT_STORAGE_ACCOUNT` it also processes uploaded snaps while it waits, using the identity's existing blob role. A what-if would show no resource change beyond what round 2 brings; removing `vaultSecretRefs` changes no deployed property, because no resource used it. For an operator: `media: warm run failed <Class>` in the moment job's log is a failed warm run, and the media job stays the backstop. Follow-ups: bind `snaps.moment_id` to replace the time rule (a grants revision, David's), and one queue token path after S-2's hosted VERIFY. Next: a fresh slice review and union review, because every resolved file reads integration-edit.

Rework 2 adds no file and modifies 13 (5 source, 4 tests, 3 docs, this log). It changes no template, setting key, dependency or migration. For an operator: the moment job's warm run no longer delays a moment. A run still in flight at the pass's deadline is abandoned, and its snaps are retaken after the 300 s claim lease. A warm run that leaves a snap behind posts one delayed wake-up on `media-jobs` as `id-cotraining`, which already has the queue role. `media: warm re-wake failed <Class>` means that post failed and the snap waits for the next upload's wake-up. The residual: a blocking storage call already in a thread when the pass abandons can keep the process up until that call returns, bounded by the replica timeout (600 s).
