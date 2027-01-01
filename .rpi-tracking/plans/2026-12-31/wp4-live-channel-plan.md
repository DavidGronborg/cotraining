<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-live-channel | agent: plan:wp4-live-channel -->
# Implementation Plan: wp4-live-channel (WP4, E4-6: the `/v1/live` WebSocket channel)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-live-channel-research.md`
**Date:** 2026-12-31
**Task kind:** new - the route, the hub, the publish hook and the limits do not exist (research Start Gates; STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "a realtime frame reaches someone who may not see it, or carries a field it must not" goes down through an allow-listed signal table, a WebSocket-route enumeration test and a frame IDOR matrix that fail any new leak

Start gates (research `### Start Gates`): already shipped NO, task kind new, premise N/A. None blocks. All paths below are relative to the worktree `C:/dev/af-wt/wp4-live-channel`; `api/` is short for `services/api/`.

## Overview

Build the authenticated `/v1/live` WebSocket channel: one `ct_live` Postgres channel fed by `pg_notify` from `run_command`, one `LISTEN` connection per replica that feeds an in-process hub, first-frame auth, per-subscription membership checks with the `not_found` shape, ids-and-states-only frames, the T11 limits in `Settings`, and the frame IDOR tests.

## Objectives

### User Requirements

- "/v1/live, the WebSocket channel for a live session: authenticated at connect (the access token, the session membership check, the same 404 shape as require_session_member, closed when the session ends, the user is erased, or a block lands)" — Source: task (STAGE-INPUT)
- "events fanned out across API replicas through Postgres LISTEN/NOTIFY issued with pg_notify from the command transactions that change a live session (start, end, snap captured and processed when those exist, approve)" — Source: task
- "payloads carrying ids and states only (never a blob URL or a moment's fire_at)" — Source: task; THREAT-MODEL T23
- "the limits the spec names (connections per user, message size and rate, idle timeout, heartbeat)" — Source: task; THREAT-MODEL T11, ARCHITECTURE 4
- "the frame IDOR tests (a member of another pact or session can never subscribe to or receive a frame)" — Source: task
- "Pull and reconnect: on reconnect the client gets the current state by the existing HTTP reads." — Source: task
- "Keep the S-2 echo as it is. No migration ... No new dependency (websockets 15.0.1 is locked)." — Source: task
- "Update services/api/AGENTS.md and the OpenAPI notes; add the slice's DECISIONS section." — Source: task
- "Do not edit apps/, infra/ or scripts/spikes/." and "node scripts/check.mjs exits 0 with the slice staged." — Source: task

### Derived Objectives

- A rolled-back command publishes nothing; a tick step publishes like an API command — Derived from: research §Selected Approach (events.py:157-159, NOTIFY delivers on commit only)
- Frames are built by an allow-list per event type, never by copying a payload — Derived from: research §Design details "Publish side", T23
- Every limit is a `Settings` key marked "(proposal)" and pinned by `tests/test_settings.py` — Derived from: research §Conventions Observed (tools/scan.py literal rule, settings.py:180-182)
- The frame size cap is enforced at the library level too (`ws_max_size` on `uvicorn.run`) — Derived from: research §Evidence (entrypoints.py:35-41, DECISIONS W9 item 11)
- Additions to files shared with the parallel slices are appended blocks only — Derived from: research §Conflict surface

## Root Cause and Fix

N/A - new work, not a bug: there is no root cause; the channel does not exist yet.

## Context

### Files this plan touches

- `services/api/cotraining/app/live/__init__.py` — add (package docstring: the hint channel, REST is the truth)
- `services/api/cotraining/app/live/signals.py` — add (pure: event to `LiveSignal`s, the closed frame table, encode/decode of the `ct_live` payload)
- `services/api/cotraining/app/live/access.py` — add (`LiveAccess`: may this user follow this pact / this session, block-aware)
- `services/api/cotraining/app/live/hub.py` — add (per-process registry, per-user cap, topic fan-out, access re-check, listener lifecycle, `resync`)
- `services/api/cotraining/app/live/protocol.py` — add (per-socket state machine: auth, subscribe, unsubscribe, ping, moment.ack, rate, idle, expiry; transport-free behind a small `LiveSocket` protocol)
- `services/api/cotraining/app/ports.py` — modify (append `UnitOfWork.notify`; append the `NotificationSource` port)
- `services/api/cotraining/app/events.py` — modify (one `publish` call between `project(...)` and `uow.commit()` in `run_command`; `_HandlerView` must not expose `notify`)
- `services/api/cotraining/adapters/db/uow.py` — modify (`SqlUnitOfWork.notify` as `SELECT pg_notify(:channel, :payload)` on `self.connection`)
- `services/api/cotraining/adapters/db/listen.py` — add (`PgListener`: one raw asyncpg connection from the engine, `LISTEN ct_live`, retry with `ws_listen_retry_seconds`, a gap callback)
- `services/api/cotraining/adapters/auth/jwt_tokens.py` — modify (an accessor that returns the user id and `exp`; `verify` unchanged)
- `services/api/cotraining/app/ports.py` / the access-token port, wherever `AccessTokenService` is declared — modify (declare the accessor)
- `services/api/cotraining/http/live.py` — add (the `/v1/live` WebSocket route: container lookup, 1013 on `ServiceUnavailable`, adapts Starlette's `WebSocket` to `LiveSocket`)
- `services/api/cotraining/http/__init__.py` — modify (append `application.include_router(live.router)` after `spike_s2.router`; the app `description` with the OpenAPI note)
- `services/api/cotraining/composition.py` — modify (append `live: LiveHub | None = None` to `Container`; build it in `build_container` over `PgListener(engine)`)
- `services/api/cotraining/entrypoints.py` — modify (pass `ws_max_size=settings.ws_max_frame_bytes` to `uvicorn.run`)
- `services/api/cotraining/settings.py` — modify (append a "live channel (W14e, wp4-live-channel)" group of proposal keys)
- `services/api/tests/fakes.py` — modify (`FakeUnitOfWork.notify` queued and flushed on commit to a `FakeLiveBus`; `FakeNotificationSource`; the other fake units that satisfy `UnitOfWork` get `notify`)
- `services/api/tests/test_settings.py` — modify (new keys in `EXPECTED`, the count, a group comment)
- `services/api/tests/test_entrypoints.py` — modify (assert the `ws_max_size` kwarg)
- `services/api/tests/app/test_events.py` — modify (publish after project, nothing on rollback, `_HandlerView` has no `notify`)
- `services/api/tests/app/test_live_signals.py` — add
- `services/api/tests/app/test_live_hub.py` — add
- `services/api/tests/app/live_support.py` — add (a world with two pacts, synthetic users, sessions, a block helper; built on the existing `*_support.py` helpers)
- `services/api/tests/http/test_live.py` — add (protocol and limits over Starlette `TestClient.websocket_connect`)
- `services/api/tests/http/test_live_idor.py` — add (the frame IDOR matrix)
- `services/api/tests/http/test_websocket_routes.py` — add (enumeration: every WebSocket route is `/v1/live` or `/spike/s2/ws`)
- `services/api/tests/http/test_live_uvicorn.py` — add (real uvicorn on loopback with the `websockets` client)
- `services/api/tests/db/test_live_notify.py` — add (real Postgres: commit-only delivery as `ct_api` and `ct_jobs`, size bound)
- `services/api/AGENTS.md` — modify (line 5 overview sentence, the D6 bullet at line 31, a new "Live channel" section)
- `docs/DECISIONS.md` — modify (append "## W14e decisions (slice wp4-live-channel, 2026-12-31)" above "## David's decisions", line 1121)
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated by `npm run generate -w @cotraining/contracts` after the `description` change (verification artefacts, never hand-edited)
- Read-only references: `api/cotraining/http/deps.py:62-103`, `api/cotraining/app/chat/commands.py:86-98` (`_access`), `api/cotraining/app/planning/commands.py:184-197, 298-305`, `api/cotraining/app/pact/commands.py:500-508, 629-632`, `api/cotraining/app/erasure/commands.py:40, 105`, `api/cotraining/app/checkin/commands.py:181-190, 632`, `api/cotraining/domain/planned_session.py:46-90`, `api/cotraining/domain/pact.py:62-70`, `api/cotraining/http/spike_s2.py`, `api/tests/http/test_spike_s2*.py`, `api/tests/db/support.py`, `api/tests/db/test_uow.py`, `docs/spikes/S-2.md`; platform `delivery/cotraining/design/ARCHITECTURE.md` section 4, THREAT-MODEL T5/T6/T11/T23

### Standards to follow

- `CLAUDE.md` and `services/api/AGENTS.md` — layering (SQLAlchemy only under `cotraining.adapters`, AGENTS.md:29), one event per command through `run_command` (AGENTS.md:30), every numeric rule in `Settings` (AGENTS.md:25; scan.py), test first for domain logic, fakes for app, a database twin for SQL, real uvicorn for library behaviour (AGENTS.md:95, :102), synthetic fixtures only (AGENTS.md:98-100)
- A refusal that must not reveal existence has one body for every cause — deps.py:83-103
- Source-text tests fold `\r\n` first — CLAUDE.md
- mypy strict, ruff check and ruff format — `node scripts/check.mjs`

### External dependencies

- `websockets` 15.0.1 and `asyncpg` 0.32.0, both already locked in `services/api/uv.lock` — no new dependency
- uvicorn 0.58 `ws_max_size` option (DECISIONS W9 item 11) — library-level frame cap
- PostgreSQL 16 `LISTEN`/`NOTIFY`/`pg_notify` (https://www.postgresql.org/docs/16/sql-notify.html): commit-only delivery, payload under 8000 bytes, identical pairs folded per transaction — proven by the slice's DB test, not assumed

## Adjacent Code

- `api/cotraining/app/events.py:157-159` — `append`, `project`, `commit`: the hook goes between `project` and `commit`; `project` itself does not change.
- `api/cotraining/app/events.py:74-130` (`_HandlerView`) — forwards projection ports only; it gains no `notify`, so a handler cannot publish (asserted by a test).
- `api/cotraining/http/deps.py:62-103` — `current_user`, `require_member`, `require_session_member` stay as they are; the route reuses the services they call (`access_tokens`, `identity.access_open`, `pacts.is_member`, `planning.can_see_session`), not the `Request` dependencies.
- `api/cotraining/app/chat/commands.py:86-98` (`_access`) — the block-aware pact check; `LiveAccess` mirrors it (membership plus `trust.blocked_between` with the partner) rather than importing a private helper; chat does not change.
- `api/cotraining/http/spike_s2.py` and its tests — not imported, not edited; `/v1/live` keeps its own counters.
- `api/cotraining/http/crash.py:48-50` — passes non-`http` scopes through; unchanged, so the route must never log a frame's text.
- `api/tests/http/test_erasure_access.py`, `test_pact_membership.py`, `test_session_membership.py`, `tests/test_openapi_auth.py` — enumerate `APIRoute`s only; unchanged, the new enumeration test covers WebSocket routes.
- `api/tests/db/test_grants.py` — unchanged: `pg_notify` needs no grant.

## Simplest Version Considered

The smallest version: an authenticated route that accepts `subscribe {session_id}` with the `can_see_session` check and forwards `session.state` frames from `pg_notify` in `run_command`, with the two existing limits. It misses requirements the task names: the block and erasure close, rate, size, idle and auth timeout, the pact topic, and the IDOR matrix. This plan adds exactly those, plus two things the requirements force: the `access.changed` internal signal (without it a block or erasure only takes effect at the next subscribe) and the listener-gap `resync` frame (without it a dropped `LISTEN` connection silently loses frames, while the client believes it is current). It adds no replay, no global connection count and no frames beyond `session.state` (see Open Decisions).

## Implementation Checklist

Decisions the steps take as settled (from research §Design details and its recommendations; David may override at the plan gate):

- **Channel and payload.** Channel `ct_live`. Payload `{"v":1,"topics":[...],"frame":{...}}` (one `pg_notify` per signal) or `{"v":1,"access":{"user_ids":[...],"pact_ids":[...]}}` for an internal access signal. Topics `pact:<uuid>` and `session:<uuid>`.
- **Close codes.** 4401 auth failed (timeout, malformed auth frame, bad, admin or expired token, erased user, token expiry reached); 4408 idle timeout; 4409 evicted by a newer connection of the same user; 1008 protocol violation (non-JSON, unknown type, binary frame, rate exceeded); 1009 frame too big; 1013 service unavailable (no container or no hub). The table goes into the DECISIONS section and AGENTS.md.
- **Server frames.** `ready {}` after auth; `session.state {session_id, pact_id, status}`; `error {code:"not_found"}` (one body for every refusal cause); `error {code:"limit"}` for the subscription cap; `unsubscribed {topic}`; `resync {}`; `pong {}`. Client frames: `auth {token}`, `subscribe {pact_id}` or `{session_id}`, `unsubscribe {pact_id|session_id}`, `ping {}`, `moment.ack {moment_id}` (accepted, ignored).
- **Terminal session statuses** (subscription dropped after the frame): `verified`, `missed`, `rescued`.
- **Per-user cap:** evict the oldest socket of that user (4409) when a fourth authenticates on this replica.
- **Settings proposals:** `ws_auth_timeout_seconds` 5, `ws_idle_seconds` 75, `ws_max_frame_bytes` 2048, `ws_rate_frames` 20, `ws_rate_window_seconds` 10, `ws_max_subscriptions` 8, `ws_listen_retry_seconds` 5.

### [ ] Phase 1: Settings, ports and the pure signal table

<!-- parallelizable: false -->

- [ ] Step 1.1: Append a settings group "live channel (W14e, wp4-live-channel, proposals)" with the seven keys above after the existing `ws_*` keys at `api/cotraining/settings.py:113-114`, each commented "(proposal)", and add them to `EXPECTED` and the count/comment in `api/tests/test_settings.py:152-157`.
  - Why: research §Limits and §Conventions Observed (scan.py literal rule; settings.py:180-182); user requirement "the limits the spec names"
  - Success: `Settings()` has the seven keys with those defaults; `test_settings.py` pins them
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 1.2: Append `async def notify(self, channel: str, payload: str) -> None` to the `UnitOfWork` protocol at `api/cotraining/app/ports.py:44` (docstring: queued in this transaction, delivered on commit only), and append a `NotificationSource` protocol (`start(on_payload, on_gap)`, `stop()`) at the end of the ports module.
  - Why: research §Implementation impact (ports), §Conventions Observed (ports in `cotraining.app`)
  - Success: mypy reports every `UnitOfWork` implementer missing `notify` (fixed in 1.3 and 2.1)
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.3: Add `notify` to `FakeUnitOfWork` (`api/tests/fakes.py:1337`): append to a pending list, flush to a `FakeLiveBus` (new, in fakes.py) inside `commit` (line 1480), clear in `rollback` (line 1506); add `notify` to any other fake typed as `UnitOfWork` (check the class with `commit` at fakes.py:1978); add `FakeNotificationSource` fed by the bus with a `drop()` that calls `on_gap`.
  - Why: research §Evidence (fakes.py:1337-1485 undo rule), §Tests "delivery only on commit (fake bus)"
  - Success: a fake unit that rolls back delivers nothing to the bus; one that commits delivers in order
  - Validation: `uv run --directory services/api pytest tests/app/test_events.py`
- [ ] Step 1.4: Write `api/tests/app/test_live_signals.py` first, then `api/cotraining/app/live/signals.py`: `LiveSignal` (frozen: `topics: tuple[str, ...]`, `frame: Mapping[str, str]`) and `AccessSignal` (`user_ids`, `pact_ids`); `signals_for(event: NewEvent) -> tuple[LiveSignal | AccessSignal, ...]` over a closed table: the six session kinds of `domain/planned_session.py:83-90` plus `rescue_claimed` (`checkin/commands.py:632`) map to `session.state` with the status from a closed kind-to-status map (verified, submitted, live, disputed, missed, rescued); `user_blocked` maps to `AccessSignal(user_ids={actor_id, blocked_id}, pact_ids=pact_ids)` (`pact/commands.py:500-508`); `user_erasure_requested` to `AccessSignal(user_ids={actor_id})` (`erasure/commands.py:40, 105`); `PactEventKind.PACT_ENDED` and `PACT_COMPLETED` (`domain/pact.py:62-70`) to `AccessSignal(pact_ids={pact_id})`; every other type to `()`. Frame values are read by named key (`session_id` from the payload, `pact_id` from `NewEvent.pact_id`) and stringified; nothing is copied. `encode`/`decode` for the payload above; `decode` returns `None` on anything malformed. Tests: each mapped type gives exactly the expected key set; a payload carrying extra keys (`fire_at`, `blob_url`, `moment_id`) never reaches a frame; every unmapped type in the codebase's event kinds gives `()`; every encoded payload is under 8000 bytes for 36-character ids; `decode(encode(x)) == x`; `decode` of garbage is `None`.
  - Why: research §Design details "Publish side" and its table; T23; user requirement "ids and states only"
  - Success: the test file passes; `signals.py` imports nothing from `cotraining.adapters`
  - Validation: `uv run --directory services/api pytest tests/app/test_live_signals.py`

### [ ] Phase 2: The publish hook and the database adapter

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `SqlUnitOfWork.notify` at `api/cotraining/adapters/db/uow.py` (after `append`, lines 140-155): `await self.connection.execute(text("SELECT pg_notify(:channel, :payload)"), {...})`.
  - Why: research §Evidence (uow.py:60-64, 140-155: one connection, one transaction)
  - Success: mypy clean; Step 4.4's DB test passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: In `run_command` (`api/cotraining/app/events.py:157-159`), after `await project(uow, event, seq, occurred_at)` and before `await uow.commit()`, call `await publish(uow, event)` where `publish` (in `app/live/signals.py`) issues one `uow.notify(LIVE_CHANNEL, encode(s))` per signal. Confirm `_HandlerView` exposes no `notify`. Extend `api/tests/app/test_events.py`: a session command's signal reaches the fake bus after commit; a handler that raises after building its event publishes nothing; `hasattr(view, "notify")` is false.
  - Why: research §Selected Approach, Alternative B rejected; derived objective "a rolled-back command publishes nothing"
  - Success: the three new tests pass, every existing events test still passes
  - Validation: `uv run --directory services/api pytest tests/app/test_events.py`
- [ ] Step 2.3: Add `api/cotraining/adapters/db/listen.py`: `PgListener(engine, settings)` implementing `NotificationSource`: `start` opens `await engine.connect()`, takes `(await conn.get_raw_connection()).driver_connection` (asyncpg), `add_listener("ct_live", cb)`; a supervisor task detects a lost connection (asyncpg `add_termination_listener` or a failing periodic `SELECT 1` every `ws_listen_retry_seconds`), reconnects after `ws_listen_retry_seconds`, and calls `on_gap()` after each reconnect; `stop` removes the listener and closes the connection. Payload text is never logged; a failure logs its exception class only.
  - Why: research §Design details "Subscribe side"; PATTERNS 8 (one listener per replica)
  - Success: Step 4.4's DB test receives a committed notification through `PgListener`
  - Validation: `uv run --directory services/api pytest tests/db/test_live_notify.py` (with the compose Postgres up)
- [ ] Step 2.4: Write the asyncpg probe first in `api/tests/db/test_live_notify.py`: through `migrated_db.engine(API)` get the raw driver connection and assert `add_listener` exists and fires for a `NOTIFY` on another connection. If the raw-connection path fails, stop and record it under the changes log (the adapter design depends on it).
  - Why: research §External ("not verified against the installed package; the plan's first step is a ten-line probe")
  - Success: the probe passes on the compose Postgres
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_live_notify.py -k probe`

### [ ] Phase 3: Access, hub, protocol and route

<!-- parallelizable: false -->

- [ ] Step 3.1: Add an accessor to `api/cotraining/adapters/auth/jwt_tokens.py` (next to `verify`, line 86): `verify_with_expiry(token) -> tuple[UUID, datetime]`, same checks as `verify` (refuses an admin token), returning `exp` as an aware datetime; declare it on the access-token port. Test it beside the existing token tests (find them with `grep -rln "jwt_tokens\|AccessTokenService" api/tests/auth`).
  - Why: research §Evidence (jwt_tokens.py:102-130: `exp` not exposed; ARCHITECTURE 4 closes at expiry)
  - Success: a valid token returns its id and `exp`; an admin, expired or tampered token raises as `verify` does
  - Validation: `uv run --directory services/api pytest tests/auth`
- [ ] Step 3.2: Add `api/cotraining/app/live/access.py`: `LiveAccess(uow_factory, pacts, planning)` with `can_follow_pact(user_id, pact_id)` (membership plus no block with the partner, mirroring `chat/commands.py:86-98`) and `can_follow_session(user_id, session_id)` (`planning.can_see_session` plus the block test on the session's pact; the session's pact id is read through the planning store in a read-only unit) and `session_pact(session_id)` for topic bookkeeping. Every refusal is `False`, never an exception with a cause.
  - Why: research §Evidence (pact/commands.py:629-632: a blocked person stays a member; planning/commands.py:298-305)
  - Success: unit tests in `test_live_hub.py` (Step 3.5) show False for missing, non-member, partner-before-lock, blocked (both directions) and left
  - Validation: `uv run --directory services/api pytest tests/app/test_live_hub.py -k access`
- [ ] Step 3.3: Add `api/cotraining/app/live/protocol.py`: a `LiveSocket` protocol (`receive_text` with timeout, `send_json`, `close(code)`) and `LiveConnection` running one socket: auth within `ws_auth_timeout_seconds` (`{"type":"auth","token":...}`; token via `verify_with_expiry`; `identity.access_open` false closes 4401), then `ready`; a deadline task closes 4401 at `exp`; the frame loop enforces text length `<= ws_max_frame_bytes` (1009), JSON with a known `type` (1008), `ws_rate_frames` per `ws_rate_window_seconds` sliding window (1008), `ws_idle_seconds` since the last client frame (4408), `ws_max_subscriptions` (`error {code:"limit"}`); `subscribe` asks `LiveAccess` and answers the one `not_found` frame on any refusal; `ping` answers `pong`; `moment.ack` is accepted with no effect. The token and frame text are never logged.
  - Why: research §Design details "Socket protocol" and "Limits (T11)"; user requirements "authenticated at connect", "the limits the spec names"
  - Success: Step 3.6 protocol tests pass
  - Validation: `uv run --directory services/api pytest tests/http/test_live.py`
- [ ] Step 3.4: Add `api/cotraining/app/live/hub.py`: `LiveHub(source: NotificationSource, access: LiveAccess, settings, clock)`: registry of connections per user (evict the oldest with 4409 above `ws_max_connections_per_user`), topic map, `deliver(payload)` (decode; `LiveSignal` goes to every connection subscribed to one of its topics, and a terminal status drops the session subscription with `unsubscribed`; `AccessSignal` re-checks every subscription of the named users and of the named pacts, sends `unsubscribed` for each that now fails, and closes every connection of a user whose `access_open` is false with 4401); `on_gap` sends `resync` to every connection; the source starts on the first registered connection and stops on the last. Malformed payloads are dropped and counted by class.
  - Why: research §Design details "Subscribe side"; user requirements "closed when the session ends, the user is erased, or a block lands", "fanned out across API replicas"
  - Success: Step 3.5 hub tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_live_hub.py`
- [ ] Step 3.5: Write `api/tests/app/live_support.py` (two pacts, synthetic users `user-synthetic-a..d`, sessions in live and planning weeks, block and leave helpers over the existing `*_support.py` worlds) and `api/tests/app/test_live_hub.py`: access matrix; fan-out by topic; terminal frame then `unsubscribed`; block re-check drops both members' pact and session subscriptions; erasure closes 4401; leave drops the pact; `resync` after `FakeNotificationSource.drop()`; listener started on first and stopped on last connection; garbage payload dropped.
  - Why: research §Tests "App/fake"
  - Success: every case passes against fakes only
  - Validation: `uv run --directory services/api pytest tests/app/test_live_hub.py`
- [ ] Step 3.6: Add `api/cotraining/http/live.py` (`router = APIRouter()`, `@router.websocket("/v1/live")`): get the container via `websocket.app.state.container_provider()`; on `ServiceUnavailable` or `container.live is None` close 1013 before accept; accept; adapt Starlette's `WebSocket` to `LiveSocket` (binary frame is 1008); register with the hub; unregister in `finally`. Append `application.include_router(live.router)` after line 111 of `api/cotraining/http/__init__.py`. Append `live: LiveHub | None = None` to `Container` (`api/cotraining/composition.py:73-91`) and build it in `build_container` with `PgListener(engine, settings)` and `LiveAccess`. Write `api/tests/http/test_live.py`: auth timeout, malformed auth, bad, admin and expired token, erased user (4401), `ready`, ping/pong, oversize text (1009), rate (1008), idle (4408, with the injected clock or a small test setting), subscription cap, expiry close, the fourth connection evicts the first (4409), no container (1013), delivery of a committed `session.state` from a real `CheckInService` start on the fake world, no frame after a rolled-back command (FIFO: `ping` then `pong` with nothing before it).
  - Why: research §Evidence (composition.py:62-64, 73-91; http/__init__.py:77-112); §Tests "App/fake"
  - Success: the test file passes; `/v1/live` is not in `app.openapi()["paths"]`
  - Validation: `uv run --directory services/api pytest tests/http/test_live.py`
- [ ] Step 3.7: Pass `ws_max_size=settings.ws_max_frame_bytes` in `uvicorn.run` (`api/cotraining/entrypoints.py:35-41`) and assert the kwarg in `api/tests/test_entrypoints.py:25-34`.
  - Why: research §Evidence (DECISIONS W9 item 11: 16 MiB library default)
  - Success: the entrypoint test sees `ws_max_size == Settings().ws_max_frame_bytes`
  - Validation: `uv run --directory services/api pytest tests/test_entrypoints.py`

### [ ] Phase 4: The IDOR matrix, enumeration, database twin and real uvicorn

<!-- parallelizable: false -->

- [ ] Step 4.1: Write `api/tests/http/test_live_idor.py`: callers B (member of another pact), C (no pact), the blocked partner and the blocker, a member who left, the partner before the week locks, and a valid-token holder subscribing the wrong pact; for each, `subscribe` on the victim's pact and session gets a frame byte-identical to the one for a random UUID; then a victim session command commits and each caller receives nothing (FIFO ping/pong check), while the victim's own socket receives the frame.
  - Why: user requirement "the frame IDOR tests"; research §Tests "Frame IDOR matrix"; T5
  - Success: all rows pass; a negative control (temporarily make `can_follow_pact` return True) fails at least one row, then is reverted with `git checkout --`
  - Validation: `uv run --directory services/api pytest tests/http/test_live_idor.py`
- [ ] Step 4.2: Write `api/tests/http/test_websocket_routes.py`: every `starlette.routing.WebSocketRoute` (and FastAPI `APIWebSocketRoute`) of `create_app(...)` has a path in `{"/v1/live", "/spike/s2/ws"}`.
  - Why: research §Evidence (route enumerations iterate `APIRoute` only)
  - Success: passes; adding a dummy websocket route in a scratch copy fails it
  - Validation: `uv run --directory services/api pytest tests/http/test_websocket_routes.py`
- [ ] Step 4.3: Extend `api/tests/db/test_live_notify.py` (after the probe of Step 2.4): as `ct_api` and as `ct_jobs`, a `run_command` through `SqlUnitOfWork` with a session event reaches a `PgListener` after commit; a rolled-back one never does (wait `ws_listen_retry_seconds`-bounded short timeout); a tick-style command as `ct_jobs` notifies; the received payload decodes to the expected frame. Use `role_lock()` as `tests/db/test_uow.py` does.
  - Why: research §Tests "Database twin"; derived objective "a rolled-back command publishes nothing"
  - Success: passes with `COTRAINING_REQUIRE_DB=1`; `tests/db/test_grants.py` unchanged and green
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_live_notify.py tests/db/test_grants.py`
- [ ] Step 4.4: Write `api/tests/http/test_live_uvicorn.py` on the `test_spike_s2_uvicorn.py:35-56` pattern (`port=0`, `lifespan="off"`, loopback, `ws_max_size` from settings): connect, auth, subscribe, receive a frame published through the fake bus after a commit; a frame of `ws_max_frame_bytes + 1` bytes closes 1009; the S-2 echo still answers as before in the same server.
  - Why: research §Tests "Real uvicorn"; user requirement "Keep the S-2 echo as it is"
  - Success: passes
  - Validation: `uv run --directory services/api pytest tests/http/test_live_uvicorn.py tests/http/test_spike_s2.py tests/http/test_spike_s2_uvicorn.py`

### [ ] Phase 5: Docs and the OpenAPI note

<!-- parallelizable: false -->

- [ ] Step 5.1: Update `services/api/AGENTS.md`: append a sentence to the overview at line 5 (`/v1/live`, W14e, cotraining-D12, synthetic testers on hosted dev only); rewrite the D6 bullet at line 31 so it records that D12 lifts the lock for the live channel while real users wait for C1 to C4, and that the S-2 echo stays separate; add a "Live channel" section: first-frame auth, frames, close-code table, topics, the `ct_live` channel and `run_command` hook (a new event type adds a row in `signals.py`, never a handler call), the limits and their keys, the reconnect pull path (`GET /v1/sessions/{session_id}`, `GET /v1/pacts/{pact_id}/weeks/current`, `GET /v1/pacts/{pact_id}/timeline`), and the tests that guard it.
  - Why: user requirement "Update services/api/AGENTS.md"; CLAUDE.md rule 7
  - Success: the file names `/v1/live`, every new settings key and every new test file
  - Validation: `grep -c "v1/live" services/api/AGENTS.md` returns at least 2
- [ ] Step 5.2: Add `description=` to `FastAPI(...)` in `create_app` (`api/cotraining/http/__init__.py:84`): a short note that the live channel `/v1/live` is a WebSocket outside this schema, documented in `services/api/AGENTS.md`, and that REST is the truth after a reconnect. Regenerate with `npm run generate -w @cotraining/contracts`.
  - Why: user requirement "the OpenAPI notes"; OpenAPI 3 cannot describe a WebSocket route
  - Success: `packages/contracts/openapi.json` `info.description` holds the note; the stale-client check passes
  - Validation: `node scripts/check.mjs` (its contracts step)
- [ ] Step 5.3: Append "## W14e decisions (slice wp4-live-channel, 2026-12-31)" to `docs/DECISIONS.md` above "## David's decisions" (line 1121): numbered items for one `ct_live` channel instead of per-id channels (Alternative C), `pg_notify` from `run_command` with no trigger or migration, first-frame auth and the in-socket `not_found` shape (research assumption 2), the close-code table, the frames shipped (`session.state` only; snap and moment rows added by their slices), terminal statuses, evict-oldest per replica (bound 3 x replicas), the seven proposal numbers, `resync` on listener gap, no replay, `GET /home` absent so three reads are the pull path, `ws_max_size` at the library, and the hosted VERIFY items carried (S-2.md:116).
  - Why: user requirement "add the slice's DECISIONS section"
  - Success: the section exists with those items
  - Validation: `grep -n "W14e decisions" docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation with the slice staged
  - Commands: `uv sync --project services/api`, `npm ci` (first, per CLAUDE.md), `docker compose up -d` for the DB tests as CLAUDE.md describes, then `git -C C:/dev/af-wt/wp4-live-channel add -A services/api docs packages/contracts` and `node scripts/check.mjs`. If it fails only in `tests/db` with `XX000` on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun up to 12 times, noting each retry in the changes log (task rule).
- [ ] Step 6.2: Fix minor issues inline (ruff, format, mypy strict, scan.py literals)
- [ ] Step 6.3: For anything beyond minor: stop, document in the changes log, hand back to Review
- [ ] Step 6.4: Confirm the bounds: `git -C C:/dev/af-wt/wp4-live-channel diff --name-only main` lists nothing under `apps/`, `infra/`, `scripts/spikes/` or `services/api/alembic/`, and `services/api/uv.lock` and `pyproject.toml` are unchanged

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- Frames carry allow-listed keys only, never `fire_at` or a URL — Command: `uv run --directory services/api pytest tests/app/test_live_signals.py` — Traces to: T23, user requirement "ids and states only"
- No frame crosses a pact or session boundary — Command: `uv run --directory services/api pytest tests/http/test_live_idor.py` — Traces to: user requirement "frame IDOR tests"
- Commit-only delivery over real Postgres as `ct_api` and `ct_jobs` — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_live_notify.py` — Traces to: research §Selected Approach
- Limits enforced, including the library-level 1009 — Command: `uv run --directory services/api pytest tests/http/test_live.py tests/http/test_live_uvicorn.py tests/test_entrypoints.py tests/test_settings.py` — Traces to: T11
- S-2 echo unchanged — Command: `uv run --directory services/api pytest tests/http/test_spike_s2.py tests/http/test_spike_s2_uvicorn.py` and `git diff --quiet main -- services/api/cotraining/http/spike_s2.py scripts/spikes` — Traces to: user requirement "Keep the S-2 echo as it is"
- No migration, no dependency, no forbidden path — Command: `git -C C:/dev/af-wt/wp4-live-channel diff --name-only main -- apps infra scripts/spikes services/api/alembic services/api/uv.lock services/api/pyproject.toml` prints nothing — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The channel behaves on the hosted dev environment with synthetic testers (ingress idle timeout, listener survives scale-out, `ws-survives-2h`) — How to verify: a later hosted run after David deploys; this slice deploys nothing — Traces to: research §Potential Next Research, S-2.md:116
- AGENTS.md and the DECISIONS section read correctly against the code — How to verify: the reviewer reads both beside `app/live/` — Traces to: user requirement "Update services/api/AGENTS.md"

## Testing

Characterisation first: before Step 2.2 changes `run_command`, run `tests/app/test_events.py`, `tests/http/test_spike_s2*.py`, `tests/test_openapi_auth.py` and `tests/http/test_erasure_access.py` and record them green; they must stay green unchanged (existing behaviour to preserve). Then test first for the pure table (`test_live_signals.py`), fakes for the hub and protocol (`test_live_hub.py`, `test_live.py`, `test_live_idor.py`), a database twin for `pg_notify`/`LISTEN` (`tests/db/test_live_notify.py`), and real uvicorn for the library-level cap (`test_live_uvicorn.py`). Negative controls: Step 4.1's access override must fail the IDOR matrix; Step 4.2's dummy route must fail the enumeration; making `FakeUnitOfWork.rollback` keep pending notifications must fail the rollback test. Each control is reverted with `git checkout --` and the revert checked with `git diff --quiet`.

Why it was not caught: N/A - new work, there is no earlier defect to have missed.

## Falsifiable Verification

- A rolled-back command publishes nothing. Fails when: `test_live_notify.py` or `test_events.py` sees a notification or bus message after `rollback`.
- A caller who may not see a pact or session never receives its frame and gets the same refusal as for a random id. Fails when: any row of `test_live_idor.py` receives a `session.state` frame, or its `error` frame differs by a byte from the random-UUID one.
- Frames hold ids and states only. Fails when: `test_live_signals.py` finds a frame key outside its allow-list, or a value taken from an extra payload key.
- A block or erasure takes effect without a new subscribe. Fails when: `test_live_hub.py` shows a blocked member's subscription still receiving after `user_blocked`, or an erased user's socket open after `user_erasure_requested`.
- The size cap holds before the app reads the frame. Fails when: `test_live_uvicorn.py` sees the oversize frame answered by anything but close 1009, or `test_entrypoints.py` lacks `ws_max_size`.
- Every WebSocket route authenticates. Fails when: `test_websocket_routes.py` finds a path outside `/v1/live` and `/spike/s2/ws`.
- The S-2 echo is untouched. Fails when: `git diff main -- services/api/cotraining/http/spike_s2.py` is non-empty or its tests fail.

## Bug Class and Guard

N/A - new work, not a bug fix; the guards the slice adds (enumeration test, allow-list, IDOR matrix) are part of the feature.

## Risks

- asyncpg `add_listener` through SQLAlchemy's raw connection behaves differently than expected — Mitigation: Step 2.4's probe runs before the adapter is written; on failure Implement stops and records it.
- A held `LISTEN` connection counts against the B1ms `max_connections` and the pool — Mitigation: one per replica, opened on the first socket and closed on the last (scale-to-zero unaffected); hosted VERIFY item carried.
- Lost notifications during a listener reconnect — Mitigation: `resync` frame and the REST pull path; no client trusts the channel as truth.
- Integration conflicts with `wp4-media-pipeline`, `wp1-signin-live`, `wp7-*` in `ports.py`, `fakes.py`, `composition.py`, `settings.py`, `tests/test_settings.py`, `AGENTS.md`, `DECISIONS.md` and the regenerated `openapi.json` — Mitigation: appended blocks only, no reordering; expect an integration edit in the settings count and a contracts regeneration at the union.
- DB-test flakes under parallel load (`XX000` on `ct_owner`, deadlocks) — Mitigation: the task's retry rule, each retry noted.
- Starlette `TestClient` timing makes idle and auth-timeout tests slow or flaky — Mitigation: inject the clock and receive-timeout through `Settings` overrides in tests (small values), never sleep on production defaults.

## Open Decisions (resolve before implementing)

- Per-user cap behaviour — Recommended: evict the oldest socket (4409), counted per replica (bound 3 x replicas). Impact if deferred: none; the plan implements the recommendation.
- The seven proposal numbers (auth 5 s, idle 75 s, frame 2048 bytes, 20 frames per 10 s, 8 subscriptions, listener retry 5 s) — Recommended: take them as `Settings` proposals. Impact if deferred: none; they are keys and change in one place.
- Frames beyond `session.state` (`streak.state`, `chat.item`) — Recommended: not now; one table row and one test each when a screen needs them. Impact if deferred: none for this slice.
- Refused subscribe: error frame with the socket open versus close — Recommended: error frame, open, rate-limited. Impact if deferred: none.
- Token expiry closes the socket every 15 minutes rather than an in-socket refresh — Recommended: follow ARCHITECTURE 4; revisit with the mobile slice. Impact if deferred: one reconnect per 15 minutes.
- The OpenAPI note as the app `description` (regenerates `packages/contracts`) versus a note in `packages/contracts/AGENTS.md` only — Recommended: the `description`, so the generated contract tells a client the channel exists. Impact if deferred: an integration regeneration of `openapi.json` with the parallel slices.
- A cap on unauthenticated sockets per replica — Recommended: not now; the 5 s auth timeout and the ingress bound them, and the spec names no such limit. Impact if deferred: a residual T11 note in DECISIONS.

## Out of Scope

- Any mobile client or `apps/` change — Reason: forbidden by the task; a later mobile slice consumes the channel.
- `snap.captured`, `snap.ready`, `moment.triggered` producers — Reason: no producer on this tree; `wp4-media-pipeline` and the moment job add rows to the signal table.
- A migration, trigger, grant change or new dependency — Reason: task bounds.
- Replay or a server-side event buffer — Reason: REST is the truth (ARCHITECTURE 4, task "Pull and reconnect").
- A global per-user connection count across replicas — Reason: needs shared state; not in the task.
- `GET /v1/home` — Reason: a later API slice; the existing reads are the pull path.
- Deploying, hosted measurement, `az`, `gh`, `eas`, any git remote — Reason: task bounds; A10.
- Changing `/spike/s2/ws` or `scripts/spikes/` — Reason: "Keep the S-2 echo as it is".
