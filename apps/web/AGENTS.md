# Agent instructions: apps/web

## Overview

The CoTraining static web site. **Empty by design until W1** (`wp0-web-static`), which adds a Next.js static export with the landing page, the invite handler `/i/{code}` and the link-association files (`apple-app-site-association`, `assetlinks.json`), hosted on a Static Web App (ARCHITECTURE 10).

## Stack

| Concern | Choice |
| --- | --- |
| Framework | Next.js, static export only |
| Hosting | Azure Static Web App free tier (deployed by David only) |

## Boundaries

- Static export only: no server runtime, no API routes, no personal data.
- No analytics or tracking script without David's decision.
- No secrets in the bundle.

## Commands

None yet: the package has no code until W1, which adds its commands here and to `scripts/check.mjs`.

## Conventions

- Copy in Danish and English.
- Link-association files are generated from configuration, not hand-edited per release.
