<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-media-pipeline | agent: plan:wp4-media-pipeline -->
# Implementation Plan: wp4-media-pipeline (BlobStore port, user-delegation SAS, snaps table, media job)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-media-pipeline-research.md`
**Date:** 2026-12-31
**Task kind:** new - STAGE-INPUT `taskKind: new`; no media pipeline exists, only open ports and pre-provisioned Bicep (research §Start Gates)
Recurrence verdict: DOWN - media blobs outliving erasure or retention go down because every snap row is covered by the export, erasure and grant coverage guards and a fake-driven retention test

Run unattended by af-planner (wf-wave W14a). Nobody could be asked: each open decision below carries the recommendation this plan implements, logged as an assumption; David may override any at the plan gate. The `Agent` tool is not available to this role, so the FACTS walk was done in this context. All paths are relative to the worktree `C:/dev/af-wt/wp4-media-pipeline` (repository `cotraining`, branch `run/wp4-media-pipeline`, base 232603f). Commands come from the worktree's `CLAUDE.md`.

## Overview

Build WP4's media I/O for the hosted dev environment (synthetic testers only, cotraining-D12): a `BlobStore` port with an Azure Blob adapter issuing short-lived user-delegation SAS URLs, migration 0016 with a `snaps` table and least-privilege grants, the upload-intent, upload-complete and signed-read routes, and a real media job that re-encodes uploads with Pillow, with its database access wired in Bicep, and export, erasure and retention coverage for `snaps`.

## Objectives

### User Requirements

- "Ok vi skal have færdiggjort CoTraining" (finish CoTraining) — Source: the user request relayed by the harness; this slice is one of the W14a D12 slices.
- The BlobStore port and its Azure Blob adapter: user-delegation SAS for upload to the uploads container, short-lived, write-only, one blob path per snap; signed short-lived reads for pact members only — Source: STAGE-INPUT `task`.
- The snaps table and its roles: migration 0016, `down_revision` 0015, `HEAD_REVISION` 0016, least privilege per role as earlier migrations, expand-contract and reversible — Source: STAGE-INPUT `task`.
- Upload-intent and upload-complete routes behind `current_user` and membership checks — Source: STAGE-INPUT `task`.
- The media job: Pillow re-encode, EXIF stripped, size cap, processed blob written, raw upload deleted — Source: STAGE-INPUT `task`; SPEC AC-4.2, AC-4.3.
- The media job and the storage account/containers in Bicep at the cheapest SKU (Standard_LRS, no geo, lifecycle delete on uploads; managed identity, no account keys) — Source: STAGE-INPUT `task`; research §Evidence `infra/main.bicep:161-264` (already present, verified unchanged).
- Export coverage for every new table; erasure and retention for snaps; fakes for the port; a DECISIONS section; `services/api/AGENTS.md` and `docs/DEPLOY.md` updated — Source: STAGE-INPUT `task`.
- Bounds: no real users; synthetic only; no secrets (Key Vault names only); no deploy, `az`, `gh` or `eas` call; no git remote; no edit to `apps/` or `scripts/spikes/`; new Python dependencies only `azure-storage-blob`, `azure-identity`, `Pillow`, locked exactly with `uv`; never raise a SKU, replica count, retention or size; `apiMinReplicas` stays 0 — Source: STAGE-INPUT `task`.
- T1 bystanders: blur-by-default for the back image if spec or design settles it, otherwise a VERIFY item — Source: STAGE-INPUT `task`; research A4 (not settled: VERIFY).
- Verification: `node scripts/check.mjs` exits 0 with the slice staged — Source: STAGE-INPUT `task`.

### Derived Objectives

- Upload SAS expires at `now + upload_sas_minutes`; read SAS at `now + read_sas_minutes`; no account key in code or config (AC-4.1, AC-4.4) — Derived from: research §Evidence `settings.py:106-115`, SPEC.md:155-158.
- Bytes never pass through the API: `complete` only stats the blob (AC-4.1) — Derived from: research §Alternative C.
- A failed processing retries and ends in a visible `failed` state after `media_max_attempts` (3) — Derived from: research §Evidence PATTERNS.md:54, AC-4.3.
- The media job reaches Postgres as `ct_jobs` through `database-url-jobs`, with `infra/verify.mjs` and its self-test changed in the same slice — Derived from: research Open Decision 5, `infra/AGENTS.md:21`.
- The intent is validated against the caller's own live camera session, since the API cannot read `snap_moments` — Derived from: research A3, Open Decision 1 (a).
- The queue wake-up stays within the allowed dependencies: a small stdlib REST client over `azure-identity` tokens, not `azure-storage-queue` — Derived from: research Open Decision 3 and the task's dependency bound (Open Decision D-3 below).

## Root Cause and Fix

N/A - new work, not a defect fix; the media pipeline is being built for the first time (research §Start Gates).

## Context

### Files this plan touches

Add:

- `services/api/cotraining/domain/snaps.py` — add: pure rules (sides, statuses, transitions, content type and size checks, blob-name derivation, `SnapEventKind`).
- `services/api/cotraining/app/snaps/__init__.py` — add: package docstring.
- `services/api/cotraining/app/snaps/commands.py` — add: `SnapService` (intent, complete, read URL).
- `services/api/cotraining/app/snaps/processor.py` — add: `MediaProcessor` (claim, Pillow re-encode, write renditions, delete raw, retry/fail).
- `services/api/cotraining/adapters/azure/__init__.py` — add: the only package that imports `azure.*`.
- `services/api/cotraining/adapters/azure/blobs.py` — add: `AzureBlobStore`, `AzureBlobEraser`.
- `services/api/cotraining/adapters/azure/queue.py` — add: `AzureQueueWakeup` (stdlib REST, bearer token from `azure-identity`).
- `services/api/cotraining/adapters/azure/config.py` — add: reads `CT_STORAGE_ACCOUNT`, `AZURE_CLIENT_ID`.
- `services/api/cotraining/adapters/db/snaps.py` — add: `SqlSnapStore`, `SqlMediaClaims`, `SqlAssetRetention`.
- `services/api/alembic/versions/0016_snaps.py` — add: the `snaps` table, grants, check constraint, reversible downgrade.
- `services/api/cotraining/http/snaps.py` — add: the three `/v1/media` routes.
- `services/api/tests/domain/test_snaps.py` — add.
- `services/api/tests/app/snaps_support.py`, `services/api/tests/app/test_snap_commands.py`, `services/api/tests/app/test_media_processor.py` — add.
- `services/api/tests/adapters/` is not a directory today; adapter unit tests go to `services/api/tests/test_azure_blobs.py` and `services/api/tests/test_azure_queue.py` — add.
- `services/api/tests/http/test_media_routes.py`, `services/api/tests/http/test_media_membership.py` — add.
- `services/api/tests/db/test_snaps_migration.py`, `services/api/tests/db/test_snaps_store.py` — add.
- `services/api/tests/test_media_job.py` — add.

