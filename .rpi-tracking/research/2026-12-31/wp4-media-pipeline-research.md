<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-media-pipeline | agent: research:wp4-media-pipeline -->
# Research: wp4-media-pipeline (BlobStore port, user-delegation SAS, snaps table, media job)

**Commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5
**Branch:** run/wp4-media-pipeline
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-media-pipeline)
**Date:** 2026-12-31

CoTraining BUILD wave W14a, slice `wp4-media-pipeline` (WP4, E4-1 to E4-3, AC-4.1 to AC-4.4). cotraining-D12 (`delivery/cotraining/decisions/2026-12-31-2.md` in the platform repo) lifts D6's build lock for WP4 I/O: it is built for real and runs on the hosted dev environment with David and synthetic testers only; real users wait for C1 to C4. This research settles what exists, what the slice adds, and where the spec leaves a gap, so the plan can start without re-investigating. Research only: no code was written. `file:line` citations are at the commit above; the checkout's `CLAUDE.md` (87 lines) supplied the commands, the platform's `delivery/cotraining/*` files (read at their current state) the spec. No `az`, `gh`, `eas` or network call was made, so no external SDK fact below is verified online (see External).

## Scope and Success Criteria

- Scope in: the `BlobStore` port and its Azure Blob adapter (user-delegation SAS, upload and read, stat, download, put, delete, delete by prefix); migration 0016 (`snaps` table, role grants, `HEAD_REVISION` 0016); the upload-intent, upload-complete and signed-read routes behind `current_user` and the membership checks; the media job (Pillow re-encode, EXIF stripped, size and pixel cap, processed renditions written, raw upload deleted, retry then visible `failed`); the media job's wiring in Bicep and `infra/verify.mjs`; export, erasure and retention handling for `snaps`; fakes; the slice's DECISIONS section; `services/api/AGENTS.md`, `infra/AGENTS.md`, `docs/DEPLOY.md` and the Dockerfile comment.
- Scope out: `apps/`, `scripts/spikes/`, the moment job and the Scheduler (wp4-moment-job), the realtime channel, push, `POST /sessions/{id}/snaps` pairing of front and back to a moment (needs the moment job's grants, see Open Decisions 1), chat snaps (wp4b), the capture library, any deploy, `az`, `gh`, `eas` call or remote.
- Assumptions (nobody could be asked):
  - A1. Real users stay locked (D12); everything is synthetic; hosted behaviour (real SAS, RBAC) cannot be proven offline and is a VERIFY item for David's first hosted run.
  - A2. The task's "snaps table" is one row per stored image (one blob path per snap), not the ARCHITECTURE pair row (`snaps` with `front_asset_id` and `back_asset_id`, ARCHITECTURE.md:233-243) plus `media_assets` (ARCHITECTURE.md:244-254): this slice has no moment to pair on (A3), and one table is the smaller expand. The pair row is a later, additive table or view by the moment job's slice.
  - A3. `ct_api` cannot read `snap_moments` (INSERT only, 0015 and `grants.py:591-593`), and no moment is ever `triggered` yet (the moment job is a later slice, its table UPDATE grants a named follow-up, DECISIONS "W12a decisions (slice wp4-session-start-draw)" item 11). So the upload-intent cannot enforce "own triggered moment inside its window" (PATTERNS.md:67) in this slice.
  - A4. Blur-by-default for the back image is NOT settled by spec or design: UX-SPEC.md:193 draws it as a proposal ("Both images are stored as taken"), UX-SPEC.md:251 says a story that builds it before C1 closes and David decides is a defect, and D12 does not decide it. It stays a VERIFY item and the slice stores no blurred rendition.
- Success criteria for this research:
  - the planner can begin without re-investigating the existing storage, role, queue and job wiring in `infra/main.bicep`;
  - the selected approach is supported by cited evidence and every gap (moment binding, queue wake-up, new dependencies, DB access for the media job) is a recorded decision.

### Start Gates

- Already shipped: NO - ran `node scripts/already-shipped.mjs --slug wp4-media-pipeline --term BlobStore --term snaps --term media-pipeline --repo C:/dev/af-wt/wp4-media-pipeline` from the platform checkout: exit 1, 1632 hits, all dispositioned. Term `BlobStore`: pickaxe 739d8fd (wp0-skeleton) is the port name in the skeleton's docs, unrelated to an implementation (`services/api/cotraining/adapters/blobs.py:1-18` still holds only `NoBlobsYet`; no `BlobStore` symbol exists under `cotraining/`, `grep` of ports.py finds `BlobEraser` and `AssetRetention` only). Term `snaps`: 1,600+ hits are the common word in history, tracking files and this worktree. Related, not the same change: 0015 `snap_moments` (dad4878, wp4-session-start-draw), 00bd51f (export of chat messages, names `snap_moments` coverage), cdb1de0 and b02773d (mobile chat and the static verify screen). Term `media-pipeline`: no commit, branch or worktree other than this one. No `snaps` table, no upload route and no `azure` import exists (`grep -rn "snaps\|media_assets"` over `cotraining/` finds only comments and metric reasons).
- Task kind: new - STAGE-INPUT `taskKind: new`; nothing like the media pipeline exists, the existing pieces are ports left open for it.
- Premise: N/A - new work; the facts the task builds on (that WP4's BlobEraser, ExportSink blob sink and AssetRetention are open ports; that storage, containers, lifecycle and a media job are already in Bicep) were still checked and are cited under Evidence.

## Research Questions

- Q1. What of the media pipeline already exists in code and Bicep, so the slice adds only what is missing?
- Q2. Which roles can the API and the media job use for the user-delegation SAS, and does the deploy identity's role condition allow it?
- Q3. How does the media job get work, and how does it reach the database?
- Q4. What does the upload-intent validate, given A3?
- Q5. What are the `snaps` table's columns, grants and states, and what do erasure, export and retention need for it?
- Q6. How are the processed renditions made so AC-4.2 (no EXIF) holds, and what limits apply?
- Q7. Which new dependencies are needed, and where may `azure.*` be imported?
- Q8. What does the bystander control (T1) require of this slice?

## Selected Approach

**One `snaps` row per stored image; a sync `AzureBlobStore` behind a `BlobStore` port (called off the event loop); intent, complete and read routes keyed on the live session, not a triggered moment; a queue-woken media job that claims rows from Postgres as `ct_jobs`.**

**Rationale:** The platform already provisions everything but the code and one secret wiring: Standard_LRS storage with shared-key access off, private `uploads` and `proofs` containers, 1-day and 90-day lifecycle rules, the `media-jobs` queue and a queue-triggered `caj-cotraining-media` job, and `id-cotraining` with Storage Blob Data Contributor (`infra/main.bicep:161-264, 367-374, 818-872`). That role already carries the user-delegation-key action, so no new role is needed, which matters because the deploy identity may assign only three roles (`docs/DEPLOY.md:14`). The existing conventions (a port in `cotraining/app/ports.py`, an adapter under `cotraining.adapters`, an off-loop call for blocking I/O, a grant matrix declared beside a migration with a literal-only frozen revision, a `PERSONAL_DATA_MAP` and `EXPORTED/NOT_EXPORTED` entry per table) fit the slice without a new pattern.

**Pattern reference:** port + adapter + fake: `cotraining/app/ports.py:1348-1370` (`BlobEraser`, `ExportSink`, `AssetRetention` all name this slice as their follow-up); sibling grants and revision shape: `services/api/alembic/versions/0015_snap_moments.py:1-170` and `cotraining/adapters/db/grants.py:576-610`; route and membership pattern: `cotraining/http/deps.py:86-118`; off-loop blocking call: `services/api/AGENTS.md:101`.

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/app/ports.py`: `BlobStore` (and result types `SignedUrl`, `BlobInfo`), a `MediaWakeup` port for the queue message, a `SnapStore` port on the unit of work.
- `services/api/cotraining/adapters/azure/` (new, the only place `azure.*` is imported, ARCHITECTURE.md:81): `AzureBlobStore` (user-delegation SAS for create-only upload and read-only get; stat; download; put; delete; `delete_prefix`), `AzureQueueWakeup`, config reading `CT_STORAGE_ACCOUNT`; `adapters/blobs.py` keeps `NoBlobsYet` for when no account is configured.
- `services/api/alembic/versions/0016_snaps.py` (`down_revision = "0015"`), `adapters/db/grants.py`, `adapters/db/snaps.py` (`SqlSnapStore`), `adapters/db/uow.py`, `tests/db/support.py` `HEAD_REVISION = "0016"`.
- `services/api/cotraining/domain/snaps.py` (pure: content-type and size rules, the status machine), `app/snaps/` (`SnapService`: intent, complete, read url; `MediaProcessor` over the `BlobStore` and Pillow), `http/snaps.py`, `http/deps.py` (`require_snap_member`), `jobs/media.py`, `composition.py`, `settings.py` (new numbers), `openapi` contract regeneration in `packages/contracts/`.
- Export and erasure: `adapters/db/export.py` (`EXPORTED`), `app/erasure/model.py` (`PERSONAL_DATA_MAP`), `adapters/db/erasure.py`, a real `BlobEraser`, a `SqlAssetRetention` wired into the retention tick.
- `infra/main.bicep` (media job gets `database-url-jobs` and `COTRAINING_DATABASE_URL`), `infra/verify.mjs` and its self-test, `infra/AGENTS.md`, `docs/DEPLOY.md`, `services/worker/Dockerfile` (comment), `services/api/pyproject.toml` and `uv.lock`, `docs/DECISIONS.md`, `services/api/AGENTS.md`.
- Tests: fakes (`FakeBlobStore`, `RecordingMediaWakeup`) in `tests/fakes.py`; unit tests for the SAS shape (see Evidence), the processor with Pillow fixtures built at test time (no committed image of a person), HTTP route enumeration (`test_openapi_auth.py`, membership), and database twins.

## Evidence

### Codebase

- `services/api/cotraining/adapters/blobs.py:1-18` - only `NoBlobsYet` exists (`erase_user_blobs` returns 0); its docstring names the Azure adapter as "the named WP4 follow-up".
- `services/api/cotraining/app/ports.py:1348-1370` - `BlobEraser`, `ExportSink` ("the blob adapter is the WP4 follow-up") and `AssetRetention` ("no `media_assets` table exists before WP4") are the open ports this slice answers; no `BlobStore` port exists (ARCHITECTURE.md:79 lists it among the ports to add).
- `services/api/cotraining/composition.py:185` - production wires `blobs=NoBlobsYet()`; `composition.py:150-215` shows `build_container` and how a missing configuration answers 503 on the route that needs it (the export dir, `AGENTS.md:74`).
- `services/api/cotraining/jobs/media.py:1-18` - the media job is the idle heartbeat (`run_job("media", DEFAULTS)`); `jobs/heartbeat.py` is the loop shell; the other jobs' builders (`build_retention_tick`, `build_notify_tick`) read `COTRAINING_DATABASE_URL` as `ct_jobs` (`AGENTS.md:24`).
- `services/api/alembic/versions/0015_snap_moments.py:1-170` - the sibling revision: frozen literal SQL, grants as literals, the non-superuser `GRANT CREATE ... TO ct_owner` dance around `ALTER TABLE ... OWNER TO ct_owner`, `REVOKE ALL ... FROM PUBLIC`, reversible downgrade with a written recovery path. `down_revision = "0014"`; `tests/db/support.py:46` `HEAD_REVISION = "0015"`.
- `services/api/cotraining/adapters/db/grants.py:576-610` - the declared head matrix; `snap_moments`: `ct_api` INSERT only, `ct_jobs` SELECT, `ct_readonly` all but `fire_at`. `tests/db/test_grants.py` compares it with the database; a table without an entry fails.
- `services/api/cotraining/app/erasure/model.py:143-146` - `PERSONAL_DATA_MAP` entries (`_P` pseudonym kept, `_C` cleared, `_N` not personal) for `timeline_items` and `snap_moments`; `AGENTS.md:114` states that a new table with a user reference or a free-text column needs a map entry, its handling in `adapters/db/erasure.py` and a `ct_erasure` grant, and an `EXPORTED`/`NOT_EXPORTED` entry, or `tests/db/test_erasure_coverage.py` and `tests/test_export_coverage.py` fail.
- `services/api/cotraining/adapters/db/export.py:149-172` - `EXPORTED` maps a table to a group (`"timeline_items": ("chat", "timeline_items")`), `NOT_EXPORTED` gives a reason (the `snap_moments` entry is the pattern for "named follow-up (VERIFY David)").
- `services/api/cotraining/app/export/builder.py:51` - the export's README text says "Snaps are not part of this export yet", to be changed with the group.
- `services/api/cotraining/http/deps.py:86-118` - `require_member` (pact), `require_session_member` (session), `require_timeline_member` (item): one 404 body for missing and non-member. `AGENTS.md:23` - a new route depends on `current_user` or joins the public list in `tests/test_openapi_auth.py`, and `tests/http/test_erasure_access.py` enumerates routes.
- `services/api/cotraining/settings.py:75, 83, 94, 106-115` - already present: `upload_max_mb` 50, `media_retention_days` 90, `snap_max_mb` 8, `snap_upload_grace_seconds` 60, `upload_sas_minutes` 5, `read_sas_minutes` 5, `snap_max_pixels` 4_000_000, `snap_display_px` 1600, `snap_thumb_px` 320, `uploads_lifecycle_days` 1. Not present: allowed content types, a media attempt limit, a claim lease, a per-session snap cap. `tools/scan.py` fails on a literal equal to a settings default outside `settings.py` (`AGENTS.md:96`).
- `services/api/pyproject.toml` - no `azure-*` and no `Pillow`; exact pins with `==` for runtime libraries, `uv.lock` committed; `[tool.mypy] strict = true`, ruff `S` rules on.
- `services/worker/Dockerfile:6` - comment "no Pillow yet (no W0 code uses it)" to update; `ENTRYPOINT python -m cotraining.entrypoints`, the media job is `args: ['media']` (`infra/main.bicep:855-857`).
- `infra/main.bicep:161-176` - storage account `Standard_LRS`, `allowSharedKeyAccess: false`, `allowBlobPublicAccess: false`, TLS 1.2; `:183-197` containers `uploads` and `proofs`, `publicAccess: None`; `:204-212` queues `moment-fires` and `media-jobs`; `:215-262` lifecycle `delete-uploads-after-1-day` (prefix `uploads/`) and `delete-proofs-after-90-days` (prefix `proofs/`) - so "lifecycle delete on uploads" already exists and needs no change.
- `infra/main.bicep:367-383` - `id-cotraining` holds Storage Blob Data Contributor (`ba92f5b4-...`) and Storage Queue Data Contributor on the account; `:403-420` `sharedEnv` already carries `AZURE_CLIENT_ID` and `CT_STORAGE_ACCOUNT` (and is passed to the api at `:472, :486` and the jobs at `:806, :862`).
- `infra/main.bicep:818-872` - `caj-cotraining-media`: Event trigger, `azure-queue` rule on `media-jobs` with `queueLength: '1'`, identity auth, 0.5 vCPU / 1 GiB, `replicaTimeout: 300`, max 3 executions, `secrets: vaultSecretRefs`, env `sharedEnv` only: no database URL. Its container is `minExecutions: 0` (scale to zero); `apiMinReplicas` stays 0.
- `infra/AGENTS.md:21` - "moment and media get none [database secret]; `verify.mjs` checks ... the required wiring": the media job's new `database-url-jobs` reference needs `verify.mjs` and its `--self-test` changed in the same slice, plus `infra/AGENTS.md:21`, `docs/DEPLOY.md:49` (which says media gets no database secret, "W7 wp0-hosted-jobs-db decision 1").
- `docs/DEPLOY.md:14` - the deploy identity may assign only Storage Blob Data Contributor, Storage Queue Data Contributor and Key Vault Secrets User: a new role (for example Storage Blob Delegator) would fail the first deploy, so none is added.
- `docs/DECISIONS.md:1074-1090` ("W12a decisions (slice wp4-session-start-draw)") - items 8 and 11: `fire_at` is unreadable by the API, and the moment job's `UPDATE` grants, the Scheduler and the consent acknowledgement are named follow-ups; the mobile Start sends no body yet.
- `delivery/cotraining/SPEC.md:155-158` (platform) - AC-4.1 (SAS expires in minutes, bytes never through the API, no account key in config), AC-4.2 (size cap and content type rejected; no EXIF location or device identifiers on the processed rendition), AC-4.3 (thumbnail and display rendition; a failed job retries and ends visible), AC-4.4 (read URLs expire in 5 minutes; non-member 404; no public URL, tested by fetching a blob URL without a signature). `SPEC.md:323-324`: routes `POST /media/upload-url`, `POST /media/{id}/complete`, `GET /media/{id}/url`, `POST /sessions/{id}/snaps`.
- `delivery/cotraining/design/PATTERNS.md:54, 67-69, 83` (platform) - failed state after 3 failures; upload URL succeeds only for the caller's own triggered moment, at most two assets per moment, server-derived blob name in `uploads`, create-only, expiring at `min(now + upload_sas_minutes, window_ends_at + snap_upload_grace_seconds)`; partners read only `proofs` renditions; client re-encodes without EXIF.
- `delivery/cotraining/design/ARCHITECTURE.md:79-86, 97, 99, 233-254, 280-284, 297-300` (platform) - the `BlobStore` port and `adapters.azure` as the only importer of `azure.*`; the media job (queue `media-jobs`, polling 10 s); `snaps` and `media_assets` shapes; roles (`ct_jobs` "tick, moment, media" shares one login); erasure removes blobs "at once (both containers)"; retention marks assets `expired` and the 90-day rule deletes the blob; `uploads` deleted after 1 day.
- `delivery/cotraining/design/TECH-SPEC.md:76-79, 100` (platform) - ADR-03: the media job processes chat snaps and backstops live snaps: claims assets conditionally (`pending_upload -> processing`), decodes with a pixel cap, re-encodes without metadata, writes renditions to `proofs`, deletes originals; the `BlobStore` port wraps Azure Blob.
- `delivery/cotraining/THREAT-MODEL.md:44, 77-78, 103` (platform) - T1 recommends blur-by-default for the back image, per-snap report and a time-boxed retract, "David decides"; `delivery/cotraining/design/UX-SPEC.md:193, 251, 258` - drawn as a proposal, built only after C1 and David's decision.

### External

- None verified today: no network or `az` call was permitted or made. Statements below are knowledge to be confirmed by the plan's first step (a read of the installed package's source or docs after `uv add`) and recorded in DECISIONS, not claims of this research: `BlobServiceClient.get_user_delegation_key(start, expiry)` with a `DefaultAzureCredential`/`ManagedIdentityCredential` (`azure-identity`), then `generate_blob_sas(..., user_delegation_key=key, permission=BlobSasPermissions(create=True | read=True), expiry=...)` for a SAS; a user-delegation SAS needs the `Microsoft.Storage/storageAccounts/blobServices/generateUserDelegationKey/action`, which Storage Blob Data Contributor includes; a SAS cannot cap the uploaded size; Azurite may not support user-delegation keys. Pillow's `Image.open` is lazy, so `Image.size` can be checked before `load()` for the pixel cap, and a fresh image built from pixel data drops all EXIF, ICC and `info`. Exact versions of `azure-storage-blob`, `azure-storage-queue`, `azure-identity` and `Pillow` are to be taken from `uv add` and pinned `==` (not known today).

### Conventions Observed

- Pure domain, injected clock and randomness, numbers only in `settings.py` - `AGENTS.md:21, 96`; `tools/scan.py`.
- Frozen revisions with literal SQL and role names, grants declared in `grants.py` in the same slice - `0015_snap_moments.py:46-49`, `AGENTS.md:99`.
- One `run_command` and exactly one `domain_events` row per state change, payloads ids and codes only - `AGENTS.md:30`; each write command adds a fake test and a database twin (`AGENTS.md:102`). The new intent and complete commands are state changes: they write events (`snap_upload_issued`, `snap_uploaded`) via `run_command`; the media job's processing bookkeeping (`processing`, `ready`, `failed`, `attempts`) is not domain state and writes no event, as the outbox drain's bookkeeping (`AGENTS.md:30`) - to be recorded as a decision, since `ready` and `failed` are visible states.
- Blocking port calls run off the event loop with `asyncio.to_thread` and a test proves another thread - `AGENTS.md:101`.
- Module-level privacy rules: no logged URL, no logged blob name beyond ids; SAS URLs never logged (THREAT-MODEL T5/T6, platform `THREAT-MODEL.md:135`).
- A missing configuration answers 503, never a crash at import (`composition.py`, `AGENTS.md:26, 74`).
- Fakes for ports live in `tests/fakes.py` (`RecordingBlobEraser` at `:1838`, `FakeAssetRetention` at `:1899`).
- Worktree LF/CRLF: tests that parse source text fold `\r\n` (`CLAUDE.md:83`).

## Alternatives Evaluated

### Alternative A: `snaps` plus `media_assets` pair, per ARCHITECTURE

- Summary: two tables as drawn (ARCHITECTURE.md:233-254), a `snaps` row per moment with front and back asset ids.
- Pros: matches the accepted architecture; the live-snap accept rule (`once per moment`) is a unique key.
- Cons: needs the moment the API cannot read (A3); two new tables to grant, erase and export; chat snaps and avatars (other `kind`s) have no moment.
- Rejected because: the task names a single `snaps` table "one blob path per snap", the moment job's slice owns the moment-side grants, and a nullable `moment_id` plus `side` lets that slice add the pairing without contracting this table (expand-contract, `AGENTS.md:99`).

### Alternative B: queue wake-up vs scheduled media job (the media job's trigger)

- Summary: leave the `caj-cotraining-media` Event trigger (queue `media-jobs`, KEDA `queueLength: 1`) and have the API enqueue one wake-up message per `complete`, or switch the job to a `Schedule` cron.
- Pros (queue): already provisioned and measured in spike S-2 (`scripts/spikes/s2/samples/executions-media.json`); zero idle executions; Queue Data Contributor already assigned. Pros (cron): no queue code or dependency; no lost wake-up.
- Cons (queue): the job must dequeue and delete the message or KEDA starts executions again, so `azure-storage-queue` is needed in the job anyway; a send after the DB commit can fail, so the DB must stay the source of truth and a wake-up is not the work item. Cons (cron): a changed `triggerType` replaces the job (to confirm with a what-if), an execution every minute whether or not work exists (spend, Container Apps free grant), a 60 s floor.
- Selected: the queue wake-up, with the job claiming everything claimable in Postgres each execution (a message only wakes it), and a message that fails to send leaves the row `uploaded` for the next wake-up or a later tick re-wake (named follow-up). Cron is the fallback if David refuses the second Azure dependency (Open Decision 3).

### Alternative C: bytes through the API (multipart upload)

- Summary: the API receives the image and writes it.
- Pros: no SAS, enforces size and type before storage.
- Cons: contradicts AC-4.1 ("media bytes never pass through the API process") and ARCHITECTURE.md:56.
- Rejected because: AC-4.1 and brief rule 5.

### Alternative D: async SDK (`azure.storage.blob.aio`, `azure.identity.aio`)

- Summary: use the async clients directly in the event loop.
- Pros: no thread hop.
- Cons: adds `aiohttp` as a transitive dependency; the repo's own convention is sync SDK calls in `asyncio.to_thread` (`AGENTS.md:101`).
- Rejected because: fewer dependencies and one tested convention.

### Alternative E: a blurred back-image rendition now

- Summary: the media job also writes a blurred back rendition (T1 control).
- Pros: acts on THREAT-MODEL T1 and the platform's design instruction.
- Cons: UX-SPEC.md:193, 251 and 258 say the blur is a proposal that waits for C1 and David's decision; a server blur fixes the decision into storage and the partner's flow.
- Rejected because: spec and design do not settle it. Recorded as VERIFY (David): the renditions are stored as taken; blur is a later, additive rendition or a client-side display rule.

## Open Decisions for the User

1. **Moment binding and the upload window** - the API cannot read `snap_moments`, and nothing triggers a moment yet (A3). Options: (a) the slice validates the intent against the caller's own `live` session (owner, `check_in_mode = 'camera'`, session live, per-side cap `snaps_per_session_max`, expiry `min(now + upload_sas_minutes, ...)`), stores `moment_id` nullable and unused, and `wp4-moment-job` adds the grant and the window rule; (b) add `ct_api` `SELECT (id, planned_session_id, status, triggered_at, window_ends_at)` on `snap_moments` now (never `fire_at`) and enforce AC-4.7 windows here, which changes 0015's secrecy grant and needs a moment status that nothing sets. Recommendation: (a). It keeps `fire_at` and the grant matrix of 0015 untouched; the plan records it as a VERIFY against AC-4.7/PATTERNS.md:67.
2. **Back-image blur (T1, Q3)** - settled by neither spec nor design (A4). Recommendation: store as taken, no blur rendition in this slice, VERIFY item for David and counsel (C1). The partner-read route returns the `back` rendition with a `side` field so the client can blur on display if David decides.
3. **Wake-up mechanism and a second Azure dependency** - queue wake-up needs `azure-storage-queue` (Alternative B). Options: queue wake-up (recommended) or cron schedule (no queue code, job replaced, one execution a minute). The task lists only `azure-storage-blob`, `azure-identity` and Pillow as allowed new dependencies, so adding `azure-storage-queue` is a deviation David may veto.
4. **Direct upload size** - a SAS cannot cap the bytes: an authorised caller can PUT a large blob within the 5-minute window before `complete` rejects and deletes it; the 1-day lifecycle bounds the cost. Recommendation: accept, document, and have the media job and `complete` reject over `snap_max_mb`. A hard cap would need a different mechanism (a block-blob staged commit or a Front Door rule) and is a spend and architecture question.
5. **Media job's database access** - ARCHITECTURE.md:282 gives tick, moment and media the one `ct_jobs` login; today the media job has no database secret (`docs/DEPLOY.md:49`). Recommendation: give it `database-url-jobs` (as `ct_jobs`) with `verify.mjs` updated; the alternative, a separate role, adds a role, a password and a Key Vault secret David must create.
6. **Content types** - recommendation: `image/jpeg` only (the client downscales and re-encodes to JPEG, PATTERNS.md:83); HEIC and PNG are refused, 415-style as a 409/422 code to be decided by the plan.
7. **Export of snaps** - `EXPORTED` now as metadata (id, session, side, status, instants; never a path) with the bytes a named follow-up, or `NOT_EXPORTED` with a reason. Recommendation: metadata now, bytes follow-up (AC-9.2 asks for the user's own snaps; the export's blob sink is also open).
8. **Legal hold on snaps** - `legal_holds.subject_kind` accepts only `report_target` (`0009_reports_blocks.py:104`), and `SqlLegalHold` knows no `snap` subject, so the retention port cannot be held on a snap in this slice; widening is the later report-on-snap revision (`AGENTS.md:110`). Recommendation: retention asks `held_subjects('snap', ids)`, gets none, and a test pins that `tests/test_legal_hold_seam.py` still passes; if that seam test refuses a new kind the plan adjusts it with David's read.
9. **Hosted verification** - real SAS, RBAC and lifecycle behaviour can only be proven on the hosted dev environment, which an agent may not call (D12, no `az`). Recommendation: add a short "first hosted media check" to `docs/DEPLOY.md` for David's first run.

## Potential Next Research

- `wp4-moment-job` window binding - Reason: this slice leaves `moment_id` unused and the AC-4.7 window unenforced. Reference: DECISIONS W12a item 11; PATTERNS.md:67.
- Chat snaps and avatars (`kind` widening, `POST /pacts/{id}/chat/snaps`) - Reason: the table is built so `kind` can widen by expand. Reference: ARCHITECTURE.md:163.
- A tick re-wake of stuck `uploaded` or `processing` rows - Reason: a lost queue message. Reference: Alternative B.
- Azurite and user-delegation SAS for a local end-to-end - Reason: whether the compose environment can run the real adapter. Reference: `infra/compose.yaml`, `infra/AGENTS.md:11`.
- Per-snap report target and legal-hold kind widening after the gate - Reason: Open Decision 8. Reference: `AGENTS.md:110`.
