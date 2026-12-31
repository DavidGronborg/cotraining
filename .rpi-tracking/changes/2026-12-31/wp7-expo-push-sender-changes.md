<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp7-expo-push-sender | agent: implement:wp7-expo-push-sender -->
# Changes: wp7-expo-push-sender (production PushSender for the Expo push service)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, `/wf-wave` run wf-wave-wp7-expo-push-sender; nobody to pause for)

Repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp7-expo-push-sender`, branch `run/wp7-expo-push-sender` at 232603f. Commands come from the worktree's `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`). The Agent tool was not available; every phase ran in this context.

## Summary

Adds `ExpoPushSender` (`services/api/cotraining/adapters/push/`): stdlib HTTPS (`urllib.request` in `asyncio.to_thread`, https only, a timeout on every request) to Expo's send and getReceipts endpoints, one request per outbox row's devices chunked at `push_batch_max`, the optional access token as a Bearer header only, never logged or in a repr or error. Expo tickets, receipts and HTTP statuses map onto the outbox outcomes (`DeviceNotRegistered` -> `unregistered`; `MessageRateExceeded`, 429, 5xx -> `retryable`; other ticket errors -> new `PushOutcome.rejected` -> `sender_error`; other HTTP or unreadable bodies raise -> `sender_error`). The port became `PushSender.send_many`, and a `PushReceiptCheck` port gives the tick an in-process receipt check after the drain. `composition.build_push_sender` gives the tick its sender only when `COTRAINING_PUSH_SENDER=expo`: off by default, and compose stays idle. The Bicep change adds only the `pushSender` switch and the optional `expoAccessTokenSecretName` reference to the tick job's env and secret names, and `infra/verify.mjs` guards both. Docs: `docs/DEPLOY.md` "Push delivery (D12)", `docs/DECISIONS.md` "W14c decisions", `services/api/AGENTS.md`, `infra/AGENTS.md`, and the D12 amendment in `CLAUDE.md`. No migration, no new dependency. Device-row retirement is deferred (plan OD-1): it needs a migration the bounds forbid.

## Changes

### Added

- `services/api/cotraining/adapters/push/__init__.py`: package docstring (D12, the switch, never logs).
- `services/api/cotraining/adapters/push/transport.py`: `TransportResponse` (repr names the status only), `Transport` type, `UrllibTransport` (https only, timeout, HTTP error status returned, injectable opener).
- `services/api/cotraining/adapters/push/config.py`: `PUSH_SENDER_ENV` (`COTRAINING_PUSH_SENDER`; `expo` is on), `EXPO_ACCESS_ENV` (`COTRAINING_EXPO_ACCESS_TOKEN`), `push_sender_enabled`, `access_token_from`.
- `services/api/cotraining/adapters/push/expo.py`: `ExpoPushSender` (`send_many`, `check_receipts`), `PushSenderError` (fixed phrases), `is_expo_token`, the mapping.
- `services/api/tests/push/__init__.py`, `tests/push/test_expo.py` (batching, mapping, HTTP statuses, malformed tokens, content and silent, headers, no-leak, receipts), `tests/push/test_transport.py` (fake opener), `tests/push/test_config.py` (switch, token, `build_push_sender` reads only the switch when off).

### Modified

- `services/api/cotraining/app/ports.py`: `PushOutcome.rejected`; `PushSender.send_many` replaces `send`; `PushReceiptReport`, `PushReceiptCheck`.
- `services/api/cotraining/app/outbox.py`: `_send_all` (one `send_many` per row; a raise or a wrong count is all `None`); `rejected` counts as `sender_error`; module docstring for D12.
- `services/api/cotraining/composition.py`: `build_push_sender(settings, environ)` (lazy imports, reads only the switch when off); `build_outbox_drainer` docstring.
- `services/api/cotraining/jobs/tick.py`: `DRAIN_OFF` text; `_check_receipts`; `receipts` on `beat_loop` and `run_tick`; `main` wires `build_push_sender` into the drainer and the receipt check; docstring.
- `services/api/cotraining/settings.py`: five `push_*` settings (W14c block).
- `services/api/tests/fakes.py`: `RecordingPushSender.send_many` and `calls`.
- `services/api/tests/app/test_outbox_drain.py`: four tests (one call per row; rejected; rejected+unregistered; rejected+delivered).
- `services/api/tests/test_tick.py`: receipt-step tests, `main` wiring with the switch off and on; the existing `main` test's stub takes `receipts`.
- `services/api/tests/test_settings.py`: five `EXPECTED` entries, count 103 -> 108.
- `infra/main.bicep`: params `pushSender` (`@allowed` off|expo, default off) and `expoAccessTokenSecretName`; `tickSecretNames`; `tickEnv` (two conditional entries); comments. No resource block changed.
- `infra/main.dev.bicepparam`: `pushSender = 'off'`, `expoAccessTokenSecretName = ''`, with David's steps as a comment.
- `infra/verify.mjs`: `expoAccessTokenSecretName` in `NAME_ONLY_PARAMS`; `pushSenderProblems` and its run step; seven self-test rows.
- `infra/AGENTS.md`: the "Push sender is off" boundary; the verify command line names the push switch.
- `docs/DEPLOY.md`: section "Push delivery (D12)".
- `docs/DECISIONS.md`: section "W14c decisions (slice wp7-expo-push-sender, 2026-12-31)", decisions 1 to 10.
- `services/api/AGENTS.md`: `cotraining.app` ports bullet, a new `cotraining.adapters.push` module bullet, the tick bullet, the D6 bullet (D12), the Outbox bullet (Expo mapping, no device retirement yet), the Triggers bullet's last sentence.
- `CLAUDE.md`: the D6 bounds line gains the D12 amendment (plan OD-7).
- `services/api/tools/scan_allowlist.py`: two `ALLOWED_SITES` entries for `1000` (`adapters/auth/ids.py` milliseconds per second, `adapters/db/stats.py` the replay page size), which became a settings default with `push_receipt_ids_max`.

### Removed

- None.

## Validation

### Characterisation (before Step 1.3)

- `uv run pytest tests/app/test_outbox_drain.py tests/app/test_outbox.py tests/test_tick.py` on the original port and fake: 100 passed. After Steps 1.2 and 1.3 (fake and drainer changed, no new test): 100 passed, the same count.

### Phase 1: Port, fake and drainer

- `uv run pytest tests/app`: pass.
- `uv run mypy`: pass (`Success: no issues found in 319 source files`, after Phase 4).

### Phase 2: Settings

- `uv run pytest tests/test_settings.py`: pass (with `tests/push`, `tests/test_composition.py`).

### Phase 3: The Expo adapter

- `uv run pytest tests/push tests/test_composition.py tests/test_settings.py`: pass.
- `uv run ruff check`, `uv run ruff format --check`: pass after the minor fixes listed under Additional or Deviating Changes.

### Phase 4: Wiring into the tick

- `uv run pytest tests/test_tick.py`: pass.

### Phase 5: Infra and docs

- `node infra/verify.mjs --self-test`: every row ok, the seven new push rows included.
- `node infra/verify.mjs`: all checks ok (Bicep CLI 0.43.8; build and build-params 0 diagnostic lines; push sender switch ok; tick job database wiring ok).
- `git grep -n "no adapter exists\|any HTTP client is" -- services/api/AGENTS.md CLAUDE.md`: one hit, line 28, the analytics bullet ("no transport exists, because any HTTP client is gated I/O under D6"). It describes the PostHog adapter, which the plan keeps out of scope; left as it is and listed below.

### Phase 6: Negative controls (Step 6.1)

Each was planted, run red, then restored from a byte copy and confirmed identical with `cmp`:

- (a) `outbox.py` without `or PushOutcome.rejected in outcomes`: `test_a_rejected_device_is_a_sender_error_retry` and `test_rejected_and_unregistered_is_a_sender_error_not_a_give_up` FAILED.
- (b) `expo.py` mapping `DeviceNotRegistered` to `rejected`: `test_each_ticket_error_maps_to_one_outcome[DeviceNotRegistered-unregistered]` and `test_outcomes_keep_the_message_order` FAILED.
- (c) the access token in `ExpoPushSender.__repr__`: `test_neither_the_access_token_nor_a_body_leaks` and `test_with_the_switch_on_the_expo_sender_is_built` FAILED.
- (d) `param pushSender string = 'expo'` in `main.bicep`: `node infra/verify.mjs` printed `PUSH-SENDER main.bicep: param pushSender must default to 'off'` and `1 check(s) failed`.

### Phase 6: Project-wide validation (Step 6.2)

- `node scripts/check.mjs` with the slice staged, run 1: exit 1, secret scan (two `generic-assignment` findings on names, fixed; see Additional or Deviating Changes).
- run 2: exit 1, pytest 1 failed / 2615 passed: `tests/test_scan.py::test_the_real_tree_is_clean` (LIT001 on `1000`, fixed with two allowlist sites).
- run 3: exit 1, everything green through pytest (2616 passed in 1720 s), scan, contracts, mobile lint and typecheck; mobile test 3 failed / 1667 passed, each `Exceeded timeout of 5000 ms` (`PactTermsScreen`, `RecapScreen`, `RescueScreen`; no file under `apps/` is touched), with the parallel W14 slices loading the machine. Retry 1 under the brief's jest-timeout rule: `npm test -w @cotraining/mobile` alone, 106 suites / 1670 passed.
- run 4: exit 1, secret scan: this changes log quoted run 1's two flagged strings verbatim; reworded.
- run 5: exit 1, pytest 1 failed / 2615 passed: `tests/db/test_migration.py::test_downgrade_drops_the_roles_nothing_else_uses` (the shared Postgres's `ct_*` roles, `ct_owner` among them, were changed by another checkout between the read and the assertion: the parallel W14 slices share the server; this slice changes no SQL, and the test passed in run 3). Retry 2 under the brief's `tests/db`/`ct_owner` rule: `uv run pytest tests/db/test_migration.py` alone passed.
- run 6: **exit 0**, `check: all 18 steps ok (--fast)`: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (2616 passed), scan, contracts, mobile lint, typecheck and test (1670 passed), web lint, typecheck, test and build.

Retries under the brief's rule: 2 (run 3's jest timeouts, run 5's shared-database role race). Runs 1, 2 and 4 failed on this slice's own text and were fixed, not retried.

- `git diff --stat -- services/api/pyproject.toml services/api/uv.lock`: empty (no new dependency).
- `git status --short -- services/api/alembic apps scripts/spikes`: empty (no migration, no app or spike edit).

### Manual verification (pending human)

- A real push reaches David's own device. How to verify: David, after landing and only on his decision, optionally creates the token, sets `pushSender = 'expo'`, deploys, enrols his device with a synthetic tester account and triggers a nudge; he reads `tick: outbox sent=1` in the tick log and sees the push. Status: **pending human verification**.
- The `docs/DEPLOY.md` steps are complete and correct for David. How to verify: David reads "Push delivery (D12)" before he deploys. Status: **pending human verification**.
- `docs/DECISIONS.md` W14c section holds the ten decisions (Step 5.6's validation is a read). Status: **pending human verification** (written; Review reads it).

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `ports.py`: `rejected`, `send_many`, `PushReceiptReport`, `PushReceiptCheck` |
| Step 1.2 | `[x]` | `tests/fakes.py` `RecordingPushSender.send_many`, `calls` |
| Step 1.3 | `[x]` | `outbox.py` `_send_all`, the `rejected` rule, docstring |
| Step 1.4 | `[x]` | four tests in `tests/app/test_outbox_drain.py` |
| Step 2.1 | `[x]` | five `push_*` settings |
| Step 2.2 | `[x]` | `tests/test_settings.py` entries and count 108 |
| Step 3.1 | `[x]` | `adapters/push/transport.py` |
| Step 3.2 | `[x]` | `adapters/push/config.py` |
| Step 3.3 | `[x]` | `adapters/push/expo.py` |
| Step 3.4 | `[x]` | `tests/push/__init__.py`, `tests/push/test_expo.py` |
| Step 3.5 | `[x]` | `tests/push/test_transport.py`, `tests/push/test_config.py`, `adapters/push/__init__.py` |
| Step 4.1 | `[x]` | `composition.build_push_sender` |
| Step 4.2 | `[x]` | `jobs/tick.py` |
| Step 4.3 | `[x]` | four tests in `tests/test_tick.py` |
| Step 5.1 | `[x]` | `infra/main.bicep` |
| Step 5.2 | `[x]` | `infra/main.dev.bicepparam` |
| Step 5.3 | `[x]` | `infra/verify.mjs` |
| Step 5.4 | `[x]` | `infra/AGENTS.md`, `docs/DEPLOY.md` |
| Step 5.5 | `[x]` | `services/api/AGENTS.md`, `CLAUDE.md` |
| Step 5.6 | `[x]` | `docs/DECISIONS.md` W14c section |
| Step 6.1 | `[x]` | four negative controls red, restored |
| Step 6.2 | `[x]` | `node scripts/check.mjs`, see Validation |
| Step 6.3 | `[x]` | minor ruff fixes inline (below) |
| Step 6.4 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- `OutboxDrainer._send_all` also treats a sender answer of the wrong length as all `None` (a `sender_error`).
  - Reason: `send_many`'s contract is one outcome per message; a short answer would otherwise make the row rule read a partial list. Small, defensive, no vocabulary change.
  - Trace: Step 1.3.
- `tests/test_tick.py::test_main_wires_no_drainer_and_no_planner_without_a_database`: its `run_tick` stub gained the `receipts` parameter and the test unsets `COTRAINING_PUSH_SENDER`.
  - Reason: `main` now passes `receipts=`; the stub would raise `TypeError` otherwise. The assertion keeps its meaning (everything `None` without configuration).
  - Trace: Step 4.2/4.3.
- `cotraining/jobs/tick.py` docstring: W12a's "Nothing is sent (D6)" in the reminder paragraph became "the drain sends them when it has a sender".
  - Reason: the sentence would contradict the wiring this slice adds (CLAUDE.md rule: docs ship with code).
  - Trace: Step 4.2 (the docstring update).
- `infra/AGENTS.md`: the `node infra/verify.mjs` command comment names the new "push sender switch" check.
  - Reason: the comment lists every check verify runs.
  - Trace: Step 5.4.
- `pushSenderProblems` also refuses a `pushSender` value other than `off` or `expo` in the parameter file (the plan's text lists it; one more self-test row than the plan's five, plus the name-only row: seven in all).
  - Reason: Step 5.3 names the rule; each rule got a row.
  - Trace: Step 5.3.
- Ruff minor fixes: `# noqa: S310` on the `urllib.request.Request` line, with the https check right above it; test messages with literal device addresses built through a helper `_to(device)` (S106 on a `token=` literal keyword); one docstring line rewrapped (E501). HTTP status codes are `http.HTTPStatus` members, because `200` and `500` are settings defaults the literal scan (LIT001) would flag in `cotraining/`.
  - Trace: Step 6.3.
