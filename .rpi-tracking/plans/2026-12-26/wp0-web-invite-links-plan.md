<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: plan:wp0-web-invite-links -->
# Implementation Plan: wp0-web-invite-links (the /i/{code} invite page)

**Research:** `.rpi-tracking/research/2026-12-26/wp0-web-invite-links-research.md`
**Date:** 2026-12-26
**Task kind:** new - STAGE-INPUT `taskKind`; the W3 placeholder shows a static notice only (research §Start Gates)
Recurrence verdict: DOWN - the class "a public page or association file drifts from its contract unnoticed" goes down because a contract-derived field test and an association-path export check now fail the build on drift

Ran unattended (wf-wave, autonomy pause; the plan gate is the next workflow entry). No Agent tool in this run: the plan was written in my own context. All paths are relative to the worktree `C:/dev/af-wt/wp0-web-invite-links` (repository cotraining, branch run/wp0-web-invite-links, base 2a8fe8e). Research's start gates record no blocker: already shipped NO, task kind new, premise N/A (checked and holds).

One correction to research, checked in place: `apps/web/scripts/write-association.test.mjs:16` already asserts `components` equals `[{ '/': '/i/*' }]` for the generator. The gap research names still holds for the export: `verify-export.mjs:84-89` checks only `appIDs`, so a hand-edited or regressed association file in `out/` without `/i/*` passes today. The negative control targets `verifyExport`.

## Overview

Fill the static `/i/{code}` shell (Danish at `/i/{code}`, English at `/en/i/{code}`) with a client page that reads the code from `location.pathname`, calls the public preview `GET /v1/invites/{code}` on the configured API base URL, shows only the three fields it returns, offers open-in-app and get-the-app links, and handles the invalid, busy and unreachable states. The export check grows to prove the association path, the new page and the absence of cookies, storage and third-party requests.

## Objectives

### User Requirements

- "fill in the static /i/{code} page left as a placeholder in W3: it reads the code from the URL, calls the public invite preview on the API base URL from configuration, and shows the preview (what the API's public preview returns, nothing more)" — Source: STAGE-INPUT task
- "with an open-in-app link (the universal link and the cotraining:// scheme) and a get-the-app fallback; invalid, expired and unreachable states; da and en" — Source: STAGE-INPUT task
- "The association files already come from configuration (scripts/write-association.mjs): make sure they cover the /i/* path for the app id from configuration, with synthetic values in tests only" — Source: STAGE-INPUT task
- "O1 (bundle id, domain) is still open: everything stays configuration, nothing hard-coded" — Source: STAGE-INPUT task; `SPEC.md:273, 414`
- "No third-party script, no analytics, no cookies; extend scripts/verify-export.mjs for the new page" — Source: STAGE-INPUT task
- "File ownership: apps/web only and a new `W5 decisions (slice wp0-web-invite-links, 2026-12-26)` section in docs/DECISIONS.md. Do not edit services/, apps/mobile or infra/" — Source: STAGE-INPUT task
- "synthetic only; never commit an association file, a real Apple Team id, app id or Android fingerprint; no secrets; no cloud; no git remote" — Source: STAGE-INPUT task (D6 bounds)
- "`node scripts/check.mjs` exits 0 with this slice's files staged; negative controls: an association file without the /i/* path fails the export check; a page that renders a field the public preview does not return fails its test" — Source: STAGE-INPUT task
- The preview shows only the inviter's name, reliability and the terms — Source: AC-2.2 `SPEC.md:136`; THREAT-MODEL T10 `THREAT-MODEL.md:58`

### Derived Objectives

- Pure, `node --test`-testable invite logic in a plain `.mjs` module with JSDoc, imported by the TSX component — Derived from: research §Selected Approach, §Alternative C (no TS loader in the web tests)
- New tests go into the two existing web test files only — Derived from: research §Alternative E (`scripts/check.mjs:106-110` names the files and is outside ownership)
- The English invite page is a second pre-rendered route with `<html lang="en">` — Derived from: research §Alternative A, DECISIONS W3 decision 1
- No referrer leaves the invite page (the code is in the URL) and the page is not cached — Derived from: research §Selected Approach (`staticwebapp.config.json`, `metadata.referrer`); THREAT-MODEL T10
- The export check accepts the configured first-party API origin in a bundled `fetch` literal, so a deploy build with the API URL set does not fail the existing third-party fetch pattern — Derived from: `verify-export.mjs:38` (the pattern matches `fetch("https://...` and Next inlines `env` values as string literals)

## Root Cause and Fix

N/A - new work, not a bug: the page, its states and the new export checks do not exist yet.

