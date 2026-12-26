<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: review:wp1-mobile-signin-profile -->
# Review: wp1-mobile-signin-profile (WP1 mobile: sign-in, 16+, profile, secure tokens, D8 dev sign-in)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp1-mobile-signin-profile-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp1-mobile-signin-profile-changes.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp1-mobile-signin-profile-research.md`
**Reviewed at commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563 (the slice is staged, uncommitted, on branch run/wp1-mobile-signin-profile of the external repository cotraining)
**Review date:** 2026-12-22 (run date; round 1 and round 2 reviewed 2026-12-26)

## Overall Status

⚠️ Needs Rework

- Critical: 1
- Major: 1
- Minor: 0

Round 2. Rework 2 closed all nine round-1 findings, and I checked each fix against the code (see Re-review 2). The round-2 team found a new defect, and I confirmed it in the library source. On iOS, Google sign-in can never succeed. `expo-auth-session` 58.0.21 runs `useIdTokenAuthRequest` as an authorization-code flow on native platforms. So the result `promptAsync` resolves with carries a `code` and no `id_token`, and `google.ts` throws "Google returned no ID token" on every attempt. The unit test hides this because it mocks a result the real hook never returns on iOS. Google is not configured today, so the build works and says Google is not set up. But the task asks for Google sign-in behind its configuration, and that path is broken. The fix is one small file and its test, so this goes to a short rework round.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- **F-C1 (RT29):** Google sign-in on iOS always fails with no ID token. `apps/mobile/lib/auth/providers/google.ts:34` reads `result.params.id_token` from the result `promptAsync` resolves with (line 31), and line 25 throws away the hook's second tuple element. The member cited line 140, but the file has 40 lines; the defect is at lines 25 and 31 to 35. Confidence: 100/100
  - Why: check 1 (the task's Google sign-in requirement) and the zero-context reviewer's BLOCK, which I re-verified against the installed library. In `node_modules/expo-auth-session/build/providers/Google.js`, `useIdTokenAuthRequest` requests `ResponseType.IdToken` only when `Platform.OS === 'web'`, and passes `undefined` otherwise. `useAuthRequest` then picks `ResponseType.Code` for an installed app. The ID token arrives only in `fullResult`, the hook's second return value, which the hook fills after it exchanges the code (`AccessTokenRequest` with the PKCE `code_verifier`, `params.id_token: authentication?.idToken`). `promptAsync` resolves with the raw `result`, which has `params.code` and no `id_token`. So line 35 throws, `WelcomeScreen` reports an unknown failure, and no configured iOS build can sign in with Google. The nonce still reaches Google: `extraParams.nonce` passes through `GoogleAuthRequest` in the code flow as well, so the exchanged ID token carries the raw nonce the API compares (second opinion A, RT38).
  - Recommended action: `/rpi-implement` rework. Take the ID token from the code exchange. One way is to read the hook's second element (`response`) in an effect and resolve the pending `signIn()` promise from it. Another is to call `exchangeCodeAsync` after a `success` with `request.codeVerifier` and the request's redirect URI, then read `idToken` from what it returns. A success with no ID token should still be an error. This is also the moment to make the raw nonce per attempt, as the `nonce.ts` header promises (RT3, RT31): for example, rebuild the request per attempt, or keep the per-mount nonce and correct the header. Keep the cancel and dismiss mapping.

### Major

- **F-M3 (RT30):** the Google adapter test models a result the real hook never returns on iOS. `apps/mobile/lib/auth/providers/google.test.ts:45` mocks `promptAsync` resolving with `params.id_token`, and line 12 mocks the hook's second element as `null`, so the test passes while F-C1 stands. Confidence: 95/100
  - Why: check 4 (the validation covers the path, but against a wrong double) and the zero-context reviewer. The mock does not match `Google.js` `useAuthRequest`, as F-C1 shows.
  - Recommended action: in the same rework, model the native code flow. `promptAsync` should resolve with `{ type: 'success', params: { code } }`, and the ID token should come from the exchange (the mocked `response` element, or a mocked `exchangeCodeAsync`). Add a case where the exchange returns no ID token and the adapter throws. Run the new test red first against the current adapter, which reads `result.params.id_token`.

### Minor

None open. The seven round-1 minors are fixed (Re-review 2).

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), so fidelity ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 834.5, pinned always) ran and found nothing in round 2; security dropped (score 0, no critical path). The security lens was not picked because no critical path matched, so I covered secrets and token handling myself under check 3: the diff holds no secret, `token-store.ts:20` keeps tokens in the Keychain only, device-only, and `no-async-storage.test.ts` now exercises the production wiring.
Findings log: written

