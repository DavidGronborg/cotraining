<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-skeleton | agent: research:wp0-skeleton -->
# Research: wp0-skeleton (CoTraining BUILD wave W0)

**Commit:** d1a69040164f1691ab68be776f874fa86116020e
**Branch:** run/wp0-skeleton
**Repo:** wp0-skeleton (a worktree of `C:/dev/cotraining`; its main is `d1a6904`)
**Date:** 2026-12-20

Slice `wp0-skeleton` of pipeline `cotraining` (decision cotraining-D6) builds the monorepo skeleton in a repository that today holds only `README.md` and `design/art/` (worktree `ls`, `git log`: one commit `d1a6904`). The delivery record is in the platform at `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/` and was read, not edited. Citations `SPEC`, `ARCH`, `TECH`, `BRIEF`, `WAVE` are `SPEC.md`, `design/ARCHITECTURE.md`, `design/TECH-SPEC.md`, `BRIEF.md`, `build/WAVE-PLAN.md` in that directory. Research only: nothing here is code.

## Scope and Success Criteria

- Scope in: the 12 deliverables of the task (layout, CLAUDE.md and AGENTS.md files, DECISIONS.md and ADRs 0001-0005, `cotraining.settings`, pure domain package with clock/random guard and literal scan, Dockerfile with four entrypoints, `infra/compose.yaml` with six services, `GET /health`, `scripts/check.mjs`, `packages/contracts` generate and stale check). Acceptance: AC-0.1, AC-X1, AC-X4, AC-X6 (WAVE:29), plus AC-X10 and the D6 bounds.
- Scope out: CI workflow and secret scan (W1 `wp0-ci-secretscan`, WAVE:35), Bicep (W1), Expo and Next.js apps (W1), DB roles, migrations and the event store (W2), anything WP4 (camera, upload, queue consumption, push, WebSocket; D6, WAVE:14), any remote, any deployment.
- Assumptions (nobody can be asked; each is also under Open Decisions where David could object):
  - A1. The Python package root is `services/api/cotraining/`, so the domain is `services/api/cotraining/domain/`. SPEC AC-X4 and BRIEF rule 4 say `services/api/domain/`; ARCH 2.2 says `cotraining.domain`. The scans take a configurable root list so both read the same.
  - A2. The `Dockerfile` lives in `services/worker/` (ARCH 10 gives that directory "job entrypoints and Dockerfile stage (shares the api package)") with the repository root as build context.
  - A3. Python tooling is `uv` with `uv.lock` committed, `ruff` and `mypy`, pinned to 3.12; Node tooling is npm with a root `package.json` using workspaces and `package-lock.json` committed.
  - A4. The W0 workers (tick, moment, media) are idle heartbeat shells: they consume no queue (no WP4 I/O).
  - A5. `Repeat threshold: 3` for this greenfield repo (the platform default is 7; `scripts/plan-sections.mjs:197-205` reads one integer line from CLAUDE.md).
  - A6. The repo has no `CLAUDE.md` yet, so the task's verification commands are this slice's criteria (said in the task); the slice creates the CLAUDE.md that later slices read (WAVE:192 asks for exactly this).
