<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-skeleton | agent: plan:wp0-skeleton -->
# Implementation Plan: wp0-skeleton (CoTraining BUILD wave W0)

**Research:** `.rpi-tracking/research/2026-12-20/wp0-skeleton-research.md`
**Date:** 2026-12-20
**Task kind:** new - the repository `C:/dev/cotraining` holds only `README.md` and `design/art/`; STAGE-INPUT `taskKind` is `new`
Recurrence verdict: DOWN - the class "numeric rules and wall-clock or random reads leaking into domain code" goes down because an AST literal scan and an injected-clock guard run inside `scripts/check.mjs --fast` on every later slice and fail the build on a hit

All paths below are relative to the worktree `C:/dev/af-wt/wp0-skeleton` (a worktree of `C:/dev/cotraining`, branch `run/wp0-skeleton`). Citations `SPEC`, `ARCH`, `TECH`, `BRIEF`, `WAVE` are files in `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/` (research, header). Nothing in the platform repository is edited. Nothing is committed, pushed or deployed: the main session and David own that, and the repository has no remote (README.md:1-5, D1).

Unattended run: no Agent tool was available to this planner, so the plan was written in this context. Decisions research left to David are taken on the research's recommendation and listed under Open Decisions so David can override at the plan gate.

## Overview

Build the CoTraining monorepo skeleton: the ARCH 10 layout with its CLAUDE.md, AGENTS.md files and ADRs, a typed `cotraining.settings`, a pure domain package guarded by an AST clock/random guard and literal scan, a FastAPI `GET /health`, one Dockerfile with four entrypoints, a six-service compose file, the contracts generate and stale-client check, and `scripts/check.mjs` as the one verification entry point.

## Objectives

### User Requirements

- "the monorepo layout per ARCHITECTURE section 10" — Source: task; ARCH:315-329; AC-0.1
- "a root CLAUDE.md (operating manual for this repo: structure, the exact build/test/lint commands, a `Repeat threshold:` line) and root plus per-package AGENTS.md" — Source: task; SPEC:285; WAVE:192
- "docs/DECISIONS.md and ADR 0001-0005 transcribed from TECH-SPEC (status as TECH-SPEC gives it)" — Source: task; TECH:62-92
- "the `cotraining.settings` module with every config key from SPEC 6A and TECH-SPEC, typed, with defaults" — Source: task; research §Config keys (39 keys)
- "the pure domain package with the clock/random guard (domain code may not read the wall clock or a global random source: injected only) and the literal scan that enforces it" — Source: task; AC-X1, AC-X4
- "one Dockerfile (Python 3.12 slim base per TECH-SPEC) with four entrypoints api, tick, moment, media" — Source: task; TECH:18; SPEC:269
- "infra/compose.yaml bringing api, tick, moment, media, postgres 16 and azurite to healthy; FastAPI `GET /health` returning 200" — Source: task; AC-0.1
- "scripts/check.mjs as the one verification entry point (lint, type check, tests, the literal scan, the stale-contract check)" — Source: task; WAVE:13
- "packages/contracts with the OpenAPI generate command and a stale-client check that fails when the generated client is out of date" — Source: task; AC-X6
- "Domain logic test first." — Source: task
- D6 bounds: "pure and synthetic only. No WP4 I/O (no camera, no push, no realtime transport), no real users or personal data, no secrets in any file (local compose uses obvious dev-only placeholders, documented as such), no cloud deployment and no git remote. Use only synthetic names in fixtures and logs." — Source: task; D6; AC-X10
- "Pick host ports that do not collide with AgentFabrikken's (4000, 4900-4901, 4930 block): document them in CLAUDE.md." — Source: task

### Derived Objectives

- Python package root is `services/api/cotraining/`, domain at `services/api/cotraining/domain/`; the guard's root list also covers a literal `services/api/domain/` should one ever appear — Derived from: research A1, Open Decision 1
- `.gitattributes` with `* text=auto eol=lf` so generated contract files compare byte-equal on Windows (core.autocrlf true) — Derived from: research §Codebase (line 67)
- Idle heartbeat workers so "healthy" proves the real entrypoints start, without consuming any queue — Derived from: research A4, Alternative E
- A layout test so AC-0.1's "layout matches" is checked by a command, not by eye — Derived from: AC-0.1
- `node scripts/check.mjs` with no flag equals `--fast`; `--full` adds the compose smoke — Derived from: research Open Decision 6; WAVE:13, WAVE:35
- Record the four spec inconsistencies and the W0 choices in `docs/DECISIONS.md` without editing any spec — Derived from: research §Spec inconsistencies

## Root Cause and Fix

N/A - new work: there is no defect; the repository has no code yet.

## Context

### Files this plan touches

Root:
- `CLAUDE.md` — add (operating manual, commands, ports, `Repeat threshold: 3`)
- `AGENTS.md` — add (root rules, AI-RISK section 3 prohibitions, AC-X12 stop list)
- `package.json` — add (private root, npm workspaces `packages/*`, script `check`)
- `package-lock.json` — add (generated by `npm install`)
- `.gitattributes` — add
- `.gitignore` — add
- `.editorconfig` — add
- `.dockerignore` — add
- `README.md` — read-only reference (not changed)

Docs:
- `docs/DECISIONS.md` — add
- `docs/adr/0001-moment-scheduler.md` — add
- `docs/adr/0002-realtime-websocket.md` — add
- `docs/adr/0003-live-snap-processing.md` — add
- `docs/adr/0004-dual-capture-module.md` — add
- `docs/adr/0005-erasure-append-only.md` — add

Empty-by-design packages (AGENTS.md only):
- `apps/mobile/AGENTS.md` — add
- `apps/web/AGENTS.md` — add
- `e2e/AGENTS.md` — add

`services/api/`:
- `services/api/AGENTS.md` — add
- `services/api/pyproject.toml` — add (project, ruff, mypy, pytest config)
- `services/api/.python-version` — add (`3.12`)
- `services/api/uv.lock` — add (generated by `uv lock`)
- `services/api/cotraining/__init__.py` — add
- `services/api/cotraining/py.typed` — add
- `services/api/cotraining/settings.py` — add
- `services/api/cotraining/domain/__init__.py` — add
- `services/api/cotraining/domain/snap_window.py` — add (exemplar pure function)
- `services/api/cotraining/app/__init__.py` — add
- `services/api/cotraining/app/ports.py` — add (`Clock`, `RandomSource` protocols)
- `services/api/cotraining/http/__init__.py` — add (FastAPI `app`, `GET /health`)
- `services/api/cotraining/http/openapi.py` — add (schema dump CLI)
- `services/api/cotraining/jobs/__init__.py` — add
- `services/api/cotraining/jobs/heartbeat.py` — add (idle loop and freshness check)
- `services/api/cotraining/jobs/tick.py` — add
- `services/api/cotraining/jobs/moment.py` — add
- `services/api/cotraining/jobs/media.py` — add
- `services/api/cotraining/entrypoints.py` — add (dispatch `api|tick|moment|media`)
- `services/api/tools/__init__.py` — add
- `services/api/tools/scan.py` — add (clock/random guard and literal scan)
- `services/api/tools/scan_allowlist.py` — add (allowed values and sites, one reason each)
- `services/api/tests/__init__.py` — add
- `services/api/tests/fakes.py` — add (`FixedClock`, `SeededRandom`, test-only)
- `services/api/tests/domain/__init__.py` — add
- `services/api/tests/domain/test_snap_window.py` — add (written first)
- `services/api/tests/test_settings.py` — add
- `services/api/tests/test_scan.py` — add
- `services/api/tests/test_health.py` — add
- `services/api/tests/test_openapi.py` — add
- `services/api/tests/test_heartbeat.py` — add
- `services/api/tests/test_entrypoints.py` — add
- `services/api/tests/test_layout.py` — add

