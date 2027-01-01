<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r3 | agent: research:wp4-media-pipeline-r3 -->
# Research: wp4-media-pipeline round 3 (integration onto main bf2f5fb)

**Commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (the worktree HEAD; round 2's work is staged on top, with conflict markers in 12 files)
**Branch:** run/wp4-media-pipeline-r3
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-media-pipeline-r3)
**Date:** 2027-01-01

Round 3 of the media pipeline (WP4, E4-1 to E4-3, AC-4.1 to AC-4.4; cotraining-D12). Main gained wp4-moment-job (b70cd39), the push switch (922a230) and wp4-live-channel (2dd20be) since round 2's base 9d8cb16. Round 2's union review (Needs Rework, RT1 to RT5) is this round's work list. Repo rules: `CLAUDE.md` exists in the worktree; verification is `node scripts/check.mjs` (the task names it). Read-only investigation: no code was changed. Citations are paths in the worktree at the staged state (line numbers of the staged files, which hold both sides of each conflict).

## Scope and Success Criteria

- Scope in: resolve the 12 conflicted files and the two keep-both docs; the owner and design of `adapters/azure` (RT1); a snaps-backed `CaptureProbe` and a decision on `WarmProcessor` (RT2); the settings count and its comment (RT3); one definition of the two env names (RT4); the false Bicep comment (RT5); the two collision checks (live channel, moment job outbox); one line in the slice's DECISIONS section.
- Scope out: `apps/`, `scripts/spikes/`; any dependency beyond round 2's; a new migration (0016 stays on 0015); a new Settings key (the count must be 136); any SKU, replica, retention or size change; `apiMinReplicas`; `pushSender`; binding `snaps.moment_id`; the in-socket ack (`moment.ack`).
- Assumptions (nobody could be asked):
  - A "capture" for the moment job's probe is a pair: one `front` and one `back` snap of the moment's session (the name `dual-capture`, ARCHITECTURE's "pair row", DECISIONS W14a item 1).
  - The round keeps main's `AzureQueueWake` public surface and tests as they are; round 2's `AzureQueueWakeup` keeps its surface and tests as they are.
  - `node scripts/check.mjs` is the gate; its tests/db retry rule applies (XX000 on ct_owner, deadlock, jest timeout: rerun up to 12 times, note each).
- Success criteria for this research:
  - The planner can resolve all 12 files and write the three code changes (probe, warm adapter, queue module merge) without re-investigating.
  - Each design choice is recorded with the evidence it rests on and the fallback if the implementer finds it unsafe.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-media-pipeline-r3 --term snaps --term AzureQueueWakeup --term media-jobs --repo <worktree>` exited 1 with 1169 hits. Dispositioned: the `AzureQueueWakeup` and `media-jobs` hits are the slice's own earlier rounds, the wp0-infra-bicep and S-2 plans (which create the `media-jobs` queue) and main's moment-job union review (which names this slice): related, not the same change. `snaps` is a common word and its hits are this slice's own earlier rounds (r1, r2 in `.rpi-tracking`), its DECISIONS W14a section and the unmerged worktrees w15-wp4-media-pipeline-r3-union (detached, a union worktree of the earlier wave) and w16b-union. No commit on main holds the snaps table, migration 0016 or a snaps-backed probe (`git log main -- services/api/alembic/versions/0016_snaps.py` is empty; main's `composition.py` wires `NoCaptureYet`). The only other open branch touching WP4, `run/wp4-dual-capture-module`, is at main's tip with no commits of its own.
- Task kind: change - STAGE-INPUT `taskKind` is `change`: round 3 integrates an existing slice with main and closes its review findings.
- Premise: CONFIRMED - each claim the task rests on, against the staged tree:
  - Main's moment job has its own stdlib queue adapter: `services/api/cotraining/adapters/azure/queue.py:1-22` (ours: docstring "AzureQueueWake ... over the standard library through an injected transport"), class `AzureQueueWake` at `queue.py:93` of the ours side, queue `moment-fires` (`settings.py:118`, `infra/main.bicep:142`).
  - The slice's adapter is a different design in the same file: `AzureQueueWakeup`, stdlib REST with an `azure.core` credential, queue `media-jobs` (`queue.py` theirs side, `QUEUE = "media-jobs"`, `API_VERSION = "2023-11-03"`), and `pyproject.toml:16-17` adds `azure-storage-blob==12.31.1` and `azure-identity==1.27.1`.
  - The moment job wires placeholders: `cotraining/composition.py:598-599` (`probe=NoCaptureYet()`, `warm=NoWarmProcessing()`); `cotraining/app/moment/service.py:128-140` (their docstrings say "until `wp4-media-pipeline`"); DECISIONS W15b items 7 and 8 (`docs/DECISIONS.md:1206-1207`).
  - The `snaps.moment_id` column is never written: `alembic/versions/0016_snaps.py:19` ("NULL until the moment job's slice binds a snap"), `0016_snaps.py:60`, the `ct_jobs` UPDATE grant at `0016_snaps.py:102-103` omits `moment_id`, and `cotraining/app/snaps/commands.py:9-10` binds the intent to the live session.
  - The settings count conflict: `tests/test_settings.py:199-207` (ours 126, theirs 119; the conflict markers hold both groups).
  - Bicep comment: main's moment job uses `tickSecretRefs` and `tickEnv` (`infra/main.bicep` ours side at the moment job's `secrets:`/`env:`, verified by `infra/verify.mjs` ours at `tickJobProblems`), the slice's media job has `mediaSecretRefs`/`mediaEnv` (`main.bicep:546,553,951,963`).

## Research Questions

1. RT1: which design does `adapters/azure` follow, and how do both queue classes live in it?
2. RT2: can a snaps-backed `CaptureProbe` be built safely from what `ct_jobs` can read, given that `snaps.moment_id` is never set? Can a `WarmProcessor` be wired safely?
3. RT3: what is the resolution of each of the 12 files, and what is the settings count?
4. RT4, RT5: where are the duplicated env constants, and which Bicep comments are false after the merge?
5. Do the live channel's `pg_notify` and the moment job's outbox use collide with the media job?

## Selected Approach

**Keep both sides whole. One package docstring: stdlib for every queue, the Azure SDK only where signing needs it. A time-windowed SQL `CaptureProbe` over `snaps`, and a guarded single-flight `WarmProcessor` over `MediaProcessor`, each wired only with its prerequisites. Everything else is a keep-both merge.**

**Rationale:**

1. RT1. The two adapters differ on purpose. The doorbell is async, runs in the tick and the moment job, and its tests pin the wire (injected transport, identity endpoint, header: `tests/azure/test_queue_wake.py`). The media wake-up is blocking, called under `asyncio.to_thread`, and its tests inject an opener and a credential. Rewriting either class to share a token path changes a tested wire on the side that is not ours and has an unverified hosted item (S-2 VERIFY of the bearer token, DECISIONS W15b item 12). So "one token path where feasible" is feasible at the constant level (one storage resource/scope value, one place for the env names and the account-name check, one x-ms-version policy) and not at the class level. Decide in DECISIONS: the package is stdlib over REST for queues, SDK only for blobs (user-delegation SAS needs it); two token paths stay, each named, and unifying them is a follow-up after S-2 verifies the doorbell.
2. RT2. The probe cannot key on `snaps.moment_id` (nothing sets it; `ct_jobs` has no UPDATE on it) and cannot read the trigger time (`ct_jobs` reads only `notification_outbox.dedupe_key`: `alembic/versions/0005_planning.py:137`; `snap_moments.triggered_at` stays NULL because `ct_jobs` cannot update `snap_moments`, DECISIONS W15b item 4). It can read `snap_moments` whole (`alembic/versions/0015_snap_moments.py:94`) and `snaps` whole (`0016_snaps.py:98`). A trigger is never earlier than `fire_at`, and the capture prompt starts at the trigger, so a pair whose `uploaded_at` lies in `[fire_at, fire_at + span)` is this moment's capture, where `span` = `moment_late_catchup_seconds` + `foreground_ack_seconds` + `snap_window_seconds` + `snap_upload_grace_seconds` = 90 + 5 + 120 + 60 = 275 s, which is below `snap_min_gap_minutes` (5 min = 300 s, `settings.py:91`), so two moments of one session never share a snap. No migration, no setting and no event is needed.
3. RT2 warm. `MediaProcessor.run_once` claims any `uploaded` snap with `FOR UPDATE SKIP LOCKED` (`cotraining/app/snaps/processor.py:88-105`), so running it from the moment job never double-processes against the media job, and it is async with its blocking work in `asyncio.to_thread` (`processor.py:122,130`), so it does not stall the moment's 1 s wait step. The moment job already carries the env it needs (`tickEnv` = `sharedEnv` + the `ct_jobs` URL: `CT_STORAGE_ACCOUNT`, `AZURE_CLIENT_ID`) and the same image (one image, four entrypoints: `services/worker/Dockerfile`). The one hazard is that `MomentService._keep_warm` (`cotraining/app/moment/service.py:239-246`) calls `warm.process` without a guard: an exception would end that moment's task. The adapter therefore swallows and logs by class name, and one asyncio lock makes concurrent moments share one run.

**Pattern reference:**

- `cotraining/adapters/db/moment_jobs.py:37-52` (a `ct_jobs` read with `text()` and `bindparam`, `SecretInstant` at the read site) for the probe's SQL shape.
- `cotraining/composition.py:510-527` (`build_media_job`: storage, engine, processor) and `composition.py:571-604` (`build_moment_pass` with an injected `environ`) for the wiring.
- `cotraining/app/live/signals.py:35,64` (closed `MAPPED_TYPES`) for the collision answer.

**Implementation impact (preview, not a plan):**

- Conflict files, each keeping both sides whole (table under Evidence): `infra/AGENTS.md`, `infra/main.bicep`, `infra/verify.mjs`, `services/api/AGENTS.md`, `adapters/azure/__init__.py`, `adapters/azure/queue.py`, `adapters/db/uow.py`, `composition.py`, `tests/fakes.py`, `tests/http/conftest.py`, `tests/test_composition.py`, `tests/test_settings.py`; and a check of `docs/DECISIONS.md` and `docs/DEPLOY.md` (order and wording).
- New code: `SqlCaptureProbe` in `adapters/db/snaps.py` (or a new `adapters/db/captures.py` if the file is crowded); a `WarmMedia` adapter (in `cotraining/app/snaps/`, beside the processor); composition wiring in `build_moment_pass`; `NoCaptureYet` and `NoWarmProcessing` stay as the no-database and no-storage fallbacks and as test doubles, with their docstrings amended.
- Tests: a tests/db case for the probe (pair inside the span, one side only, outside the span, another session, other status, next moment's snap not shared); a unit test for `WarmMedia` (runs the processor, swallows a raise, one run at a time); `tests/test_composition.py` cases for both wirings with and without storage; `test_settings.py` count 136.
- One DECISIONS line "22. Integration round 3 ..." in the slice's W14a section, plus a short amendment under W15b item 7 and 8 (pointer only) and the RT1 decision.

## Evidence

### Codebase

- `services/api/cotraining/adapters/azure/__init__.py:1-11` - add/add: ours "over the standard library (W15b; no Azure SDK, `pyproject.toml`)"; theirs "the only package under `cotraining` that imports `azure.*`" with a list of blobs, queue and config. Both sentences are false together: the package now holds SDK imports (`blobs.py`, `config.py`) and stdlib-only queue code.
- `services/api/cotraining/adapters/azure/queue.py` - add/add. Ours: `AzureQueueWake` (async; constants `STORAGE_RESOURCE`, `IDENTITY_API_VERSION`, `QUEUE_API_VERSION = "2021-08-06"`, `MESSAGE_TEXT`, `MESSAGE_BODY`, `LOOPBACK_HOSTS`; `QueueTransport`, `QueueWakeError`, `allowed_url`, `UrllibQueueTransport`; imports `Opener`, `TransportResponse` from `cotraining.adapters.push.transport`). Theirs: `AzureQueueWakeup` (blocking; `QUEUE`, `API_VERSION = "2023-11-03"`, `RECEIVE_MAX`, `_WAKE_BODY`, `NotHttps`, `_open`, and `type Opener = Callable[[Request, float], bytes]`, which collides with the imported `Opener` name). Imports in theirs that main's lacks: `azure.core.credentials.TokenCredential`, `config.STORAGE_SCOPE`, `config.queue_url`, `DEFAULTS`. Tests import from this module: `tests/azure/test_queue_wake.py:16-23` (main), `tests/test_azure_queue.py:16` (`API_VERSION, QUEUE, AzureQueueWakeup, NotHttps, _open`).
- `services/api/cotraining/adapters/azure/config.py:14-23` - imports `azure.core`, `azure.identity` at module top; defines `STORAGE_ACCOUNT_ENV`, `CLIENT_ID_ENV`, `STORAGE_SCOPE = "https://storage.azure.com/.default"`. `services/api/cotraining/composition.py:561-565` - main's own `STORAGE_ACCOUNT_ENV`, `CLIENT_ID_ENV`, `IDENTITY_ENDPOINT_ENV`, `IDENTITY_HEADER_ENV` and `WAKE_ENV` (RT4: same names, same values as `config.py`). `test_azure_blobs.py:298-305` enforces that only the azure package imports `azure.*`.
- `services/api/pyproject.toml:16-17` - the two SDK dependencies round 2 added; already in the lock (`uv.lock` staged). `services/worker/Dockerfile` - one image for api, tick, moment and media, so the moment job has the SDK and Pillow.
- `services/api/cotraining/composition.py:43-44` imports `AzureBlobEraser, AzureBlobStore, blob_service` and `AzureQueueWakeup` at module top; `composition.py:102` (ours) imports `AzureQueueWake` under `TYPE_CHECKING`; `composition.py:608-625` `_queue_wake` imports it lazily. Both survive a keep-both merge. The `Container` dataclass takes both `live` and `snaps` fields (`composition.py:137-170` conflict): both are optional and default `None`, so order is free; `Storage` and `storage()` follow the `snaps` field. The `build_container` call at `composition.py:340-360` takes `live=` and `snaps=` both.
- `services/api/cotraining/app/moment/service.py:128-140` - `NoCaptureYet`, `NoWarmProcessing`; `service.py:225` (`if await self._probe.captured(moment.moment_id)`); `service.py:239-246` (`_keep_warm` calls `self._warm.process` each wait step with no guard); `service.py:194,219-235` (the window runs from the trigger; the probe is asked after `window_ends_at + grace`).
- `services/api/cotraining/app/ports.py:910-920` - `CaptureProbe.captured(moment_id) -> bool`, `WarmProcessor.process(moment_id) -> None`; `ports.py:1546-1560` `MediaWakeup` (blocking).
- `services/api/alembic/versions/0015_snap_moments.py:65-83,94` - `snap_moments(id, planned_session_id, seq, fire_at, triggered_at, window_ends_at, delivery, status, missed_reason, created_at)`; `ct_jobs` has SELECT. `0016_snaps.py:58-75,98-103` - `snaps(... planned_session_id, moment_id NULL, side, status, uploaded_at ...)`; `ct_jobs` has SELECT on the whole table and UPDATE on processing/retention columns only, not `moment_id`. Neither table needs a migration for the probe.
- `services/api/cotraining/settings.py:89-92,106-118,131-139` - `snap_window_seconds` 120, `snaps_per_session_max` 3, `snap_min_gap_minutes` 5, `snap_trigger_tolerance_seconds` 15, `foreground_ack_seconds` 5, `snap_upload_grace_seconds` 60, `moment_late_catchup_seconds` 90, the media keys. No new key is needed; the probe's span is computed from these.
- `services/api/cotraining/app/snaps/processor.py:77-105` - `run_once` claims with `FOR UPDATE SKIP LOCKED` (`cotraining/adapters/db/snaps.py` `SqlMediaClaims`), counts the attempt, catches per-snap exceptions; blocking work under `asyncio.to_thread`.
- `services/api/tests/test_settings.py:199-207` - the conflict: ours `# + 5 push keys (W14c), + 1 email sender key (W14d), + 10 moment-job keys (W15b, W15f) / # + 7 live channel keys (W14e)` with `assert len(names) == 126`; theirs `+ 10 media pipeline keys (W14a)` with `== 119`. Merged: 126 + 10 = 136 (103 + 5 + 1 + 10 + 7 + 10, as the task states). The `EXPECTED` dict auto-merged (no marker outside the count).
- `services/api/cotraining/app/live/signals.py:35,64` - `LIVE_CHANNEL = "ct_live"`; `MAPPED_TYPES = {session statuses, pact endings, USER_BLOCKED, USER_ERASURE_REQUESTED}`; `signals_for` returns `()` for every other event type. `services/api/cotraining/domain/snaps.py:73-75` - the snap event types `snap_upload_issued`, `snap_uploaded`, `snap_rejected`: none is mapped, so no snap event publishes. `cotraining/app/events.py:14-15,66,146` - a handler's `notify` is refused; `cotraining/app/snaps/commands.py` never calls `notify`. `cotraining/app/snaps/processor.py:26` - processing "writes no domain event" and no outbox row. `git grep` for `notification_outbox` in `cotraining/app/snaps`, `cotraining/jobs/media.py` and `adapters/db/snaps.py` is empty.
- The moment job's outbox use (`snap_now:<moment_id>:<owner_id>` dedupe keys, `adapters/db/moment_jobs.py:37-42`) and the media job's tables (`snaps` only) are disjoint. `ct_jobs` is the login of the tick, the moment job and the media job; its SELECT and UPDATE grants on `snaps` and its DELETE on `notification_outbox` (`0010_erasure_export_retention.py:164`) touch different tables. The `UnitOfWork` protocol has both `snaps` (`ports.py:126`) and `notify` (`ports.py:134`); `events.py` has both properties (`events.py:120,146`); `adapters/db/uow.py` conflict is in the docstring only (lines 12-18), and both the `snaps` and `notify` members sit outside the markers.
- `infra/main.bicep:142-143` - `momentQueue = 'moment-fires'`, `mediaQueue = 'media-jobs'`; `:230-243` both queue resources; `:397,407` one `blobDataRole` and one `queueDataRole` for `id-cotraining` (no duplicate role assignment after the merge: the lower-confidence note of round 2's union review is cleared); `:881-885` the moment job's KEDA rule on `momentQueue`, `:937-941` the media job's on `mediaQueue`. `infra/main.bicep:453-457` (RT5, conflict 1) and `:501-505` (conflict 2): after the merge `vaultSecretRefs` (`:464`) is used by no job resource (grep: only its definition and comments), so both comments about who "keeps" it are false, and bicep's `no-unused-vars` linter may warn; `infra/verify.mjs:10-11,94-95` fails the build on any warning not in `ALLOWED_WARNINGS`, which is empty. The implementer must check that with `check.mjs`'s bicep step; if it warns, the variable goes (its verify self-tests name the string `vaultSecretRefs` as text in negative controls, not as a reference, `infra/verify.mjs:701,706,715,722,734`).
- `infra/verify.mjs` conflicts (5 hunks): doc header (`:37-47`: ours names the moment job on tick refs and the media job with no DB access; theirs names the media job's own lists and a STORAGE rule), `tickJobProblems` doc (`:332-342`) and body (`:362-`: ours requires `momentJob` on `tickSecretRefs`/`tickEnv` and says `mediaJob` has no DB access; theirs requires `mediaSecretNames`/`mediaEnv`/`mediaJob` on its own lists and says `momentJob` has none), the self-test template (`:526-`) and the self-test rows (`:703-`). These are not textual duplicates: after the merge the truth is moment = tick lists, media = own lists (DB URL, no push token). So this file needs a composed resolution: the moment branch from ours, the media branch from theirs, with the self-test template holding both jobs in the merged shape, and the rows of both sides whose expected counts still hold (the row "media job given the tick env" from ours has a different expected count against theirs's template; recompute, do not copy). This is the riskiest file; its self-test must be run.

### External

- None used. The Azure Queue REST `x-ms-version` and the managed-identity endpoint are already documented in main's `queue.py` (fetched 2026-12-31 by W15b) and are VERIFY items of the next hosted run (`docs/spikes/S-2.md`); this round does not change either.

### Conventions Observed

- Keep-both resolutions with a fresh seal review after: DECISIONS W14a item 21 (round 2) and W14e item 19 (round 3 of the live channel) record the shape of an integration round: no behaviour change except what a review finding asks, one DECISIONS line, and the settings count stated in the comment - `docs/DECISIONS.md:1247,1276`.
- A `ct_jobs` read is a `text()` with `bindparam` types and one short `engine.connect()` per call, never a unit of work: `cotraining/adapters/db/moment_jobs.py:55-90`.
- Adapters with a blocking SDK or socket run under `asyncio.to_thread`; composition builds clients lazily and opens nothing: `cotraining/composition.py:1-20,160-170`.
- Tests read the wired class with `isinstance` on the built graph and forbid sockets with `monkeypatch`: `tests/test_composition.py:313-330` (theirs side).
- Logs name a class, never a message or value: `cotraining/app/moment/service.py:236-238`, `cotraining/jobs/media.py`.

### The 12 files, and the resolution for each

| File | Conflict | Resolution |
|---|---|---|
| `infra/AGENTS.md` | 1 hunk | keep both; read both sides, reword any sentence that names only one job's lists |
| `infra/main.bicep` | 2 hunks (comments) | keep both sides' facts in one comment each (media: `mediaSecretRefs`/`mediaEnv`; moment and tick: `tickSecretRefs`/`tickEnv`); drop the `vaultSecretRefs` sentences (RT5); delete the variable if unused and warning |
| `infra/verify.mjs` | 5 hunks | composed, see above |
| `services/api/AGENTS.md` | 3 hunks | keep both adapter and module lines; the `adapters/azure` line states the RT1 design |
| `adapters/azure/__init__.py` | add/add docstring | one docstring (RT1) |
| `adapters/azure/queue.py` | add/add | one module, both classes whole; rename the slice's `type Opener` to `RequestOpener` (test imports `_open`, not `Opener`); constants stay under their own names; one module docstring naming both queues |
| `adapters/db/uow.py` | docstring | union sentence |
| `composition.py` | 2 hunks | `Container` keeps `live` and `snaps`, then `Storage`, `storage()`; `build_container` passes both; then RT2 wiring |
| `tests/fakes.py` | 3 hunks | the import list takes `Awaitable` (union); the `FakeUnitOfWork` constructor takes `live` and `snaps`; the body keeps `_live`, `notified` and `_saved_snaps`; check `commit`/`rollback` paths for both (a `notify` buffer and the snaps snapshot) |
| `tests/http/conftest.py` | 1 hunk | both `live=` and `snaps=` arguments |
| `tests/test_composition.py` | 1 big hunk | keep both test groups (moment builders; storage), then the RT2 tests |
| `tests/test_settings.py` | count | 136, one comment naming every group, lines under 100 characters |

### Sibling sites

Not applicable (task kind change).

## Alternatives Evaluated

### Alternative A: Rewrite both queue adapters onto one SDK credential

- Summary: make `AzureQueueWake` take a `TokenCredential` and use `DefaultAzureCredential`, dropping the hand-built identity-endpoint call, so the package has one token path.
- Pros: one token path; one x-ms-version; one error style.
- Cons: changes main's tested class and its 2021-08-06 wire while its hosted VERIFY is open; `tests/azure/test_queue_wake.py` pins the identity-endpoint URL, header and the `QueueWakeError(stage, status)` contract; the async wake would call a blocking SDK credential.
- Rejected because: the task says "one token path where feasible", and it is not feasible without rewriting a class that is not this slice's and has an unverified hosted item (DECISIONS W15b item 12; `queue.py` ours docstring "VERIFY on the first hosted run"). Recorded as a follow-up.

### Alternative B: Two modules (`queue.py` for the doorbell, `media_queue.py` for the wake-up)

- Summary: keep main's `queue.py` as is and move round 2's class out.
- Pros: no rename, no merge of two classes in one file.
- Cons: `tests/test_azure_queue.py:16` and the composition import change; the `git` merge shows the slice's `queue.py` as rewritten, which the seal treats as an integration edit either way.
- Rejected because: one module with two documented classes keeps both sides' test imports valid and keeps "both classes whole" literal. Acceptable fallback if the merged file is judged too long (it is about 350 lines); the planner may choose it.

### Alternative C: A probe that reads `snaps.moment_id`

- Summary: bind each snap to its moment and have the probe count `moment_id = :id` pairs.
- Pros: exact, no time rule.
- Cons: `ct_jobs` has no UPDATE on `moment_id` and `ct_api` cannot read `snap_moments`, so binding needs a grants change in a migration (0016 stays on 0015) or a new revision; and the upload intent has no moment id to carry (`commands.py:9-10`, AC-4.7 VERIFY).
- Rejected because: the bounds forbid a migration change; recorded as the follow-up that replaces the time rule (DECISIONS W14a item 1 already names it).

### Alternative D: Keep the placeholders and name a follow-up

- Summary: leave `NoCaptureYet` and `NoWarmProcessing` wired; record the follow-up.
- Pros: zero risk this round.
- Cons: every hosted moment records `moment_missed (window_expired)` even when its pair was uploaded, which is the defect F-M2 names; the snaps table exists for this.
- Rejected for the probe (it can be done safely, see Selected Approach 2). Kept as the recorded fallback for the warm processor only if the implementer cannot pass the single-flight and swallow tests.

### Alternative E: Warm processor that is the whole media processor per moment, no guard

- Rejected: `_keep_warm` does not catch, so one storage error would end a moment's task before its missed record.

## Open Decisions for the User

None block this round; each was taken unattended, and David may override any.

- The probe's time rule (`uploaded_at` in `[fire_at, fire_at + 275 s)`, both sides present) instead of a moment binding - Recommendation: take it; it is exact enough while windows cannot overlap (span 275 s < `snap_min_gap_minutes` 300 s), and the test pins that relation. The follow-up is a grants migration letting the intent carry a moment id (needs David, because it is a schema change).
- Warm processing wired (guarded, single-flight, only with a database and a storage account in the passed `environ`) - Recommendation: take it, because ADR-03's warm path is what lets AC-4.13's 10 s p90 hold and the media job stays the backstop; if David prefers the smaller change, `NoWarmProcessing` stays and the only cost is the KEDA cold start (about 2 s plus processing) after the window.
- RT1: the two token paths stay (stdlib identity-endpoint call for the doorbell, SDK credential for blobs and the media wake-up) - Recommendation: take it now; unify after S-2's hosted VERIFY.
- The round-2 residuals carried from the slice review (F-m1 residual, best-effort second erase, item 18 hosted checks) remain David's, unchanged.

## Potential Next Research

- Bind a snap to its moment - Reason: replaces the time rule in the probe and makes `moment_captured` recordable; needs a grants revision for `ct_jobs` UPDATE on `snaps.moment_id` and an intent field. Reference: DECISIONS W14a item 1; `alembic/versions/0016_snaps.py:19,102`.
- One token path for the two queue adapters - Reason: Alternative A, after S-2's VERIFY of the bearer token on the queue data plane. Reference: DECISIONS W15b item 12; `docs/spikes/S-2.md`.
- The `moment.ack` producer and a `moment_captured` event - Reason: out of this round; both sit with the live-channel and moment-job follow-ups. Reference: DECISIONS W15b item 6.
- Move `STORAGE_ACCOUNT_ENV`/`CLIENT_ID_ENV` users - Reason: RT4 in this round is only "one definition": `composition.py` imports them from `adapters/azure/config.py` (and `_queue_wake` keeps `IDENTITY_ENDPOINT_ENV`, `IDENTITY_HEADER_ENV` and `WAKE_ENV` in composition, built from the imported names). Reference: `composition.py:561-565`, `adapters/azure/config.py:20-21`.
