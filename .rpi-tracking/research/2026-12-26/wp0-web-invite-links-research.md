<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: research:wp0-web-invite-links -->
# Research: wp0-web-invite-links (the /i/{code} invite page)

**Commit:** 2a8fe8e87147f8764f4bb9d4341419688219e107
**Branch:** run/wp0-web-invite-links
**Repo:** cotraining (worktree of C:/dev/cotraining)
**Date:** 2026-12-26

W3 left `/i/{code}` as a pre-rendered placeholder shell that the host rewrites every `/i/*` to. W5 fills it in: read the code from the URL, call the public preview `GET /v1/invites/{code}` on a configured API base URL, show exactly what it returns, offer an open-in-app link and a get-the-app fallback, handle invalid, expired and unreachable states, in da and en. The association files must cover `/i/*`, `verify-export.mjs` grows to cover the page, and everything identity-specific (bundle id, domain, API URL, store URL) stays configuration because O1 is open. Research was done in my own context (no Agent tool in this run).

## Scope and Success Criteria

- Scope in: `apps/web` only (`app/`, `components/`, `lib/`, `scripts/`, `public/`), `apps/web/AGENTS.md` and `CLAUDE.md`-style docs for the web package, and a new `W5 decisions (slice wp0-web-invite-links, 2026-12-26)` section in `docs/DECISIONS.md`. Out: `services/`, `apps/mobile`, `infra/`, `scripts/check.mjs` (root, outside ownership).
- Assumptions:
  - A1. The Android side needs no `/i/*` path (assetlinks.json has no path filter, `write-association.mjs:73-78`); only the Apple file carries the path.
  - A2. Expired, used, unknown and own codes are indistinguishable by design (one 404, `invites.py:7-9`, DECISIONS W4 decision 4), so the page has one "invalid or expired" state.
  - A3. Tests use synthetic ids only (`SYNTHAAAAA.dk.example.synthetic`, `write-association.test.mjs:9-12`).
