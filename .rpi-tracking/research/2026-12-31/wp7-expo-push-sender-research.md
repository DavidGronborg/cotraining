<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp7-expo-push-sender | agent: research:wp7-expo-push-sender -->
# Research: wp7-expo-push-sender (production PushSender for the Expo push service)

**Commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5
**Branch:** run/wp7-expo-push-sender
**Repo:** cotraining (worktree C:/dev/af-wt/wp7-expo-push-sender)
**Date:** 2026-12-31

WP7 / E7-1, delivery half. The outbox, the `PushSender` port, the drainer and quiet hours landed in W5 and the triggers in W12a; production wires no sender, so nothing is ever sent. cotraining-D12 (2026-12-31) lifts D6's build lock on push delivery for building and testing; real users still wait for C1 to C4. This research settles what the adapter must map onto, which seams exist, and where the brief collides with the "no migration" bound. Verification command: `node scripts/check.mjs` (CLAUDE.md:37-38), taken from the repository's own CLAUDE.md.

## Scope and Success Criteria

- Scope in: an `ExpoPushSender` adapter (HTTPS, batched at Expo's limit, optional access token from an env var fed by a Key Vault `secretRef`, never logged); ticket mapping onto `PushOutcome`; a receipt check; wiring `build_outbox_drainer` to a sender behind an off-by-default switch; a Bicep switch plus optional secret reference on the tick job only; `docs/DEPLOY.md`, `services/api/AGENTS.md`, `CLAUDE.md` D6 line, a DECISIONS section; tests with HTTP faked.
- Scope out: `apps/`, `scripts/spikes/`, any migration, any deploy/az/gh/eas call, real users, a new dependency.
- Assumptions: (1) taskKind `new` per STAGE-INPUT; (2) the brief's "device row retired" and "receipt check" are intended to work inside the no-migration bound, and where they cannot, a recorded follow-up is acceptable (see Open Decisions 1 and 2); (3) the tick job's process is short-lived hosted (see Evidence); (4) a parallel slice (wp4-media-pipeline) owns revision 0016.
- Success criteria for this research:
  - the planner can begin without re-investigating the port, drainer, wiring, Bicep or verify.mjs seams;
  - the outcome mapping, HTTP client choice and switch design are cited;
  - the two brief items that need a migration are named with a recommendation.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp7-expo-push-sender --repo C:/dev/af-wt/wp7-expo-push-sender --term ExpoPushSender --term expo-push --term exp.host` exited 1 with 72 hits, all dispositioned related: pickaxe `bbbd103` (wp7-outbox-pushsender, the port and fake; decision 7 defers the adapter), `3c2f631` (wp7-trigger-copy, mentions the name), and tracking files of those two slices in HEAD and in 13 worktrees (45 more counted, not listed, same two slices). Checked by hand: `git grep -F exp.host` in this worktree has no hit, no branch other than this slice's matches `*expo*`/`*push-sender*`, and `git log --all --grep=exp.host` is empty.
- Task kind: new - STAGE-INPUT `taskKind`; no Expo adapter exists (`services/api/AGENTS.md:22`, "a port only ... no adapter exists").
- Premise: N/A - new work; no behaviour to confirm. (The brief's claim that a retire path exists is not a premise of behaviour; it is checked under Evidence and raised as Open Decision 1.)

## Research Questions

1. What does the `PushSender` port and the drainer accept and do with each outcome (and with an exception)?
2. What does Expo's API return (tickets, receipts, errors, limits, auth) today?
3. Which HTTP client may the adapter use without a new dependency?
4. How is a sender wired into the tick, and how does a switch stay off by default?
5. What does the Bicep/verify.mjs seam allow for a switch and an optional secret without a new resource?
6. Can the device row be retired, and can receipts be checked, within "no migration"?
7. Which tests, counts and docs move with the change?

## Selected Approach

**An `ExpoPushSender` in `cotraining/adapters/push/expo.py` over an injectable stdlib HTTP post, wired into the tick through `build_outbox_drainer(build_push_sender())` when `COTRAINING_PUSH_SENDER=expo`; no migration, so device retirement and a durable receipt check are a named follow-up, and an in-process receipt check ships now.**

**Rationale:**
- The port already carries everything the mapping needs: `unregistered` retires the row as given up (`outbox.py:290-292`), `retryable` retries (`outbox.py:297`), and a raised exception becomes `sender_error` (`outbox.py:188-193`, `outbox.py:297`). So `retryable`, `unregistered` and `sender_error` need no port change: the adapter raises a small `PushSenderError` for "others".
- No HTTP client is a runtime dependency (`pyproject.toml:6-16`; `httpx2` is dev-only, `pyproject.toml:21`). `urllib.request` through `asyncio.to_thread` adds none, and the post is a constructor argument so tests never touch the network.
- A Container Apps `secretRef` env var is how every secret reaches a job (`infra/main.bicep:471-479`, `543-570`); the access token follows the dev-sign-in passphrase pattern exactly.
- The no-migration bound blocks two items the brief names (Evidence, "Grants" and "Receipts"); shipping them half-way would either fail at runtime as `ct_jobs` or hold ticket ids nowhere.

**Pattern reference:** `devSigninPassphraseSecretName` in `infra/main.bicep:75-88, 565-571` (optional vault name, `secretRef` env entry only when set); `build_outbox_drainer` at `services/api/cotraining/composition.py:235-253` (builds only when a sender is given); the recording fake at `services/api/tests/fakes.py:1267-1286` for the test shape.

**Implementation impact (preview, not a plan):**

- New `services/api/cotraining/adapters/push/` (`__init__.py`, `config.py` for the env names and the switch, `expo.py` for the adapter, ticket and receipt mapping, chunking, never-logged token and body).
- `services/api/cotraining/app/ports.py`: add `send_many(messages) -> Sequence[PushOutcome]` to `PushSender` (see Open Decision 3); `tests/fakes.py` `RecordingPushSender.send_many`; `app/outbox.py` `_deliver` makes one `send_many` call per row instead of one `send` per token (`outbox.py:279-282`). Recommended; the alternative of leaving the port alone is Alternative B.
- `services/api/cotraining/composition.py`: `build_push_sender()` returns `None` unless the switch is `expo`; `jobs/tick.py:282-293` `main` passes it to `build_outbox_drainer` (today `None`, `tick.py:285`). `DRAIN_OFF` text (`tick.py:72`) says "before the WP4 gate (D6)" and is asserted by identity in `tests/test_tick.py:82,283,425,570,765`, so change the text, not the name.
- A receipt-check step in the tick (`beat_loop`, `tick.py:195-235`) when the sender exposes one; counts only in the log.
- `settings.py` new numbers (batch 100, request timeout, receipt min age 900 s); `tests/test_settings.py:158` counts 103 and must move; `tools/scan.py` literal rules apply to new literals.
- `infra/main.bicep`: two parameters (`pushSender` `'off'`, `expoAccessTokenSecretName` `''`), `tickSecretNames` and `tickEnv` extended, `infra/main.dev.bicepparam` documents them off; `infra/verify.mjs` and its self-test learn the new rule and keep `tickJobProblems` green (`verify.mjs:278-301`).
- `docs/DEPLOY.md` (David's steps), `services/api/AGENTS.md` (lines 22, 24, 31 and the Outbox bullet 104), `CLAUDE.md:79`, `docs/DECISIONS.md` new section.

## Evidence

### Codebase

- `services/api/cotraining/app/ports.py:476-504` - `PushMessage(token, kind, body, silent)` with a repr that names neither token nor body; `PushOutcome` has exactly `delivered`, `retryable`, `unregistered`; `PushSender.send(message) -> PushOutcome`.
- `services/api/cotraining/app/outbox.py:48-56` - the `last_error` vocabulary (`no_device`, `unregistered`, `retryable`, `sender_error`, `retry_limit`, `malformed`, `drain_error`).
- `outbox.py:188-193` - `_send` returns `None` when the sender raises, dropping its text.
- `outbox.py:279-297` - one `send` per token, sequentially; any `delivered` marks the row sent; all `unregistered` gives it up with `unregistered`; at `outbox_max_attempts` gives up `retry_limit`; otherwise `sender_error` if any outcome is `None`, else `retryable`, with backoff moved out of quiet hours.
- `outbox.py:249-262` - quiet hours at claim; `silent` set only for a `silent`-policy row inside the window (`PushMessage.silent`).
- `services/api/cotraining/composition.py:235-253` - `build_outbox_drainer(sender)` returns `None` for `None` (no env read, no engine) and otherwise uses `create_engine_from_env()` and `SqlOutboxDrainUnit`.
- `services/api/cotraining/jobs/tick.py:72,251-252,282-293` - `DRAIN_OFF` log, and `main` passes `build_outbox_drainer(None)`.
- `services/api/cotraining/jobs/tick.py:183-193` - `_drain` logs counts and the exception class only.
- `services/api/cotraining/settings.py:134,165-168` - `job_heartbeat_seconds` 5; outbox numbers (5 attempts, 60 s base, 3600 s cap, batch 50).
- `services/api/tests/test_settings.py:158` - the settings count is asserted (103).
- `services/api/pyproject.toml:6-16,21` - runtime dependencies have no HTTP client; `httpx2` is in the dev group only. `cotraining/adapters/auth/providers.py:46-71` fetches JWKS through `jwt.PyJWKClient` (stdlib inside), not an HTTP library.
- Grants: `services/api/cotraining/adapters/db/grants.py:217-218` gives `ct_jobs` only `SELECT (user_id, expo_push_token)` on `devices`; `alembic/versions/0004_notification_outbox.py:74` the same; `ct_api` and `ct_erasure` delete devices (`grants.py:205-216`, `0010:130`). `ct_jobs` can update only the five delivery columns of the outbox (`0004:70-73`), none for a ticket id.
- DECISIONS W5 decision 6: "Nobody deletes" (devices); decision 7 defers the adapter to the WP4 gate (superseded in build terms by D12); decision 11 names the dead-device outcome `unregistered` (Expo's `DeviceNotRegistered`).
- `infra/main.bicep:403-420,461-479,724-757` - `sharedEnv`, `tickSecretNames`/`tickSecretRefs`, `tickEnv` (database URL by `secretRef`), and the tick job: cron `*/5 * * * *`, `replicaTimeout: 240`, 0.25 CPU. The api's optional-secret pattern is at `main.bicep:543-570`.
- `infra/verify.mjs:278-301` `tickJobProblems`: `var tickSecretNames` must be one line containing `kvDbUrlJobs`; `tickEnv` must hold `name: 'COTRAINING_DATABASE_URL'` followed by `secretRef: kvDbUrlJobs`; the tick job must say `secrets: tickSecretRefs` and `env: tickEnv`; moment and media jobs must hold no database wiring.
- `CLAUDE.md:79` and `services/api/AGENTS.md:31` still state D6 ("an `ExpoPushSender`, an Expo SDK dependency or any HTTP client is [push I/O]"); both need the D12 amendment.
- `delivery/cotraining/decisions/2026-12-31-2.md` (platform repo) - D12: build push delivery for real, real users still locked.
- Grants (consequence): retiring a device row as `ct_jobs` needs `DELETE` on `devices`, which no revision grants. A `ct_jobs` DELETE would fail at runtime as `permission denied` and be counted `drain_error`.
- Receipts (consequence): a ticket `id` must be remembered for at least 15 minutes (below). The hosted tick job is a process that ends by `replicaTimeout: 240` s, and the outbox has no column for a ticket id and `ct_jobs` has no INSERT on any new table; so a durable receipt check needs a revision.

### External

- WebFetch: https://docs.expo.dev/push-notifications/sending-notifications/ - send `POST https://exp.host/--/api/v2/push/send`, receipts `POST https://exp.host/--/api/v2/push/getReceipts` (verified 2026-12-31).
- Same page - a request holds one message or an array of up to 100; receipts take up to 1000 ids (verified 2026-12-31).
- Same page - tickets come back in message order, each `status` `ok` (with receipt `id`) or `error` (`message`, `details.error`, for example `DeviceNotRegistered`); `errors` appears only when the whole request fails with HTTP 4xx/5xx (verified 2026-12-31).
- Same page - receipts: body `{"ids": [...]}`; `data` maps id to receipt; ids with no receipt are omitted; check about 15 minutes after sending; receipts cleared after 24 hours (verified 2026-12-31).
- Same page - error codes `DeviceNotRegistered` (stop sending to that token), `MessageTooBig` (4096 bytes total), `MessageRateExceeded` (exponential backoff), `InvalidCredentials`; request-level `TOO_MANY_REQUESTS`, `UNAUTHORIZED`; 600 notifications per second per project; HTTP 429 and 5xx: back off and retry (verified 2026-12-31).
- Same page - optional `Authorization: Bearer <accessToken>` ("enhanced push security"); once enabled in the Expo dashboard a request without a valid token fails `UNAUTHORIZED` (verified 2026-12-31).
- Same page - no `sound` means no sound on iOS; `sound: "default"` plays one; `priority` `default|normal|high`; `data` counts toward the 4 KiB limit (verified 2026-12-31). Used for `silent` (omit `sound`) versus a normal push.

### Conventions Observed

- A job's secrets are a vault name wired as `secretRef` to an env var, never a value in a committed file - `infra/main.bicep:471-479,565-571`; verify.mjs refuses a secret-named env entry with a value (`main.bicep:481-483` comment).
- Optional config emits an env entry only when its parameter is set, so the code default applies otherwise - `main.bicep:540-580`.
- A builder returns `None` and reads nothing when its switch is off, so compose stays idle - `composition.py:235-247`, `jobs/tick.py:251-252`.
- Adapters live under `cotraining.adapters`, ports in `cotraining.app.ports`, fakes in `tests/fakes.py` - `services/api/AGENTS.md:29`.
- Logs hold counts and exception class names only - `jobs/tick.py:183-193`; `last_error` never holds provider text (`outbox.py:25-26`).
- Tests that read source text fold CRLF first (platform note); a negative control runs red first (DECISIONS W3/W10 rework entries).

## Alternatives Evaluated

### Alternative A: Add the `expo-server-sdk` Python package

- Summary: use a community SDK for tickets, chunking and receipts.
- Pros: less code.
- Cons: a new runtime dependency and lockfile change, an unofficial package, its HTTP stack (`requests`) is a second client.
- Rejected because: the brief allows a new dependency only when the repo has no HTTP client, and then only the one CLAUDE.md names (`CLAUDE.md` names none); stdlib `urllib` covers a two-endpoint JSON API (`pyproject.toml:6-16`).

### Alternative B: Leave the port alone, one request per token

- Summary: `send` stays per message; the adapter posts a one-element array each time.
- Pros: no port, drainer or fake change; smallest diff.
- Cons: "batched as Expo allows" would be met only inside a helper nobody calls; a user's several devices cost several requests.
- Rejected because: batching across rows is impossible, since the drain claims and locks one row per transaction (`outbox.py:149-163`), so the only real batch is one row's tokens; a `send_many` makes that one request. Kept as the fallback if David or the planner wants zero port change.

### Alternative C: Add a migration for `DELETE` on devices and a ticket table

- Summary: grant `ct_jobs` DELETE on `devices` and add `push_tickets` for a durable receipt check.
- Pros: the brief's retire and receipt items fully work, hosted.
- Cons: breaks "No migration"; revision 0016 is claimed by the parallel wp4-media-pipeline, so a number collision and a rebase conflict; erasure and export coverage tests (`tests/db/test_erasure_coverage.py`, `tests/test_export_coverage.py`) would require map entries for any new table with a user reference; a `schemaChange` flag.
- Rejected because: out of the stated bounds; recorded as the recommended follow-up slice (Open Decision 1).

### Alternative D: Retire the device through `ct_api`'s connection

- Summary: give the tick `database-url-api` to reuse its DELETE.
- Pros: no migration.
- Cons: hands the api's login to the tick job, breaking least privilege (`main.bicep:422-424` comment, W7 wp0-hosted-jobs-db decision 1).
- Rejected because: it widens a credential to avoid a one-line grant.

## Open Decisions for the User

1. Device retirement and a durable receipt check need one small additive revision - recommend: ship this slice without them (as bounded), then a follow-up `wp7-push-receipts` slice (after 0016 lands) with `GRANT DELETE ON devices TO ct_jobs` plus a `push_tickets (id, outbox_id, ticket_id, sent_at)` table with erasure/export coverage entries. Options: (a) follow-up slice (recommended); (b) allow the migration here, taking the next free number after wp4-media's 0016 and flagging `schemaChange`; (c) drop retirement. Until then a dead token yields `unregistered` give-ups each time a row targets it, and the in-process receipt check logs counts only; hosted it is mostly inert because the tick process ends by 240 s while receipts are checked after about 15 minutes. The ticket-time `DeviceNotRegistered` is mapped at once.
2. Is an in-process receipt check worth shipping before the table exists? Recommend yes, small and tested with a fake clock: it works in compose and any long-lived tick, and the same class gets a store behind it later. Option: skip it and ship tickets only.
3. Extend the `PushSender` port with `send_many` (recommended; one request per row's devices, touches `ports.py`, `outbox.py`, `tests/fakes.py`) or leave the port alone (Alternative B).
4. A token whose shape is not `ExponentPushToken[...]` / `ExpoPushToken[...]`: recommend answering `unregistered` locally with no request (no such token can ever deliver); alternative `sender_error`. The Expo page read today does not state what the service answers for a malformed token (unverified), so the local rule avoids relying on it.
5. Switch name and values: recommend env `COTRAINING_PUSH_SENDER` (`expo` turns it on; unset or anything else is off), token env `COTRAINING_EXPO_ACCESS_TOKEN`, Bicep `pushSender` (`'off'`) and `expoAccessTokenSecretName` (`''`), `verify.mjs` refusing `on` with a token name that is not a plain vault name. Names are proposals.
6. Content: send `body` only (no title) with `data: {kind}`, `sound: "default"` unless `silent`, `priority: "high"`. Copy has no title field (`PushMessage`, `ports.py:476-489`); a title is a copy decision. Recommend body only.

## Potential Next Research

- Durable receipts and device retirement - Reason: the two items the no-migration bound defers (Open Decision 1). Reference: `grants.py:217-218`, `0004:74`.
- Expo access token rotation and whether to enable "enhanced push security" in the Expo dashboard - Reason: David's dashboard choice, not code. Reference: Expo page above.
- Retry-After handling on HTTP 429 - Reason: the Expo page says back off but names no header (unverified); the drainer's own backoff (`retry_delay`, `outbox.py:104-112`) already spaces retries.
- Collisions with parallel slices - Reason: `tests/test_settings.py:158` count, `infra/main.bicep` and `docs/DEPLOY.md` are shared files; the merge order of wp4-media-pipeline, wp4-live-channel and wp1-signin-live decides rebases.
