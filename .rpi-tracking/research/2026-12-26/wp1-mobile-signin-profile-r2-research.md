<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-mobile-signin-profile-r2 | agent: research:wp1-mobile-signin-profile-r2 -->
# Research: wp1-mobile-signin-profile-r2 (WP1 mobile sign-in and profile, round 2)

**Commit:** 37ee59e0a386a3a6802240798312c39518b2333a
**Branch:** run/wp1-mobile-signin-profile-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp1-mobile-signin-profile-r2)
**Date:** 2026-12-26

Round 2 of the W4 slice `wp1-mobile-signin-profile` (pipeline `cotraining`, decisions cotraining-D6 and D8, WAVE-PLAN change 9). The round-1 review (`.rpi-tracking/reviews/2026-12-22/wp1-mobile-signin-profile-review.md`) found one Critical (RT29: Google sign-in on iOS can never succeed) and one Major (RT30: its test models a result the real hook never returns). The task also lists RT24, RT4 and seven minors and asks me to check the four conflict merges of the rebase onto main. I read the installed `expo-auth-session` 58.0.21 source, the merged tree and the review, and ran the mobile checks in this worktree after `npm ci`. CLAUDE.md of the repository gave the commands; no code was changed.

Two results change the task's shape, so they come first:

1. RT24, RT4 and the seven minors are already fixed in the committed tree (HEAD 37ee59e). The review's "Re-review 2" says so and I confirmed each in code (Evidence, Codebase). Round 2 needs no new work on them except one narrow residual of RT24 (RT32).
2. The rebase left a real failure that nobody listed: `components/CameraLivePill.routes.test.tsx` fails 4 of its 18 cases on the merged tree (`/`, `/profile`, `/welcome/age`, `/welcome/dev` redirect to `/welcome`), because the shared route test renders every route signed out. Also the camera-live pill overlays the new TopChrome (latent until WP4).

## Scope and Success Criteria

- Scope in: RT29 and RT30 (Google adapter and its test); the residual of RT24 (RT32: a refresh that starts while sign-out awaits the logout call); the 4 failing route-level pill cases; TopChrome and the pill (safe-area claim); recording each minor left, with its reason, in the W4 DECISIONS section; docs that state the Google flow (DECISIONS W4 decision 6, `apps/mobile/AGENTS.md`, `nonce.ts` header).
- Scope out: `services/`, `infra/`; any API contract change (RT7 and RT33/RT45 name clearing, RT22/RT25 refresh grace window); a device run of Google sign-in (needs a Google iOS client id that does not exist, RT20/RT40); any `eas` command, camera, push or realtime code (D6).
- Assumptions:
  - The task's list of "open" majors and minors is stale; the review file and the code at HEAD are the authority (Evidence).
  - `npm ci` at the repo root is the install CLAUDE.md names; I ran it in this worktree (`node_modules` is untracked). I wrote nothing else outside `.rpi-tracking/research/`.
  - Google's iOS client accepts the authorization-code flow with a custom `nonce` and returns an ID token carrying it. The library passes `extraParams.nonce` through (`Google.js` GoogleAuthRequest constructor) and the exchange returns `id_token`; Google's side I did not verify against Google's documentation today. It stays a device check (RT20).