`services/worker/`:
- `services/worker/AGENTS.md` — add
- `services/worker/Dockerfile` — add

`packages/contracts/`:
- `packages/contracts/AGENTS.md` — add
- `packages/contracts/package.json` — add
- `packages/contracts/tsconfig.json` — add
- `packages/contracts/openapi.json` — add (generated)
- `packages/contracts/src/schema.d.ts` — add (generated)
- `packages/contracts/src/index.ts` — add
- `packages/contracts/scripts/generate.mjs` — add
- `packages/contracts/scripts/check-stale.mjs` — add

`infra/`:
- `infra/AGENTS.md` — add
- `infra/compose.yaml` — add

`scripts/`:
- `scripts/check.mjs` — add

Tracking (this run):
- `.rpi-tracking/plans/2026-12-20/wp0-skeleton-plan.md` — this file
- `.rpi-tracking/changes/2026-12-20/wp0-skeleton-changes.md` — written by Implement

Read-only references (platform, never edited): `delivery/cotraining/SPEC.md`, `design/ARCHITECTURE.md`, `design/TECH-SPEC.md`, `BRIEF.md`, `build/WAVE-PLAN.md`, `decisions/2026-12-17-2.md`; `blueprints/project-root/CLAUDE.md:36-46`, `blueprints/project-api/AGENTS.md:1-29`.

### Standards to follow

- `SPEC.md` is binding (CLAUDE.md non-negotiable 1). Where SPEC, ARCH and BRIEF disagree, follow research §Spec inconsistencies (ARCH wins, recorded in `docs/DECISIONS.md`).
- `blueprints/project-api/AGENTS.md` headings — every AGENTS.md uses Overview, Stack, Boundaries, Commands, Conventions.
- `blueprints/project-root/CLAUDE.md:36-46` — shape of the Commands block in cotraining's CLAUDE.md.
- `scripts/plan-sections.mjs:197-205` (platform) — `Repeat threshold: 3` is one plain line, outside any code fence, appearing once.
- No secrets (non-negotiable 3): the only credential is the Postgres password `dev-only-not-a-secret`, documented as a dev-only placeholder. The Azurite well-known account key is written nowhere.
- Synthetic data only (AC-X10): fixtures use synthetic names (e.g. `pact-demo-1`, `user-synthetic-a`); no real person.
- Test first for domain logic: the domain test is run and seen failing before the domain function exists, and the changes log records that run.
- LF line endings for every file (`.gitattributes`); any Node script comparing text folds `\r\n` to `\n` first.

### External dependencies

