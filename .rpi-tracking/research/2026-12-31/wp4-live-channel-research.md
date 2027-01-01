<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-live-channel | agent: research:wp4-live-channel -->
# Research: wp4-live-channel (WP4, E4-6: the `/v1/live` WebSocket channel)

**Commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5
**Branch:** run/wp4-live-channel
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-live-channel; platform spec files read from C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/)
**Date:** 2026-12-31

Build the product WebSocket `/v1/live` for a live session: authenticated by the first frame, membership checked per subscription, ids-and-states-only frames, fanned out across API replicas with Postgres `LISTEN`/`pg_notify` issued from the command transactions that change a live session, with the T11 limits and the frame IDOR tests. cotraining-D12 (2026-12-31) lifts D6's build lock on this code; it runs on the hosted dev environment with synthetic testers only, real users still wait for C1 to C4. The S-2 echo `/spike/s2/ws` stays as it is. No migration, no new dependency. This is research only: no code was written.

## Scope and Success Criteria

- Scope in: the route `/v1/live` (`cotraining.http.live`), the per-process hub and the per-socket protocol (`cotraining.app.live`), the `pg_notify` publish hook in `run_command` and a `notify` method on the unit of work, the Postgres `LISTEN` adapter, new `Settings` keys for the limits the spec leaves open, `services/api/AGENTS.md`, the OpenAPI notes, a DECISIONS section, tests (fake-level protocol, IDOR frame matrix, real-Postgres `NOTIFY` delivery, a real-uvicorn smoke).
- Scope out: any mobile client (`apps/` is forbidden), `infra/`, `scripts/spikes/`, a migration, a trigger, a new dependency, the moment job and the media pipeline (parallel slices `wp4-media-pipeline` with migration 0016, `wp7-*`, `wp1-signin-live`), push delivery, replay or a server-side event buffer, real users.
- Assumptions (nobody could be asked; each is also listed in the result):
  1. `snap.captured`, `snap.ready` and `moment.triggered` have no producer on this tree (no snaps table, no moment job). The hook is a table keyed by event type, so `wp4-media-pipeline` and the moment job add rows; this slice ships `session.state`, the access-change signals, and `streak.state` is optional (see Open Decisions).
  2. "The same 404 shape as `require_session_member`" is met inside the socket, as one `{"type":"error","code":"not_found"}` frame, byte-identical for a missing id, a non-member, the partner's session of an unlocked week and a blocked pair. A pre-accept HTTP 404 is impossible because the token is in the first frame (ARCHITECTURE 4, T6) and an unauthenticated caller must not learn whether an id exists.
  3. Numbers the spec does not state (auth timeout, idle timeout, frame size, rate, subscription cap, listener retry) are proposals in `cotraining.settings`, marked as such, like the other W-slice proposals.
  4. "Closed when the session ends, the user is erased, or a block lands" is read as: session end drops that session subscription after the terminal frame; erasure, token expiry and an idle or rate violation close the socket; leave and block drop the affected pact subscriptions and their session subscriptions (ARCHITECTURE 4 "closes the affected subscriptions") and close the socket when the user is erased or blocked from the caller's own account.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-live-channel --repo C:/dev/af-wt/wp4-live-channel --term wp4-live-channel --term /v1/live --term pg_notify --term LISTEN` exited 1 with 236 hits, all for the term `LISTEN` (one pickaxe hit, 739d8fd wp0-skeleton, plus .rpi-tracking research, plan, review and changes files of wp4-spike-s2-hosted, wp9-retract-and-retention-mobile, wp8-shared-components and wp4b-mobile-chat, in HEAD and in 13 worktrees). I read them as unrelated or related: they are the S-2 harness and earlier research prose that mention `LISTEN`/`NOTIFY` as architecture, none implements it. The terms `wp4-live-channel`, `/v1/live` and `pg_notify` had no hit; `grep -rn "pg_notify\|NOTIFY\|LISTEN" --include=*.py services/api` finds only test names in `tests/test_tick.py` (a "NOTIFY_LINE" log string for the reminder tick). No same-change hit in a branch or worktree.
