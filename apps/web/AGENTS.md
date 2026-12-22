# Agent instructions: apps/web

## Overview

The CoTraining static web site, workspace `@cotraining/web`: a Next.js static export (`output: 'export'`, written to `out/`) hosted on a Static Web App (ARCHITECTURE 10). It serves the Danish landing page at `/`, the English one at `/en/`, the invite route `/i/{code}` as a static placeholder that W5 (`wp0-web-invite-links`) fills in, and the link-association files `/.well-known/apple-app-site-association` (with a copy at `/apple-app-site-association`) and `/.well-known/assetlinks.json`. Decisions: `docs/DECISIONS.md`, W3 (slice wp0-web-static).

| Path | Purpose |
| --- | --- |
| `app/(da)/`, `app/(en)/` | Two root layouts (one `<html lang>` each); `/`, `/i/[code]` and `/en/` |
| `components/Landing.tsx` | The landing body for one locale |
| `lib/copy.ts` | The da and en copy, one typed catalogue each |
| `lib/site.ts` | `PLACEHOLDER_INVITE_CODE` and the locale paths |
| `app/globals.css` | Design tokens transcribed from `apps/mobile/lib/tokens/source.ts`, system fonts |
| `public/staticwebapp.config.json` | Host routing: the `/i/*` rewrite and the Apple file's content type |
| `scripts/write-association.mjs` | Writes the association files into `out/` from configuration, after `next build` |
| `scripts/verify-export.mjs` | Checks `out/`: pages, association files, the rewrite, no third-party source |

## Stack

| Concern | Choice |
| --- | --- |
| Framework | Next.js 16.5.x App Router, static export only; React 19.3.0 |
| Lint and types | ESLint flat config from `eslint-config-next` (zero warnings); TypeScript 5.9.3 strict |
| Tests | `node --test` for the two scripts |
| Hosting | Azure Static Web App free tier (deployed by David only) |

## Boundaries

- Static export only: no server runtime, no API routes, no route handlers, no personal data.
- No analytics or tracking script without David's decision; no `next/font/google`, web font from a CDN or any other build-time or runtime fetch of another host. `verify-export.mjs` fails the build step on one.
- No secrets in the bundle.
- Never commit an association file, a real Apple Team id, app id or Android certificate fingerprint; tests use synthetic values only.
- Next's `rewrites`, `redirects` and `headers` do not work in an export: host behaviour goes in `public/staticwebapp.config.json`.

## Commands

Run from the repository root; `node scripts/check.mjs` runs all four as `web lint`, `web typecheck`, `web test` and `web build`, with `NEXT_TELEMETRY_DISABLED=1`.

```bash
npm run lint -w @cotraining/web        # eslint . --max-warnings 0
npm run typecheck -w @cotraining/web   # tsc --noEmit (strict)
npm test -w @cotraining/web            # node --test: write-association and verify-export
npm run build -w @cotraining/web       # next build, then write-association.mjs, then verify-export.mjs -> out/
```

## Configuration

The association files take their ids from the environment at build time. David supplies the values at deploy; they are never written into the repository or a tracking file.

| Variable | Value |
| --- | --- |
| `COTRAINING_APPLE_APP_IDS` | Comma-separated `TEAMID.bundle.id` |
| `COTRAINING_ANDROID_PACKAGE` | The Android package name (reverse DNS) |
| `COTRAINING_ANDROID_CERT_SHA256` | Comma-separated SHA-256 certificate fingerprints, 32 colon-separated upper-case hex pairs |
| `COTRAINING_WEB_STRICT` | `1` for a deploy build: an unset id fails the build (the check runs without it) |

Unset, the files are valid JSON with empty id lists and the package `invalid.cotraining.placeholder`. A malformed value always fails; the error names the variable, never the value.

## Conventions

- Copy in Danish and English, in `lib/copy.ts`; a key missing from one language fails typecheck.
- Link-association files are generated from configuration, not hand-edited per release.
- `tsconfig.json` stays in the form `next build` writes, so a build leaves the tree clean; generated files are in `apps/web/.gitignore`.
- Tokens come from the mobile token source; change them together.
