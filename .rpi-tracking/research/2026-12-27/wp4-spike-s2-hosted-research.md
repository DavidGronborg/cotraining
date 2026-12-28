<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted | agent: research:wp4-spike-s2-hosted -->
# Research: Spike S-2 (E4-0) as a measurement harness and runbook

**Commit:** d5c9e200515b60ffe5fadc575cd625226dde8258
**Branch:** run/wp4-spike-s2-hosted
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-spike-s2-hosted)
**Date:** 2026-12-27

Slice W8c `wp4-spike-s2-hosted` builds what a later session with `az` and network access needs to run spike S-2 against the hosted environment: a flagged synthetic WebSocket echo endpoint, a zero-dependency measurement script with offline verdict tests, and a runbook. It measures nothing itself (decision cotraining-D6: no deploy, no az, gh or eas, no network). The platform record cited below is read-only (`C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`, called "record" here). Repo rules came from CLAUDE.md, AGENTS.md, infra/AGENTS.md, services/api/AGENTS.md, DEPLOY.md and DECISIONS.md. No Agent tool was available, so I ran the locator, analyzer and pattern lenses in my own context.

## Scope and Success Criteria

- Scope in: (1) a flagged, synthetic-only WebSocket echo in `services/api` with its settings key, tests and AGENTS.md line; (2) `scripts/spikes/s2/` measurement script and offline tests; (3) `docs/spikes/S-2.md`; (4) the `spikeS2` Bicep parameter defaulting off with `infra/verify.mjs` coverage; (5) a `W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` section in `docs/DECISIONS.md`.
- Scope out: any measurement, deploy, az/gh/eas call, queue consumption, camera, media, push, real user data; `apps/`, `packages/`; any SKU, replica or retention change.
- Assumptions (nobody could be asked):
  1. A spike is not WP4 implementation, so D6's "no realtime transport code" (AGENTS.md:29, CLAUDE.md D6 bullet) does not bar this slice. ARCH-EVALUATION section 8 says so and says David confirms the reading at the gate; the task text states it. The DECISIONS section records it as an assumption David confirms.
  2. "Job start latency from a trigger" is measured by dropping synthetic messages on the existing `moment-fires` queue (the moment job's KEDA rule, `infra/main.bicep:100,757-768`). The job today only runs the idle heartbeat and consumes nothing (`jobs/moment.py`, `jobs/heartbeat.py:62`), so this needs no code change and no queue consumption by us.
  3. Live-snap p90 under 10 s (a third S-2 question in ARCH-EVALUATION:151) needs a device and a snap: out of this slice (no camera or media). The harness reports it as `not-measured`, never pass.
- Success criteria for this research:
  - The planner can begin without re-investigating where the code goes, which thresholds the record states, or how the infra flag is checked.
  - Every threshold is quoted with its source; where the record states none, that is said and a proposal is an open question.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-spike-s2-hosted --repo <worktree> --term spike-s2 --term "S-2" --term scripts/spikes --term spike_ws` exited with hits only for the generic term "S-2": 3 pickaxe commits (d600c35 wp0-infra-bicep, 739d8fd wp0-skeleton, d1a6904 art) and tracking files of other slices that mention S-2. Dispositioned: related (they name the spike as a future dependency, e.g. `infra/main.bicep:41`, `main.dev.bicepparam:26`), none implements it. No hit for `scripts/spikes`, `spike-s2` or `spike_ws`; `git grep -i spike` in services, scripts, infra, apps, packages shows only those two infra comments. No branch or worktree holds this slice.
- Task kind: new - STAGE-INPUT `taskKind`.
- Premise: N/A - new work, no behaviour to confirm. Facts the build leans on are cited in Evidence.

## Research Questions

1. What must S-2 show, and which pass thresholds does the record state? (Answered below; two have none.)
2. Where does a flagged spike endpoint fit in the API, and can WebSockets be served at all with today's dependencies?
3. How does the repo gate a flag that must be off by default and refused outside a window (precedent)?
4. How does the infra flag get passed, defaulted off, and refused by `verify.mjs` when on in committed parameters?
5. What can a script measure from outside, and with which `az` calls, for job start latency and image pulls?
6. What does the settings key cost in `test_settings.py` and the literal scan?
7. What does the runbook cost, and does S-2 need `minReplicas` above 0?

## Selected Approach

**One flagged echo route in the API package, one zero-dependency Node measurement script that shells out to `az` through an injectable runner, one runbook; the flag travels as a Bicep parameter (default off) that `verify.mjs` refuses on in the committed parameter file.**

**Rationale:** The dev sign-in is the repo's own precedent for a flag that is off by default, answers 404 when off and is guarded in three layers (`adapters/auth/dev_signin.py:1-17,36-46`; `infra/verify.mjs:194-212`; `main.bicep:70-88,537-551`). The measurement needs only an external observer: queue message in, execution start time out; WebSocket held open from a client outside the environment. A Node script matches `scripts/*.mjs` and `check.mjs` already running every `scripts/*.test.mjs` (CLAUDE.md Commands line "check.mjs runs every scripts/*.test.mjs"), so its offline tests join the check with no new runner.

**Pattern reference:** `services/api/cotraining/adapters/auth/dev_signin.py:36-46` (policy object, `available()`), `adapters/auth/config.py:18-24` (env names), `infra/verify.mjs:194-212` (`devSigninProblems`) and `scripts/hosting-secrets.test.mjs` / `scripts/deploy-workflow.test.mjs` (Node test style).

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/http/spike_s2.py` (new): a router with `WS /spike/s2/ws`, mounted by `create_app` (`http/__init__.py:41-60`) only when the policy says available; frames are echoed only if they start with the synthetic prefix; caps on frame bytes, connections and duration. A WebSocket route is not in OpenAPI in FastAPI, so no contract regeneration is expected; the planner confirms with `test_openapi.py` and `npm run check -w @cotraining/contracts`.
- `services/api/cotraining/adapters/spike/config.py` (or beside `auth/config.py`): read `COTRAINING_SPIKE_S2` (`on` only; anything else off). Refuse outside the spike: also require `COTRAINING_ENVIRONMENT` set (local or hosted) and the flag exactly `on`; an unset or other value mounts nothing (the route answers 403/404 by absence).
- `services/api/cotraining/settings.py`: new keys (numeric caps, all with comments) and the `EXPECTED` table plus the count at `tests/test_settings.py:121` (85 today) move together; each new number joins the AC-X1 literal scan set (`settings.py` `_numbers`, `tools/scan.py`), so a cap equal to a literal elsewhere under `cotraining/` fails the scan: pick values and run `python -m tools.scan`.
- `services/api/pyproject.toml` and `uv.lock`: add `websockets` (see Open Decisions 1).
- `services/api/AGENTS.md`: one paragraph for the spike route.
- `infra/main.bicep`: `param spikeS2 string = 'off'`; `COTRAINING_SPIKE_S2` env emitted only when `'on'`, like `devSignin == 'on'` (`main.bicep:537-551`). `infra/main.dev.bicepparam`: `param spikeS2 = 'off'`. `infra/verify.mjs`: `spikeS2Problems(template, params)` (template default `'off'`, committed param must not be `'on'`), wired into the run and into `--self-test` with a negative control; `infra/AGENTS.md` line.
- `scripts/spikes/s2/` (new): `measure.mjs` (CLI), `lib.mjs` (parsing, percentiles, verdicts, pure), `lib.test.mjs` plus `samples/*.json` (recorded synthetic samples), `README`-free (the runbook is `docs/spikes/S-2.md`).
- `docs/spikes/S-2.md` (new), `docs/DECISIONS.md` (new W8 section).

## Evidence

### What S-2 must show, and its thresholds

| Question | Source text (quoted) | Threshold stated by the record |
| --- | --- | --- |
| Job start latency, moment job | "Does a Container Apps job start inside the 90 s lead from a delayed queue message" (`design/ARCH-EVALUATION.md:151`); "50 fires within 15 s of the drawn second" (same row; `design/TECH-SPEC.md:68`); lead is `moment_wake_lead_seconds = 90` (`settings.py`, TECH:120); `snap_trigger_tolerance_seconds = 15` (SPEC:351) | Two numbers: start within 90 s of becoming visible; 50 fires within 15 s of the drawn second. How they combine is not stated (see Open Decisions 2). |
| Media job start | The record names the job start question for the moment job only; the media job is a queue-triggered job on the same image and KEDA pattern (`main.bicep:799`). | None stated for the media job. Proposed: the same 90 s bound as an upper limit, reported separately (Open Decisions 3). |
| WebSocket keep-alive | "does an open WebSocket keep an API replica alive" and "WebSocket survives 2 h" (`ARCH-EVALUATION.md:151`); "an open WebSocket keeps the replica up (S-2)" (`design/ARCHITECTURE.md:94`) | 2 h survival. Heartbeat is `ws_heartbeat_seconds = 25` (`settings.py`, TECH:128; ARCHITECTURE:180). No idle-period figure and no scale-from-zero connect time is stated. |
| Scale-from-zero reconnect | Implied by "wakes on a request" (`ARCH-EVALUATION.md:57`) | None stated (Open Decisions 3). |
| GHCR pulls | "image pulls per job execution counted against GHCR's private-package transfer allowance. If not: ... a public image or ACR Basic" (`ARCH-EVALUATION.md:151`); COST.md:41 "Spike S-2 counts the pulls ... (**VERIFY** current figure for David's plan)" | No pull-time threshold. The pass condition is a count against an allowance whose figure the record marks VERIFY, so the verdict is `needs-allowance` until David states it. |
| Live snap p90 | "p90 under 10 s" (`ARCH-EVALUATION.md:151`; `live_snap_target_seconds = 10`, SPEC:357) | 10 s p90, on Wi-Fi with a device. Not measurable here (no camera, media or push); reported `not-measured`. |

Fallbacks the record names on failure: the hybrid always-on worker, about +5 USD a month, David's spend decision (`ARCH-EVALUATION.md` 4.3; HOSTING.md:19); for pulls a public image or ACR Basic, 5.07 USD (COST.md:41).

### Codebase

- `infra/main.bicep:100,193-195,757-768` - queue `moment-fires`; the moment job is `triggerType: 'Event'`, `pollingInterval: 5`, `queueLength: '1'`, `maxExecutions: 8`, `replicaTimeout: 600`, `replicaRetryLimit: 1`, 0.5 vCPU / 1 GiB. Because nothing consumes the message, a message left on the queue keeps spawning executions: the runbook must delete messages after each trial and stop executions.
- `infra/main.bicep:586-625` - `ca-cotraining-api`: external ingress, target port 8000, `transport: 'auto'`, `minReplicas: apiMinReplicas`, max 2, HTTP rule `concurrentRequests: '50'`. `apiMinReplicas` default 0 at `main.bicep:44` and `main.dev.bicepparam:27`.
- `infra/main.bicep:41` - description already says "spike S-2 may raise it to 1 for WebSockets (a cost change)". The record says S-2 asks whether an open socket keeps a replica alive at min 0; it does not say S-2 needs min 1. Raising it is the fallback outcome, not a test condition: no `minReplicas` change in this slice.
- `services/api/pyproject.toml:6-15` - `uvicorn>=0.58.0` without the `standard` extra; `uv.lock` has no `websockets` or `wsproto` entry (grep, only `starlette` at line 717). `uv run python -c "import websockets"` fails with ModuleNotFoundError. uvicorn serves no WebSocket without one; Starlette's `TestClient.websocket_connect` (tests use `fastapi.testclient.TestClient`, `tests/http/conftest.py:11,92`) works in-process without it, so tests pass either way and only hosting needs the library. A `websockets-15.0.1` wheel is in the local uv cache (`C:\Users\astma\AppData\Local\uv\cache\archive-v0\...\websockets-15.0.1.dist-info`), so `uv lock --offline` may resolve it; unverified.
- `services/api/cotraining/http/__init__.py:41-60` - `create_app` includes routers; the dev sign-in route is the precedent for 404-when-off.
- `services/api/cotraining/adapters/auth/dev_signin.py:36-46` and `adapters/auth/config.py:18-24` - `available()` requires flag `on`, a synthetic-only allow-list and `local` or an explicit hosted allowance; unset `COTRAINING_ENVIRONMENT` reads as hosted.
- `services/api/cotraining/settings.py` - frozen dataclass, "code defaults only" (module docstring); `tests/test_settings.py:121` asserts `len(names) == 85`, and `EXPECTED` lists every key; `_numbers` ignores `bool`, so a boolean key adds nothing to the literal scan but numeric caps do.
- `services/api/tools/scan.py:1-38` - AC-X4 clock/random guard (domain roots) and AC-X1 literal scan; the spike route must not call a clock inside a guarded root.
- `services/api/cotraining/jobs/heartbeat.py:62-87` - the moment job logs `moment idle: no queue consumed in W0` then a heartbeat every `job_heartbeat_seconds`; stops on signal.
- `infra/verify.mjs:194-212` - `devSigninProblems(template, params)`; `paramLiteral` reads a quoted literal from the parameter file; `--self-test` proves each scan still fires (infra/AGENTS.md:43). `SECRET_ENV = /PASS|SECRET|KEY|TOKEN|CONNECTION|DATABASE_URL/i` (`verify.mjs:56`): the env name `COTRAINING_SPIKE_S2` does not match and needs no secretRef.
- `.github/workflows/deploy.yml:86-100` - deploys `infra/main.dev.bicepparam` from the committed tree; it offers no parameter override, so a flag turned on in a committed file would be refused by `verify.mjs`. Hence the runbook turns the flag on with `az containerapp update --set-env-vars` on the running app (a new revision, no template change) and the next `deploy.yml` run restores the template (flag absent).
- `docs/DECISIONS.md:70` (W1a decision 13) - `apiMinReplicas` default 0 "spike S-2 decides whether WebSockets need 1"; last section header `## W8 decisions (slice wp5-rescue-mobile, 2026-12-27)` at line 627, then `## David's decisions` at 643: the new W8 section goes before line 643.
- `AGENTS.md:29`, `CLAUDE.md` D6 bullet - realtime transport locked until C1 to C4 and S-1 to S-3; AC-X12 stop list is not touched (no new category of personal data: echo of synthetic frames only).

### External

- Not verified today: the Container Apps ingress idle timeout and the KEDA scale-down cooldown. Both are widely documented as about 4 minutes and 5 minutes, but I did not fetch Microsoft's pages (this stage makes no network call), so nothing below depends on them: the script takes the idle durations as parameters and reports what it saw. The runbook marks both as to-be-confirmed (VERIFY) against Microsoft Learn by the session that runs it.
- The exact system-log text for an image pull ("Pulling image", "Successfully pulled image ... in Ns") is likewise unverified. The parser is written tolerant (regex on the pull line, duration optional) and tested against recorded synthetic samples; the first real run confirms the format and the runbook says to save the raw lines.

### Conventions Observed

- Flag off by default, 404 when off, three-layer guard (code policy, template default, `verify.mjs`) - `dev_signin.py:36-46`, `verify.mjs:194-212`, `main.bicep:70-88`.
- Optional env emitted only when its parameter is set - `main.bicep:471-560`.
- Config keys in `settings.py` with a comment naming the DECISIONS section; `EXPECTED` and the count change together - `tests/test_settings.py`.
- Node scripts are ES modules with pure exported functions and a `*.test.mjs` beside them run by `check.mjs` - `scripts/secret-scan.mjs` / `.test.mjs`, `infra/verify.mjs` exports.
- Synthetic names only (`user-synthetic-a`, `pact-demo-1`; CLAUDE.md Rules).
- A DECISIONS section per slice and wave, headed `## W<n> decisions (slice <slug>, <date>)`.

## Alternatives Evaluated

### Alternative A: Python measurement script in the api's uv env

- Summary: write the harness as `python -m` under `services/api/tools`.
- Pros: reuses the typed toolchain (ruff, mypy strict).
- Cons: the script must run from a session that holds `az` and maybe not the uv env; a WebSocket client needs `websockets` as a dev dependency; it would enter the package's lint and type scope.
- Rejected because: Node 22 has a global `WebSocket` client and `node:test`, so zero dependencies suffice and `check.mjs` already runs `scripts/*.test.mjs`. (Node 22's built-in WebSocket client is stable from v22.4; I did not verify it today. The plan should assert `typeof WebSocket` and fall back to a clear error, never to a package.)

### Alternative B: Raw `Upgrade` handshake over `node:https` in the script

- Pros: no reliance on a global.
- Cons: frame encoding and masking by hand, more code to test.
- Rejected because: more surface for a one-off script; keep as the fallback only if `WebSocket` is absent.

### Alternative C: A dedicated spike container app or a separate image

- Pros: no spike code in the product image.
- Cons: a new resource (cost and an AC-X12-adjacent change to SPEC 5's service list); the task limits infra to a flag parameter; the question asks whether the real API replica stays alive.
- Rejected because: it would not measure `ca-cotraining-api` and adds spend and resources.

### Alternative D: A time-boxed flag (`COTRAINING_SPIKE_S2_UNTIL`)

- Pros: a forgotten flag expires by itself.
- Cons: needs a clock (AC-X4 guard), a second parameter, another `verify.mjs` rule.
- Rejected because: the runbook's disable-and-redeploy step plus a hard per-connection duration cap bound the exposure with less machinery; revisit if David wants belt and braces.

### Alternative E: Set the flag by committing `spikeS2 = 'on'` in `main.dev.bicepparam`

- Rejected because: the slice's own bound says `verify.mjs` refuses it on in the committed parameters, and a committed "on" would ship the endpoint on the next deploy.

## Open Decisions for the User

1. **Add `websockets` to the API's dependencies.** Without it uvicorn answers a WebSocket upgrade with an error and S-2's keep-alive cannot be measured on the hosted app. Options: (a) `websockets` pinned exactly like the other runtime dependencies (recommended; ADR-02 already chose the WebSocket in the API, so WP8's `/v1/live` needs the same library, and it is one small pure-Python-capable package); (b) `uvicorn[standard]` (pulls several native packages into the image, rejected); (c) skip the library and measure only HTTP (the keep-alive question then goes unanswered). A dependency change alters `uv.lock` and the image: flagged `schemaChange: false`, but David's call under "no new category" is not triggered. If `uv lock` cannot resolve offline, the plan stops and says so, never edits the lock by hand.
2. **How the 90 s lead and the 15 s tolerance combine.** The record gives both for the same measurement. Proposal (not decided): trial passes when `started - visible_at <= 90 s`, and the run passes when 50 of 50 trials do; the lateness against the drawn second, `max(0, started - fire_at)` with `visible_at = fire_at - 90 s`, is reported and checked against 15 s. If David reads "15 s" as the start budget after the drawn second, only the constant changes.
3. **Thresholds the record does not state.** The harness reports these; it needs a number only for a verdict: (a) media job start (proposal: same 90 s bound); (b) GHCR pull time (proposal: report only, since pull time is inside the 90 s start budget) and pull count against the allowance (needs David's current GitHub plan figure; until then `needs-allowance`); (c) scale-from-zero first-frame time (proposal: 30 s, a client-experience figure of mine with no source); (d) idle periods to test across (proposal: 60, 180, 300 and 900 s of silence with no application frame, the longer ones probing the ingress idle timeout, VERIFY). I decided none of these; they are open and the script takes each as a parameter with the proposal as its default, labelled `proposed`.
4. **Authentication of the spike route.** Proposal: none, because the route echoes synthetic frames only, holds no data, is on for hours, and has caps (frames, connections, duration). A passphrase would add Key Vault wiring in `hosting-secrets.ps1` and `verify.mjs` (out of this slice's infra bound). David may want one for the public ingress anyway.
5. **Confirm the D6 reading** (assumption 1): the spike endpoint is not WP4 implementation.

## Potential Next Research

- The real values of the ingress idle timeout and the scale-down cooldown - Reason: they set the idle periods that matter. Reference: Microsoft Learn Container Apps ingress and scaling pages, to verify in the session that holds network access.
- The exact system-log wording for image pulls - Reason: the pull parser is written to tolerate drift. Reference: first real run's saved raw lines.
- Live snap p90 on Wi-Fi - Reason: needs devices and the dual-capture module, after the gate. Reference: `ARCH-EVALUATION.md:151`.
- If S-2 fails: hybrid worker or public image - Reason: David's spend decision. Reference: `ARCH-EVALUATION.md` 4.3, COST.md:41.

## Plan inputs the planner should not rediscover

- Runbook order (for the session in C:/dev/cotraining that holds az): confirm clean main and that the image workflow built this commit; `gh workflow run image`; `deploy.yml` mode what-if, then deploy with the new tag (flag off); `node scripts/spikes/s2/measure.mjs preflight` (checks `az` login, resource names, flag state); `az containerapp update --name ca-cotraining-api --resource-group rg-cotraining --set-env-vars COTRAINING_SPIKE_S2=on`; run `measure.mjs jobs`, `measure.mjs ws`, `measure.mjs pulls` (each writes under `docs/spikes/results/`; the plan fixes the directory, a results file never contains a token, a connection string or a real identifier); `az containerapp update ... --remove-env-vars COTRAINING_SPIKE_S2`; `deploy.yml` deploy again to restore the template; delete leftover queue messages and stop executions; commit the results file.
- Cost note: no SKU, replica or retention change; `apiMinReplicas` stays 0. Cost drivers to name: up to 50 moment executions at 0.5 vCPU / 1 GiB for their duration (stopped after measurement; each left running burns its 600 s replica timeout), one 2 h open socket on the 0.25 vCPU / 0.5 GiB replica (about 1,800 vCPU-s, small against the free grant of 180k vCPU-s, COST.md:31), Log Analytics query ingestion for the pull lines. State these as estimates; the planner puts a bound on trials in the script (default 50, hard cap).
- Negative controls named by the task, each as a test that fails when the fault is injected: spike route answers with the flag off; committed parameters with the flag on make `verify.mjs` fail; a recorded sample over the threshold reads pass (verdict test).
- Environment note from the task: `tests/db` may fail with `setting the password of role ct_owner failed (SQLSTATE XX000)` under a concurrent run; wait and rerun, and log it in the changes file.
