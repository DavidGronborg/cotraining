<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp7-expo-push-sender | agent: plan:wp7-expo-push-sender -->
# Implementation Plan: wp7-expo-push-sender (production PushSender for the Expo push service)

**Research:** `.rpi-tracking/research/2026-12-31/wp7-expo-push-sender-research.md`
**Date:** 2026-12-31
**Task kind:** new - no Expo adapter exists (research §Start Gates; STAGE-INPUT `taskKind` new)
Recurrence verdict: DOWN - the class "a provider adapter that drifts from its port's outcome vocabulary or leaks provider text, tokens or bodies" goes down because table-driven tests pin every Expo ticket error, receipt error and HTTP status to exactly one outcome, a repr/log test proves the access token and body never appear, and `infra/verify.mjs` refuses a `pushSender` template default other than `off`

Repository: `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp7-expo-push-sender`, branch `run/wp7-expo-push-sender` at 232603f. Rules come from the worktree's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `infra/AGENTS.md`; the verification command is `node scripts/check.mjs` (worktree `CLAUDE.md:37-38`, research header). Unattended run: the plan's decisions below are taken on the research's recommendations and logged under Open Decisions for the af-gate that follows; nothing here asks a question. The Agent tool was not available to this planner; the reading was done in this context.

## Overview

