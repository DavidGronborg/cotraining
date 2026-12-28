<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted | agent: plan:wp4-spike-s2-hosted -->
# Implementation Plan: Spike S-2 (E4-0) measurement harness and runbook

**Research:** `.rpi-tracking/research/2026-12-27/wp4-spike-s2-hosted-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind`; a harness and a runbook, no existing behaviour changes
Recurrence verdict: DOWN - hosting choices resting on unverified platform behaviour go down because a committed harness turns each S-2 VERIFY into a recorded pass or fail against a quoted threshold, and spike-only code reaching a deploy switched on goes down because three guards (code policy, template default, verify.mjs refusal) each fail a test when removed

Worktree `C:/dev/af-wt/wp4-spike-s2-hosted` (external repo cotraining, branch `run/wp4-spike-s2-hosted`, base d5c9e20). Every path below is relative to it. The rules are its `CLAUDE.md` and `AGENTS.md` files; verification is `node scripts/check.mjs` (CLAUDE.md Commands). This stage had no Agent tool; the planner re-checked the research's load-bearing citations in its own context (below, "Verified by the planner").

Verified by the planner (2026-12-27, at d5c9e20):

- `scripts/check.mjs:33-37` collects only `scripts/*.test.mjs` (non-recursive `readdirSync`), so a test under `scripts/spikes/s2/` would never run. Handled by Step 4.1 (Open Decision 6).
- `services/api/pyproject.toml:6-15` pins most runtime dependencies with `==` (fastapi and uvicorn with `>=`); no `websockets` or `wsproto` in `uv.lock`; a `websockets` 15.0.1 wheel sits in the local uv cache (`wheels-v7/pypi/websockets`). `check.mjs` runs `uv sync --frozen` (line 93 of the step list), so the lock must carry the new package.
- `services/api/AGENTS.md` Boundaries, last bullet: "D6: no camera, upload, queue consumption, push or WebSocket code before C1 to C4 close." The record says a spike is not WP4 implementation and David confirms that reading (`delivery/cotraining/design/ARCH-EVALUATION.md:154,163`). The slice amends the AGENTS line with a named spike exception and records it as an assumption (Open Decision 5).
- `tests/test_openapi_auth.py:26-47` enumerates operations from the OpenAPI schema only; a WebSocket route is not in the schema, so the public list does not change. Step 2.4 asserts the route stays out of the schema.
- `infra/main.bicep:98-101,586,743-768,799-822`: storage `stcotraining<suffix>`, queues `moment-fires` and `media-jobs`, `ca-cotraining-api`, `caj-cotraining-moment` (polling 5 s, max 8 executions), `caj-cotraining-media` (polling 10 s, max 3); workspace `log-cotraining` (line 126); output `storageAccountName` (line 860).
- `infra/main.dev.bicepparam:42` has `devSignin = 'on'`: committed parameters may turn on a guarded flag only where `verify.mjs` checks every guard input; the spike flag gets no such allowance (it is refused on, always).
- Node in this session is v24.11.1; CLAUDE.md requires 22.13+, which has a global `WebSocket` client (stable since 22.4; the script asserts `typeof WebSocket === 'function'` and fails with a clear message otherwise).

## Overview

Add a flag-gated synthetic WebSocket echo route to the API, a zero-dependency Node harness under `scripts/spikes/s2/` that a later session with `az` runs against the hosted environment and that writes timings and a pass or fail per quoted threshold, offline tests for its parsing and verdicts, the `spikeS2` Bicep parameter (default off, refused on by `infra/verify.mjs`), the runbook `docs/spikes/S-2.md`, and the slice's DECISIONS section, measuring nothing in this slice.

## Objectives

### User Requirements

- "spike S-2 (E4-0) as a measurement harness and runbook, not a measurement" — Source: task.
- "what S-2 must show (job start latency for the moment and media jobs from a trigger, WebSocket keep-alive through the Container Apps ingress across idle periods and a scale-from-zero, GHCR image pull time on a cold start), each with the pass threshold the platform record states (quote it with its source; if the record states none, say so and propose one as an open question for David, never decide it)" — Source: task.
- "(1) a synthetic-only spike endpoint or job mode needed to measure the WebSocket keep-alive, behind a settings flag that is off by default and refused outside the spike (no real user data, no pact data, echo of synthetic frames only), with tests" — Source: task.
- "(2) a measurement script under scripts/spikes/s2/ (zero-dependency Node, or Python in the api's uv env) that a later session with az and network access runs against the hosted environment and that writes a results file with timings and pass or fail per threshold; offline unit tests for its parsing and verdict logic with recorded synthetic samples" — Source: task.
- "(3) docs/spikes/S-2.md: the runbook (exact commands, in order, for the session in C:/dev/cotraining that holds az: enable the flag, deploy, run, collect, disable the flag, redeploy), the cost note (no SKU, replica or retention change; apiMinReplicas stays 0; the spike may set minReplicas only if the record says S-2 needs it, and then the runbook resets it and names the cost), and where the results go" — Source: task.
- "Record decisions in a new `W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` section in docs/DECISIONS.md" — Source: task.
- Bounds: "no deploy, no az, gh or eas call, no cloud or network call from this slice, no git remote; synthetic only; no secrets; no camera, media capture or push code; the spike flag defaults off everywhere and infra/verify.mjs refuses it on in the committed parameters" — Source: task.
- Verification: "`node scripts/check.mjs` exits 0 with the slice staged (including node infra/verify.mjs); negative controls: the spike endpoint answers with the flag off (fails its test); the committed parameters with the flag on (verify fails); a recorded sample over a threshold reads pass (fails its verdict test)" — Source: task.

### Derived Objectives

- The hosted API can serve a WebSocket at all: add `websockets` to the API's runtime dependencies, locked offline — Derived from: research §Codebase (`pyproject.toml`, no WebSocket library) and Open Decision 1.
- No `minReplicas` change: the record asks whether an open socket keeps a min-0 replica alive, so raising it would void the question — Derived from: research §Codebase (`main.bicep:41`), `ARCH-EVALUATION.md:57,151`.
- The harness cleans up what it starts (queue messages, job executions) because the jobs consume nothing and a left message keeps spawning executions — Derived from: research §Codebase (`main.bicep:757-768`, `jobs/heartbeat.py:62`).
- A results file never holds a token, a connection string or a real identifier — Derived from: research §Plan inputs (runbook order) and CLAUDE.md Rules (no secrets).
- The harness refuses any target other than the CoTraining hosted environment (subscription `AgentFabrikken-Central`, resource group `rg-cotraining`, app `ca-cotraining-api`) — Derived from: `docs/DECISIONS.md` David's decisions (O1 paragraph) and the platform rule that no test calls a foreign endpoint.

## Root Cause and Fix

N/A - new work (a spike harness), no defect.

## Context

### Files this plan touches