## Context

### Files this plan touches

- `apps/web/lib/invite.mjs` — add: pure invite logic (parse code, normalise preview, state mapping, deep links, preview URL, configuration validation, contract field list)
- `apps/web/components/InvitePage.tsx` — add: `'use client'` invite body for one locale
- `apps/web/app/(da)/i/[code]/page.tsx` — modify: render `<InvitePage locale="da" />`, page metadata `referrer: 'no-referrer'`
- `apps/web/app/(en)/en/i/[code]/page.tsx` — add: the English twin, same `generateStaticParams`/`dynamicParams`
- `apps/web/lib/copy.ts` — modify: replace `inviteHeading`/`inviteBody` with the invite page keys in both catalogues
- `apps/web/next.config.mjs` — modify: validate configuration and pass `COTRAINING_API_BASE_URL` and `COTRAINING_GET_APP_URL` through `env`
- `apps/web/public/staticwebapp.config.json` — modify: `/en/i/*` rewrite, `Referrer-Policy` and `Cache-Control` on the invite routes
- `apps/web/scripts/verify-export.mjs` — modify: English invite page, association `/i/*` component, `/en/i/*` rewrite, referrer meta, allowed first-party fetch origin, `verifySource` scan
- `apps/web/scripts/verify-export.test.mjs` — modify: tests for every new check, both negative controls, the invite logic and the contract field control
- `apps/web/app/globals.css` — modify (only if needed): state styles from the existing custom properties, no new raw values
- `apps/web/AGENTS.md` — modify: overview, path table, configuration table, conventions
- `docs/DECISIONS.md` — modify: new section `W5 decisions (slice wp0-web-invite-links, 2026-12-26)` before `## David's decisions`
- `apps/web/scripts/write-association.mjs` — read-only reference: `INVITE_COMPONENT` (`:24`) and the Apple shape (`:70`); no behaviour change
- `apps/web/scripts/write-association.test.mjs` — read-only reference: synthetic ids (`:9-12`), components assertion (`:16`)
- `apps/web/lib/site.ts` — read-only reference: `PLACEHOLDER_INVITE_CODE`, `LOCALE_PATH`
- `apps/web/app/(da)/layout.tsx`, `apps/web/app/(en)/layout.tsx` — read-only reference: one `<html lang>` per root layout
- `apps/web/components/Landing.tsx` — read-only reference: component shape and the language switch
- `packages/contracts/openapi.json` — read-only reference: `InvitePreviewResponse` (`:204-232`), `ProposedTermsResponse`, `/v1/invites/{code}` responses (`:1206-1259`)
- `scripts/check.mjs` — read-only reference: `web test` lists the two test files (`:106-110`), `webBuild` (`:80-86`)

### Standards to follow

- `CLAUDE.md` (repo) Rules — no secrets, synthetic data only, D6 bounds, AC-X12 stop list; LF-fold source text before a text test
- `AGENTS.md` (repo root) — the AI-RISK prohibitions and the stop list
- `apps/web/AGENTS.md` — static export only, no third-party fetch, no analytics, no committed association file, copy in both languages, configuration at build time, errors name the variable never the value
- `docs/DECISIONS.md` W3 (wp0-web-static) decisions 1, 2, 3, 6, 8 — the routes, the shell, the association files, deploy checks, the no-third-party check; W4 (wp2-pact-api) decision 4 — one 404 for every unusable code, three fields
- Pattern: `verify-export.mjs` pure `verifyExport(outDir)` returning problems, tested on a synthetic temp tree (`verify-export.test.mjs:21-40`)

### External dependencies

- Next.js 16.5.3 static export, React 19.3.0 — pinned in `apps/web/package.json`; no new dependency
- Apple `apple-app-site-association` and Google Digital Asset Links shapes — unverified against vendor docs (research §External): `https://developer.apple.com/documentation/bundleresources/applinks`, `https://developers.google.com/digital-asset-links/v1/getting-started`; confirmed at first deploy, not in this slice
- The CoTraining API public preview `GET /v1/invites/{code}` — contract in `packages/contracts/openapi.json`; never called from a test

## Adjacent Code

