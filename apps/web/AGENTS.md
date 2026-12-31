# Agent instructions: apps/web

## Overview

The CoTraining static web site, workspace `@cotraining/web`: a Next.js static export (`output: 'export'`, written to `out/`) hosted on a Static Web App (ARCHITECTURE 10). It serves the Danish landing page at `/`, the English one at `/en/`, the invite page at `/i/{code}` (Danish) and `/en/i/{code}` (English), and the link-association files `/.well-known/apple-app-site-association` (with a copy at `/apple-app-site-association`) and `/.well-known/assetlinks.json`. The invite page reads the code from the URL in the browser, calls the API's public preview `GET /v1/invites/{code}` and shows only the three fields it returns, with an open-in-app link (`cotraining://i/{code}` and the page's own universal link) and a get-the-app fallback. Since W14d (slice wp1-signin-live) the Apple file also claims `/auth/magic-link` for the app (round 1 narrowed it from `/auth/*`), so a mailed magic link `https://<host>/auth/magic-link?token=…` opens the app, and `/auth/magic-link/` (Danish) and `/en/auth/magic-link/` (English) are a static fallback page for a browser: a server component with no script that never reads, shows or forwards the token. Decisions: `docs/DECISIONS.md`, W3 (slice wp0-web-static), W5 (slice wp0-web-invite-links) and W14d (slice wp1-signin-live).

| Path | Purpose |
| --- | --- |
| `app/(da)/`, `app/(en)/` | Two root layouts (one `<html lang>` each); `/` and `/i/[code]`, `/en/` and `/en/i/[code]` |
| `components/Landing.tsx` | The landing body for one locale |
| `components/InvitePage.tsx` | The invite body for one locale (client component): states loading, ready, invalid, busy, unreachable |
| `components/MagicLinkPage.tsx` | The magic-link fallback body for one locale (W14d): a server component, no script; `verifySource` refuses `'use client'`, `location` or `searchParams` in it and its two pages |
| `lib/invite.mjs` | The invite logic in plain JS with JSDoc, shared by the component and `node --test`: code parsing, the preview's fields (`normalizePreview`, `previewFields`), status mapping, the preview URL, deep links, configuration |
| `lib/copy.ts` | The da and en copy, one typed catalogue each |
| `lib/site.ts` | `PLACEHOLDER_INVITE_CODE` (the one pre-rendered invite shell per locale) and the locale paths |
| `app/globals.css` | Design tokens transcribed from `apps/mobile/lib/tokens/source.ts`, system fonts |
| `public/staticwebapp.config.json` | Host routing: the `/i/*` and `/en/i/*` rewrites with `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, the same two headers on `/auth/*` and `/en/auth/*` (W14d, no rewrite: the pages are real files), and the Apple file's content type |
| `scripts/write-association.mjs` | Writes the association files into `out/` from configuration, after `next build` |
| `scripts/verify-export.mjs` | Checks `out/`: pages, the invite shells' and the magic-link pages' referrer meta, the magic-link pages' HTML reading no query string, association files and their `/i/*` and `/auth/magic-link` paths, the rewrites and the `/auth/*` headers, no third-party source; and the source: no cookie, storage, beacon or raw HTML, and a magic-link page that stays a server component |

## Stack

| Concern | Choice |
| --- | --- |
| Framework | Next.js 16.5.x App Router, static export only; React 19.3.0 |
| Lint and types | ESLint flat config from `eslint-config-next` (zero warnings); TypeScript 5.9.3 strict |
| Tests | `node --test` for the two scripts and the invite logic (`scripts/verify-export.test.mjs`, which also checks the preview fields against `packages/contracts/openapi.json`), and the da/en parity of `lib/copy.ts` (`lib/copy.test.mjs`, AC-8.6) |
| Hosting | Azure Static Web App free tier (deployed by David only) |

## Boundaries

- Static export only: no server runtime, no API routes, no route handlers, no personal data.
- The invite page renders only what the public preview returns (`inviter_display_name`, `reliability`, `terms.length_weeks`, `terms.forfeit_text`), through `previewFields`, as text nodes. A new field there is a contract change first, and the test fails until `lib/invite.mjs` matches the contract.
- No cookies and no browser storage; the preview request sends no credentials and no referrer.
- The magic-link page never reads the URL: the token in its query string is a credential, and only the app may use it (W14d).
- No analytics or tracking script without David's decision; no `next/font/google`, web font from a CDN or any other build-time or runtime fetch of another host. `verify-export.mjs` fails the build step on one.
- No secrets in the bundle.
- Never commit an association file, a real Apple Team id, app id or Android certificate fingerprint; tests use synthetic values only.
- Next's `rewrites`, `redirects` and `headers` do not work in an export: host behaviour goes in `public/staticwebapp.config.json`.

## Commands

Run from the repository root; `node scripts/check.mjs` runs all four as `web lint`, `web typecheck`, `web test` and `web build`, with `NEXT_TELEMETRY_DISABLED=1`.

```bash
npm run lint -w @cotraining/web        # eslint . --max-warnings 0
npm run typecheck -w @cotraining/web   # tsc --noEmit (strict)
npm test -w @cotraining/web            # node --test: write-association, verify-export, the invite logic and lib/copy.test.mjs
npm run build -w @cotraining/web       # next build, then write-association.mjs, then verify-export.mjs -> out/
```

## Configuration

The association files and the invite page take their values from the environment at build time (the page's two are inlined into the bundle through `next.config.mjs` `env`). David supplies the values at deploy; they are never written into the repository or a tracking file.

| Variable | Value |
| --- | --- |
| `COTRAINING_APPLE_APP_IDS` | Comma-separated `TEAMID.bundle.id` |
| `COTRAINING_ANDROID_PACKAGE` | The Android package name (reverse DNS) |
| `COTRAINING_ANDROID_CERT_SHA256` | Comma-separated SHA-256 certificate fingerprints, 32 colon-separated upper-case hex pairs |
| `COTRAINING_API_BASE_URL` | The API's base URL for the invite preview: `https`, or `http` on `localhost`/`127.0.0.1` only; no credentials, query or fragment. Unset, the page shows the unreachable state |
| `COTRAINING_GET_APP_URL` | Optional `https` get-the-app link; unset, the page shows the closed-beta text without a link |
| `COTRAINING_WEB_STRICT` | `1` for a deploy build: an unset id or an unset `COTRAINING_API_BASE_URL` fails the build (the check runs without it) |

Unset, the files are valid JSON with empty id lists and the package `invalid.cotraining.placeholder`. A malformed value always fails; the error names the variable, never the value.

## Conventions

- Copy in Danish and English, in `lib/copy.ts`; a key missing from one language fails typecheck.
- No domain, app id or store address in source: the universal link is the page's own origin, everything else is configuration (O1 is open).
- Link-association files are generated from configuration, not hand-edited per release.
- `tsconfig.json` stays in the form `next build` writes, so a build leaves the tree clean; generated files are in `apps/web/.gitignore`.
- Tokens come from the mobile token source; change them together.