- `services/api/cotraining/adapters/spike.py` — add: `SPIKE_S2_ENV = "COTRAINING_SPIKE_S2"`, `ON = "on"`, `spike_s2_enabled() -> bool` (true only for the exact value `on`).
- `services/api/cotraining/http/spike_s2.py` — add: `router` with `WebSocket /spike/s2/ws`, synthetic prefix check, caps, connection counter, `SETTINGS_PROVIDER` hook.
- `services/api/cotraining/http/__init__.py` — modify: import `spike_s2`, `application.include_router(spike_s2.router)`, docstring line.
- `services/api/cotraining/settings.py` — modify: three spike keys with comments naming the W8 decision.
- `services/api/tests/test_settings.py` — modify: `EXPECTED` gains the three keys; count 85 → 88 and its comment.
- `services/api/tests/http/test_spike_s2.py` — add: route tests (flag off, wrong flag values, echo, refusals, caps, schema absence).
- `services/api/pyproject.toml` — modify: `"websockets==15.0.1"` in `dependencies`.
- `services/api/uv.lock` — modify (generated by `uv lock --offline`, never by hand).
- `services/api/AGENTS.md` — modify: spike route paragraph, the env variable row, and the D6 bullet's spike exception.
- `infra/main.bicep` — modify: `param spikeS2 string = 'off'` with `@allowed` and description; api env entry emitted only when `spikeS2 == 'on'`.
- `infra/main.dev.bicepparam` — modify: `param spikeS2 = 'off'` with a comment pointing at `docs/spikes/S-2.md`.
- `infra/verify.mjs` — modify: `spikeS2Problems(templateText, paramText)`, its run-step, its self-test rows, header comment.
- `infra/AGENTS.md` — modify: one line on `spikeS2` and its verify rule.
- `scripts/check.mjs` — modify: `SCRIPT_TESTS` also collects `scripts/spikes/*/*.test.mjs` (Open Decision 6).
- `scripts/spikes/s2/lib.mjs` — add: thresholds, parsers, percentile, verdicts, redaction, results builder (pure).
- `scripts/spikes/s2/measure.mjs` — add: CLI (`preflight`, `jobs`, `ws`, `pulls`, `verdict`), injectable runner and clock.
- `scripts/spikes/s2/s2.test.mjs` — add: offline tests over the samples and a fake runner.
- `scripts/spikes/s2/samples/*.json` — add: recorded synthetic samples (az-shaped execution lists, queue put answers, system-log rows, ws traces, results files).
- `docs/spikes/S-2.md` — add: the runbook.
- `docs/DECISIONS.md` — modify: new section `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` inserted before `## David's decisions` (line 643 at d5c9e20).
- Read-only: `services/api/cotraining/adapters/auth/dev_signin.py`, `adapters/auth/config.py`, `composition.py`, `entrypoints.py`, `tools/scan.py`, `tests/http/conftest.py`, `tests/test_openapi_auth.py`, `scripts/hosting-secrets.test.mjs`, `scripts/deploy-workflow.test.mjs`, `scripts/ci-workflow.test.mjs`, `.github/workflows/deploy.yml`, `docs/DEPLOY.md`; platform record `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/` (ARCH-EVALUATION, ARCHITECTURE, TECH-SPEC, HOSTING, COST, THREAT-MODEL, build/WAVE-PLAN.md), never edited.

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (root) — D6 bounds, synthetic names only (`user-synthetic-a`), no secrets, a DECISIONS section per slice.
- `services/api/AGENTS.md` — module boundaries (config in `cotraining.adapters`, routes in `cotraining.http`), every number in `cotraining.settings` (AC-X1), ruff, mypy strict.
- `infra/AGENTS.md` — optional env emitted only when its parameter is set; `--self-test` proves every scan still fires.
- `services/api/tools/scan.py` — AC-X4 clock guard (domain roots only; the spike route is outside them) and LIT001 (no settings default written as a numeric literal outside `settings.py`).
- Node scripts: ES modules, pure exported functions, `node:test`, zero dependencies, argument arrays never through a shell string (`scripts/check.mjs` header, `scripts/secret-scan.mjs`).
- Files are LF; tests that read source text fold `\r\n` first (`verify.mjs` `paramLiteral`).

### External dependencies

- `websockets` 15.0.1 (PyPI), from the local uv cache with `uv lock --offline`; uvicorn picks it for `ws="auto"`. Its version support in uvicorn 0.58 is read from the installed uvicorn source in `.venv`, not from the web.
- Node 22.13+ global `WebSocket` and `node:test`.
- Azure CLI (`az containerapp`, `az containerapp job`, `az storage message`, `az monitor log-analytics query`) — used only by the later session through the runbook; this slice calls none of them. Command shapes are VERIFY items in the runbook.
- Unverified platform facts, all labelled VERIFY in the runbook and never relied on by a verdict: Container Apps ingress idle timeout (about 4 min), KEDA cooldown (about 5 min), the system-log wording for image pulls, uvicorn's default WebSocket ping interval (read from `.venv` in Step 2.2).

## Adjacent Code

- `services/api/cotraining/adapters/auth/dev_signin.py:36-46` — the precedent policy (off unless `on`); not changed. The spike policy is simpler (no passphrase, no allow-list) because it carries no identity.
- `services/api/cotraining/entrypoints.py:37-44` — `uvicorn.run(...)` with default WebSocket settings; not changed. Its defaults (ping interval and timeout) are recorded in the runbook because they decide what "silent" means on the wire.
- `services/api/cotraining/composition.py` — the production graph; not changed. The spike route needs no container and no database.
- `services/api/tests/test_openapi_auth.py:26-36` — the public list; not changed, because WebSocket routes are not in the schema (Step 2.4 proves it).
- `infra/verify.mjs:194-212` `devSigninProblems` — the pattern `spikeS2Problems` mirrors; not changed.
- `infra/main.bicep:471-560` `apiEnv` — gains one conditional entry; other entries unchanged.
- `.github/workflows/deploy.yml:86-100` — deploys the committed parameter file with no override; not changed. That is why the runbook turns the flag on with `az containerapp update --set-env-vars` and a later `deploy.yml` run restores the template.
- `services/api/cotraining/jobs/moment.py`, `jobs/heartbeat.py` — the moment and media jobs stay idle heartbeats; not changed. The harness observes their executions only.
- `packages/contracts/openapi.json` — not changed (no schema change); the `contracts` step of `check.mjs` proves it stale-free.

## Simplest Version Considered

The smallest version is the runbook alone plus a script that prints `az` output. It meets none of the verdict requirements (no pass or fail per threshold, no offline tests) and cannot measure keep-alive, because the API serves no WebSocket today. This plan adds: one echo route (the only server code S-2 needs), the `websockets` dependency (without it uvicorn refuses the upgrade), pure verdict logic with recorded samples (the task's negative control needs it), the Bicep parameter and verify rule (the task's bound), and cleanup in the harness (a left message keeps spawning executions). It leaves out a time-boxed flag, a spike container app and authentication on the route (research Alternatives C and D; Open Decision 4).

## Implementation Checklist