- Success criteria for this research:
  - The planner can begin without re-investigating the config key list, the tool choices, the ports or the compose health model.
  - One approach is selected with evidence; every conflict between SPEC, ARCH and TECH is recorded with its resolution.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp0-skeleton --term wp0-skeleton --term cotraining.settings --term scripts/check.mjs --repo C:/dev/af-wt/wp0-skeleton` exited 1 with one hit: branch `run/wp0-skeleton-union`, "merged into HEAD". Disposition: unrelated to shipped content. It is this wave's own integration branch at the same commit (`git worktree list`: both `wp0-skeleton` and `wp0-skeleton-union` at `d1a6904`; `git -C ../wp0-skeleton-union status --short` is empty); no commit, pickaxe, file or tracking hit exists. `C:/dev/cotraining` holds only `README.md` and `design/`.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; the repository has no code.
- Premise: N/A - new work, no existing behaviour to confirm. The one outside premise, that `wf-external-repo` has landed (WAVE:10, D6 effect), is evidenced by this run itself: the platform log shows `a58a4dcd record merge run/wf-external-repo-r5` and this worktree exists as a registered external-repo worktree.

## Research Questions

1. What exactly does ARCH 10 require, and where do SPEC, ARCH, TECH and BRIEF disagree on layout and names?
2. Which config keys exist (SPEC 6A, TECH 5, BRIEF), with which types and defaults, and which are retired?
3. How should the clock/random guard and the literal scan be built so they are real tests, not text greps, and can be negative-controlled?
4. What does "healthy" mean for six services when four of them are idle shells, and which host ports are free?
5. How do `scripts/check.mjs`, the contracts generate command and the stale-client check fit together, and what Windows pitfalls apply?
6. What goes into CLAUDE.md, AGENTS.md, DECISIONS.md and the ADRs, including the `Repeat threshold:` line?
7. Which toolchain is available on this machine, and what must be fetched?

## Selected Approach

**One slice, built bottom-up in this order: docs and contract files, settings and domain tests first, scans, API, contracts, Dockerfile and compose, `check.mjs` last, then the three verifications.** Python 3.12 with `uv`, `ruff`, `mypy`, `pytest`; Node scripts without dependencies; `openapi-typescript` only inside `packages/contracts`.

**Rationale:**

- ARCH 10 (ARCH:315-329) fixes the tree, WAVE:29 fixes the slice content, and WAVE:37-38 shows later slices share the root `package.json` and lockfile, so W0 must create them.
- The scans are Python `ast` walkers run by pytest and by `check.mjs`, because AC-X1 and AC-X4 ask for "a test (or lint rule)" and a test that parses syntax avoids the false hits of a text grep (comments, strings, type annotations).
- Compose "healthy" is made real by a healthcheck on every service, including a heartbeat-file check for the idle workers; `--wait` then fails on any unhealthy service.

**Pattern reference:** no cotraining code exists to mirror. The conventions mirrored are the platform's: `scripts/check.mjs`-style zero-dependency Node entry points (`C:/dev/AgentFabrikken/AgentFabrikken/scripts/*.mjs`), the `Repeat threshold:` line (`scripts/plan-sections.mjs:197-205`), and ARCH 2.2 module names.

**Implementation impact (preview, not a plan):**

- Root: `CLAUDE.md`, `AGENTS.md`, `package.json`, `package-lock.json`, `.gitattributes` (`* text=auto eol=lf`), `.gitignore`, `.editorconfig`, `.dockerignore`.
- `docs/DECISIONS.md`, `docs/adr/0001-*.md` to `0005-*.md` (transcribed from TECH:62-92).
- `services/api/` (`pyproject.toml`, `uv.lock`, `.python-version`, `AGENTS.md`, `cotraining/{settings.py,domain/,app/ports.py,http/,jobs/}`, `tests/`, `tools/` for the scans).
- `services/worker/` (`Dockerfile`, `AGENTS.md`), `infra/` (`compose.yaml`, `AGENTS.md`), `packages/contracts/` (`package.json`, `openapi.json`, generated client, `scripts/*.mjs`, `AGENTS.md`), `scripts/check.mjs`.
- Empty-by-design directories `apps/mobile`, `apps/web`, `e2e` get an `AGENTS.md` each (SPEC 6 item 5 names them, SPEC:285) and nothing else.

## Evidence

### Codebase

- `C:/dev/af-wt/wp0-skeleton` (`ls -la`, `git log`) - contains `README.md` and `design/art/` only, one commit; `core.autocrlf` is `true` globally, so Windows checkouts are CRLF while git stores LF. A `.gitattributes` with `eol=lf` is needed so generated files compare byte-equal (see the platform memory note on LF versus CRLF and `central/AGENTS.md` practice of folding `\r\n`).
- `README.md:1-5` - repo is local only, no remote until David makes one (D1); the slice must not add a remote.
- `ARCH:315-329` - repository layout: `AGENTS.md`, `apps/mobile/` (with `modules/dual-capture/`), `apps/web/`, `services/api/`, `services/worker/`, `packages/contracts/`, `e2e/`, `infra/` (compose, Bicep, workflows), `docs/` (DECISIONS.md, ADRs `docs/adr/0001` to `0005`).
- `ARCH:74-88` - backend modules: `cotraining.domain` ("No I/O, no clock, no random, no framework import"), `cotraining.app` (ports `Clock`, `RandomSource`, ... declared here), `cotraining.http`, `cotraining.jobs.tick|moment|media`, `cotraining.settings` ("all config keys of BRIEF and SPEC 6A, plus TECH section 5"), `cotraining.composition`.
- `ARCH:92-97` - entry points: `uvicorn cotraining.http:app`; `python -m cotraining.jobs.tick`, `.moment`, `.media`. BRIEF:189 still says `uvicorn cotraining.api:app` and three entrypoints; SPEC was amended to four (SPEC:19-23) and ARCH is the accepted architecture, so `cotraining.http:app` wins.
- `ARCH:310` - local environment: "api, tick (loop), moment and media workers using `PgScheduler`, postgres, azurite". `PgScheduler` is W8 work (WAVE:101); in W0 the workers are idle shells (A4).
- `SPEC:104,107` - AC-X1: a test or lint rule scans `services/` for config values' literals and fails on a hit outside the settings module. AC-X4: a test fails if `datetime.now`, `time.time`, `random` "or equivalents" are called under `services/api/domain/`.
- `SPEC:109` - AC-X6: changing a route changes the schema and the generated TS client in one command; CI fails when the committed client is stale. W0 builds the command and the check; the CI call is W1 (WAVE:35).
- `SPEC:119` - AC-0.1: `docker compose up` brings api, tick, moment, media, postgres and azurite to healthy and `GET /health` returns 200.
- `SPEC:285` - Definition of done 5: `AGENTS.md` at the root and in each of `apps/mobile`, `apps/web`, `services/api`, `services/worker`, `packages/contracts`, `infra` (what it is, how to run its tests, its rules). ARCH:326 also lists `e2e/` with an AGENTS.md.
- `SPEC:269`, `TECH:18` - image: `python:3.12-slim-bookworm` pinned by digest, non-root user, one image, four entrypoints; no ffmpeg. `docker manifest inspect python:3.12-slim-bookworm` succeeds (today), so the digest can be read at implement time. Pillow is a wheel needing no system library (TECH:49) and no W0 code uses it, so W0 does not install it.
- `SPEC:249,257,113` and `WAVE:14` - D6 bounds: no camera, upload, queue, push or WebSocket code; synthetic data only.
- `BRIEF:288-302` and `SPEC:343-362` and `TECH:118-130` - the config keys (below).
- `WAVE:29` - W0 is one slice with exactly the task's content; `WAVE:37-38` - later slices share root `package.json` and lockfile; `WAVE:13` - `node scripts/check.mjs --fast` is every slice's verification and `--full` runs on `main` after each land; `WAVE:35` - W1's `ci.yml` calls `--full`; `WAVE:192` - the plan must name cotraining's CLAUDE.md and `check.mjs --fast`.
- `TECH:62-92` - five ADRs, all `Status: Proposed` ("for David at the architecture gate" for ADR-01; "Proposed" for 02, 03; "Proposed; S-1 confirms or sends it back" for 04; "Proposed; closes condition C5" for 05). The task says "status as TECH-SPEC gives it", so all five are transcribed as Proposed. ARCH:5 says the architecture is "pending David's choice"; I found no acceptance record in `decisions/` (D6 `decisions/2026-12-17-2.md` accepts the architecture implicitly through "SPEC.md is amended to the accepted architecture"), so changing a status to Accepted would be inventing.
- `scripts/plan-sections.mjs:197-205` (platform) - `Repeat threshold:` must be one integer line (1 to 1000); two disagreeing lines or a fenced line make it ambiguous (`central/test/start-gates.test.mjs:356-368`).
- `blueprints/project-api/AGENTS.md:1-29` (platform) - the AGENTS.md template headings: Overview, Stack, Boundaries, Commands, Conventions; `blueprints/project-root/CLAUDE.md:36-46` - the Commands block shape.

#### Config keys (the settings module)

39 keys: 12 from BRIEF:288-302 (`video_max_seconds` is retired by SPEC:362 and is not a key), 15 from SPEC:345-360 (the `snaps_per_session_min/max` pair counts as two), 12 from TECH:118-130.

| Source | Keys and defaults |
| --- | --- |
| BRIEF | `plan_lock` Sunday 20:00 pact time (typed as weekday + hour + minute, not a string); `weekly_target_range` 1 to 6; `upload_max_mb` 50 (capped by `snap_max_mb` for snaps, SPEC:362); `verify_timeout_hours` 24; `rescue_window_hours` 24; `rescues_per_week` 1; `reschedules_per_user_per_week` 1; `pause_max_days` 14; `nudges_per_day` 3; `callout_after_minutes` 60; `media_retention_days` 90; `reliability_window_weeks` 8 |
| SPEC 6A | `snaps_per_session_min` 2; `snaps_per_session_max` 3; `snap_window_seconds` 120; `snap_edge_margin_minutes` 5; `snap_min_gap_minutes` 5; `snap_trigger_tolerance_seconds` 15; `dual_capture_max_gap_ms` 1500; `snap_max_mb` 8; `session_min_minutes` 15; `session_max_hours` 4; `session_grace_minutes` 15; `live_snap_target_seconds` 10; `chat_message_max_chars` 500; `streak_risk_hours` 24; `streak_milestones` (2, 4, 8, 12, 26, 52) weeks |
| TECH 5 | `moment_wake_lead_seconds` 90; `foreground_ack_seconds` 5; `snap_upload_grace_seconds` 60; `upload_sas_minutes` 5; `read_sas_minutes` 5; `magic_link_minutes` 15; `snap_max_pixels` 4000000; `snap_display_px` 1600; `snap_thumb_px` 320; `ws_heartbeat_seconds` 25; `ws_max_connections_per_user` 3; `uploads_lifecycle_days` 1 |

Numbers in the specs that are not keys in any list (so not in W0 settings, noted so the planner does not invent them): JWT access 15 min (SPEC:253), signed URL 5 min (SPEC:251, covered by `read_sas_minutes`), the 3 s cue (TECH:86), `max_connections` of B1ms (TECH:74 "VERIFY"). They surface in WP1 and WP4 as new keys with their own decision.

### External

- `npm view openapi-typescript version` - 7.13.0; `npm view typescript version` - 7.1.2 (verified 2026-12-20). Pin both in `packages/contracts/package.json` and commit the lockfile; the check must not depend on a registry beyond `npm ci`.
- `python -m pip index versions fastapi` - 0.168.3 current (verified 2026-12-20). TECH:5 says versions are "pinned at WP0 (lockfiles committed); latest stable on the day WP0 runs, checked then", so the implementer reads the current versions again and lets `uv lock` record them.
- `uv python list` offers `cpython-3.12.15` as a download; local `python` is 3.13.14, so `uv` must fetch 3.12 (verified 2026-12-20). The Dockerfile base and the local runtime must agree on 3.12 (`.python-version`).
- `docker run ... azurite` (image pulled today, `mcr.microsoft.com/azure-storage/azurite:latest`): version 3.38.0, Alpine, entrypoint `docker-entrypoint.sh`, command `azurite -l /data --blobHost 0.0.0.0 --queueHost 0.0.0.0 --tableHost 0.0.0.0`, and both `/usr/bin/nc` and `node` exist. Pin the tag `3.38.0` in compose (not `latest`) and use `nc -z 127.0.0.1 10000` as the healthcheck. Side effect of this research: that image is now in the local Docker cache; nothing else was started.
- Local images already present: `postgres:16`, `postgres:16-alpine`, `python:3.12-slim` (`docker image ls`). The pinned `python:3.12-slim-bookworm` digest and a `postgres:16.x` tag are read at implement time.
- Docker: Docker Desktop, Server 29.10.1, Compose v5.8.1 (`docker info`, `docker compose version`); Node v24.11.1; npm 11.6.2; uv 0.13.3. `ruff`, `mypy`, `pytest` are not installed globally and come from the project's `uv` environment.

### Conventions Observed

- Settings are the only home of numeric rules (SPEC:104, ARCH:87); domain functions receive them as arguments.
- Ports (`Clock`, `RandomSource`) are declared in `cotraining.app` (ARCH:79); the domain never imports them and takes `now` and a draw source as parameters. The domain test fixtures supply `FixedClock` and a seeded source; `cotraining.composition` (later) must not wire a seeded source (ARCH:88, T7).
- Time and randomness violations to detect (AC-X4 "or equivalents"): `datetime.now/utcnow/today` and `date.today` called on the type or the module, `time.time/time_ns/monotonic/perf_counter/sleep`, any `random.*` or `from random import ...`, `secrets.*`, `os.urandom`, `uuid.uuid1/uuid4`, `numpy.random`. Using `datetime` as a type or constructing one from arguments is allowed.
- Settings values that collide with structural numbers: defaults 1, 2, 3, 5, 15, 24 and 60 are also ordinary arithmetic (units, indexes). A naive "any literal equal to a default" scan would fail on `0`, `1`, `24`, `60`. The scan therefore needs an explicit, reasoned allowlist (see Open Decisions 3).
- Test-first: pytest tests for the domain function are written and seen failing before the function exists (task: "Domain logic test first"); the changes log records that.

## Alternatives Evaluated

### Alternative A: grep-based literal scan in Node only

- Summary: `check.mjs` greps `services/` for the banned names and literal values.
- Pros: no Python needed for the scan; one language for `check.mjs`.
- Cons: matches comments, docstrings and strings; cannot tell `datetime` the type from `datetime.now()`; aliases (`import time as t`) escape it.
- Rejected because: AC-X4 says "or equivalents" and the negative control must fail for a planted call but not for a mention in a docstring; only a syntax walk gives that (Conventions Observed above).

### Alternative B: ruff rules instead of a custom scan

- Summary: use `ruff` `DTZ` (datetime without tz), `flake8-tidy-imports` banned-api and `S311`.
- Pros: no custom code; runs in the lint step.
- Cons: `DTZ005` flags `datetime.now()` without tz but allows `datetime.now(UTC)`, which is still a wall-clock read; banned-api cannot express "numeric literal equal to a settings default"; AC-X1 has no ruff equivalent.
- Rejected because: it leaves AC-X4 open for `datetime.now(UTC)` and cannot do AC-X1. `ruff` stays for style, and `flake8-tidy-imports` may add a belt-and-braces import ban on `random` in the domain, in addition to the scan.

### Alternative C: expo-style single root `package.json` for everything (no workspaces)

- Summary: `packages/contracts` has no `package.json`; the root one holds the generator.
- Pros: one lockfile entry.
- Cons: W1 `wp0-mobile-shell` and `wp0-web-static` both edit the root `package.json` and lockfile (WAVE:37-38) and are marked non-parallel for that reason; with no workspace for contracts the generated client has no package to import from (`lib/api/` consumes it, ARCH:69).
- Rejected because: workspaces give the mobile app a `@cotraining/contracts` import path and keep the generator's dependencies out of the apps.

### Alternative D: Dockerfile in `services/api/`

- Summary: the image builds from the api directory.
- Pros: shorter paths.
- Cons: ARCH:324 assigns the Dockerfile stage to `services/worker/`, and a build context of `services/api` hides `docs/` and `scripts/` the image does not need but the layout test might.
- Rejected because: ARCH 10 is the accepted layout; the Dockerfile sits in `services/worker/` with the repo root as context and `.dockerignore` trimming it.

### Alternative E: workers as bare `sleep` containers

- Summary: tick, moment and media run `sleep infinity` so compose is green.
- Pros: trivial.
- Cons: "healthy" would prove nothing about the entrypoints and the four-entrypoint claim would be untested.
- Rejected because: AC-0.1 is about the real entrypoints; each job module has a `main()` that writes a heartbeat file and the healthcheck checks its age. This still touches no queue.

## Open Decisions for the User

None block the slice; each is recorded with the recommendation the plan will follow unless David overrides.

1. Package path (A1) - `services/api/cotraining/domain/` (recommended; matches ARCH, import name `cotraining`) versus a literal `services/api/domain/` (matches SPEC AC-X4 text). Recommendation: the first, and amend the AC-X4 wording at the next SPEC touch; both paths are in the scan's root list.
2. ADR statuses - all five stay `Proposed` as TECH-SPEC gives them. David may record acceptance (ADR-01 is explicitly "for David at the architecture gate"); an acceptance changes the file's status line only.
3. Literal-scan strictness - flag numeric literals in `services/api/cotraining/{domain,app,http,jobs}/` equal to a settings default, with an allowlist of `0`, `1`, `-1` and named unit constants (seconds per minute, hours per day, days per week) kept in one file with a reason per entry; no inline waiver comments. Alternative: scan only values with magnitude over 9. Recommendation: the allowlist, because a waiver comment defeats the guard.
4. `Repeat threshold: 3` (A5) versus the platform default 7. Recommendation 3, because there is no history here and over-guarding and under-guarding weigh the same in `plan-sections.mjs`.
5. Exemplar domain function - W0 needs one pure function to test first; `dom-state-machines`, `dom-moment-draw` and `dom-time-rules` are W2 (WAVE:45-47) and must not be pre-empted. Recommendation: a tiny `snap_window` function (window end from a trigger instant and `snap_window_seconds`; whether `now` lies inside it) that exercises clock injection and settings passing, and is deleted or absorbed by `dom-moment-draw` with no migration cost.
6. `--full` content - recommendation: `--fast` is lint, types, tests, literal scan, stale-contract; `--full` adds the compose smoke (`up -d --wait`, curl `/health`, `down -v`). W1 adds the secret scan to the chain (WAVE:35). The default with no flag equals `--fast`.
7. Compose dev credentials - the Postgres password is an obvious placeholder (`dev-only-not-a-secret`), documented as dev-only in CLAUDE.md and `infra/AGENTS.md`. Azurite's published well-known account key is deliberately not written anywhere (the services need no storage access in W0, and W1's secret scan would flag it); storage endpoints are passed without a key.

Host ports (checked free by `netstat -ano` on 2026-12-20; AgentFabrikken holds 4000, 4900-4901, 4930; 5432, 5433, 3000, 8080 are also taken on this machine), all bound to `127.0.0.1`: api **4710**, postgres **4711**, azurite blob **4712**, queue **4713**, table **4714**. Recommendation: document them in CLAUDE.md and `infra/AGENTS.md`.

Spec inconsistencies found and the resolution the plan will record in `docs/DECISIONS.md` (no spec file is edited):

- BRIEF:189 `cotraining.api:app` and three entrypoints versus ARCH:94 `cotraining.http:app` and four: ARCH wins (SPEC:23).
- SPEC:104,107 `services/api/domain/` versus ARCH `cotraining.domain` (A1).
- BRIEF layout (BRIEF:139-148) lacks `e2e/`; ARCH:326 has it: ARCH wins.
- BRIEF `video_max_seconds`: retired (SPEC:362), not a key.

### Design sketch for the tricky parts (for the plan, not a plan)

- Health model: `api` healthcheck is a Python `urllib` GET of `/health` (slim has no curl); `postgres` is `pg_isready`; `azurite` is `nc -z`; `tick`, `moment`, `media` write `/tmp/heartbeat` every few seconds and the healthcheck command fails when it is older than a threshold or missing. All six get `start_period` and `interval` short enough for `--wait` to finish in well under two minutes. `services api` depends on `postgres` healthy only if the API uses it; W0's does not, so it may start independently (the plan chooses).
- `/health` returns `{"status":"ok"}` with 200 at the unversioned path (SPEC AC-0.4 calls `/health`); other routes will live under `/v1`.
- Contracts: `python -m cotraining.http.openapi` writes `packages/contracts/openapi.json` (sorted keys, 2-space indent, LF, trailing newline); `npm run generate -w packages/contracts` runs that, then `openapi-typescript` to `src/schema.d.ts`; `npm run check -w packages/contracts` regenerates into a temp directory, folds `\r\n`, byte-compares to the committed files, and exits 1 with the diff names when different; it also runs `tsc --noEmit` on the client. `check.mjs` calls `check`, so one command changes both artefacts and one check proves it (AC-X6). Negative control: edit a route's response model, run check, expect exit 1, run generate, expect exit 0.
- `check.mjs`: resolves the repo root from its own path (not the cwd); steps print one line each and stop at the first failure unless `--keep-going`; on Windows Node 24 refuses to spawn `.cmd` files without a shell, so npm and uv are launched through `process.execPath` with `npm_execpath` or with `shell: true` and fixed arguments only (the argument lists are constants, never user input).
- Domain literal scan and clock/random guard: one module `services/api/tools/scan.py` with two checks and a `--root` argument; pytest runs it over the real tree and over a temporary planted file, and `check.mjs` runs it over the real tree. Negative controls for the slice verification: plant `datetime.now()` and `random.random()` in a domain file, run `node scripts/check.mjs --fast`, expect non-zero with the file and line named, revert with `git checkout -- <file>` (or delete the planted file).
- AGENTS.md per package: Overview, Stack, Boundaries, Commands, Conventions (the blueprint's headings, `blueprints/project-api/AGENTS.md`), filled in; the AI-RISK section 3 prohibitions go in the root file (ARCH:319) and so does AC-X12 (stop for David on money, new personal-data category, pact rules, camera behaviour).
- Root CLAUDE.md must contain: structure table, exact commands (install, test, lint, types, scan, contracts generate, compose up/down), ports, dev-only credential statement, the A10-style note that there is no client here and pushing, merging and deploying are David's, the synthetic-data rule, and `Repeat threshold: 3` as a plain line outside any fence.

## Potential Next Research

- Secret-scan allowlist for the compose placeholder - Reason: W1 adds the scan and the dev password must not trip it. Reference: WAVE:35, Open Decision 7.
- First real consumer of an infra setting (database URL, storage endpoints) - Reason: W0 settings hold domain keys only; connection settings arrive with the W2 event store. Reference: WAVE:44.
- `max_connections` on B1ms and WebSocket keep-alive - Reason: TECH:74 "VERIFY", belongs to spike S-2. Reference: TECH:74.
- Aligning SPEC AC-X4 path wording and BRIEF layout to ARCH - Reason: three documents disagree (see inconsistencies). Reference: SPEC:104,107; BRIEF:139-148,189.