Round 1 rows RT1 to RT28 are kept as written; only their statuses changed. RT4, RT5, RT8, RT15, RT16, RT17, RT24, RT26 and RT28 are now `fixed`: I checked each fix against the code in round 2. RT9 shared RT24's defect and stays a confirmed note. Round 2 adds RT29 to RT47. I fact-checked every second-opinion claim against the cited code. Where a member cited a line that does not exist or holds other code (google.ts:140, ProfileScreen.tsx:328 and :331, app.config.ts:94), the row cites the line that holds the code. One member raised a BLOCK (RT29), and I confirmed it against the library source. A finding that repeats a round-1 row takes that row's status and severity, so one defect is never counted twice.

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/auth/token-store.ts:38 | A missing or invalid stored expiry reads as 0, so the next call refreshes first; safe and intended
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:165 | The welcome route is open while loading, so it sits under the loading overlay at startup; a harmless flash the plan did not specify
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/providers/google.ts:24 | Google raw nonce is one per hook mount, reused on retry; documented deviation, API keeps no nonce state; nonce.ts header still says per attempt
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/auth/DevSignInBanner.tsx:13 | The test sign-in strip and account bar have no safe-area inset, so on notched iPhones the W18 strip text sits under the status bar
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/auth/WelcomeScreen.tsx:57 | Google button stays enabled while Apple sign-in is busy, so two provider sign-ins can run at once over one busy and failure state
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/profile/ProfileScreen.tsx:37 | Any 422 on save is shown as an unknown timezone and resets the timezone field, also when only the name changed
- RT7 | SUGGEST | deferred | contract-change | af-reviewer | zero-context | apps/mobile/features/profile/ProfileScreen.tsx:47 | A display name cannot be cleared; MePatch treats null as unchanged, so clearing needs an API contract decision
- RT8 | SUGGEST | fixed | - | af-reviewer | zero-context | docs/RELEASE-IOS.md:81 | Step 11 says to add the dev flag to the production profile, which makes the eas.json profile test fail; the doc does not say so
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:253 | A refresh in flight during sign-out writes the rotated pair back after the clear; same defect as RT24
- RT10 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/token-store.ts:36 | Refresh token is written first; an interrupted first save leaves an orphaned refresh token that is never used or cleared
- RT11 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:192 | Bootstrap sets a network or unavailable notice while signed in, but only the welcome screen renders notices
- RT12 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/token-store.ts:20 | iOS Keychain items survive an uninstall, so a reinstall resumes the old session; a first-launch clear is the usual guard
- RT13 | NOTE | confirmed | - | af-reviewer | zero-context | package-lock.json:11059 | expo-auth-session nests expo-linking 58.0.18 beside the root 58.0.17; expo-doctor or a dedupe would confirm autolinking is fine
- RT14 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/providers/google.ts:15 | On Android Google reports not-configured rather than unavailable; Android is out of scope in the plan
- RT15 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/lib/auth/no-async-storage.test.ts:92 | Runtime part rebuilds the token wiring instead of using defaultDeps tokens, so a plaintext store wired in session defaults would pass
- RT16 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/lib/auth/session.test.ts:141 | Only an expired token is tested; the 30 second expiry margin has no test at its edge
- RT17 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/profile/ProfileScreen.test.tsx:35 | Save is tested only for the timezone; the display-name patch path is untested
- RT18 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/auth/no-async-storage.test.ts:105 | The recorded red run for negative control 2 exercised only the source scan; the runtime spy was never shown to fail alone
- RT19 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/auth/routes.test.tsx:61 | Negative control 1 is sound: real layout and routes, three flag values, red first with the guard forced open
- RT20 | SUGGEST | deferred | access-blocked | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/providers/google.ts:36 | Whether Google iOS clients accept the implicit id_token flow and the custom nonce needs a real device with a client id
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DEPLOY.md:41 | DEPLOY.md still says the app has no dev sign-in screen; outside this slice, recorded as W4 decision 12
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/session.ts:251 | A refresh whose answer is lost leaves the spent token stored; the next refresh revokes the family; an accepted edge of no-grace rotation
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/session.ts:177 | A Keychain read failure at bootstrap reads as signed out without clearing, so the next launch recovers
- RT24 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/session.ts:280 | signOut clears without waiting for an in-flight refresh, which then saves a fresh pair after sign-out
- RT25 | SUGGEST | deferred | contract-change | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/session.ts:251 | Lost refresh answers force a sign-in under no-grace rotation; W4 decision 3 records the hazard class, closing it is an API grace window
- RT26 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/app/_layout.tsx:171 | The dev sign-in route is also open in the age-needed state while a credential is pending; narrow the guard to signed-out
- RT27 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/capability.ts:40 | necessity: capability report unused outside tests; dismissed, the task names the report and plan decision 3 builds it unsent
- RT28 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/api/auth.ts:44 | necessity: signInApple and signInGoogle duplicate signInWithProviderToken and no non-test code calls them
- RT29 | BLOCK | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/providers/google.ts:34 | On iOS the Google hook runs the code flow, so the promptAsync result has a code and no id_token and Google sign-in always fails; the token is in the hook response
- RT30 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/providers/google.test.ts:45 | The Google test mocks promptAsync returning an id_token, which the real hook never does on iOS, so it passes while the adapter is broken
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/providers/google.ts:24 | The raw nonce is fixed per mount and reused on a retry; same item as RT3, lowered to its NOTE; worth settling in the RT29 rework
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:261 | A refresh started by a 401 while signOut awaits logout takes the new generation and can save a pair after the clear; narrow window
- RT33 | SUGGEST | deferred | contract-change | af-reviewer | zero-context | apps/mobile/features/profile/ProfileScreen.tsx:47 | An emptied display name is dropped from the patch, so a name cannot be cleared; same item as RT7, an API contract decision
- RT34 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/profile/ProfileScreen.tsx:37 | Every 422 on save is shown as an unknown timezone and resets the timezone field; same item as RT6
- RT35 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:130 | signedOut clears the Keychain before it sets the state, so a throwing delete leaves the status signed in and signOut rejecting
- RT36 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app.config.ts:81 | necessity: strict mode allows the dev flag in any profile; by D8 a TestFlight production build may carry it, so W18 stays a manual step
- RT37 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DEPLOY.md:41 | DEPLOY.md still says the app has no dev sign-in screen; same item as RT21, outside the slice file ownership, W4 decision 12
- RT38 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/providers/google.ts:27 | A caller nonce in extraParams reaches Google through GoogleAuthRequest, so the exchanged ID token carries the raw nonce the API compares
- RT39 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/app.config.ts:40 | The entitlement strip runs as a mod after the plugins; introspect runs proved it, a first EAS build without the Apple flag should confirm
- RT40 | NOTE | deferred | access-blocked | af-crosscheck | second-opinion-a | apps/mobile/app/_layout.tsx:46 | The Google oauthredirect deep link may hit an unmatched expo-router route on return; needs a device with a Google client id
- RT41 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/token-store.ts:20 | Device-only, when-unlocked Keychain reads fail while the phone is locked; later background work such as WP7 push must not assume a token
- RT42 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/capability.ts:40 | necessity: the device report and device calls are unused until WP7; dismissed as RT27, the task names the report
- RT43 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/session.ts:201 | The bootstrap catch reads a refresh overtaken by sign-out as not ready and sets signed in; unreachable from the UI while loading
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/session.ts:161 | A Keychain save that throws after the API issued a pair reads as an unknown failure and orphans the server-side pair
- RT45 | NOTE | deferred | contract-change | af-crosscheck | second-opinion-b | apps/mobile/features/profile/ProfileScreen.tsx:47 | A display name can never be cleared because empty is skipped and null means unchanged; same item as RT7
- RT46 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/RELEASE-IOS.md:81 | The dev flag is turned on as an expo.dev environment variable, never in eas.json; within the task, which asked only that the route be recorded
- RT47 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:48 | The dev route guard is signed out or loading only, stricter than the plan wording; a documented rework change, not a defect

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence under 50 is omitted.)

