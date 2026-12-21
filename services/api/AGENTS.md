# Agent instructions: services/api

## Overview

The Python package `cotraining`: the FastAPI app and the jobs share it, and one image runs it with four entrypoints (`api`, `tick`, `moment`, `media`). It serves `GET /health` (since W0), holds every config key in `cotraining.settings`, and keeps its pure domain rules in the package `cotraining.domain`, whose modules include `cotraining.domain.moment_draw` (W2: the AC-4.6 moment draw and the AC-4.7 capture window); its jobs are still idle heartbeat loops.

## Stack

| Concern | Choice |
| --- | --- |
| Runtime | Python 3.12 (`.python-version`), managed by `uv`; `uv.lock` committed |
| Framework | FastAPI, Pydantic v2, uvicorn |
| Database | PostgreSQL 16 + SQLAlchemy 2 async and Alembic (from W2; none in W0) |
| Tooling | ruff (lint and format), mypy `--strict`, pytest |
| Container | `services/worker/Dockerfile` (one image, four entrypoints) |

## Boundaries

Module boundaries (ARCHITECTURE 2.2):

- `cotraining.domain`: pure functions and dataclasses. No I/O, no clock, no random, no framework import. Time and randomness arrive as arguments from an injected `Clock` and `RandomSource`; numbers arrive in a `Settings` argument.
- `cotraining.app`: command handlers and the ports (`Clock`, `RandomSource`, later `BlobStore`, `Scheduler`, `PushSender`, ...).
- `cotraining.http`: FastAPI routers and the OpenAPI schema. `GET /health` is unversioned; product routes go under `/v1`.
- `cotraining.jobs.tick|moment|media`: thin job shells. They may read the wall clock; the domain may not.
- `cotraining.settings`: the one home of numeric rules (AC-X1).
- `cotraining.composition` (later): the production object graph; it must never wire a seeded random source (T7).
- Adapters (`cotraining.adapters.*`) arrive with W2; `azure.*` is imported only there.
- D6: no camera, upload, queue consumption, push or WebSocket code before C1 to C4 close.

## Commands

Run from the repository root:

```bash
uv sync --project services/api                                  # install (Python 3.12 + dev tools)
uv run --directory services/api pytest                          # tests
uv run --directory services/api ruff check                      # lint
uv run --directory services/api ruff format --check             # format
uv run --directory services/api mypy                            # types (strict)
uv run --directory services/api python -m tools.scan            # clock/random guard + literal scan
uv run --directory services/api python -m cotraining.entrypoints api   # serve on $PORT (default 8000)
```

`node scripts/check.mjs` runs all of these in order.

## Conventions

- **Test first** for domain logic: write the test, run it red, then the code. Tests use `tests/fakes.py` (`FixedClock`, `SeededRandom`); never the wall clock in a domain test.
- **The scan.** `tools/scan.py` fails on a clock or random read under `cotraining/domain/` (and `services/api/domain/` should it exist) and on any int or float literal under `cotraining/` (outside `settings.py`) equal to a settings default. To allow a number that is not a rule, add one entry to `ALLOWED_SITES` in `tools/scan_allowlist.py` with its reason; there are no inline waivers, and a stale entry fails a test. A rule belongs in `cotraining.settings`.
- After changing a route or a response model, run `npm run generate -w @cotraining/contracts` and commit the regenerated contract.
- Fixtures use synthetic names only (`user-synthetic-a`, `pact-demo-1`).