- Check run 1 (`node scripts/check.mjs`, exit 1): the secret scan's `generic-assignment` rule flagged the env-name constant in `config.py` (then named `ACCESS_TOKEN_ENV`: a name holding `token` assigned an 8+ character literal) and the DEPLOY step that showed the token-name parameter assigned its vault name in `name = 'value'` form (`docs/DEPLOY.md:70`). Neither was a credential. Fixed without an allowlist entry: the constant is now `EXPO_ACCESS_ENV` (its ruff `S105` waiver went with it), and the DEPLOY step says "set `expoAccessTokenSecretName` to that vault name, `expo-access-token`".
  - Trace: Step 6.2/6.3 (minor).
- Check run 2 (exit 1, pytest 1 failed, 2615 passed): `tests/test_scan.py::test_the_real_tree_is_clean`. The new default `push_receipt_ids_max = 1000` made two existing, unrelated `1000` literals LIT001 findings (`cotraining/adapters/auth/ids.py:23` `_MS_PER_SECOND`, `cotraining/adapters/db/stats.py:151` `_REPLAY_PAGE`). Fixed with two `ALLOWED_SITES` entries in `tools/scan_allowlist.py`, the file's own mechanism for "a number that is not a rule", each with its reason; the setting stays the one home of Expo's limit as the plan asks. The plan did not foresee it (it checked only `100`, which `chat/model.py` already allows).
  - Trace: Step 2.1 / 6.3.