- Success criteria for this research:
  - The planner can write the adapter and its test without reading `expo-auth-session` again.
  - The approach to RT29 rests on the installed source, cited by file and line.
  - Every task-listed item has a disposition: fix, already fixed (with evidence), or leave (with reason).

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp1-mobile-signin-profile-r2 --term useGoogleSignIn --term exchangeCodeAsync --term wp1-mobile-signin-profile-r2 --repo <worktree>` exited 1 with 10 hits: the round-1 commits 37ee59e and e8843ec (pickaxe), the round-1 tracking files at HEAD (changes, plan, review) and the same files in the round-1 worktree `C:/dev/af-wt/wp1-mobile-signin-profile`. All are related: they are this slice's round 1, which this round reworks. `exchangeCodeAsync` appears only in the review's recommended action, not in code (`git grep exchangeCodeAsync -- apps` is empty). `git branch -a --list "*signin-profile*"` shows `run/wp1-mobile-signin-profile` (round 1) and this branch; no other branch or worktree holds a round-2 change.
- Task kind: change - STAGE-INPUT `taskKind`. It reworks a shipped feature; the Google path is a defect inside it, but the task is the slice's rework round, not a new bug report.
- Premise: CONFIRMED - the premises the work rests on hold: RT29 (`apps/mobile/lib/auth/providers/google.ts:25,31-35`: the hook's second element is dropped and the ID token is read from `promptAsync`'s result; `expo-auth-session` `build/providers/Google.js` picks `ResponseType.Code` off web and delivers `id_token` only in the hook's second element after `AccessTokenRequest`); RT30 (`google.test.ts:12,45`: second element `null`, `promptAsync` mocked with `params.id_token`). Two task sentences are contradicted by the code and are narrowed, not blocking: that RT24 and RT4 are open (signOut waits for the in-flight refresh at `session.ts:297-308`, with a test at `session.test.ts:308-327`; TopChrome pads by the top inset at `TopChrome.tsx:14-17`, tested at `TopChrome.test.tsx:35-55`), and that the seven minors are open (all seven checked, below). I treated these as scope-narrowing because the task itself says to record each item left with its reason; see Open Decisions 1.

## Research Questions

1. What does `expo-auth-session` 58.0.21 really deliver on iOS for Google, and where does the ID token appear?
2. Which adapter shape gets the ID token reliably, awaitably and without burning the one-time code?
3. How must the Google test double behave to model iOS, and what is the negative control?
4. Per task item (RT24, RT4, RT5, RT8, RT15, RT16, RT17, RT26, RT28): open or fixed at HEAD?
5. Do the four rebase merges read and work: `_layout.tsx`, `da.ts`, `en.ts`, `apps/mobile/AGENTS.md`? Does the pill pass its route-level test and the modal guard with the new routes?
6. Does TopChrome's safe-area claim hold with the pill present?
7. What is left of RT24 after the committed fix?

## Selected Approach

**Take the authorization code from `promptAsync`, turn the hook's auto-exchange off, and exchange it in the adapter with `exchangeCodeAsync`; read `idToken` from that response, and treat an empty or missing one as an error.**

**Rationale:** On iOS the hook builds a code-flow request: `useIdTokenAuthRequest` passes `responseType: undefined` off web (`Google.js` 89-94), and `useAuthRequest` then returns `ResponseType.Code` for any installed app (lines 131-133). `promptAsync` resolves with the raw result, `{ type: 'success', params: { code, state } }`, and the ID token only exists in the hook's second element, which an effect fills after its own `AccessTokenRequest` (lines 185-231). That effect has no `.catch` (the `.then` at line 209), so a failed exchange leaves the response unset forever, and the response state is shared across attempts, so a bridge that waits for it can hang or read a previous attempt's token. The hook documents an override, `shouldAutoExchangeCode` (`Google.d.ts:38`; read at lines 185-190). Setting it `false` makes the hook stop exchanging, so the adapter can run exactly one exchange (the code is single-use) in the promise chain that `signIn()` already is: `exchangeCodeAsync({ clientId: request.clientId, redirectUri: request.redirectUri, code, extraParams: { code_verifier: request.codeVerifier } }, Google.discovery)`. Cancel and dismiss keep their mapping; a thrown exchange error propagates exactly as any other failure does (`WelcomeScreen.tsx:34` catches and shows the unknown-failure message).

**Pattern reference:** the adapter's existing shape at `apps/mobile/lib/auth/providers/google.ts:23-39`; the exchange parameters mirror the library's own at `Google.js` lines 198-207 (`clientId`, `redirectUri`, `scopes`, `code`, `code_verifier`). The test style mirrors `apple.test.ts` and `google.test.ts` (mocked module plus `renderHook`).

**Implementation impact (preview, not a plan):**

- `apps/mobile/lib/auth/providers/google.ts`: config gains `shouldAutoExchangeCode: false`; `signIn` runs the exchange after a `success` with a `code`; empty `idToken` throws; `request` joins the callback's dependencies; header comment says code flow.
- `apps/mobile/lib/auth/providers/google.test.ts`: rewritten; the mock behaves like the real hook on iOS (success result with `params.code`, no `id_token`); mocks `exchangeCodeAsync`; cases: ID token returned, exchange returns no token or an empty one, exchange rejects, `cancel` and `dismiss` do not exchange, hook config asserts `shouldAutoExchangeCode: false` and the nonce, exchange receives the request's redirect URI and code verifier. Negative control: run the new test against the old adapter and record the red run (the old adapter throws "Google returned no ID token" in the success case); restore with `git checkout --`. An optional drift test reads the installed `Google.js` and pins the three facts the adapter rests on (the code response type for installed apps, `shouldAutoExchangeCode`, the `code_verifier` extra param), in the style of `components/modal-guard.test.ts`.
- `apps/mobile/lib/auth/session.ts` and `session.test.ts` (RT32, the residual of RT24): a `signingOut` flag that `refresh` refuses while it is set, cleared when sign-out ends; a test that starts a refresh while `deps.api.signOut` is pending and shows no pair is saved (red first without the flag). Optionally RT35 (`signedOut` sets the state even when the Keychain delete throws).
- `apps/mobile/components/CameraLivePill.routes.test.tsx`: seed the session per route (tokens and `getMe` mocked for signed-in routes; `age-needed` for `/welcome/age`; the dev flag for `/welcome/dev`), the pattern `features/auth/routes.test.tsx:38-90,104-140` already uses, keeping the file-system enumeration so a later route is still covered (default: signed in).
- `apps/mobile/features/auth/TopChrome.tsx` and its test: reserve `PILL_CLEARANCE` under the inset while the live store says a session is live (Open Decisions 3).
- `apps/mobile/lib/auth/nonce.ts` header and `docs/DECISIONS.md` W4 section: Google decision 6 corrected to the code flow; RT3/RT31 disposition; a round-2 block listing each item fixed, already fixed or left, with its reason; `apps/mobile/AGENTS.md` sentence on TopChrome.
- `docs/RELEASE-IOS.md`: only if the plan keeps a statement about Google's flow (it states none today; lines 97 and 105 describe the client id only).

## Evidence

### Codebase

(anchored at 37ee59e)

- `apps/mobile/lib/auth/providers/google.ts:25-28` - `const [request, , promptAsync] = Google.useIdTokenAuthRequest({ iosClientId, extraParams: { nonce } })`: the second tuple element is discarded.
- `apps/mobile/lib/auth/providers/google.ts:30-37` - `signIn` awaits `promptAsync()`, maps `cancel`/`dismiss` to `cancelled`, throws on a non-success type, reads `result.params.id_token`, throws "Google returned no ID token" when absent.
- `apps/mobile/lib/auth/providers/google.test.ts:11-13` - the hook is mocked as `[{ loaded: true }, null, mockPrompt]`; `:45` - `mockPrompt` resolves `{ type: 'success', params: { id_token } }`, which the real hook never returns on iOS.
- `node_modules/expo-auth-session/package.json` - version 58.0.21 (read in the round-1 worktree `C:/dev/af-wt/wp1-mobile-signin-profile/node_modules`, same lockfile; `package-lock.json:25` pins `~58.0.21`).
- `node_modules/expo-auth-session/build/providers/Google.js` (244 lines): `useIdTokenAuthRequest` calls `useAuthRequest` with `responseType: !config.clientSecret && Platform.OS === 'web' ? ResponseType.IdToken : undefined`, so off web it is `undefined`; `useAuthRequest` resolves `responseType` to `ResponseType.Code` for installed apps ("You can only use `response_token=code` on installed apps"). The second tuple element is `fullResult`: with a `code` and no `authentication` (`shouldAutoExchangeCode`), an effect runs `new AccessTokenRequest({ clientId, clientSecret, redirectUri, scopes, code, extraParams: { code_verifier: request?.codeVerifier } }).performAsync(discovery).then(...)` and sets `params.id_token: authentication?.idToken || ''` (so an empty string, not undefined, when Google returns no token). The `.then` has no `.catch`. `config.shouldAutoExchangeCode`, when defined, overrides the check (`useMemo` before the effect). `GoogleAuthRequest` keeps `extraParams.nonce` in the request (constructor merges `extraParams`); its `nonce` auto-generation applies only to `ResponseType.IdToken`.
- `node_modules/expo-auth-session/build/providers/Google.d.ts:6` exports `discovery`; `:38` declares `shouldAutoExchangeCode?: boolean`; `:68-71` types `useIdTokenAuthRequest` as `[request, AuthSessionResult | null, promptAsync]`.
- `node_modules/expo-auth-session/build/AuthRequestHooks.js` (`useAuthRequestResult`): `promptAsync` resolves with the raw `request.promptAsync` result and stores it with `setResult`; it throws if the request has not loaded.
- `node_modules/expo-auth-session/build/AuthRequest.d.ts:35,38,42` - `codeVerifier?`, `readonly clientId`, `readonly redirectUri` on the request; `build/TokenRequest.d.ts:147` - `exchangeCodeAsync(config, discovery)` returns a `TokenResponse` with `idToken` (`TokenRequest.js:57,70,193`); `build/index.d.ts:7` re-exports it from the package root.
- `apps/mobile/lib/auth/session.ts:297-308` - `signOut` bumps `generation`, loops `while (inflight !== null) await inflight.catch(...)`, loads, calls `deps.api.signOut`, then `signedOut(null)`; `:259-277` `refresh` checks `generation` after the load (`:264`) and after the API answers (`:268`). `:130-133` `signedOut` clears the Keychain before it sets the state.
- `apps/mobile/lib/auth/session.test.ts:308-327` - "sign-out waits for a refresh in flight, which then stores nothing" (RT24's test, present).
- `apps/mobile/features/auth/TopChrome.tsx:13-22` - `paddingTop: insets.top`, strip colour while the dev flag is on; `TopChrome.test.tsx:35-55` three cases at inset 59; `app/_layout.tsx:36` mounts it before the stack and `:60-61` mounts `LiveAnnouncer` and `CameraLivePill` after the content.
- RT5 fixed: `features/auth/WelcomeScreen.tsx:66,112` (Google disabled on `locked`, passed `busy !== null`). RT8 fixed: `docs/RELEASE-IOS.md:81-83` (flag set on expo.dev, never in `eas.json`, names the failing test). RT15 fixed: `lib/auth/no-async-storage.test.ts:76,88` spreads `defaultDeps`. RT16 fixed: `session.test.ts:150,160` (margin edge). RT17 fixed: `features/profile/ProfileScreen.test.tsx:45,57` (name save, blank name). RT26 fixed: `app/_layout.tsx:32,48` (dev route guard is `devSignInEnabled() && signedOut`), `features/auth/routes.test.tsx:117-128`. RT28 fixed: `grep -rn "signInApple\|signInGoogle" apps/mobile/lib apps/mobile/features apps/mobile/app` finds nothing.
- `apps/mobile/components/CameraLivePill.tsx:31-62` - the pill is `position: 'absolute'`, `top: insets.top + PILL_OFFSET`, `left: insets.left + space[3]`, `minHeight: PILL_RESERVE`, `zIndex: Z_PILL`, `pointerEvents="none"`. `components/metrics.ts:11-18` - `PILL_RESERVE` 44, `PILL_OFFSET` `space[1]`, `PILL_CLEARANCE` their sum. `components/ScreenHeader.tsx:31` pads by `insets.top + PILL_CLEARANCE`. `TopChrome.tsx` reserves no `PILL_CLEARANCE` and `AccountBar.tsx:23-30` pads by `theme.space.l`.
- No screen under `features/` uses `ScreenHeader` today (`grep -rn ScreenHeader apps/mobile --include=*.tsx` hits only its own file and tests), so no inset is counted twice yet.
- `apps/mobile/AGENTS.md` (layout table, `features/auth/` row): "TopChrome (the top safe-area inset under the status bar, then the strip and the account bar; nothing else in the app pads for the status bar)". `ScreenHeader` and `CameraLivePill` also read `insets.top` (above), so the sentence is wrong as written once a screen uses `ScreenHeader`.
- `docs/DECISIONS.md:301-317` W4 decisions; decision 6 reads "Google through `expo-auth-session`'s ID-token request (`Google.useIdTokenAuthRequest` …)" and carries no word on the code exchange.
- `apps/mobile/lib/auth/nonce.ts:1` - header says "a random raw nonce per attempt"; `google.ts:24` creates it once per hook mount (`useState(rawNonce)`), `useLoadedAuthRequest` rebuilds the request only when `extraParams` changes (`AuthRequestHooks.js` effect deps), so a retry reuses the same nonce and request (RT3/RT31).
- Merge check of the four rebase conflicts, by reading and running: `app/_layout.tsx:19-66` reads as intended (providers, TopChrome, stack with four guards, loading overlay inside the content view, then LiveAnnouncer and CameraLivePill at the root). `da.ts`/`en.ts` both key groups present; the key-set test passes. `apps/mobile/AGENTS.md` has both overviews and one layout table; no conflict markers anywhere in `apps/mobile` (`grep -rn "<<<<<<<\|>>>>>>>" apps/mobile` empty). Lint (`eslint . --max-warnings 0`) and typecheck (`tsc --noEmit`) pass on the merged tree.
- Test run on the merged tree, `npm test -w @cotraining/mobile` after `npm ci` (2026-12-26): 38 suites, 468 passed, 4 failed, all in `components/CameraLivePill.routes.test.tsx`: `/`, `/profile`, `/welcome/age`, `/welcome/dev` "Expected … Received: /welcome" at `:103`. The pill itself is mounted (the `/welcome` case passes), and `modal-guard.test.ts` passes with the new routes. Cause: the root layout's guards (`app/_layout.tsx:36-52`) send a signed-out session to `/welcome`; the route test never sets a session, and `features/auth/routes.test.tsx` shows the setup that does (`mockTokens`, `me` mock, `useSession.setState`).

### External

- Installed package source and types, read 2026-12-26 (no web fetch; nothing outside the repository's lockfile): `expo-auth-session` 58.0.21 as cited above.
- Not verified today: Google's server behaviour for `nonce` in the code flow and ID-token contents (stays RT20, a device check with a real client id).

### Conventions Observed

- A provider adapter is a hook returning `{ ready, signIn }` with `ProviderResult` kinds `credential` and `cancelled`; thrown errors become the unknown-failure notice - `providers/apple.ts`, `providers/google.ts:23-39`, `WelcomeScreen.tsx:34`.
- Route-level tests live in `components/` or `features/`, never `app/`, and seed the session with mocked token store and `getMe` - `features/auth/routes.test.tsx:15-60,104-140`, `apps/mobile/AGENTS.md` Conventions.
- A guard test reads installed library source to pin an assumption - `components/modal-guard.test.ts` (drift test against the installed router).
- Negative controls are run red first and recorded in DECISIONS - `docs/DECISIONS.md` W3 decision 12, W4 decision 8.
- Credential-shaped test values come from `opaque()` - `lib/testing/fixtures`.

## Alternatives Evaluated

### Alternative A: Bridge the hook's second element

- Summary: keep the hook's auto-exchange, read `response` in an effect and resolve the pending `signIn()` from it.
- Pros: no direct `exchangeCodeAsync` call; the code stays inside the library.
- Cons: a promise bridged from an effect; the response state survives across attempts, so a retry can read the previous attempt's token unless matched by code; `Google.js`'s exchange has no `.catch`, so a failed exchange leaves `signIn()` pending forever and needs a timeout; harder to test without simulating the hook's effects.
- Rejected because: the missing `.catch` and the shared state (both in `Google.js`, cited above) make hangs and stale tokens possible, and the direct exchange is a plain awaited call.

### Alternative B: Call `exchangeCodeAsync` and leave the hook's auto-exchange on

- Summary: the same as the selected approach without `shouldAutoExchangeCode: false`.
- Pros: one fewer config key.
- Cons: two exchanges of one single-use code race; the second fails with `invalid_grant`, or the first does.
- Rejected because: the code is single-use (OAuth authorization code), and the override is documented in `Google.d.ts:38`.

### Alternative C: Force an implicit ID-token flow (`responseType: IdToken`)

- Summary: pass `responseType: ResponseType.IdToken` through `useAuthRequest`, so `promptAsync` carries the token.
- Pros: the adapter barely changes.
- Cons: Google's iOS OAuth clients are installed-app clients; whether they accept the implicit flow is the unanswered RT20 and I could not verify it; `GoogleAuthRequest` disables PKCE there (`Google.js` constructor).
- Rejected because: it rests on an unverifiable server behaviour, where the code flow is what the library does by default for installed apps (`Google.js` `isInstalledApp`).

### Alternative D: A native Google sign-in module

- Summary: replace the adapter behind the same port.
- Pros: the supported route; the hook's provider is marked deprecated upstream (decision 6).
- Cons: adds a native dependency and a dev-client rebuild; out of scope for a rework round and a David decision.
- Rejected because: file ownership and D6 scope; decision 6 already keeps the seam for it.

### Alternative E (for RT32): Bump the generation again after the logout call

- Summary: bump `generation` once more after `deps.api.signOut`, so a refresh started during the call fails its checks.
- Pros: no new variable.
- Cons: the refresh that started during the call has already read the stored pair and may have sent the refresh request; the flag stops it before it starts.
- Rejected because: the `signingOut` flag closes the window before any request leaves.

## Open Decisions for the User

1. Round-2 scope - the task lists RT24, RT4 and seven minors as open; they are fixed at HEAD (Evidence). Recommendation: do not redo them. Verify with the existing tests, add only the RT32 residual, and write each as "already fixed in round 1, verified in round 2" in the DECISIONS block. Alternative: redo them anyway (no value; risk of churn).
2. The raw nonce, per mount or per attempt (RT3, RT31) - options: (a) keep one per hook mount and correct the `nonce.ts` header and say so in decision 6; (b) renew it after each non-cancelled attempt, which rebuilds the request and keeps the button disabled until it reloads. Recommendation: (a). The API keeps no nonce state (`google.ts` comment, review RT3), so a retry gains nothing, and the PKCE `code_verifier` is per request.
3. The live pill and TopChrome - while a session is live the pill sits at `insets.top + PILL_OFFSET`, 44 pt high, over TopChrome's strip and account bar. Options: (a) `TopChrome` reserves `PILL_CLEARANCE` while the live store is live, with a test; (b) leave it, record it for WP4 where the live screens are built. Recommendation: (a), small and keeps AC-4.11's "never covered" true now. Either way the root TopChrome plus `ScreenHeader` would count the inset twice once a screen uses `ScreenHeader`; I leave that to the slice that first does, and record it.
4. The RT35 fix (`signedOut` sets state even when the Keychain delete throws) and RT10 (orphaned refresh token) - recommendation: fix RT35 in the same `session.ts` edit (one try/finally and a test); leave RT10, RT11, RT12, RT41, RT43, RT44 as notes with reasons (rare, device-dependent or beyond this file ownership).
5. Contract-change items (RT7/RT33/RT45 clearing a name; RT22/RT25 refresh grace window) stay deferred; access-blocked ones (RT20, RT40) stay for a device with a Google client id.

## Potential Next Research

- A device check of Google sign-in end to end (browser round trip, the `oauthredirect` deep link possibly hitting an unmatched expo-router route, nonce in the ID token) - Reason: mocked tests cannot prove it. Reference: RT20, RT40.
- Whether a native Google module should replace the deprecated hook - Reason: upstream deprecation. Reference: W4 decision 6.
- A mechanical W18 guard that refuses a build carrying the dev flag - Reason: the off rule rests on deleting an expo.dev variable. Reference: RT36.
- The `DEPLOY.md` and `services/api/AGENTS.md` sentence about the dev sign-in - Reason: stale, outside this slice's file ownership. Reference: RT21, RT37, W4 decision 12.
- TopChrome versus `ScreenHeader` inset ownership when the first screen adopts `ScreenHeader` - Reason: the inset would be taken twice. Reference: `ScreenHeader.tsx:31`, `TopChrome.tsx:14`.