### [ ] Phase 1: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 1.1: Install per CLAUDE.md: `uv sync --project services/api` and `npm ci`; confirm the Bicep CLI (`az bicep version` is a local CLI call, no cloud call; if absent, record it and stop at Phase 7, since `check.mjs` needs it).
  - Why: task "Install what CLAUDE.md says before running checks"; CLAUDE.md Commands.
  - Success: both commands exit 0.
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 1.2: Baseline: `node scripts/check.mjs` on the untouched tree; record the result in the changes log (a red baseline is recorded, not fixed).
  - Why: characterisation before any change (CLAUDE.md non-negotiable 2).
  - Success: exit status and any failing step recorded.
  - Validation: `node scripts/check.mjs`

### [ ] Phase 2: API spike route

<!-- parallelizable: false -->

- [ ] Step 2.1: Add the dependency `"websockets==15.0.1"` to `services/api/pyproject.toml` `dependencies`, then `uv lock --project services/api --offline` and `uv sync --project services/api`. If the offline lock cannot resolve, stop this step: do not edit `uv.lock` by hand, do not lock online (no network call), record it in the changes log, and continue with Steps 2.2 to 2.5 (the in-process tests do not need the library); the runbook then lists the dependency as a precondition (Open Decision 1).
  - Why: research §Codebase (uvicorn without a WebSocket library) and Open Decision 1.
  - Success: `uv.lock` lists `websockets` 15.0.1; `uv run --directory services/api python -c "import websockets"` exits 0.
  - Validation: `uv run --directory services/api python -c "import websockets, uvicorn; print(websockets.__version__)"`
- [ ] Step 2.2: Read uvicorn's WebSocket defaults from the installed source (`services/api/.venv/Lib/site-packages/uvicorn/config.py`: `ws_ping_interval`, `ws_ping_timeout`, `ws_max_size`) and note them in the changes log for the runbook (Step 5.1) and DECISIONS (Step 6.1).
  - Why: research §External (what "silent" means on the wire is unverified); offline only.
  - Success: three values with their file and line in the changes log.
  - Validation: (manual verification)
- [ ] Step 2.3: Add three keys to `services/api/cotraining/settings.py` in a new block `# Spike S-2 (W8, wp4-spike-s2-hosted)` after the check-in block: `spike_s2_frame_max_bytes: int = 256`, `spike_s2_connections_max: int = 4`, `spike_s2_connection_max_seconds: int = 10800` (3 h, above the 2 h the record tests), each with a comment `# W8 spike-s2 decision <n>: ...`. Then `uv run --directory services/api python -m tools.scan`; if LIT001 reports a collision with a literal elsewhere under `cotraining/`, move that key to the nearest value that passes (for example 255, 5, 10799) and record the value in DECISIONS.
  - Why: AC-X1 (every number in settings; `services/api/AGENTS.md`), research §Implementation impact.
  - Success: `Settings().spike_s2_connection_max_seconds == 10800` (or the recorded alternative); scan clean.
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 2.4: Update `services/api/tests/test_settings.py`: the three keys in `EXPECTED` under `# Spike S-2 (W8, wp4-spike-s2-hosted)`; count `85` → `88`; the comment gains `+ 3 spike keys`.
  - Why: research §Codebase (`test_settings.py:121`); Conventions Observed.
  - Success: `test_exactly_the_expected_keys` and the parametrised key tests pass.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 2.5: Add `services/api/cotraining/adapters/spike.py` with a module docstring (the flag, its exact value, "read per connection so a revision's env change applies without a code change", no secret): `SPIKE_S2_ENV = "COTRAINING_SPIKE_S2"`, `ON = "on"`, `def spike_s2_enabled() -> bool: return os.environ.get(SPIKE_S2_ENV) == ON`.
  - Why: task "behind a settings flag that is off by default and refused outside the spike"; pattern `adapters/auth/config.py:18-24`, `dev_signin.py:36-46`.
  - Success: unset, `""`, `"On"`, `"true"`, `"1"`, `" on"` read false; `"on"` reads true (tested in Step 2.7).
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.6: Add `services/api/cotraining/http/spike_s2.py`: module docstring (synthetic echo only, off by default, D6 spike exception with its DECISIONS reference, never in OpenAPI, no auth by design, Open Decision 4); `SYNTHETIC_PREFIX = "synthetic-s2:"`; `SETTINGS_PROVIDER: Callable[[], Settings] = Settings` (tests replace it); a per-process `_open = 0` counter; `router = APIRouter()` with `@router.websocket("/spike/s2/ws")` handler that, in order: (a) if not `spike_s2_enabled()` closes before accept with code 1008 (policy violation) and returns, so the handshake is refused; (b) if `_open >= settings.spike_s2_connections_max` closes before accept with 1013 (try again later); (c) accepts, increments `_open` and decrements it in `finally`; (d) inside `asyncio.timeout(settings.spike_s2_connection_max_seconds)` loops on `websocket.receive()`: a text frame that starts with `SYNTHETIC_PREFIX` and whose UTF-8 length is at most `spike_s2_frame_max_bytes` is sent back unchanged; a text frame without the prefix closes with 1008; an oversize text frame closes with 1009; a binary frame closes with 1003; a disconnect returns; (e) on the timeout closes with 1000 and reason `"spike-s2 duration cap"`. No logging of frame contents, no clock call, no database, no container.
  - Why: task "(1) ... echo of synthetic frames only"; research §Selected Approach; `tools/scan.py` (no clock call needed: `asyncio.timeout` is a monotonic deadline, and the route is outside the domain roots).
  - Success: the route module imports with no configuration; ruff and mypy clean.
  - Validation: `uv run --directory services/api ruff check && uv run --directory services/api mypy`
- [ ] Step 2.7: Mount it in `services/api/cotraining/http/__init__.py`: `from cotraining.http import ... spike_s2`; `application.include_router(spike_s2.router)` after `stats.router`; one docstring sentence ("``/spike/s2/ws`` is the S-2 spike's synthetic WebSocket echo, refused unless ``COTRAINING_SPIKE_S2=on``, never in the schema; docs/spikes/S-2.md").
  - Why: research §Codebase (`http/__init__.py:41-60`).
  - Success: `create_app` returns an app with a `WebSocketRoute` at `/spike/s2/ws`.
  - Validation: `uv run --directory services/api pytest tests/test_openapi.py tests/test_openapi_auth.py`