- Not changed, noted for Review: `services/api/AGENTS.md:28` (analytics: "any HTTP client is gated I/O under D6") and `cotraining/app/planning/tick.py:20` ("no `PushSender` exists before the WP4 gate (D6)") still carry pre-D12 wording. The plan lists the analytics transport and `planning/tick.py` as out of scope or read-only, so they were left; a one-line doc follow-up can align them.
- Plan OD-1 is carried as written: the device row is not retired (no `ct_jobs` DELETE on `devices`, no migration allowed). This deviates from the brief's "and the device row retired"; DECISIONS W14c 9 marks it **VERIFY (David)**.

## Blockers

None. Plan OD-1 (no device-row retirement without a migration) is carried as the plan decided it and goes to the gate as a VERIFY for David, not as a blocker.

## Release Summary

26 files: 8 added (4 under `services/api/cotraining/adapters/push/`, 4 under `services/api/tests/push/` counting `__init__.py`), 18 modified, none removed; plus this log. No migration, no new dependency, no change under `apps/` or `scripts/spikes/`, no deploy, az, gh or eas call, no network in tests.

Operator notes (David): push stays off until `pushSender = 'expo'` is set in `infra/main.dev.bicepparam` and deployed; the access token is optional (`az keyvault secret set ... --name expo-access-token`, then `expoAccessTokenSecretName`). Hosted, the receipt check is mostly inert (240 s tick, 15-minute receipts), and a dead device's row is not deleted until the follow-up `wp7-push-receipts`. Messages queued while the switch is off go out when it is switched on, however old. Real users still wait for C1 to C4 (D12). Merge-time conflicts are likely on the shared lines named in the plan's Risks (`tests/test_settings.py` count, `settings.py`, `main.bicep`, `verify.mjs`, `DEPLOY.md`, `DECISIONS.md`, `services/api/AGENTS.md`, `CLAUDE.md` D6 line) with the parallel W14 slices.
