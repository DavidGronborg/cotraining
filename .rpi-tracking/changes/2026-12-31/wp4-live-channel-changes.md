<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-live-channel | agent: implement:wp4-live-channel -->
# Changes: wp4-live-channel (WP4, E4-6: the `/v1/live` WebSocket channel)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-live-channel-plan.md`
**Related research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-research.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT `autonomy: pause` governs the gates after this stage, not pauses inside it)
**Worktree:** `C:/dev/af-wt/wp4-live-channel` (repository `C:/dev/cotraining`, branch `run/wp4-live-channel`, base `232603f`). Commands taken from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`.

## Summary

Built the authenticated live channel `/v1/live` as the plan specified: one Postgres channel `ct_live` fed by `pg_notify` from `run_command` (between the projection and the commit, through a new `UnitOfWork.notify` port method, so a rolled-back command publishes nothing and the tick publishes as `ct_jobs` with no extra code), one `LISTEN` connection per replica (`PgListener`, opened on the first socket and closed on the last, probe and reconnect, `resync` on a gap), an in-process `LiveHub` (per-user cap with evict-oldest, topic fan-out, access re-check on block, leave, pact end and erasure), a transport-free per-socket protocol (first-frame auth within 5 s, token expiry close, frame size, rate, idle, subscription cap, the one byte-identical `not_found` frame), a closed allow-listed event-to-frame table (`session.state {session_id, pact_id, status}` only; ids normalised as UUIDs, status from the event type, so no `fire_at` or blob URL can reach a frame), seven new `Settings` proposals, `ws_max_size` at uvicorn, the frame IDOR matrix, a WebSocket-route enumeration guard, a database twin and a real-uvicorn test. The S-2 echo is untouched. No migration, trigger, grant change or dependency. `services/api/AGENTS.md`, the OpenAPI `description` (regenerated `openapi.json`) and a "W14e decisions" section in `docs/DECISIONS.md` ship with it.

**Rework 2 (review `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-review.md`):** all three majors and all seven minors are fixed. The access re-check fails closed: a connection whose read raises is closed with 1013 and the rest of the signal is still re-checked. `subscribe` closes a user who is no longer open. The library 1009 test is told from the app's by its close reason, with a control server. The listener-reconnect test kills by backend pid. The rollback tests prove themselves with a marker and a fake-level test. The IDOR rows all check that nothing is received, and the session-path negative control was run. The S-2 runbook sentence is corrected. See `## Rework 2`.

## Changes

### Added

