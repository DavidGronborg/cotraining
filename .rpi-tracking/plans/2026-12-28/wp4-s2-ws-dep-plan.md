<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-s2-ws-dep | agent: plan:wp4-s2-ws-dep -->
# Implementation Plan: wp4-s2-ws-dep (lock `websockets==15.0.1`, prove a real uvicorn upgrade)

**Research:** `.rpi-tracking/research/2026-12-28/wp4-s2-ws-dep-research.md`
**Date:** 2026-12-28
**Task kind:** change - hardens the existing S-2 spike route so the hosted api can answer a WebSocket upgrade (STAGE-INPUT taskKind)
Recurrence verdict: DOWN - the class "a route that passes TestClient but cannot be served by the real server" goes down because a loopback uvicorn upgrade test fails whenever the WebSocket library leaves the lock

## Overview

Keep David's uncommitted `websockets==15.0.1` lock change, prove it is consistent offline, and add a loopback test that starts a real uvicorn server and completes (flag on) or is refused (flag off) a real WebSocket upgrade on `/spike/s2/ws`, with the docs and a DECISIONS section saying the dependency is now locked.

## Objectives

### User Requirements

- "Confirm the lock is consistent (`uv lock --check` or the offline equivalent) and that websockets 15.0.1 imports." — Source: task (1)
- "Add a test that proves uvicorn answers a real WebSocket upgrade with the library installed: start the app with uvicorn on 127.0.0.1 on a free port inside the test, with COTRAINING_SPIKE_S2=on, connect with a real client to /spike/s2/ws, send a `synthetic-s2:` frame and get the echo; and with the flag off, the upgrade is refused. Loopback only, no external network." — Source: task (2)
- "Update docs/spikes/S-2.md precondition 5 to say the dependency is now locked (name this slice), and services/api/AGENTS.md if it lists dependencies." — Source: task (3)
- "A short DECISIONS section for the slice. Note the image grows by the websockets wheel; say so in the changes log." — Source: task (4)
- "Keep that change as it is; do not re-lock (no network here)." — Source: task preamble
- "Verification: node scripts/check.mjs exits 0 with the slice staged; negative control: with websockets uninstalled from the env (or the import blocked), the new upgrade test fails; record it in the changes log." — Source: task

### Derived Objectives

- The test isolates uvicorn's side of the failure (protocol selection), not only the client import — Derived from: research §Selected Approach (`config.ws_protocol_class is not None`) and §Alternatives A.
- The test never binds a fixed port and never hangs the chain — Derived from: research §Selected Approach (port 0) and the repo having no pytest-timeout plugin (services/api/pyproject.toml `[tool.pytest.ini_options]`).
- The DECISIONS section closes W8 decision 3 (and the "stays deferred" wording of 14 and 16) — Derived from: research §Evidence docs/DECISIONS.md:699-749.

## Root Cause and Fix

N/A - change, not a bug: the dependency was deliberately deferred by W8 decision 3 (no network in that slice); this slice lands the lock David produced and proves it.

## Context

### Files this plan touches