Add `ExpoPushSender` (stdlib HTTPS to `exp.host`, one batched request per outbox row's devices, optional access token from a Key Vault `secretRef`, never logged), map Expo tickets, receipts and HTTP statuses onto the outbox outcomes, give the tick a sender and an in-process receipt check only when `COTRAINING_PUSH_SENDER=expo`, add the matching off-by-default Bicep switch and optional secret reference to the tick job, and document it.

## Objectives

### User Requirements

- "the production PushSender adapter for the Expo push service (HTTPS, batched as Expo allows, the optional Expo access token read from Key Vault by name as the other secrets are, never logged)" — Source: STAGE-INPUT `task`
- "mapping Expo tickets and receipts onto the landed outcomes (DeviceNotRegistered -> unregistered and the device row retired, rate limit and 5xx -> retryable, others -> sender_error), the receipt check" — Source: STAGE-INPUT `task` (device retirement deferred, Open Decision 1)
- "the wiring that gives the tick its sender when a config switch is on (off by default; compose stays idle)" — Source: STAGE-INPUT `task`
- "The Bicep change only adds the switch and the optional secret reference to the tick job; no new resource, no SKU, replica, schedule or retention change." — Source: STAGE-INPUT `task`
- "Update docs/DEPLOY.md with David's steps (the switch, the optional token in the vault) and services/api/AGENTS.md. HTTP is faked in tests (no network in tests). Add the slice's DECISIONS section." — Source: STAGE-INPUT `task`
- Bounds: no real users; synthetic only; no secrets in the repo; no deploy, az, gh or eas call; no git remote; no edit under `apps/` or `scripts/spikes/`; no new dependency unless the repo has no HTTP client; no migration — Source: STAGE-INPUT `task`
- "node scripts/check.mjs exits 0 with the slice staged"; on an XX000/deadlock in tests/db or a jest timeout under load, rerun up to 12 times and note each retry — Source: STAGE-INPUT `task`

### Derived Objectives

- Use stdlib `urllib.request` through `asyncio.to_thread`, no new dependency — Derived from: research §Selected Approach, §Alternative A (`pyproject.toml:6-16` has no runtime HTTP client).
- Extend the `PushSender` port to `send_many` so one row's devices go in one request — Derived from: research Open Decision 3, §Alternative B (the drain claims one row per transaction, `outbox.py:149-163`).
- Add `PushOutcome.rejected` so a per-ticket "other" error reaches `sender_error` without raising for the whole batch — Derived from: research §Rationale (an exception already maps to `sender_error`, `outbox.py:188-193,297`) and the per-ticket shape of Expo responses (research §External).
- Keep `last_error` vocabulary unchanged; no provider text, token or body in rows or logs — Derived from: `services/api/AGENTS.md:104`, `outbox.py:25-26,48-56`.
- Every new number lives in `cotraining.settings` (LIT001) — Derived from: `services/api/tools/scan.py:13,29`; `100` is already a settings default, so a literal would be flagged.
- Amend the D6 lines in `CLAUDE.md:79` and `services/api/AGENTS.md:31` for D12 — Derived from: research §Evidence ("both need the D12 amendment"); `delivery/cotraining/decisions/2026-12-31-2.md` in the platform repo.

## Root Cause and Fix

N/A - new work, not a bug: no adapter existed by decision (W5 decision 7, D6), and D12 lifts the build lock.

## Context

### Files this plan touches

- `services/api/cotraining/app/ports.py` — modify: `PushOutcome.rejected`; `PushSender.send_many`; new `PushReceiptCheck` protocol and `PushReceiptReport` dataclass
- `services/api/cotraining/app/outbox.py` — modify: `_send` becomes one `send_many` call per row; `rejected` maps to `sender_error`; module docstring (lines 15, 34)
- `services/api/cotraining/adapters/push/__init__.py` — add: package docstring
- `services/api/cotraining/adapters/push/config.py` — add: env names, `push_sender_enabled(environ)`, `access_token_from(environ)`
- `services/api/cotraining/adapters/push/expo.py` — add: `ExpoPushSender` (request building, chunking, ticket and receipt mapping, pending ticket memory, `check_receipts`), `PushSenderError`, Expo token shape check
- `services/api/cotraining/adapters/push/transport.py` — add: `Transport` type, `UrllibTransport` (https only, timeout, an `opener` argument for tests)
- `services/api/cotraining/composition.py` — modify: `build_push_sender(settings, environ=None)`; `build_outbox_drainer` docstring (lines 238-244)
- `services/api/cotraining/jobs/tick.py` — modify: `DRAIN_OFF` text (line 72), module docstring (line 6), `_check_receipts` step, `beat_loop`/`run_tick` `receipts` argument, `main` (lines 282-293)
- `services/api/cotraining/settings.py` — modify: five push numbers after the outbox block (after line 168)
- `services/api/tests/fakes.py` — modify: `RecordingPushSender.send_many` (lines 1267-1286)
- `services/api/tests/app/test_outbox_drain.py` — modify: new tests for `rejected` and one call per row
- `services/api/tests/test_tick.py` — modify: receipt step tests, `main` wiring tests with the switch on and off
- `services/api/tests/test_settings.py` — modify: `EXPECTED` entries and the count (line 158, 103 -> 108)
- `services/api/tests/push/__init__.py` — add
- `services/api/tests/push/test_expo.py` — add: mapping, batching, headers, silent, receipts, no-leak tests over a fake transport
- `services/api/tests/push/test_config.py` — add: switch and token reading, `build_push_sender` off reads one variable only
- `services/api/tests/push/test_transport.py` — add: `UrllibTransport` over a fake opener (no network)
- `infra/main.bicep` — modify: params `pushSender`, `expoAccessTokenSecretName`; `tickSecretNames` (line 463); `tickEnv` (lines 472-480)
- `infra/main.dev.bicepparam` — modify: the two parameters, off, with David's comment
- `infra/verify.mjs` — modify: `NAME_ONLY_PARAMS` (line 57), new `pushSenderProblems`, its call in the main run and self-test cases
- `infra/AGENTS.md` — modify: one Boundaries bullet for the push switch
- `docs/DEPLOY.md` — modify: new section "Push delivery (D12)" before "## Before you deploy, know that" (line 59)
- `docs/DECISIONS.md` — modify: new "## W14c decisions (slice wp7-expo-push-sender, 2026-12-31)" before "## David's decisions" (line 1121)
- `services/api/AGENTS.md` — modify: lines 22, 24, 31, the Outbox bullet (104) and the Triggers bullet's last sentence (105)
- `CLAUDE.md` — modify: the D6 bounds line (79)
- `services/api/cotraining/app/planning/tick.py:20`, `services/api/cotraining/adapters/analytics/*` — read-only reference
- `services/api/tools/scan.py`, `scripts/secret-scan.mjs` — read-only reference (rules the new code must pass)

### Standards to follow

- `services/api/AGENTS.md` "Outbox" — the `last_error` vocabulary, at-least-once drain, quiet hours, `silent`; never an exception's text, a token or a body in a row or a log.
- `services/api/AGENTS.md` module boundaries — adapters under `cotraining.adapters`, ports in `cotraining.app.ports`, fakes in `tests/fakes.py`; `cotraining.app` imports no adapter.
- `cotraining.settings` is the one home of numbers (AC-X1, `tools/scan.py` LIT001).
- `infra/AGENTS.md` — secrets only as a vault name wired by `secretRef`; optional env emitted only when its parameter is set (`main.bicep:540-580` pattern).
- `scripts/secret-scan.mjs` `generic-assignment` rule — a test never assigns an 8+ character literal to a secret-named name (`token`, `key`, ...); the synthetic access token goes in a constant named `SAMPLE_BEARER` or similar.
- Tests that parse source text fold `\r\n` first; a negative control runs red before it runs green (DECISIONS W3/W10).
- Synthetic data only: device tokens `ExponentPushToken[synthetic-device-N]`, ids `ticket-synthetic-N`.

### External dependencies

- Expo push service — `POST https://exp.host/--/api/v2/push/send` (up to 100 messages), `POST https://exp.host/--/api/v2/push/getReceipts` (up to 1000 ids); tickets in message order, `status` `ok` with `id` or `error` with `details.error`; receipts after about 15 minutes, cleared after 24 hours; optional `Authorization: Bearer`; HTTP 429 and 5xx back off — https://docs.expo.dev/push-notifications/sending-notifications/ (research §External, verified 2026-12-31)
- Python stdlib `urllib.request`, `json`, `asyncio.to_thread` — no new package, no `uv.lock` change.

## Adjacent Code

- `services/api/cotraining/app/outbox.py:188-193` — `_send` swallows a sender exception into `None`; it changes into `_send_all`, which returns `[None] * len(messages)` on an exception, so the row-level rule at `outbox.py:289-297` keeps its meaning.
- `services/api/cotraining/app/outbox.py:289-297` — the row rule (any delivered -> sent; all unregistered -> `unregistered`; limit -> `retry_limit`; else `sender_error`/`retryable`); changes only to count `rejected` as `sender_error`.
- `services/api/cotraining/adapters/db/grants.py:217-218` — `ct_jobs` has only `SELECT (user_id, expo_push_token)` on `devices`; does not change (no migration), so the device row is not retired here (Open Decision 1).
- `services/api/cotraining/composition.py:235-253` — `build_outbox_drainer(None)` stays `None` with no env read; `tests/test_tick.py:167-176` keeps passing unchanged.
- `services/api/cotraining/jobs/tick.py:183-193` — `_drain` logs counts and class names; the new `_check_receipts` copies that shape.
- `services/api/cotraining/adapters/analytics/posthog.py:24` — the existing `Transport = Callable[[str, bytes], None]` for PostHog; not reused (it returns nothing; the push transport needs status and body) and not changed: analytics keeps no transport (out of scope).
- `infra/verify.mjs:278-301` `tickJobProblems` — requires `var tickSecretNames` on one line holding `kvDbUrlJobs`, and the line after `name: 'COTRAINING_DATABASE_URL'` to be `secretRef: kvDbUrlJobs`; the Bicep edit keeps both and appends after the database entry.
- `infra/verify.mjs:53-57,60` — `expoAccessTokenSecretName` matches `SECRET_NAME` (`token`), so it joins `NAME_ONLY_PARAMS`; `COTRAINING_EXPO_ACCESS_TOKEN` matches `SECRET_ENV`, so it must be a `secretRef` (it is).
- `infra/compose.yaml` — the compose tick sets no `COTRAINING_PUSH_SENDER`; does not change, so compose stays idle.
- `services/api/tests/fakes.py:1267-1286` `RecordingPushSender` — gains `send_many`; its `script` keeps one entry per message, and an exception entry fails the whole call, so every existing drain test keeps its scripts.

## Simplest Version Considered

The smallest change: an `ExpoPushSender.send` posting a one-element array per token, ticket errors mapped, a raise for "others", and `main` passing it when the switch is on; no port change, no receipts, no Bicep. That meets the outcome mapping but not "batched as Expo allows", leaves the hosted tick without the switch or the token reference David needs, and ships no receipt check. This plan adds: `send_many` (one request per row's devices, chunked at 100), `PushOutcome.rejected` (so one bad ticket in a batch is `sender_error` without failing its siblings), an in-process receipt check (research Open Decision 2: small, works in compose and any long-lived tick, the same class gets a store in the follow-up), and the two Bicep parameters with a `verify.mjs` rule. It drops device-row retirement and a durable receipt store, which need a migration the bounds forbid.

## Implementation Checklist

### [ ] Phase 1: Port, fake and drainer

<!-- parallelizable: false -->

- [ ] Step 1.1: In `services/api/cotraining/app/ports.py:492-504` add `rejected = "rejected"` to `PushOutcome` (comment: the provider refused this message for a reason other than an unregistered device or a transient failure), replace `send` with `async def send_many(self, messages: Sequence[PushMessage]) -> Sequence[PushOutcome]: ...` (one outcome per message, in order; raising fails all of them), and rewrite the docstring for D12. Add `@dataclass(frozen=True, slots=True) class PushReceiptReport` (`ok: int = 0`, `unregistered: int = 0`, `failed: int = 0`, `pending: int = 0`) and `class PushReceiptCheck(Protocol)` with `async def check_receipts(self) -> PushReceiptReport: ...`.
  - Why: research Open Decision 3 (send_many), §Rationale (others -> sender_error), Open Decision 2 (receipt check); user requirement "batched as Expo allows".
  - Success: `PushSender` has exactly one method `send_many`; `PushOutcome` has four members.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.2: In `services/api/tests/fakes.py:1267-1286` change `RecordingPushSender.send` to `send_many(messages)`: append every message to `self.sent`, add `self.calls: list[int]` (batch sizes), pop one `script` entry per message; if any popped entry is an `Exception`, raise the first after consuming that call's entries; otherwise return the outcomes (`delivered` once the script is empty).
  - Why: research §Implementation impact (`tests/fakes.py RecordingPushSender.send_many`); existing scripts in `tests/app/test_outbox_drain.py:121-244` stay valid.
  - Success: the existing drain tests run unchanged and pass.
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox_drain.py tests/app/test_outbox.py`
- [ ] Step 1.3: In `services/api/cotraining/app/outbox.py:188-193` replace `_send(message)` with `_send_all(messages) -> list[PushOutcome | None]` (one `send_many` call; on any exception return `[None] * len(messages)`, keeping no text). At `outbox.py:279-297` build the message list, call `_send_all` once, and set `error = SENDER_ERROR if None in outcomes or PushOutcome.rejected in outcomes else RETRYABLE`. Update the module docstring lines 15 and 34 (no "no adapter exists"; name D12 and `COTRAINING_PUSH_SENDER`).
  - Why: research §Rationale (`outbox.py:188-193,279-297`); user requirement "others -> sender_error".
  - Success: one `send_many` call per delivered row; the row rule is otherwise unchanged; `last_error` vocabulary unchanged.
  - Validation: `uv run --directory services/api pytest tests/app`
- [ ] Step 1.4: Add to `services/api/tests/app/test_outbox_drain.py`: `test_one_row_is_one_send_call_for_all_its_devices` (two devices -> `sender.calls == [2]`), `test_a_rejected_device_is_a_sender_error_retry` (`[rejected]` -> retried, `SENDER_ERROR`), `test_rejected_and_unregistered_is_a_sender_error_not_a_give_up` (`[unregistered, rejected]` -> retried, `SENDER_ERROR`), `test_rejected_and_delivered_is_sent` (`[rejected, delivered]` -> sent).
  - Why: research Open Decision 3; user requirement "others -> sender_error".
  - Success: the four tests pass; with Step 1.3's `rejected` clause removed, the second and third fail (negative control, Phase 6).
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox_drain.py`

### [ ] Phase 2: Settings

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/cotraining/settings.py` after line 168 add a block `# --- Push delivery (W14c, wp7-expo-push-sender): see docs/DECISIONS.md W14c; Expo's limits ---` with `push_batch_max: int = 100` (Expo: messages per send request), `push_receipt_ids_max: int = 1000` (Expo: ids per getReceipts request), `push_request_timeout_seconds: int = 10` (one HTTPS request's timeout), `push_receipt_min_age_seconds: int = 900` (Expo: check receipts about 15 minutes after sending), `push_receipt_max_age_seconds: int = 86400` (Expo clears receipts after 24 hours; older pending ids are dropped).
  - Why: research §Implementation impact (settings numbers); `tools/scan.py` LIT001 (`100` and others are settings defaults, so literals elsewhere are flagged).
  - Success: five new fields; the scan finds no literal for them outside `settings.py`.
  - Validation: `uv run --directory services/api python -m tools.scan` (inside `node scripts/check.mjs`)
- [ ] Step 2.2: In `services/api/tests/test_settings.py` add the five `EXPECTED` entries next to `outbox_drain_batch` (line 106), extend the count comment with `+ 5 push keys (W14c)` and change `103` to `108` (line 158).
  - Why: research §Implementation impact (`tests/test_settings.py:158` counts 103).
  - Success: `test_exactly_the_expected_keys` and the per-key tests pass.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`

### [ ] Phase 3: The Expo adapter

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/cotraining/adapters/push/transport.py`: `TransportResponse` (frozen dataclass `status: int`, `body: bytes`, repr without the body), `Transport = Callable[[str, bytes, Mapping[str, str], float], Awaitable[TransportResponse]]`, and `class UrllibTransport` whose `__call__` refuses a non-`https://` URL with `ValueError`, builds a `urllib.request.Request` (POST), and runs `opener(request, timeout=...)` in `asyncio.to_thread`, returning status and body; an `urllib.error.HTTPError` returns its status and body (not raised); other errors propagate. `opener` defaults to `urllib.request.urlopen` and is a constructor argument. `urllib` is imported only in this module.
  - Why: research §Selected Approach ("an injectable stdlib HTTP post"), §Alternative A; user requirement "HTTP is faked in tests".
  - Success: the module imports with no socket opened; tests drive it through a fake opener.
  - Validation: `uv run --directory services/api pytest tests/push/test_transport.py`
- [ ] Step 3.2: Add `services/api/cotraining/adapters/push/config.py`: `PUSH_SENDER_ENV = "COTRAINING_PUSH_SENDER"`, `PUSH_SENDER_ON = "expo"`, `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"`; `push_sender_enabled(environ) -> bool` (true only for the exact value `expo` after strip); `access_token_from(environ) -> str | None` (stripped, `None` when unset or empty).
  - Why: research Open Decision 5 (names); user requirement "off by default".
  - Success: unset, empty, `off`, `EXPO`-with-other-text all read off; `expo` reads on.
  - Validation: `uv run --directory services/api pytest tests/push/test_config.py`
- [ ] Step 3.3: Add `services/api/cotraining/adapters/push/expo.py` with `SEND_URL` and `RECEIPTS_URL` (the two exp.host URLs), `PushSenderError(Exception)` (fixed messages only, never provider text), and `class ExpoPushSender` (`__init__(*, transport, clock, settings, access_token=None)`, `__repr__` naming no token). `send_many(messages)`:
  - a message whose token does not match `^Expo(nent)?PushToken\[[^\]]+\]$` is `unregistered` with no request (research Open Decision 4);
  - the rest are chunked by `settings.push_batch_max`, one POST per chunk to `SEND_URL` with headers `Content-Type: application/json`, `Accept: application/json`, `Authorization: Bearer <token>` only when a token is set, timeout `settings.push_request_timeout_seconds`;
  - each message is `{"to": token, "body": body, "data": {"kind": kind}, "priority": "high"}` plus `"sound": "default"` unless `message.silent` (research Open Decision 6, §External);
  - HTTP 429 or 5xx -> every message in the chunk `retryable`; any other non-200 -> `PushSenderError("expo send refused")`; a body that is not JSON or whose `data` is not a list of the chunk's length -> `PushSenderError("expo send unreadable")`;
  - ticket `status: ok` -> `delivered`, and its `id` is remembered with `clock.now()`; `status: error` with `details.error` `DeviceNotRegistered` -> `unregistered`, `MessageRateExceeded` -> `retryable`, anything else (`MessageTooBig`, `InvalidCredentials`, missing) -> `rejected`;
  - outcomes return in message order across local checks and chunks.
  `check_receipts()` returns `PushReceiptReport`: drops remembered ids older than `push_receipt_max_age_seconds`; takes up to `push_receipt_ids_max` ids at least `push_receipt_min_age_seconds` old; with none returns `pending=<remembered>` and makes no request; else POSTs `{"ids": [...]}` to `RECEIPTS_URL` with the same headers; HTTP 429/5xx keeps the ids for the next check; another failure or unreadable body raises `PushSenderError`; each returned receipt `ok` counts `ok`, `error` with `DeviceNotRegistered` counts `unregistered`, other errors `failed`; ids with a receipt are forgotten, ids without one stay until max age.
  - Why: user requirements (mapping, batching, token never logged, receipt check); research §External, Open Decisions 2, 4, 6.
  - Success: Step 3.4's tests pass; nothing in the module logs.
  - Validation: `uv run --directory services/api pytest tests/push/test_expo.py`
- [ ] Step 3.4: Add `services/api/tests/push/__init__.py` and `services/api/tests/push/test_expo.py` over a `FakeTransport` (records url, decoded JSON body, headers, timeout; answers scripted `TransportResponse`s) and a fixed fake clock. Tests: one request for two devices with two `to` entries; 101 devices -> two requests of 100 and 1 (via `DEFAULTS.push_batch_max`, no literal); each ticket error code to its outcome (parametrised: `DeviceNotRegistered`, `MessageRateExceeded`, `MessageTooBig`, `InvalidCredentials`, unknown, missing details); HTTP 429, 500, 503 -> all `retryable`; HTTP 400 and 401 raise `PushSenderError`; a ticket list of the wrong length and a non-JSON body raise; a malformed token -> `unregistered` and no request; `silent` omits `sound`, non-silent has `sound: default`; with a sample token the `Authorization` header is `Bearer` plus it, without one there is no `Authorization` header; the token appears in neither `repr(sender)`, any raised error's text, nor captured log output (`caplog`, `capsys`); receipts: none before min age (no request), checked after (`ok`, `DeviceNotRegistered`, other error counted), an id without a receipt stays and is dropped after max age, 429 keeps the ids. The sample token is a module constant `SAMPLE_BEARER = "synthetic-expo-bearer-1"` (non-secret-shaped name, so `scripts/secret-scan.mjs` does not flag it).
  - Why: user requirement "HTTP is faked in tests"; research §Evidence (mapping), Open Decision 4.
  - Success: all pass; no test opens a socket.
  - Validation: `uv run --directory services/api pytest tests/push`
- [ ] Step 3.5: Add `services/api/tests/push/test_transport.py` with a fake `opener`: an `http://` URL raises `ValueError` before the opener is called; a 200 returns status and body; an `HTTPError(503)` from the opener returns status 503; the request method is POST and carries the given headers and timeout. Add `services/api/tests/push/test_config.py` for Step 3.2's reads, and `services/api/cotraining/adapters/push/__init__.py` with a docstring (D12, the switch, never logs a token or body).
  - Why: research §Selected Approach; user requirement "no network in tests".
  - Success: the tests pass without network.
  - Validation: `uv run --directory services/api pytest tests/push`

### [ ] Phase 4: Wiring into the tick

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/cotraining/composition.py` add `build_push_sender(settings: Settings = DEFAULTS, environ: Mapping[str, str] | None = None) -> ExpoPushSender | None`: reads `os.environ` when `environ` is `None`; returns `None` when `push_sender_enabled` is false, having read only `COTRAINING_PUSH_SENDER`; otherwise `ExpoPushSender(transport=UrllibTransport(), clock=SystemClock(), settings=settings, access_token=access_token_from(environ))`. Import the push adapter modules inside the function so importing `composition` imports no `urllib.request` (keeps `tests/test_composition.py:30` green). Rewrite the `build_outbox_drainer` docstring (lines 238-244) for D12.
  - Why: research §Implementation impact; user requirement "the wiring that gives the tick its sender when a config switch is on (off by default)".
  - Success: with the switch unset, `build_push_sender()` is `None`; with `expo`, an `ExpoPushSender`.
  - Validation: `uv run --directory services/api pytest tests/push/test_config.py tests/test_composition.py`
- [ ] Step 4.2: In `services/api/cotraining/jobs/tick.py` change `DRAIN_OFF` (line 72) to `"tick: outbox drain off: no push sender (COTRAINING_PUSH_SENDER is not expo)"`; add `async def _check_receipts(receipts, log)` logging `tick: push receipts ok=.. unregistered=.. failed=.. pending=..` or `tick: push receipt check failed: <class>`; add `receipts: PushReceiptCheck | None = None` to `beat_loop` (run after the drain) and `run_tick` (passed through; not counted as a step on its own, since it has nothing to check without a drainer); in `main` build `sender = build_push_sender(DEFAULTS)` and pass `build_outbox_drainer(sender)` and `receipts=sender`. Update the module docstring line 6.
  - Why: research §Implementation impact (`tick.py:72,195-235,282-293`); user requirement "the receipt check".
  - Success: identity assertions on `tick.DRAIN_OFF` (`tests/test_tick.py:82,283,425,570,765`) still pass; the beat order is plan ... drain, receipts.
  - Validation: `uv run --directory services/api pytest tests/test_tick.py`
- [ ] Step 4.3: Add to `services/api/tests/test_tick.py`: `test_each_beat_checks_receipts_after_the_drain` (a recording receipts fake), `test_a_failed_receipt_check_is_logged_by_class_only`, `test_main_wires_no_sender_without_the_switch` (monkeypatch the env without `COTRAINING_PUSH_SENDER`; `build_push_sender` returns `None` and `build_outbox_drainer` receives `None`), `test_main_wires_the_expo_sender_with_the_switch` (monkeypatch `COTRAINING_PUSH_SENDER=expo` and stub `create_engine_from_env` and `run_tick`, as the existing `main` test at line 85 does; assert the drainer's sender and `receipts` are the same `ExpoPushSender`, no request made).
  - Why: user requirement "off by default; compose stays idle"; research Conventions ("a builder returns None and reads nothing when its switch is off").
  - Success: the four tests pass; existing tick tests pass.
  - Validation: `uv run --directory services/api pytest tests/test_tick.py`

### [ ] Phase 5: Infra and docs

<!-- parallelizable: false -->

- [ ] Step 5.1: In `infra/main.bicep` after the dev sign-in parameters (line 88) add `@description('COTRAINING_PUSH_SENDER. off: the tick sends no push (the drain stays off). expo: the tick sends through the Expo push service (D12).') @allowed(['off','expo']) param pushSender string = 'off'` and `@description('Name (not value) of the Key Vault secret holding the optional Expo access token (COTRAINING_EXPO_ACCESS_TOKEN); empty: no token is sent.') param expoAccessTokenSecretName string = ''`. Change line 463 to the one line `var tickSecretNames = union([kvDbUrlJobs], pushSender == 'expo' && !empty(expoAccessTokenSecretName) ? [expoAccessTokenSecretName] : [], keyVaultSecretNames)`. In `tickEnv` (lines 472-480) keep the database entry first and append `pushSender == 'expo' ? [{ name: 'COTRAINING_PUSH_SENDER', value: pushSender }] : []` and `pushSender == 'expo' && !empty(expoAccessTokenSecretName) ? [{ name: 'COTRAINING_EXPO_ACCESS_TOKEN', secretRef: expoAccessTokenSecretName }] : []`; update the two comments above them. No change to the tick job resource, its schedule, timeout, CPU, memory or any other resource.
  - Why: user requirement "The Bicep change only adds the switch and the optional secret reference to the tick job"; research §Pattern reference (`main.bicep:75-88,565-571`).
  - Success: `node infra/verify.mjs` builds the template and `tickJobProblems` returns none; `git diff infra/main.bicep` touches only params, `tickSecretNames`, `tickEnv` and their comments.
  - Validation: `node infra/verify.mjs`
- [ ] Step 5.2: In `infra/main.dev.bicepparam` after the dev sign-in block add a comment (David's steps: optionally create the vault secret `expo-access-token`, set `expoAccessTokenSecretName` to that name, set `pushSender` to `expo`, deploy; synthetic testers and David's own devices only until C1 to C4 close) and `param pushSender = 'off'` and `param expoAccessTokenSecretName = ''`.
  - Why: user requirement "off by default"; research §Implementation impact.
  - Success: the parameter file builds; verify finds no secret literal.
  - Validation: `node infra/verify.mjs`
- [ ] Step 5.3: In `infra/verify.mjs` add `'expoAccessTokenSecretName'` to `NAME_ONLY_PARAMS` (line 57); add `export function pushSenderProblems(templateText, paramText)`: the template must hold `param pushSender string = 'off'` (CRLF folded); a `pushSender` value in the parameter file other than `off` or `expo` is a problem; `expoAccessTokenSecretName` set while `pushSender` is not `expo` is a problem (an unused reference). Call it where `devSigninProblems` is called and add self-test rows: default off and silent parameter file -> 0; template default `expo` -> 1; parameter file `expo` with a token name -> 0; token name with `off` -> 1; name-only parameter holding a secret-shaped value -> 1 (via `scanParams`).
  - Why: user requirement "off by default"; research §Implementation impact ("verify.mjs ... learn the new rule"), Open Decision 5.
  - Success: `node infra/verify.mjs --self-test` prints every new row `ok`; a template edited to default `expo` fails verify (negative control, Phase 6).
  - Validation: `node infra/verify.mjs --self-test`
- [ ] Step 5.4: In `infra/AGENTS.md` Boundaries add a bullet: "**Push sender is off** (`pushSender`, default `off`, `@allowed` off|expo; D12): `COTRAINING_PUSH_SENDER` and the optional `COTRAINING_EXPO_ACCESS_TOKEN` (by `secretRef` to `expoAccessTokenSecretName`) reach the tick job only when it is `expo`; `verify.mjs` (`pushSenderProblems`) refuses another template default." Add `docs/DEPLOY.md` section `## Push delivery (D12)` before line 59: what it does, David's steps (optional: create an Expo access token in the Expo dashboard and store it with `az keyvault secret set --vault-name <vault> --name expo-access-token --value <token>`, typed by David, never in a file; set the two parameters; run deploy.yml in deploy mode), how to switch it off, what to check in the tick log (`tick: outbox sent=` and `tick: push receipts`), that hosted receipts are mostly unchecked because the tick ends within 240 s, and that only David and the synthetic testers may hold devices until C1 to C4 close.
  - Why: user requirement "Update docs/DEPLOY.md with David's steps (the switch, the optional token in the vault)"; CLAUDE.md rule 7 (docs ship with code).
  - Success: both sections exist; no secret value in either.
  - Validation: `node scripts/secret-scan.mjs` (inside `node scripts/check.mjs`)
- [ ] Step 5.5: In `services/api/AGENTS.md`: line 22, `PushSender` is the port with `send_many`, its adapter is `cotraining.adapters.push.expo.ExpoPushSender` and the fake stays in `tests/fakes.py`; line 24, `main` passes `build_outbox_drainer(build_push_sender())`, which is `None` unless `COTRAINING_PUSH_SENDER=expo`, and the beat ends with the receipt check; add a module bullet `cotraining.adapters.push` (W14c: the Expo adapter, `UrllibTransport` the one HTTP client, `config` names, never logs a token or body); line 31, D6 amended by D12 (push delivery, camera, upload, media, the moment job and live are built and run with David and synthetic testers only; real users still wait for C1 to C4); Outbox bullet (104), the Expo mapping (`DeviceNotRegistered` -> `unregistered`, `MessageRateExceeded`, 429 and 5xx -> `retryable`, other ticket errors -> `rejected` -> `sender_error`, other HTTP or unreadable body -> raise -> `sender_error`) and that the device row is not retired yet (no `ct_jobs` DELETE grant; follow-up); Triggers bullet (105) last sentence "Nothing is sent (D6)..." replaced by the switch. In `CLAUDE.md:79` add the D12 amendment to the D6 bounds line in one sentence.
  - Why: user requirement "services/api/AGENTS.md"; research §Evidence (`CLAUDE.md:79`, `services/api/AGENTS.md:31` need the D12 amendment).
  - Success: no line in either file still says no push adapter exists or that any HTTP client is gated.
  - Validation: `git -C C:/dev/af-wt/wp7-expo-push-sender grep -n "no adapter exists\|any HTTP client is" -- services/api/AGENTS.md CLAUDE.md` prints nothing
- [ ] Step 5.6: In `docs/DECISIONS.md` before `## David's decisions` (line 1121) add `## W14c decisions (slice wp7-expo-push-sender, 2026-12-31)` recording: 1 stdlib `urllib` through `asyncio.to_thread`, no dependency; 2 `send_many`, one request per row, chunked at `push_batch_max`; 3 `PushOutcome.rejected` -> `sender_error`; 4 the full mapping table (tickets, receipts, HTTP); 5 a malformed token is `unregistered` locally; 6 content (body, `data.kind`, `sound` unless silent, priority high, no title); 7 switch and token names, off by default in code, Bicep and the parameter file; 8 the token by `secretRef` only, never logged, never in a repr or an error; 9 receipts in process only, mostly inert hosted (240 s tick versus 15 minutes), and device retirement not done because `ct_jobs` has no DELETE on `devices` and the slice has no migration; both are the follow-up `wp7-push-receipts`; 10 D12 amends D6 for building; real users still wait for C1 to C4; and the retries of `check.mjs`, if any.
  - Why: user requirement "Add the slice's DECISIONS section".
  - Success: the section exists with the ten decisions.
  - Validation: (manual verification) read the section

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Negative controls, each restored with `git -C C:/dev/af-wt/wp7-expo-push-sender checkout -- <file>` or by re-applying the edit, and confirmed restored with `git diff`: (a) remove the `PushOutcome.rejected` clause from `outbox.py`'s error rule -> Step 1.4's rejected tests fail; (b) map `DeviceNotRegistered` to `rejected` in `expo.py` -> the parametrised mapping test fails; (c) put the access token into `ExpoPushSender.__repr__` -> the no-leak test fails; (d) change `param pushSender string = 'off'` to `'expo'` in `main.bicep` -> `node infra/verify.mjs` fails with the push-sender problem. Record each red output in the changes log.
  - Commands: `uv run --directory services/api pytest tests/app/test_outbox_drain.py tests/push`; `node infra/verify.mjs`
- [ ] Step 6.2: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp7-expo-push-sender add -A` of the slice's files only; the main session commits).
  - Commands: `node scripts/check.mjs` from `C:/dev/af-wt/wp7-expo-push-sender` (secret scan, scripts tests, infra verify self-test and verify, lint, format, types, tests, scan, contracts, mobile and web steps). If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun, up to 12 times, and note each retry in the changes log.
- [ ] Step 6.3: Fix minor issues inline (ruff lint and format, mypy types, Bicep linter warnings).
- [ ] Step 6.4: For anything beyond minor: stop, document it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (Verification)
- Expo mapping, batching, headers, silent, receipts and no-leak tests pass with HTTP faked — Command: `uv run --directory services/api pytest tests/push` — Traces to: user requirements (adapter, mapping, never logged, HTTP faked)
- The drainer makes one call per row and maps `rejected` to `sender_error` — Command: `uv run --directory services/api pytest tests/app/test_outbox_drain.py` — Traces to: research Open Decision 3
- The tick wires no sender without the switch and the Expo sender with it — Command: `uv run --directory services/api pytest tests/test_tick.py` — Traces to: user requirement (off by default)
- Bicep builds, `tickJobProblems` and `pushSenderProblems` are clean, self-test rows ok — Command: `node infra/verify.mjs --self-test` and `node infra/verify.mjs` — Traces to: user requirement (Bicep switch and secret reference only)
- No new dependency — Command: `git -C C:/dev/af-wt/wp7-expo-push-sender diff --stat -- services/api/pyproject.toml services/api/uv.lock` prints nothing — Traces to: user requirement (no new dependency)
- No migration, no `apps/` or `scripts/spikes/` edit — Command: `git -C C:/dev/af-wt/wp7-expo-push-sender status --short -- services/api/alembic apps scripts/spikes` prints nothing — Traces to: user requirement (bounds)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- A real push reaches David's own device — How to verify: David, after landing and only on his decision, creates the optional token, sets `pushSender = 'expo'`, deploys, enrols his device with the synthetic tester account and triggers a nudge; he reads `tick: outbox sent=1` in the tick log and sees the push — Traces to: D12 (push sent for real to David's devices); not done by any agent (no deploy, az, gh or eas call)
- The `docs/DEPLOY.md` steps are complete and correct for David — How to verify: David reads "Push delivery (D12)" before he deploys — Traces to: user requirement (David's steps)

## Testing

Characterisation first: before Step 1.3 changes the drainer, run `uv run --directory services/api pytest tests/app/test_outbox_drain.py tests/app/test_outbox.py tests/test_tick.py` on the untouched tree and record the pass count; after Step 1.2 changes only the fake, the same suites must give the same count (the existing scripts are the preserved behaviour: one delivered device is enough, all unregistered gives up, an exception is a `sender_error` retry that keeps no text, the batch cap). New suites: `tests/push/test_expo.py`, `tests/push/test_transport.py`, `tests/push/test_config.py`, the new tests in `tests/app/test_outbox_drain.py` and `tests/test_tick.py`, the `verify.mjs` self-test rows. Every HTTP exchange is a fake transport or a fake opener; no test opens a socket. Negative controls in Step 6.1 run red before they run green. The database tests (`tests/db`) are unaffected (no SQL change) but run in the full check.

Why it was not caught: N/A - new work, no defect.

## Falsifiable Verification

- `DeviceNotRegistered` in a ticket becomes `unregistered`, and a row whose every device answers so is given up with `last_error = unregistered`. Fails when: the parametrised mapping test or `test_every_device_unregistered_gives_up` reports a different outcome or `last_error`.
- HTTP 429, 500 and 503 and the ticket error `MessageRateExceeded` become `retryable`, and the row is retried with `last_error = retryable`. Fails when: any of them yields `rejected`, raises, or the row is given up before `outbox_max_attempts`.
- Any other ticket error becomes `sender_error` without failing the other devices in the same request. Fails when: `test_rejected_and_delivered_is_sent` reports a retry, or `test_a_rejected_device_is_a_sender_error_retry` reports `retryable`.
- One row's devices go in one request, at most `push_batch_max` per request. Fails when: the fake transport records more than one request for two devices, or a request with more than `push_batch_max` messages.
- The access token never appears in a repr, an error, a log line or a row. Fails when: the no-leak test finds `SAMPLE_BEARER` in `repr(sender)`, a raised error's text, `caplog.text` or `capsys` output.
- With `COTRAINING_PUSH_SENDER` unset the tick has no sender, no drainer and no receipt check, and compose stays idle. Fails when: `test_main_wires_no_sender_without_the_switch` sees a non-`None` sender, or the tick log lacks `tick.DRAIN_OFF`.
- The Bicep change is only two parameters and the tick job's secret names and env. Fails when: `git diff infra/main.bicep` shows a changed line inside any `resource` block, or `node infra/verify.mjs` reports a `tickJobProblems` or `pushSenderProblems` finding on the committed files.
- No test reaches the network. Fails when: a test under `tests/push` passes a real `urllib.request.urlopen` or an `exp.host` request is attempted (the fake opener raises on an unexpected call).
- `node scripts/check.mjs` exits 0 with the slice staged. Fails when: it exits non-zero after the allowed retries.

## Bug Class and Guard

N/A - new work, not a bug fix; no defect class is being fixed, so no class count or guard decision applies.

## Risks

- Parallel slices edit the same shared lines: `tests/test_settings.py:158` (the count), `cotraining/settings.py`, `infra/main.bicep`, `infra/verify.mjs`, `docs/DEPLOY.md`, `docs/DECISIONS.md`, `services/api/AGENTS.md:31` and `CLAUDE.md:79` (the D6 line wp4-live-channel and wp4-media-pipeline may amend too) — Mitigation: keep each edit a self-contained block (new settings block, new DECISIONS and DEPLOY sections, Bicep params appended after the dev sign-in params); the integrator rebases and recounts; the count line is a one-number conflict.
- Hosted, the receipt check almost never runs (the tick ends by 240 s, receipts wait 15 minutes), so a `DeviceNotRegistered` that only shows in a receipt is not seen — Mitigation: ticket-time `DeviceNotRegistered` maps at once; DECISIONS 9 and DEPLOY.md say so; the follow-up `wp7-push-receipts` adds the durable store (Open Decision 1).
- A dead device is never retired, so each row for that user retries that token — Mitigation: the row rule already gives up a row whose devices are all `unregistered`, and one live device marks it sent; follow-up adds `ct_jobs` DELETE.
- Changing the port from `send` to `send_many` breaks an implementer outside the repo search — Mitigation: `git grep` shows the fake as the only implementer (research §Evidence); mypy in `check.mjs` fails on any missed one.
- A synthetic token literal trips `scripts/secret-scan.mjs` `generic-assignment` — Mitigation: the sample token lives in `SAMPLE_BEARER` and is passed as `access_token=SAMPLE_BEARER` (an identifier, which the rule passes).
- `bicep build` or the Bicep linter warns on the new conditional arrays — Mitigation: mirror the dev sign-in pattern (`main.bicep:565-571`) that already builds clean.
- Flaky database tests or jest under load — Mitigation: the retry rule in Step 6.2, each retry noted.

## Open Decisions (resolve before implementing)

- OD-1 Device retirement and a durable receipt check need a revision (`GRANT DELETE ON devices TO ct_jobs`, a `push_tickets` table) that the "no migration" bound forbids — Recommended: ship this slice without them and open the follow-up `wp7-push-receipts` after wp4-media-pipeline's 0016 lands (research Open Decision 1, option a). This deviates from the brief's "and the device row retired"; the af-gate shows it to David. Impact if deferred: a dead token yields `unregistered` outcomes each time a row targets it; no data or security harm.
- OD-2 Ship an in-process receipt check before the table exists — Recommended: yes (research Open Decision 2); taken in Step 3.3. Impact if deferred: receipts never checked at all, even in compose.
- OD-3 Extend the port with `send_many` — Recommended: yes, replacing `send` (research Open Decision 3); taken in Step 1.1. Impact if deferred: one request per device; "batched" met in name only.
- OD-4 A token not shaped `ExponentPushToken[...]`/`ExpoPushToken[...]` — Recommended: `unregistered` locally, no request (research Open Decision 4); taken in Step 3.3. Impact if deferred: relies on unverified Expo behaviour for malformed tokens.
- OD-5 Names: env `COTRAINING_PUSH_SENDER` (`expo` is on) and `COTRAINING_EXPO_ACCESS_TOKEN`; Bicep `pushSender` (`'off'`|`'expo'`) and `expoAccessTokenSecretName` (`''`); suggested vault name `expo-access-token` — Recommended: as listed (research Open Decision 5). Impact if deferred: none; a rename later touches docs and Bicep.
- OD-6 Content: body only, `data: {kind}`, `sound: "default"` unless silent, `priority: "high"`, no title — Recommended: as listed (research Open Decision 6). Impact if deferred: a title is a copy decision for a later slice.
- OD-7 Amend the D6 line in the worktree's `CLAUDE.md:79` here, though the brief names only `services/api/AGENTS.md` — Recommended: yes, one sentence citing D12, because a project rule that still forbids the adapter would contradict the code (CLAUDE.md rule 7); a parallel slice's amendment is a rebase merge. Impact if deferred: the repo's own rule says the shipped adapter is forbidden.

## Out of Scope

- A migration: `ct_jobs` DELETE on `devices` and a `push_tickets` table — Reason: the brief's "No migration" bound; follow-up `wp7-push-receipts` (OD-1).
- Turning the switch on, creating the Expo token or the vault secret, or deploying — Reason: David's actions; no deploy, az, gh or eas call (bounds; A10).
- `apps/` (the mobile push client, token registration) — Reason: bounds; the parallel slice wp7-push-client owns it.
- `scripts/spikes/` and `scripts/hosting-secrets.ps1` (an `-ExpoToken` option) — Reason: bounds for spikes; the token is optional and one `az keyvault secret set` David types is enough, so the script stays as it is.
- An HTTP transport for the PostHog analytics adapter — Reason: a separate slice; the analytics config keeps no transport.
- Retry-After header handling on 429 — Reason: Expo's page names no header (research, unverified); the drainer's backoff already spaces retries.
- Real users — Reason: still wait for C1 to C4 (D12).
