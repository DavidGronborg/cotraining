# Agent instructions: infra

## Overview

The environments. In W0 this is `compose.yaml`, the local environment: api, tick, moment, media, PostgreSQL 16 and Azurite, all brought to healthy by `docker compose up --wait` (AC-0.1). W1 adds `main.bicep`, one parameter file and the GitHub workflows (`wp0-infra-bicep`, `wp0-ci-secretscan`).

## Stack

| Concern | Choice |
| --- | --- |
| Local | Docker Compose: the backend image (`services/worker/Dockerfile`), `postgres:16.16`, `mcr.microsoft.com/azure-storage/azurite:3.38.0` |
| Hosted (W1+) | Bicep with a `location` parameter; Azure Container Apps, PostgreSQL Flexible, Storage |

## Boundaries

- **Ports**, all bound to `127.0.0.1`: api **4710**, postgres **4711**, azurite blob **4712**, queue **4713**, table **4714**. They are clear of AgentFabrikken's 4000, 4900-4901 and the 4930 block. Change them together in `compose.yaml`, `CLAUDE.md`, this file and `scripts/check.mjs`.
- **Credentials.** The Postgres password `dev-only-not-a-secret` is a local development placeholder and not a secret; it is the only credential in the repository. Azurite's published account key is written nowhere, and no connection string is either.
- **No deployment from here.** Nothing in this directory deploys; `deploy.yml` (W1) runs only after David creates the resource group, identity and secrets, and pushing, merging and deploying are David's.
- Local data is synthetic; `down -v` removes the Postgres volume.

## Commands

Run from the repository root:

```bash
docker compose -f infra/compose.yaml up -d --build --wait    # all six services healthy
docker compose -f infra/compose.yaml ps                      # status and health
curl -fsS http://localhost:4710/health                       # {"status":"ok"}
docker compose -f infra/compose.yaml down -v                 # stop and remove the volume
```

`node scripts/check.mjs --full` runs the same smoke test.

## Conventions

- Every service has a healthcheck: the api fetches `/health` with Python's `urllib` (slim has no curl), the workers check their heartbeat file's age, Postgres runs `pg_isready`, Azurite `nc -z`.
- Image tags are pinned (no `latest`).