- `services/api/pyproject.toml` — read-only here (David's uncommitted one-line add at line 15, kept byte for byte; staged with the slice)
- `services/api/uv.lock` — read-only here (David's uncommitted `websockets` block, kept byte for byte; staged with the slice)
- `services/api/tests/http/test_spike_s2_uvicorn.py` — add (the loopback upgrade test)
- `services/api/tests/http/test_spike_s2.py` — read-only reference (fixture pattern, lines 31-44)
- `services/api/tests/http/conftest.py` — read-only reference (`app_for`, line 81)
- `services/api/cotraining/http/spike_s2.py` — read-only reference (flag check before accept, lines 46-52; `open_connections()`)
- `services/api/cotraining/adapters/spike.py` — read-only reference (`SPIKE_S2_ENV`, read per connection)
- `services/api/.venv/Lib/site-packages/uvicorn/protocols/websockets/auto.py` — read-only reference (`AutoWebSocketsProtocol`, used by the negative control)
- `docs/spikes/S-2.md` — modify (precondition 5 at line 39; one clause on open question 5 at line 31, see Open Decisions)
- `services/api/AGENTS.md` — modify (Stack table row "Framework" at line 12; one clause after the `/spike/s2/ws` sentence in the Overview, line 5)
- `docs/DECISIONS.md` — modify (new section `## W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)` inserted directly before `## David's decisions`, line 751)
- `.rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-changes.md` — add (Implement's log: lock check output, image growth, negative controls, any db-test retry)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` (worktree of C:/dev/cotraining) — the commands below come from them, not from the platform.
- `services/api/pyproject.toml` `[tool.ruff.lint]` (`S` rules: bind 127.0.0.1, never 0.0.0.0), `[tool.mypy] strict = true` covers `tests`, pytest `asyncio_mode = "auto"` with function-scoped loops.
- DECISIONS heading convention `## W<n> decisions (slice <slug>, <date>)` with numbered items (DECISIONS.md:676, 691, 699).
- cotraining-D6 bounds: no deploy, `az`, `gh`, `eas`, no external network (loopback only), no git remote, synthetic frames only, no secrets.

### External dependencies

- `websockets` 15.0.1 (locked by David; ships `py.typed`; asyncio client `websockets.asyncio.client.connect`, refusal raises `websockets.exceptions.InvalidStatus`) — research §Research Questions.
- `uvicorn` 0.58.0 (`uvicorn.Config`, `uvicorn.Server`, `Server.started`, `Server.servers`, `Server.should_exit`; `ws="auto"` picks `WebSocketsSansIOProtocol` with websockets installed) — research §Research Questions.
- `uv` with the existing cache, offline (`uv lock --check --offline` exited 0 and `uv sync --offline` worked in research).

## Adjacent Code

- `services/api/tests/http/test_spike_s2.py` — the TestClient suite for the same route; unchanged, because it proves the route's behaviour without any library and stays the fast, detailed suite (caps, close codes). The new module adds only the server-side proof.
- `services/api/cotraining/entrypoints.py:36-43` — `uvicorn.run(API_TARGET, ...)` with `ws="auto"` default; unchanged, the test uses the same default so it exercises the production protocol choice.
- `services/api/tests/test_entrypoints.py:31` — monkeypatches `uvicorn.run`; unchanged, it covers the entrypoint's call, not the upgrade.
- `services/api/cotraining/http/spike_s2.py` — unchanged; its module-level `_open` counter is shared, so the new test waits for `open_connections() == 0` after each connection to leave no state for the TestClient suite.
- `scripts/spikes/s2/` — the harness that reads the hosted `ws` rows; unchanged (forbidden by ownership), and it needs no change: it already treats a missing library as `open-failed`.

## Simplest Version Considered

The smallest change is the given lock plus one flag-on test that starts uvicorn on port 0 and echoes one frame. This plan adds: the flag-off refusal test (the task asks for it, and it proves the refusal is a 403 handshake rejection to a real client, which the TestClient suite cannot show), the `ws_protocol_class` assertion (so the negative control can fail on uvicorn's side with the client still importable), bounded waits (no pytest-timeout plugin exists, and a hung server would stall `check.mjs`), and the three doc touches the task names.

## Implementation Checklist

### [ ] Phase 1: Environment and lock

<!-- parallelizable: false -->

- [ ] Step 1.1: Confirm the worktree diff is David's and only David's at `services/api/pyproject.toml` and `services/api/uv.lock`
  - Why: task preamble "Keep that change as it is"; research §Start Gates premise (a).
  - Success: `git -C C:/dev/af-wt/wp4-s2-ws-dep diff --stat -- services/api` lists those two files only, pyproject one insertion; record `git hash-object` of both (expected `8b4929e8…` and `0ba43d6f…`, STAGE-INPUT `since.dirty`).
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep hash-object services/api/pyproject.toml services/api/uv.lock`
- [ ] Step 1.2: Install from the existing lock, offline, and check the lock
  - Why: task (1); research §Research Questions (both commands exited 0 today).
  - Success: `uv sync --project services/api --frozen --offline` exits 0; `uv lock --check --project services/api --offline` exits 0 and prints `Resolved 46 packages`; the two hashes from Step 1.1 are unchanged afterwards. Paste both outputs in the changes log.
  - Validation: the two commands above, then Step 1.1's `hash-object` again.
- [ ] Step 1.3: Confirm the import and the protocol uvicorn picks
  - Why: task (1); research §Research Questions (auto picks `WebSocketsSansIOProtocol`).
  - Success: prints `15.0.1 0.58.0` and a class name that is not `None`.
  - Validation: `uv run --directory services/api --frozen python -c "import websockets, uvicorn; from uvicorn.protocols.websockets.auto import AutoWebSocketsProtocol as A; print(websockets.__version__, uvicorn.__version__, A)"`

### [ ] Phase 2: Loopback upgrade test

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `services/api/tests/http/test_spike_s2_uvicorn.py` with a module docstring (what it proves, why TestClient cannot: it needs no WebSocket library; loopback only; synthetic frames) and an async fixture `served` that builds `app_for(World())`, `uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", lifespan="off")` (ws left at its default `"auto"`), `server = uvicorn.Server(config)`, runs `asyncio.create_task(server.serve())`, waits for `server.started` inside `asyncio.timeout(10)` (polling `asyncio.sleep(0.01)`; if the task finished early, re-raise its exception), reads the port from `server.servers[0].sockets[0].getsockname()[1]`, yields `(config, port)`, and in teardown sets `server.should_exit = True` and awaits the task inside `asyncio.timeout(10)`.
  - Why: task (2) "start the app with uvicorn on 127.0.0.1 on a free port inside the test"; research §Selected Approach (in-process `uvicorn.Server`, port 0; Alternative B rejected).
  - Success: the fixture yields a bound loopback port and the server stops at teardown; no fixed port literal in the file.
  - Validation: `uv run --directory services/api --frozen pytest tests/http/test_spike_s2_uvicorn.py -q`
- [ ] Step 2.2: Add `test_uvicorn_echoes_a_synthetic_frame_over_a_real_upgrade` (flag on via `monkeypatch.setenv(SPIKE_S2_ENV, "on")`, set before connecting): assert `config.ws_protocol_class is not None` with the message `uvicorn found no WebSocket library: websockets must be in services/api/uv.lock (wp4-s2-ws-dep)`; then `async with websockets.asyncio.client.connect(f"ws://127.0.0.1:{port}/spike/s2/ws", open_timeout=5) as ws`, `await ws.send("synthetic-s2:ping")`, `assert await asyncio.wait_for(ws.recv(), 5) == "synthetic-s2:ping"`; after the block, wait (bounded, 5 s) until `spike_s2.open_connections() == 0`.
  - Why: task (2) flag-on clause; research §Selected Approach test 1; Adjacent Code (`_open` is shared module state).
  - Success: the test passes; the frame is the only text sent and it starts with `synthetic-s2:`.
  - Validation: as Step 2.1.
- [ ] Step 2.3: Add `test_uvicorn_refuses_the_upgrade_while_the_flag_is_not_on`, parametrised over unset (`monkeypatch.delenv(SPIKE_S2_ENV, raising=False)`) and `"off"`: `pytest.raises(websockets.exceptions.InvalidStatus)` around the connect, then `assert refused.value.response.status_code == 403` and `spike_s2.open_connections() == 0`.
  - Why: task (2) "with the flag off, the upgrade is refused"; spike_s2.py docstring lines 8-10 (a real client sees HTTP 403); research §Research Questions.
  - Success: both parameters pass with status 403.
  - Validation: as Step 2.1.
- [ ] Step 2.4: Make the module clean under the repo's tools
  - Why: services/api/AGENTS.md "Commands" (ruff, format, mypy strict over `tests`).
  - Success: all three exit 0 with no `# type: ignore` and no `noqa` added.
  - Validation: `uv run --directory services/api --frozen ruff check`, `uv run --directory services/api --frozen ruff format --check`, `uv run --directory services/api --frozen mypy`

### [ ] Phase 3: Docs and decisions

<!-- parallelizable: false -->

- [ ] Step 3.1: Rewrite precondition 5 in `docs/spikes/S-2.md` (line 39) to say the hosted api can serve a WebSocket because slice `wp4-s2-ws-dep` locked `websockets==15.0.1` in `services/api/pyproject.toml` and `services/api/uv.lock` (added by David's networked session with `uv add`), proven by `services/api/tests/http/test_spike_s2_uvicorn.py` against a real uvicorn; the image built for step 2 must contain that commit. Drop the "Before step 2 … run `uv add` …" instruction. Keep the precondition's number and bold lead.
  - Why: task (3); research §Evidence docs/spikes/S-2.md:39.
  - Success: line 39 names `wp4-s2-ws-dep` and no longer says the dependency is missing from `uv.lock`; precondition 4 (line 38) is untouched byte for byte.
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep diff -U0 -- docs/spikes/S-2.md` shows only the lines named in Steps 3.1-3.2.
- [ ] Step 3.2: Append to open question 5 in `docs/spikes/S-2.md` (line 31) the clause "settled: locked by slice `wp4-s2-ws-dep`" (Open Decisions OD-2). Leave line 62 ("when the library is missing") unchanged: it is conditional and stays true.
  - Why: research §Selected Approach "line 31 open question 5 … need a touch to stay true".
  - Success: line 31 says the question is settled and names the slice.
  - Validation: as Step 3.1.
- [ ] Step 3.3: In `services/api/AGENTS.md`, change the Stack row `| Framework | FastAPI, Pydantic v2, uvicorn |` to name `websockets` as uvicorn's WebSocket library (since W9, `wp4-s2-ws-dep`), and add one clause after the `/spike/s2/ws` sentence of the Overview: uvicorn serves the upgrade with `websockets` (locked), proven by `tests/http/test_spike_s2_uvicorn.py`.
  - Why: task (3) "services/api/AGENTS.md if it lists dependencies"; research §Selected Approach (no dependency list, only the Stack table and the overview sentence).
  - Success: both edits present; no other line of the file changes.
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep diff -U0 -- services/api/AGENTS.md`
- [ ] Step 3.4: Insert `## W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)` into `docs/DECISIONS.md` directly before `## David's decisions` (line 751), after the W8 section. One intro sentence (wave W9d; nothing deployed, measured or called; cotraining-D6), then numbered items: (1) `websockets==15.0.1` is a runtime dependency, locked by David's networked session with `uv add` and taken as given, not re-locked; this closes W8 decision 3 and the "stays deferred" wording of W8 decisions 14 and 16; (2) `websockets` over `wsproto`: uvicorn's `auto` prefers it, its sansio protocol is what the hosted api now runs; (3) the proof is an in-process uvicorn on 127.0.0.1, port 0, with the `websockets` client, because TestClient passes without any library; the `ws_protocol_class` assertion separates a missing server library from a client failure; (4) the image grows by the websockets cp312 manylinux wheel, about 0.18 MB (the lock's wheel sizes), pure addition; (5) the ping defaults of the sansio protocol for the 2 h hold are not re-measured here (W8 decision 11 recorded them when the library was open): the hosted `ws` run measures them.
  - Why: task (4); research §Selected Approach (DECISIONS placement, image growth, potential next research).
  - Success: the section exists with those five items; no other section changes.
  - Validation: `git -C C:/dev/af-wt/wp4-s2-ws-dep diff -U0 -- docs/DECISIONS.md` shows one inserted block.

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Run the new module and the existing spike suite together, then the repo check with the slice staged
  - Why: task "Verification: node scripts/check.mjs exits 0 with the slice staged".
  - Commands: `uv run --directory services/api --frozen pytest tests/http/test_spike_s2.py tests/http/test_spike_s2_uvicorn.py -q`; `git -C C:/dev/af-wt/wp4-s2-ws-dep add services/api/pyproject.toml services/api/uv.lock services/api/tests/http/test_spike_s2_uvicorn.py services/api/AGENTS.md docs/spikes/S-2.md docs/DECISIONS.md` (staging only, never a commit); `node scripts/check.mjs` from the worktree root.
  - Success: both exit 0. If `tests/db` fails with `setting the password of role ct_owner failed (SQLSTATE XX000)`, wait, rerun, and log it as a concurrent run.
- [ ] Step 4.2: Negative control A (server side, client intact): run the new module with uvicorn's auto protocol forced to `None`, as a missing library leaves it, without editing any file
  - Commands: `uv run --directory services/api --frozen python -c "import sys, pytest, uvicorn.protocols.websockets.auto as a; a.AutoWebSocketsProtocol = None; sys.exit(pytest.main(['-q', 'tests/http/test_spike_s2_uvicorn.py']))"`
  - Success: exits non-zero; the flag-on test fails on the `ws_protocol_class` assertion message. Paste the failing line in the changes log.
- [ ] Step 4.3: Negative control B (the task's form): uninstall websockets from the services/api env, run the module, restore
  - Commands: `uv pip uninstall --python services/api/.venv websockets`; `uv run --directory services/api --no-sync pytest tests/http/test_spike_s2_uvicorn.py -q` (expect non-zero: the import fails); `uv sync --project services/api --frozen --offline`; then rerun the module (expect 0) and `git hash-object services/api/pyproject.toml services/api/uv.lock` (expect Step 1.1's hashes).
  - Success: fails while uninstalled, passes after restore, lock bytes unchanged. Record all four results in the changes log.
- [ ] Step 4.4: Fix minor issues inline (lint, format, an obvious type error) and rerun Step 4.1
- [ ] Step 4.5: For anything beyond minor (a uvicorn API that differs from research, a refusal that is not 403, a hang): stop, document in the changes log, hand back to Review
- [ ] Step 4.6: Write the changes log's notes: the lock check output, the image growth (websockets 15.0.1 cp312 manylinux wheel, about 0.18 MB, a pure addition to the image), both negative controls, any `ct_owner` retry, and that the build and test commands came from the worktree's CLAUDE.md and services/api/AGENTS.md

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The lock is consistent offline — Command: `uv lock --check --project services/api --offline` — Traces to: task (1)
- websockets 15.0.1 imports and uvicorn's auto protocol is not None — Command: Step 1.3's `python -c` — Traces to: task (1)
- A real uvicorn echoes a `synthetic-s2:` frame with the flag on and answers 403 with it unset or `off` — Command: `uv run --directory services/api --frozen pytest tests/http/test_spike_s2_uvicorn.py -q` — Traces to: task (2)
- The repo check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- The new test fails without a WebSocket library on the server side and with websockets uninstalled — Command: Steps 4.2 and 4.3 — Traces to: task negative control
- David's lock change is byte for byte as given — Command: `git hash-object services/api/pyproject.toml services/api/uv.lock` equals `8b4929e82ad634aa3187840e01d6dd2308986dd2` and `0ba43d6fd2c1879a3a8f6fd2144c0c95abdc925e` — Traces to: task preamble

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The hosted `ws` rows of S-2 no longer read `open-failed` for want of a library — How to verify: David's networked S-2 run (runbook steps 2-7) after this slice lands and an image is built from it — Traces to: S-2 precondition 5
- The docs read true — How to verify: read S-2.md lines 31 and 39, the AGENTS.md Stack row and overview clause, and the new DECISIONS section against the diff — Traces to: task (3), (4)

## Testing

Characterisation: the existing `tests/http/test_spike_s2.py` suite is the behaviour to preserve (flag gating, caps, close codes); it runs unchanged beside the new module in Step 4.1 and must stay green. The new module adds two tests (flag on: echo; flag unset or `off`: 403) against a real uvicorn on loopback port 0, with every wait bounded by `asyncio.timeout`. The full chain is `node scripts/check.mjs` (sync, ruff, format, mypy, pytest and the repo's other steps). Negative controls: A forces uvicorn's auto protocol to `None` in a one-off process (the flag-on test must fail on the `ws_protocol_class` assertion); B uninstalls websockets and restores it offline (the module must fail, then pass).

Why it was not caught: N/A - change; the dependency was deferred on purpose (W8 decision 3) and TestClient needs no library, so nothing could catch it before.

## Falsifiable Verification

- The lock is consistent and unchanged. Fails when: `uv lock --check --offline` exits non-zero or prints that the lock needs updating, or either `git hash-object` differs from the STAGE-INPUT hashes.
- uvicorn answers a real upgrade on `/spike/s2/ws` with the flag on. Fails when: the flag-on test reports `InvalidStatus`, a timeout, `ConnectionClosed`, or a received text other than `synthetic-s2:ping`.
- The flag still refuses a real client. Fails when: the flag-off test's connect succeeds, or `InvalidStatus.response.status_code` is not 403.
- The test depends on the server-side library. Fails when: Step 4.2's run exits 0, or Step 4.3's uninstalled run exits 0.
- The test leaves no state or process behind. Fails when: `spike_s2.open_connections()` is not 0 after a test, or the teardown's `asyncio.timeout(10)` raises.
- The slice passes the repo check. Fails when: `node scripts/check.mjs` exits non-zero for a reason other than a logged-and-rerun `ct_owner` concurrent run.

## Bug Class and Guard

N/A - change, not a bug fix; no class fix count applies.

## Risks

- Rebase onto main 600ee3f conflicts: 600ee3f inserted `## W9 decisions (slice wp4-spike-s2-minors, …)` at the same spot before `## David's decisions`, and changed S-2.md precondition 4 (line 38), adjacent to precondition 5 (line 39). — Mitigation: the integrator resolves both by keeping both sides as they are (both W9 sections, main's precondition 4 and this slice's precondition 5), which the seal reads as `rebased`; Implement edits no line beyond those named so the conflict stays a pure keep-both.
- uvicorn 0.58's `Server` internals (`started`, `servers`) differ from research's reading. — Mitigation: Step 2.1 runs the module immediately; on a mismatch, Step 4.5 (stop and document), never a sleep-based fallback.
- A hung server or client stalls `check.mjs` (no pytest-timeout plugin). — Mitigation: every wait inside `asyncio.timeout` or `open_timeout`; teardown bounded.
- Uvicorn installs signal handlers in `serve()`; on Windows a Ctrl-C during the test may be captured. — Mitigation: in-process server on the main thread under pytest-asyncio, the same as uvicorn's own tests; no signal sent by the test.
- Negative control B leaves the env without websockets. — Mitigation: Step 4.3 restores with `uv sync --frozen --offline` (worked offline in research) and reruns the module before moving on.
- Concurrent slices share the compose Postgres. — Mitigation: the `ct_owner` SQLSTATE XX000 rule (wait, rerun, log); the new test touches no database.

## Open Decisions (resolve before implementing)

- OD-1: Which app the test serves. — Recommended: `app_for(World())` from `tests/http/conftest.py`, the pattern of `test_spike_s2.py`; the production `cotraining.http:app` builds the same router with a lazy container the route never reads, and its entrypoint call is covered by `tests/test_entrypoints.py`. Impact if deferred: none; either app runs the same route and the same uvicorn protocol choice.
- OD-2: Whether to touch S-2.md open question 5 (line 31), outside the task's "precondition 5" wording. — Recommended: yes, one clause "settled: locked by slice `wp4-s2-ws-dep`", because otherwise the runbook asks David a question this slice answers. Impact if deferred: a stale open question in the runbook David follows.
- OD-3: DECISIONS heading. — Recommended: `## W9 decisions (slice wp4-s2-ws-dep, 2026-12-28)`, the convention the other W9 slices use (DECISIONS.md:676, 691); the wave label W9d goes in the intro sentence. Impact if deferred: none.

## Out of Scope

- Re-locking or changing `services/api/pyproject.toml` / `services/api/uv.lock` — Reason: task "do not re-lock (no network here)"; David's change is kept as given.
- `apps/`, `packages/`, `infra/`, `scripts/spikes/` (including the harness's `ws` handling and the Dockerfile) — Reason: task file ownership.
- Building, pushing or deploying an image, or the hosted S-2 run — Reason: cotraining-D6 bounds (no deploy, `az`, `gh`, `eas`, network); the runbook is David's.
- Tuning uvicorn's WebSocket ping settings for the 2 h hold — Reason: research §Potential Next Research; the hosted `ws` run measures the defaults first.
- S-2.md line 62 ("when the library is missing") — Reason: conditional and still true.
- Commit, push or any git remote — Reason: the main session owns commits; D6 forbids a remote.