- Success criteria:
  - The planner can write the plan without re-reading the API, the association script or the export check.
  - The two negative controls are specified so they fail for the stated reason.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp0-web-invite-links --term invite --term write-association --repo <worktree>` exited 1 with hits only on wp0-web-static (56f09d4, the placeholder this slice fills), wp1/wp2 API slices (the preview endpoint this page consumes) and their tracking files: all related, none the same change. No branch or worktree of this slug other than this one.
- Task kind: new - STAGE-INPUT `taskKind` (new): the page, its states and the export checks do not exist; the placeholder (`app/(da)/i/[code]/page.tsx:14-26`) shows a static notice only.
- Premise: N/A - new work. The facts the task relies on were still checked and hold: the association files already come from configuration (`write-association.mjs:46-82`) and the preview exists (`openapi.json:1206`, `invites.py:55-80`).

## Research Questions

1. What does the public preview return and which statuses can it answer? Answer: 200 with exactly `inviter_display_name` (string or null), `reliability` (integer), `terms {length_weeks: int, forfeit_text: string|null}` (`invites.py:44-52`, `openapi.json:204-232`); 404 (unknown, expired, used, own, full or non-pending: one answer), 422 (code outside 1..200 chars), 429 (rate limit), 503 (service not configured) (`openapi.json:1233-1247`, `invites.py:26-31, 55-80`).
2. Do the association files cover `/i/*`? Answer: yes for Apple, no test or export check proves it. See Evidence.
3. Where does the code come from on a static host? Answer: `location.pathname`, because the host rewrites every `/i/*` to one shell (`staticwebapp.config.json:3-5`, `site.ts:3-5`, DECISIONS W3 decision 2).
4. How does the page reach the API from the browser? Open, see Evidence "CORS" and Open Decisions 1.
5. How do tests and `check.mjs` pick up new tests? Answer: the root `scripts/check.mjs` lists the two web test files by name (`scripts/check.mjs:106-110`), so new tests go in those two files.

## Selected Approach

One client component on a shared pure module, two static routes, configuration at build time.

**Rationale:** The export is static with one pre-rendered shell per locale, so the code can only be read in the browser (`site.ts:3-5`). Next reads `process.env` at build time, so the API base URL, store URL are configuration inlined into the bundle through `next.config.mjs` `env` (works in an export; no server). A logic module written as plain `.mjs` with JSDoc (`allowJs` is on, `tsconfig.json`) is importable by both the TSX component and `node --test`, which is how the "renders only what the preview returns" control can run without a TypeScript loader (the repo's web tests are `.mjs` only, `package.json:99`). Showing exactly the three contract fields and nothing else follows AC-2.2 (`SPEC.md:136`) and THREAT-MODEL T10 (`THREAT-MODEL.md:58`).

**Pattern reference:** `scripts/verify-export.mjs:124-235` (pure `verifyExport(outDir)` returning problems, tested on a synthetic tree in `verify-export.test.mjs:21-40`) and `lib/copy.ts:9-52` (typed da/en catalogues, a missing key fails typecheck).

**Implementation impact (preview, not a plan):**

- `lib/invite.mjs` (new, plain JS + JSDoc): `parseInviteCode(pathname)` accepts `/i/{code}` and `/en/i/{code}` with or without trailing slash, only `^[A-Za-z0-9_-]{1,200}$` (the API's `token_urlsafe` alphabet and `device_field_max_chars` 200, `invites.py:36`, `settings.py:129`); `normalizePreview(json)` keeps exactly the three fields and their types (returns `undefined` on a shape mismatch, so a changed API shows "unreachable", not garbage); `previewState(status)` maps 200/404/422/429/5xx/network; `deepLinks(code, origin)` builds `cotraining://i/{code}` and the universal URL `{origin}/i/{code}` from `location`, no domain in source.
- `components/InvitePage.tsx` (new, `'use client'`): state `loading | ready | invalid | busy | unreachable`; reads the code in `useEffect` (never `useParams`, which would return `placeholder`); `fetch(url, {credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer', signal})` with a timeout; renders the three fields as text nodes only (`forfeit_text` is user text: never HTML); a plain `<a>` for the language switch, not `<Link>`, so Next does not prefetch RSC payloads for a code URL.
- `app/(da)/i/[code]/page.tsx` renders `<InvitePage locale="da">`; new `app/(en)/en/i/[code]/page.tsx` for `locale="en"` (same `generateStaticParams`). `<meta name="referrer" content="no-referrer">` through the layout `metadata.referrer`.
- `lib/copy.ts`: new keys in both catalogues (states, labels, open-in-app, get-the-app, language switch); `PLACEHOLDER_INVITE_CODE` unchanged.
- `next.config.mjs`: `env` maps `COTRAINING_API_BASE_URL` and `COTRAINING_GET_APP_URL` (optional) into the bundle; a malformed value fails the build and names the variable, never the value (as `write-association.mjs:67`); unset gives the "unreachable" state at runtime, not a build failure outside strict mode (as `COTRAINING_WEB_STRICT`, `AGENTS.md` Configuration).
- `public/staticwebapp.config.json`: add `/en/i/*` rewrite to `/en/i/placeholder/index.html` and `globalHeaders` `Referrer-Policy: no-referrer`; `Cache-Control: no-store` on the invite routes (SWA behaviour to verify at deploy, as W3 decision 6).
- `scripts/write-association.mjs`: no behaviour change needed (`components: [{'/': '/i/*'}]` already at `:70`); export `INVITE_COMPONENT` is already exported (`:24`) for the check to share.
- `scripts/verify-export.mjs`: new checks (below). Tests added to the two existing test files.
- `docs/DECISIONS.md` W5 section, `apps/web/AGENTS.md` rows and config table.

**verify-export additions:** (a) `en/i/<code>/index.html` exists with `lang="en"`; (b) both Apple files have `applinks.details[*].components` containing `{"/": "/i/*"}` (the negative control: an association file without it fails with a named problem); (c) `/en/i/*` rewrite; (d) invite pages carry `name="referrer" content="no-referrer"`; (e) no `document.cookie`, `localStorage`, `sessionStorage` or `sendBeacon` in the app's own source files under `app/`, `components/`, `lib/` (a source scan, not a bundle scan: the Next runtime bundle is not ours to police and its content is unverified); (f) no `<form>`, `<iframe>`, third-party host in the invite pages (existing patterns already cover scripts, links, embeds, CSS, fetch literals, `verify-export.mjs:140-147`). Note the existing `fetch` pattern only matches a literal absolute URL as the first argument (`:146`), so an env-inlined first-party base URL is not flagged; the test must not need to special-case it.

**Negative control 2 (a page that renders a field the preview does not return fails):** `invite.test` section in `verify-export.test.mjs` reads the `InvitePreviewResponse` and `ProposedTermsResponse` property names from `packages/contracts/openapi.json` and asserts (i) `normalizePreview` drops an unknown key such as `inviter_email` and returns only contract keys, (ii) a view-model `previewFields(preview)` lists only contract keys, (iii) a source scan of `components/InvitePage.tsx` (LF-folded, per CLAUDE.md) finds no `preview.<name>` or `terms.<name>` access outside the contract's names. The control is a patched copy of the component text with `preview.inviter_email` added: the scan must report it.

## Evidence

### Codebase

- `apps/web/app/(da)/i/[code]/page.tsx:4-26` - placeholder shell; `generateStaticParams` returns `placeholder`, `dynamicParams = false`; comment names W5 as the filler.
- `apps/web/lib/site.ts:3-6` - `PLACEHOLDER_INVITE_CODE`, `LOCALE_PATH`.
- `apps/web/public/staticwebapp.config.json:3-5` - only `/i/*` rewrite to `/i/placeholder/index.html`; no `/en/i/*`.
- `apps/web/scripts/write-association.mjs:24,70` - `INVITE_COMPONENT = '/i/*'`; Apple file is `{applinks:{details:[{appIDs, components:[{'/': '/i/*'}]}]}}`, one detail whose `appIDs` come from `COTRAINING_APPLE_APP_IDS`; copy at the root path `:92`. Android file has no path (`:71-80`).
- `apps/web/scripts/write-association.test.mjs:57-66` - strict test asserts `appIDs` only; nothing asserts `components`. `verify-export.mjs:192-199` checks only `applinks.details[0].appIDs`; nothing checks `components`. So today a file without `/i/*` passes both: this is the gap the negative control closes.
- `apps/web/scripts/verify-export.mjs:172-214` - page, association and rewrite checks, parameterised by `inviteCode`; `:216-225` the third-party scan.
- `apps/web/scripts/verify-export.test.mjs:21-40` - synthetic export in a temp dir; a new page must be added to `beforeEach` or every test fails (`en/i/placeholder/index.html`).
- `scripts/check.mjs:106-110` - the web test step lists the two test files by name; `apps/web/package.json:99` lists the same two.
- `apps/web/lib/copy.ts:9-19,21-52` - `Copy` type, `inviteHeading`/`inviteBody` are the placeholder strings to replace.
- `apps/web/app/(da)/layout.tsx:12-16, 18-22` - fixed `<html lang="da">`; `(en)/layout.tsx` is the English twin; one `lang` per root layout, hence a second route for English.
- `apps/web/components/Landing.tsx:11-14` - language switch via `<Link>`.
- `services/api/cotraining/http/invites.py:44-52` - `InvitePreviewResponse` (three fields); `:55-80` handler: 404 `InviteNotFound`, 429 `InviteRateLimited`; `packages/contracts/openapi.json:204-232, 1206-1259` - same, plus 422 and 503; code `minLength 1`, `maxLength 200`.
- `docs/DECISIONS.md` W4 decision 4 (line 336) - code is `token_urlsafe(32)`, one 404 for every unusable code, the preview returns exactly three fields, rate limited in process per client address, `invite_requests_per_client` 10 per window (`settings.py:141`).
- `apps/mobile/app.config.ts:118` - app scheme `cotraining`; `apps/mobile/app/` has `_layout.tsx`, `index.tsx`, `profile.tsx`, `welcome` and no invite route, so `cotraining://i/{code}` has no handler yet.
- `apps/mobile/app.config.ts:45,80-81` - mobile's API base URL is `EXPO_PUBLIC_API_BASE_URL`, default `http://localhost:4710`: the web page needs the equivalent for the browser.
- `SPEC.md:135-136` - AC-2.1 (two users form a pact through an invite link), AC-2.2 (preview shows only name, reliability, terms). `THREAT-MODEL.md:58` (T10) - code high-entropy, single-use, rate-limited, three fields only. `ARCHITECTURE.md:23, 322` - SWA hosts landing, `/i/{code}` and the association files. `SPEC.md:273, 414` - O1 (name, bundle id, domain) open.
- CORS: `grep -i cors` over `services/`, `infra/`, `docs/` finds nothing: the API sets no `Access-Control-Allow-Origin`. A browser `fetch` from the Static Web App origin to the API origin is blocked unless the API allows that origin, or both share an origin. The API is outside this slice's ownership.

### External

- Apple and Google association-file formats: not re-verified against the vendors' documentation in this run (WebFetch not used; Apple's pages are script-rendered). The shapes (`applinks.details[].appIDs` + `components[{"/": pattern}]`; assetlinks `delegate_permission/common.handle_all_urls`) are carried from W3 decision 3, which flagged them as "from knowledge". Marked unverified (2026-12-26): the plan should have David or a deploy check confirm them (`https://developer.apple.com/documentation/bundleresources/applinks`, `https://developers.google.com/digital-asset-links/v1/getting-started`).

### Conventions Observed

- Pure function returning problems, tested on a synthetic tree - `verify-export.mjs:172`, `verify-export.test.mjs:21-40`.
- Errors name the variable, never the value - `write-association.mjs:52-66`.
- Configuration from environment, strict mode only on deploy - `AGENTS.md` (web) Configuration; `write-association.mjs:100`.
- Typed catalogues, key missing from one language fails typecheck - `copy.ts:9-19`.
- LF folding in source-text tests - `CLAUDE.md` Rules last bullet.
- Synthetic ids only in tests - `write-association.test.mjs:9-12`.

## Alternatives Evaluated

### Alternative A: one route, language chosen at runtime from `navigator.language`

- Summary: keep `/i/{code}` only; set `document.documentElement.lang` and copy by browser language.
- Pros: one shell, one rewrite, no `/en/i/` route.
- Cons: the pre-rendered `<html lang="da">` is wrong for English users until JS runs and for no-JS readers; contradicts W3 decision 1 (two root layouts, explicit switch, no auto detection); the export check on `lang` cannot cover it.
- Rejected because: DECISIONS W3 decision 1 and `verify-export.mjs:177-181` assume one fixed `lang` per page.

### Alternative B: build-time fetch of the preview (server-side render)

- Summary: render the preview in the export.
- Pros: none for this flow.
- Cons: the code is unknown at build time (`site.ts:3-5`), a static export has no runtime (`AGENTS.md` Boundaries).
- Rejected because: impossible in a static export.

### Alternative C: logic inline in the TSX component, tests by regex on source only

- Summary: no shared `.mjs` module.
- Pros: fewer files.
- Cons: parsing, state mapping and field filtering would be untestable by `node --test` (no TS loader; the web tests are `.mjs`, `package.json:99`; Node 22.13 floor in `CLAUDE.md` is below default type stripping).
- Rejected because: the negative control needs executable code.

### Alternative D: API base URL as a runtime file (`/config.json`) fetched by the page

- Summary: the host serves a config file at deploy.
- Pros: one build for any environment.
- Cons: an extra request and an extra file David must write at deploy; AGENTS.md says ids are supplied at build time as environment variables.
- Rejected because: build-time configuration matches the existing convention (`AGENTS.md` Configuration, `write-association.mjs:7-11`).

### Alternative E: put new tests in new files

- Rejected because: `scripts/check.mjs:106-110` lists test files by name and is outside this slice's ownership, so new files would pass `npm test` locally and not run in `check.mjs`.

## Open Decisions for the User

1. **CORS on the API (blocks a working preview in production, not this slice's build).** The API has no CORS configuration, so the browser cannot read the preview from the SWA origin. Options: (a) a later `services/` slice adds an allow-list from configuration (origin = the SWA host, `GET` only, no credentials) - recommended; (b) serve the API and the site under one domain; (c) accept that the page shows the unreachable state with open-in-app and get-the-app until then. This slice proceeds on (c) with the fetch code correct for (a); the handoff goes to David and into the W5 decisions section.
2. **Open-in-app target.** Recommendation: the primary anchor is `cotraining://i/{code}` (reliable from a page the user already opened, since iOS does not fire a universal link for a same-origin tap), and the universal URL is the page's own address, so the OS opens the app when the link is tapped in Messages or Mail. Both are built from `location`/the code, never from a domain in source. The app has no `i/{code}` route yet (`apps/mobile/app/`); a mobile slice must add it. Alternative: `cotraining://invite/{code}`; recommend `i/{code}` to mirror the web path.
3. **Get-the-app link.** The app is in closed beta with no store link (`copy.ts:4-5`). Recommendation: optional configuration `COTRAINING_GET_APP_URL` (https only); unset, show text without a link ("ask the person who invited you for the beta invitation"). Never a hard-coded store or TestFlight URL.
4. **English at `/en/i/{code}`, Danish at `/i/{code}`.** Recommendation as Alternative A's rejection; the universal link and the association path stay `/i/*` only, so `/en/i/*` opens in the browser (a switch for people who read English). Say if the app should also own `/en/i/*`.
5. **Rate limit reading.** A 429 gets its own "try again in a moment" state, which tells the viewer the code format was plausible no more than a 404 does (the limit is per client, not per code). Recommendation: keep it separate; merging it into "invalid" would mislead a real invitee.
6. **CSP.** A `connect-src` pinned to the API origin would stop exfiltration by any future script, but needs the origin at build time in `out/staticwebapp.config.json`. Recommendation: not in this slice (adds a generator); record as next research.

## Potential Next Research

- API CORS allow-list from configuration - Reason: Open Decision 1; `services/` slice, with a test. Reference: `invites.py`, `http/__init__.py`.
- Mobile route for `cotraining://i/{code}` and `associatedDomains` / intent filters from the same configuration - Reason: the page links to a handler that does not exist yet. Reference: `apps/mobile/app.config.ts:118`.
- Verify at first deploy: SWA serves the extensionless Apple file as JSON, honours the `/i/*` and `/en/i/*` rewrites, `globalHeaders`, and the Apple/Google file shapes against the vendors' docs - Reason: W3 decision 6 and the unverified External note above.
- Content-Security-Policy generated from configuration - Reason: Open Decision 6.
- Smart App Banner (`apple-itunes-app` meta) once the app id exists - Reason: configuration-only, but needs O1.