- Python 3.12 via `uv` (0.13.3 local; `uv python install 3.12` downloads cpython 3.12.x) — research §External
- FastAPI, uvicorn, pydantic (FastAPI's), httpx (test client) — latest stable read at implement time and pinned by `uv lock` (TECH:5)
- ruff, mypy, pytest — dev group in `pyproject.toml`, pinned by `uv.lock`
- `openapi-typescript` 7.13.0 and `typescript` (7.1.2 on 2026-12-20; see Open Decision 9) — `packages/contracts` devDependencies, pinned exactly
- `python:3.12-slim-bookworm` pinned by digest (read with `docker buildx imagetools inspect python:3.12-slim-bookworm`) — TECH:18
- `ghcr.io/astral-sh/uv:0.13.3` (copy-the-binary stage, pinned by tag and digest) — Dockerfile build only
- `postgres:16.<minor>` (newest 16.x tag read at implement time) and `mcr.microsoft.com/azure-storage/azurite:3.38.0` — research §External
- Docker Desktop (Server 29.10.1, Compose v5.8.1), Node v24.11.1, npm 11.6.2 — research §External

## Adjacent Code

- `README.md:1-5` — states the repo is local with no remote; unchanged, and the CLAUDE.md repeats the rule rather than editing it.
- `design/art/` — OpenArt originals; untouched, excluded from the Docker context by `.dockerignore`.
- No other code exists in the repository, so nothing else reads or writes what this slice adds.

## Simplest Version Considered

The smallest version meeting the task is: the layout directories, a `settings.py` dataclass, one domain function with its test, a text grep for `datetime.now|time.time|random` in `check.mjs`, a FastAPI app with `/health`, a Dockerfile, a compose file whose workers run `sleep infinity`, and a contracts script that regenerates and diffs. This plan adds three things to it, each for a stated reason: (1) an AST walker instead of a grep, because AC-X4 says "or equivalents" (aliases like `from datetime import datetime as dt`, `datetime.now(UTC)`) and a docstring mention must not fail (research Alternatives A and B); (2) heartbeat workers instead of `sleep`, because "healthy" must prove the four real entrypoints start (research Alternative E); (3) a layout test, because AC-0.1's "layout matches" otherwise has no command. Settings stay plain frozen dataclasses with defaults and no environment override: no W0 consumer needs an override, and connection settings arrive with the W2 event store (research §Potential Next Research).

## Implementation Checklist

### [ ] Phase 1: Repository scaffolding and documentation

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `.gitattributes` (`* text=auto eol=lf`; `*.png binary`, `*.jpg binary`), `.editorconfig` (LF, UTF-8, final newline, 4-space Python, 2-space JSON/YAML/TS/MD), `.gitignore` (`node_modules/`, `.venv/`, `__pycache__/`, `*.pyc`, `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`, `.tmp/`; never `.rpi-tracking/`) and `.dockerignore` (`.git`, `design/`, `docs/`, `node_modules/`, `**/.venv`, `**/__pycache__`, `.rpi-tracking/`, `apps/`, `e2e/`, `packages/`) at the root
  - Why: research §Codebase (CRLF/LF), Alternative D (`.dockerignore` trims the root context)
  - Success: the four files exist; `git -C C:/dev/af-wt/wp0-skeleton check-attr eol -- scripts/check.mjs` prints `eol: lf`
  - Validation: `git -C C:/dev/af-wt/wp0-skeleton check-attr eol -- scripts/check.mjs`
- [ ] Step 1.2: Add `docs/adr/0001-moment-scheduler.md` to `docs/adr/0005-erasure-append-only.md`, each transcribing TECH:62-92 for its ADR (Title, Status, Context where TECH gives one, Decision, Consequences, Confirmation where TECH gives one), Status exactly as TECH gives it (all five `Proposed`, with TECH's qualifier), and a first line `Source: delivery/cotraining/design/TECH-SPEC.md section 3, ADR-0N`
  - Why: user requirement (ADRs, status as TECH gives it); research §Codebase line 81
  - Success: five files; `grep -c "Status:" docs/adr/*.md` gives 1 per file; no file says `Accepted`
  - Validation: `grep -H "Status" C:/dev/af-wt/wp0-skeleton/docs/adr/*.md`
- [ ] Step 1.3: Add `docs/DECISIONS.md`: an index table of ADR 0001-0005 (number, title, status, link), then a "W0 decisions" section recording: package path `services/api/cotraining/` (A1); ports 4710-4714; `Repeat threshold: 3`; the literal-scan allowlist policy; the `job_heartbeat_seconds` operational key; settings without environment override in W0; and the four spec inconsistencies with their resolution (BRIEF:189 vs ARCH:94; SPEC:104,107 path vs ARCH; BRIEF layout lacks `e2e/`; `video_max_seconds` retired)
  - Why: research §Spec inconsistencies; research Open Decisions 1-7
  - Success: the file exists and names each item above
  - Validation: (manual verification) read `docs/DECISIONS.md` against this list
- [ ] Step 1.4: Add root `AGENTS.md` (Overview, Stack, Boundaries, Commands, Conventions) carrying: the AI-RISK section 3 prohibitions (ARCH:319), the AC-X12 stop list (money, a new personal-data category, the four pact rules, camera timing or behaviour stop for David), the D6 bounds (no camera, upload, queue, push or realtime code before C1-C4 close), synthetic data only, no secrets, domain purity (injected clock and random only, no literals of settings values), and that pushing, merging and deploying are David's
  - Why: SPEC:285; ARCH:319; AC-X12; D6
  - Success: the file exists with the five headings and each listed rule
  - Validation: `grep -c "^## " C:/dev/af-wt/wp0-skeleton/AGENTS.md` returns 5 or more
- [ ] Step 1.5: Add `apps/mobile/AGENTS.md`, `apps/web/AGENTS.md` and `e2e/AGENTS.md`, each with the five headings, stating the package is empty by design until W1 (`wp0-mobile-shell`, `wp0-web-static`) or WP10 (Maestro flows), what it will hold per ARCH 10, and its rules (mobile: `modules/dual-capture/` imported only from `features/capture/`, ADR-04)
  - Why: SPEC:285; ARCH:326; research §Selected Approach (empty-by-design dirs)
  - Success: three files exist; no other file in those directories
  - Validation: `ls C:/dev/af-wt/wp0-skeleton/apps/mobile C:/dev/af-wt/wp0-skeleton/apps/web C:/dev/af-wt/wp0-skeleton/e2e`

### [ ] Phase 2: Python project, settings and ports

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `services/api/.python-version` (`3.12`) and `services/api/pyproject.toml`: project `cotraining`, `requires-python = ">=3.12,<3.13"`, dependencies `fastapi`, `uvicorn` (no extras); dependency group `dev`: `pytest`, `httpx`, `ruff`, `mypy`; `[tool.ruff]` line-length 100, target `py312`, lint select `E,F,W,I,B,UP,S` with `S101` ignored under `tests/`; `[tool.mypy]` `strict = true`, `files = ["cotraining", "tools", "tests"]`; `[tool.pytest.ini_options]` `testpaths = ["tests"]`; build backend `hatchling` with package `cotraining`. Then run `uv python install 3.12` and `uv lock` in `services/api` to write `uv.lock`
  - Why: research A3; TECH:5 (latest stable pinned at WP0, lockfile committed)
  - Success: `uv.lock` exists; `uv sync --project services/api --frozen` succeeds and `uv run --project services/api python --version` prints `3.12.x`
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api python --version`
- [ ] Step 2.2: Add `services/api/cotraining/__init__.py` (empty docstring) and `services/api/cotraining/py.typed`
  - Why: ARCH:74-88 (package `cotraining`)
  - Success: `uv run python -c "import cotraining"` exits 0
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api python -c "import cotraining"`
- [ ] Step 2.3: Add `services/api/tests/test_settings.py` first: assert `Settings()` has exactly the 39 keys of research §Config keys plus the one operational key `job_heartbeat_seconds`, each with its default and type (e.g. `plan_lock == PlanLock(weekday=Weekday.SUNDAY, hour=20, minute=0)`, `weekly_target_range == IntRange(min=1, max=6)`, `streak_milestones == (2, 4, 8, 12, 26, 52)`, `snap_max_pixels == 4_000_000`), that `Settings` is frozen, that `video_max_seconds` is absent, and that `settings_default_values()` returns the flattened numeric set the scan uses. Run it and see it fail (module missing)
  - Why: user requirement (every key, typed, with defaults); research §Config keys; test first
  - Success: pytest reports the test file failing with an import error before Step 2.4
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_settings.py` (expected red here)
- [ ] Step 2.4: Add `services/api/cotraining/settings.py`: `Weekday` (`enum.Enum` with string values `monday`..`sunday`, so no weekday index joins the default set), `PlanLock` (weekday, hour, minute), `IntRange` (min, max), and `Settings` as `@dataclass(frozen=True, slots=True, kw_only=True)` with one typed field per key in the order BRIEF, SPEC 6A, TECH 5, then `job_heartbeat_seconds: int = 5` under an "Operational (W0)" comment; each field with a one-line comment naming its source line (`BRIEF:288-302`, `SPEC:345-360`, `TECH:118-130`); a module-level `DEFAULTS = Settings()`; and `settings_default_values() -> frozenset[int | float]` that walks the dataclass fields recursively (nested dataclasses, tuples) and excludes `bool`
  - Why: user requirement; ARCH:87 (all config keys in `cotraining.settings`); research Open Decision 3 (the scan reads defaults from here, not a copied list)
  - Success: `tests/test_settings.py` passes
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_settings.py`
- [ ] Step 2.5: Add `services/api/cotraining/app/__init__.py` and `services/api/cotraining/app/ports.py` with `typing.Protocol` classes `Clock` (`def now(self) -> datetime`, timezone-aware UTC) and `RandomSource` (`def randbelow(self, n: int) -> int`); add `services/api/tests/fakes.py` with `FixedClock(at: datetime)` and `SeededRandom(seed: int)` (wraps `random.Random(seed)`; test-only, never imported by `cotraining`)
  - Why: ARCH:79 (ports declared in `cotraining.app`); research §Conventions Observed (fixtures supply `FixedClock` and a seeded source; composition must never wire a seeded source, T7)
  - Success: `uv run mypy` passes on these files
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api mypy`

### [ ] Phase 3: Domain package, test first

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/tests/domain/__init__.py` and `services/api/tests/domain/test_snap_window.py` before any domain code: tests for `window_end(trigger_at, settings)` (returns `trigger_at + snap_window_seconds`), `in_window(now, trigger_at, settings)` (true at `trigger_at`, true one second before the end, false at the end, false one second before `trigger_at`), and a `ValueError` on a naive datetime; `now` comes from `FixedClock(...).now()` in the test, never from the wall clock. Run pytest and record the failing run (ImportError) in the changes log
  - Why: user requirement "Domain logic test first"; research Open Decision 5 (exemplar `snap_window`)
  - Success: pytest fails on `tests/domain/test_snap_window.py` with a missing-module error, and that output is quoted in `.rpi-tracking/changes/2026-12-20/wp0-skeleton-changes.md`
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/domain` (expected red here)
- [ ] Step 3.2: Add `services/api/cotraining/domain/__init__.py` (docstring: no I/O, no clock, no random, no framework import; ARCH:76) and `services/api/cotraining/domain/snap_window.py` implementing `window_end` and `in_window` with `now` and `trigger_at` as parameters and `settings: Settings` passed in; the module imports only `datetime` (types and `timedelta`) and `cotraining.settings`
  - Why: AC-X4; ARCH:76; research Open Decision 5 (absorbed or deleted by `dom-moment-draw` in W2)
  - Success: `tests/domain` passes
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/domain`

### [ ] Phase 4: The clock/random guard and the literal scan

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `services/api/tests/test_scan.py` first, with negative controls on planted files in `tmp_path` (never in the real tree): each of `datetime.now()`, `datetime.now(UTC)`, `datetime.datetime.utcnow()`, `date.today()`, `from datetime import datetime as dt; dt.now()`, `import time; time.time()`, `time.monotonic()`, `import random`, `from random import choice`, `import secrets`, `os.urandom(8)`, `uuid.uuid4()` is reported by `scan_clock_random` with path and line; a docstring or comment mentioning `datetime.now` is not reported; `datetime(2026, 1, 1, tzinfo=UTC)` and `timedelta(seconds=x)` are not reported; for `scan_literals`, a planted `x = 120` (a settings default) is reported, `x = 0` and `x = 1` are not, `True` is not, and a literal in `settings.py` is not; and a test that runs both scans over the real `cotraining` tree and expects zero findings. Run and see it fail (module missing)
  - Why: AC-X1, AC-X4; research §Design sketch (pytest runs the scan over the real tree and over a planted file); test first
  - Success: pytest red with a missing-module error before Step 4.2
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_scan.py` (expected red here)
- [ ] Step 4.2: Add `services/api/tools/__init__.py` and `services/api/tools/scan.py` with:
  - `scan_clock_random(roots) -> list[Finding]`: an `ast` walker over every `.py` under the domain roots (default: `services/api/cotraining/domain` and `services/api/domain` when it exists). It builds an alias map from `import` and `from ... import` (including `as`), reports any import of `random`, `secrets`, `time` or `numpy.random`, and any call whose resolved dotted name is in the banned set: `datetime.datetime.now|utcnow|today|fromtimestamp`, `datetime.date.today`, `time.*`, `os.urandom`, `os.getrandom`, `uuid.uuid1`, `uuid.uuid4`, `random.*`, `secrets.*`, `numpy.random.*`. Constructing `datetime(...)` and using `timedelta` stay allowed.
  - `scan_literals(roots, defaults, allowlist) -> list[Finding]`: an `ast` walker over every `.py` under `services/api/cotraining/` except `settings.py`. It reports each `ast.Constant` that is an `int` or `float` (never `bool`) whose value is in `settings_default_values()`, unless the value is in `ALLOWED_VALUES` or `(relative path, value)` is in `ALLOWED_SITES`.
  - `main()`: CLI `python -m tools.scan [--root <dir>]`, which prints `path:line: <code> <detail>` per finding and exits 1 on any finding, 0 when clean.
  - Why: AC-X1, AC-X4; research Alternatives A and B, Open Decision 3
  - Success: `tests/test_scan.py` passes; `uv run python -m tools.scan` exits 0 on the real tree
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_scan.py`
- [ ] Step 4.3: Add `services/api/tools/scan_allowlist.py` with `ALLOWED_VALUES = {0: "zero/identity", 1: "unit step and identity", -1: "last index"}` and `ALLOWED_SITES` holding only the sites Phases 5-6 actually need, each with a reason string (expected: `("cotraining/http/openapi.py", 2)`: "JSON indent width, not a rule"). No inline waiver comment mechanism exists
  - Why: research Open Decision 3 (allowlist in one file, a reason per entry, no inline waivers)
  - Success: every entry has a non-empty reason; a test in `tests/test_scan.py` asserts every `ALLOWED_SITES` entry still matches a literal in the tree (a stale entry fails)
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_scan.py`

### [ ] Phase 5: API, OpenAPI dump, jobs and entrypoints

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/tests/test_health.py` first (FastAPI `TestClient`: `GET /health` returns 200 and `{"status": "ok"}`; the OpenAPI schema lists `/health` with response model `HealthResponse`), then `services/api/cotraining/http/__init__.py` with `app = FastAPI(title="CoTraining API", version="0.0.0")`, a pydantic `HealthResponse(status: Literal["ok"])` and `@app.get("/health", response_model=HealthResponse, operation_id="getHealth")`; it reads no database and no storage
  - Why: AC-0.1; research §Design sketch (`/health` unversioned, `{"status":"ok"}`)
  - Success: `tests/test_health.py` passes
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_health.py`
- [ ] Step 5.2: Add `services/api/tests/test_openapi.py` first (dumping twice gives identical bytes; output ends in exactly one `\n`, contains no `\r`, keys sorted), then `services/api/cotraining/http/openapi.py`: `python -m cotraining.http.openapi --out <path>` writes `json.dumps(app.openapi(), sort_keys=True, indent=2, ensure_ascii=False) + "\n"` with `newline="\n"`
  - Why: AC-X6; research §Design sketch (contracts)
  - Success: `tests/test_openapi.py` passes
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_openapi.py`
- [ ] Step 5.3: Add `services/api/tests/test_heartbeat.py` first (`run_idle` with an injected `sleep` that stops after N iterations writes the heartbeat file N times; `is_fresh(path, max_age_seconds, now)` is true for a fresh file, false for an old or missing one, with `now` passed in), then `services/api/cotraining/jobs/__init__.py` and `services/api/cotraining/jobs/heartbeat.py`: `run_idle(name, settings, path, sleep=time.sleep, stop=...)` loops writing the current time to `path` every `settings.job_heartbeat_seconds`, logs `"<name> idle: no queue consumed in W0"` once at start, and stops cleanly on SIGTERM; a CLI `python -m cotraining.jobs.heartbeat --check --path <p> --max-age <s>` exits 0 when fresh, 1 otherwise. Jobs may read the wall clock (they are not domain)
  - Why: research A4, Alternative E; D6 (no queue, no WP4 I/O)
  - Success: `tests/test_heartbeat.py` passes; the literal scan stays clean (the interval comes from settings)
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_heartbeat.py`
- [ ] Step 5.4: Add `services/api/cotraining/jobs/tick.py`, `moment.py`, `media.py`, each a `main()` calling `run_idle("<name>", DEFAULTS, Path(os.environ.get("COTRAINING_HEARTBEAT_FILE", "/tmp/heartbeat")))` and an `if __name__ == "__main__": main()` guard, so `python -m cotraining.jobs.tick|moment|media` matches ARCH:92-97
  - Why: ARCH:92-97 (entry points); AC-0.1
  - Success: `uv run python -c "import cotraining.jobs.tick, cotraining.jobs.moment, cotraining.jobs.media"` exits 0
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api python -c "import cotraining.jobs.tick, cotraining.jobs.moment, cotraining.jobs.media"`
- [ ] Step 5.5: Add `services/api/tests/test_entrypoints.py` first (each of `api`, `tick`, `moment`, `media` maps to the right target, with the runners monkeypatched; an unknown role exits 2), then `services/api/cotraining/entrypoints.py`: `python -m cotraining.entrypoints <role>`, where `api` runs `uvicorn.run("cotraining.http:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))` and the job roles call their module's `main()`
  - Why: user requirement (four entrypoints in one image); ARCH:92-97
  - Success: `tests/test_entrypoints.py` passes
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_entrypoints.py`
- [ ] Step 5.6: Run the full Python gate and fix inline: `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run pytest`, `uv run python -m tools.scan` in `services/api`. If a literal finding appears, move the value to settings; add an `ALLOWED_SITES` entry only for a non-rule value, with its reason
  - Why: research §Selected Approach (scan clean on the real tree)
  - Success: all five commands exit 0
  - Validation: the five commands above

### [ ] Phase 6: Contracts package

<!-- parallelizable: false -->

- [ ] Step 6.1: Add root `package.json` (`"private": true`, `"name": "cotraining"`, `"workspaces": ["packages/*"]`, `"engines": {"node": ">=20"}`, `"scripts": {"check": "node scripts/check.mjs"}`) and `packages/contracts/package.json` (`"name": "@cotraining/contracts"`, `"private": true`, `"type": "module"`, `"types": "src/index.ts"`, devDependencies `openapi-typescript` `7.13.0` and `typescript` pinned exactly, scripts `generate` = `node scripts/generate.mjs` and `check` = `node scripts/check-stale.mjs`), then run `npm install` at the root to write `package-lock.json`
  - Why: research Alternative C (workspaces; W1 adds `apps/*`); WAVE:37-38
  - Success: `package-lock.json` exists; `npm ci` succeeds from a clean `node_modules`
  - Validation: `npm --prefix C:/dev/af-wt/wp0-skeleton ci`
- [ ] Step 6.2: Add `packages/contracts/tsconfig.json` (`strict`, `noEmit`, `moduleResolution: "bundler"`, `include: ["src"]`) and `packages/contracts/src/index.ts` (`export type { paths, components, operations } from "./schema";` and `export type HealthResponse = components["schemas"]["HealthResponse"];`)
  - Why: AC-X6; ARCH:69 (`lib/api/` consumes the client)
  - Success: `tsc --noEmit -p packages/contracts` passes after Step 6.3 has generated `schema.d.ts`
  - Validation: `npm --prefix C:/dev/af-wt/wp0-skeleton exec -w @cotraining/contracts -- tsc --noEmit -p .`
- [ ] Step 6.3: Add `packages/contracts/scripts/generate.mjs` (zero dependencies; resolves the repo root from `import.meta.url`): it runs `uv run --project services/api --frozen python -m cotraining.http.openapi --out <outDir>/openapi.json`, then the local `openapi-typescript` bin on that file to `<outDir>/src/schema.d.ts`. `outDir` defaults to `packages/contracts`, and `--out <dir>` overrides it. Run it once to write the committed `openapi.json` and `src/schema.d.ts`. Spawning on Windows: `uv` is an `.exe` (spawn directly); `openapi-typescript` runs as `process.execPath` with its JS bin path, never through a shell
  - Why: AC-X6 ("one command"); research §Design sketch (Windows spawn)
  - Success: `npm run generate -w @cotraining/contracts` exits 0 and writes both files; a second run changes no bytes
  - Validation: `npm --prefix C:/dev/af-wt/wp0-skeleton run generate -w @cotraining/contracts`
- [ ] Step 6.4: Add `packages/contracts/scripts/check-stale.mjs`: it runs `generate.mjs --out <os tmpdir>/cotraining-contracts-<pid>`, folds `\r\n` to `\n` on both sides, byte-compares `openapi.json` and `src/schema.d.ts` with the committed copies, prints `stale: <file>` for each difference and `contracts: run npm run generate -w @cotraining/contracts`, and exits 1 on any difference (0 otherwise). It then runs `tsc --noEmit -p packages/contracts` and removes the temp directory in a `finally`
  - Why: AC-X6 (fails when the committed client is stale)
  - Success: exits 0 on the fresh tree; exits 1 in the negative control of Step 9.4
  - Validation: `npm --prefix C:/dev/af-wt/wp0-skeleton run check -w @cotraining/contracts`
- [ ] Step 6.5: Add `packages/contracts/AGENTS.md` (five headings; generated files are never hand-edited; the one command is `npm run generate -w @cotraining/contracts`; the check fails CI when stale, with W1 wiring it)
  - Why: SPEC:285
  - Success: file exists with the five headings
  - Validation: `grep -c "^## " C:/dev/af-wt/wp0-skeleton/packages/contracts/AGENTS.md`

### [ ] Phase 7: Image and local environment

<!-- parallelizable: false -->

- [ ] Step 7.1: Add `services/worker/Dockerfile` (build context: repo root):
  - a `uv` stage `FROM ghcr.io/astral-sh/uv:0.13.3@sha256:<digest>`, and `FROM python:3.12-slim-bookworm@sha256:<digest>` with both digests read at implement time with `docker buildx imagetools inspect` and recorded in the changes log;
  - `ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1`, `WORKDIR /app`;
  - copy `services/api/pyproject.toml` and `uv.lock`, then `uv sync --frozen --no-dev --no-install-project`;
  - copy `services/api/cotraining`, then `uv sync --frozen --no-dev`;
  - a non-root user `app` (uid 10001) owning nothing but `/tmp`, and `USER app`;
  - `ENV PATH=/app/.venv/bin:$PATH`, `ENTRYPOINT ["python", "-m", "cotraining.entrypoints"]`, `CMD ["api"]`, `EXPOSE 8000`.

  No ffmpeg and no Pillow (TECH:49, research §Codebase line 77).
  - Why: user requirement (one image, four entrypoints, Python 3.12 slim); TECH:18; SPEC:269; ARCH:324
  - Success: `docker build -f services/worker/Dockerfile -t cotraining:dev .` succeeds; `docker run --rm cotraining:dev bogus` exits 2; `docker run --rm --entrypoint id cotraining:dev -u` prints `10001`
  - Validation: `docker build -f C:/dev/af-wt/wp0-skeleton/services/worker/Dockerfile -t cotraining:dev C:/dev/af-wt/wp0-skeleton`
- [ ] Step 7.2: Add `infra/compose.yaml` (`name: cotraining`):
  - `api`: build (context `..`, dockerfile `services/worker/Dockerfile`), image `cotraining:dev`, command `["api"]`, ports `127.0.0.1:4710:8000`, healthcheck `python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"`;
  - `tick`, `moment`, `media`: the same image, command `["tick"]` (and so on), healthcheck `python -m cotraining.jobs.heartbeat --check --path /tmp/heartbeat --max-age 30`;
  - `postgres`: `postgres:16.<minor>`, env `POSTGRES_USER=cotraining`, `POSTGRES_PASSWORD=dev-only-not-a-secret` (with a YAML comment saying it is a local dev placeholder, not a secret), `POSTGRES_DB=cotraining`, ports `127.0.0.1:4711:5432`, named volume `pgdata`, healthcheck `pg_isready -U cotraining -d cotraining`;
  - `azurite`: `mcr.microsoft.com/azure-storage/azurite:3.38.0`, ports `127.0.0.1:4712:10000`, `127.0.0.1:4713:10001`, `127.0.0.1:4714:10002`, healthcheck `nc -z 127.0.0.1 10000`.

  Every service gets `interval: 5s`, `timeout: 3s`, `retries: 10`, `start_period: 10s`. No storage account key and no connection string are written anywhere, and the api does not depend on postgres (W0 reads no database).
  - Why: AC-0.1; research Open Decision 7, host ports, §Design sketch (health model)
  - Success: `docker compose -f infra/compose.yaml config` exits 0
  - Validation: `docker compose -f C:/dev/af-wt/wp0-skeleton/infra/compose.yaml config --quiet`
- [ ] Step 7.3: Add `services/api/AGENTS.md`, `services/worker/AGENTS.md` and `infra/AGENTS.md` (five headings each). `services/api`: the module boundaries of ARCH:74-88, domain purity, settings as the only home of numbers, the scan and how to add an allowlist entry. `services/worker`: one image, four entrypoints, non-root, digest pins. `infra`: ports 4710-4714, the dev-only password statement, no Azurite key, no deployment from here (Bicep is W1)
  - Why: SPEC:285
  - Success: three files with the five headings
  - Validation: `grep -c "^## " C:/dev/af-wt/wp0-skeleton/services/api/AGENTS.md C:/dev/af-wt/wp0-skeleton/services/worker/AGENTS.md C:/dev/af-wt/wp0-skeleton/infra/AGENTS.md`

### [ ] Phase 8: One verification entry point and the operating manual

<!-- parallelizable: false -->

- [ ] Step 8.1: Add `services/api/tests/test_layout.py`: asserts the ARCH 10 top-level paths exist (`AGENTS.md`, `CLAUDE.md`, `apps/mobile`, `apps/web`, `services/api`, `services/worker`, `packages/contracts`, `e2e`, `infra`, `docs/DECISIONS.md`, `docs/adr/0001-*.md` to `0005-*.md`), that `AGENTS.md` exists in the root and in each of `apps/mobile`, `apps/web`, `services/api`, `services/worker`, `packages/contracts`, `infra`, `e2e`, and that `CLAUDE.md` has exactly one line matching `^Repeat threshold: \d+$`
  - Why: AC-0.1; SPEC:285; research A5
  - Success: the test passes after Step 8.3
  - Validation: `uv run --project C:/dev/af-wt/wp0-skeleton/services/api pytest tests/test_layout.py`
- [ ] Step 8.2: Add `scripts/check.mjs` (zero dependencies; repo root from `import.meta.url`, never the cwd). Flags are `--fast` (the default), `--full` and `--keep-going`. It prints one `check: <step> ok|FAIL (<ms>)` line per step and exits 1 at the first failure, or at the end with `--keep-going`.
  - `--fast` runs, in order:
    1. `uv sync --project services/api --frozen`
    2. `uv run --project services/api --frozen ruff check`
    3. `ruff format --check`
    4. `mypy`
    5. `pytest`
    6. `python -m tools.scan`
    7. `npm run check -w @cotraining/contracts`
  - `--full` adds the compose smoke: `docker compose -f infra/compose.yaml up -d --build --wait --wait-timeout 180`, then `fetch("http://127.0.0.1:4710/health")` expecting 200, then `docker compose -f infra/compose.yaml down -v` in a `finally`.
  - Spawning: argument lists are constants. `uv` and `docker` are spawned directly. npm runs as `process.execPath` with the npm CLI path when `npm_execpath` is set, and otherwise with `shell: true` on win32 only and constant arguments.
  - Why: user requirement (one entry point); WAVE:13; research Open Decision 6, §Design sketch (check.mjs)
  - Success: `node scripts/check.mjs` exits 0 and prints 7 `ok` lines
  - Validation: `node C:/dev/af-wt/wp0-skeleton/scripts/check.mjs`
- [ ] Step 8.3: Add root `CLAUDE.md` with these parts:
  - **Header:** pipeline id `cotraining`, decision cotraining-D6, decider David.
  - **What this is:** one paragraph.
  - **Structure table:** the ARCH 10 rows.
  - **Commands block:**
    - `uv sync --project services/api` and `npm ci` (install)
    - `node scripts/check.mjs` (= `--fast`: lint, types, tests, scan, contracts)
    - `node scripts/check.mjs --full` (+ compose smoke)
    - the individual commands: ruff, mypy, pytest, `python -m tools.scan`, `npm run generate -w @cotraining/contracts`, `npm run check -w @cotraining/contracts`, `docker compose -f infra/compose.yaml up -d --wait` and `down -v`
  - **Ports table:** api 4710, postgres 4711, azurite 4712-4714, all on 127.0.0.1, chosen clear of AgentFabrikken's 4000, 4900-4901 and 4930.
  - **Statements:** the dev-only credential statement; no remote, and pushing, merging and deploying are David's; synthetic data only; the D6 bounds.
  - **Threshold:** the plain line `Repeat threshold: 3`, outside any fence, once.
  - **Pointer:** to `AGENTS.md` and `docs/DECISIONS.md`.
  - Why: user requirement; WAVE:192; research A5, A6
  - Success: `tests/test_layout.py` passes; `grep -c "^Repeat threshold: 3$" CLAUDE.md` prints 1
  - Validation: `grep -c "^Repeat threshold: 3$" C:/dev/af-wt/wp0-skeleton/CLAUDE.md`

### [ ] Phase 9: Validation

<!-- parallelizable: false -->

- [ ] Step 9.1: Run project-wide validation
  - Commands: `node scripts/check.mjs` (must exit 0), then `node scripts/check.mjs --full` (must exit 0), from `C:/dev/af-wt/wp0-skeleton`
  - Before `--full`: confirm ports 4710-4714 are free (`netstat -ano | grep -E ":471[0-4] "` prints nothing). Afterwards, confirm `docker compose -f infra/compose.yaml ps -a` lists nothing (the `down -v` ran)
- [ ] Step 9.2: Run the task's compose verification explicitly as well:
  - `docker compose -f infra/compose.yaml up -d --build --wait` (all six services healthy);
  - `docker compose -f infra/compose.yaml ps --format "{{.Service}} {{.Health}}"` showing six `healthy` lines;
  - `curl -fsS http://localhost:4710/health` returning `{"status":"ok"}`;
  - `docker compose -f infra/compose.yaml down -v`.

  Quote the output in the changes log.
- [ ] Step 9.3: Negative control for the clock/random guard and the literal scan (in the real tree, then reverted)
  - Plant `services/api/cotraining/domain/_planted_nc.py` holding `from datetime import datetime` + `def f(): return datetime.now()` + `import random` + `X = 120`. Run `node scripts/check.mjs` and expect a non-zero exit with `_planted_nc.py` named, its lines given, and both a clock/random finding and a literal finding.
  - Delete the file, run `git -C C:/dev/af-wt/wp0-skeleton status --short services/api/cotraining/domain` to confirm it is gone, then run `node scripts/check.mjs` again and expect exit 0.
  - Quote all three outputs in the changes log.
- [ ] Step 9.4: Negative control for the stale-client check
  - Record `sha256sum` of `services/api/cotraining/http/__init__.py`, `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts`, and copy the first file to `.tmp/nc/` (gitignored).
  - Add a field `version: str = "0"` to `HealthResponse`. Run `npm run check -w @cotraining/contracts` and expect exit 1 naming both files as stale.
  - Run `npm run generate -w @cotraining/contracts` and then the check again, and expect exit 0 (AC-X6, one command).
  - Restore the copied source and run `generate` again. Confirm all three `sha256sum` values equal the recorded ones. The files are untracked, so `git checkout --` cannot restore them.
  - Remove `.tmp/nc/` and quote the outputs in the changes log.
- [ ] Step 9.5: Confirm the bounds by search, and quote the output:
  - `grep -rniE "websocket|expo-camera|push|azure.storage|AccountKey|Eby8vdM02" services packages infra scripts` finds no code (AGENTS.md prose mentions are fine);
  - `git -C C:/dev/af-wt/wp0-skeleton remote -v` prints nothing.
- [ ] Step 9.6: Fix minor issues inline (lint, formatting, obvious type errors) and rerun Step 9.1
- [ ] Step 9.7: For anything beyond minor, stop: document it in the changes log and hand it back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- One command passes lint, types, tests, the scan and the contracts check — Command: `node scripts/check.mjs` exits 0 — Traces to: user requirement (check.mjs); WAVE:13
- All six services are healthy and `/health` returns 200 — Command: `node scripts/check.mjs --full` exits 0, and `docker compose -f infra/compose.yaml up -d --wait` + `curl -fsS http://localhost:4710/health` + `docker compose -f infra/compose.yaml down -v` — Traces to: AC-0.1
- The domain was written test first — Command: the red run of `pytest tests/domain` quoted in the changes log before the green one — Traces to: user requirement "Domain logic test first"
- A planted wall-clock, random or settings-literal in the domain fails the check — Command: Step 9.3 (non-zero, then 0 after removal) — Traces to: AC-X1, AC-X4; task negative control
- A changed route makes the check fail until one generate command is run — Command: Step 9.4 — Traces to: AC-X6
- Every config key exists, typed, with its default — Command: `uv run --project services/api pytest tests/test_settings.py` — Traces to: user requirement; research §Config keys
- The layout and the AGENTS.md set match ARCH 10 and SPEC:285 — Command: `uv run --project services/api pytest tests/test_layout.py` — Traces to: AC-0.1; SPEC:285
- `Repeat threshold:` is one plain line — Command: `grep -c "^Repeat threshold: 3$" CLAUDE.md` prints 1 — Traces to: user requirement; research A5

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- ADR 0001-0005 are faithful transcriptions with TECH's status — How to verify: read each against TECH:62-92 — Traces to: user requirement (ADRs)
- No file holds a secret, real personal data or a real name; the Postgres password is visibly a placeholder and documented as one — How to verify: read `infra/compose.yaml`, `CLAUDE.md`, `infra/AGENTS.md`, `services/api/tests/` — Traces to: D6 bounds; AC-X10; non-negotiable 3
- CLAUDE.md and the AGENTS.md files are usable as later slices' operating manual (commands exact and working) — How to verify: run each command in CLAUDE.md's Commands block once — Traces to: WAVE:192
- The Open Decisions below are acceptable to David — How to verify: David reads them at the plan gate — Traces to: research Open Decisions

## Testing

Characterisation: none applies; there is no existing behaviour (task kind `new`). Tests come first for every behaviour module: settings (Step 2.3), the domain exemplar (Step 3.1, red run recorded), the scans (Step 4.1), `/health` (5.1), the OpenAPI dump (5.2), the heartbeat (5.3), the entrypoints (5.5) and the layout (8.1). The suite is pytest under `services/api/tests/`, run by `node scripts/check.mjs`. The contracts check is `packages/contracts/scripts/check-stale.mjs`. The compose smoke is `--full`. Negative controls: planted clock, random and literal violations in `tmp_path` inside `tests/test_scan.py` (permanent, run on every check), the in-tree planted file of Step 9.3 (one-off, reverted and verified), the stale-client control of Step 9.4 (one-off, restored by hash), and the stale-allowlist test of Step 4.3. Fixtures use synthetic names only.

Why it was not caught: N/A - new work, there is no defect to have missed

## Falsifiable Verification

- The domain package cannot read the wall clock or a global random source unnoticed. Fails when: Step 9.3's planted `datetime.now()` or `import random` leaves `node scripts/check.mjs` at exit 0, or a `tmp_path` case in `tests/test_scan.py` (alias import, `datetime.now(UTC)`, `os.urandom`) is not reported
- No settings default appears as a literal in `cotraining/` outside `settings.py` and the reasoned allowlist. Fails when: Step 9.3's planted `X = 120` is not reported, or `python -m tools.scan` reports a finding on the real tree
- The committed generated client cannot go stale silently. Fails when: Step 9.4's changed `HealthResponse` leaves `npm run check -w @cotraining/contracts` at exit 0, or after `generate` the check still exits 1
- The four entrypoints start from one image and become healthy. Fails when: `docker compose -f infra/compose.yaml ps` shows any of the six services other than `healthy` after `up --wait`, or `curl -fsS http://localhost:4710/health` exits non-zero
- Every config key from BRIEF, SPEC 6A and TECH 5 is in `Settings` with its default. Fails when: `tests/test_settings.py` fails, or a key in research §Config keys is absent from `cotraining/settings.py`
- The slice touched nothing outside its bounds. Fails when: `git -C C:/dev/af-wt/wp0-skeleton remote -v` prints a remote, `git -C C:/dev/AgentFabrikken/AgentFabrikken status --short delivery/cotraining` shows a change, or Step 9.5's search finds WebSocket, camera, push or storage-key code

## Bug Class and Guard

N/A - new work, not a bug fix. The slice does add mechanical guards (the clock/random guard and the literal scan) because SPEC AC-X1 and AC-X4 require them, not because a repeat threshold was reached.

## Risks

- `uv` must download CPython 3.12 (local `python` is 3.13) — Mitigation: `uv python install 3.12` in Step 2.1. If there is no network, stop and log it, and never fall back to 3.13, because TECH pins 3.12 and the image must match.
- TypeScript 7.x (the native port) may lack the `tsc` bin or behave differently from 5.x — Mitigation: Open Decision 9. Pin the newest version whose `tsc --noEmit` runs, and record the chosen version and why in the changes log.
- The literal scan collides with ordinary numbers (2, 3, 5 and 60 are defaults) — Mitigation: the scan covers `cotraining/` only, not tests. Values come from settings; `ALLOWED_SITES` holds the few non-rule sites with reasons, and a stale entry fails a test.
- Generated files differ by line endings on Windows — Mitigation: `.gitattributes eol=lf`, the dump writes `newline="\n"`, and the check folds `\r\n` on both sides.
- `--wait` hangs or a healthcheck never passes (slim has no curl; Azurite startup) — Mitigation: the Python `urllib` and `nc` healthchecks, `--wait-timeout 180`, and `down -v` in a `finally`.
- Host ports taken by the time Implement runs — Mitigation: the Step 9.1 pre-check. If a port is taken, pick the next free port in 4715-4729 and update CLAUDE.md, `infra/AGENTS.md`, compose and `check.mjs` together, logged in the changes log.
- The untracked-file negative control restores the wrong bytes — Mitigation: Step 9.4 restores from a copy and verifies with `sha256sum`, never `git checkout --` on untracked files.
- Docker image pulls write to the local Docker cache, and compose creates a volume — Mitigation: local only; `down -v` removes the volume. No registry push, no cloud.

## Open Decisions (resolve before implementing)

Unattended: each is decided on its recommendation for this run, and David may override it at the plan gate.

- 1. Package path: `services/api/cotraining/domain/` (import `cotraining.domain`, ARCH) versus a literal `services/api/domain/` (SPEC AC-X4 text) — Recommended: the ARCH path, with both in the guard's root list, recorded in `docs/DECISIONS.md`; amend the AC-X4 wording at the next SPEC touch. Impact if deferred: later W2 slices would face a package move.
- 2. ADR statuses — Recommended: all five `Proposed` as TECH gives them; David's acceptance changes only the status line. Impact if deferred: none for W0.
- 3. Literal-scan strictness — Recommended: flag every int or float equal to a settings default in `cotraining/` (outside `settings.py`), with `ALLOWED_VALUES = {0, 1, -1}` and per-site `ALLOWED_SITES` entries with reasons in one file, and no inline waivers. Impact if deferred: a looser scan lets numeric rules leak into W2's domain code.
- 4. `Repeat threshold: 3` versus the platform default 7 — Recommended: 3. Impact if deferred: later plans use 7 silently.
- 5. Exemplar domain function — Recommended: `snap_window` (`window_end`, `in_window`), absorbed or deleted by W2 `dom-moment-draw`. Impact if deferred: there would be no test-first domain code, and the guard would scan an empty package.
- 6. `check.mjs` modes — Recommended: no flag = `--fast` (lint, types, tests, scan, contracts); `--full` adds the compose smoke; W1 adds the secret scan. Impact if deferred: W1's `ci.yml` has no stable target.
- 7. Compose credentials — Recommended: Postgres password `dev-only-not-a-secret`, documented as a placeholder; no Azurite key and no connection string anywhere. Impact if deferred: W1's secret scan may flag a key.
- 8. Operational settings key `job_heartbeat_seconds` (default 5), not in any spec list — Recommended: add it, marked "Operational (W0)", so the idle workers' interval is not a literal the scan must waive. Impact if deferred: a waived literal in `jobs/`.
- 9. TypeScript version — Recommended: pin `typescript` 7.1.2 if its `tsc --noEmit` runs on the generated `schema.d.ts`; otherwise pin the newest 5.x, and record the choice. Impact if deferred: the contracts check cannot type-check the client.
- 10. Host ports — Recommended: api 4710, postgres 4711, azurite 4712-4714, all on 127.0.0.1 (free on 2026-12-20 by `netstat`). Impact if deferred: none; Step 9.1 rechecks.
- 11. Settings overrides — Recommended: W0 settings are code defaults only (frozen dataclass), with no environment override until a slice needs one (W2 connection settings). Impact if deferred: none for W0.

## Out of Scope

- CI workflow (`.github/workflows/ci.yml`) and the secret scan — Reason: W1 `wp0-ci-secretscan` (WAVE:35)
- `infra/main.bicep`, parameter file, `deploy.yml`, any Azure resource — Reason: W1 `wp0-infra-bicep`; D6 forbids cloud deployment
- Expo app, `modules/dual-capture`, Next.js app — Reason: W1 `wp0-mobile-shell`, `wp0-web-static`; WP4 for the capture module
- Database roles, migrations, event store, `PgScheduler`, any DB or storage access from the api or workers — Reason: W2 (WAVE:44) and W8 (WAVE:101)
- Camera, upload, queue consumption, push, WebSocket or any realtime transport — Reason: D6 (WP4 I/O locked until C1-C4 close)
- Real domain rules (state machines, moment draw, time rules) — Reason: W2 `dom-*` slices (WAVE:45-47); W0 has only the exemplar
- Editing SPEC, BRIEF, ARCH or anything in the platform repository — Reason: task ("Do not edit anything in the platform repository"); inconsistencies are recorded in `docs/DECISIONS.md` instead
- Adding a git remote, committing, pushing, merging — Reason: D1, README.md; the main session and David own these
- Pillow, ffmpeg and media processing — Reason: no W0 code uses them (TECH:49)
- Spec numbers that are not keys yet (JWT lifetime, the 3 s cue, B1ms `max_connections`) — Reason: research §Config keys; they arrive with WP1 and WP4 under their own decisions