- `services/api/cotraining/app/live/__init__.py` — the package: the hint channel, REST is the truth
- `services/api/cotraining/app/live/signals.py` — pure: the closed event-to-signal table (`LiveSignal`, `AccessSignal`), `encode`/`decode` of the `ct_live` payload, `split_for_payload` (below the 8000-byte cap), `publish`
- `services/api/cotraining/app/live/access.py` — `LiveAccess`: `can_follow_pact`, `session_pact` (block-aware, mirroring chat's `_access`), `user_open`
- `services/api/cotraining/app/live/hub.py` — `LiveHub`: registry per user, evict-oldest (4409), topics, one worker task in arrival order, fan-out once per connection, terminal-status drop, access re-check, `resync`, `dropped` counter; the close codes and server frames
- `services/api/cotraining/app/live/protocol.py` — `LiveSocket` protocol, `LiveConnection` (first-frame auth, expiry, one ordered outbox and writer, limits, frame dispatch)
- `services/api/cotraining/adapters/db/listen.py` — `PgListener` (`NotificationSource` over the asyncpg driver connection's `add_listener`, probe and reconnect every `ws_listen_retry_seconds`, `on_gap`)
- `services/api/cotraining/http/live.py` — the `/v1/live` route (1013 before accept without container or hub), `StarletteSocket`, the token check passed in as a callable
- `services/api/tests/app/live_support.py` — `LiveWorld` (CheckInWorld + bus + hub + erasure), `FakeSocket`, `Cast`/`cast_of`, `connect`, `subscribe`, `start_first`, `FAST`/`SHORT` settings
- `services/api/tests/app/test_live_signals.py` — the table, allow-list, unmapped types, size bound, split, `decode` of garbage (82 cases)
- `services/api/tests/app/test_live_hub.py` — access, auth, frames, terminal drop, rollback, block, erasure, leave, resync, malformed payloads, unsubscribe, `moment.ack`, protocol violations, size, rate, idle, subscription cap, eviction (48 cases)
- `services/api/tests/http/test_live.py` — the route over `TestClient`: 1013 twice, not in the schema, auth, refused tokens (bad, admin, header-only), erased user, binary and oversize, a session started over HTTP, a refused command, eviction
- `services/api/tests/http/test_live_idor.py` — the frame IDOR matrix
- `services/api/tests/http/test_websocket_routes.py` — every WebSocket route is `/v1/live` or `/spike/s2/ws`, with its own negative control
- `services/api/tests/http/test_live_uvicorn.py` — real uvicorn on loopback: auth, subscribe, a committed frame, the library-level 1009, the S-2 echo beside it
- `services/api/tests/db/test_live_notify.py` — real Postgres: the asyncpg probe, commit-only delivery as `ct_api` and `ct_jobs`, nothing after a rollback, a notification waits for the commit, the split access signal, the listener's reconnect and gap

### Modified

- `docs/spikes/S-2.md` — (rework 2, F-m7) the runbook's `ws_max_size` sentence: `cotraining.entrypoints` now passes 2048
- (rework 2) `services/api/cotraining/app/live/hub.py`, `tests/app/test_live_hub.py`, `tests/app/test_events.py`, `tests/http/test_live_uvicorn.py`, `tests/http/test_live_idor.py`, `tests/db/test_live_notify.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` — see `## Rework 2`
- `services/api/cotraining/settings.py` — the "Live channel (W14e)" group: seven proposal keys
- `services/api/cotraining/app/ports.py` — `UnitOfWork.notify` (appended after `rollback`), `NotificationSource` port (appended at the end), `Callable` import
- `services/api/cotraining/app/events.py` — `await publish(uow, event)` between `project(...)` and `uow.commit()`; `_HandlerView.notify` refuses with `EventCountError`; docstrings
- `services/api/cotraining/adapters/db/uow.py` — `SqlUnitOfWork.notify` (`SELECT pg_notify(:channel, :payload)` on the unit's connection); docstring
- `services/api/cotraining/adapters/auth/jwt_tokens.py` — `verify_with_expiry`; `_verify` also returns `exp` (`verify` and `verify_admin` unchanged in behaviour)
- `services/api/cotraining/composition.py` — `Container.live: LiveHub | None = None` (appended); `build_container` builds it over `PgListener(engine, settings)` and `LiveAccess`
- `services/api/cotraining/entrypoints.py` — `ws_max_size=DEFAULTS.ws_max_frame_bytes` on `uvicorn.run`
- `services/api/cotraining/http/__init__.py` — `include_router(live.router)` after `spike_s2.router`; `LIVE_NOTE` as the app `description`; module docstring
- `services/api/tests/fakes.py` — `FakeUnitOfWork(live=...)`: `notify` queues, `commit` flushes to the bus, `rollback` clears; `FakeLiveBus`; `FakeNotificationSource` (thread-safe delivery onto the starting loop, `drop()`)
- `services/api/tests/app/test_events.py` — five publish-hook tests (order append-notify-commit, unmapped type, rollback, failed commit, handler `notify` refused)
- `services/api/tests/auth/test_jwt_tokens.py` — two `verify_with_expiry` tests
- `services/api/tests/http/conftest.py` — `container_for` passes `live=getattr(world, "live_hub", None)`
- `services/api/tests/test_settings.py` — the seven keys in `EXPECTED`, the count 103 to 110 and its comment
- `services/api/tests/test_entrypoints.py` — asserts the `ws_max_size` kwarg
- `services/api/AGENTS.md` — overview sentence (line 5), the D6 bullet (line 31) records D12, a new "## Live channel" section
- `docs/DECISIONS.md` — "## W14e decisions (slice wp4-live-channel, 2026-12-31)", 16 items, above "## David's decisions"
- `packages/contracts/openapi.json` — regenerated by `npm run generate -w @cotraining/contracts` (`info.description` only; `src/schema.d.ts` unchanged)

### Removed

- none

## Validation

Characterisation first (before Step 2.2 touched `run_command`): `uv run --directory services/api pytest -q tests/app/test_events.py tests/http/test_spike_s2.py tests/http/test_spike_s2_uvicorn.py tests/test_openapi_auth.py tests/http/test_erasure_access.py` — pass (55). The same files stay green, unchanged, after the slice (they run inside the full suite below; `test_events.py` gained five tests and kept its ten).

### Phase 1: Settings, ports and the pure signal table

- `uv run pytest tests/test_settings.py` — pass (119)
- `uv run pytest tests/app/test_live_signals.py` — red first (collection error: `cotraining.app.live.signals` did not exist), then pass (82)
- `uv run pytest tests/app/test_events.py` — pass (15)

### Phase 2: The publish hook and the database adapter

- Step 2.4 probe first: `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_live_notify.py` — pass (8, probe included): SQLAlchemy's raw connection is asyncpg's and `add_listener` fires; the adapter design holds
- `uv run mypy` — pass

### Phase 3: Access, hub, protocol and route

- `uv run pytest tests/auth/test_jwt_tokens.py` — pass (15)
- `uv run pytest tests/app/test_live_hub.py` — pass (48); first run failed one case (token expiry and idle both 1 s raced: 4408 before 4401), fixed by giving the timeout tests their own `SHORT` world and leaving the others on the 5 s and 75 s defaults
- `uv run pytest tests/http/test_live.py` — pass (12)
- `uv run pytest tests/test_entrypoints.py` — pass

### Phase 4: IDOR matrix, enumeration, database twin, real uvicorn

- `uv run pytest tests/http/test_live_idor.py` — pass (8)
- Negative control (Step 4.1): `LiveAccess.can_follow_pact` made to return `True` — 7 of 8 IDOR rows failed; reverted by the inverse edit (the file is new, so `git checkout --` cannot restore it) and the rows re-run green
- Negative control (Testing): `FakeUnitOfWork.notify` made to publish at once instead of on commit — `test_a_commit_that_fails_publishes_nothing` failed; reverted, `cmp` against the saved copy identical
- `uv run pytest tests/http/test_websocket_routes.py` — first run failed: FastAPI 0.168 wraps included routers (`_IncludedRouter.original_router`), so a flat walk found no WebSocket route; walked recursively as `tests/http/test_pact_membership.py` does, then pass (2, the in-test negative control included)
- `uv run pytest tests/http/test_live_uvicorn.py tests/http/test_spike_s2.py tests/http/test_spike_s2_uvicorn.py tests/test_entrypoints.py` — pass
- `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_live_notify.py` — pass (8)

### Phase 5: Docs and the OpenAPI note

- `grep -c "v1/live" services/api/AGENTS.md` — 4
- `npm run generate -w @cotraining/contracts` — wrote `openapi.json` (one line: `info.description`)
- `grep -n "W14e decisions" docs/DECISIONS.md` — line 1121

### Phase 6: Project-wide validation

- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run python -m tools.scan` — pass (scan clean: no settings default written as a literal; the halving in `split_for_payload` uses `>> 1`)
- Bounds (Step 6.4): `git diff --cached --name-only main -- apps infra scripts/spikes services/api/alembic services/api/uv.lock services/api/pyproject.toml services/api/cotraining/http/spike_s2.py` — empty
- `node scripts/check.mjs` with the slice staged (`git add -A services/api docs packages/contracts`), run 1 — **fail** in pytest only: `1 failed, 2728 passed in 1745.87s`. The failure was this slice's, not the task's known flake class: `tests/http/test_live_idor.py::test_a_follow_dropped_by_a_block_receives_no_later_frame` passed every assertion and then raised `concurrent.futures.CancelledError` in the `TestClient` socket's `__exit__`. Cause: `LiveHub.unregister` and `PgListener.stop` awaited the cancelled worker under `contextlib.suppress(asyncio.CancelledError)`, which also swallowed a cancellation aimed at the serving task itself (`TestClient` cancels the session's scope right after its disconnect; under load the cancel landed inside that await), so anyio's cancel scope saw an unmatched cancellation and the session's task ended cancelled. Fix: `await asyncio.wait({worker})` (it neither re-raises the worker's cancellation nor swallows the caller's), the same in `PgListener.stop`, and `LiveConnection.serve` unregisters under `asyncio.shield` so a cancelled serve still leaves the registry consistent. The live test files then passed three and two times in a row, and `tests/db/test_live_notify.py` again (8)
- `node scripts/check.mjs` with the slice staged, run 2 — **pass**: `check: all 18 steps ok (--fast)`; pytest `2729 passed in 1028.97s` with the compose Postgres up (the database tests ran, none skipped), scan, contracts (stale-client check), mobile lint, typecheck and test, web lint, typecheck, test and build all ok. No retry under the task's flake rule was needed (run 1's failure was this slice's own and was fixed, not retried)

### Rework 2: validation

- `uv run pytest -q tests/app/test_live_hub.py`: pass. `tests/app/test_events.py`: pass. `tests/http/test_live_uvicorn.py`: pass (4). `tests/http/test_live_idor.py`: pass (8). `COTRAINING_REQUIRE_DB=1 uv run pytest -q tests/db/test_live_notify.py`: pass (8).
- Negative controls, each restored and checked byte for byte: the hub re-check (round 1's `hub.py` makes the four new hub tests fail), `FakeUnitOfWork.rollback` without its clear (the new rollback test fails), and `session_pact` without `can_see_session` (the unlocked-week IDOR row fails). The library-cap control is committed as its own test.
- `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy cotraining tests`: pass (323 source files).
- `node scripts/check.mjs` with the slice staged (`git add` of the nine rework files on top of round 1's staged slice):
  - run 1: **fail**, pytest `2 failed, 2742 passed`. The failures were `tests/db/test_migration.py::test_downgrade_drops_the_roles_nothing_else_uses` and `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner`. In both, the cluster-wide `ct_*` roles, `ct_owner` among them, were missing after the downgrade. These are tests/db only, on roles that the parallel wave's database runs share on one Postgres cluster. Both tests passed when run alone right after (`2 passed`). Treated as the task's tests/db `ct_owner` flake class. Retry 1.
  - run 2 (retry 1): **fail**, pytest `1 failed, 2734 passed`, `test_downgrade_drops_the_roles_nothing_else_uses` again with the same missing `ct_*` roles. Retry 2.
  - run 3 (retry 2): **pass**: `2735 passed in 736.81s`, `check: all 18 steps ok (--fast)`, exit 0.
  - None of the slice's files touch migrations or roles.

### Manual verification (pending human)

- The channel on the hosted dev environment with synthetic testers: the ingress idle timeout against `ws_idle_seconds`, the listener surviving scale-out and a revision swap, the B1ms `max_connections` with one extra listener per replica, `ws-survives-2h` — How to verify: a hosted run after David deploys (this slice deploys nothing) — Status: **pending human verification**
- `services/api/AGENTS.md` "Live channel" and the W14e DECISIONS section read correctly against `cotraining/app/live/` — How to verify: the reviewer reads both beside the code — Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-31/wp4-live-channel-review.md` (Needs Rework: 3 major, 7 minor) and its findings log. Every major and minor finding was addressed. The NOTE rows and the lower-confidence notes are not on the work list and were left as they are. The plan and the review log are unchanged.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT23) | `services/api/cotraining/app/live/hub.py`, `services/api/tests/app/test_live_hub.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` | `_recheck` now checks each connection in `_recheck_one` under its own `try`. On any exception that connection loses every topic, is closed with `CLOSE_UNAVAILABLE` (1013, so the client reconnects and re-reads over HTTP), and is counted in `dropped` as `recheck:<class>`. The loop then goes on to the signal's other connections. New tests: `test_a_recheck_whose_read_fails_closes_every_named_connection` (parametrized on `user_open` and `can_follow_pact` raising; three sockets of both members are all closed, no follower is left, the count is 3) and `test_a_recheck_failure_leaves_the_signals_other_users_alone`. Negative control: with round 1's `hub.py` restored from the index, all four new hub tests fail (timeouts). The edited file was then copied back and checked byte for byte with `cmp`. |
| F-m1 (RT2) | as F-M1 | Fixed by the same change: the loop no longer stops at the first connection that raises, and the two tests above cover a failing access read during a block signal. |
| F-M2 (RT8) | `services/api/tests/http/test_live_uvicorn.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` | A probe showed that websockets 15 under uvicorn closes with `1009` and the reason `frame exceeds limit of 2048 bytes`, while `LiveConnection`'s own 1009 has an empty reason. The library test now asserts that reason. The new control `test_without_ws_max_size_the_app_closes_1009_itself` runs a server at the library's 16 MiB default and gets `(1009, "")`, so the library assertion fails without `ws_max_size`. The fixture was refactored into an `_serve(ws_max_size)` context manager. |
| F-M3 (RT9) | `services/api/tests/db/test_live_notify.py` | The reconnect test now terminates the listener's own backend by pid (`listener._driver.get_server_pid()`, which is synchronous on asyncpg) with `pg_terminate_backend(:pid)` and asserts that it returned true. It no longer matches `query LIKE 'LISTEN%'`. |
| F-m2 (RT24) | `services/api/cotraining/app/live/hub.py`, `services/api/tests/app/test_live_hub.py`, docs as F-M1 | `subscribe` asks `user_open` first, under the serial lock. When the user is no longer open it forgets the connection's topics, closes it with `CLOSE_AUTH` and returns `NOT_FOUND`, which is never sent because `push` after `close` is ignored. New test: `test_an_erasure_the_hub_missed_closes_the_socket_at_subscribe`. It fails with round 1's `hub.py`, as shown by the F-M1 control. |
| F-m3 (RT10) | `services/api/tests/app/test_events.py` | New `test_a_rollback_clears_the_pending_notifications`. The first commit fails after `notify`, `run_command` rolls back, and a later commit of the same unit publishes nothing. Negative control: with `self.notified = []` removed from `FakeUnitOfWork.rollback`, the test fails. `tests/fakes.py` was restored from a copy, and `git hash-object` equals the dirty-at-start hash `9d0141e0`. |
| F-m4 (RT11) | `services/api/tests/db/test_live_notify.py` | The rollback test now commits a marker notification afterwards and asserts that it is the next payload (commit order), not that nothing arrived within a 0.5 s window. |
| F-m5 (RT12) | none (a control run) | Negative control on the session path: `LiveAccess.session_pact`'s `can_see_session` check was replaced by `if False:`, and `test_the_partner_is_refused_a_session_of_an_unlocked_week` failed at `_assert_refused_like_a_random_id`. `access.py` was restored from a copy and checked by `git hash-object`: before, after and the dirty-at-start hash are all `7636da0d` (this also answers RT14's unverified revert). |
| F-m6 (RT13) | `services/api/tests/http/test_live_idor.py` | Each non-outsider row now checks that nothing is received after the victims' frame. Block (both people) and leave use `_receives_nothing`. The unlocked-week row checks that the owner receives the frame and the partner only the `resync` marker. The member-of-another-pact row uses `_receives_nothing_but_the_victim_does`, with the other pact's member as the victim. In these rows the frame is put on the bus directly, because after a block or a leave, or for an unlocked week, no session can start. The module docstring says so. |
| F-m7 (RT20) | `docs/spikes/S-2.md` | The runbook sentence now says that `cotraining.entrypoints` leaves the two ping settings at their defaults and, since W14e, passes `ws_max_size` = `ws_max_frame_bytes` (2048), which also bounds the S-2 echo, whose own cap of 256 bytes is below it. |

No path that was dirty at the start was restored, reverted or deleted. `tests/fakes.py` and `cotraining/app/live/access.py` were changed only for a negative control and are byte-identical to their state at the start. Nothing here is "stray? — for David".

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `settings.py` W14e group, `tests/test_settings.py` |
| Step 1.2 | `[x]` | `ports.py`: `UnitOfWork.notify`, `NotificationSource` |
| Step 1.3 | `[x]` | `tests/fakes.py`: `FakeUnitOfWork.notify`, `FakeLiveBus`, `FakeNotificationSource`; no other fake implements `UnitOfWork` (fakes.py:1978 is the retention unit) |
| Step 1.4 | `[x]` | `test_live_signals.py` red, then `signals.py` |
| Step 2.1 | `[x]` | `SqlUnitOfWork.notify` |
| Step 2.2 | `[x]` | `run_command` publish hook; `_HandlerView.notify` refuses (see Deviations) |
| Step 2.3 | `[x]` | `adapters/db/listen.py` |
| Step 2.4 | `[x]` | probe passed before the adapter was relied on |
| Step 3.1 | `[x]` | `verify_with_expiry` on `AccessTokenService` (no port declared: see Deviations) |
| Step 3.2 | `[x]` | `app/live/access.py` |
| Step 3.3 | `[x]` | `app/live/protocol.py` |
| Step 3.4 | `[x]` | `app/live/hub.py` |
| Step 3.5 | `[x]` | `tests/app/live_support.py`, `tests/app/test_live_hub.py` |
| Step 3.6 | `[x]` | `http/live.py`, router include, `Container.live`, `build_container`, `tests/http/test_live.py` |
| Step 3.7 | `[x]` | `entrypoints.py` `ws_max_size`, `tests/test_entrypoints.py` |
| Step 4.1 | `[x]` | `tests/http/test_live_idor.py` and its negative control |
| Step 4.2 | `[x]` | `tests/http/test_websocket_routes.py` (recursive walk) |
| Step 4.3 | `[x]` | `tests/db/test_live_notify.py` |
| Step 4.4 | `[x]` | `tests/http/test_live_uvicorn.py` |
| Step 5.1 | `[x]` | `services/api/AGENTS.md` |
| Step 5.2 | `[x]` | `LIVE_NOTE` description; contracts regenerated |
| Step 5.3 | `[x]` | `docs/DECISIONS.md` W14e section |
| Step 6.1 | `[x]` | `node scripts/check.mjs` with the slice staged (result above) |
| Step 6.2 | `[x]` | ruff E501, UP031, I001 and two mypy errors fixed inline |
| Step 6.3 | `[x]` | nothing beyond minor |
| Step 6.4 | `[x]` | bounds empty, S-2 echo untouched |

## Additional or Deviating Changes

- `_HandlerView` has a `notify` that raises `EventCountError` instead of having no `notify`.
  - Reason: `run_command` passes the view as a `UnitOfWork`; once the protocol has `notify`, mypy strict refuses a view without it. A refusing method mirrors `append`, `commit` and `rollback` and still keeps publishing `run_command`'s alone; the test asserts the refusal (`test_a_handler_may_not_notify`) instead of `hasattr(view, "notify")` being false.
  - Trace: Step 2.2
- `verify_with_expiry` is not declared on a port; the protocol takes an `Authenticate` callable (`token -> (user_id, exp) | None`) that `cotraining.http.live` builds from `Container.access_tokens` and `Container.identity`.
  - Reason: no access-token verification port exists (`Container.access_tokens` is the concrete `AccessTokenService`, `deps.current_user` uses it directly), and `InvalidAccessToken` lives in the adapter, which `cotraining.app` must not import. The callable keeps the app layer free of adapters and frameworks.
  - Trace: Step 3.1, Step 3.3
- `rescue_claimed` maps to status `due` (the new rescue row is due at once), and `session_became_due` publishes nothing.
  - Reason: the plan's status list names six statuses for seven event types; the rescue row's status at its claim is `due` (`CheckInService.rescue` docstring). `session_became_due` is outside the task's start, end, approve list and the plan's six kinds.
  - Trace: Step 1.4
- `split_for_payload` (an access signal naming many pacts is split by pact below the 8000-byte cap) was added.
  - Reason: a `pg_notify` over the cap raises and would roll back the block command itself; the plan's size test assumed short payloads only.
  - Trace: Step 1.4, Step 4.3 (`test_a_large_access_signal_arrives_split_below_the_cap`)
- `entrypoints.py` reads `DEFAULTS.ws_max_frame_bytes` (the module holds no `Settings` instance), and the test compares with `Settings().ws_max_frame_bytes`.
  - Trace: Step 3.7
- The world attribute for the hub is `live_hub`, not `live`: `PactWorld` already has a `live` field (`FakeLiveSessions`), and `container_for` reads `live_hub`.
  - Trace: Step 3.5, Step 3.6
- `subscribe` and the hub worker share one lock, and the hub handles payloads on one worker task in arrival order (so a frame and an access signal never reorder, and a subscribe checked just before a block is re-checked by it).
  - Reason: without it an `await` in a subscribe's access check could interleave with the block's re-check and leave a stale subscription.
  - Trace: Step 3.4
- `unsubscribe` answers `unsubscribed {topic}` whether or not the topic was held, and a malformed id in `subscribe`/`unsubscribe` answers the `not_found` frame (not 1008).
  - Reason: the reply concerns the client's own state, reveals nothing, and keeps one refusal shape for every bad id.
  - Trace: Step 3.3
- Tests use a `FakeSocket` on the test's own loop for the full protocol matrix (`test_live_hub.py`), and `TestClient` for the route and the IDOR matrix, so no test blocks on a frame that might not come.
  - Trace: Step 3.5, Step 3.6, Step 4.1
- Root `CLAUDE.md` and `AGENTS.md` still say "realtime transport stays locked" under D6; this slice changed only `services/api/AGENTS.md`, as the task named. Flagged for David or the integration: the root wording now lags cotraining-D12.
  - Trace: out-of-band (not edited)

- Cancellation handling (found by check run 1, see Validation): the hub's and the listener's shutdown await their own task with `asyncio.wait`, and `serve` shields its unregister.
  - Reason: `contextlib.suppress(asyncio.CancelledError)` around `await worker` swallowed a cancellation aimed at the serving task.
  - Trace: Step 3.4, Step 2.3, Step 6.3 (fixed in place: a two-line change, no plan change)

- (rework 2) The fail-closed re-check closes with `CLOSE_UNAVAILABLE` (1013), not `CLOSE_AUTH`. The review allowed either.
  - Reason: a failed read says nothing about the person's access, so 4401 would read as a sign-out. 1013 tells the client to reconnect, and the reconnect goes through auth and the membership checks again.
  - Trace: review F-M1; DECISIONS W14e items 6 and 7 updated.

## Blockers

None.

## Release Summary

Rework 2 adds `docs/spikes/S-2.md` to the slice (33 files) and changes no operator note except one: a block or erasure signal whose access read fails now closes the affected sockets with 1013 (the client reconnects) instead of leaving them subscribed.

32 files in the slice (15 added, 17 modified, the regenerated `packages/contracts/openapi.json` among the modified), under `services/api/`, `docs/` and `packages/contracts/`; nothing under `apps/`, `infra/`, `scripts/spikes/` or `services/api/alembic/`, and `uv.lock` and `pyproject.toml` unchanged. No migration, no grant change, no new dependency, no environment variable. Operator notes: each API replica opens one extra Postgres connection (`LISTEN ct_live`) while it holds at least one socket, so the B1ms `max_connections` budget is pool + 1 per replica (PATTERNS 8); uvicorn now caps every WebSocket frame at `ws_max_frame_bytes` (2048), below which the S-2 echo's own 256-byte cap still governs. Nothing is deployed; the hosted behaviour is the manual item above. Integration: `tests/test_settings.py`'s count and comment, `Container`, `UnitOfWork`, `_HandlerView`, `FakeUnitOfWork`, `services/api/AGENTS.md`, `docs/DECISIONS.md` and `openapi.json` are shared with the parallel slices (`wp4-media-pipeline` adds a store and a snap event: its snap frames are one row each in `signals.py`); the additions here are appended blocks.
