<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-media-pipeline | agent: implement:wp4-media-pipeline -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp4-media-pipeline | agent: implement:wp4-media-pipeline -->
# Changes: wp4-media-pipeline (BlobStore port, user-delegation SAS, snaps table, media job)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-media-pipeline-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave W14a; nobody could be asked)

Run unattended by af-implementer in the worktree `C:/dev/af-wt/wp4-media-pipeline` (repository `cotraining`, branch `run/wp4-media-pipeline`, base 232603f). Commands are the worktree's `CLAUDE.md` ones. The `Agent` tool is not available to this role, so every step ran in this context. Nothing was committed, pushed, deployed or called in the cloud; no `az`, `gh` or `eas` call; the only network use was `uv add`/`uv lock` and `npm ci` (package registries), which `CLAUDE.md`'s install commands need. All data is synthetic. `fabrik-data` ran because the slice alters the schema (revision 0016): expand only, reversible, a written recovery path, the grants declared beside the revision, run only against the local compose Postgres (127.0.0.1:4711).

## Summary

The media pipeline of WP4 is built for the hosted dev environment (cotraining-D12; real users still wait for C1 to C4). A `BlobStore` port and its Azure adapter sign user-delegation SAS URLs only (upload: one blob in `uploads`, create and write, `upload_sas_minutes`; read: one rendition in `proofs`, read only, `read_sas_minutes`), never with a key. Revision 0016 adds `snaps` (one row per image, one blob path each) with least-privilege grants for `ct_api`, `ct_jobs`, `ct_erasure` and `ct_readonly`; `HEAD_REVISION` is 0016. Three routes behind `current_user` (`POST /v1/media/upload-url`, `POST /v1/media/{snap_id}/complete`, `GET /v1/media/{snap_id}/url`, the last two behind the new `require_snap_member`) issue the upload, check the stored blob without reading its bytes and sign members' reads. The media job drains its queue wake-ups and claims uploaded snaps as `ct_jobs` (`FOR UPDATE SKIP LOCKED` with a lease), re-encodes them with Pillow (pixel cap before decode, no EXIF, ICC or other metadata), writes `display` and `thumb`, deletes the raw upload, retries storage errors up to `media_max_attempts` and then fails visibly. Bicep gives the media job the tick's `database-url-jobs` wiring and nothing else (storage, containers, lifecycle and roles already existed at Standard_LRS with shared keys off); `infra/verify.mjs` guards it. Export (`snaps.json`, metadata only), erasure (blobs at request time, rows `erased` at completion) and retention (`SqlAssetRetention`, day 91) cover `snaps`. Fakes for every new port live in `tests/fakes.py`. `node scripts/check.mjs` result: see Validation.

Rework round 2 (see `## Rework 2`) closes the review's critical and majors: a snap whose owner's deletion is requested, before or while it is processed, never turns `ready` and loses its renditions and raw upload, and `DELETE /v1/me` erases the user's blobs again after the request commits (F-C1; revision 0016 now also grants `ct_jobs` `SELECT (erasure_requested_at)` on `users`); a snap released for a retry waits `media_retry_backoff_seconds` and the job waits it out within `media_run_budget_seconds` (F-M1, F-m6); `infra/verify.mjs` STORAGE holds the shared-key, public-access and container flags (F-M2); and the six minors are fixed or pinned by tests.

## Changes

### Added