- Any 422 on profile save is treated as a timezone error (RT6, RT34) — `apps/mobile/features/profile/ProfileScreen.tsx:37` — Confidence: 60/100 — the display name is capped at 50 characters client side and MePatch sets no length, so a name-only 422 is rare.
- Keychain survives reinstall (RT12) — `apps/mobile/lib/auth/token-store.ts:20` — Confidence: 70/100 — real iOS behaviour; whether a reinstall resuming the session is unwanted is a product call.
- Nested expo-linking copy (RT13) — `package-lock.json:11059` — Confidence: 55/100 — not shown to break autolinking; `npm run export:ios` bundled cleanly.
- A refresh started during the logout call can save after the clear (RT32) — `apps/mobile/lib/auth/session.ts:261` — Confidence: 60/100 — the code allows it: the generation was bumped before the wait, so a refresh that starts while `deps.api.signOut` is awaited captures the new generation and passes both checks. It needs a second call that gets a 401 within that window, and the server revokes the family on logout, so only the 15-minute access token outlives it. A cheap fix while the rework is open: a `signingOut` flag that `refresh` refuses while it is set.
- A throwing Keychain delete leaves sign-out stuck (RT35) — `apps/mobile/lib/auth/session.ts:130` — Confidence: 55/100 — real in the code; SecureStore delete failures are rare.