Modify:

- `services/api/pyproject.toml`, `services/api/uv.lock` — `azure-storage-blob`, `azure-identity`, `Pillow` pinned `==` (verification artefact: `uv.lock`).
- `services/api/cotraining/settings.py` — new numbers: `snap_content_types`, `media_max_attempts`, `media_claim_lease_seconds`, `media_batch_max`, `snap_jpeg_quality`.
- `services/api/cotraining/app/ports.py` — `BlobStore`, `SignedUrl`, `BlobInfo`, `MediaWakeup`, `SnapStore`, `MediaClaims`; `ExportSink`/`AssetRetention` docstrings.
- `services/api/cotraining/adapters/blobs.py` — `NoBlobsYet` docstring; also implements `BlobStore` as "not configured" (raises a `BlobsNotConfigured` the route maps to 503).
- `services/api/cotraining/adapters/db/uow.py` — `snaps` store on the unit of work.
- `services/api/cotraining/adapters/db/grants.py` — head matrix entry for `snaps`.
- `services/api/cotraining/adapters/db/export.py` — `EXPORTED["snaps"]`; the export query for the user's own snaps (metadata only).
- `services/api/cotraining/app/export/builder.py` — README line and the `snaps` group.
- `services/api/cotraining/app/erasure/model.py` — `PERSONAL_DATA_MAP["snaps"]`.
- `services/api/cotraining/adapters/db/erasure.py` — erasure handling for `snaps`.
- `services/api/cotraining/app/retention/tick.py` — docstring only (the port is now implemented).
- `services/api/cotraining/composition.py` — wire `AzureBlobStore`, `AzureBlobEraser`, `AzureQueueWakeup`, `SqlAssetRetention`, `build_media_job`.
- `services/api/cotraining/jobs/media.py` — the real job loop.
- `services/api/cotraining/http/__init__.py` — `include_router(snaps.router)`.
- `services/api/cotraining/http/deps.py` — `require_snap_member`.
- `services/api/tests/fakes.py` — `FakeBlobStore`, `RecordingMediaWakeup`, `FakeSnapStore`, `FakeMediaClaims`.
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0016"`.
- `services/api/tests/test_openapi_auth.py`, `services/api/tests/http/test_erasure_access.py` — new routes enumerated (only if their enumeration is a literal list; otherwise read-only).
- `services/api/tests/test_layout.py` — only if it pins the `adapters` package list.
- `services/api/tests/test_composition.py`, `services/api/tests/test_entrypoints.py` — media job builder cases.
- `packages/contracts/openapi.json` and the generated TypeScript client under `packages/contracts/` — regenerated by `npm run generate -w @cotraining/contracts` (verification artefact).
- `infra/main.bicep` — media job: `secrets: tickSecretRefs`, `env: tickEnv` (as the tick job), no other change.
- `infra/verify.mjs` — the media job may carry the tick job's database wiring; the moment job still may not; self-test cases updated.
- `infra/AGENTS.md`, `docs/DEPLOY.md`, `docs/DECISIONS.md`, `services/api/AGENTS.md`, `services/worker/Dockerfile` (comment) — docs.

Read-only references:

- `services/api/alembic/versions/0015_snap_moments.py`, `0010_erasure_export_retention.py`, `0006_checkin.py` — revision shape and `planned_sessions` columns.
- `services/api/cotraining/http/deps.py:86-118`, `services/api/cotraining/adapters/legal_hold.py`, `services/api/cotraining/app/erasure/commands.py`, `services/api/cotraining/jobs/heartbeat.py`, `services/api/cotraining/jobs/tick.py`, `services/api/tools/scan.py`, `tests/db/test_grants.py`, `tests/db/test_erasure_coverage.py`, `tests/test_export_coverage.py`, `tests/test_legal_hold_seam.py`.
- Platform: `delivery/cotraining/SPEC.md:155-158, 323-324`, `design/ARCHITECTURE.md`, `design/PATTERNS.md`, `design/TECH-SPEC.md`, `THREAT-MODEL.md` (cited by research).

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `infra/AGENTS.md` — always.
- Pure domain, injected clock and randomness, numbers only in `settings.py` with a source comment; `tools/scan.py` enforces (`services/api/AGENTS.md:21, 96`).
- Frozen revisions with literal SQL and role names; grants declared in `grants.py` in the same slice (`0015_snap_moments.py`, `AGENTS.md:99`).
- One `run_command` and exactly one `domain_events` row per state change; payloads ids and codes only (`AGENTS.md:30`); a fake test and a database twin per write command (`AGENTS.md:102`).
- Blocking port calls via `asyncio.to_thread`, with a test proving another thread (`AGENTS.md:101`).
- One 404 body for missing and non-member (`http/deps.py:86-118`); a new route depends on `current_user` (`AGENTS.md:23`).
- No SAS URL, blob name or token in a log line; ids and codes only (THREAT-MODEL T5/T6).
- Missing configuration answers 503, never an import-time crash (`AGENTS.md:26, 74`).
- Source-text tests fold `\r\n` (`CLAUDE.md`).

### External dependencies

- `azure-storage-blob` — version from `uv add`, pinned `==`; `BlobServiceClient.get_user_delegation_key`, `generate_blob_sas`, `BlobSasPermissions` (research §External: unverified, Step 1.2 confirms from the installed source).
- `azure-identity` — version from `uv add`, pinned `==`; `DefaultAzureCredential` / `ManagedIdentityCredential` with `AZURE_CLIENT_ID`.
- `Pillow` — version from `uv add`, pinned `==`; `Image.open` lazy size check, re-encode without `exif`/`icc_profile`.
- Azure Storage Queue REST API (Put Message, Get Messages, Delete Message) — called with stdlib `urllib.request` and a bearer token for scope `https://storage.azure.com/.default`; `x-ms-version` header (no new package, D-3).

## Adjacent Code

- `services/api/cotraining/adapters/blobs.py:1-18` — `NoBlobsYet` stays as the unconfigured fallback (local, tests, compose without Azure).
- `services/api/cotraining/app/erasure/commands.py:64-80` — already calls `BlobEraser.erase_user_blobs` at request time; unchanged, it now gets a real adapter.
- `services/api/cotraining/app/retention/tick.py:89-114` — already accepts `assets: AssetRetention | None` and computes held subjects; unchanged apart from its docstring.
- `services/api/cotraining/adapters/legal_hold.py:35-46` — knows only `report_target`; unchanged (D-8): snaps are held through their owner's user-level hold if the port exposes one, otherwise not at all, pinned by a test.
- `services/api/cotraining/adapters/db/snap_moments.py` and 0015 grants — unchanged: `ct_api` keeps INSERT only, `fire_at` stays unreadable (D-1).
- `infra/main.bicep:161-264` (storage, containers, queues, lifecycle) and `:367-383` (role assignments) — unchanged: already Standard_LRS, shared key off, private containers, 1-day uploads lifecycle, Blob and Queue Data Contributor (which includes the user-delegation-key action).
- `infra/main.bicep:818-872` `caj-cotraining-media` — only its `secrets` and `env` change; trigger, scale, CPU, memory, replicas unchanged.
- `services/api/cotraining/adapters/export_files.py` — the export's local sink; unchanged (the blob `ExportSink` stays a follow-up).