- `services/api/alembic/versions/0016_snaps.py` — the `snaps` table, CHECKs (side, status, size, attempts, failure code), three indexes, ownership dance, literal grants; downgrade drops the table (recovery path in the docstring).
- `services/api/cotraining/domain/snaps.py` — pure rules: `SnapSide`, `SnapStatus`, `TRANSITIONS`, `Rendition`, `SnapRefusal`, `MediaFailure`, `SnapEventKind`, `check_upload`, `counts_toward_cap`, blob names, SAS expiries, pixel cap, rendition sizes, `retry_allowed`, `retention_cutoff`.
- `services/api/cotraining/app/snaps/__init__.py`, `model.py` (codes, refusals, `UploadIntent`, `SnapState`, `SnapReadUrl` with URL-hiding `repr`), `commands.py` (`SnapService`), `images.py` (Pillow `render`), `processor.py` (`MediaProcessor`, `MediaReport`).
- `services/api/cotraining/adapters/azure/__init__.py`, `config.py` (`CT_STORAGE_ACCOUNT`, `AZURE_CLIENT_ID`, lazy `DefaultAzureCredential`), `blobs.py` (`AzureBlobStore`, `AzureBlobEraser`, `blob_service`), `queue.py` (`AzureQueueWakeup`, Queue REST over HTTPS with a bearer token).
- `services/api/cotraining/adapters/db/snaps.py` — `SqlSnapStore` (ct_api), `SqlMediaClaims` (ct_jobs), `SqlAssetRetention` (ct_jobs).
- `services/api/cotraining/http/snaps.py` — the three `/v1/media` routes, `Cache-Control: no-store`.
- Tests: `tests/domain/test_snaps.py`, `tests/app/snaps_support.py`, `tests/app/test_snap_commands.py`, `tests/app/test_media_processor.py`, `tests/test_azure_blobs.py`, `tests/test_azure_queue.py`, `tests/http/test_media_routes.py`, `tests/http/test_media_membership.py`, `tests/db/test_snaps_migration.py`, `tests/db/test_snaps_store.py`, `tests/test_media_job.py`.

### Modified