- Task kind: new - STAGE-INPUT `taskKind`. The route, the hub, the publish hook and the limits do not exist; the S-2 echo is a separate spike route.
- Premise: N/A - new work, nothing in today's behaviour to confirm. (Facts the design leans on are cited under Evidence.)

## Research Questions

1. Where does a command transaction issue `pg_notify`, with no migration and no trigger, so that jobs (`ct_jobs`) and the API (`ct_api`) both publish and a rollback publishes nothing?
2. How does a replica receive the notifications (the `LISTEN` connection), and what happens to sockets when that connection drops?
3. How is a socket authenticated and authorised: first-frame token, expiry, the erased user, membership per pact and per session, the block case, with the 404 shape?
4. Which frames are sent, from which events, and what keeps them ids-and-states only?
5. Which limits does the spec name, which numbers are missing, and where are they enforced (uvicorn's library layer versus the app)?
6. What do the tests have to prove (frame IDOR, delivery on commit only, limits), and how do they fit the existing fake and real-database harnesses?
7. How does the slice stay clear of the parallel slices and of the S-2 echo?

## Selected Approach

**One `ct_live` Postgres channel, published from `run_command` through a new `UnitOfWork.notify`, consumed by one `LISTEN` connection per replica that feeds an in-process hub; one route `/v1/live` with first-frame auth, per-subscription membership checks, a re-check on every access signal, and the limits in `Settings`.**

**Rationale:** `run_command` is the single place where every state change (API command and tick step alike) appends its event and commits (events.py:157-159), and the event payloads already carry the ids a frame needs (`session_id`, `owner_id`, `pact_ids`, `blocked_id`), so one hook after `project(...)` and before the commit covers start, end, approve, dispute, miss, rescue, block and erasure with no change to a handler and no trigger. `pg_notify` is a plain function every role may call (no REVOKE touches it: the only `REVOKE ... FUNCTION` in `alembic/versions` is on `domain_events_append_only()`, 0001:243), and Postgres queues a notification inside the transaction and delivers it on commit only, so a rolled-back command publishes nothing, which is what ADR-02 and PATTERNS 3 require. A single channel with a JSON payload avoids dynamic `LISTEN pact:<id>` identifiers, `UNLISTEN` churn and quoting, keeps exactly one listener connection (PATTERNS 8 budgets "5 + 1 listener per replica"), and the replica filters by topic in memory.

**Pattern reference:** the projection hook `await project(uow, event, seq, occurred_at)` at events.py:158 (a side effect fed from the event inside the transaction; a handler never touches it); the port-with-fake pattern of `UnitOfWork` (ports.py:44) and `FakeUnitOfWork` (tests/fakes.py:1337); the membership checks `require_member` / `require_session_member` (deps.py:86, 96) and `ChatService.can_see_item`'s block-aware access (app/chat/commands.py:212-223); the S-2 route's cap-before-accept accounting (http/spike_s2.py:55-62) and its real-uvicorn test (tests/http/test_spike_s2_uvicorn.py).

**Implementation impact (preview, not a plan):**

- `cotraining/app/ports.py`: `UnitOfWork.notify(channel, payload)`; ports `LiveAccess`-style reads if the hub needs a narrow interface; `NotificationSource` (listener) port.
- `cotraining/app/events.py`: call `publish(uow, event, seq)` after `project` and before `commit`, in `run_command`.
- `cotraining/app/live/` (new): `signals.py` (pure: event type + payload to `LiveSignal`s, allow-listed keys only), `hub.py` (registry, fan-out, per-socket state machine), `access.py` (the membership questions, block-aware).
- `cotraining/adapters/db/uow.py`: `notify` as `SELECT pg_notify(:channel, :payload)` on the unit's connection; `cotraining/adapters/db/listen.py` (new): the dedicated `LISTEN` connection with retry.
- `cotraining/http/live.py` (new) and `cotraining/http/__init__.py`: the route and its include; the app `description` carrying the OpenAPI notes (then `npm run generate -w @cotraining/contracts`).
- `cotraining/composition.py`: a `live` field on `Container` (the hub, built with the engine), no environment read.
- `cotraining/adapters/auth/jwt_tokens.py`: an accessor that returns the token's `exp` with the user id (today `verify` returns the id only).
- `cotraining/entrypoints.py`: pass `ws_max_size` to `uvicorn.run` (tests/test_entrypoints.py captures the kwargs).
- `cotraining/settings.py` and `tests/test_settings.py`: new keys.
- `tests/fakes.py`: `FakeUnitOfWork.notify` and an in-memory bus that delivers on commit only.
- `services/api/AGENTS.md` (the D6 bullet at line 31 and the S-2 sentence at line 5 change), `docs/DECISIONS.md` (the slice's section), `docs/spikes/S-2.md` untouched.

## Evidence

### Codebase

- services/api/cotraining/app/events.py:157-159 - `run_command` appends the event, calls `project(...)`, then `uow.commit()`; any exception rolls back. The new hook sits between the second and third call. `_HandlerView` (events.py:74-130) forwards the projection ports only and refuses `append`/`commit`, so a handler cannot publish itself and the hook stays run_command's.
- services/api/cotraining/adapters/db/uow.py:60-64, 140-155 - `SqlUnitOfWork` holds one `AsyncConnection` in one explicit transaction; `append` runs raw `text()` SQL on it, so `SELECT pg_notify(:c, :p)` on `self.connection` joins the same transaction. The ticks run `run_command` through the same unit (composition `build_*_tick` use `SqlUnitOfWork(engine, settings)`, composition.py:140-230), so jobs publish with no extra code.
- services/api/alembic/versions/0001_domain_events.py:242-243 - the only `REVOKE ... FUNCTION` is `domain_events_append_only()`; nothing revokes `pg_notify`, so `ct_api` and `ct_jobs` may call it. No grant, role or migration change: consistent with "No migration". (Not run against a database here: the first real-DB test is the proof.)
- services/api/cotraining/http/deps.py:62-77, 86-93, 96-103 - `current_user` (token verify plus `identity.access_open`, 401), `require_member` (404 `not found` for missing or non-member, AC-X7), `require_session_member` (404 for missing, non-member or the partner's session of an unlocked week). They are `Request` dependencies on a Bearer header, so a WebSocket route reuses the services they call, not the dependencies: `container.access_tokens.verify`, `container.identity.access_open`, `container.pacts.is_member`, `container.planning.can_see_session`.
- services/api/cotraining/app/planning/commands.py:184-197, 298-305 - `_visible_session` raises `PlanningNotFound` for a missing session, a non-member, or `session.user_id != user_id and week.status == PLANNING`; `can_see_session` is the boolean the live subscribe reuses.
- services/api/cotraining/app/pact/commands.py:629-632 - `is_member` is `find_membership(pact_id, user_id) is not None`. A blocked person who did not leave stays a current member (chat docs, app/chat/commands.py:7-12: "the blocker has left the pact, and the blocked person, who is still a current member, is refused through `TrustStore.blocked_between`"), so the live access check needs the same extra block test: `is_member and not blocked_between(user, partner)`.
- services/api/cotraining/app/pact/commands.py:500-508 - the `user_blocked` event carries `blocked_id`, `ended_session_ids` and `pact_ids`, `actor_id` = the blocker; app/erasure/commands.py:40, 105 - `user_erasure_requested`, `actor_id` the user. These two events are enough to signal "re-check these users and pacts" without any new payload key.
- services/api/cotraining/app/planning/commands.py:72-80 - `planning_event` builds payloads of `pact_id`, `user_id` and ids/instants; app/checkin/commands.py:181-190 adds `session_id`, `owner_id`, `mode`. Session event kinds: domain/planned_session.py:83-90 (`session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`, `session_rescued`); `rescue_claimed` and `week_closed` are checkin events (checkin/commands.py:632, 31). Session statuses: domain/planned_session.py:46-54 (`planned, due, live, submitted, disputed, verified, missed, rescued`).
- services/api/cotraining/adapters/auth/jwt_tokens.py:102-130 - `_verify` checks `exp` against the injected clock and returns `(user_id, is_admin)`; `exp` is not exposed, so closing a socket at token expiry (ARCHITECTURE 4) needs a small accessor. `verify` refuses an admin token (jwt_tokens.py:86-92): a socket never accepts one.
- services/api/cotraining/http/spike_s2.py:47-67 - the S-2 echo: flag-gated, a place counted before the awaited `accept()` so concurrent handshakes cannot pass the cap together, `asyncio.timeout` per socket, text-only frames. Its `_open` counter and `SETTINGS_PROVIDER` hook are per module; `/v1/live` must not import or share them ("Keep the S-2 echo as it is"; AGENTS.md:31: "is no base for `/v1/live`").
- services/api/cotraining/http/__init__.py:77-112 - `create_app` includes the routers; `application.add_middleware(CrashReportMiddleware, ...)`. crash.py:48-50 passes any non-`http` scope straight through, so a WebSocket exception is not reported and the route must never log the first frame.
- services/api/cotraining/composition.py:73-91 - `Container` is a frozen dataclass built lazily by `LazyContainer`; a missing config makes the provider raise `ServiceUnavailable` (composition.py:62-64). The route reaches it as `websocket.app.state.container_provider()` (deps.get_container does the same for `Request`, deps.py:48-57) and closes 1013 before `accept` on `ServiceUnavailable`.
- services/api/cotraining/settings.py:113-114 - `ws_heartbeat_seconds = 25`, `ws_max_connections_per_user = 3` exist (TECH-SPEC:128-129). Not present: auth timeout, idle timeout, frame size, rate limit, subscriptions per socket, listener retry. tools/scan.py fails a literal equal to a settings default outside settings.py (AGENTS.md:96): every limit is a key. tests/test_settings.py:58-59 pins the existing two and counts keys per group (line 156): adding keys changes that test.
- services/api/cotraining/entrypoints.py:35-41 - `uvicorn.run(API_TARGET, host, port, proxy_headers, forwarded_allow_ips)`; docs/DECISIONS.md:713 (W9 item 11) records uvicorn 0.58's defaults as kept: `ws_max_size` 16 MiB, ping interval 20 s, ping timeout 20 s, per-message deflate on. So the frame size cap cannot be enforced only in the app: the library reads a message of up to 16 MiB before the route sees it. `uvicorn.run(..., ws_max_size=...)` is the lever (tests/test_entrypoints.py:25-34 captures the kwargs and needs a case). A frame above the library cap closes 1009 by itself.
- services/api/tests/http/test_spike_s2_uvicorn.py:35-56 - the pattern for a real-uvicorn test: `uvicorn.Config(app_for(World()), host="127.0.0.1", port=0, lifespan="off")`, the `websockets` client, loopback only. uv.lock pins `websockets 15.0.1` (services/api/uv.lock, `specifier = "==15.0.1"`) and `asyncpg 0.32.0`.
- services/api/tests/db/test_uow.py:21-55 and tests/db/support.py - the real-database pattern: `migrated_db.engine(API)` per role, `TestDb`, `role_lock()` around anything that touches roles; the DB tests skip when Postgres is down unless `COTRAINING_REQUIRE_DB=1`.
- services/api/tests/fakes.py:1337-1485 - `FakeUnitOfWork` records appended events and undoes projection writes unless committed: the fake `notify` follows the same rule (queued, flushed to the in-memory bus on `commit`, dropped on rollback).
- services/api/tests/http/test_erasure_access.py:28, 67-76 and tests/http/test_pact_membership.py:74-82 - route enumerations iterate `APIRoute` only; a `WebSocketRoute` is outside them, so the live route needs its own enumeration test (below).

### External

- Platform design, read at the commit's sibling checkout: delivery/cotraining/design/ARCHITECTURE.md section 4 (lines 169-180): transport foreground only; token in the first frame, never the URL or query (T6); unauthenticated sockets close after 5 s; token expiry closes the socket; membership "at connect, at every `subscribe {pact_id}` and on every resume; leave or block closes the affected subscriptions (T5, T23)"; server frames `moment.triggered {moment_id, window_ends_at}`, `snap.captured {snap_id}`, `snap.ready {snap_id}`, `chat.item {item_id}`, `session.state {session_id, status}`, `streak.state {pact_id}`; client frames `auth`, `subscribe`, `moment.ack {moment_id}`, `ping`; "the socket is a hint channel; REST is the truth. After any reconnect the app refetches `GET /home` and the open session"; fan-out "Commands and jobs `NOTIFY` on `session:<id>` and `pact:<id>` inside their transaction (delivered on commit); each API replica holds one `LISTEN` connection"; limits "`ws_max_connections_per_user` (3), heartbeat `ws_heartbeat_seconds` (25), idle timeout, frame size cap, rate limit on client frames (T11)". TECH-SPEC:70-74 (ADR-02) and :128-129; PATTERNS section 3 item 3 (line 31) and section 8 (line 76: pool 5 + 1 listener per replica, B1ms `max_connections` is a VERIFY); THREAT-MODEL T5 (line 48: "the realtime channel subscribes per pact with a check at connect and at every resume"), T11 (line 59), T23 (line 90: "channel payloads are ids and events only, never media and never future moment times; message schema is validated on both ends"); build/WAVE-PLAN.md:127 (this slice, W10 row: "`/v1/live`, `LISTEN`/`NOTIFY`, limits, frame IDOR tests"); decisions/2026-12-31-2.md (cotraining-D12: lifts D6's build lock for the live channel, real users still locked).
- PostgreSQL 16 `NOTIFY` documentation, https://www.postgresql.org/docs/16/sql-notify.html (not fetched in this run: no network tool was used; the behaviours below are standard and are verified by the slice's own real-database tests, not assumed): a notification is delivered to listeners on commit of the notifying transaction, never on rollback; the payload is limited to under 8000 bytes; identical (channel, payload) pairs within one transaction are folded into one. The slice's payloads are ids and short codes, far below the limit, and the real-DB test pins both the commit-only delivery and a size guard.
- asyncpg 0.32.0 `Connection.add_listener(channel, callback)` runs a callback per notification on the connection's event loop; reached through the SQLAlchemy async engine as `(await conn.get_raw_connection()).driver_connection`. Not verified against the installed package in this run (no `uv sync` was run: research writes no code and the worktree has no `.venv`); the plan's first step is a ten-line probe in the real-DB test.

### Conventions Observed

- One event per command, in the command's transaction, payload ids only - app/events.py:1-17, AGENTS.md:30, :113; the publish hook is a second consumer of that event, as `project` is.
- Port in `cotraining.app`, SQLAlchemy only under `cotraining.adapters` - AGENTS.md:29; so the hub depends on a `NotificationSource` port and `notify` is a method of the `UnitOfWork` port, never `sqlalchemy` in `app`.
- A new numeric rule is a `Settings` key marked "(proposal)" with its slice named, and `tests/test_settings.py` pins it - settings.py:180-182, tests/test_settings.py:114-117.
- A new route either depends on `current_user` or is on the public list with its reason; membership routes are enumerated from the schema - AGENTS.md:23. `/v1/live` is not in the schema; its own enumeration test replaces the rule (see Evidence above).
- Test first for domain logic, fakes for the app layer, a database twin for what touches SQL, the same checks on a real uvicorn for what depends on the library - AGENTS.md:95, :102; tests/http/test_spike_s2_uvicorn.py.
- Synthetic fixtures only (`user-synthetic-a`, `pact-demo-1`), tokens built at test time - AGENTS.md:98-100.
- A refusal that must not reveal existence has one body for every cause - deps.py:83-103, app/chat/commands.py:7-12.
- Source-text tests fold `\r\n` first (the Windows tree is CRLF) - CLAUDE.md:83.

## Design details the plan can take as settled

**Publish side.** `cotraining.app.live.signals.signals_for(event) -> tuple[LiveSignal, ...]` is pure. A `LiveSignal` is `(topics, frame)`: `topics` are `pact:<id>` and `session:<id>` strings, `frame` a closed dict of `type` plus named ids and states, built by an allow-list per event type, never by copying the event payload (so a future payload key can never leak: T23, and the `fire_at`/moment rule is structural). The notification payload is `{"v":1,"signals":[...]}` JSON on channel `ct_live`, one `pg_notify` per signal, each far below 8000 bytes; a test asserts the byte size and the key set.

| Event type (existing) | Frame | Topics |
| --- | --- | --- |
| `session_started` | `session.state {session_id, pact_id, status: "live"}` | `session:<id>`, `pact:<id>` |
| `session_submitted` | `session.state {..., status: "submitted"}` | same |
| `session_verified` | `session.state {..., status: "verified"}` | same |
| `session_disputed` | `session.state {..., status: "disputed"}` | same |
| `session_missed` | `session.state {..., status: "missed"}` | same |
| `rescue_claimed` | `session.state` for the rescue row, status from the event | same |
| `user_blocked` | internal `access.changed {user_ids, pact_ids}` (never sent to a client) | replica-level |
| `user_erasure_requested` | internal `access.changed {user_ids}` | replica-level |
| leave (`pact_ended`) and other pact-ending events | internal `access.changed {pact_ids}` | replica-level |
| later: `snap_captured`, snap processed, `moment_triggered` | `snap.captured`, `snap.ready`, `moment.triggered` | added by `wp4-media-pipeline` and the moment job |

The status in a frame comes from the event type (a closed map), not from a payload field. A `session_verified` that flips an original `missed` to `rescued` (AGENTS.md:109) emits the verified frame for the row; the client re-reads. `moment.triggered` is own-session only (ARCHITECTURE 4) and carries no count of moments left; this slice neither produces nor forwards it.

**Subscribe side.** The listener (`adapters/db/listen.py`) holds one engine connection for the process's life, `LISTEN ct_live`, and passes each payload to the hub, which parses it defensively (a malformed or unknown payload is dropped and counted by class, never logged with its text) and delivers by topic. A drop of the connection retries with backoff (`ws_listen_retry_seconds`); after a reconnect, notifications in the gap are lost by design, so the hub sends every socket a `resync` frame (REST stays the truth, ARCHITECTURE 4). The listener starts on the first accepted socket and stops when the last closes, so a replica with no socket holds no listener connection and scale-to-zero is unaffected.

**Socket protocol.** Accept, then wait `ws_auth_timeout_seconds` (5, ARCHITECTURE 4) for one text frame `{"type":"auth","token":...}`; anything else, a bad or admin token, an erased user (`access_open` false) or the timeout closes the socket (an application close code in 4000-4999 for auth, 1008 for protocol, 1009 for size, 1013 for capacity; the planner fixes the table). The token's `exp` schedules a close at expiry (the client reconnects with a fresh token). Client frames: `subscribe {pact_id}` and `subscribe {session_id}` (checked now: `is_member` plus no block between the pair, and `can_see_session` plus the same block test), `unsubscribe`, `ping` (answered `pong`; the heartbeat is the client's `ping` every `ws_heartbeat_seconds`, the server closes after `ws_idle_seconds` without any client frame), and `moment.ack` is accepted and ignored until the moment job exists. A refused subscribe answers the one `not_found` error frame and leaves the socket open (counted against the rate limit). A subscription whose check later fails (access signal, or every `subscribe` again after a reconnect) is dropped with `unsubscribed {topic}`; the session subscription is dropped after its terminal frame. On reconnect there is no replay: the client calls the existing reads (`GET /v1/sessions/{session_id}`, `GET /v1/pacts/{pact_id}/weeks/current`, `GET /v1/pacts/{pact_id}/timeline`; the spec's `GET /home` does not exist on this tree).

**Limits (T11), all in `Settings`.** Per user connections: `ws_max_connections_per_user` (3), counted per replica in the hub before `accept` the way the spike counts (spike_s2.py:55-60); at most two replicas (ARCH-EVALUATION:57) so the account-wide bound is 6. Message size: new key, enforced twice: `ws_max_size` on uvicorn (library level, before the app sees bytes) and a text-length check in the route. Rate: new keys for client frames per window; exceeding closes 1008. Idle timeout, auth timeout and subscriptions per socket: new keys. Heartbeat: the existing 25 s. Maximum socket age needs no key: the token's 15 minutes (`access_token_minutes`, settings.py:129) bound it.

**Tests the plan must contain.**

- Pure: `signals_for` closed map, allow-listed keys, no payload key copied, size bound (a property over every event type the map names).
- App/fake (Starlette `TestClient.websocket_connect`, as test_spike_s2.py): auth timeout, bad token, expired token, erased user, admin token refused; subscribe matrix; delivery only on commit (fake bus); `resync` after a listener gap; limits (per-user cap and the evicted-or-refused rule, size, rate, idle, subscriptions). "Nothing arrives" is asserted by FIFO: send `ping`, receive `pong`, and assert no frame came before it.
- Frame IDOR matrix (the AC-X7 analogue for frames): user B of another pact, a non-member, a user whose pact is blocked or left, the partner before the week locks, and a user holding a valid token for the wrong pact; each (a) gets the identical `not_found` frame as for a random UUID and (b) after a signal is published for the victim's pact and session receives no frame. Plus an enumeration test that every WebSocket route of the app is `/v1/live` or the S-2 echo, so a new one cannot skip the auth frame.
- Database twin as `ct_api` and as `ct_jobs` on a migrated test database: a command's `pg_notify` reaches a real `LISTEN` only after commit, not after rollback; a tick step's event notifies; the payload stays under the size bound; `ct_api` cannot be shown to need any new grant (`tests/db/test_grants.py` unchanged).
- Real uvicorn, loopback, `websockets` client (pattern of test_spike_s2_uvicorn.py): connect, auth, subscribe, receive a frame for a real command's commit, 1009 on an oversize frame (proves the `ws_max_size` wiring), `/spike/s2/ws` still behaves as before.
- Unchanged and still green: `tests/http/test_spike_s2*.py`, `tests/test_openapi_auth.py`, `tests/http/test_erasure_access.py`.

**Conflict surface with the parallel slices.** `wp4-media-pipeline` (migration 0016) will add its own store to `UnitOfWork`, `_HandlerView`, `FakeUnitOfWork`, `Container` and a snap event; `wp1-signin-live`, `wp7-*` touch composition, settings and AGENTS.md. Keep this slice's additions to those shared files to appended blocks (one new port property, one new `Container` field with a default, one new settings group, one AGENTS.md bullet, one DECISIONS section) so the integration rebase is a union, and do not reorder anything. `tests/test_settings.py` counts keys per group (line 156): expect an integration edit there.

## Alternatives Evaluated

### Alternative A: a Postgres trigger on `domain_events` that issues `pg_notify`

- Summary: one trigger on `domain_events` notifies for every appended row, so no command or `run_command` changes.
- Pros: no app change at the publish side; also catches events written outside `run_command`.
- Cons: needs a migration (and a grants change to `domain_events`, which is append-only and guarded, 0001), forbidden by the task ("No migration: if a NOTIFY needs a trigger, issue pg_notify from the command instead"); the trigger would see raw payloads (more risk of leaking a key); the mapping from event to topic lives in SQL.
- Rejected because: the task rules it out, and the Python hook in `run_command` already sees every event (events.py:157) with a pure, testable mapping.

### Alternative B: one `pg_notify` call inside each command handler

- Summary: each `CheckInService` and `PactService` handler calls `uow.notify` itself.
- Pros: explicit per command.
- Cons: `_HandlerView` deliberately forwards no writer other than the projection ports (events.py:74-130); the tick steps and every future command (media, moment job) must each remember to publish; a forgotten call is a silent missed frame; touches many files shared with the parallel slices.
- Rejected because: a central hook cannot be forgotten and keeps the diff small in the shared files.

### Alternative C: per-pact and per-session channels (`LISTEN pact:<id>`), as ARCHITECTURE 4 words it

- Summary: `NOTIFY` on `pact:<id>` and `session:<id>`, each replica `LISTEN`s on the ids its sockets hold.
- Pros: Postgres filters; matches the spec's wording.
- Cons: channel names are SQL identifiers, so dynamic `LISTEN`/`UNLISTEN` needs quoting, ids are 36 characters (identifier limit 63), subscribe/unsubscribe races on one connection, and a connection drop must re-issue every `LISTEN`. At two replicas and a handful of testers there is no load to filter.
- Rejected because: one channel plus an in-memory topic map is simpler and has one failure mode (the listener drop); the topic names `pact:<id>` and `session:<id>` survive as the in-payload topic strings, so the spec's model holds. The deviation is recorded in the DECISIONS section.

### Alternative D: a separate listener process or an in-process queue instead of `LISTEN`

- Summary: an external broker (Redis, Service Bus) or a polling loop over `domain_events`.
- Pros: broker semantics (replay, ack).
- Cons: a new service and dependency (ARCH-EVALUATION:76 "no broker at this scale"), or polling latency against AC-4.13's 10 s p90, and `ct_api` cannot read event content anyway (AGENTS.md:114).
- Rejected because: the accepted architecture is `LISTEN`/`NOTIFY` (ADR-02) and no dependency may be added.

### Alternative E: the token in the query string or an HTTP header at the handshake

- Summary: authenticate before `accept`, so a bad caller gets HTTP 401/404.
- Pros: reuses `current_user`; rejects early.
- Cons: forbidden by T6 and ARCHITECTURE 4 (a token in a URL lands in access logs, which Log Analytics keeps for 30 days); a React Native WebSocket cannot be assumed to send custom headers on every platform.
- Rejected because: the accepted design is first-frame auth with a 5 s timeout.

## Open Decisions for the User

None blocks the build; each has a recommendation the plan takes unless David says otherwise.

- Per-user connection cap behaviour and scope - options: refuse the new socket (1013) or evict the oldest. Recommendation: evict the oldest, because the usual cause is a zombie socket after a network change (the 25 s ping and the idle timeout take up to `ws_idle_seconds` to clear it), and refusing would lock the user out of live updates meanwhile. The cap is counted per replica (no shared state on min 0 to 2 replicas), so the account-wide bound is 3 x replicas; say if a global count is wanted (it would need an advisory-lock or table design and is not in the task).
- Proposed numbers (not in the spec): auth timeout 5 s (ARCHITECTURE 4), idle timeout 75 s (three heartbeats), frame size cap 2048 bytes (an access token is a few hundred bytes; `credential_field_max_chars` 8192 is for provider ID tokens, not these), client frames 20 per 10 s, 8 subscriptions per socket, listener retry 5 s. Recommendation: take them as proposals in `Settings`, as other W slices did.
- Optional frames now: `streak.state {pact_id}` (from `week_closed`) and `chat.item {item_id}` (from `chat_message_sent`, `chat_reaction_added`). The task lists only live-session commands. Recommendation: ship `session.state` only; add the rest as rows in the signal table when a screen needs them (it is one table row and one test each).
- The refused-subscribe shape: an error frame with the socket left open versus closing the socket. Recommendation: error frame, open (a mistaken client keeps its other subscriptions), rate-limited.
- Token expiry closes the socket (ARCHITECTURE 4), so a client reconnects every 15 minutes. An in-socket `auth` refresh frame would avoid that but is not in the spec. Recommendation: follow the spec; revisit with the mobile slice.
- ARCHITECTURE 4's `GET /home` does not exist here. Recommendation: document the existing reads as the pull path; a home read is a later API slice.
- The S-2 findings (the KEDA queue rule starts a job before a delayed message is visible, docs/spikes/S-2.md:120) are about the moment job, not this channel. Whether an open WebSocket keeps a min-0 replica alive (`ws-survives-2h`) is still unmeasured (S-2.md:116); the live channel is built on that assumption (ADR-02), and it is measured later against the built feature (D12). Recommendation: no change here; carry it as a hosted-dev check.

## Potential Next Research

- Hosted behaviour of the listener connection - Reason: the ingress idle timeout, the B1ms `max_connections` and whether Container Apps scale-out resets the listener are VERIFY items (PATTERNS 8, S-2.md:80) that only the hosted dev environment answers. Reference: docs/spikes/S-2.md "What is VERIFY", PATTERNS section 8.
- Global per-user connection count across replicas - Reason: the per-replica cap is a bound of 3 x replicas; a global one needs shared state. Reference: THREAT-MODEL T11.
- A `GET /v1/home` read for the reconnect pull - Reason: ARCHITECTURE 4 assumes it; today the client composes three reads. Reference: ARCHITECTURE.md:176.
- Moment and snap frames - Reason: `moment.triggered` is own-session only and must never reveal a future moment; its producer is the moment job. Reference: ARCHITECTURE 4, THREAT-MODEL T7 and T23, `wp4-media-pipeline`.
- Checks for the verification run - `node scripts/check.mjs` needs `uv sync --project services/api` and `npm ci` first (the worktree has no `.venv`); the DB tests need the compose Postgres, and the task's retry rule (up to 12 retries on `XX000` on `ct_owner`, a deadlock or a jest timeout under load, each retry noted) applies. Reference: CLAUDE.md "Commands", the task text.
