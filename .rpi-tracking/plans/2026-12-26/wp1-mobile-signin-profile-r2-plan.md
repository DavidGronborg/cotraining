<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-mobile-signin-profile-r2 | agent: plan:wp1-mobile-signin-profile-r2 -->
# Implementation Plan: wp1-mobile-signin-profile-r2 (WP1 mobile sign-in and profile, round 2)

**Research:** `.rpi-tracking/research/2026-12-26/wp1-mobile-signin-profile-r2-research.md`
**Date:** 2026-12-26
**Task kind:** change - the rework round of a shipped slice (STAGE-INPUT `taskKind`); the Google path is a defect inside it
Recurrence verdict: DOWN - plans resting on an unchecked library flow (an adapter reading a token the library never delivers there) go down, because a drift test reads the installed expo-auth-session source and fails when the code-flow facts the adapter rests on change, and the adapter test's double now models the real iOS result

Worktree: `C:/dev/af-wt/wp1-mobile-signin-profile-r2` (external repo `cotraining`, branch `run/wp1-mobile-signin-profile-r2`, research commit 37ee59e). Every path below is relative to it. Commands come from the repo's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`, `npm test -w @cotraining/mobile`).

Unattended run: nobody could be asked. Each Open Decision below carries the option this plan takes; David may override it at the plan gate.

## Overview

Make Google sign-in on iOS obtain its ID token through the authorization-code exchange `expo-auth-session` really performs on native, with a test double that behaves like the real hook, and close RT32 (the residual of RT24), the four failing camera-pill route cases left by the rebase, and the pill over TopChrome, recording every round-1 item's disposition in the W4 DECISIONS section.

## Objectives

### User Requirements

- "Fix the adapter so it obtains the id_token the way expo-auth-session really delivers it on iOS (read the installed package's source and types, do not guess)" (RT29) — Source: task; research §Selected Approach.
- "Rewrite the Google test so its mock behaves like the real hook on iOS (no id_token in promptAsync params), with a negative control showing the old adapter fails it" (RT30) — Source: task.
- "signOut must wait for or cancel an in-flight refresh so no rotated pair is saved after sign-out; a test that fails without the fix" (RT24) — Source: task. Research: the wait is at HEAD (`session.ts:297-308`, test `session.test.ts:308-327`); the residual window RT32 is what this plan closes.
- "The W18 test sign-in strip and account bar respect the top safe-area inset" (RT4) — Source: task. Research: fixed at HEAD (`TopChrome.tsx:14-17`, `TopChrome.test.tsx:35-55`); verified, and extended for the pill.
- "The minors where cheap and safe: RT5, RT8, RT15, RT16, RT17, RT26, RT28; record each one you leave with its reason in this slice's DECISIONS section" — Source: task. Research: all seven fixed at HEAD (research §Evidence, Codebase); recorded as "fixed in round 1, verified in round 2".
- "Check those merges read and work correctly, including that the camera-live pill still passes its route-level test and the modal guard with the new routes, and that TopChrome's safe-area claim holds with the pill present" — Source: task; research §Evidence (merge check; 4 of 18 route cases fail).
- Verification: `node scripts/check.mjs` exits 0 with this slice's files staged; negative controls for RT29/RT30 and RT24 (RT32); the round-1 controls (flag off: dev route unreachable; no AsyncStorage tokens) still pass — Source: task.
- Bounds (D6): synthetic only; no secrets, ids or keys; no cloud; no git remote; no camera, push or realtime code; no `eas` command; no edit under `services/` or `infra/`; no edit in the platform repository — Source: task.

### Derived Objectives

- The adapter runs exactly one code exchange (the code is single-use): the hook's own auto-exchange is turned off — Derived from: research §Alternatives B, `Google.js:185-231`.
- The camera-live pill route test passes on every route again, keeping the file-system enumeration so a later route is still covered — Derived from: research §Evidence (test run, 4 failures at `:103`).
- TopChrome reserves the pill's clearance while a session is live, so AC-4.11's "never covered" also holds for the strip and the account bar — Derived from: research Open Decision 3.
- The docs that state the Google flow and the nonce say what the code does (W4 decision 6, `nonce.ts` header, `apps/mobile/AGENTS.md` TopChrome sentence) — Derived from: research §Evidence; non-negotiable 7 (docs ship with the code).

## Root Cause and Fix