- `services/api/pyproject.toml`, `services/api/uv.lock` — `azure-storage-blob==12.31.1`, `azure-identity==1.27.1`, `pillow==13.0.0` (and their locked transitive dependencies).
- `services/api/cotraining/settings.py` — eight media keys with source comments; `tests/test_settings.py` enumerates them (111 keys).
- `services/api/cotraining/app/ports.py` — `UPLOADS`, `PROOFS`, `HOLD_SNAP`, `SignedUrl`, `BlobInfo`, `BlobMissing`, `BlobTooLarge`, `BlobStore`, `MediaWakeup`, `SnapRecord`, `SnapStore`, `MediaClaims`; `UnitOfWork.snaps`; `BlobEraser`, `ExportSink`, `AssetRetention` docstrings.
- `services/api/cotraining/app/events.py` — the handler view forwards `snaps`.
- `services/api/cotraining/adapters/db/uow.py` — `snaps` on the unit of work.
- `services/api/cotraining/adapters/db/grants.py` — the head matrix entry for `snaps` and its docstring.
- `services/api/cotraining/adapters/db/export.py` — the `snaps` group (metadata only) and `EXPORTED["snaps"]`.
- `services/api/cotraining/app/export/builder.py` — `snaps.json` in `GROUPS` and the README.
- `services/api/cotraining/app/erasure/model.py` — `PERSONAL_DATA_MAP["snaps"]`.
- `services/api/cotraining/adapters/db/erasure.py` — the completion step marks the user's snaps `erased` and clears the blob names, size and failure code.
- `services/api/cotraining/app/retention/tick.py` — docstring only.
- `services/api/cotraining/adapters/blobs.py` — docstring only (`NoBlobsYet` is the no-storage eraser).
- `services/api/cotraining/composition.py` — `Container.snaps`, `Storage`, `storage()`, the Azure eraser in erasure, `SqlAssetRetention` in retention, `MediaJob`, `build_media_job`.
- `services/api/cotraining/http/__init__.py` — the snaps router and the docstring.
- `services/api/cotraining/http/deps.py` — `require_snap_member`, `SnapMember`.
- `services/api/cotraining/jobs/media.py` — the real job body (`run_media`, `run`, `MEDIA_OFF`); unconfigured it stays the W0 heartbeat.
- `services/api/tools/scan_allowlist.py` — Azure Queue's 32-messages-a-call limit.
- `services/api/tests/fakes.py` — `InMemorySnapStore`, `FakeMediaClaims`, `StoredBlob`, `FakeBlobStore`, `RecordingMediaWakeup`; `FakeUnitOfWork.snaps` with snapshot and rollback.
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0016"`.
- `services/api/tests/db/test_migration_admin.py` — the 0016 schema-create strip case.
- `services/api/tests/http/conftest.py` — `container_for` wires a world's `SnapService`.
- `services/api/tests/test_composition.py` — storage set and unset, the media job's two inputs, no socket at build.
- `services/api/tests/app/test_export_builder.py` — `snaps.json` without a blob name.
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated by `npm run generate -w @cotraining/contracts`.
- `infra/main.bicep` — `caj-cotraining-media`: `secrets: tickSecretRefs`, `env: tickEnv`, plus two comment blocks; nothing else.
- `infra/verify.mjs` — TICK-JOB requires the media job's tick wiring and refuses any other database access; self-test cases updated and added.
- `infra/AGENTS.md`, `docs/DEPLOY.md` (media job's secret, no new secret or role, "First hosted media check"), `docs/DECISIONS.md` (`## W14a decisions (slice wp4-media-pipeline, 2026-12-31)`, 18 items), `services/api/AGENTS.md` (overview, D6 as amended by D12, `adapters.azure`, `jobs.media`, the "Media pipeline" convention, retention), `services/worker/Dockerfile` (comment).
- `services/api/cotraining/app/erasure/commands.py` (rework round 2, F-C1) — `request_erasure` erases the user's blobs again after the request commits.
- `services/api/tests/app/test_erasure_commands.py` (rework round 2, F-C1) — three blob-erase call counts include the second erase.
- Rework round 2 also changed, within files listed above: `0016_snaps.py`, `grants.py`, `adapters/db/snaps.py`, `ports.py`, `processor.py`, `images.py`, `jobs/media.py`, `settings.py`, `adapters/azure/blobs.py`, `infra/verify.mjs`, the four docs and their tests; see `## Rework 2`.

### Removed

- None.

## Validation

### Phase 1: Dependencies and settings

- `uv add --project services/api azure-storage-blob azure-identity Pillow`, pins rewritten to `==`, `uv lock`, `uv sync` — pass (resolved 57 packages; no `azure-storage-queue`, no `aiohttp`).
- Step 1.2 read of the installed sources — the facts and file:line references are in DECISIONS W14a item 14; one difference from research: the SAS `content_type` option is a response override (`rsct`), so the upload URL signs none and the intent returns the PUT headers instead.
- `uv run --directory services/api pytest tests/test_settings.py` — pass; `python -m tools.scan` — clean.

### Phase 2: Domain and ports

- `pytest tests/domain/test_snaps.py` — red first (collection error: module missing), then pass. The `counts_toward_cap` test and the `MediaFailure`/`snap_rejected` enumeration were added after the first green run, with the code (not red first).
- `uv run --directory services/api mypy` — pass after the unit of work gained `snaps`.

### Phase 3: Azure adapters

- `pytest tests/test_azure_blobs.py tests/test_azure_queue.py` — pass (18 tests: real `generate_blob_sas` with a user-delegation key built at test time; `sp`, `sr`, `se`, `st`, `spr`, `skoid`; no URL, signature or token in captured DEBUG logs; HTTPS refused otherwise; only `cotraining.adapters.azure` imports `azure`).

### Phase 4: Migration, grants, database adapters

- `pytest tests/db/test_snaps_migration.py tests/db/test_grants.py tests/test_alembic_revisions.py tests/db/test_migration.py` — pass on the compose Postgres (127.0.0.1:4711).
- `pytest tests/db/test_snaps_store.py` — pass (7 twins: store, one event per command, concurrent claims disjoint, stale claim retaken, conditional writes, retention day 90/91 and held owner, export without blob names, erasure of the user's rows only).

### Phase 5: Service, routes, contract

- `pytest tests/app/test_snap_commands.py` — pass (13). `pytest tests/http/test_media_routes.py tests/http/test_media_membership.py tests/test_openapi_auth.py tests/http/test_erasure_access.py tests/http/test_session_membership.py tests/http/test_pact_membership.py` — pass.
- `npm ci` (worktree had no `node_modules`), `npm run generate -w @cotraining/contracts`, `npm run check -w @cotraining/contracts` — pass ("committed client is current and type-checks").

### Phase 6: Job, export, erasure, retention, composition, infra

- `pytest tests/app/test_media_processor.py tests/test_media_job.py tests/test_entrypoints.py tests/test_heartbeat.py tests/test_composition.py tests/test_export_coverage.py tests/app/test_export_builder.py tests/app/test_export_service.py tests/app/test_erasure_commands.py tests/app/test_erasure_tick.py` — pass.
- `node infra/verify.mjs --self-test` and `node infra/verify.mjs` — pass ("all checks ok", Bicep CLI 0.43.8).

### Negative controls (each applied once, observed red, restored from a scratch copy and compared with `cmp`)

- `snaps` removed from `EXPORTED` — `tests/test_export_coverage.py::test_every_personal_data_table_is_exported_or_excused` failed.
- `GRANT SELECT (user_id) ON snaps TO ct_erasure` removed from 0016 — `tests/db/test_grants.py::test_grant_matrix_matches_database` failed.
- Renditions saved with the original's `exif` and `icc_profile` — `tests/app/test_media_processor.py` failed.
- Upload SAS signed with `read=True` — `tests/test_azure_blobs.py::test_the_upload_url_is_a_user_delegation_sas_for_create_and_write_on_one_blob` failed.
- The moment job given `tickEnv` is a standing self-test case of `infra/verify.mjs` ("moment job given the tick env", 1 finding), so no scratch edit was needed.

### Phase 8: Project-wide validation

- `git -C C:/dev/af-wt/wp4-media-pipeline add -A` (staging only, never a commit), then `node scripts/check.mjs` — run 1: **fail** at `ruff check` (E501, one docstring line of `alembic/versions/0016_snaps.py` at 101 characters; the earlier per-directory ruff runs had not covered `alembic/`). Fixed inline (Step 8.2), `uv run --directory services/api ruff check` and `ruff format --check` over the whole package passed, re-staged.
- `node scripts/check.mjs` — run 2: **pass**, exit 0, "all 18 steps ok (--fast)" in 35 min 15 s: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (2727 passed, 0 skipped, 31 min 46 s on the shared compose Postgres while the parallel W14a slices ran), scan, contracts, mobile lint, mobile typecheck, mobile test (106 suites, 1670 tests), web lint, web typecheck, web test, web build. No XX000, deadlock or jest-timeout retry was needed (the task's retry rule was not used).

### Rework 2: validation

- `uv run --directory services/api pytest -q tests/app/test_media_processor.py tests/test_azure_blobs.py tests/app/test_erasure_commands.py tests/test_settings.py` — pass; then `tests/test_media_job.py tests/app tests/http/test_media_routes.py tests/http/test_media_membership.py tests/test_composition.py` — pass.
- `uv run pytest -q tests/db/test_snaps_store.py tests/db/test_snaps_migration.py tests/db/test_grants.py` against the local compose Postgres (127.0.0.1:4711 only) — pass (40).
- `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy` — pass after rewrapping three docstrings that my replacements had left over 100 characters.
- `node infra/verify.mjs --self-test` — pass, including the seven new STORAGE cases; `node infra/verify.mjs` — "all checks ok", `storage access ok (0 problem(s))`.
- Negative controls, each applied once to a scratch-copied file, observed red, then restored with `cp` and confirmed with `cmp` (`git diff` empty after each): (1) both `erasure_requested` checks in `processor.py` replaced with `if False:` — 3 processor tests fail (erasing before the claim, erasing while processing, failed cleanup); (2) the second `erase_user_blobs` in `request_erasure` removed — 3 erasure command tests fail; (3) the `NOT EXISTS` guard dropped from `_FINISH_READY` and the backoff gate forced open in `_CLAIM` — the two new `test_snaps_store.py` tests fail.
- `git -C C:/dev/af-wt/wp4-media-pipeline add -u docs infra services` (staging only, never a commit), then `node scripts/check.mjs`. Run 1: **fail**, pytest 2 failed, 2742 passed: `tests/db/test_migration.py::test_downgrade_drops_the_roles_nothing_else_uses` and `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner`. Both compare the cluster-wide `ct_*` roles left after a downgrade with the set read under the role lock. The shared Postgres had other test databases being created and dropped while nothing of this slice ran (listing `pg_database` twice, 10 s apart, showed different `ct_test_*` names), which means the parallel W14a slices were running their chains. Run alone, the pair passed once and then failed once on the admin test; both files are pre-existing and unchanged by this round, which adds no role and drops none. This is not the XX000 or deadlock case the task's retry rule names; I counted it as a shared-cluster race and reran the whole chain once. Run 2: **pass**, exit 0, "all 18 steps ok (--fast)": pytest 2744 passed in 20 min 10 s, then scan, contracts, mobile lint, typecheck and test, web lint, typecheck, test and build.

### Manual verification (pending human)

- Real user-delegation SAS upload and read against the hosted storage account, and a 401/403 on an unsigned blob URL — How to verify: David runs `docs/DEPLOY.md` "First hosted media check" after his next deploy — Status: **pending human verification**
- KEDA wakes `caj-cotraining-media` from a message the API sent, and the queue is empty after the execution — How to verify: the same check, the job's execution history and log line — Status: **pending human verification**
- Blur-by-default for the back image (THREAT-MODEL T1) — How to verify: David decides with counsel under C1 (DECISIONS W14a item 2) — Status: **pending human verification**

## Rework 2

Rework round 2 of wf-wave run wf-wave-wp4-media-pipeline, from `.rpi-tracking/reviews/2026-12-31/wp4-media-pipeline-review.md` (Needs Rework: 1 critical, 2 major, 6 minor). Every Critical, Major and Minor finding is a row; the NOTE rows of the review team table (RT4, RT5, RT11, RT12, RT15, RT17, RT18, RT19) were not findings and are left as they are, except where a finding's fix covers them (RT4 by F-m6, RT19 and RT13 by F-m1). Run unattended; the `Agent` tool is not available, so everything ran in this context. No path dirty at the round's start was restored, reverted or deleted; no stray path was found.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-C1 (RT1, RT6) | `services/api/cotraining/app/snaps/processor.py`, `services/api/cotraining/adapters/db/snaps.py`, `services/api/cotraining/app/ports.py`, `services/api/alembic/versions/0016_snaps.py`, `services/api/cotraining/adapters/db/grants.py`, `services/api/cotraining/app/erasure/commands.py`, `services/api/tests/fakes.py`, `services/api/tests/app/snaps_support.py`, `services/api/tests/app/test_media_processor.py`, `services/api/tests/app/test_erasure_commands.py`, `services/api/tests/db/test_snaps_store.py`, `services/api/tests/db/test_snaps_migration.py` | The review's second option, plus a second erase. `MediaClaims.erasure_requested(user_id)` is new; revision 0016 grants `ct_jobs` `SELECT (erasure_requested_at) ON users` and its downgrade revokes it (the head matrix in `grants.py` matches; `tests/db/test_grants.py` passes). The processor asks before it downloads; `_FINISH_READY` refuses in the same statement (`NOT EXISTS` a user row with `erasure_requested_at`). For such an owner the processor deletes both rendition names and the raw upload (names derive from the snap, so a killed run's partial write goes too), then marks the snap `failed` `missing_upload`; a delete that raises leaves it `processing` for the lease to retake. A `finish_ready` refused for another reason (retaken after the lease) leaves the blobs to the other run. `ErasureService.request_erasure` erases the user's blobs again after the request commits, which covers a run that made a snap `ready` between the first erase and that commit (the three `world.blobs.calls` assertions in `test_erasure_commands.py` now count the second call). `_fail` now also deletes any partial rendition, only when `mark_failed` changed the row. Tests: erasing before the claim, erasing between the rendition write and `finish_ready` (a `before_finish` hook in `FakeMediaClaims`), a failed cleanup retried after the lease, a retaken snap, and on Postgres the backoff and the `finish_ready` refusal as `ct_jobs`, and `ct_jobs` reading `erasure_requested_at` but not `email`, the grant gone after `downgrade 0015`. Residual risk, accepted and written in DECISIONS W14a item 19. |
| F-M1 (RT7) | `services/api/cotraining/jobs/media.py`, `services/api/cotraining/adapters/db/snaps.py`, `services/api/cotraining/app/snaps/processor.py`, `services/api/cotraining/app/ports.py`, `services/api/cotraining/settings.py`, `services/api/tests/test_settings.py`, `services/api/tests/fakes.py`, `services/api/tests/test_media_job.py`, `services/api/tests/app/test_media_processor.py`, `services/api/tests/db/test_snaps_store.py` | A claimed_at gate, no new column: an `uploaded` row is claimable only when `claimed_at` is NULL or at least `media_retry_backoff_seconds` (new setting, 30) old; release keeps `claimed_at`. `run_media` waits the backoff (injectable `sleep` and `monotonic`) when a claim finds nothing while the run released a snap, so a blip spends one attempt per backoff. Job-level tests: a failing-then-succeeding store ends `ready` with two attempts and one wait; a lasting outage ends `failed` after `media_max_attempts` with two waits. The two processor retry tests now advance the clock by the backoff between runs (they pinned the old immediate re-claim). |
| F-M2 (RT8) | `infra/verify.mjs`, `infra/AGENTS.md` | New check STORAGE (`storageAccessProblems`): the `storage` block must carry `allowSharedKeyAccess: false` and `allowBlobPublicAccess: false` as lines of their own, `uploadsContainer` and `proofsContainer` `publicAccess: 'None'`. Self-test: clean 0, each of the four flips 1, the flag only in a comment 1, an empty template 3. `main.bicep` unchanged. |
| F-m1 (RT2, RT13) | `services/api/cotraining/adapters/azure/blobs.py`, `services/api/tests/test_azure_blobs.py` | `download_blob(offset=0, length=max_bytes + 1)`; the test double serves ranges and can grow a blob after the stat; a test pins the range `(0, 11)` for a cap of 10 and the refusal. The SAS still grants create and write (DECISIONS W14a item 4). |
| F-m2 (RT3) | `services/api/cotraining/app/snaps/images.py`, `services/api/tests/app/test_media_processor.py` | `JPEG_FORMATS = {JPEG, MPO}`: Pillow's MPO is a JPEG with MPF images; its first frame becomes the renditions. Test with an MPO generated in memory. The capture-slice confirmation (RT17's 4 MP) stays in Follow-Up. |
| F-m3 (RT9) | `services/api/tests/app/test_media_processor.py` | Tests: an upload grown past `snap_max_mb` after `complete` fails `too_large` and loses its upload; a snap claimed past `media_max_attempts` by runs that died fails `storage_error` and loses a partial rendition; a false `finish_ready` (retaken, and erasing) is covered by the F-C1 and F-m5 tests. |
| F-m4 (RT10) | `services/api/tests/app/test_media_processor.py` | The pixel-cap test also patches `PIL.ImageFile.ImageFile.load` and asserts it is never called. |
| F-m5 (RT16) | `services/api/cotraining/app/snaps/processor.py`, `services/api/cotraining/jobs/media.py`, `services/api/tests/test_media_job.py`, `docs/DEPLOY.md` | `MediaReport.dropped`; a refused `finish_ready` and a `mark_failed` that changed nothing count `dropped`, never `failed`. The run line gains `dropped=` (the two job tests' expected lines and the DEPLOY check's line updated). |
| F-m6 (RT14, RT4) | `services/api/cotraining/jobs/media.py`, `services/api/cotraining/settings.py`, `services/api/tests/test_settings.py`, `services/api/tests/test_media_job.py`, `services/api/AGENTS.md` | `media_run_budget_seconds` (new setting, 150): no claim starts after it, and no wait starts that would end past it; budget plus one wait stays below the lease and the 300 s `replicaTimeout`, which is unchanged (cost rule: nothing raised). Tests: a run whose budget runs out during the wait stops claiming; the budget relation. |
| Docs | `docs/DECISIONS.md`, `docs/DEPLOY.md`, `services/api/AGENTS.md`, `infra/AGENTS.md` | DECISIONS W14a item 19 records the round (grant, second erase, backoff, budget, STORAGE, residual). |

Settings key count: 111 to 113 (`tests/test_settings.py`); parallel W14a slices that add keys sum with these two at integration.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `pyproject.toml`, `uv.lock` |
| Step 1.2 | `[x]` | DECISIONS W14a item 14 |
| Step 1.3 | `[x]` | `settings.py`, `tests/test_settings.py`; three more keys than the plan (see Deviations) |
| Step 2.1 | `[x]` | `domain/snaps.py`, `tests/domain/test_snaps.py` |
| Step 2.2 | `[x]` | `app/ports.py`, `app/events.py` |
| Step 2.3 | `[x]` | `tests/fakes.py` |
| Step 3.1 | `[x]` | `adapters/azure/config.py` |
| Step 3.2 | `[x]` | `adapters/azure/blobs.py`, `tests/test_azure_blobs.py` |
| Step 3.3 | `[x]` | `adapters/azure/queue.py`, `tests/test_azure_queue.py` |
| Step 3.4 | `[x]` | 503 through `Container.snaps = None` instead of `NoBlobsYet` raising (see Deviations); `adapters/blobs.py` docstring |
| Step 4.1 | `[x]` | `alembic/versions/0016_snaps.py`, `tests/db/test_snaps_migration.py` |
| Step 4.2 | `[x]` | `adapters/db/grants.py`, `tests/db/support.py`, grant negative control |
| Step 4.3 | `[x]` | `adapters/db/snaps.py`, `adapters/db/uow.py`, `tests/db/test_snaps_store.py` |
| Step 5.1 | `[x]` | `app/snaps/commands.py`, `model.py`, `tests/app/test_snap_commands.py` |
| Step 5.2 | `[x]` | `http/snaps.py`, `http/deps.py`, `http/__init__.py`, the two http tests |
| Step 5.3 | `[x]` | `packages/contracts/` |
| Step 6.1 | `[x]` | `app/snaps/processor.py`, `app/snaps/images.py`, `tests/app/test_media_processor.py` |
| Step 6.2 | `[x]` | `jobs/media.py`, `tests/test_media_job.py` |
| Step 6.3 | `[x]` | `adapters/db/export.py`, `app/export/builder.py`, `tests/app/test_export_builder.py`, export twin in `tests/db/test_snaps_store.py` |
| Step 6.4 | `[x]` | `app/erasure/model.py`, `adapters/db/erasure.py`, erasure twin in `tests/db/test_snaps_store.py` |
| Step 6.5 | `[x]` | `composition.py`, `tests/test_composition.py`, `app/retention/tick.py` |
| Step 6.6 | `[x]` | `infra/main.bicep`, `infra/verify.mjs` |
| Step 7.1 | `[x]` | `docs/DECISIONS.md` |
| Step 7.2 | `[x]` | `services/api/AGENTS.md`, `infra/AGENTS.md`, `docs/DEPLOY.md`, `services/worker/Dockerfile` |
| Step 8.1 | `[x]` | `node scripts/check.mjs` exit 0 on run 2 (run 1 failed on one lint line, fixed) |
| Step 8.2 | `[x]` | ruff, format, mypy and scan fixes inline (S310, S608, S314 annotated with reasons; one allowlist entry) |
| Step 8.3 | `[x]` | nothing beyond minor was found |

## Additional or Deviating Changes

- `snap_rejected` is a third event kind.
  - Reason: a rejected upload changes the row (`pending_upload -> rejected`), and AGENTS.md says every state change runs through `run_command` with exactly one event; the plan's "none on a refusal" holds for the intent's refusals, which write nothing.
  - Trace: Step 5.1, Step 2.1.
- `MediaFailure` codes (`not_an_image`, `too_many_pixels`, `storage_error`, `missing_upload`) and `SnapRefusal.EMPTY` were added to the domain, and the migration's `ck_snaps_failure_code` lists them with the refusal codes.
  - Reason: the processor needs closed codes for `failure_code`; an empty upload is a refusal of its own.
  - Trace: Step 2.1, Step 4.1, Step 6.1.
- The per-side cap does not count a rejected snap or an upload URL that expired unused (`counts_toward_cap`, `SnapStore.count_open(..., now)`).
  - Reason: a failed or abandoned attempt would otherwise use up a side for the whole session.
  - Trace: Step 5.1.
- Three settings beyond the plan's five: `sas_start_skew_seconds`, `delegation_key_minutes`, `storage_request_timeout_seconds`.
  - Reason: the adapters need these numbers, and the literal scan allows numbers only in `settings.py`.
  - Trace: Step 1.3, Steps 3.2 and 3.3.
- Step 3.4 shape: without a storage account `Container.snaps` is `None` (503 through the route dependency, as the export does), and `BlobsNotConfigured` is not defined; `NoBlobsYet` stays the eraser only.
  - Reason: the same 503 with one switch instead of a fake implementation of two ports that raises; nothing else would call it.
  - Trace: Step 3.4.
- `read_url` also hides a partner's snap from a pair with a block between them, and the partner's session before its week locks (the `_visible_session` rule).
  - Reason: the same rule the chat and the session routes apply (AC-X7, THREAT-MODEL T5); the plan named membership only.
  - Trace: Step 5.1, Step 5.2.
- `request_upload` takes the week's row lock before it re-reads the session and counts.
  - Reason: two concurrent intents for one session could otherwise both pass the cap; Start, End and the tick take the same lock.
  - Trace: Step 5.1.
- `AzureBlobStore` takes the `generate_blob_sas` function as an injectable keyword (default the SDK's) and `blob_service()` builds the client inside `adapters.azure`.
  - Reason: composition must not import `azure.*` (the new import guard).
  - Trace: Step 3.2, Step 6.5.
- `infra/main.bicep` also changed two comment blocks that said the media job has no database secret.
  - Reason: docs ship with the code; no resource property besides the two lines changed.
  - Trace: Step 6.6.
- `services/api/AGENTS.md` gains a bullet stating D6 as amended by cotraining-D12; the root `CLAUDE.md` and `AGENTS.md` still state D6's bounds unamended. Left as they are (outside the plan's file list, and five W14a slices run in parallel); for David: the root files' D6 lines should name D12 when the wave lands.
  - Trace: Step 7.2.
- `npm ci` was run in the worktree, which had no `node_modules` (the contract regeneration and `check.mjs` need it); `node_modules` is ignored by git.
  - Trace: Step 5.3, Step 8.1.

- Rework round 2: two new settings, `media_retry_backoff_seconds` (30) and `media_run_budget_seconds` (150), proposals beside the other W14a ones (DECISIONS W14a item 19); one `users` column grant to `ct_jobs` in revision 0016 (the slice's own uncommitted revision, so no new revision); `ErasureService.request_erasure` (a W10 file outside the slice's first scope) gains a second blob erase after the commit, and three pre-existing assertions in `tests/app/test_erasure_commands.py` count it.
  - Reason: F-C1 needs the job to see a requested deletion and a second erase to close the window between the first erase and the request's commit; the counts are the same behaviour observed once more, not a weakened test.
  - Trace: Rework 2, F-C1, F-M1, F-m6.

## Blockers

None.

## Release Summary

- **Files:** 34 modified, 24 added (source, tests, docs, contract, Bicep, lock), none removed; plus this log. Rework round 2 touched 22 of them and two more pre-existing files (`services/api/cotraining/app/erasure/commands.py`, `services/api/tests/app/test_erasure_commands.py`): 36 modified, 24 added. Revision 0016 is the head; it is expand-only and reversible (`downgrade 0015` drops `snaps`; recovery path in its docstring).
- **Deploy notes (David's actions, none performed here):** the next deploy applies revision 0016 through the migrate job and updates `caj-cotraining-media` to the tick's `tickSecretRefs`/`tickEnv` (it now reads `database-url-jobs`); no new secret, role, parameter or SKU; `apiMinReplicas` stays 0. Revision 0016 also grants `ct_jobs` `SELECT (erasure_requested_at)` on `users` (rework round 2; revoked by its downgrade). Then run `docs/DEPLOY.md` "First hosted media check" with synthetic images only.
- **Behaviour without storage** (local, compose, tests): the media routes answer 503, erasure deletes no blob, retention has no media step and the media job stays the idle heartbeat, exactly as at 232603f.
- **For David:** the VERIFY items are DECISIONS W14a items 1 (session binding instead of the moment window), 2 (no back-image blur; T1, C1), 3 (queue REST client instead of a fourth dependency), 7 (export metadata only) and 18 (the hosted check). The root `CLAUDE.md` and `AGENTS.md` still state D6 without D12 (Additional or Deviating Changes). Parallel W14a slices touch `composition.py`, `ports.py`, `settings.py` (and the key count in `tests/test_settings.py`), `services/api/AGENTS.md`, `docs/DEPLOY.md`, `docs/DECISIONS.md`, `infra/main.bicep`, `infra/verify.mjs`, `pyproject.toml`/`uv.lock` and `tests/fakes.py`: every edit here is an additive block, so integration keeps both sides, and the settings count is the sum of both slices' keys.