## Documented Deviations (not findings)

- The Apple entitlement strip is registered on the config, not in `plugins` — Rationale: a function plugin fails `tsc`; introspect runs prove the strip (changes log, Additional or Deviating Changes).
- `expo-secure-store` and `expo-web-browser` plugins added — Rationale: `npx expo install` asked for them; no camera, push or photo permission results.
- `lib/testing/fixtures.ts` and `features/auth/ui.tsx` added beyond the plan's file list — Rationale: shared test helpers and controls inside the slice's ownership.
- One Google nonce per mounted hook (RT3) — Rationale: the request is built with the nonce at load; a new visit gets a new nonce.
- Outcomes instead of throws in the session, and refresh before a call within 30 seconds of expiry — Rationale: screens map kinds to copy; the stored expiry exists for it.
- RELEASE-IOS test sign-in is step 11, not inserted after step 9 — Rationale: no renumbering.
- STATUS.json not written — Rationale: the external repository has no delivery folder and the task forbids platform edits.
- Rework 2: `features/auth/TopChrome.tsx` and its test are new, and the dev flag is set on expo.dev, never in `eas.json` — Rationale: changes log, Rework 2 (F-M2, F-m2).

Research fidelity: the research commit equals the review commit (e4b5a90), so the citations have not drifted. I spot-checked the selected approach and pattern references in round 1, and round 2 changes none of them. Research and plan selected `expo-auth-session`'s Google ID-token request (W4 decision 6). F-C1 is not a deviation from that choice. The adapter misuses the hook's native contract.

## Outstanding (not findings)

- Manual: an unconfigured TestFlight build shows the Apple and Google not-set-up messages and does not crash — pending David's own build and install.
- Manual: a TestFlight build with the dev flag on signs a synthetic @example.test tester in and shows the strip below the status bar — pending David, per RELEASE-IOS step 11.
- Manual: Apple sign-in on a device once the capability is enabled — pending David.
- Manual: Google sign-in on a device once a Google iOS client id exists, after F-C1 is fixed (RT20, RT40) — pending David.
- Manual: David reads the W18 off rule in docs/DECISIONS.md W4 decision 8 and RELEASE-IOS step 11.

## Validation Re-run (if performed)

Round 1:

- `npm run lint -w @cotraining/mobile` — pass.
- `npm run typecheck -w @cotraining/mobile` — pass.
- `npm test -w @cotraining/mobile` — pass, 27 suites, 361 of 361.
- `node scripts/check.mjs` (slice staged), runs 1 and 2 — fail at the pytest step only (the local Postgres went down mid-run, in a service this slice does not touch); `node scripts/check.mjs --keep-going`, run 3 — pass, 18 of 18.

Round 2:

- `npm run typecheck -w @cotraining/mobile` — pass.
- `npm run lint -w @cotraining/mobile` (`--max-warnings 0`) — pass.
- `npm test -w @cotraining/mobile` — pass, 28 suites, 371 of 371. It passes with F-C1 present, which is F-M3.
- I did not re-run `node scripts/check.mjs`. The changes log records exit 0 for rework 2 (18 of 18, 371 mobile tests), and my mobile runs agree with it.

## Re-review 2

Each round-1 finding checked against the reworked code:

- F-M1 (RT24): `session.ts:297` to `307` bumps `generation`, waits while `inflight` is set, then loads, logs out and clears. `refresh` checks the generation after its load (line 264) and after the API answers (line 268), and never saves when it changed. Fixed. A narrower window remains (RT32, a note).
- F-M2 (RT4): `features/auth/TopChrome.tsx:14` to `17` pads by `useSafeAreaInsets().top` and holds the strip and the account bar. `_layout.tsx:35` places it. Fixed. A device check is still pending.
- F-m1 (RT5): `WelcomeScreen.tsx:66` disables Google on `locked`, and line 112 passes `busy !== null`. Fixed.
- F-m2 (RT8): `docs/RELEASE-IOS.md:81` sets the flag on expo.dev, says why not in `eas.json`, and names the failing guard. Fixed.
- F-m3 (RT15): `no-async-storage.test.ts:88` spreads `defaultDeps`. Fixed.
- F-m4 (RT16): `session.test.ts:151` and `:161` test the margin at 30000 and 30001 ms. Fixed.
- F-m5 (RT17): `ProfileScreen.test.tsx:45` and `:57` test a trimmed name save and a blank name. Fixed.
- F-m6 (RT26): `_layout.tsx:48` guards on `signedOut` (signed-out or loading), and `routes.test.tsx:117` covers age-needed. Fixed.
- F-m7 (RT28): `lib/api/auth.ts` no longer exports `signInApple` or `signInGoogle`. Fixed.

New in round 2: F-C1 (RT29) and F-M3 (RT30), above.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

Round 1 had two causes, both in the session and layout code: sign-out raced an in-flight refresh (F-M1), and the top chrome sat under the iOS status bar (F-M2), plus seven minors. Rework 2 fixed all of them. Round 2 has a different cause: the Google adapter misreads `expo-auth-session`'s native contract (F-C1), and its test's double copies the same wrong model (F-M3). The defect was in the round-1 tree too. Round 1 deferred RT20 as access-blocked on the belief that the hook ran an implicit ID-token flow that only a device could test. The installed library source answers the question without a device: it is a code flow. So the causes are not the same, and round 2's cause was reachable in round 1. The lesson: when a defect hangs on third-party behaviour, read the vendored source before deferring it as access-blocked.

## Follow-Up Work

### Deferred from scope (planned)

- Sending the device report (`POST /v1/me/devices`) once WP7 supplies a push token — Source: plan Out of Scope, W4 decision 9.
- Android Google sign-in, and a native Google module — Source: plan Out of Scope.
- The stale DEPLOY.md and services/api/AGENTS.md sentence (RT21, RT37) — Source: plan Open Decision 6, W4 decision 12.
- An API refresh grace window (RT22, RT25) — Source: plan Out of Scope; David's decision.

### Discovered during review (new)

- Clearing a display name needs an API contract decision (RT7, RT33, RT45) — Reason: MePatch treats null as leave unchanged, Severity: SUGGEST.
- A device check of Google sign-in and its redirect once a client id exists (RT20, RT40) — Reason: mocked tests cannot prove the browser round trip, Severity: SUGGEST.
- A mechanical W18 check, for example a submit-time refusal of a build carrying the dev flag (RT36) — Reason: today the off rule rests on deleting an expo.dev variable, Severity: NOTE.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp1-mobile-signin-profile` (it reads this review log as its work list).
