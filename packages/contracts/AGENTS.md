# Agent instructions: packages/contracts

## Overview

The API contract (AC-X6): `openapi.json` is the OpenAPI schema dumped from the FastAPI app in `services/api`, and `src/schema.d.ts` is the TypeScript client types generated from it by `openapi-typescript`. `src/index.ts` re-exports them as `@cotraining/contracts`; the mobile app's `lib/api/` consumes it (from W1).

## Stack

| Concern | Choice |
| --- | --- |
| Schema source | FastAPI `app.openapi()`, dumped by `python -m cotraining.http.openapi` (sorted keys, LF) |
| Generator | `openapi-typescript` 7.13.0 (pinned) |
| Type check | `typescript` 5.9.3 (pinned; openapi-typescript's peer range is `^5.x`) |

## Boundaries

- `openapi.json` and `src/schema.d.ts` are generated: never edit them by hand.
- After changing a route or a response model, run the one generate command and commit both files with the change.
- No runtime code here beyond type exports.

## Commands

```bash
npm run generate -w @cotraining/contracts   # regenerate openapi.json and src/schema.d.ts (one command)
npm run check -w @cotraining/contracts      # stale-client check + tsc --noEmit; exit 1 when stale
```

`node scripts/check.mjs` runs the check; W1's CI runs it on every push, so a stale client turns CI red.

## Conventions

- The generator scripts have no dependencies of their own and spawn `uv` and `node` directly, never through a shell.
- The check folds `\r\n` to `\n` before comparing, so a CRLF checkout does not read as stale.