- [ ] Step 2.8: Add `services/api/tests/http/test_spike_s2.py` using `fastapi.testclient.TestClient` on `app_for(World())` (from `tests/http/conftest.py`) and `monkeypatch`:
  - `test_flag_unset_refuses_the_handshake` — `monkeypatch.delenv("COTRAINING_SPIKE_S2", raising=False)`; `client.websocket_connect("/spike/s2/ws")` raises `WebSocketDisconnect` with code 1008 (the task's first negative control).
  - `test_only_the_exact_value_on_opens_it` — parametrised over `"", "On", "ON", "true", "1", " on", "yes"`: each refused with 1008.
  - `test_flag_on_echoes_a_synthetic_frame` — `setenv(..., "on")`; send `"synthetic-s2:1:client"`; receive the same text.
  - `test_a_frame_without_the_prefix_closes_1008`, `test_an_oversize_frame_closes_1009` (a prefixed frame one byte over `spike_s2_frame_max_bytes`, and one at the cap echoes), `test_a_binary_frame_closes_1003`.
  - `test_the_connection_cap_refuses_one_more` — `SETTINGS_PROVIDER` replaced with `lambda: dataclasses.replace(Settings(), spike_s2_connections_max=1)`; with one connection open, a second raises `WebSocketDisconnect` 1013; after the first closes, a new one opens (counter released).
  - `test_the_duration_cap_closes_the_socket` — `spike_s2_connection_max_seconds=1`; after connect, `receive()` gets a close with 1000 within the test (no sleep longer than needed: the server's deadline, not a client sleep, ends it).
  - `test_the_route_is_not_in_the_schema` — `"/spike/s2/ws"` not in `app.openapi()["paths"]` and no path starting `/spike`.
  - `test_spike_s2_enabled_reads_only_on` — the adapter function over the same values as above.
  - Synthetic values only; no user, pact or token in any frame.
  - Why: task "(1) ... with tests" and the first negative control; research §Evidence.
  - Success: all pass; temporarily changing `spike_s2_enabled()` to `return True` makes `test_flag_unset_refuses_the_handshake` fail (negative control, Phase 7).
  - Validation: `uv run --directory services/api pytest tests/http/test_spike_s2.py`
- [ ] Step 2.9: Update `services/api/AGENTS.md`: in Overview, one sentence for the spike route; in the env variable table, a row `COTRAINING_SPIKE_S2` (`on` exactly opens `/spike/s2/ws`; anything else refuses; never set in a committed file; docs/spikes/S-2.md); amend the D6 bullet: "... or WebSocket code before C1 to C4 close, except the S-2 spike's synthetic echo `/spike/s2/ws` (W8 spike-s2 decision 1; the record's ARCH-EVALUATION section 8: a spike is not WP4 implementation, David confirms)".
  - Why: CLAUDE.md non-negotiable 7 (docs ship with code); research Assumption 1.
  - Success: the three edits present; `tests/test_layout.py` still passes.
  - Validation: `uv run --directory services/api pytest tests/test_layout.py`

### [ ] Phase 3: Infra flag

<!-- parallelizable: true -->

- [ ] Step 3.1: In `infra/main.bicep`, after the dev sign-in parameters (line 88): `@description('COTRAINING_SPIKE_S2 on the api: on opens the S-2 spike\'s synthetic WebSocket echo /spike/s2/ws (docs/spikes/S-2.md). Never on in a committed parameter file; infra/verify.mjs refuses it.')`, `@allowed(['off', 'on'])`, `param spikeS2 string = 'off'`. In `apiEnv`'s `concat(...)`, add `spikeS2 == 'on' ? [ { name: 'COTRAINING_SPIKE_S2', value: spikeS2 } ] : []` beside the dev sign-in block (lines 537-551); extend the comment at line 472 ("With spikeS2 off no spike variable is set (handshake refused)").
  - Why: task "infra/ only to pass the flag as a parameter defaulting off"; research §Implementation impact; Conventions (optional env only when set).
  - Success: `az bicep build --file infra/main.bicep` (local CLI, no cloud call) succeeds inside `verify.mjs`.
  - Validation: `node infra/verify.mjs`
- [ ] Step 3.2: In `infra/main.dev.bicepparam`, add after the dev sign-in block: a comment `// Spike S-2 (docs/spikes/S-2.md): stays off here; the runbook switches it on the running app, never in this file (infra/verify.mjs).` and `param spikeS2 = 'off'`.
  - Why: task bound "the spike flag defaults off everywhere".
  - Success: build-params succeeds.
  - Validation: `node infra/verify.mjs`
- [ ] Step 3.3: In `infra/verify.mjs`, add and export `spikeS2Problems(templateText, paramText)` after `devSigninProblems`: problems when the folded template lacks `^\s*param\s+spikeS2\s+string\s*=\s*'off'\s*$`; when the template lacks `spikeS2 == 'on'` (the env must be conditional); when `COTRAINING_SPIKE_S2` appears in the template more than once (one conditional entry only); when `paramLiteral(paramText, 'spikeS2') === 'on'` ("spikeS2 is on in the committed parameter file"). Wire it into the run after the dev sign-in step (`verify: SPIKE-S2 <problem>`, `verify: spike S-2 flag ok|FAIL (n problem(s))`, `failed += 1`). Add the header comment line. Add self-test rows: template default off and parameter `'off'` → 0; parameter file silent → 0; template default `'on'` → 1; parameter `'on'` → 1; env entry unconditional (the `spikeS2 == 'on'` text removed) → 1.
  - Why: task "infra/verify.mjs refuses it on in the committed parameters"; pattern `verify.mjs:194-212,412-416`; `infra/AGENTS.md` (self-test proves each scan fires).
  - Success: `node infra/verify.mjs --self-test` prints every new row `ok`; `node infra/verify.mjs` prints `spike S-2 flag ok (0 problem(s))`.
  - Validation: `node infra/verify.mjs --self-test && node infra/verify.mjs`
- [ ] Step 3.4: In `infra/AGENTS.md`, one line under the parameters or verify section: `spikeS2` (default `off`, `@allowed off|on`), emitted to the api only when on, refused on in `main.dev.bicepparam` by `verify.mjs` (`spikeS2Problems`); the runbook switches it on the running app with `az containerapp update` and a `deploy.yml` run restores the template.
  - Why: CLAUDE.md non-negotiable 7.
  - Success: line present.
  - Validation: (manual verification)

### [ ] Phase 4: Measurement harness

<!-- parallelizable: true -->

- [ ] Step 4.1: In `scripts/check.mjs`, extend `SCRIPT_TESTS` to also collect `scripts/spikes/<dir>/*.test.mjs` (one `readdirSync` of `scripts/spikes` with `withFileTypes`, directories only, sorted; absent directory reads as none), and update the comment above it and the `--fast` header line ("scripts test" covers `scripts/spikes/*/`). No other change to `check.mjs`.
  - Why: planner-verified `check.mjs:33-37` (non-recursive); task "offline unit tests" must run in the check; Open Decision 6.
  - Success: `node scripts/check.mjs` lists the spike test file in the `scripts test` step's output; `scripts/ci-workflow.test.mjs` still passes.
  - Validation: `node --test scripts/ci-workflow.test.mjs scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.2: Add `scripts/spikes/s2/lib.mjs` (pure, no I/O, no global clock), exporting:
  - `THRESHOLDS`: an array of `{ id, question, threshold, unit, source, quote, status }` where `status` is `stated` or `proposed`:
    - `job-moment-lead`: moment job execution start at most 90 s after the message became visible; `stated`; source `design/ARCH-EVALUATION.md:151`, quote "Does a Container Apps job start inside the 90 s lead from a delayed queue message"; the 90 is `moment_wake_lead_seconds` (TECH-SPEC:120).
    - `job-moment-fires`: 50 of 50 trials with lateness `max(0, start - (visible + 90))` at most 15 s; `stated`, combination `proposed` (Open Decision 2); quote "50 fires within 15 s of the drawn second".
    - `job-media-start`: media job start at most 90 s after visible; `proposed` (the record states none; Open Decision 3a).
    - `ws-survives-2h`: an open socket with the 25 s synthetic heartbeat (`ws_heartbeat_seconds`, TECH-SPEC:128) survives 7200 s and the api replica count stays at least 1 throughout with no HTTP traffic; `stated`; quote "WebSocket survives 2 h", and ARCHITECTURE.md:94 "an open WebSocket keeps the replica up (S-2)".
    - `ws-idle`: with no application frame, the socket survives each idle period 60, 180, 300 and 900 s and then echoes; `proposed` (Open Decision 3d; uvicorn protocol pings still flow, Step 2.2).
    - `ws-cold-first-echo`: from 0 replicas, first echo within 30 s of the connect call; `proposed` (Open Decision 3c).
    - `pull-time`: GHCR image pull duration on a cold start; no threshold in the record; result `report-only` (Open Decision 3b).
    - `pull-allowance`: projected monthly transfer (`pulls per execution x executions per month x image MB`) at most the allowance; source COST.md:41 (allowance marked VERIFY); result `needs-allowance` unless `--allowance-gb`, `--image-mb` and `--executions-per-month` are all given.
    - `snap-p90`: live snap visible to the partner within 10 s at p90; `stated` (ARCH-EVALUATION.md:151, `live_snap_target_seconds`); always `not-measured` here (no device, camera or push).
  - Parsers: `parseQueuePut(json)` → `{ id, popReceipt, timeNextVisible }`; `parseExecutions(json)` → `[{ name, startTime, status }]` sorted by start; `matchTrial(trial, executions)` → the first execution whose `startTime >= trial.timeNextVisible - slack` (slack 2 s, a named constant) not already matched; `parsePullRows(rows)` → `[{ time, execution, kind: 'pulling'|'pulled', seconds|null }]` with a tolerant regex (`/pull(ing|ed)\b.*?(?:in\s+([\d.]+)\s*(m?s))?/i`, seconds normalised); `parseWsTrace(events)` for the ws command's own event log.
  - Maths and verdicts: `percentile(values, p)` (nearest-rank, empty → null); `verdictFor(threshold, observed)` → `pass | fail | not-measured | needs-allowance | report-only`; `jobsVerdicts(trials)`, `wsVerdicts(trace)`, `pullsVerdicts(rows, inputs)`; a trial with no matched execution is a failure, never skipped.
  - Safety: `redact(text)` replaces GUIDs with `<guid>`, `stcotraining[a-z0-9]+` with `<storage>`, and any `*.azurecontainerapps.io` host with `<api-host>`; `assertClean(text)` throws on `/eyJ[A-Za-z0-9_-]{10,}|AccountKey=|SharedAccessSignature|[?&]sig=|DefaultEndpointsProtocol|password/i`.
  - `buildResults({ kind, commit, startedAt, finishedAt, measurements, verdicts })` → `{ spike: 'S-2', schema: 1, ... }`.
  - Hard caps as named constants: `MAX_TRIALS = 50`, `MAX_HOLD_SECONDS = 10800`, `MAX_IDLE_SECONDS = 900`.
  - Why: task "(2) ... writes a results file with timings and pass or fail per threshold"; research §Evidence table and Open Decisions 2-3.
  - Success: every function is exported and pure (no `Date.now`, no `process`, no `fs` import in `lib.mjs`).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.3: Add `scripts/spikes/s2/measure.mjs` (CLI; `#!/usr/bin/env node`, header comment with usage), built on `lib.mjs`, with `run(argv, { runner, clock, ws, write })` exported so tests inject every effect; `main` wires the real ones:
  - The `az` runner: `spawnSync` with an argument array; on win32 it runs `cmd.exe /d /s /c az ...` because `az` is `az.cmd`; every argument is a constant or matches `/^[A-Za-z0-9._:\/-]+$/` (resource names, times), else the runner throws before spawning; output parsed as JSON (`-o json`).
  - `preflight`: `az account show` must name subscription `AgentFabrikken-Central`; resource group `rg-cotraining` exists; finds the storage account (`az storage account list -g rg-cotraining`, name starts `stcotraining`), the api FQDN (`az containerapp show -n ca-cotraining-api -g rg-cotraining --query properties.configuration.ingress.fqdn`), the workspace id of `log-cotraining`, the api's `minReplicas` (must be 0) and whether `COTRAINING_SPIKE_S2` is set; prints each, writes nothing, exits 1 on any mismatch. Any other subscription or group is refused.
  - `jobs --job moment|media --trials N (default 50, capped at MAX_TRIALS) --lead 90 --cooldown 120`: per trial, `az storage message put --queue-name moment-fires|media-jobs --account-name <storage> --auth-mode login --content synthetic-s2-trial-<n> --visibility-timeout <lead>`; poll `az containerapp job execution list -n caj-cotraining-<job> -g rg-cotraining` every 2 s until a matching execution or 300 s; then always delete the message (`az storage message delete --id --pop-receipt`) and stop every execution the trial started (`az containerapp job stop --job-execution-name`), also on error and on Ctrl-C (`finally` plus a SIGINT handler); wait `--cooldown`; record `timeNextVisible` (storage server time) and `startTime` (Container Apps server time), so no local clock enters a latency.
  - `ws --hold 7200 (capped at MAX_HOLD_SECONDS) --idle 60,180,300,900 (each capped at MAX_IDLE_SECONDS) --sample-every 300`: asserts `typeof WebSocket === 'function'`; refuses unless the target host came from `preflight`'s `az` lookup of `ca-cotraining-api`; (a) cold: waits until `az containerapp replica list` shows 0 replicas (up to 900 s, else records `not-measured` for the cold row), connects to `wss://<fqdn>/spike/s2/ws`, times connect-to-first-echo with the injected monotonic clock; (b) idle: for each period, holds the socket with no frame, then sends `synthetic-s2:idle:<s>` and expects the echo within 10 s; records closes with code and reason; (c) hold: sends `synthetic-s2:hb:<n>` every 25 s for `--hold` seconds, samples the replica count every `--sample-every` s; records every close.
  - `pulls --since <ISO time> --image-mb <n> --allowance-gb <n> --executions-per-month <n>` (the last three optional): `az monitor log-analytics query --workspace <id> --analytics-query <constant KQL over ContainerAppSystemLogs_CL filtered to the four CoTraining app and job names and the time window>`; counts pulls per execution and pull seconds; saves the raw rows redacted.
  - Output: each command writes `docs/spikes/results/S-2-<command>-<UTC yyyymmddThhmmssZ>.json` (directory created if absent) and, for `jobs`, `ws` and `pulls`, a sibling `-raw.json` of the redacted `az` answers; every write goes through `redact` then `assertClean`; nothing is printed or written that holds a token, key or connection string. `--out-dir` overrides the directory (tests use a temporary one).
  - `verdict --in <results.json>`: recomputes the verdicts from a results file offline and prints one line per threshold `<id> <result> observed=<v> threshold=<t> (<status>, <source>)`; exit 0 when no `fail`, else 1.
  - Why: task "(2) a measurement script ... that a later session with az and network access runs against the hosted environment"; research §Plan inputs; Derived Objectives (cleanup, target refusal, clean results).
  - Success: `node scripts/spikes/s2/measure.mjs --help` prints usage and exits 0 with no `az` call; `node scripts/spikes/s2/measure.mjs verdict --in scripts/spikes/s2/samples/results-pass.json` exits 0.
  - Validation: `node scripts/spikes/s2/measure.mjs verdict --in scripts/spikes/s2/samples/results-pass.json`
- [ ] Step 4.4: Add recorded synthetic samples under `scripts/spikes/s2/samples/` (hand-written, az-shaped, synthetic names and the placeholder GUID `00000000-0000-4000-8000-000000000000` only): `queue-put.json`, `executions-moment.json` (50 trials, all inside 90 s), `executions-moment-late.json` (one trial at 91 s, one unmatched), `executions-media.json`, `pull-rows.json` (pulling and pulled lines, one without a duration), `ws-trace-pass.json`, `ws-trace-dropped.json` (a 1006 close at 4,700 s), `ws-trace-cold-slow.json` (first echo at 41 s), `results-pass.json`, `results-over.json`.
  - Why: task "offline unit tests ... with recorded synthetic samples".
  - Success: `node scripts/secret-scan.mjs` stays clean with the samples tracked or staged.
  - Validation: `node scripts/secret-scan.mjs`
- [ ] Step 4.5: Add `scripts/spikes/s2/s2.test.mjs` (`node:test`, `node:assert/strict`, style of `scripts/hosting-secrets.test.mjs`):
  - every threshold has a non-empty `source` and `quote` or `status: 'proposed'`; the stated ones carry the exact quotes above;
  - parsers over each sample; `matchTrial` never matches one execution twice; percentile on known values;
  - `jobsVerdicts` over `executions-moment.json` → `pass`; over `executions-moment-late.json` → `fail` for `job-moment-lead` and the unmatched trial counted as a failure (the task's third negative control: flipping the comparison in `verdictFor` makes this test fail);
  - `wsVerdicts`: pass trace → `ws-survives-2h` pass; dropped trace → fail; cold-slow → `ws-cold-first-echo` fail;
  - `pullsVerdicts` without allowance inputs → `needs-allowance`; with inputs under and over → pass and fail; `pull-time` → `report-only`; `snap-p90` → `not-measured` in every case;
  - `redact` removes the GUID, storage and host patterns; `assertClean` throws on each forbidden pattern (built from fragments in the test so the test file itself does not trip the secret scan) and passes on the samples;
  - `run(['jobs', ...])` with a fake runner: the argument arrays it sends name only `rg-cotraining`, `caj-cotraining-moment` and `moment-fires`; the message delete and the execution stop are sent even when the fake runner throws mid-trial; `--trials 500` is capped at 50; a subscription other than `AgentFabrikken-Central` makes `preflight` exit 1; the runner rejects an argument with a shell metacharacter before spawning; the fake `ws` and `write` capture output, so no socket and no file outside the temp dir is touched;
  - `run(['verdict', '--in', results-over.json])` exits 1 and `results-pass.json` exits 0.
  - Why: task "(2) ... offline unit tests for its parsing and verdict logic"; third negative control.
  - Success: all pass offline (no network: the test never constructs a real `WebSocket` or spawns `az`).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 5: Runbook

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `docs/spikes/S-2.md` with these sections:
  - **What S-2 must show** — the threshold table from `lib.mjs` `THRESHOLDS` (id, question, threshold, status, source with the quote); the two with no stated threshold said plainly and marked as David's open questions; live snap p90 marked not measured by this harness and why.
  - **Preconditions** — run from a session in `C:/dev/cotraining` that holds `az` (logged in to `AgentFabrikken-Central`) and network; clean `main` with this slice landed; the `image` workflow built this commit; `websockets` in `uv.lock` (Step 2.1); David's identity holds Storage Queue Data Message Sender and Reader on the storage account and Log Analytics Reader on `log-cotraining` (VERIFY; preflight fails without them); Node 22.13+.
  - **Commands, in order** — exact commands: (1) `node scripts/spikes/s2/measure.mjs preflight`; (2) `gh workflow run image` and wait for green; (3) `gh workflow run deploy.yml -f mode=what-if ...` then `-f mode=deploy -f tag=<sha>` per docs/DEPLOY.md (flag off); (4) enable: `az containerapp update --name ca-cotraining-api --resource-group rg-cotraining --set-env-vars COTRAINING_SPIKE_S2=on`, then `preflight` again shows it set; (5) `node scripts/spikes/s2/measure.mjs jobs --job moment --trials 50`; (6) `... jobs --job media --trials 10`; (7) `... ws --hold 7200 --idle 60,180,300,900`; (8) `... pulls --since <the time of step 5> [--image-mb <n> --allowance-gb <n> --executions-per-month <n>]`; (9) `... verdict --in <each results file>`; (10) disable: `az containerapp update --name ca-cotraining-api --resource-group rg-cotraining --remove-env-vars COTRAINING_SPIKE_S2`; (11) redeploy: `gh workflow run deploy.yml -f mode=deploy -f tag=<same sha>` restores the template (flag absent, `verify.mjs` green); (12) confirm `preflight` shows the flag unset, no running executions (`az containerapp job execution list ... --query "[?properties.status=='Running']"`) and empty queues (`az storage message peek`); (13) commit the results files. The exact `gh workflow run deploy.yml` inputs are copied from `docs/DEPLOY.md` and `.github/workflows/deploy.yml`; each `az` command shape is marked VERIFY against `az ... --help` before the first run.
  - **If a step fails** — on any failure after step 4, run steps 10 to 12 before anything else; the harness's own cleanup is described.
  - **Cost note** — no SKU, replica or retention change; `apiMinReplicas` stays 0 and S-2 never raises it (the record asks whether a socket keeps a min-0 replica up, `ARCH-EVALUATION.md:57,151`; `main.bicep:41` "may raise it" names the fallback, not the test); estimates: up to 60 job executions at 0.5 vCPU / 1 GiB, each stopped within about 2 minutes, about 3,600 vCPU-s; one 2 h socket on the 0.25 vCPU / 0.5 GiB api replica, about 1,800 vCPU-s; both small against the free grant of 180,000 vCPU-s (COST.md:31) when it is not already used; Log Analytics query and ingestion of a few hundred system-log rows; all estimates, no spend beyond COST.md's named targets. If S-2 fails, the record's fallbacks (the hybrid worker, about +5 USD a month; a public image or ACR Basic, 5.07 USD) are David's spend decisions (`ARCH-EVALUATION.md` 4.3, HOSTING.md:19, COST.md:41), not this runbook's.
  - **What is VERIFY** — ingress idle timeout, KEDA cooldown, pull log wording, uvicorn ping defaults (the values from Step 2.2), the `az` command shapes, the RBAC roles; the session confirms each against Microsoft Learn and `--help` and notes it in the results.
  - **Where the results go** — `docs/spikes/results/S-2-*.json` and `-raw.json` in this repository, committed by that session; a one-line summary per threshold appended to this file under `## Results` with the commit; David carries the outcome into the platform record (`ARCH-EVALUATION.md` section 8, the WP4 gate in `build/WAVE-PLAN.md`), which this repository never edits.
  - **Safety** — synthetic frames only; the route echoes and stores nothing; the flag is never committed on; results are redacted and checked before writing.
  - Why: task "(3) docs/spikes/S-2.md"; research §Plan inputs.
  - Success: the file has every section above and every command is a literal command line.
  - Validation: (manual verification)

### [ ] Phase 6: Decisions

<!-- parallelizable: false -->

- [ ] Step 6.1: Insert `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` into `docs/DECISIONS.md` before `## David's decisions`, with a one-line lead ("Spike S-2 (E4-0) as a harness and runbook; nothing was measured. Each choice was made unattended and may be overturned by David.") and numbered items: 1 the D6 reading (a spike is not WP4 implementation; the AGENTS.md exception; David confirms, ARCH-EVALUATION section 8 item 6); 2 the route (`/spike/s2/ws`, exact `on`, close codes, caps and their values, no auth, not in the schema); 3 the `websockets` dependency (or that it could not be locked offline and is a runbook precondition); 4 the infra flag and its verify rule, and why the runbook switches it on the running app; 5 `apiMinReplicas` stays 0 and why; 6 the thresholds table (stated vs proposed) and the combination of 90 s and 15 s as a proposal; 7 the proposed thresholds (media 90 s, idle periods, cold first echo 30 s, pull time report-only, allowance needs David's figure) as open questions; 8 the harness's cleanup and target refusal; 9 the results location and redaction; 10 the `check.mjs` test discovery change; 11 uvicorn's WebSocket defaults as read in Step 2.2.
  - Why: task "Record decisions in a new `W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` section".
  - Success: the heading appears exactly once, between the wp5-rescue-mobile section and `## David's decisions`.
  - Validation: `grep -c "^## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)$" docs/DECISIONS.md` prints 1

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Stage the slice (`git -C <worktree> add` of every file in "Files this plan touches"; staging is not committing) and run project-wide validation.
  - Commands: `node scripts/check.mjs` (it runs the secret scan on the staged diff, the scripts tests including `scripts/spikes/s2/s2.test.mjs`, `infra/verify.mjs --self-test`, `infra/verify.mjs`, uv sync, ruff, format, mypy, pytest, the scan, contracts, mobile and web steps). If `tests/db` fails with `setting the password of role ct_owner failed (SQLSTATE XX000)`, wait a few minutes, rerun, and record it in the changes log.
- [ ] Step 7.2: Negative controls, each applied, observed failing, then reverted with `git checkout -- <file>` (or by re-staging the reverted file) and the revert confirmed by `git diff --stat`:
  - (a) `services/api/cotraining/adapters/spike.py`: `spike_s2_enabled` returns `True` → `uv run --directory services/api pytest tests/http/test_spike_s2.py` fails in `test_flag_unset_refuses_the_handshake`.
  - (b) `infra/main.dev.bicepparam`: `param spikeS2 = 'on'` → `node infra/verify.mjs` exits 1 with `verify: SPIKE-S2 spikeS2 is on in the committed parameter file`.
  - (c) `scripts/spikes/s2/lib.mjs`: the lead comparison flipped (`<=` to `>`) → `node --test scripts/spikes/s2/s2.test.mjs` fails in the over-threshold verdict test (the recorded late sample would read pass).
  - Record each command and its failing output line in the changes log.
- [ ] Step 7.3: Fix minor issues inline (ruff format, lint, obvious type errors), then rerun `node scripts/check.mjs`.
- [ ] Step 7.4: For anything beyond minor (a failing step outside this slice's files, an offline lock failure, a red baseline): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification.
- The spike route refuses the handshake with the flag unset or any value but `on`, and echoes synthetic frames with it on — Command: `uv run --directory services/api pytest tests/http/test_spike_s2.py` — Traces to: task (1).
- The settings count is 88 and every key has its default — Command: `uv run --directory services/api pytest tests/test_settings.py` — Traces to: task file ownership ("its settings key with the test_settings.py count").
- No contract change — Command: `node packages/contracts/scripts/check-stale.mjs` — Traces to: task ("prefer excluding it from the schema").
- The spike flag is off in the template and the committed parameters, and verify's self-test proves the rule fires — Command: `node infra/verify.mjs --self-test && node infra/verify.mjs` — Traces to: task bounds.
- The harness's parsing and verdicts pass offline, including the over-threshold sample reading fail — Command: `node --test scripts/spikes/s2/s2.test.mjs` — Traces to: task (2).
- The three negative controls each fail as stated in Step 7.2 — Command: the three commands in Step 7.2 — Traces to: task Verification.
- No secret in the staged tree — Command: `node scripts/secret-scan.mjs` — Traces to: CLAUDE.md Rules.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The runbook's commands run in order and leave the environment as found (flag unset, no running executions, empty queues) — How to verify: the later session with `az` follows `docs/spikes/S-2.md` and confirms step 12 — Traces to: task (3).
- The quoted thresholds match the platform record word for word — How to verify: compare `docs/spikes/S-2.md` and `lib.mjs` `THRESHOLDS` with `ARCH-EVALUATION.md:151`, `ARCHITECTURE.md:94`, `COST.md:41` — Traces to: task ("quote it with its source").
- The `az` command shapes and RBAC roles hold — How to verify: `az <command> --help` in the session that holds `az`, before the first run — Traces to: research §External.
- David answers Open Decisions 2, 3, 4 and 5 — How to verify: his answer in the WP4 gate — Traces to: task ("never decide it").

## Testing

Characterisation first: Step 1.2 runs the whole check on the untouched tree and records the baseline, so a red step that predates the slice is not attributed to it. No existing behaviour changes: the new route is additive, refused by default, and absent from the schema (the OpenAPI, auth-enumeration and contract-staleness tests prove the schema is unchanged); the settings change is additive and its count test moves with it; the Bicep change emits nothing while the flag is off, which `verify.mjs` and its self-test prove.

Suites: pytest (`tests/http/test_spike_s2.py`, `tests/test_settings.py`, the existing schema tests), `node --test` (`scripts/spikes/s2/s2.test.mjs` and every existing `scripts/*.test.mjs`), `infra/verify.mjs --self-test`, all through `node scripts/check.mjs`.

Negative controls (Step 7.2): the route answering with the flag off fails its test; the committed parameter file with the flag on fails `verify.mjs`; a recorded over-threshold sample reading pass fails the verdict test. Each is applied, observed failing, reverted, and recorded with its output.

The harness itself is tested offline only: a fake runner, a fake WebSocket factory, a fake clock and a temporary output directory. No test spawns `az`, opens a socket to anything but the in-process TestClient, or calls the network.

Why it was not caught: N/A - new work, no defect escaped a test.

## Falsifiable Verification

- The spike route is closed by default. Fails when: `pytest tests/http/test_spike_s2.py::test_flag_unset_refuses_the_handshake` passes while `spike_s2_enabled` returns `True`, or the route accepts a connection with `COTRAINING_SPIKE_S2` unset.
- Only the exact value `on` opens it. Fails when: any parametrised value in `test_only_the_exact_value_on_opens_it` connects without a 1008 close.
- The route echoes synthetic frames only. Fails when: a frame without the `synthetic-s2:` prefix, a binary frame or an oversize frame is echoed rather than closed with 1008, 1003 or 1009.
- The route never appears in the contract. Fails when: `app.openapi()["paths"]` has a key starting `/spike`, or `check-stale.mjs` reports `openapi.json` stale.
- The flag cannot ship on. Fails when: `node infra/verify.mjs` exits 0 with `param spikeS2 = 'on'` in `infra/main.dev.bicepparam`, or `--self-test` prints a `spike S-2` row as `FAIL`.
- The template emits the variable only when on. Fails when: `az bicep build` output for the committed parameters contains `COTRAINING_SPIKE_S2`, or the self-test's unconditional-entry row reports 0 findings.
- An over-threshold sample reads fail. Fails when: `node --test scripts/spikes/s2/s2.test.mjs` passes with the lead comparison flipped, or `measure.mjs verdict --in samples/results-over.json` exits 0.
- An unmatched trial is a failure, not a skip. Fails when: `jobsVerdicts` over `executions-moment-late.json` reports fewer failed trials than the sample's late plus unmatched count.
- Cleanup runs on error. Fails when: the fake-runner test sees no `storage message delete` or no `job stop` call after the runner throws mid-trial.
- The harness refuses foreign targets. Fails when: `preflight` with a fake `az account show` naming another subscription exits 0.
- Results hold no secret. Fails when: `assertClean` lets any forbidden pattern through, or `node scripts/secret-scan.mjs` reports a finding in `scripts/spikes/s2/`.
- The settings table moved with the keys. Fails when: `tests/test_settings.py` passes with a count other than the number of `Settings` fields.
- The spike tests run in the check. Fails when: the `scripts test` step of `node scripts/check.mjs` does not list `scripts/spikes/s2/s2.test.mjs`.

## Bug Class and Guard

N/A - new work (task kind new), no defect class to count.

## Risks

- `uv lock --offline` cannot resolve `websockets` from the cache — Mitigation: Step 2.1 stops that step without a hand edit or an online lock, the rest of the slice proceeds (tests run in-process), and the runbook lists the dependency as a precondition; Open Decision 1.
- A spike endpoint on the public ingress is an unauthenticated surface while the flag is on — Mitigation: echo of prefixed synthetic text only, 256-byte frames, 4 connections per replica, a 3 h cap per connection, no logging of contents, on only during the runbook window and removed by steps 10 and 11; Open Decision 4 offers a passphrase.
- The jobs consume nothing, so a left message keeps spawning executions (cost) — Mitigation: delete and stop in `finally` and on SIGINT, a 50-trial cap, a cooldown, and runbook step 12's check; tested with a throwing fake runner.
- The `az` command shapes or the pull log wording differ from the plan's — Mitigation: tolerant parsers, raw redacted answers saved, VERIFY marks and `--help` checks in the runbook; verdicts never depend on an unparsed row (an unparsed pull row is counted as `unparsed`, reported).
- LIT001 collides with a chosen cap — Mitigation: Step 2.3 picks the nearest passing value and records it.
- A concurrent slice runs the database tests on the same Postgres (`SQLSTATE XX000`) — Mitigation: wait and rerun, record in the changes log (task note).
- `check.mjs` is edited by another wave slice at the same time — Mitigation: the change is confined to the `SCRIPT_TESTS` expression and its comment; the main session's rebase resolves a textual conflict there.
- The amended D6 bullet reads as loosening D6 — Mitigation: the exception names one route, one flag and the record's own sentence, and DECISIONS item 1 asks David to confirm.

## Open Decisions (resolve before implementing)

Taken unattended on the recommendation; each is recorded in the DECISIONS section and the changes log, and David may overturn it.

- 1. Add `websockets==15.0.1` to the API's runtime dependencies — Recommended: yes, locked with `uv lock --offline`; if the offline lock fails, leave the dependency out and make it a runbook precondition, never hand-edit the lock or lock online. Impact if deferred: the hosted API refuses the upgrade and the keep-alive question goes unanswered.
- 2. How the 90 s lead and the 15 s tolerance combine — Recommended: a trial passes `job-moment-lead` when `start - visible <= 90 s`; `job-moment-fires` passes when all 50 trials have lateness `max(0, start - (visible + 90)) <= 15 s`; both reported (research Open Decision 2, a proposal for David). Impact if deferred: only a constant changes if David reads it otherwise.
- 3. Thresholds the record does not state — Recommended, all labelled `proposed` in the harness and the runbook and taken as parameters: (a) media job start 90 s; (b) pull time report-only, pull count against an allowance David supplies (`needs-allowance` until then); (c) cold first echo 30 s; (d) idle periods 60, 180, 300 and 900 s. Impact if deferred: those rows read as proposals; the stated rows decide S-2.
- 4. Authentication on the spike route — Recommended: none (synthetic echo, caps, short window; a passphrase would add Key Vault wiring outside this slice's infra bound). Impact if deferred: David can ask for a passphrase before the run; it is a follow-up slice.
- 5. The D6 reading: the spike route is not WP4 implementation — Recommended: proceed on the record's statement (`ARCH-EVALUATION.md:154,163`) and amend the D6 bullet with a named exception; David confirms at the gate. Impact if deferred: if David reads it otherwise, the route and the dependency are removed and S-2 measures jobs and pulls only.
- 6. Where the harness's tests run — Recommended: extend `scripts/check.mjs` test discovery to `scripts/spikes/*/*.test.mjs` (one expression), keeping the test inside the owned directory; the alternative, a top-level `scripts/spike-s2.test.mjs` wrapper, would also sit outside the owned directory and spread the spike across two places. Impact if deferred: the offline tests would not run in the check.
- 7. Switching the flag on — Recommended: `az containerapp update --set-env-vars` on the running app (a new revision) and a `deploy.yml` run to restore, because `deploy.yml` deploys only the committed parameters and `verify.mjs` refuses them on; the `spikeS2` parameter exists so a template deploy with an explicit override is possible and so the template never carries the variable by accident. Impact if deferred: none for this slice; the runbook names the choice.

## Out of Scope

- Running any measurement, deploy, `az`, `gh` or `eas` command, or any network call — Reason: D6 and the task's bounds; the later session runs the runbook.
- The live snap p90 (10 s) — Reason: needs devices, the dual-capture module and push, all locked by D6; the harness reports it `not-measured`.
- Raising `apiMinReplicas`, or any SKU or retention change — Reason: the record asks whether a min-0 replica stays up; raising it is the fallback, David's spend decision.
- Consuming queue messages in the moment or media job, or any job code change — Reason: D6 (no queue consumption); the harness observes executions from outside.
- The product WebSocket `/v1/live` — Reason: WP8, after the WP4 gate.
- `apps/` and `packages/` — Reason: the task's file ownership; the route stays out of the schema, so no regenerated contract.
- Editing the platform record (`delivery/cotraining/`) — Reason: read-only for this slice; David carries the results there.
- Authentication or a time-boxed flag on the spike route — Reason: Open Decision 4 and research Alternative D.
- `docs/DEPLOY.md` changes — Reason: outside the file ownership; the runbook links to it.
