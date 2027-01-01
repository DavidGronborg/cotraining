# Agent instructions: infra

## Overview

The environments. `compose.yaml` is the local environment: api, tick, moment, media, PostgreSQL 16 and Azurite, all brought to healthy by `docker compose up --wait` (AC-0.1). The hosted environment (W1a, `wp0-infra-bicep`) is `main.bicep` with its one parameter file `main.dev.bicepparam`, linter levels in `bicepconfig.json`, the offline check `verify.mjs`, and the manual deploy `.github/workflows/deploy.yml`. David's hand steps before any deploy are in `docs/DEPLOY.md`.

## Stack

| Concern | Choice |
| --- | --- |
| Local | Docker Compose: the backend image (`services/worker/Dockerfile`), `postgres:16.16`, `mcr.microsoft.com/azure-storage/azurite:3.38.0` |
| Hosted | Bicep (`main.bicep`, resource-group scope, `location` parameter defaulting to `swedencentral`): Container Apps environment with the app `ca-cotraining-api`, the jobs tick, moment and media, and the manually triggered job `caj-cotraining-migrate` (`alembic upgrade head`, as the admin login) from the one image; PostgreSQL Flexible (B1ms, PG 16); Storage (containers `uploads`, `proofs`; queues `moment-fires`, `media-jobs`); Key Vault; Log Analytics; user-assigned identity `id-cotraining` with three data-plane roles |
| Deploy | `.github/workflows/deploy.yml`: `workflow_dispatch` only, `mode` what-if (default), deploy or migrate (starts `caj-cotraining-migrate` and waits), Azure OIDC, identifiers from repository variables |
| Secrets | `scripts/hosting-secrets.ps1` (David runs it): the role passwords, the JWT signing key, the three database URLs (api, tick job, migrate job) and the optional dev sign-in passphrase, generated straight into Key Vault |

## Boundaries

- **Ports**, all bound to `127.0.0.1`: api **4710**, postgres **4711**, azurite blob **4712**, queue **4713**, table **4714**. They are clear of AgentFabrikken's 4000, 4900-4901 and the 4930 block. Change them together in `compose.yaml`, `CLAUDE.md`, this file and `scripts/check.mjs`.
- **Credentials.** The Postgres password `dev-only-not-a-secret` is a local development placeholder and not a secret; it is the only credential in the repository. Azurite's published account key is written nowhere, and no connection string is either.
- **No deployment from here.** Nothing in this directory deploys; `deploy.yml` runs only when David starts it, after he creates the resource group, identity, variables and secret (`docs/DEPLOY.md`), and pushing, merging and deploying are David's. No agent runs `az login`, a what-if or any cloud call.
- **No secret literal in `main.dev.bicepparam`.** Secret parameters are `@secure()` and read from an environment variable or Key Vault; `verify.mjs` fails on a literal assigned to one, and on any GUID-shaped literal (subscription and tenant ids are repository variables). Other secrets reach a container only as a Key Vault `secretRef`: the identity and database ones by fixed name in `main.bicep` (the api's; the tick job's, `tickSecretRefs` and `tickEnv`, which the moment job shares since W15b and which carry the Expo access token since W14c; the migrate job's; and the media job's own `mediaSecretRefs` and `mediaEnv`, with the jobs URL `database-url-jobs` to claim snaps as `ct_jobs` since W14a, `wp4-media-pipeline`; created by `scripts/hosting-secrets.ps1`), later slices' through `keyVaultSecretNames`. A container env entry never carries a secret literal, and a secret-named one is always a `secretRef`; `verify.mjs` checks both and the required wiring, including the tick job's own database URL reference, the moment job on the tick's lists, and the media job's own wiring, with neither the Expo access token nor the push switch and no other database access (TICK-JOB). It also requires the storage account's `allowSharedKeyAccess: false` and `allowBlobPublicAccess: false` and both containers' `publicAccess: 'None'` (STORAGE, W14a rework round 2), which AC-4.1 and AC-4.4 rest on.
- **Dev sign-in (D8) is off** by default (`devSignin = 'off'`, `devSigninAllowHosted = 'no'`); turning it on is David's edit of four parameters (`docs/DEPLOY.md`). `verify.mjs` fails on another default or an incomplete "on".
- **Spike S-2 flag is off** (`spikeS2`, default `off`, `@allowed` off|on): `COTRAINING_SPIKE_S2` reaches the api only when it is `on`, and `verify.mjs` (`spikeS2Problems`) refuses it on in `main.dev.bicepparam` with no allowance. The S-2 runbook (`docs/spikes/S-2.md`) switches it on the running app with `az containerapp update --set-env-vars` for the measurement window and removes it; a `deploy.yml` run restores the template.
- **Push sender is off** (`pushSender`, default `off`, `@allowed` off|expo; cotraining-D12, W14c): `COTRAINING_PUSH_SENDER` and the optional `COTRAINING_EXPO_ACCESS_TOKEN` (by `secretRef` to `expoAccessTokenSecretName`) reach the tick job only when it is `expo`; `verify.mjs` (`pushSenderProblems`) refuses another template default, a value other than off or expo, and a token name while it is off. Switching it on is David's edit of `main.dev.bicepparam` and a deploy (`docs/DEPLOY.md` "Push delivery (D12)").
- **Compiled ARM JSON** goes to stdout or `.tmp/`, never beside the source.
- Local data is synthetic; `down -v` removes the Postgres volume.

## Commands

Run from the repository root:

```bash
docker compose -f infra/compose.yaml up -d --build --wait    # all six services healthy
docker compose -f infra/compose.yaml ps                      # status and health
curl -fsS http://localhost:4710/health                       # {"status":"ok"}
docker compose -f infra/compose.yaml down -v                 # stop and remove the volume
```

`node scripts/check.mjs --full` runs the same smoke test. `node scripts/check.mjs` (fast and full) also runs `node infra/verify.mjs --self-test` and `node infra/verify.mjs`, so a missing Bicep CLI or a failing Bicep build fails the check.

The hosted environment, offline only:

```bash
node infra/verify.mjs              # bicep build, build-params, secret-literal scans (parameter file, template env), secret wiring, dev sign-in default, push sender switch, spike S-2 flag, migrate job, tick job database wiring; names the CLI it used
node infra/verify.mjs --self-test  # proves the scans, the warning rule and the input guard still fire (in-memory texts only)
node infra/verify.mjs --inputs     # deploy.yml's pre-sign-in guard: reads CT_MODE (what-if, deploy, migrate), CT_IMAGE, CT_IMAGE_TAG, PG_ADMIN_PASSWORD_SET; migrate checks the mode only
```

The build steps fail on any linter warning whose rule is not in `ALLOWED_WARNINGS` in `verify.mjs`, which is empty; an entry there needs a justification in `docs/DECISIONS.md`.

`verify.mjs` uses the standalone Bicep CLI (`bicep` on PATH or `~/.azure/bin`) and falls back to `az bicep`.

## Conventions

- Every service has a healthcheck: the api fetches `/health` with Python's `urllib` (slim has no curl), the workers check their heartbeat file's age, Postgres runs `pg_isready`, Azurite `nc -z`.
- Image tags are pinned (no `latest`).
