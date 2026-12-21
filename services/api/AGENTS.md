# Agent instructions: services/api

## Overview

The Python package `cotraining`: the FastAPI app and the jobs share it, and one image runs it with four entrypoints (`api`, `tick`, `moment`, `media`). It serves `GET /health` (since W0), holds every config key in `cotraining.settings`, and keeps its pure domain rules in the package `cotraining.domain`, whose modules include `cotraining.domain.moment_draw` (W2: the AC-4.6 moment draw and the AC-4.7 capture window); its jobs are still idle heartbeat loops.

## Stack

| Concern | Choice |
| --- | --- |
| Runtime | Python 3.12 (`.python-version`), managed by `uv`; `uv.lock` committed |
| Framework | FastAPI, Pydantic v2, uvicorn |
| Database | PostgreSQL 16 + SQLAlchemy 2 async (asyncpg) and Alembic (`alembic.ini`, `alembic/versions/`) |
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
- `cotraining.adapters.db`: the engine, `SqlUnitOfWork`, the `ct_*` role names (`roles.py`) and the grant matrix (`grants.py`). SQLAlchemy is imported only under `cotraining.adapters`; `cotraining.app` imports none. Later adapters (`azure.*`) live under `cotraining.adapters` too.
- Every state change runs through `cotraining.app.events.run_command`: one command writes exactly one `domain_events` row in its transaction (AC-X2).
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
uv run --directory services/api alembic upgrade head            # migrate (needs the variables below)
uv run --directory services/api alembic downgrade base          # reverse every revision
uv run --directory services/api pytest tests/db -rs             # database tests: need the compose postgres
docker compose -f infra/compose.yaml up -d --wait postgres      # start only postgres (127.0.0.1:4711)
```

Migrations read `COTRAINING_DATABASE_URL` (`postgresql+asyncpg://...`: the superuser locally; hosted, an admin login with `CREATEROLE`, never `ct_owner`, which cannot create roles) and one password per role: `COTRAINING_DB_PASSWORD_CT_OWNER`, `_CT_API`, `_CT_JOBS`, `_CT_ERASURE`, `_CT_READONLY`. Locally every one is the placeholder `dev-only-not-a-secret`; set them in the shell, never in a file. Offline `--sql` generation is refused. The database tests create and drop their own `ct_test_<hex>` databases, set the role variables to the placeholder when unset, and skip with the reason when Postgres is down, unless `COTRAINING_REQUIRE_DB=1` (set by `check.mjs --full`), which makes them fail instead.

`node scripts/check.mjs` runs all of these in order.

## Conventions

- **Test first** for domain logic: write the test, run it red, then the code. Tests use `tests/fakes.py` (`FixedClock`, `SeededRandom`); never the wall clock in a domain test.
- **The scan.** `tools/scan.py` fails on a clock or random read under `cotraining/domain/` (and `services/api/domain/` should it exist) and on any int or float literal under `cotraining/` (outside `settings.py`) equal to a settings default. To allow a number that is not a rule, add one entry to `ALLOWED_SITES` in `tools/scan_allowlist.py` with its reason; there are no inline waivers, and a stale entry fails a test. A rule belongs in `cotraining.settings`.
- After changing a route or a response model, run `npm run generate -w @cotraining/contracts` and commit the regenerated contract.
- Fixtures use synthetic names only (`user-synthetic-a`, `pact-demo-1`).
- **Migrations** are expand-contract and reversible: every revision has a working `downgrade`, tested by `tests/db/test_migration.py`. A revision is frozen history: it imports nothing from `cotraining` (guarded by `tests/test_alembic_revisions.py`) and writes its role names and grants as literals. A new table, or any grant change, declares the head's grants in `cotraining/adapters/db/grants.py` and grants them in a new revision in the same slice, or `tests/db/test_grants.py` fails.
- **`domain_events` is append-only.** A trigger refuses UPDATE, DELETE and TRUNCATE for every role; only `ct_erasure` may rewrite `actor_id` and remove or null payload values (ADR-05). Payloads carry ids, never names or free text.
