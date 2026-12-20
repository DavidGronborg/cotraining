# Agent instructions: services/worker

## Overview

The image build for the backend. `Dockerfile` builds one image from the `services/api` package with four entrypoints: `api` (uvicorn serving `cotraining.http:app`) and the jobs `tick`, `moment` and `media` (`python -m cotraining.jobs.<role>`). There is no separate worker code: the jobs live in `cotraining.jobs` (ARCHITECTURE 10: "job entrypoints and Dockerfile stage (shares the api package)").

## Stack

| Concern | Choice |
| --- | --- |
| Base | `python:3.12-slim-bookworm`, pinned by digest |
| Installer | `uv` (copied from `ghcr.io/astral-sh/uv:0.13.3`, pinned by digest), `uv sync --frozen --no-dev` |
| User | non-root `app`, uid 10001 |
| Entrypoint | `python -m cotraining.entrypoints <role>`; default role `api`; unknown role exits 2 |

## Boundaries

- One image for all four roles; never a second Dockerfile per job.
- Base images are pinned by digest; a digest bump is its own reviewed change.
- No ffmpeg (video is dropped, D4). Pillow arrives with WP4 media processing, not before.
- The image holds no secret and no configuration file; settings are code defaults in W0.
- Building is local. Pushing the image to a registry and deploying are David's (W1 CI builds, David deploys).

## Commands

Run from the repository root (the build context is the root; `.dockerignore` trims it):

```bash
docker build -f services/worker/Dockerfile -t cotraining:dev .
docker run --rm -p 127.0.0.1:4710:8000 cotraining:dev api
docker run --rm cotraining:dev tick
```

## Conventions

- Dependencies are installed before the source is copied, so a source change rebuilds only the last layers.
- Read a new digest with `docker buildx imagetools inspect <image>:<tag>` and record the date in the Dockerfile header.