- `apps/web/scripts/write-association.mjs:46-82` — writes the Apple file with `components: [{'/': '/i/*'}]`; already correct, so it does not change. The export check reads `INVITE_COMPONENT` from it so the two cannot drift.
- `apps/web/lib/site.ts:3-6` — `PLACEHOLDER_INVITE_CODE` is read from source by `verify-export.mjs:23-27`; unchanged, and now used by both invite routes.
- `apps/web/components/Landing.tsx:11-14` — uses `<Link>` for the language switch; the invite page uses a plain `<a>` instead so Next does not prefetch an RSC payload for a code URL. Landing does not change.
- `apps/web/app/(da)/layout.tsx` and `(en)/layout.tsx` — root layouts stay as they are; the referrer meta goes in the invite pages' own `metadata`, so the landing pages do not change.
- `scripts/check.mjs:80-86, 106-110` — runs the build, association writer and export check, and the two test files; outside ownership and needs no change because new tests go in the existing files and the new `verifySource` runs inside `verify-export.mjs`'s main.
- `services/api/cotraining/http/invites.py:44-80` — the preview the page consumes; read only, outside ownership. No CORS is configured there (research §Evidence CORS): Open Decision 1.

## Simplest Version Considered

The smallest version swaps the placeholder text for a component that fetches the preview and prints it in Danish, and adds one `components` assertion to `verifyExport`. It misses English (a second route), the states the API can answer, the open-in-app and get-the-app links, configuration validation and the field control the task names. This plan adds those because each is a stated requirement, plus three things the requirements need in order to hold: a pure `.mjs` module, so the field control and the parsing are executable under `node --test`; an allowed first-party origin in the existing fetch scan, so the deploy build does not fail on its own API URL; and a source scan for cookies and storage, because "no cookies" cannot be proven on the static HTML alone. A CSP generator, a Smart App Banner and a runtime config file were considered and left out (Out of Scope).

## Implementation Checklist