N/A - task kind is change. For the record: `google.ts:25,31-35` discards the hook's second element and reads `id_token` from `promptAsync`'s result, which on iOS is a code-flow result `{ code, state }` (`Google.js:93-94,131-134`); the fix exchanges the code in the adapter with `exchangeCodeAsync` and reads `idToken` from its `TokenResponse`.

## Context

### Files this plan touches

- `apps/mobile/lib/auth/providers/google.ts` — modify (code exchange, `shouldAutoExchangeCode: false`, header comment)
- `apps/mobile/lib/auth/providers/google.test.ts` — modify (rewrite: iOS-shaped double)
- `apps/mobile/lib/auth/providers/google-library.test.ts` — add (drift test against the installed `expo-auth-session`)
- `apps/mobile/lib/auth/session.ts` — modify (`signingOut` flag in `refresh` and `signOut`, RT32)
- `apps/mobile/lib/auth/session.test.ts` — modify (RT32 test)
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify (per-route session seeding)
- `apps/mobile/features/auth/TopChrome.tsx` — modify (pill clearance while live)
- `apps/mobile/features/auth/TopChrome.test.tsx` — modify (live and idle cases)
- `apps/mobile/lib/auth/nonce.ts` — modify (header comment only)
- `apps/mobile/AGENTS.md` — modify (TopChrome sentence; Google flow sentence if one exists)
- `docs/DECISIONS.md` — modify (W4 section only: decision 6 corrected, new decision 14 for round 2)
- `.rpi-tracking/changes/2026-12-26/wp1-mobile-signin-profile-r2-changes.md` — add (the implementer's changes log)
- `node_modules/expo-auth-session/build/providers/Google.js`, `.../build/TokenRequest.d.ts`, `.../build/AuthRequest.d.ts`, `.../build/index.d.ts`, `.../build/providers/Google.d.ts` — read-only reference
- `apps/mobile/features/auth/routes.test.tsx`, `apps/mobile/components/modal-guard.test.ts`, `apps/mobile/lib/auth/no-async-storage.test.ts`, `apps/mobile/components/CameraLivePill.tsx`, `apps/mobile/components/metrics.ts`, `apps/mobile/app/_layout.tsx`, `apps/mobile/lib/live/live-store.ts`, `apps/mobile/lib/testing/fixtures.ts` — read-only reference
- `docs/RELEASE-IOS.md` — read-only (it states no Google flow; lines 97 and 105 name the client id only; no change needed)

### Standards to follow

- `CLAUDE.md` (repo) — commands, no secrets, `node scripts/check.mjs` as the verification entry point.
- `apps/mobile/AGENTS.md` Conventions — route-level tests live in `components/` or `features/`, never `app/`; no raw sizes in components (read `components/metrics.ts` or `lib/tokens`); credential-shaped test values from `opaque()`.
- Platform memory "Worktree LF, main CRLF" — a test that parses source text folds `\r\n` to `\n` first (the drift test).
- Negative controls run red first and are recorded in DECISIONS (`docs/DECISIONS.md` W3 decision 12, W4 decision 8); restore with `git -C <worktree> checkout -- <file>`, never a /tmp copy.

### External dependencies

- `expo-auth-session` 58.0.21 (installed, `package-lock.json` pins `~58.0.21`): `Google.useIdTokenAuthRequest`, `Google.discovery`, `exchangeCodeAsync` (re-exported from the package root, `build/index.d.ts:7` → `TokenRequest.d.ts:147`), `TokenResponse.idToken?` (`TokenRequest.types.d.ts:201`), `AuthRequest.clientId`, `.redirectUri`, `.codeVerifier?`, `.scopes`. No new dependency; no `npx expo install`.

## Adjacent Code

- `node_modules/expo-auth-session/build/providers/Google.js:185-231` — the hook's own exchange effect; it reads `config.shouldAutoExchangeCode` first, so passing `false` stops it. Not changed (library).
- `apps/mobile/features/auth/WelcomeScreen.tsx:34` — catches a thrown `signIn()` and shows the unknown-failure notice; an exchange error propagates there unchanged. Not changed.
- `apps/mobile/lib/auth/providers/apple.ts` — the other adapter with the same `{ ready, signIn }` port. Not changed.
- `apps/mobile/lib/api/http.ts:111,116` — `withAuth` calls `auth.refresh()`; a refused refresh during sign-out rejects with `SignedOutDuringRefresh`, which is not an `ApiError`, so `kindOf` maps it to `unknown` and no second sign-out happens (`session.ts:79-84`). Not changed.
- `apps/mobile/lib/auth/session.ts:130-133` (`signedOut`) — clears before it sets the state (RT35). Not changed in this round (Open Decision 4).
- `apps/mobile/components/ScreenHeader.tsx:31` — pads by `insets.top + PILL_CLEARANCE`; used by no screen yet, so the root TopChrome and it would count the inset twice once a screen adopts it. Not changed; recorded (Out of Scope).
- `apps/mobile/components/CameraLivePill.tsx:31-62` — the pill's position (`insets.top + PILL_OFFSET`, `minHeight: PILL_RESERVE`); TopChrome's new clearance uses the same `PILL_CLEARANCE`. Not changed.

## Simplest Version Considered

The smallest change meeting the stated requirements is the Google adapter fix plus its rewritten test, and a DECISIONS block that records RT24, RT4 and the seven minors as already fixed. This plan adds: the RT32 flag (the task's RT24 requirement "no rotated pair is saved after sign-out" is still violable at HEAD through that window), the four route-test repairs (the task asks that the pill pass its route-level test, and it does not), TopChrome's pill clearance (the task asks that the safe-area claim hold with the pill present), and a drift test (the guard that turns the recurrence verdict DOWN). Each is one file pair.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install and record the baseline at the repo root of the worktree.
  - Why: task ("The worktree is fresh: install what CLAUDE.md says"); research ran `npm ci` already, rerun is harmless.
  - Success: `npm ci` exits 0; `npm test -w @cotraining/mobile` shows exactly the 4 known failures in `components/CameraLivePill.routes.test.tsx` (`/`, `/profile`, `/welcome/age`, `/welcome/dev`), recorded in the changes log.
  - Validation: `npm ci && npm test -w @cotraining/mobile`

### [ ] Phase 1: Google adapter and its tests (RT29, RT30)

<!-- parallelizable: true -->

- [ ] Step 1.1: Rewrite the Google test first, so it models the real hook on iOS, at `apps/mobile/lib/auth/providers/google.test.ts`.
  - Mock `expo-auth-session/providers/google` as `{ useIdTokenAuthRequest: jest.fn(() => [mockRequest, null, mockPrompt]), discovery: { tokenEndpoint: 'https://oauth2.synthetic.test/token' } }` with `mockRequest = { clientId: GOOGLE, redirectUri: 'synthetic.app:/oauthredirect', codeVerifier: opaque('verifier'), scopes: ['openid', 'profile', 'email'] }`; mock `expo-auth-session` as `{ exchangeCodeAsync: jest.fn() }`. `promptAsync` resolves `{ type: 'success', params: { code: opaque('code'), state: 'synthetic-state' } }`: no `id_token`, as on iOS.
  - Cases: (a) hook config is `{ iosClientId: GOOGLE, extraParams: { nonce: 'raw-nonce-g' }, shouldAutoExchangeCode: false }`; (b) success → `exchangeCodeAsync` called once with `{ clientId: GOOGLE, redirectUri, code: opaque('code'), scopes, extraParams: { code_verifier: opaque('verifier') } }` and the mocked `discovery`, and `signIn()` resolves `{ kind: 'credential', credential: { provider: 'google', idToken: opaque('google-id'), nonce: 'raw-nonce-g' } }`; (c) exchange returns `{ idToken: undefined }` and `{ idToken: '' }` → rejects "Google returned no ID token"; (d) exchange rejects → `signIn()` rejects with that error; (e) `cancel` and `dismiss` → `{ kind: 'cancelled' }` and no exchange; (f) `error` result → rejects, no exchange; (g) success with no `code` → rejects, no exchange; (h) keep the two `googleAvailability` cases.
  - Why: task RT30; research §Selected Approach, §Evidence (`google.test.ts:11-13,45`).
  - Success: run against the unchanged adapter, case (b) fails (the old adapter throws "Google returned no ID token") and (a) fails (no `shouldAutoExchangeCode`). Record the red output in the changes log: this is the RT29/RT30 negative control.
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/providers/google.test.ts` (expect red)
- [ ] Step 1.2: Fix the adapter at `apps/mobile/lib/auth/providers/google.ts`.
  - Import `exchangeCodeAsync` from `expo-auth-session`. Pass `shouldAutoExchangeCode: false` to `Google.useIdTokenAuthRequest`. In `signIn`: after `promptAsync()`, keep the `cancel`/`dismiss` mapping and the non-success throw; read `result.params.code`, throw `Google returned no authorization code` when absent; throw when `request` is null; `await exchangeCodeAsync({ clientId: request.clientId, redirectUri: request.redirectUri, code, scopes: request.scopes, extraParams: { code_verifier: request.codeVerifier ?? '' } }, Google.discovery)`; throw "Google returned no ID token" when `idToken` is empty or missing; return the credential with the same raw nonce. Add `request` to the `useCallback` dependencies. Rewrite the header: Google on iOS is the authorization-code flow with PKCE; the adapter exchanges the code once itself (the hook's auto-exchange is off, because the code is single-use and the hook's exchange has no error path); the raw nonce is one per mounted hook (Open Decision 2).
  - Why: task RT29; research §Selected Approach, Alternatives A to C; `Google.js:93-94,131-134,185-231`.
  - Success: `google.test.ts` passes, every case.
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/providers/google.test.ts`
- [ ] Step 1.3: Add the drift test `apps/mobile/lib/auth/providers/google-library.test.ts`.
  - Read `require.resolve('expo-auth-session/build/providers/Google.js')` with `fs.readFileSync`, fold `\r\n` to `\n`, and assert three facts with a regex each: installed apps get `ResponseType.Code` (the `isInstalledApp` branch returning `ResponseType.Code`), the hook honours `config.shouldAutoExchangeCode` when defined, and the hook's exchange sends `code_verifier` from `request?.codeVerifier`. Also assert `exchangeCodeAsync` is a function exported by `require('expo-auth-session')` via `jest.requireActual`. Header comment in the style of `components/modal-guard.test.ts`: what it pins and why (RT29).
  - Why: the guard behind the recurrence verdict; research §Conventions Observed (a guard test reads installed library source).
  - Success: passes on the installed 58.0.21; changing any one regex to a string absent from the file makes it fail (checked once by hand, recorded).
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/providers/google-library.test.ts`
- [ ] Step 1.4: Correct the header of `apps/mobile/lib/auth/nonce.ts:1`: "a random raw nonce per attempt" becomes "a random raw nonce; Apple gets one per attempt, Google one per mounted sign-in hook (W4 decision 6)". Comment only.
  - Why: RT3/RT31; research Open Decision 2.
  - Success: the header matches `google.ts` and `apple.ts` behaviour; no code changes in the file (`git -C <wt> diff apps/mobile/lib/auth/nonce.ts` touches comment lines only).
  - Validation: (manual verification)

### [ ] Phase 2: Sign-out versus refresh (RT32, the residual of RT24)

<!-- parallelizable: true -->

- [ ] Step 2.1: Add the RT32 test to `apps/mobile/lib/auth/session.test.ts`, after the RT24 test at `:308-327`, before changing code: "a refresh started while the logout call is in flight sends nothing and stores nothing".
  - Setup: `fakeDeps(live('1'))`; `deps.api.signOut` returns a held promise (`releaseLogout`); `deps.api.refreshTokens` returns a held promise (`releaseRefresh`). Bootstrap; start `leaving = signOut()`; tick until `deps.api.signOut` was called; start `refreshing = s.getState().refresh()`; `releaseLogout()`; `await leaving`; `releaseRefresh(pair('2'))`; `await refreshing.catch(() => undefined)`.
  - Assertions: `order` holds no `save:${opaque('access-2')}`; `stored()` is null; the state is `signed-out`; `deps.api.refreshTokens` was not called (the flag refuses before any request leaves). A second case: after `signOut` resolves, `refresh()` rejects with an `ApiError` of kind `unauthorized` ("no refresh token stored"), not the sign-out error, so the flag is cleared.
  - Why: task RT24 ("no rotated pair is saved after sign-out; a test that fails without the fix"); research §Evidence (RT32, review line 108), Alternative E.
  - Success: red on the unchanged `session.ts` (refreshTokens is called and `save:access-2` lands after the clear); record the red output in the changes log as the RT24/RT32 negative control.
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/session.test.ts` (expect red)
- [ ] Step 2.2: Add the flag at `apps/mobile/lib/auth/session.ts`.
  - Beside `generation` (`:122`), `let signingOut = false;` with a one-line comment. In `refresh` (`:259`), before the single-flight check: `if (signingOut) return Promise.reject(new SignedOutDuringRefresh());`. In `signOut` (`:297`): set `signingOut = true` with the `generation` bump, wrap the rest in `try { … } finally { signingOut = false; }` so a throwing clear cannot leave refresh refused forever. Keep the existing wait loop and both generation checks.
  - Why: research §Selected Approach (RT32), Alternative E rejected.
  - Success: both new cases and every existing `session.test.ts` case pass, including the RT24 test at `:308-327`.
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/session.test.ts`

### [ ] Phase 3: Camera-live pill route test and TopChrome with the pill

<!-- parallelizable: true -->

- [ ] Step 3.1: Seed the session per route in `apps/mobile/components/CameraLivePill.routes.test.tsx`.
  - Add `jest.mock('../lib/api/me', () => ({ getMe: jest.fn(), updateMe: jest.fn() }))`, `jest.mock('../lib/auth/token-store', …)` (load returns null, save and clear resolve), and a partial mock of `../lib/auth/flags` (`...jest.requireActual`, `devSignInEnabled: jest.fn(() => false)`). Add `function seed(route)`: `/welcome` → `useSession.setState({ status: 'signed-out', me: null, pending: null, notice: null, bootstrap: async () => {} })`; `/welcome/dev` → the same plus `devSignInEnabled` returning true; `/welcome/age` → `status: 'age-needed'` with `pending: { provider: 'apple', idToken: opaque('id'), nonce: opaque('nonce') }`; every other route (the default, so a route a later slice adds is signed in) → `status: 'signed-in', me: me()`. Call `seed(route)` in a `beforeEach` inside the `describe.each`, and the signed-in seed in the iOS announce test. Restore the real `bootstrap` and the flag mock in `afterEach`. Keep the file-system enumeration and every existing assertion. Update the header comment: the session is seeded per route because the root layout's guards decide which routes exist.
  - Why: task (the pill passes its route-level test with the new routes); research §Evidence (4 failures at `:103`, cause `_layout.tsx:36-52`); pattern `features/auth/routes.test.tsx:38-60,104-140`.
  - Success: all 18 route cases and the announce test pass; `modal-guard.test.ts` still passes.
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx components/modal-guard.test.ts`
- [ ] Step 3.2: Add the live and idle cases to `apps/mobile/features/auth/TopChrome.test.tsx` first: with `useLiveStore.getState().startLive()` the frame's `paddingTop` is `TOP + PILL_CLEARANCE` (strip on and strip off); idle it stays `TOP` (the three existing cases); `afterEach` calls `endLive()`.
  - Why: task ("TopChrome's safe-area claim holds with the pill present"); research Open Decision 3.
  - Success: the live cases are red on the unchanged `TopChrome.tsx` (paddingTop 59); record it.
  - Validation: `npm test -w @cotraining/mobile -- features/auth/TopChrome.test.tsx` (expect red)
- [ ] Step 3.3: Reserve the clearance at `apps/mobile/features/auth/TopChrome.tsx`: read `useLiveStore((s) => s.status)`; `paddingTop: insets.top + (live ? PILL_CLEARANCE : 0)` with `PILL_CLEARANCE` from `../../components/metrics`. Extend the header comment: while a session is live the pill takes the top-left spot below the status bar (AC-4.11, never covered), so the strip and the account bar start below it.
  - Why: research Open Decision 3 (option a); `CameraLivePill.tsx:31-62`, `metrics.ts:11-18`.
  - Success: every `TopChrome.test.tsx` case passes; lint passes (no raw size).
  - Validation: `npm test -w @cotraining/mobile -- features/auth/TopChrome.test.tsx`

### [ ] Phase 4: Docs and the decisions record

<!-- parallelizable: false -->

- [ ] Step 4.1: `apps/mobile/AGENTS.md`, layout table row `features/auth/` (line 13): replace "nothing else in the app pads for the status bar" with "while a session is live it also reserves the camera-live pill's clearance; `ScreenHeader` and `CameraLivePill` read the inset themselves". Where the file describes the Google adapter, say: authorization-code flow, the adapter exchanges the code once (`exchangeCodeAsync`), the hook's auto-exchange is off. Keep the merged overview sentences and the one layout table from the rebase.
  - Why: research §Evidence (`AGENTS.md` sentence wrong as written); non-negotiable 7.
  - Success: no sentence in `apps/mobile/AGENTS.md` says the Google token comes from the prompt result or that only TopChrome reads the inset (`grep -n "nothing else in the app pads" apps/mobile/AGENTS.md` is empty).
  - Validation: `grep -n "nothing else in the app pads" apps/mobile/AGENTS.md`
- [ ] Step 4.2: `docs/DECISIONS.md`, W4 section only (`:301-317`). Rewrite decision 6's first clause: Google through `expo-auth-session`'s Google provider in the authorization-code flow with PKCE, as the library does for installed apps; the adapter turns the hook's auto-exchange off and exchanges the code once with `exchangeCodeAsync`, reading `idToken` from the response; a missing or empty ID token is an error; the raw nonce goes in `extraParams.nonce`, one per mounted hook (a retry reuses it; the API keeps no nonce state); round 1 read the token from the prompt result, which carries none on iOS (review RT29, RT30). Keep the rest of decision 6.
  - Why: research §Evidence (decision 6 carries no word on the code exchange); Open Decision 2.
  - Success: decision 6 names the code flow and `exchangeCodeAsync`.
  - Validation: `grep -n "exchangeCodeAsync" docs/DECISIONS.md`
- [ ] Step 4.3: Append decision 14 to the W4 section: **Round 2 (slice `wp1-mobile-signin-profile-r2`, 2026-12-26).** Fixed, each run red first (with the recorded failing output summarised): RT29/RT30 (the Google adapter and its iOS-shaped test; the old adapter failed the new test); RT32 (the `signingOut` flag); the camera-pill route test (4 of 18 cases redirected to `/welcome` after the rebase; seeded per route); the pill over TopChrome (clearance while live); the drift test on `expo-auth-session`. Verified, already fixed in round 1: RT24 (`session.ts` wait loop and test), RT4 (TopChrome inset), RT5, RT8, RT15, RT16, RT17, RT26, RT28, each with its file. The rebase merges (`_layout.tsx`, `da.ts`, `en.ts`, `apps/mobile/AGENTS.md`) checked. Then decision 15: **Left after round 2, with the reason:** RT35 (a throwing Keychain delete leaves sign-out stuck; rare, and a fix changes what `void signOut()` in `ProfileScreen` sees, so a slice with a sign-out error state takes it); RT3/RT31 (nonce per mount, kept, decision 6); RT20/RT40 (device check of Google sign-in and the `oauthredirect` deep link need a Google iOS client id that does not exist); RT7/RT33/RT45 and RT22/RT25 (API contract changes, outside file ownership); RT10, RT11, RT12, RT41, RT43, RT44 as the review's notes, each with its one-line reason from the review; RT36 (a mechanical W18 build guard, a later slice); the TopChrome plus `ScreenHeader` double inset (for the first slice that adopts `ScreenHeader`); decision 12's stale sentences stay (file ownership).
  - Why: task ("record each one you leave with its reason in this slice's DECISIONS section"); research Open Decisions 1, 4, 5.
  - Success: every RT the task names appears in decision 14 or 15 with a disposition; no edit outside the W4 section (`git -C <wt> diff docs/DECISIONS.md` hunks sit between the `## W4 decisions` and `## David's decisions` headings).
  - Validation: `git -C C:/dev/af-wt/wp1-mobile-signin-profile-r2 diff -U0 docs/DECISIONS.md` (manual read of the hunk ranges)

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run the mobile checks, then the full verification entry point with this slice's files staged.
  - Commands: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, then `git -C C:/dev/af-wt/wp1-mobile-signin-profile-r2 add <the files above>` and `node scripts/check.mjs` (= `--fast`) from the worktree root. Never commit.
  - Success: all exit 0; the mobile suite shows 0 failures.
- [ ] Step 5.2: Re-run the round-1 controls and confirm they still pass: `features/auth/routes.test.tsx` (flag off: dev route unreachable) and `lib/auth/no-async-storage.test.ts`.
  - Commands: `npm test -w @cotraining/mobile -- features/auth/routes.test.tsx lib/auth/no-async-storage.test.ts`
- [ ] Step 5.3: Confirm the bounds: `git -C <wt> status --short` lists no path under `services/` or `infra/` and no change to `package.json` or `package-lock.json`; `node scripts/secret-scan.mjs` (run by `check.mjs`) passes; `git grep -n "apps.googleusercontent.com" -- apps` shows only the synthetic `000000000000-synthetic` value in tests.
- [ ] Step 5.4: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 5.5: For anything beyond minor (for example `check.mjs` failing on a tool the machine lacks, such as the Bicep CLI or `uv`): stop, record the exact failing step and output in the changes log, and hand back to Review; never skip a check step.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The new Google test passes with the fixed adapter and fails with the old one — Command: `npm test -w @cotraining/mobile -- lib/auth/providers/google.test.ts` (red before Step 1.2, green after) — Traces to: RT29, RT30.
- The drift test passes on the installed `expo-auth-session` 58.0.21 — Command: `npm test -w @cotraining/mobile -- lib/auth/providers/google-library.test.ts` — Traces to: Recurrence verdict.
- The RT32 test fails without the flag and passes with it; the RT24 test still passes — Command: `npm test -w @cotraining/mobile -- lib/auth/session.test.ts` — Traces to: task RT24.
- All 18 camera-pill route cases and the modal guard pass — Command: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx components/modal-guard.test.ts` — Traces to: task (merge check).
- TopChrome reserves the pill's clearance while live and only the inset while idle — Command: `npm test -w @cotraining/mobile -- features/auth/TopChrome.test.tsx` — Traces to: task (safe-area claim with the pill), RT4.
- The round-1 controls pass — Command: `npm test -w @cotraining/mobile -- features/auth/routes.test.tsx lib/auth/no-async-storage.test.ts` — Traces to: task verification.
- The whole verification is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task verification.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Google sign-in succeeds end to end on an iPhone with a real Google iOS client id, and the ID token carries the raw nonce — How to verify: David sets `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` for a dev-client build and signs in; the API accepts the token — Traces to: RT20, RT40 (not possible in this round; no client id exists).
- The pill does not cover the strip or the account bar on a Dynamic Island iPhone while live — How to verify: on a device with a synthetic live state, look at the top-left — Traces to: AC-4.11; WP4 makes a live state reachable.
- The DECISIONS round-2 block reads correctly and names every task item — How to verify: read `docs/DECISIONS.md` W4 decisions 6, 14 and 15 — Traces to: task.

## Testing

Characterisation first: Phase 0 records the baseline (4 known failures, everything else green), so a new red is attributable. Every behaviour change is test first, with the red run recorded in the changes log as its negative control: the Google test against the old adapter (Step 1.1), the RT32 test against the unflagged `session.ts` (Step 2.1), the TopChrome live cases against the unchanged frame (Step 3.2). The drift test is checked once by breaking one of its patterns by hand (Step 1.3). Restore after any temporary edit with `git -C C:/dev/af-wt/wp1-mobile-signin-profile-r2 checkout -- <file>` and confirm with `git diff` that the restore took. The suites: the mobile jest suite (`npm test -w @cotraining/mobile`), lint, typecheck, then `node scripts/check.mjs` for the whole repo. The round-1 controls (`routes.test.tsx`, `no-async-storage.test.ts`) run again unchanged.

Why it was not caught: the round-1 test double returned an `id_token` in the prompt result, a shape the real hook never produces on iOS, so the test confirmed the adapter's own assumption instead of the library's behaviour; and the route test ran before the session guards existed on main.

## Falsifiable Verification

- On iOS, `signIn()` returns the ID token from the code exchange. Fails when: `google.test.ts` case (b) reports "Google returned no ID token", or `exchangeCodeAsync` is called zero times or twice, or with a `code_verifier` other than the request's.
- The hook no longer exchanges the code itself. Fails when: case (a) shows `useIdTokenAuthRequest` called without `shouldAutoExchangeCode: false`.
- The library still behaves as the adapter assumes. Fails when: `google-library.test.ts` reports a missing pattern after an `expo-auth-session` upgrade.
- No rotated pair is stored after sign-out, also for a refresh started during the logout call. Fails when: the RT32 test's `order` contains `save:` followed by `access-2`, `stored()` is not null, or `refreshTokens` was called.
- Sign-out does not leave refresh refused. Fails when: after `signOut` resolves, `refresh()` rejects with `SignedOutDuringRefresh` instead of the `unauthorized` "no refresh token stored" error.
- The camera pill shows on every route through the real root layout. Fails when: any case of `CameraLivePill.routes.test.tsx` reports "Received: /welcome" or a missing `camera.name` label.
- The strip and the account bar start below the pill while live. Fails when: `TopChrome.test.tsx` shows `paddingTop: 59` with a live session.
- The slice stays inside its bounds. Fails when: `git -C <wt> status --short` lists a path under `services/` or `infra/`, or `package-lock.json`, or the secret scan in `check.mjs` reports a hit.

## Bug Class and Guard

N/A - task kind is change (the slice's rework round). The drift test of Step 1.3 is added anyway as the mechanism behind the recurrence verdict; it is not a repeat-threshold guard.

## Risks

- `exchangeCodeAsync`'s redirect URI or client id differs from the one the request sent, and Google refuses the exchange — Mitigation: take both from the loaded `request` object (the same values `Google.js:199-207` uses), never recompute them; the device check (Manual) confirms.
- Google's code flow ignores the custom `nonce`, so the API refuses the ID token — Mitigation: not verifiable without a client id (research Assumptions); recorded as RT20 in decision 15; the API's refusal shows as the unknown-failure notice, not a hang.
- Seeding the session in the route test hides a real guard regression — Mitigation: the guards keep their own test (`features/auth/routes.test.tsx`), which this plan does not touch; the pill test only asserts the pill.
- The partial mock of `lib/auth/flags` leaks into later cases — Mitigation: reset it in `afterEach` and restore the real `bootstrap`.
- `node scripts/check.mjs` fails on a missing machine tool (Bicep CLI, `uv`, Docker is `--full` only) rather than on the slice — Mitigation: Step 5.5; report the step, never skip it.
- The `signingOut` flag refuses a refresh a new sign-in needs — Mitigation: cleared in `finally`, with the second RT32 case proving it.

## Open Decisions (resolve before implementing)

- Round-2 scope for RT24, RT4 and the seven minors, which the task lists as open and the code shows fixed — Recommended (taken): do not redo them; verify with their existing tests, add only RT32, and record each as "fixed in round 1, verified in round 2" in decision 14. Impact if deferred: none; redoing them is churn.
- The Google raw nonce per mount or per attempt (RT3, RT31) — Recommended (taken): keep one per mounted hook, correct the `nonce.ts` header and decision 6. Impact if deferred: none for security (the API keeps no nonce state and PKCE's verifier is per request); per attempt would rebuild the request and disable the button until it reloads.
- The live pill over TopChrome — Recommended (taken): TopChrome reserves `PILL_CLEARANCE` while live, with a test (option a). Impact if deferred: latent until WP4 makes a live state reachable, then AC-4.11 "never covered" fails for the strip and the account bar.
- RT35 (`signedOut` clears before it sets state) — Recommended (taken): leave it, recorded in decision 15; it is not on the task's list, and a fix changes the rejection `ProfileScreen`'s `void signOut()` sees. Impact if deferred: a rare stuck sign-out when the Keychain delete throws.
- Contract-change items (RT7/RT33/RT45, RT22/RT25) and device-only items (RT20, RT40) — Recommended (taken): stay deferred, recorded. Impact if deferred: none in this slice.

## Out of Scope

- Any change under `services/` or `infra/`, or to the API contract (name clearing, refresh grace window) — Reason: file ownership; David's decisions (W3 decision 19).
- A native Google sign-in module replacing the deprecated provider — Reason: a new native dependency and a dev-client rebuild; David's decision (decision 6 keeps the seam).
- A device run of Google sign-in and the `oauthredirect` deep link — Reason: needs a Google iOS client id that does not exist (RT20, RT40); no `eas` command (D6).
- TopChrome versus `ScreenHeader` inset ownership — Reason: no screen uses `ScreenHeader` yet; the first slice that does owns it (recorded).
- The stale dev sign-in sentences in `docs/DEPLOY.md` and `services/api/AGENTS.md` — Reason: file ownership (W4 decision 12).
- A mechanical W18 build guard against the dev flag (RT36) — Reason: a later slice.
- `docs/RELEASE-IOS.md` — Reason: it states no Google flow; nothing in it becomes wrong.
- Any edit in the platform repository, any commit, push or remote — Reason: task bounds; the main session owns commits.
