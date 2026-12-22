<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: research:wp0-web-static -->
# Research: wp0-web-static (Next.js static export for apps/web)

**Commit:** 4440ada24763377be1ebf872aafde8188deaa174
**Branch:** run/wp0-web-static
**Repo:** cotraining (worktree C:/dev/af-wt/wp0-web-static of C:/dev/cotraining)
**Date:** 2026-12-21

Slice `wp0-web-static` (W1b, run in W3, decision cotraining-D6) fills the empty `apps/web` with a Next.js static export: a da/en landing page, a static placeholder for `/i/{code}`, and placeholder link-association files whose ids come from configuration. Lint, typecheck and a static-export build join `scripts/check.mjs`. This research fixes the layout, the dependency set, the association-file mechanism and the check wiring so the planner needs no further investigation. The repository has a CLAUDE.md, so build and test commands come from it (`CLAUDE.md` Commands); the platform's commands are not used.

## Scope and Success Criteria

- Scope in: `apps/web` (code, `AGENTS.md`), root `package.json` workspaces and `package-lock.json`, `scripts/check.mjs` (web steps only), a `W3 decisions (slice wp0-web-static, 2026-12-21)` section in `docs/DECISIONS.md`, `.gitignore` entries for web build output if needed.
- Scope out: `apps/mobile`, `services/`, hosting and any deploy (David's), analytics, third-party scripts, the real invite handler (W5 `wp0-web-invite-links`), a real Apple Team id or Android fingerprint, `.github/workflows/ci.yml` (see Selected Approach: `check.mjs --full` already covers it).
- Assumptions:
  - The new check steps go in the shared FAST list, so `--fast` and `--full` both run them (the task says "fast and full"; `--full` is FAST plus the compose smoke, `scripts/check.mjs:66-82`, `:130`).
  - Default language is Danish, as in the mobile app (`apps/mobile/lib/i18n/index.ts:11`, `DEFAULT_LOCALE = 'da'`).
  - The Danish and English copy is short and neutral (the product in one sentence, closed beta, no store link); the wording is the implementer's.
  - Dependencies install from the public npm registry with `npm install` once to update the lockfile: a local, no-cloud action.
- Success criteria for this research:
  - The planner can name every file, dependency pin and check step without re-investigating.
  - The selected approach is supported by cited evidence; unverified items are marked as such.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp0-web-static --repo C:/dev/af-wt/wp0-web-static` (terms: wp0-web-static, assetlinks, apple-app-site-association, output: 'export') exited 1 with 69 hits, all dispositioned unrelated: 6 pickaxe hits on commits 739d8fd, d600c35, f958906 and 04be047 that only name the slice in a plan or ledger line (for example `.rpi-tracking/plans/2026-12-20/wp0-skeleton-plan.md:192,479` listing `wp0-web-static` as future W1 work); 9 head-file and 54 worktree-file hits that are the same tracking markdown copied into sibling worktrees; 0 branch hits. `apps/web` holds only `AGENTS.md`, and no `next.config.*`, `assetlinks` or `apple-app-site-association` file exists in the tree.
- Task kind: change - STAGE-INPUT `taskKind` is `change` (fills an empty-by-design package).
- Premise: CONFIRMED - the task rests on: (1) `apps/web` is empty until this slice: `apps/web/AGENTS.md:5` "Empty by design until W1" and `ls apps/web` shows only AGENTS.md; (2) `apps/web/AGENTS.md:22` says Commands are "None yet" and W1 adds them to `scripts/check.mjs`; (3) `check.mjs` has no web step: the FAST list ends at the mobile steps (`scripts/check.mjs:66-81`); (4) the root workspaces do not include `apps/web` (`package.json:4-7`); (5) `ci.yml` already runs `node scripts/check.mjs --full` (`.github/workflows/ci.yml:58`), so no workflow edit is needed.

## Research Questions

1. What do the repo's documents fix about `apps/web`, and what do sibling workspaces set (lint, typecheck, scripts, ids from configuration)?
2. How does a Next.js static export serve `/i/{code}` when codes are unknown at build time, and how does that map onto Azure Static Web Apps?
3. How are the two association files produced from configuration, served with the right content type, and kept free of real ids?
4. Which dependency versions fit the existing workspace without duplicating React, ESLint or TypeScript?
5. How do lint, typecheck and build join `scripts/check.mjs`, and what does the verification check in `out/`?
6. How are da and en served on a static host?

## Selected Approach

Next.js 16 App Router static export in a new npm workspace `@cotraining/web`: Danish landing at `/`, English at `/en/`, `app/i/[code]/page.tsx` pre-rendering one placeholder code, a zero-dependency post-build script that writes both association files from environment variables, `public/staticwebapp.config.json` for the host's routing, and three or four new steps in the FAST list of `scripts/check.mjs`.

**Rationale:** The architecture fixes the hosting (Static Web App free, `delivery/cotraining/design/TECH-SPEC.md:13`; ARCHITECTURE 10). Next documents `output: 'export'` as emitting `out/` with an HTML file per route, and as requiring `generateStaticParams()` for dynamic routes with `dynamicParams` not true (https://nextjs.org/docs/app/guides/static-exports, verified 2026-12-21). Invite codes are unknown at build time, so the only static form of `/i/{code}` is one pre-rendered shell that the host serves for every code; Static Web Apps supports this with a `routes` rewrite that "doesn't change the browser's location", wildcard allowed only at the end of a path (https://learn.microsoft.com/en-us/azure/static-web-apps/configuration, verified 2026-12-21). Next's own `rewrites`, `redirects` and `headers` are unsupported in export, so host behaviour lives in `staticwebapp.config.json`. The association files carry per-environment ids that must not be committed, so they are written at build time from environment variables, the same pattern the mobile app uses for `COTRAINING_IOS_BUNDLE_ID` (`apps/mobile/app.config.ts:3-14`) and what `apps/web/AGENTS.md:26` already requires ("generated from configuration, not hand-edited per release").

**Pattern reference:** `apps/mobile/app.config.ts:3-14` (ids from environment, no default, plainly invalid placeholder outside a build, strict inside one); `scripts/check.mjs:59-64` (`mobileBin` resolves a workspace dependency's bin and runs it with this Node, no shell); `packages/contracts/package.json:12-15` (workspace scripts).

**Implementation impact (preview, not a plan):**

- `package.json`: add `"apps/web"` to `workspaces` (`package.json:4-7`); `package-lock.json` regenerated by `npm install`.
- `apps/web/package.json` (`@cotraining/web`, private; scripts `lint`, `typecheck`, `build`, `test`), `next.config.mjs` (`output: 'export'`, `trailingSlash: true`, `images: { unoptimized: true }` or no `next/image`), `tsconfig.json` committed in the form `next build` would write (otherwise the build rewrites it and dirties the tree), `eslint.config.mjs` (flat config with `eslint-config-next`), `.gitignore` additions (`apps/web/out/`, `apps/web/.next/`, `apps/web/next-env.d.ts`, `*.tsbuildinfo`).
- `apps/web/app/layout.tsx`, `app/page.tsx` (da), `app/en/page.tsx`, `app/i/[code]/page.tsx`, a typed `lib/copy.ts` holding both catalogues so a missing key fails typecheck. Design tokens: the mobile tokens are OKLCH in `apps/mobile/lib/tokens/source.ts:1-9` and cannot be imported without crossing a package boundary and touching apps/mobile; the landing page uses a few CSS custom properties transcribed from the same source, with a comment saying so.
- `apps/web/public/staticwebapp.config.json`; `apps/web/scripts/write-association.mjs` and `apps/web/scripts/verify-export.mjs` (checks `out/index.html`, `out/en/index.html`, `out/i/<placeholder>/index.html`, both association files, and that `out/` references no external script or analytics host), each with a `node --test` file. Web script tests live under `apps/web/scripts/` with their own step, because `scripts/*.test.mjs` auto-discovery covers only `scripts/` (`scripts/check.mjs:31-34`).
- `scripts/check.mjs`: add `web lint`, `web typecheck`, `web test` and `web build` (build, then write association, then verify) to the FAST list, using a `webBin` twin of `mobileBin`.
- `apps/web/AGENTS.md` (Commands, environment variables), `docs/DECISIONS.md` (new W3 section).

Concrete mechanics to plan against:

- **Language routes.** `/` is Danish (default locale), `/en/` English, each with `<html lang>` correct, `hreflang` alternates and a visible language switch link. Either two page files or one `app/[lang]/` tree is acceptable provided `out/index.html` (da) and `out/en/index.html` exist. A static host cannot read Accept-Language, so there is no automatic redirect.
- **Invite route.** `generateStaticParams` returns `[{ code: 'placeholder' }]` with `export const dynamicParams = false`. The page is a shell in da and en saying the invite link is not live yet; it fetches nothing (the public `GET /invites/{code}` is W5's, `SPEC.md:111`). `staticwebapp.config.json` rewrites `/i/*` to `/i/placeholder/index.html` (with `trailingSlash: true` Next emits `…/index.html`, per the Next doc's `/me.html -> /me/index.html` note; not run here). W5 reads the real code from `location.pathname`.
- **Association files.** Apple: `{"applinks":{"details":[{"appIDs":[...],"components":[{"/":"/i/*"}]}]}}`. Android: `[{"relation":["delegate_permission/common.handle_all_urls"],"target":{"namespace":"android_app","package_name":"...","sha256_cert_fingerprints":["..."]}}]`. Both shapes are from knowledge, not a source read today (Potential Next Research). New environment names, none exist yet: `COTRAINING_APPLE_APP_IDS` (comma-separated `TEAMID.bundle.id`), `COTRAINING_ANDROID_PACKAGE`, `COTRAINING_ANDROID_CERT_SHA256` (comma-separated). Unset gives valid JSON with empty id arrays and the plainly invalid package `invalid.cotraining.placeholder` (as `apps/mobile/app.config.ts:25`). A strict mode (`--strict` or `COTRAINING_WEB_STRICT=1`) makes unset or malformed ids exit 1, for David's deploy; the check runs non-strict. Written to `out/.well-known/apple-app-site-association`, `out/.well-known/assetlinks.json`, plus a copy of the Apple file at `out/apple-app-site-association`. Tests use obviously synthetic values only. The secret scan does not flag these keys (`scripts/secret-scan.mjs:23-42` fires on password, secret, token and key names), so the guard against a real id is the test plus review, not the scanner.
- **Content type.** SWA `mimeTypes` maps by extension only (SWA doc example `".json": "text/json"`), so the extensionless Apple file needs a `routes` entry with `headers` `content-type: application/json`. That a route header overrides Content-Type, and that SWA serves an extensionless file with no redirect, is not stated in the doc: UNVERIFIED until David deploys. Leave `trailingSlash` unset in the SWA config so file URLs are not normalised.
- **No third-party requests.** No `next/font/google` (fetches at build time); a system font stack. No analytics (`apps/web/AGENTS.md:19`). `verify-export.mjs` is the mechanical guard.
- **Dependencies.** The lockfile pins `react` and `react-dom` 19.3.0 (`package-lock.json:29-30`, `:17972-17973`), `eslint` 9.39.5 (`package-lock.json:9061-9062`), `typescript` 5.9.3 (`apps/mobile/package.json`, `packages/contracts/package.json`). The web workspace uses the same react 19.3.0, react-dom 19.3.0, typescript 5.9.3 and `eslint ^9.39.5`, so npm hoists one copy. `next` and `eslint-config-next` 16.5.3 are the registry latest (`npm view`, 2026-12-21); `next` peers `react ^19.0.0` and needs Node `>=20.9.0`, inside the repo's `>=22.13` (`package.json:8-10`). `@types/node` latest is 26.x, beyond the Node 22 floor, so pin the 22 line. The registry also has typescript 7.1.2, eslint 10.17.0 and react 19.3.1, none used. Whether `eslint-config-next` 16.5.3 accepts eslint 9.39.5 and typescript 5.9.3 was not run (UNVERIFIED): the plan's first step runs `npm install` and `npm ls`, and falls back to the nearest compatible 16.x if a peer conflict shows.
- **Check steps.** Lint runs ESLint's bin and typecheck runs `tsc --noEmit` through the same resolve-the-bin approach as `mobileBin` (`scripts/check.mjs:59-64, 78-79`); that Next 16 dropped `next lint` is from knowledge and unverified here, so plain ESLint is the choice either way. Build runs `next build` through its bin. Everything runs with `process.execPath`, no shell (`scripts/check.mjs:14-16`). `node_modules` is absent in the worktree, so `npm ci` precedes the first run, and adding a workspace needs one `npm install` to update the lockfile.

## Evidence

### Codebase

- `apps/web/AGENTS.md:5` - "Empty by design until W1 (`wp0-web-static`)": Next.js static export, landing, `/i/{code}`, both association files, Static Web App (ARCHITECTURE 10).
- `apps/web/AGENTS.md:9-13` - Stack: Next.js static export only; Azure Static Web App free tier, deployed by David only.
- `apps/web/AGENTS.md:17-20` - Boundaries: no server runtime, no API routes, no personal data; no analytics or tracking script without David's decision; no secrets in the bundle.
- `apps/web/AGENTS.md:22,26` - Commands "None yet"; "Copy in Danish and English"; "Link-association files are generated from configuration, not hand-edited per release".
- `package.json:4-7` - workspaces `packages/*` and `apps/mobile`; `package.json:8-10` engines node `>=22.13`.
- `scripts/check.mjs:66-81` - FAST list; `:130` - `--full` wraps FAST with `postgres up` and `compose smoke`; `:59-64` - `mobileBin`; `:31-34` - `scripts/*.test.mjs` discovery.
- `.github/workflows/ci.yml:58` - `run: node scripts/check.mjs --full`; `scripts/ci-workflow.test.mjs` pins the workflow's structure.
- `apps/mobile/app.config.ts:3-14,25,27,83` - ids from environment, invalid placeholder, `BUNDLE_ID_PATTERN`, `scheme: 'cotraining'`. The mobile config declares no `associatedDomains` or `intentFilters` (read of the file), so the association files have no consumer yet.
- `apps/mobile/lib/i18n/index.ts:11` - `DEFAULT_LOCALE = 'da'`.
- `apps/mobile/lib/tokens/source.ts:1-9` - OKLCH tokens transcribed from the platform's `prototypes/duo/tokens.base.css`.
- `.gitignore` - has `node_modules/`, mobile `dist`, `ios`, `android`, `expo-env.d.ts`; nothing for `apps/web/out`, `.next`, `next-env.d.ts`.
- `.gitattributes`, `.editorconfig` - LF, 2-space indent, final newline. `.dockerignore` excludes `apps/`, so the web package never enters the API image.
- `scripts/secret-scan.mjs:23-42` - rule set (see above).
- `docs/DECISIONS.md` - slice sections such as `## W1b decisions (slice wp0-ci-secretscan, 2026-12-21)`, numbered, "Taken unattended on the plan's recommendation; David may override any of them".
- Platform record (read only): `design/TECH-SPEC.md:13` Web row; `design/ARCHITECTURE.md:23,322`; `SPEC.md:85` (a web app beyond the landing page and invite handler is out of scope); `SPEC.md:111` (public routes); `SPEC.md:268` (Static Web App `swa-cotraining-web`, free); `design/UX-SPEC.md:92` (the in-app invite route is `/invite/[code]`, distinct from web `/i/{code}`).

### External

- WebFetch https://nextjs.org/docs/app/guides/static-exports - `output: 'export'` emits `out/`; dynamic routes need `generateStaticParams()`, unsupported with `dynamicParams: true`; rewrites, redirects, headers, proxy, server actions and default-loader image optimisation unsupported; `trailingSlash: true` emits `/me/index.html` (verified 2026-12-21).
- WebFetch https://learn.microsoft.com/en-us/azure/static-web-apps/configuration - `staticwebapp.config.json` must be output at the root of the output location; `routes` with end-wildcard and `rewrite`; route `headers`; `mimeTypes` by extension; `trailingSlash` normalisation; 20 KB limit (verified 2026-12-21).
- Bash `npm view next|react|eslint|typescript|eslint-config-next version` and `npm view next engines peerDependencies --json` - versions quoted above (2026-12-21).
- Not read: Apple's associated-domains and Google's Digital Asset Links documentation. The JSON shapes are placeholders in this slice.

### Conventions Observed

- Zero-dependency Node scripts, constant argument lists, no shell, root resolved from the file - `scripts/check.mjs:14-16`, `scripts/secret-scan.mjs:5`.
- Ids from environment, no real default, strict for a release build - `apps/mobile/app.config.ts:3-14`.
- Per-workspace npm scripts run by check.mjs through the dependency's bin - `apps/mobile/package.json` scripts, `scripts/check.mjs:78-80`.
- Decisions recorded per slice in `docs/DECISIONS.md`.
- Every package `AGENTS.md` has Overview, Stack, Boundaries, Commands, Conventions.
- Synthetic values only in tests and fixtures (CLAUDE.md Rules).

## Alternatives Evaluated

### Alternative A: Association files as Next route handlers

- Summary: `app/.well-known/.../route.ts` handlers with `dynamic = 'force-static'` reading `process.env` at build time.
- Pros: one build command; no post-build script.
- Cons: the Next doc shows only an extension-bearing example (`data.json`); the emitted name and content type for an extensionless handler, and whether a dot-prefixed folder routes, are undocumented there and cannot be settled without running Next; the env validation would be harder to unit-test.
- Rejected because: the two files must exist at exact paths and this option's output is unverified (Next static-exports doc, Route Handlers section, 2026-12-21); a script writing known paths is deterministic and testable with `node --test`.

### Alternative B: Hand-edited files in `public/`

- Summary: `public/.well-known/*` committed with ids edited per release.
- Pros: simplest.
- Cons: puts the real Team id and fingerprint in the repo.
- Rejected because: it contradicts the task and `apps/web/AGENTS.md:26`.

### Alternative C: Server-rendered invite page

- Summary: dynamic `/i/[code]` reading the code on the server.
- Pros: the real code at render time.
- Cons: needs a Node server; the free Static Web App hosts static output only.
- Rejected because: `output: 'export'` is the task and `apps/web/AGENTS.md:17`.

### Alternative D: Language chooser at `/`

- Summary: `/` chooser, `/da/` and `/en/` pages.
- Pros: symmetric.
- Cons: an extra click for every visitor; the app defaults to Danish (`apps/mobile/lib/i18n/index.ts:11`).
- Rejected because: Danish at `/` serves the default audience in one step; the planner may switch if David prefers.

### Alternative E: A web job in `ci.yml`

- Summary: separate GitHub job for the web build.
- Pros: parallel in CI.
- Cons: duplicates `check.mjs --full`, which ci.yml already runs, and touches a file whose structure `scripts/ci-workflow.test.mjs` pins.
- Rejected because: the task allows a ci.yml edit only if check.mjs does not cover it, and it does (`.github/workflows/ci.yml:58`).

## Open Decisions for the User

None blocks the build; each has the default the planner takes.

- Language entry point - Danish at `/`, English at `/en/`, no automatic redirect. Recommendation: as stated; alternative is a chooser at `/`.
- Association environment names - `COTRAINING_APPLE_APP_IDS`, `COTRAINING_ANDROID_PACKAGE`, `COTRAINING_ANDROID_CERT_SHA256`, strict mode `COTRAINING_WEB_STRICT=1`. Recommendation: as stated; David supplies the values at deploy and they are never written into the repo or tracking files.
- Placeholder invite code - `placeholder`. Recommendation: keep; W5 may rename.
- Verify at first deploy (not settleable here): that Static Web Apps honours a route `content-type` header for the extensionless Apple file and serves it without a redirect. Recommendation: ship the config as the best reading of the doc, list both as "verify at first deploy" in the W3 decisions section.
- Root `CLAUDE.md` and `AGENTS.md` still describe `apps/web` as empty and list no web commands; they are outside this slice's file ownership. Recommendation: leave them and name the drift in the changes log for the main session.

## Potential Next Research

- Apple and Google association-file formats and hosting rules - Reason: the shapes above are from knowledge, not a read source. Reference: Apple "Supporting associated domains" and Google "Digital Asset Links", to read before W5.
- `eslint-config-next` 16.5.3 peer ranges against eslint 9.39.5 and typescript 5.9.3 - Reason: unverified; the first plan step runs `npm install`. Reference: `npm view eslint-config-next@16.5.3 peerDependencies`.
- Whether `next build` modifies tracked files (`tsconfig.json`, `next-env.d.ts`) - Reason: fixes the gitignore and the committed tsconfig form. Reference: the first build in the plan.
- W5 `wp0-web-invite-links` - Reason: reading the code client-side from the rewritten path and calling `GET /invites/{code}`. Reference: `SPEC.md:111`.
- Mobile `associatedDomains` and Android `intentFilters` - Reason: the association files have no consumer until the mobile config declares the domain; outside this slice. Reference: `apps/mobile/app.config.ts:83`.
