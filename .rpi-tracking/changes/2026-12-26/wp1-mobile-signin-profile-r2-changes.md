<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-mobile-signin-profile-r2 | agent: implement:wp1-mobile-signin-profile-r2 -->
# Changes: wp1-mobile-signin-profile-r2 (WP1 mobile sign-in and profile, round 2)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-mobile-signin-profile-r2-plan.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended wf-wave stage; nobody to pause for)

Worktree `C:/dev/af-wt/wp1-mobile-signin-profile-r2` (external repo `cotraining`, branch `run/wp1-mobile-signin-profile-r2`, HEAD 37ee59e). Commands from the repo's `CLAUDE.md`. Run in my own context: no Agent tool in this role. Nothing committed; the slice's files are staged (`git add`) as the verification asks.

## Summary

Google sign-in on iOS now gets its ID token the way `expo-auth-session` 58.0.21 really delivers it: the hook runs the authorization-code flow with PKCE for every installed app, so the adapter turns the hook's auto-exchange off and exchanges the code once itself with `exchangeCodeAsync`, reading `idToken` from the token response (RT29). Its test double now behaves like the real hook on iOS (no `id_token` in the prompt result), and the round-1 adapter fails it (RT30); a drift test pins the three library facts to the installed package source. Sign-out now refuses any refresh asked for while it runs, which closes the residual window of RT24 (RT32). The camera-live pill's route test, broken by the rebase onto the session layout (4 route cases redirected to `/welcome`), seeds the session per route and passes again with the modal guard. TopChrome reserves the pill's clearance while a session is live, so the strip and the account bar are never covered. RT24, RT4 and the seven listed minors were already fixed in round 1 and are verified and recorded; everything left is recorded with its reason in W4 decisions 14 and 15. `node scripts/check.mjs` exits 0 (all 18 steps) with the slice staged.

## Changes

### Added

- `apps/mobile/lib/auth/providers/google-library.test.ts` — drift test: reads the installed `expo-auth-session/build/providers/Google.js` (CRLF folded) and pins `ResponseType.Code` for installed apps, the `shouldAutoExchangeCode` override and `code_verifier: request?.codeVerifier`; checks `exchangeCodeAsync` is exported from the package root.
- `.rpi-tracking/changes/2026-12-26/wp1-mobile-signin-profile-r2-changes.md` — this log.

### Modified

