# CoTraining

Operating manual for this repository. Every Claude Code session started here reads it.

- **Pipeline id:** `cotraining` (AgentFabrikken; BUILD runs as `/wf-wave` from the platform under decision cotraining-D6)
- **Decider:** David. **Spec:** `delivery/cotraining/SPEC.md` in the AgentFabrikken platform is binding; `design/ARCHITECTURE.md` and `design/TECH-SPEC.md` there are the accepted architecture.
- **Remote:** none. This repository is local only; pushing, merging, tagging and deploying are David's.

## What this is

CoTraining is a two-person accountability app: two partners sign a pact, plan sessions, start a live session in which the app takes dual snaps at random moments, verify each other's sessions and keep a shared streak. This monorepo holds the Expo app, the static web site, the FastAPI backend and its three jobs (one Python package, one image, four entrypoints), the generated API contract, device flows and the local environment.

## Structure

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Root rules for every agent, including the AI-RISK section 3 prohibitions and the AC-X12 stop list |
| `apps/mobile/` | Expo app (SDK 58 development build, workspace `@cotraining/mobile`; `modules/dual-capture/` from WP4) |
| `apps/web/` | Next.js static export: the landing page and the invite-link placeholder (see its AGENTS.md; `npm run build -w @cotraining/web`) |
| `services/api/` | Python package `cotraining`: domain, app, http, jobs, settings; tests; `tools/scan.py` |
| `services/worker/` | The `Dockerfile`: one image, four entrypoints (`api`, `tick`, `moment`, `media`) |
| `packages/contracts/` | OpenAPI schema and the generated TypeScript client (`@cotraining/contracts`) |
| `e2e/` | Maestro device flows (empty until WP10) |
| `infra/` | `compose.yaml` (local environment); Bicep and `verify.mjs` (W1a) |
| `docs/` | `DECISIONS.md`, the ADRs `docs/adr/0001` to `0005`, the release guides (`RELEASE-IOS.md`, `RELEASE-ANDROID.md`), the deploy guide and the operations runbook (`DEPLOY.md`, `RUNBOOK.md`), the store listing and privacy answers (`STORE-METADATA.md`), and `docs/legal/` (DRAFT policies for counsel, not published; `QUESTIONS-FOR-COUNSEL.md`) |
| `scripts/` | `check.mjs`, the one verification entry point; `secret-scan.mjs`, the secret scan; their tests |
| `design/` | Art direction originals (not code) |

Every package directory has its own `AGENTS.md`: read it before changing that package.

## Commands

Run from the repository root. Toolchain: Python 3.12 via `uv`, Node 22.13+ with npm, Docker with Compose.

```bash
uv sync --project services/api            # install: Python 3.12 + dependencies + dev tools
npm ci                                    # install: Node workspaces (packages/contracts, apps/mobile)
node scripts/check.mjs                    # verify (= --fast): secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format --check, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test
node scripts/check.mjs --full             # verify + compose smoke: six services healthy, GET /health 200, then down -v
uv run --directory services/api ruff check                   # lint
uv run --directory services/api ruff format --check          # format
uv run --directory services/api mypy                         # types (strict)
uv run --directory services/api pytest                       # unit tests
uv run --directory services/api python -m tools.scan         # clock/random guard (AC-X4) + literal scan (AC-X1)
node scripts/secret-scan.mjs                                 # secret scan: tracked tree + staged diff (AC-X9)
node --test scripts/secret-scan.test.mjs scripts/ci-workflow.test.mjs   # scanner and ci.yml tests (check.mjs runs every scripts/*.test.mjs)
node infra/verify.mjs                                        # Bicep build + secret-literal scan (needs a Bicep CLI)
npm run generate -w @cotraining/contracts                    # regenerate openapi.json and the TS client (one command, AC-X6)
npm run check -w @cotraining/contracts                       # stale-client check + tsc --noEmit
npm run lint -w @cotraining/mobile                           # mobile lint (eslint-config-expo, zero warnings)
npm run typecheck -w @cotraining/mobile                      # mobile types (tsc --noEmit, strict)
npm test -w @cotraining/mobile                               # mobile tests (jest-expo + React Native Testing Library)
npm run export:ios -w @cotraining/mobile                     # iOS JS bundle into apps/mobile/dist (no native build; that is EAS, docs/RELEASE-IOS.md)
docker compose -f infra/compose.yaml up -d --build --wait    # local environment: all six services healthy
curl -fsS http://localhost:4710/health                       # {"status":"ok"}
docker compose -f infra/compose.yaml down -v                 # stop and remove the local volume
```

`node scripts/check.mjs --fast` is every slice's verification; `--full` runs on `main` after each land. `.github/workflows/ci.yml` runs `node scripts/check.mjs --full` on every push and pull request once a remote exists; it has not run yet. `infra/verify.mjs` needs the Bicep CLI (`az bicep install`), so the check fails without one. There is no production build step beyond the image (`docker build -f services/worker/Dockerfile -t cotraining:dev .`) and, for the iOS app, the EAS cloud build that David runs: `docs/RELEASE-IOS.md` takes a build to TestFlight internal testing.

## Ports

All bound to `127.0.0.1`, chosen clear of AgentFabrikken's 4000, 4900-4901 and the 4930 block:

| Service | Host port | Container port |
| --- | --- | --- |
| api | 4710 | 8000 |
| postgres | 4711 | 5432 |
| azurite blob | 4712 | 10000 |
| azurite queue | 4713 | 10001 |
| azurite table | 4714 | 10002 |

Change a port in `infra/compose.yaml`, this table, `infra/AGENTS.md` and `scripts/check.mjs` together.

## Rules

- **No secrets.** Never in code, config, fixtures, tests or a commit message. The local Postgres password `dev-only-not-a-secret` in `infra/compose.yaml` is a development placeholder and not a secret; it is the only credential in the repository. Azurite's account key is written nowhere.
- **Synthetic data only.** Fixtures, logs and demos use synthetic names (`user-synthetic-a`, `pact-demo-1`); no real person and no real snap (AC-X10).
- **D6 bounds.** WP4 I/O (camera, upload, queue consumption, push, realtime transport) and real users stay locked until conditions C1 to C4 close and spikes S-1 to S-3 pass. Before that, WP4 work is pure and synthetic only. cotraining-D12 (2026-12-31) amends it for building: push delivery (the Expo sender, behind `COTRAINING_PUSH_SENDER`, off by default) is built and runs with David's own devices and the synthetic testers only; real users still wait for C1 to C4.
- **Stop for David (AC-X12)** on money, a new category of personal data, a change to the four pact rules, or a change to when or how the camera is used.
- **Domain logic is pure and written test first.** Time and randomness are injected; numbers live in `cotraining.settings`. `tools/scan.py` enforces it.
- **No git remote, no deployment.** Pushing, merging, tagging and deploying are David's actions.
- Line endings are LF (`.gitattributes`); a script comparing text folds `\r\n` first.

Repeat threshold: 3

See `AGENTS.md` for the agent rules and `docs/DECISIONS.md` for the decisions and ADRs.