### [ ] Phase 1: Invite logic and configuration

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `apps/web/lib/invite.mjs` (plain JS, JSDoc types, no imports) exporting:
  - `INVITE_CODE = /^[A-Za-z0-9_-]{1,200}$/` and `parseInviteCode(pathname)`: accepts `/i/{code}` and `/en/i/{code}` with or without a trailing slash, returns `{ code, locale }` or `undefined` (also for `placeholder` itself, the pre-rendered shell's own path, so a direct load of the shell shows "invalid" rather than querying the API with it);
  - `PREVIEW_FIELDS = ['inviter_display_name', 'reliability', 'terms']` and `TERMS_FIELDS = ['length_weeks', 'forfeit_text']`;
  - `normalizePreview(json)`: returns a new object with exactly those keys, `inviter_display_name` string or null, `reliability` integer, `terms.length_weeks` integer, `terms.forfeit_text` string or null; any type mismatch returns `undefined`; unknown keys are dropped;
  - `previewFields(preview)`: the ordered list of `{ key, value }` the page renders (`inviter_display_name`, `reliability`, `terms.length_weeks`, `terms.forfeit_text` when not null), built only from `PREVIEW_FIELDS`/`TERMS_FIELDS`;
  - `previewState(status)`: 200 `ready`, 404 and 422 `invalid`, 429 `busy`, anything else (5xx, network, missing config, shape mismatch) `unreachable`;
  - `previewUrl(apiBaseUrl, code)`: `new URL('v1/invites/' + encodeURIComponent(code), base-with-trailing-slash)`; `undefined` when the base is empty;
  - `deepLinks(code, origin)`: `{ app: 'cotraining://i/' + encodeURIComponent(code), universal: origin + '/i/' + encodeURIComponent(code) }`, the origin taken from the caller (`location.origin`), no domain in source;
  - `readWebConfig(env, { strict })`: returns `{ apiBaseUrl, getAppUrl }`; `COTRAINING_API_BASE_URL` must be `https:` (or `http:` on `localhost`/`127.0.0.1` only), with no username, password, query or hash; `COTRAINING_GET_APP_URL` must be `https:` with no credentials; unset gives `''`; strict (`COTRAINING_WEB_STRICT=1`) refuses an unset API base URL; errors name the variable and never the value (as `write-association.mjs:52-66`).
  - Why: research §Selected Approach "Implementation impact" and §Alternative C; user requirements "reads the code from the URL", "API base URL from configuration", "nothing hard-coded"; Open Decisions 2, 3, 5
  - Success: the module imports under plain `node` and under the TS component; no domain, app id or store URL literal in it
  - Validation: `npm test -w @cotraining/web` (tests from Step 3.3)
- [ ] Step 1.2: In `apps/web/next.config.mjs`, import `readWebConfig` from `./lib/invite.mjs`, call it with `process.env` and `strict: process.env.COTRAINING_WEB_STRICT === '1'`, and set `env: { COTRAINING_API_BASE_URL: apiBaseUrl, COTRAINING_GET_APP_URL: getAppUrl }`. Keep the existing options and comment; add a line that the two values are inlined at build time.
  - Why: research §Selected Approach (`next.config.mjs` `env`), §Alternative D rejected; `apps/web/AGENTS.md` Configuration
  - Success: `next build` with neither variable set succeeds; with `COTRAINING_API_BASE_URL=not-a-url` it fails with a message naming the variable and not the value
  - Validation: `npm run build -w @cotraining/web` (Phase 5), and the `readWebConfig` tests in Step 3.3

### [ ] Phase 2: The page, the routes, the copy and host routing

<!-- parallelizable: false -->

- [ ] Step 2.1: In `apps/web/lib/copy.ts`, replace `inviteHeading` and `inviteBody` in the `Copy` type and both catalogues with: `inviteHeading`, `inviteLoading`, `inviteFrom` (lead-in for the inviter's name), `inviteNoName` (shown when `inviter_display_name` is null), `inviteReliability` (label, value rendered as a number), `inviteLengthWeeks` (label), `inviteForfeit` (label), `inviteOpenApp`, `inviteGetApp`, `inviteGetAppNoLink` (beta text when no get-the-app URL is configured), `inviteInvalid` (one state for unknown, expired, used, own or malformed codes), `inviteBusy` (429, try again shortly), `inviteUnreachable`, `inviteSwitchLabel`. Danish and English copy, no personal data, no store name. Update the file comment.
  - Why: user requirement "invalid, expired and unreachable states; da and en"; research §Selected Approach (`lib/copy.ts`); A2 (one invalid state); Open Decision 5 (separate busy)
  - Success: `tsc --noEmit` passes; a key missing from one catalogue fails it
  - Validation: `npm run typecheck -w @cotraining/web`
- [ ] Step 2.2: Add `apps/web/components/InvitePage.tsx` (`'use client'`, props `{ locale: Locale }`): state `loading | ready | invalid | busy | unreachable`; in `useEffect` read `parseInviteCode(window.location.pathname)` (never `useParams`, which returns `placeholder`); with no code set `invalid`; with no `process.env.COTRAINING_API_BASE_URL` set `unreachable`; otherwise `fetch(previewUrl(...), { method: 'GET', credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer', signal })` with an `AbortController` timeout of 10 s, map the status with `previewState`, parse 200 with `normalizePreview` (undefined -> `unreachable`), abort on unmount. Render `<main>` with `<h1>` and, when ready, only the entries of `previewFields(preview)` as React text nodes (never `dangerouslySetInnerHTML`; `forfeit_text` is user text). Below the state: the open-in-app `<a href={links.app}>` and the universal link shown as the page's own address, both from `deepLinks(code, window.location.origin)` and shown only when a code parsed; the get-the-app `<a rel="noreferrer">` to `process.env.COTRAINING_GET_APP_URL` when set, otherwise `inviteGetAppNoLink` as text; a plain `<a>` language switch to the other locale's path for the same code (`/en/i/{code}/` or `/i/{code}/`), set after mount. The component reads preview fields only through `previewFields`, never `preview.<name>` directly.
  - Why: user requirements (preview, open-in-app, get-the-app, states); research §Selected Approach (`components/InvitePage.tsx`); Open Decisions 1, 2, 3; THREAT-MODEL T10
  - Success: lint and typecheck pass; the component contains no `preview.` or `terms.` member access outside `previewFields` (Step 3.3's scan); no cookie, storage or beacon API
  - Validation: `npm run lint -w @cotraining/web`, `npm run typecheck -w @cotraining/web`
- [ ] Step 2.3: Replace the body of `apps/web/app/(da)/i/[code]/page.tsx` with `<InvitePage locale="da" />`; keep `dynamicParams = false` and `generateStaticParams` returning `PLACEHOLDER_INVITE_CODE`; add `export const metadata: Metadata = { referrer: 'no-referrer', robots: { index: false, follow: false } }`; update the comment (W5 fills it in, the code is read in the browser).
  - Why: research §Selected Approach (two static routes, referrer meta); DECISIONS W3 decision 2
  - Success: `out/i/placeholder/index.html` exists with `lang="da"` and `<meta name="referrer" content="no-referrer"`
  - Validation: `npm run build -w @cotraining/web` (verify-export, Phase 5)
- [ ] Step 2.4: Add `apps/web/app/(en)/en/i/[code]/page.tsx`, the English twin of Step 2.3 with `locale="en"`, under the English root layout.
  - Why: user requirement "da and en"; research §Alternative A rejected, Open Decision 4
  - Success: `out/en/i/placeholder/index.html` exists with `lang="en"` and the referrer meta
  - Validation: `npm run build -w @cotraining/web`
- [ ] Step 2.5: In `apps/web/public/staticwebapp.config.json`, add the route `/en/i/*` rewriting to `/en/i/placeholder/index.html`, ordered before `/i/*`; add `headers` `{ "Referrer-Policy": "no-referrer", "Cache-Control": "no-store" }` to both invite routes. Leave the association routes as they are.
  - Why: research §Selected Approach (`public/staticwebapp.config.json`); DECISIONS W3 decision 6 (host behaviour verified at deploy)
  - Success: valid JSON; the export check in Step 3.1 finds both rewrites
  - Validation: `npm run build -w @cotraining/web`
- [ ] Step 2.6: Only if the states need layout, add classes to `apps/web/app/globals.css` using the existing custom properties; no new raw colour, size or font value.
  - Why: `apps/web/AGENTS.md` Conventions (tokens come from the mobile token source)
  - Success: no new hex or rgb literal in `globals.css` beyond the transcribed tokens
  - Validation: `git -C C:/dev/af-wt/wp0-web-invite-links diff apps/web/app/globals.css` (manual read)

### [ ] Phase 3: The export check and its tests

<!-- parallelizable: false -->

- [ ] Step 3.1: Extend `verifyExport(outDir, { inviteCode, apiOrigin })` in `apps/web/scripts/verify-export.mjs`:
  - (a) add `['en/i/<code>/index.html', 'en']` to the page list;
  - (b) in `appleShape`, every `applinks.details[*]` must have `components` containing an entry whose `'/'` equals `INVITE_COMPONENT` (imported from `./write-association.mjs`); problem text `<label> lacks the /i/* component in applinks.details[N].components`;
  - (c) the `/en/i/*` route must rewrite to `/en/i/<code>/index.html`;
  - (d) both invite pages must contain `<meta name="referrer" content="no-referrer"`;
  - (e) both invite pages must not contain `<form` or `<iframe`;
  - (f) the `fetch` pattern exempts a match whose origin equals `apiOrigin` (default: the origin of `process.env.COTRAINING_API_BASE_URL` when set, else none), so the configured first-party API passes and any other host still fails.
  Update the header comment to list the new checks.
  - Why: user requirements "extend scripts/verify-export.mjs for the new page", "make sure they cover the /i/* path", "no third-party script"; research §verify-export additions (a)-(d), (f); Derived Objective (first-party fetch)
  - Success: the real build passes; each negative in Step 3.3 names its cause
  - Validation: `npm test -w @cotraining/web`
- [ ] Step 3.2: Add `verifySource(webRoot)` to `apps/web/scripts/verify-export.mjs`: walks `app/`, `components/`, `lib/` (`.ts`, `.tsx`, `.mjs`, `.js`), LF-folds each file, and reports any `document.cookie`, `localStorage`, `sessionStorage`, `sendBeacon`, `dangerouslySetInnerHTML`, `next/script` or `next/font/google`. The CLI main runs it on the package root after `verifyExport` and reports both lists.
  - Why: user requirement "no third-party script, no analytics, no cookies"; research §verify-export additions (e) (a source scan, not a bundle scan)
  - Success: the real source tree passes; a synthetic file with `localStorage.setItem` fails naming the file and the API
  - Validation: `npm test -w @cotraining/web`
- [ ] Step 3.3: In `apps/web/scripts/verify-export.test.mjs` (the only file `check.mjs` runs besides write-association's tests):
  - extend `beforeEach` with `en/i/placeholder/index.html` (lang en) and the referrer meta in both invite pages, and the `/en/i/*` route in the synthetic `staticwebapp.config.json`, so the good tree still passes;
  - **negative control 1:** rewrite `.well-known/apple-app-site-association` (and, separately, the root copy) with `components: []` and with `components: [{ '/': '/other/*' }]`; each fails with the `lacks the /i/* component` problem;
  - a missing English invite page, a missing `/en/i/*` rewrite and a missing referrer meta each fail with a named problem;
  - a `<form>` in an invite page fails;
  - a bundle with `fetch("https://api.synthetic.example.invalid/v1/invites/")` passes with `apiOrigin: 'https://api.synthetic.example.invalid'` and fails without it, and `fetch("https://collect.example.invalid/e")` still fails with it;
  - `verifySource` on the real package root returns `[]`; on a temp tree with a file using `localStorage` or `document.cookie` it names the file;
  - invite logic: `parseInviteCode` (da, en, trailing slash, `placeholder` rejected, a 201-char code, `../`, `%2F`, an empty code), `previewState` (200, 404, 422, 429, 500, 503, 0), `previewUrl` (encodes the code, keeps a base path, empty base gives undefined), `deepLinks` (scheme and universal link from a synthetic origin `https://web.synthetic.example.invalid`), `readWebConfig` (unset, https ok, `http://localhost:4710` ok, `http://example.invalid` refused, credentials refused, strict unset refused, the error names the variable and not the value);
  - **negative control 2:** read `InvitePreviewResponse` and `ProposedTermsResponse` property names from `packages/contracts/openapi.json` (`../../../packages/contracts/openapi.json` from the test); assert `PREVIEW_FIELDS`/`TERMS_FIELDS` equal them; assert `normalizePreview({ ...valid, inviter_email: 'user-synthetic-a@example.invalid' })` has only contract keys and `previewFields` returns only contract keys; assert a scan of `components/InvitePage.tsx` (LF-folded) finds no `preview.`/`terms.` member access and no `previewFields` bypass, using an exported `previewFieldAccess(sourceText)` helper in `verify-export.mjs` that returns every `preview.<name>`/`terms.<name>`/`['<name>']` access not in the contract; then run the same helper on a copy of the component text with `{preview.inviter_email}` inserted and assert it reports `inviter_email`.
  - Why: user requirement (both negative controls, synthetic values only); research §Negative control 2, §Alternative E; CLAUDE.md LF-fold rule
  - Success: all tests pass; each negative control fails for its stated reason (the problem text or the reported field name is asserted, not just a non-empty list)
  - Validation: `npm test -w @cotraining/web`

### [ ] Phase 4: Documentation

<!-- parallelizable: true -->

- [ ] Step 4.1: Update `apps/web/AGENTS.md`: overview (the invite page is live, `/en/i/{code}`), the path table (`components/InvitePage.tsx`, `lib/invite.mjs`, `app/(en)/en/i/[code]`), the configuration table (`COTRAINING_API_BASE_URL`, `COTRAINING_GET_APP_URL`, and that `COTRAINING_WEB_STRICT` now also requires the API base URL), the Boundaries (no cookies, no storage, the page renders only the preview's fields), Tests row (`node --test` for the scripts and the invite logic).
  - Why: user requirement (docs ship with the code; CLAUDE.md "Every package directory has its own AGENTS.md")
  - Success: every new file and variable is named
  - Validation: (manual verification)
- [ ] Step 4.2: Add `## W5 decisions (slice wp0-web-invite-links, 2026-12-26)` to `docs/DECISIONS.md`, after the last W4 section and before `## David's decisions`, recording: taken unattended on the plan's recommendation; the two routes and why; the `.mjs` logic module; configuration and its validation; the open-in-app scheme `cotraining://i/{code}` and the universal link, and that the mobile route does not exist yet; get-the-app optional; one invalid state, a separate busy state; referrer and cache headers; the first-party fetch exemption; the source scan; Open Decision 1 (CORS) as David's with the recommendation; verify at first deploy (SWA rewrites and headers, the association shapes against vendor docs).
  - Why: user requirement (the W5 decisions section); research §Open Decisions 1-6, §Potential Next Research
  - Success: the section exists with that exact heading; nothing else in the file changes
  - Validation: `git -C C:/dev/af-wt/wp0-web-invite-links diff --stat docs/DECISIONS.md` (one hunk)

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Install and run project-wide validation from the worktree root, with this slice's files staged (`git -C C:/dev/af-wt/wp0-web-invite-links add apps/web docs/DECISIONS.md`; staging only, never a commit):
  - Commands: `uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`
- [ ] Step 5.2: Run the deploy-shaped build once with synthetic configuration, to prove the first-party fetch exemption and strict validation: `COTRAINING_WEB_STRICT=1 COTRAINING_API_BASE_URL=https://api.synthetic.example.invalid COTRAINING_APPLE_APP_IDS=SYNTHAAAAA.dk.example.synthetic COTRAINING_ANDROID_PACKAGE=dk.example.synthetic COTRAINING_ANDROID_CERT_SHA256=<32 AA pairs> NEXT_TELEMETRY_DISABLED=1 npm run build -w @cotraining/web`; then `grep -r "i/\*" apps/web/out/.well-known/apple-app-site-association`; then rebuild without the variables (or delete `apps/web/out/`) so no generated association file with synthetic ids is left for staging. The build makes no network call; `.invalid` never resolves.
- [ ] Step 5.3: Confirm nothing outside ownership changed and no association file is tracked: `git -C C:/dev/af-wt/wp0-web-invite-links status --short` lists only `apps/web/**`, `docs/DECISIONS.md` and `.rpi-tracking/**`; `git -C C:/dev/af-wt/wp0-web-invite-links ls-files apps/web/out` is empty.
- [ ] Step 5.4: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 5.5: For anything beyond minor (for example `tsc` refusing the `.mjs` import, or `check.mjs` red on a step this slice does not touch): stop, document it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (verification)
- Web tests pass, including both negative controls — Command: `npm test -w @cotraining/web` — Traces to: user requirement (negative controls)
- Lint and types are clean — Command: `npm run lint -w @cotraining/web` and `npm run typecheck -w @cotraining/web` — Traces to: `apps/web/AGENTS.md` Commands
- The export has both invite pages, both rewrites, the referrer meta and the `/i/*` component — Command: `npm run build -w @cotraining/web` (ends with `verify-export: ok`) — Traces to: user requirement (extend verify-export)
- A deploy-shaped synthetic build passes — Command: Step 5.2 — Traces to: Derived Objective (first-party fetch)
- No path outside ownership and no association file is tracked — Command: Step 5.3 — Traces to: user requirement (file ownership, D6 bounds)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The page shows each state correctly in a browser — How to verify: `npx serve apps/web/out` (or any static server) is not the SWA and has no rewrite, so open `/i/placeholder/` (invalid state); against a local API (`docker compose -f infra/compose.yaml up`) open a page whose path holds a real synthetic code via a local rewrite; the CORS gap (Open Decision 1) means the cross-origin fetch shows unreachable until the API allows the origin — Traces to: user requirement (states)
- The Apple and Google association shapes match the vendors' documentation, and the SWA honours the rewrites and headers — How to verify: at David's first deploy, per DECISIONS W3 decision 6 and the new W5 section — Traces to: research §External (unverified)
- Danish and English copy reads naturally — How to verify: David reads both catalogues in `lib/copy.ts` — Traces to: user requirement (da and en)

## Testing

Characterisation first: before changing `verify-export.mjs`, run `npm test -w @cotraining/web` on the untouched tree and record the pass count in the changes log; the existing tests (good tree passes, each existing negative named) must still pass after the change, with `beforeEach` extended only by the new pages and route. The existing landing pages and association writer are behaviour to preserve: `write-association.test.mjs` is not edited and must stay green.

Suites: the two `node --test` files that `scripts/check.mjs` runs (`write-association.test.mjs` unchanged, `verify-export.test.mjs` extended), then `web lint`, `web typecheck` and `web build` (which runs `verify-export.mjs` on the real `out/`, now including `verifySource`). No test calls the API or any network host; synthetic values only (`SYNTHAAAAA.dk.example.synthetic`, `*.synthetic.example.invalid`, `user-synthetic-a`).

Negative controls: (1) an Apple association file without the `/i/*` component, at either path, fails `verifyExport` with the named problem; (2) a component text that reads `preview.inviter_email` is reported by `previewFieldAccess`, and `normalizePreview`/`previewFields` drop a non-contract key. Each control asserts the reason, so a check that fails for another cause does not pass the test. Implement also proves each control bites on the real files once: temporarily remove `components` from `write-association.mjs`'s Apple shape and see `npm run build -w @cotraining/web` fail, then restore with `git -C C:/dev/af-wt/wp0-web-invite-links checkout -- apps/web/scripts/write-association.mjs`, and records both outputs in the changes log.

Why it was not caught: N/A - new work, nothing to catch before it existed

## Falsifiable Verification

- An association file without the `/i/*` path fails the export check. Fails when: `verifyExport` on a synthetic tree whose Apple file has `components: []` returns no problem containing `lacks the /i/* component`, or `npm run build -w @cotraining/web` passes with `components` removed from the writer.
- The page renders only what the public preview returns. Fails when: `PREVIEW_FIELDS`/`TERMS_FIELDS` differ from the property names in `packages/contracts/openapi.json`, `previewFields(normalizePreview({...valid, inviter_email}))` contains `inviter_email`, or `previewFieldAccess` on the patched component text returns an empty list.
- The English invite page exists with the right language. Fails when: `out/en/i/placeholder/index.html` is missing or lacks `<html lang="en">` after the build, or `verify-export` does not report it when the file is deleted.
- No identity value is hard-coded. Fails when: `git -C C:/dev/af-wt/wp0-web-invite-links grep -nE "cotraining\.(dk|app)|[A-Z0-9]{10}\.dk\.|apps\.apple\.com|testflight" -- apps/web ':!apps/web/scripts/*.test.mjs'` prints a line.
- No cookie, storage or third-party request. Fails when: `verifySource` on the package root returns a problem, or `verify-export` reports an external source in `out/`.
- Configuration errors never echo the value. Fails when: a `readWebConfig` test with a malformed synthetic value finds that value in the thrown message.
- The slice stays in its ownership. Fails when: Step 5.3's `git status --short` lists a path under `services/`, `apps/mobile/`, `infra/`, `scripts/` (root) or `packages/`.

## Bug Class and Guard

N/A - new work, not a bug fix; the new export checks are part of the feature, not a guard against a recurring defect.

## Risks

- `tsc` or ESLint refuses importing `lib/invite.mjs` from TSX (JSDoc types loose under `allowJs` without `checkJs`) — Mitigation: type the component's use explicitly at the call site; if `tsc` still refuses, add `lib/invite.d.mts` beside it (inside ownership) and record it; do not change `tsconfig.json`, which `next build` rewrites.
- Next inlines `COTRAINING_API_BASE_URL` as a literal so the bundled `fetch("https://...")` trips the existing external-fetch pattern at deploy — Mitigation: Step 3.1 (f) exemption for the configured origin only, proven by Step 3.3 and the synthetic deploy build in Step 5.2.
- The API has no CORS, so the live page always shows unreachable — Mitigation: the page still offers open-in-app and get-the-app in that state; Open Decision 1 goes to David with a `services/` slice recommended; recorded in the W5 decisions.
- `cotraining://i/{code}` has no handler in the app yet — Mitigation: recorded as next research for a mobile slice; the link is harmless when unhandled.
- A synthetic association file from Step 5.2 left in `out/` gets staged — Mitigation: `out/` is gitignored (`apps/web/.gitignore`), and Step 5.3 checks `ls-files apps/web/out` is empty; rebuild without the variables afterwards.
- The source scan for `preview.` access is a text heuristic and can be bypassed by destructuring — Mitigation: the component must read fields only through `previewFields`; the helper also reports destructuring of the preview object (`const { ... } = preview`) with a non-contract name; the executable `normalizePreview` filter is the real barrier, the scan is the second line.
- The `check.mjs` run needs a Bicep CLI for `infra verify` — Mitigation: if it is absent, record the step as could-not-run in the changes log and run the remaining steps; not a slice failure, and Review decides.

## Open Decisions (resolve before implementing)

None block this slice; each is taken on its recommendation unattended and recorded in the W5 decisions section for David to override.

- CORS on the API: the browser cannot read the preview cross-origin today — Recommended: (a) a later `services/` slice adds an allow-list of origins from configuration (GET only, no credentials); this slice ships correct fetch code and the unreachable state with links. Impact if deferred: the live page always shows "unreachable" with open-in-app and get-the-app.
- Open-in-app target — Recommended: primary link `cotraining://i/{code}` (iOS does not fire a universal link for a same-origin tap), the universal link being the page's own `/i/{code}` address. Impact if deferred: a mobile slice may pick `cotraining://invite/{code}` and this page's link would need one change.
- Get-the-app link — Recommended: optional `COTRAINING_GET_APP_URL` (https), unset shows the beta text without a link; never a hard-coded store or TestFlight URL. Impact if deferred: none for this build.
- English at `/en/i/{code}` outside the association path — Recommended: the association stays `/i/*` only, so `/en/i/*` opens in the browser. Impact if deferred: English readers tapping an `/en/i/` link stay in the browser and use the open-in-app button.
- A 429 gets its own "try again shortly" state — Recommended: keep it separate from invalid. Impact if deferred: none.
- Content-Security-Policy with `connect-src` pinned to the API origin — Recommended: not in this slice (needs a generator for `out/staticwebapp.config.json`); next research. Impact if deferred: no CSP; the no-third-party checks remain the guard.

## Out of Scope

- API CORS configuration — Reason: `services/` is outside this slice's ownership (Open Decision 1).
- The mobile `cotraining://i/{code}` route, `associatedDomains` and Android intent filters — Reason: `apps/mobile` is outside ownership; next research.
- Root `scripts/check.mjs`, root `CLAUDE.md` and `AGENTS.md` — Reason: outside ownership; new tests go into the files `check.mjs` already lists.
- A Content-Security-Policy generator and a Smart App Banner — Reason: need configuration O1 does not settle yet; next research.
- Deploying, verifying the SWA's behaviour and the vendors' association shapes on a live host — Reason: D6 bounds (no cloud), David's deploy.
- Any committed association file or real identity value — Reason: D6 bounds; association files are generated into gitignored `out/` only.
- A runtime `/config.json` — Reason: research §Alternative D rejected; build-time configuration is the convention.