- `apps/mobile/lib/auth/providers/google.ts` — `shouldAutoExchangeCode: false`; after a `success`, reads `params.code`, exchanges it with `exchangeCodeAsync` (request's client id, redirect URI, scopes, `code_verifier`) against `Google.discovery`, throws on a missing code, an unloaded request, or a missing or empty ID token; `request` joins the callback dependencies; header rewritten (code flow, single exchange, nonce per mount).
- `apps/mobile/lib/auth/providers/google.test.ts` — rewritten: the hook double returns a request object and a `promptAsync` resolving `{ code, state }`; `expo-auth-session` mocked with `exchangeCodeAsync`; 11 cases (availability x2, hook config, success with exact exchange arguments and one call, no/empty ID token x2, exchange failure, cancel/dismiss without exchange x2, error result, success without code).
- `apps/mobile/lib/auth/session.ts` — `signingOut` flag: `refresh` rejects with `SignedOutDuringRefresh` while it is set; `signOut` sets it with the generation bump and clears it in `finally`.
- `apps/mobile/lib/auth/session.test.ts` — two cases: a refresh started while the logout call is in flight sends nothing and stores nothing (RT32); after sign-out a refresh fails on the missing token (`ApiError` `unauthorized`), so the flag is cleared.
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — mocks `lib/api/me`, `lib/auth/token-store` and `devSignInEnabled` (partial `lib/auth/flags`); `seed(route)` sets the session each route needs (welcome routes signed out, `/welcome/dev` with the flag on, `/welcome/age` age-needed with a synthetic credential, every other route signed in); resets in `afterEach`; header comment updated. Enumeration and every assertion kept.
- `apps/mobile/features/auth/TopChrome.tsx` — `paddingTop: insets.top + (live ? PILL_CLEARANCE : 0)` from the live store; header comment extended (AC-4.11).
- `apps/mobile/features/auth/TopChrome.test.tsx` — live cases (strip on and off: `TOP + PILL_CLEARANCE`) and an idle case.
- `apps/mobile/lib/auth/nonce.ts` — header comment only: Apple one nonce per attempt, Google one per mounted hook.
- `apps/mobile/AGENTS.md` — `features/auth/` row: TopChrome reserves the pill clearance while live, `ScreenHeader` and `CameraLivePill` read the inset themselves (the "nothing else in the app pads" claim removed); `lib/auth/` row: the Google adapter's code flow and its drift test.
- `docs/DECISIONS.md` — W4 section only: decision 6's first part rewritten for the code flow and `exchangeCodeAsync` (rest kept); decisions 14 (round 2: fixed, verified, merges checked) and 15 (left, with reasons) appended before `## David's decisions`.

### Removed

- none

## Validation

### Phase 0: Install and baseline

- `npm ci` — pass (exit 0).
- `npm test -w @cotraining/mobile` — baseline as researched: 38 suites, 468 passed, 4 failed, all in `components/CameraLivePill.routes.test.tsx`.

### Phase 1: Google adapter and its tests

- Negative control RT29/RT30: `npm test -w @cotraining/mobile -- lib/auth/providers/google.test.ts` against the unchanged round-1 adapter — **fail, as intended**: 4 failed, 7 passed of 11. "loads the request … turns the hook auto-exchange off" (config lacked `shouldAutoExchangeCode: false`); "exchanges the code once and returns the ID token" (`Rejected to value: [Error: Google returned no ID token]`); "passes an exchange failure on" and "throws on a success without a code" (received "Google returned no ID token").
- After the fix: `npm test -w @cotraining/mobile -- lib/auth/providers/` — pass (3 suites, 21 tests).
- Drift test: `npm test -w @cotraining/mobile -- lib/auth/providers/google-library` — pass (4). Control: the `codeVerifier` pattern changed by script to `pkceVerifier` (the edit was checked to change the file) — 1 failed, 3 passed; the file restored from a scratch copy and confirmed byte-identical with `cmp` (it is untracked, so `git checkout --` could not restore it).
- `nonce.ts`: `git diff` touches the header comment lines only.

### Phase 2: Sign-out versus refresh (RT32)

- Negative control: `npm test -w @cotraining/mobile -- lib/auth/session.test.ts` on the unchanged `session.ts` — **fail, as intended**: the RT32 case "Expected number of calls: 0, Received number of calls: 1" (`refreshTokens`); 25 others passed.
- After the flag: `npm test -w @cotraining/mobile -- lib/auth/` — pass (10 suites, 81 tests), including the RT24 test "sign-out waits for a refresh in flight".

### Phase 3: Camera-live pill route test and TopChrome

- `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx components/modal-guard.test.ts` — pass (2 suites, 32 tests; every route case, the enumeration and the iOS announce test).
- Negative control: `npm test -w @cotraining/mobile -- features/auth/TopChrome.test.tsx` on the unchanged frame — **fail, as intended**: both live cases `paddingTop` 59, expected 107.
- After the fix: `npm test -w @cotraining/mobile -- features/auth/ components/CameraLivePill` — pass (7 suites, 65 tests).

### Phase 4: Docs

- `grep -n "nothing else in the app pads" apps/mobile/AGENTS.md` — empty.
- `git diff -U0 docs/DECISIONS.md` — two hunks, line 310 (decision 6) and 318-333 (decisions 14, 15), both inside `## W4 decisions` and before `## David's decisions`.

### Phase 5: Project-wide validation

- `npm run lint -w @cotraining/mobile` — pass (zero warnings).
- `npm run typecheck -w @cotraining/mobile` — pass.
- `npm test -w @cotraining/mobile` — pass: 39 suites, 485 tests, 0 failures.
- `node scripts/check.mjs` with the slice staged, first run — fail at `secret scan`: `google.test.ts:22 generic-assignment` (the mocked `tokenEndpoint` URL literal). Fixed inline (Step 5.4): the URL is joined, the way `opaque()` builds values.
- `node scripts/check.mjs`, second run — fail at `pytest` only: 1299 passed, 18 errors, all in `tests/db/` with `the database system is shutting down` on `127.0.0.1:4711`. Environmental: `docker ps` then showed `cotraining-postgres-1` up 47 seconds, restarted by another process during the run (another worktree of this repo shares the compose Postgres). Nothing under `services/` changed in this slice.
- `node scripts/check.mjs`, third run — **pass, exit 0: all 18 steps ok (--fast)**; pytest 1316 passed; mobile 39 suites, 485 tests.
- Round-1 controls: `npm test -w @cotraining/mobile -- features/auth/routes.test.tsx lib/auth/no-async-storage.test.ts` — pass (2 suites, 12 tests: flag off, dev route unreachable; no AsyncStorage tokens).
- Bounds: `git status --short` lists no path under `services/` or `infra/` and no `package.json` or `package-lock.json` change; `git grep -n "apps.googleusercontent.com" -- apps` shows only the synthetic `000000000000-synthetic` value, in tests. No cloud call, no remote, no `eas` command, no camera, push or realtime code.

### Manual verification (pending human)

- Google sign-in succeeds end to end on an iPhone with a real Google iOS client id, and the ID token carries the raw nonce — How to verify: David sets `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` for a dev-client build and signs in; the API accepts the token — Status: **pending human verification** (no client id exists; RT20, RT40).
- The pill does not cover the strip or the account bar on a Dynamic Island iPhone while live — How to verify: on a device with a synthetic live state, look at the top-left — Status: **pending human verification** (WP4 makes a live state reachable).
- The DECISIONS round-2 block reads correctly and names every task item — How to verify: read `docs/DECISIONS.md` W4 decisions 6, 14 and 15 — Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`; baseline 468 passed, 4 known failures |
| Step 1.1 | `[x]` | `google.test.ts` rewritten; red against the old adapter (4 of 11) |
| Step 1.2 | `[x]` | `google.ts` code exchange; test green |
| Step 1.3 | `[x]` | `google-library.test.ts`; broken-pattern control red, restored |
| Step 1.4 | `[x]` | `nonce.ts` header comment only |
| Step 2.1 | `[x]` | two `session.test.ts` cases; RT32 case red on unchanged code |
| Step 2.2 | `[x]` | `session.ts` `signingOut` flag with `finally` |
| Step 3.1 | `[x]` | `CameraLivePill.routes.test.tsx` per-route seed; 32 tests green with the modal guard |
| Step 3.2 | `[x]` | `TopChrome.test.tsx` live and idle cases; live red (59 vs 107) |
| Step 3.3 | `[x]` | `TopChrome.tsx` pill clearance while live |
| Step 4.1 | `[x]` | `apps/mobile/AGENTS.md` two rows |
| Step 4.2 | `[x]` | DECISIONS W4 decision 6 |
| Step 4.3 | `[x]` | DECISIONS W4 decisions 14 and 15 |
| Step 5.1 | `[x]` | lint, typecheck, mobile tests, `check.mjs` exit 0 with the slice staged |
| Step 5.2 | `[x]` | round-1 controls pass |
| Step 5.3 | `[x]` | bounds confirmed |
| Step 5.4 | `[x]` | secret-scan hit on a test URL literal fixed |
| Step 5.5 | `[x]` | one environmental pytest failure (shared Postgres restarted mid-run) recorded; rerun green, no step skipped |

## Additional or Deviating Changes

- The drift test reads `Google.js` through `require.resolve('expo-auth-session/package.json')` plus `build/providers/Google.js`, not `require.resolve('expo-auth-session/build/providers/Google.js')` as the plan wrote.
  - Reason: the package's `exports` map does not expose that subpath, so Jest could not resolve it; `package.json` is exported. Same approach as `components/modal-guard.test.ts`.
  - Trace: Step 1.3.
- The drift test's control was restored from a scratch copy checked with `cmp`, not with `git checkout --`.
  - Reason: the file is new and untracked, so git has no copy to restore.
  - Trace: Step 1.3; plan §Testing.
- The mocked `Google.discovery.tokenEndpoint` in `google.test.ts` is built with `join('/')`.
  - Reason: the repo secret scan's `generic-assignment` rule flagged the quoted URL after `tokenEndpoint:`; the repo convention is to build credential-shaped values so the scan sees no literal.
  - Trace: Step 1.1 / 5.4.
- Each route seed in `CameraLivePill.routes.test.tsx` also replaces `bootstrap` with a no-op and resolves `getMe` with the synthetic `me()`.
  - Reason: without the no-op, the root layout's bootstrap reads the mocked (empty) token store and overwrites the seeded state back to signed out. The plan named the no-op only for the welcome seeds.
  - Trace: Step 3.1.
- The adapter throws "Google sign-in request is not loaded" when `request` is null at sign-in.
  - Reason: the plan asks for a throw there and names no message; `promptAsync` itself throws first when the request has not loaded, so this guard only narrows the type.
  - Trace: Step 1.2.
- `delivery/<slug>/STATUS.json` was not touched: this worktree is the external repository and has no `delivery/` folder, and STAGE-INPUT lists `writes` as `**`, not that file by name.
  - Trace: out-of-band (agent procedure step 6).

## Blockers

- none. Every plan step is `[x]`; the only open items are the manual device checks under Validation, which wait for David.

## Release Summary

12 files: 10 modified and 1 added under `apps/mobile` and `docs/DECISIONS.md`, plus this log. Staged, not committed. No dependency, schema, `services/` or `infra/` change; no migration. On a device, Google sign-in still needs David's Google iOS client id (`EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`), and the first real sign-in is the check that Google puts the custom nonce in a code-flow ID token (RT20). If `expo-auth-session` is upgraded, `google-library.test.ts` turns red when the code-flow facts the adapter rests on change. Running `node scripts/check.mjs` while another worktree restarts the shared compose Postgres on 4711 fails the `tests/db/` suites with "the database system is shutting down"; rerun once that worktree is done.
