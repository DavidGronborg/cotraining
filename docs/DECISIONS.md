# CoTraining: decisions

The decision log for this repository. Architecture decisions are ADRs under `docs/adr/`; smaller choices made while building are recorded below with their reason. The delivery record (SPEC, ARCHITECTURE, TECH-SPEC, decisions D1 to D7) lives in the AgentFabrikken platform at `delivery/cotraining/` and is not copied here.

## ADRs

| No. | Title | Status | File |
| --- | --- | --- | --- |
| 0001 | Moment scheduler: delayed queue message and a moment job | Proposed (for David at the architecture gate) | [0001-moment-scheduler.md](adr/0001-moment-scheduler.md) |
| 0002 | Real-time: WebSocket in the API, `LISTEN`/`NOTIFY` fan-out | Proposed | [0002-realtime-websocket.md](adr/0002-realtime-websocket.md) |
| 0003 | Live snaps are processed by the warm moment job | Proposed | [0003-live-snap-processing.md](adr/0003-live-snap-processing.md) |
| 0004 | Own Expo module for dual capture | Proposed; S-1 confirms or sends it back | [0004-dual-capture-module.md](adr/0004-dual-capture-module.md) |
| 0005 | Erasure against the append-only log | Proposed; closes condition C5 | [0005-erasure-append-only.md](adr/0005-erasure-append-only.md) |

The statuses are transcribed as TECH-SPEC section 3 gives them. A recorded acceptance by David changes the status line of the ADR and this table, nothing else.

## W0 decisions (slice `wp0-skeleton`, 2026-12-20)

Taken unattended on the plan's recommendation; David may override any of them.

1. **Package path.** The Python package is `services/api/cotraining/`, so the domain is `services/api/cotraining/domain/` (import `cotraining.domain`, ARCHITECTURE 2.2). SPEC AC-X4 names `services/api/domain/`; the clock/random guard scans both roots, so either reading is enforced. The AC-X4 wording should be aligned at the next SPEC touch.
2. **Host ports.** api 4710, postgres 4711, azurite blob 4712, queue 4713, table 4714, all bound to `127.0.0.1`. Chosen clear of AgentFabrikken's 4000, 4900-4901 and the 4930 block, and of 3000, 5432, 5433 and 8080, which are taken on the build machine.
3. **Repeat threshold.** `Repeat threshold: 3` in `CLAUDE.md` (the platform default is 7). There is no history here, so a repeated bug class gets a mechanical guard early.
4. **Literal-scan allowlist.** `tools/scan.py` flags every int or float literal in `cotraining/` (outside `settings.py`) equal to a settings default. Allowed everywhere: `0`, `1`, `-1`. Allowed at one site each: the entries of `services/api/tools/scan_allowlist.py`, each with a reason. There is no inline waiver comment. A stale site entry fails a test.
5. **Operational key `job_heartbeat_seconds`** (default 5), marked "Operational (W0)" in `cotraining.settings`. It is in no spec list; it exists so the idle workers' interval is not a literal the scan would have to waive.
6. **Settings without environment override in W0.** `Settings` is a frozen dataclass with code defaults only. Overrides arrive with the first consumer that needs one (W2 connection settings).
7. **`check.mjs` modes.** No flag equals `--fast` (lint, format, types, tests, scan, contracts). `--full` adds the compose smoke. W1 adds the secret scan.
8. **Compose credentials.** The Postgres password is `dev-only-not-a-secret`, a local development placeholder and not a secret. Azurite's published account key is written nowhere; W0 services need no storage access.
9. **Idle workers.** `tick`, `moment` and `media` start through their real entrypoints and write a heartbeat file; they consume no queue (D6: no WP4 I/O). Their healthcheck checks the heartbeat's age.
10. **Exemplar domain function.** `cotraining.domain.snap_window` (`window_end`, `in_window`) exists so W0 has test-first domain code and the guard scans a non-empty package. W2 `dom-moment-draw` absorbs or deletes it.

## Spec inconsistencies and their resolution

No spec file is edited from this repository; each is resolved in favour of the accepted architecture and recorded here.

- BRIEF:189 names `uvicorn cotraining.api:app` and three entrypoints; ARCHITECTURE:94 names `cotraining.http:app` and four. ARCHITECTURE wins (SPEC amended to four, D6).
- SPEC AC-X1/AC-X4 name `services/api/domain/`; ARCHITECTURE 2.2 names the package `cotraining.domain`. See W0 decision 1.
- The BRIEF repository layout (BRIEF:139-148) lacks `e2e/`; ARCHITECTURE 10 has it. ARCHITECTURE wins.
- BRIEF's `video_max_seconds` is retired by SPEC 6A (video dropped with D4); it is not a settings key.