## Simplest Version Considered

The smallest change: a `BlobStore` port, an Azure adapter issuing an upload SAS, one `snaps` table and two routes, and a media job that re-encodes and deletes. This plan adds to it only what the task or a coverage guard requires: the signed-read route (task: "signed short-lived reads for pact members only"; AC-4.4), the export, erasure and grant entries (otherwise `test_export_coverage.py`, `test_erasure_coverage.py` and `test_grants.py` fail), the retention adapter (task: "erasure and retention handling for snaps"), the queue wake-up (without it the queue-triggered media job never runs hosted), and the media job's database wiring (the job must claim rows). It does not add the ARCHITECTURE `media_assets` pair, moment binding, a blurred rendition, chat snaps or a tick re-wake (Out of Scope).

## Implementation Checklist

### [ ] Phase 1: Dependencies and settings

<!-- parallelizable: false -->

- [ ] Step 1.1: Add the dependencies with `uv add --project services/api azure-storage-blob azure-identity Pillow`, then rewrite each entry in `services/api/pyproject.toml` `[project].dependencies` as `==<resolved version>` and run `uv lock --project services/api`.
  - Why: STAGE-INPUT task bound (exact versions, uv); research §Evidence `pyproject.toml`.
  - Success: three `==` pins in `pyproject.toml`; `uv.lock` contains them; no other new top-level dependency (in particular no `azure-storage-queue`, no `aiohttp`).
  - Validation: `uv sync --project services/api` and `grep -n "azure\|Pillow" services/api/pyproject.toml`.
- [ ] Step 1.2: Confirm the SDK facts research could not verify, by reading the installed sources under `services/api/.venv/Lib/site-packages/azure/storage/blob/` (`_shared_access_signature.py`, `_blob_service_client.py`) and `PIL/Image.py`: the signature of `generate_blob_sas` with `user_delegation_key`, `BlobSasPermissions(create=, write=, read=)`, `get_user_delegation_key(key_start_time, key_expiry_time)`, `ContentSettings`, and Pillow's lazy `open` plus `DecompressionBombError`. Record the confirmed facts and versions in the DECISIONS section (Step 7.1).
  - Why: research §External ("to be confirmed by the plan's first step").
  - Success: each fact cited by file and line in DECISIONS; if one differs, the adapter in Phase 3 follows the installed source and the difference is written down.
  - Validation: (manual verification) the DECISIONS text names each file read.
