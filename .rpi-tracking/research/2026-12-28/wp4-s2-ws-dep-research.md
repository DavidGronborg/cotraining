<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-s2-ws-dep | agent: research:wp4-s2-ws-dep -->
# Research: wp4-s2-ws-dep (lock `websockets==15.0.1`, prove a real upgrade)

**Commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14
**Branch:** run/wp4-s2-ws-dep
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-s2-ws-dep)
**Date:** 2026-12-28

The S-2 spike route `/spike/s2/ws` only works hosted if uvicorn has a WebSocket library. David's networked session added `websockets==15.0.1` to `services/api/pyproject.toml` and `services/api/uv.lock` (uncommitted in this worktree). This slice proves the lock and adds a loopback test of a real upgrade. The repo has a CLAUDE.md; verification is `node scripts/check.mjs` (services/api/AGENTS.md "Commands").

## Scope and Success Criteria

- Scope in: lock check, a uvicorn loopback upgrade test in `services/api/tests`, S-2.md precondition 5, `services/api/AGENTS.md` mentions, a DECISIONS section, a changes-log note on image growth. Out: `apps/`, `packages/`, `infra/`, `scripts/spikes/`, re-locking, any deploy or network.
- Assumptions: the uncommitted lock change stays as given; the venv from `uv sync --offline` is the test environment.
- Success criteria for this research:
  - the planner can write the test without re-investigating uvicorn's protocol choice;
  - the negative control is defined.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs --repo <worktree> --term websockets --term ws-dep --term spike_s2` gave 197 hits, all dispositioned as related: tracking files of the earlier slice `wp4-spike-s2-hosted` (r1 to r4, which deferred the dependency, DECISIONS W8 decision 3) and the `wp4-spike-s2-minors` union review that names this follow-up. None adds the dependency or an upgrade test; commit 0, branch 0 hits. The only same-change content is the uncommitted diff in this worktree.
- Task kind: change - STAGE-INPUT taskKind; hardens the existing spike route.
- Premise: CONFIRMED - (a) the dependency is absent at HEAD and present in the worktree: `git diff` adds `"websockets==15.0.1"` at services/api/pyproject.toml:15 and a `websockets` package block to services/api/uv.lock; (b) uvicorn answers an upgrade only with `websockets` or `wsproto`: services/api/.venv/Lib/site-packages/uvicorn/protocols/websockets/auto.py sets `AutoWebSocketsProtocol = None` when neither imports; (c) the route refuses with the flag off before accept: services/api/cotraining/http/spike_s2.py:50-52; (d) no test starts a real uvicorn: tests/test_entrypoints.py:31 monkeypatches `uvicorn.run`, and tests/http/test_spike_s2.py uses Starlette's `TestClient`, which needs no library.

## Research Questions

- Is the lock consistent and does `websockets` 15.0.1 import? Yes: `uv lock --check --project services/api --offline` printed `Resolved 46 packages in 1ms` (exit 0); `uv sync --offline` printed `Checked 45 packages`; `uv run python -c "import websockets,uvicorn"` printed `15.0.1 0.58.0`, run today.
- Which protocol class does uvicorn pick with the library installed? `WebSocketsSansIOProtocol` (auto.py, the `else` branch).
- How does a flag-off refusal look to a real client? The route closes before accept; a real client sees HTTP 403 (spike_s2.py docstring lines 12-13; AGENTS.md env table row `COTRAINING_SPIKE_S2`).
- Can uvicorn serve the app with no configuration? `cotraining.http:app` builds its container lazily (cotraining/http/__init__.py docstring) and the spike route reads no container.

## Selected Approach

One new test module, `services/api/tests/http/test_spike_s2_uvicorn.py`, running `uvicorn.Server` in-process on `127.0.0.1` with port 0 and connecting with the `websockets` asyncio client.

**Rationale:** only a real server reaches uvicorn's protocol selection, which is what the missing library broke; `TestClient` bypasses it (test_spike_s2.py imports it). Port 0 avoids fixed-port collisions with other suites (AGENTS landmine: suites bind fixed ports). The client is the library under test, installed by the lock.

**Pattern reference:** tests/http/test_spike_s2.py:35-47 (fixtures `app`, `flag_on` via `monkeypatch.setenv(SPIKE_S2_ENV, "on")`, `app_for(World())`), and `asyncio_mode = "auto"` (pyproject.toml:54).

**Implementation impact (preview, not a plan):**

- An async fixture: `uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", lifespan="off")`, `server = uvicorn.Server(config)`, `asyncio.create_task(server.serve())`, wait until `server.started`, read the port from `server.servers[0].sockets[0].getsockname()[1]`; teardown sets `server.should_exit = True` and awaits the task.
- Test 1 (flag on): `websockets.asyncio.client.connect("ws://127.0.0.1:<port>/spike/s2/ws")`, send `synthetic-s2:ping`, expect the same text back. Also assert `config.ws_protocol_class is not None`, the check that isolates uvicorn's side with a clear message.
- Test 2 (flag off and unset): connect raises `websockets.exceptions.InvalidStatus` with status 403.
- The flag is read per connection (cotraining/adapters/spike.py docstring), so `monkeypatch.setenv` in the test process applies to the in-process server.
- mypy strict covers `tests` (pyproject.toml:49) and the `websockets` package ships `py.typed` (checked in the venv).
- The literal scan covers `cotraining/` only (DECISIONS W0 decision 4), so test literals are free.
- Docs: docs/spikes/S-2.md line 39 (precondition 5) rewritten as locked by this slice (line 31 open question 5 and line 62 need a touch to stay true); services/api/AGENTS.md has no dependency list, only the Stack table and the `/spike/s2/ws` sentence in the overview, so add one clause there; DECISIONS gets a new section after the W8 spike section (which ends before `## David's decisions`, line 751), closing W8 decision 3 (and 14, 16 where they say deferred).
- Image growth: the websockets 15.0.1 cp312 manylinux wheel, about 0.18 MB (the lock's wheel sizes are 175-183 KB), pure addition; state it in the changes log.

## Evidence

### Codebase

- services/api/pyproject.toml:15 - `"websockets==15.0.1"` added, uncommitted.
- services/api/uv.lock - `websockets` package block with cp312 wheels and a `requires-dist` entry, uncommitted.
- services/api/cotraining/http/spike_s2.py:46-62 - flag check, cap check, accept, echo; frames must start with `synthetic-s2:` (spike_s2.py:35).
- services/api/cotraining/entrypoints.py:36-43 - the api role runs `uvicorn.run(API_TARGET, ...)` with defaults, so `ws="auto"`.
- docs/spikes/S-2.md:39 - precondition 5 says the dependency is not in `uv.lock`; line 31 lists it as open question 5; line 62 mentions the missing library.
- docs/DECISIONS.md:699-749 - W8 section; decision 3 defers the dependency; decisions 14 and 16 say it stays deferred.
- services/api/AGENTS.md - overview paragraph describes `/spike/s2/ws`; no dependency list.

### External

- None needed; no network used.

### Conventions Observed

- Tests mirror the source tree under `tests/http/` and set the flag with `monkeypatch.setenv` (test_spike_s2.py:42-44).
- DECISIONS sections are headed `## W<n> decisions (slice <slug>, <date>)` with numbered items (DECISIONS.md:699).

## Alternatives Evaluated

### Alternative A: raw-socket handshake client (stdlib only)

- Summary: send the HTTP upgrade and parse frames by hand.
- Pros: with the library uninstalled the control fails at the server, not at the client import.
- Cons: hand-written masking and framing is more code and its own bug source.
- Rejected because: the `ws_protocol_class is not None` assertion gives the same isolation with less code.

### Alternative B: subprocess `python -m cotraining.entrypoints api` on a free port

- Summary: closest to production.
- Pros: runs the real entrypoint.
- Cons: a free-port pick races, process teardown on Windows is fragile, slower.
- Rejected because: the in-process server uses the same protocol selection, and the entrypoint's call is covered by tests/test_entrypoints.py:35.

### Alternative C: Starlette `TestClient` only

- Rejected because: it needs no library and passes today without the dependency, so it proves nothing about this slice.

## Open Decisions for the User

- None blocking. Negative control proposal: `uv pip uninstall` websockets in the services/api env (or hide it with `sys.modules["websockets"] = None`), run the new test, expect failure, then `uv sync --project services/api --offline` to restore (sync worked offline today). Record it in the changes log. An uninstall also breaks the client import, so the `ws_protocol_class` assertion is the part that isolates uvicorn's side.
- If `tests/db` fails with `setting the password of role ct_owner failed (SQLSTATE XX000)`, it is a concurrent run: wait, rerun, log it.

## Potential Next Research

- uvicorn's ping defaults for the sansio class during the 2 h hold - Reason: W8 decision 11 recorded the defaults (ping 20 s) when the library choice was open; auto now picks `websockets-sansio`. Reference: DECISIONS.md W8 decision 11; auto.py.
