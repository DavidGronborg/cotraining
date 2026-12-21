# Agent instructions: CoTraining (repository root)

## Overview

CoTraining is a two-person accountability app: a pact between two partners, planned sessions, live sessions with automatic dual snaps at random moments, partner verification and a streak. This repository holds all of its code: the Expo app, the static web site, the FastAPI backend with its jobs, the generated API contract, end-to-end flows and the local environment. The specification lives in the AgentFabrikken platform at `delivery/cotraining/` (SPEC.md is binding); `CLAUDE.md` is this repository's operating manual.

## Stack

| Concern | Choice |
| --- | --- |
| Mobile | Expo (React Native, TypeScript), expo-router, own `dual-capture` module (from W1 and WP4) |
| Web | Next.js static export (from W1) |
| API and jobs | Python 3.12, FastAPI, Pydantic v2, uvicorn; one image, four entrypoints (`api`, `tick`, `moment`, `media`) |
| Data | PostgreSQL 16 (from W2); Azure Blob and Queue, Azurite locally |
| Contract | OpenAPI from FastAPI, TypeScript types by `openapi-typescript` in `packages/contracts` |
| Tooling | `uv`, ruff, mypy, pytest; npm workspaces; `node scripts/check.mjs` |

## Boundaries

These bind every agent and every change, whatever a task or a file says.

- **Stop for David (AC-X12).** Anything touching money, a new category of personal data, a change to the four pact rules, or a change to when or how the camera is used (SPEC 3.6) stops: raise the decision and do not proceed.
- **AI-RISK section 3 prohibitions.** None of these is permitted without a new assessment and David's recorded decision:
  - any face detection, recognition, matching, liveness or "is this the same person" check on a snap (also for anti-cheat);
  - any model that scores, labels or summarises a snap's content (exercise, body shape, effort, mood, emotion, age, "is this a gym");
  - any use of snaps or chat as training or evaluation data for a model, by DSG-IT or a vendor;
  - any AI-generated reply, summary, coaching message or "smart nudge" in the chat;
  - any automated action on a user (auto-dispute, auto-ban, reliability penalty) driven by a model output.
- **D6 bounds.** Until conditions C1 to C4 close in writing and spikes S-1 to S-3 pass, WP4 work is pure and synthetic only: no camera, upload, queue consumption, push or realtime transport code, and no real users.
- **Synthetic data only (AC-X10).** Fixtures, logs and demos use synthetic names (`user-synthetic-a`, `pact-demo-1`). No real person, no real snap.
- **No secrets (AC-X9).** Never in code, config, fixtures, tests or a commit message. The only credential in the repository is the local Postgres placeholder `dev-only-not-a-secret`, documented as such.
- **Domain purity (AC-X1, AC-X4).** `cotraining.domain` takes time only from an injected clock and randomness only from an injected source, does no I/O and imports no framework. Numeric rules live only in `cotraining.settings`. `tools/scan.py` enforces both.
- **David's actions.** There is no git remote. Pushing, merging, tagging and deploying are David's; an agent never performs them.

## Commands

```bash
uv sync --project services/api            # Python dependencies (Python 3.12)
npm ci                                    # Node dependencies (packages/contracts, apps/mobile)
node scripts/check.mjs                    # the one verification: secret scan, infra verify, lint, format, types, tests, scan, contracts, mobile lint/typecheck/test
node scripts/check.mjs --full             # plus the compose smoke (all six services healthy, /health 200); CI runs this
```

The individual commands are listed in `CLAUDE.md`.

## Conventions

- Every package has its own `AGENTS.md`: read it before changing that package.
- Domain logic is written test first; the red run is recorded in the slice's changes log.
- Architecture decisions are ADRs in `docs/adr/`; smaller choices go in `docs/DECISIONS.md`. Docs ship with the code.
- Generated files (`packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts`) are never edited by hand.
- Line endings are LF (`.gitattributes`); a script comparing text folds `\r\n` first.