- [ ] Step 1.3: Add to `services/api/cotraining/settings.py`, in the TECH-SPEC section 5 block, each with a source comment: `snap_content_types: tuple[str, ...] = ("image/jpeg",)` (PATTERNS:83, D-6), `media_max_attempts: int = 3` (PATTERNS:54), `media_claim_lease_seconds: int = 300` (matches `replicaTimeout` 300, `infra/main.bicep:818-872`), `media_batch_max: int = 10` (one execution's work bound), `snap_jpeg_quality: int = 85` (rendition quality; plan decision, DECISIONS). Extend `tests/test_settings.py` only if it enumerates fields.
  - Why: research §Evidence `settings.py` "Not present"; `tools/scan.py` literal rule.
  - Success: `Settings()` exposes the five fields; no literal of these values elsewhere.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py` and `uv run --directory services/api python -m tools.scan`.

### [ ] Phase 2: Domain and ports (test first)

<!-- parallelizable: false -->

- [ ] Step 2.1: Write `services/api/tests/domain/test_snaps.py` first, then `services/api/cotraining/domain/snaps.py`: `SnapSide` (`front`, `back`), `SnapStatus` (`pending_upload`, `uploaded`, `processing`, `ready`, `failed`, `rejected`, `expired`, `erased`), the allowed transitions (`pending_upload→uploaded|rejected`, `uploaded→processing`, `processing→ready|uploaded|failed`, `ready→expired`, any→`erased`), `check_upload_request(content_type, byte_size, settings)` returning a refusal code (`unsupported_type`, `too_large`) or none, `upload_blob_name(user_id, snap_id)` = `f"{user_id}/{snap_id}.jpg"`, `rendition_blob_name(user_id, snap_id, rendition)` with rendition `display`/`thumb`, `upload_expiry(now, settings)` = `now + upload_sas_minutes`, `read_expiry(now, settings)`, and `SnapEventKind` (`snap_upload_issued`, `snap_uploaded`).
  - Why: research §Selected Approach (pure domain), §Conventions; AC-4.1, AC-4.2; D-1, D-6.
  - Success: tests cover every transition allowed and refused, both refusal codes, the boundary `byte_size == snap_max_mb * 1024 * 1024` accepted and +1 refused, and the names contain only ids.
  - Validation: `uv run --directory services/api pytest tests/domain/test_snaps.py`.
- [ ] Step 2.2: Add to `services/api/cotraining/app/ports.py`, beside `BlobEraser`: frozen dataclasses `SignedUrl(url: str, expires_at: datetime)` and `BlobInfo(size: int, content_type: str | None)`; `BlobStore` Protocol (sync methods, called through `asyncio.to_thread` by the app): `upload_url(container, name, content_type, expires_at) -> SignedUrl` (create-only), `read_url(container, name, expires_at) -> SignedUrl` (read-only), `stat(container, name) -> BlobInfo | None`, `download(container, name, max_bytes) -> bytes`, `put(container, name, data, content_type) -> None`, `delete(container, name) -> None`, `delete_prefix(container, prefix) -> int`; `MediaWakeup` Protocol (`wake() -> None`, `drain() -> int`); `SnapStore` (insert, get, mark_uploaded, mark_rejected, list for export) and `MediaClaims` (claim, finish_ready, release_retry, mark_failed). Update the `ExportSink` and `AssetRetention` docstrings to say what is now implemented.
  - Why: research §Selected Approach, §Evidence `ports.py:1348-1370`, ARCHITECTURE.md:79.
  - Success: mypy strict passes; no `azure` import in `ports.py`.
  - Validation: `uv run --directory services/api mypy`.
- [ ] Step 2.3: Add to `services/api/tests/fakes.py`, beside `RecordingBlobEraser`: `FakeBlobStore` (in-memory dict per container; `upload_url`/`read_url` return `fake://<container>/<name>?exp=<iso>` and record calls; a test helper `simulate_upload(container, name, data, content_type)`), `RecordingMediaWakeup` (counts `wake`, a `fail_next` switch), `FakeSnapStore`, `FakeMediaClaims`. Each fake records the thread it ran on so Step 4.x can assert `to_thread`.
  - Why: STAGE-INPUT task ("Fakes for the port in tests"); research §Conventions `tests/fakes.py:1838, 1899`.
  - Success: fakes satisfy the Protocols under mypy strict.
  - Validation: `uv run --directory services/api mypy`.

### [ ] Phase 3: Azure adapters

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/cotraining/adapters/azure/config.py`: `storage_account() -> str | None` from `CT_STORAGE_ACCOUNT`, account URL `https://{account}.blob.core.windows.net` and `https://{account}.queue.core.windows.net`, credential factory `DefaultAzureCredential(managed_identity_client_id=AZURE_CLIENT_ID)` built lazily (no import-time network). No key, connection string or SAS token is read from the environment.
  - Why: research §Evidence `infra/main.bicep:403-420` (`AZURE_CLIENT_ID`, `CT_STORAGE_ACCOUNT` already in `sharedEnv`); AC-4.1 (no account key).
  - Success: `storage_account()` is `None` without the variable; importing the module makes no network call.
  - Validation: `uv run --directory services/api pytest tests/test_azure_blobs.py`.
- [ ] Step 3.2: Add `services/api/cotraining/adapters/azure/blobs.py`: `AzureBlobStore(BlobStore)` over `BlobServiceClient(account_url, credential)`; a cached user-delegation key valid for at most 1 hour and refreshed when within `read_sas_minutes` of expiry; `upload_url` signs `BlobSasPermissions(create=True, write=True)` for exactly that blob name in `uploads` with `expiry=expires_at`, `start` = now minus 1 minute (clock skew), `protocol="https"`, `content_type` set; `read_url` signs `read=True` only for one blob in `proofs`; `stat` returns `None` on `ResourceNotFoundError`; `download` refuses (raises) above `max_bytes` from `stat` first; `put` sets `ContentSettings(content_type="image/jpeg")` and `overwrite=True`; `delete` ignores not-found; `delete_prefix` lists by `name_starts_with` and deletes. `AzureBlobEraser(BlobEraser)`: `erase_user_blobs(user_id)` runs `delete_prefix(c, f"{user_id}/")` for `uploads` and `proofs` off-loop and returns the count. The container names are constants with a comment pointing at `infra/main.bicep:183-197`.
  - Why: STAGE-INPUT task (user-delegation SAS, write-only upload, one path per snap, short-lived reads); research §Selected Approach, ARCHITECTURE.md:280-284 (erasure, both containers).
  - Success: unit tests in `services/api/tests/test_azure_blobs.py` with a stubbed `BlobServiceClient` (no network, no Azurite) show: the upload SAS query has `sp` without `r`/`d`/`l`, `sr=b`, `se` equal to `expires_at`, `skoid` present (user-delegation) and no `sig` derived from an account key; the read SAS has `sp=r`; no URL appears in captured log records; `delete_prefix` deletes only names under the prefix.
  - Validation: `uv run --directory services/api pytest tests/test_azure_blobs.py`.
- [ ] Step 3.3: Add `services/api/cotraining/adapters/azure/queue.py`: `AzureQueueWakeup(MediaWakeup)`; `wake()` POSTs an empty-payload message (`<QueueMessage><MessageText></MessageText></QueueMessage>`) to `https://{account}.queue.core.windows.net/media-jobs/messages` with `Authorization: Bearer <token>` (scope `https://storage.azure.com/.default`), `x-ms-version` fixed in the module, timeout 5 s; `drain()` GETs up to 32 messages with a visibility timeout and DELETEs each with its pop receipt, returning the count. Uses `urllib.request` with an `https://` scheme assertion before opening (ruff S310 annotated with that reason); the XML response is parsed with `xml.etree.ElementTree` over the fixed Azure schema only (ruff S314 annotated; or `defusedxml` is not added). A send failure is logged as a code only and swallowed by the caller (the row stays `uploaded`).
  - Why: research Alternative B (selected queue wake-up; the job must delete messages or KEDA re-runs it), D-3 (no new package beyond the three allowed).
  - Success: `services/api/tests/test_azure_queue.py` with a patched opener proves the URL, method, headers and body; that a non-https URL is refused; that `drain` deletes each message it received; that no token appears in logs.
  - Validation: `uv run --directory services/api pytest tests/test_azure_queue.py`.
- [ ] Step 3.4: Update `services/api/cotraining/adapters/blobs.py`: `NoBlobsYet` keeps `erase_user_blobs` returning 0 and also implements `BlobStore` and `MediaWakeup` by raising `BlobsNotConfigured` (defined in `app/ports.py`), so routes answer 503 without storage configured; docstring updated.
  - Why: research §Conventions (missing config answers 503); `composition.py:150-215`.
  - Success: test asserting `POST /v1/media/upload-url` returns 503 with the unconfigured container (Step 5.3).
  - Validation: `uv run --directory services/api pytest tests/http/test_media_routes.py`.

### [ ] Phase 4: Migration 0016, grants and database adapters

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `services/api/alembic/versions/0016_snaps.py` (`revision = "0016"`, `down_revision = "0015"`), frozen literal SQL in the shape of `0015_snap_moments.py`: `CREATE TABLE snaps (id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES users(id), planned_session_id uuid NOT NULL REFERENCES planned_sessions(id), moment_id uuid NULL REFERENCES snap_moments(id), side text NOT NULL CHECK (side IN ('front','back')), status text NOT NULL CHECK (status IN (<the eight statuses>)), content_type text NOT NULL, byte_size integer NULL, upload_blob text NULL, display_blob text NULL, thumb_blob text NULL, attempts integer NOT NULL DEFAULT 0, failure_code text NULL, claimed_at timestamptz NULL, created_at timestamptz NOT NULL, upload_expires_at timestamptz NOT NULL, uploaded_at timestamptz NULL, ready_at timestamptz NULL, expired_at timestamptz NULL)`, index on `(status, claimed_at)` and on `(planned_session_id)`, ownership to `ct_owner` with the `GRANT CREATE ... TO ct_owner` dance as 0015, `REVOKE ALL ON snaps FROM PUBLIC`. Grants (least privilege): `ct_api` SELECT (all but `claimed_at`), INSERT, UPDATE (`status`, `byte_size`, `uploaded_at`, `failure_code`, `upload_blob`); `ct_jobs` SELECT, UPDATE (`status`, `attempts`, `claimed_at`, `failure_code`, `display_blob`, `thumb_blob`, `upload_blob`, `ready_at`, `expired_at`); `ct_erasure` SELECT, UPDATE (`status`, `upload_blob`, `display_blob`, `thumb_blob`, `byte_size`, `failure_code`); `ct_readonly` SELECT on every column except the three blob-name columns. Downgrade: `DROP TABLE snaps` with a docstring recovery path (the table holds only synthetic rows before real users; renditions in `proofs` age out by the 90-day lifecycle; uploads by the 1-day rule). Expand only: no existing table or grant changes.
  - Why: STAGE-INPUT task; research A2, §Evidence `0015_snap_moments.py`, `grants.py:576-610`; D-1 (moment_id nullable and unused).
  - Success: `alembic upgrade head` then `downgrade 0015` then `upgrade head` succeed on the compose Postgres; the grant matrix in the database equals `grants.py`.
  - Validation: `uv run --directory services/api pytest tests/db/test_snaps_migration.py tests/db/test_grants.py tests/test_alembic_revisions.py`.
- [ ] Step 4.2: Add the `snaps` entry to the head matrix in `services/api/cotraining/adapters/db/grants.py` exactly as Step 4.1, and set `HEAD_REVISION = "0016"` in `services/api/tests/db/support.py:46`.
  - Why: research §Evidence `grants.py`, `tests/db/support.py:46`; STAGE-INPUT task.
  - Success: `tests/db/test_grants.py` passes; removing one grant from the migration makes it fail (negative control, run once and reverted with `git checkout --`).
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py`.
- [ ] Step 4.3: Add `services/api/cotraining/adapters/db/snaps.py`: `SqlSnapStore` (as `ct_api`: insert, get by id joined to the session's pact for membership, `mark_uploaded` and `mark_rejected` as conditional UPDATEs on `status = 'pending_upload'`, count per session and side, list own snaps for export); `SqlMediaClaims` (as `ct_jobs`: `claim(now, lease, limit)` = `UPDATE snaps SET status='processing', attempts=attempts+1, claimed_at=:now WHERE id IN (SELECT id FROM snaps WHERE status='uploaded' OR (status='processing' AND claimed_at < :now - lease) ORDER BY uploaded_at LIMIT :limit FOR UPDATE SKIP LOCKED) RETURNING ...`; `finish_ready`, `release_retry`, `mark_failed`, each conditional on `status='processing'`); `SqlAssetRetention(AssetRetention)` (as `ct_jobs`: `ready` snaps with `ready_at <= now - media_retention_days`, skip ids and owners `held` names, set `expired`, clear rendition names after deleting the blobs through `BlobStore`). Wire `snaps` into `services/api/cotraining/adapters/db/uow.py`.
  - Why: research §Selected Approach, TECH-SPEC ADR-03 (conditional claim), ARCHITECTURE.md:297-300 (retention), D-8.
  - Success: database twins in `services/api/tests/db/test_snaps_store.py` show: two concurrent claims never return the same row; a stale `processing` row is reclaimed; a conditional update on the wrong status changes nothing; retention expires day 91 and keeps day 90 and a held owner's snap.
  - Validation: `uv run --directory services/api pytest tests/db/test_snaps_store.py`.

### [ ] Phase 5: Application service, routes and membership

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/cotraining/app/snaps/commands.py`: `SnapService` with injected clock, id source and settings. `request_upload(user_id, session_id, side, content_type, byte_size)`: the session must be the caller's own, `status = 'live'` and `check_in_mode = 'camera'`; at most `snaps_per_session_max` snaps per side per session (counting every non-`rejected` row); domain refusal codes from Step 2.1; then one `run_command` inserting the row (`pending_upload`, `upload_blob` from Step 2.1, `upload_expires_at`) with one `snap_upload_issued` event (ids and codes only), and returns `SignedUrl` from `BlobStore.upload_url` via `asyncio.to_thread`. `complete(user_id, snap_id)`: own snap, `pending_upload`; `stat` the blob off-loop; missing → 409 `not_uploaded`; size above `snap_max_mb` or content type not allowed → delete the blob, `mark_rejected`, 422 `too_large`/`unsupported_type`; otherwise one `run_command` with `mark_uploaded` and one `snap_uploaded` event, then `MediaWakeup.wake()` off-loop after commit, a failure logged as a code only. `read_url(user_id, snap_id, rendition)`: caller is a member of the session's pact, status `ready`; `BlobStore.read_url` on `proofs` with `read_expiry`; otherwise the one 404.
  - Why: STAGE-INPUT task; research Open Decisions 1, 4, 6; AC-4.1, AC-4.2, AC-4.4; `AGENTS.md:30, 101`.
  - Success: `services/api/tests/app/test_snap_commands.py` (with `snaps_support.py`) covers: own live camera session accepted; partner's session, ended session, manual session, cap reached refused; exactly one event per state change and none on a refusal; the SAS expiry equals `now + upload_sas_minutes`; oversized and wrong-type uploads are deleted and rejected; a wake-up failure leaves the row `uploaded` and the route 200; blob calls ran on another thread.
  - Validation: `uv run --directory services/api pytest tests/app/test_snap_commands.py`.
- [ ] Step 5.2: Add `require_snap_member` to `services/api/cotraining/http/deps.py` beside `require_timeline_member` (snap → session → pact membership, one 404 body), and `services/api/cotraining/http/snaps.py` with `POST /v1/media/upload-url` (body `session_id`, `side`, `content_type`, `byte_size`; response `snap_id`, `url`, `expires_at`, `blob_headers`), `POST /v1/media/{snap_id}/complete` (response `snap_id`, `status`), `GET /v1/media/{snap_id}/url?rendition=display|thumb` (response `url`, `expires_at`, `side`), every one depending on `current_user`; responses set `Cache-Control: no-store`. Register the router in `services/api/cotraining/http/__init__.py`.
  - Why: research §Evidence SPEC.md:323-324, `deps.py:86-118`, `AGENTS.md:23`; D-2 (`side` returned so a client may blur on display later).
  - Success: `services/api/tests/http/test_media_routes.py` and `test_media_membership.py`: 401 without a token; a non-member and a missing snap get byte-identical 404 bodies; a member gets a read URL only for `ready`; 503 without storage; `tests/test_openapi_auth.py` and `tests/http/test_erasure_access.py` pass with the new routes enumerated (an erased user gets what the existing routes give).
  - Validation: `uv run --directory services/api pytest tests/http tests/test_openapi_auth.py`.
- [ ] Step 5.3: Regenerate the contract: `npm run generate -w @cotraining/contracts`.
  - Why: research §Selected Approach (contract regeneration, AC-X6).
  - Success: `packages/contracts/openapi.json` and the generated client contain the three paths; `npm run check -w @cotraining/contracts` exits 0.
  - Validation: `npm run check -w @cotraining/contracts`.

### [ ] Phase 6: Media job, export, erasure, retention, composition, infra

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `services/api/cotraining/app/snaps/processor.py`: `MediaProcessor.run_once(now)` claims up to `media_batch_max` rows; for each: `download(uploads, upload_blob, snap_max_mb bytes)`; `Image.open` and refuse when `width * height > snap_max_pixels` before `load()` (and catch `DecompressionBombError`, `UnidentifiedImageError`); `ImageOps.exif_transpose` then convert to `RGB`; build each rendition (`display` at `snap_display_px`, `thumb` at `snap_thumb_px`, longest side, `thumbnail` with LANCZOS) as a new image from pixel data and save as JPEG at `snap_jpeg_quality` with no `exif`, no `icc_profile` and empty `info`; `put` both to `proofs`; `finish_ready` (names set, `upload_blob` cleared); then `delete` the raw upload. A permanent error (decode, pixel cap, size) → `mark_failed` with a code and the raw deleted; a transient error (storage) → `release_retry` while `attempts < media_max_attempts`, else `mark_failed`. Pillow calls and blob calls run in `asyncio.to_thread`. No event rows (bookkeeping, research §Conventions; DECISIONS).
  - Why: STAGE-INPUT task; AC-4.2, AC-4.3; TECH-SPEC ADR-03; research Q6.
  - Success: `services/api/tests/app/test_media_processor.py`, with JPEGs generated at test time (solid colour images carrying a synthetic EXIF block with GPS and `Make`/`Model` tags written by Pillow), proves: the output has no EXIF, GPS, maker, ICC or XMP (`Image.open(out).getexif()` empty, `info` has no `exif`/`icc_profile`); sizes are at most 1600 and 320; an over-pixel image fails permanently without `load()`; a storage error on the 3rd attempt ends `failed`; the raw upload is gone after success and after a permanent failure. No committed image file.
  - Validation: `uv run --directory services/api pytest tests/app/test_media_processor.py`.
- [ ] Step 6.2: Replace the heartbeat-only `services/api/cotraining/jobs/media.py` with: `build_media_job()` from `composition.py` (returns `None` without `COTRAINING_DATABASE_URL` or `CT_STORAGE_ACCOUNT`, then the job keeps the heartbeat and logs an `*_OFF` code as `jobs/tick.py` does); with both, one execution = `wakeup.drain()`, then `processor.run_once` in a loop until a claim returns nothing or `media_batch_max` batches, then exit 0. Keep `python -m cotraining.entrypoints media` as the entry.
  - Why: research §Evidence `jobs/media.py:1-18`, ARCHITECTURE.md:97 (queue `media-jobs`); Alternative B (the database is the work list, the message only wakes).
  - Success: `services/api/tests/test_media_job.py` and `tests/test_entrypoints.py`: unconfigured → heartbeat path unchanged; configured with fakes → messages drained, rows processed, exit.
  - Validation: `uv run --directory services/api pytest tests/test_media_job.py tests/test_entrypoints.py tests/test_heartbeat.py`.
- [ ] Step 6.3: Export: add `"snaps": ("snaps", "snaps")` (group per the existing `EXPORTED` shape) to `services/api/cotraining/adapters/db/export.py`, with the query for the user's own snaps returning `id`, `planned_session_id`, `side`, `status`, `created_at`, `uploaded_at`, `ready_at`, `expired_at` and never a blob name or URL; add the group to `services/api/cotraining/app/export/builder.py` and change its README line (`builder.py:51`) to say the export carries snap metadata and the images are a named follow-up.
  - Why: STAGE-INPUT task ("export coverage entry for every new table"); research §Evidence `export.py:149-172`, D-7.
  - Success: `tests/test_export_coverage.py` passes; `tests/app/test_export_builder.py` and `tests/db/test_export_store.py` extended with one synthetic snap; no blob name in the zip.
  - Validation: `uv run --directory services/api pytest tests/test_export_coverage.py tests/app/test_export_builder.py tests/db/test_export_store.py`.
- [ ] Step 6.4: Erasure: add `PERSONAL_DATA_MAP["snaps"]` in `services/api/cotraining/app/erasure/model.py` (`user_id` `_P`; `upload_blob`, `display_blob`, `thumb_blob`, `byte_size`, `failure_code` `_C`; the rest `_N`), and the handling in `services/api/cotraining/adapters/db/erasure.py`: the user's snaps set `status = 'erased'` and the cleared columns NULL as `ct_erasure`. The blobs are already deleted at request time by `AzureBlobEraser` (Step 3.2).
  - Why: STAGE-INPUT task; research §Evidence `model.py:143-146`, `AGENTS.md:114`; ARCHITECTURE.md:280-284.
  - Success: `tests/db/test_erasure_coverage.py` passes; `tests/db/test_erasure_store.py` gains a twin showing the snap row cleared and the partner's snaps untouched; `tests/app/test_erasure_commands.py` shows `erase_user_blobs` called before the request is recorded (already the order).
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py tests/db/test_erasure_store.py tests/app/test_erasure_commands.py`.
- [ ] Step 6.5: Composition: in `services/api/cotraining/composition.py`, when `CT_STORAGE_ACCOUNT` is set build one `AzureBlobStore`, `AzureBlobEraser` and `AzureQueueWakeup` and wire them into `SnapService` and the erasure command (`composition.py:185` uses `AzureBlobEraser` then, `NoBlobsYet` otherwise); `build_retention_tick` passes `SqlAssetRetention` when storage is configured (`composition.py:369`, otherwise `None` as today); add `build_media_job`. Update the retention tick docstring (`app/retention/tick.py:22-24`).
  - Why: research §Evidence `composition.py:150-215, 354-370`.
  - Success: `tests/test_composition.py` shows each branch (storage set or not) with no network call at build time.
  - Validation: `uv run --directory services/api pytest tests/test_composition.py tests/app/test_retention_tick.py`.
- [ ] Step 6.6: Infra: in `infra/main.bicep` give `caj-cotraining-media` the tick job's `secrets: tickSecretRefs` and `env: tickEnv` (the `database-url-jobs` Key Vault reference as `COTRAINING_DATABASE_URL`, plus `sharedEnv`); change nothing else (trigger, scale, CPU, memory, SKU, lifecycle, `apiMinReplicas`). In `infra/verify.mjs` allow the media job the tick wiring and keep refusing it the api and migrate wiring; the moment job keeps refusing all database access; update the self-test table (`verify.mjs:395-518`) so "media job given the tick env" is now accepted and a new case "moment job given the tick env" is refused.
  - Why: research Open Decision 5, §Evidence `infra/main.bicep:818-872`, `infra/AGENTS.md:21`; task Bicep bound (cheapest SKU unchanged).
  - Success: `node infra/verify.mjs --self-test` and `node infra/verify.mjs` exit 0; `git diff infra/main.bicep` shows only the media job's two lines.
  - Validation: `node infra/verify.mjs --self-test && node infra/verify.mjs`.

### [ ] Phase 7: Documentation

<!-- parallelizable: false -->

- [ ] Step 7.1: Add `## W14a decisions (slice wp4-media-pipeline, 2026-12-31)` to `docs/DECISIONS.md` before `## David's decisions`, numbered: the single `snaps` table (A2) and how the moment pairing adds later by expand; D-1 session binding instead of moment window (VERIFY against AC-4.7); D-2 no blur, stored as taken (VERIFY David, T1, C1); D-3 queue REST client with no `azure-storage-queue`; D-4 SAS cannot cap bytes, `complete` and the job reject, 1-day lifecycle bounds cost; D-5 media job as `ct_jobs`; D-6 JPEG only; D-7 export metadata only; D-8 no snap legal-hold kind; the bookkeeping-without-events rule; the confirmed SDK facts and versions from Step 1.2; the new settings; named follow-ups (moment binding, `POST /sessions/{id}/snaps`, chat snaps, tick re-wake of stuck rows, blob `ExportSink`, export of image bytes, Azurite delegation-SAS check).
  - Why: STAGE-INPUT task ("the slice's DECISIONS section"); research Open Decisions 1-9.
  - Success: the section exists with every item above.
  - Validation: `grep -n "W14a decisions (slice wp4-media-pipeline" docs/DECISIONS.md`.
- [ ] Step 7.2: Update `services/api/AGENTS.md` (the `BlobStore` port and `adapters.azure` as the only `azure.*` importer; the media job; `snaps` grants; the off-loop rule applies to blob and Pillow calls; no SAS or blob name in logs), `infra/AGENTS.md:21` (media now carries the tick job's database wiring), `docs/DEPLOY.md:49` (same) plus a short "First hosted media check" for David (upload with an issued SAS, `complete`, the job processes, read URL works and expires after 5 minutes, an unsigned blob URL is refused, `uploads` empty after processing) and `services/worker/Dockerfile:6` comment (Pillow is now used; wheels are manylinux, no system package needed unless Step 1.1's resolution says otherwise).
  - Why: STAGE-INPUT task; research Open Decision 9, §Evidence `Dockerfile:6`, `DEPLOY.md:49`; non-negotiable 7 (docs ship with code).
  - Success: each file names the change; no secret, key or SAS value anywhere.
  - Validation: `node scripts/secret-scan.mjs`.

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp4-media-pipeline add -A` is staging only, never a commit).
  - Commands: `uv sync --project services/api`, `node scripts/check.mjs` (secret scan, scripts test, infra verify self-test, infra verify, ruff check, ruff format --check, mypy, pytest, scan, contracts, mobile lint, typecheck, test). If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun up to 12 times, logging each retry in the changes log (STAGE-INPUT task).
- [ ] Step 8.2: Fix minor issues inline (ruff, format, mypy, a missed enumeration list).
- [ ] Step 8.3: For anything beyond minor (a coverage guard refusing the design, a Bicep build failure, an SDK fact contradicting Step 3.2): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT task verification.
- The head revision is 0016 and reversible — Command: `uv run --directory services/api pytest tests/db/test_snaps_migration.py tests/test_alembic_revisions.py` — Traces to: STAGE-INPUT task (migration 0016).
- Grants equal the declared least-privilege matrix — Command: `uv run --directory services/api pytest tests/db/test_grants.py` — Traces to: STAGE-INPUT task (roles).
- Export and erasure coverage include `snaps` — Command: `uv run --directory services/api pytest tests/test_export_coverage.py tests/db/test_erasure_coverage.py` — Traces to: STAGE-INPUT task.
- Upload SAS is user-delegation, create/write only, one blob, expires at `now + upload_sas_minutes`; read SAS is read only — Command: `uv run --directory services/api pytest tests/test_azure_blobs.py` — Traces to: AC-4.1, AC-4.4.
- Processed renditions carry no EXIF, GPS, device or ICC metadata and respect the size and pixel caps; raw uploads are deleted — Command: `uv run --directory services/api pytest tests/app/test_media_processor.py` — Traces to: AC-4.2, AC-4.3.
- Routes require `current_user`; non-member equals missing (404) — Command: `uv run --directory services/api pytest tests/http/test_media_membership.py tests/test_openapi_auth.py` — Traces to: STAGE-INPUT task, AC-4.4.
- Bicep: media job has the tick database wiring, moment job none, nothing else changed — Command: `node infra/verify.mjs --self-test && node infra/verify.mjs` — Traces to: D-5, task cost bound.
- No new dependency beyond the three allowed — Command: `grep -c "==" services/api/pyproject.toml` compared with the base, and `git -C C:/dev/af-wt/wp4-media-pipeline diff 232603f -- services/api/pyproject.toml` — Traces to: task dependency bound.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Real user-delegation SAS upload and read against the hosted storage account, and a 401/403 on an unsigned blob URL — How to verify: David runs `docs/DEPLOY.md` "First hosted media check" after his next deploy — Traces to: AC-4.1, AC-4.4, research A1.
- KEDA wakes `caj-cotraining-media` from a message the API sent, and the queue is empty after the execution — How to verify: same check, Container Apps job execution history — Traces to: research Alternative B.
- Blur-by-default for the back image — How to verify: David decides (with C1 counsel) — Traces to: THREAT-MODEL T1, research A4.

## Testing

Characterisation first: before changing `jobs/media.py`, `composition.py`, `adapters/blobs.py` and `infra/verify.mjs`, run their existing tests (`tests/test_heartbeat.py`, `tests/test_entrypoints.py`, `tests/test_composition.py`, `tests/app/test_erasure_commands.py`, `tests/app/test_retention_tick.py`, `node infra/verify.mjs --self-test`) and keep them green; the unconfigured paths (no storage, no database) must behave exactly as at 232603f. Domain rules are written test first (Step 2.1). Each write command has a fake test and a database twin (Steps 5.1, 4.3). Adapter tests stub the Azure SDK and the urllib opener: no network, no Azurite. Image fixtures are generated in the test (synthetic solid colours with synthetic EXIF), never committed.

Negative controls (each applied once, observed red, reverted with `git checkout -- <file>`): remove `snaps` from `EXPORTED` (coverage test fails); remove one grant in 0016 (grant test fails); save the display rendition with `exif=original.info["exif"]` (processor test fails); sign the upload SAS with `read=True` (adapter test fails); give the moment job `tickEnv` in a scratch copy of the Bicep template inside the verify self-test (self-test reports it).

Why it was not caught: N/A - new work, nothing existed to catch.

## Falsifiable Verification

- An upload URL can only create or write its one blob and expires within `upload_sas_minutes`. Fails when: `tests/test_azure_blobs.py` finds `r`, `d` or `l` in `sp`, `sr` other than `b`, `se` later than `expires_at`, or no `skoid`.
- The API never handles media bytes. Fails when: a test finds `download` or `put` called by `SnapService` or a route, or `http/snaps.py` declares a `File`/`UploadFile`/body bytes parameter.
- A processed rendition holds no EXIF, GPS or device identifier. Fails when: `Image.open(rendition).getexif()` is non-empty or `info` holds `exif` or `icc_profile` in `tests/app/test_media_processor.py`.
- The raw upload is deleted after success and after a permanent failure. Fails when: `FakeBlobStore` still holds `uploads/<user>/<snap>.jpg` after `run_once`.
- A failed job retries and ends visible. Fails when: after `media_max_attempts` storage errors the row is not `failed`, or before it the row is not back to `uploaded`.
- A non-member cannot tell a snap exists. Fails when: the 404 bodies for a missing and a non-member snap differ in `tests/http/test_media_membership.py`.
- Erasure leaves no blob name or blob for the user. Fails when: the erasure twin finds a non-NULL blob column for the erased user, or `AzureBlobEraser` lists a remaining name under `<user_id>/` in either container (stub test).
- Retention expires day 91 and keeps day 90 and held owners. Fails when: `tests/db/test_snaps_store.py` finds the day-90 or held row `expired`, or the day-91 row still `ready`.
- The media job's database access does not spread. Fails when: `node infra/verify.mjs --self-test` accepts the moment job with `tickEnv`, or the media job with `apiEnv` or `migrateSecretRefs`.
- No SKU, replica, retention or size grows. Fails when: `git diff 232603f -- infra/main.bicep` shows a change outside the media job's `secrets` and `env` lines.

## Bug Class and Guard

N/A - new work, not a defect fix; the existing coverage guards (export, erasure, grants) apply to the new table without change.

## Risks

- The SDK's SAS signature differs from research's unverified knowledge — Mitigation: Step 1.2 reads the installed source first; Step 3.2 follows it.
- The hand-rolled queue REST client gets a header or XML detail wrong and only fails hosted — Mitigation: unit tests pin the documented request shape; a lost wake-up leaves rows `uploaded` (no data loss); the hosted check in DEPLOY.md; D-3 lets David choose `azure-storage-queue` instead.
- A caller uploads more than `snap_max_mb` within the SAS window — Mitigation: D-4; `complete` and the job reject and delete; 1-day lifecycle; 5-minute SAS.
- Pillow decompression bomb or a malformed JPEG — Mitigation: pixel check before `load()`, caught exceptions, size cap before download, 1 GiB job memory unchanged.
- `ct_jobs` gains write access to `snaps` and the media job gains the tick's database secret — Mitigation: column-level UPDATE grants only; `verify.mjs` keeps the moment job without database access; recorded in DECISIONS (D-5).
- Parallel W14a slices (`wp7-expo-push-sender`, `wp4-live-channel`) touch `composition.py`, `ports.py`, `services/api/AGENTS.md`, `docs/DEPLOY.md`, `docs/DECISIONS.md`, `infra/main.bicep`, `infra/verify.mjs`, `pyproject.toml`/`uv.lock` and `tests/fakes.py` — Mitigation: edits are additive blocks; the wave serialises overlapping slices from `editedFiles`/`verificationArtefacts`; integration resolves by keeping both sides.
- Proofs lifecycle (90 days from blob creation) could delete a held snap's rendition — Mitigation: no snap legal-hold kind exists yet (D-8); recorded as a follow-up for the report-on-snap revision.
- `tests/db` flakes (XX000 on `ct_owner`, deadlock) — Mitigation: the task's retry rule, each retry logged.

## Open Decisions (resolve before implementing)

Each is taken unattended on the recommendation below and logged in DECISIONS; David may override at the plan gate.

- D-1 Moment binding — Recommended: validate the intent against the caller's own live `camera` session with the per-side cap; `moment_id` nullable and unused; `wp4-moment-job` adds the window rule (AC-4.7) and grants. Impact if deferred: none for synthetic testers; a partner cannot yet tell an on-moment snap from an off-moment one (VERIFY).
- D-2 Back-image blur (T1) — Recommended: store as taken, no blur rendition; return `side` so the client can blur on display after David's decision with C1. Impact if deferred: none while users are synthetic; blocks real users until decided.
- D-3 Wake-up client — Recommended: a stdlib REST client with an `azure-identity` token (the task allows only `azure-storage-blob`, `azure-identity`, `Pillow`); alternative `azure-storage-queue` if David allows a fourth dependency; cron is rejected (job replacement, an execution a minute). Impact if deferred: the hosted media job never wakes.
- D-4 Upload size above the cap within the SAS window — Recommended: accept, reject at `complete` and in the job, rely on the 1-day lifecycle. Impact if deferred: none; a hard cap is a spend and architecture question.
- D-5 Media job database access — Recommended: `ct_jobs` through the existing `database-url-jobs` secret, `verify.mjs` updated. Impact if deferred: the job cannot claim rows.
- D-6 Content types — Recommended: `image/jpeg` only; refusal 422 `unsupported_type`. Impact if deferred: none.
- D-7 Export of snaps — Recommended: metadata now, image bytes a named follow-up. Impact if deferred: AC-9.2/9.3 partially open for images (VERIFY).
- D-8 Legal hold on snaps — Recommended: no new `subject_kind`; retention honours holds the port already knows. Impact if deferred: a reported snap can expire at day 91; follow-up with the report-on-snap revision.

## Out of Scope

- `apps/` and `scripts/spikes/` — Reason: STAGE-INPUT bound.
- The moment job, the Scheduler, moment-window enforcement and `POST /sessions/{id}/snaps` pairing — Reason: wp4-moment-job owns the moment grants (research A3, D-1).
- The ARCHITECTURE `media_assets` pair table — Reason: research A2, Alternative A.
- A blurred back rendition — Reason: not settled by spec or design (research A4, D-2).
- Chat snaps and avatars — Reason: wp4b follow-up; `kind` widens by expand later.
- A tick re-wake of stuck `uploaded`/`processing` rows — Reason: the next queue wake-up reclaims them; named follow-up.
- The blob `ExportSink` and image bytes in the export — Reason: D-7, named follow-up.
- Any deploy, `az`, `gh`, `eas` call, git remote, commit or push — Reason: STAGE-INPUT bounds, A10; David's first hosted check is manual.
- Any change to SKU, replicas, retention, sizes or `apiMinReplicas` — Reason: task cost bound.
- Azurite end-to-end with a delegation SAS — Reason: Azurite support unconfirmed (research §Potential Next Research).
