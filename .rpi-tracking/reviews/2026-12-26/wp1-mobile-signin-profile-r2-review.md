<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-mobile-signin-profile-r2 | agent: review:wp1-mobile-signin-profile-r2 -->
# Review: wp1-mobile-signin-profile-r2 (WP1 mobile sign-in and profile, round 2)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-mobile-signin-profile-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-26/wp1-mobile-signin-profile-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp1-mobile-signin-profile-r2-research.md`
**Reviewed at commit:** 37ee59e0a386a3a6802240798312c39518b2333a, with the slice staged and uncommitted on branch run/wp1-mobile-signin-profile-r2 of the external repository cotraining, worktree C:/dev/af-wt/wp1-mobile-signin-profile-r2
**Review date:** 2026-12-26

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 5

The round-1 critical RT29 and major RT30 are fixed and proven by a red-first control. The residual RT32 of RT24 is closed with a red-first test. RT4 holds with the pill present. The camera-live pill route test passes again through the merged root layout. The five minors below are test-depth and edge-hardening items. None of them stops the work from meeting its goal, and the slice's next round or a follow-up can take them. RT1 to RT15 are this log’s own ids. RT ids named in the prose as round-1 items (RT4, RT5, RT8, RT15 to RT17, RT20, RT24, RT26, RT28 to RT32 and the rest) refer to the 2026-12-22 review log and DECISIONS W4 decisions 14 and 15. Unattended run: nobody could be asked, so I recorded every assumption under Assumptions.

## Findings

Reported findings carry confidence of 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- none

### Major

- none

### Minor

- **F-m1 (RT1):** Drift fact 1 pins only `useAuthRequest`'s installed-app branch. It does not pin `useIdTokenAuthRequest` passing `responseType: undefined` off web (Google.js lines 89-94), so an upgrade that sends IdToken on iOS would still pass. Citation: `apps/mobile/lib/auth/providers/google-library.test.ts:18`. Confidence: 90/100.
- **F-m2 (RT2):** Two adapter paths have no test: the guard for a request that is not loaded, and the empty `code_verifier` default when `request.codeVerifier` is missing. Citation: `apps/mobile/lib/auth/providers/google.ts:51`. Confidence: 85/100.
- **F-m3 (RT3):** The capturing and idle route cases do not assert the pathname. A guard redirect to `/welcome` would pass the no-indicator case vacuously, because the pill is mounted at the root. Only the first case for each route proves the seed reached that route. Citation: `apps/mobile/components/CameraLivePill.routes.test.tsx:168`. Confidence: 90/100.
- **F-m4 (RT4):** `signingOut` is a single boolean. With two overlapping sign-outs, the first one's `finally` clears the flag while the second is still waiting on its logout call. The impact is low, because the tokens are already cleared and a refresh in that window fails on the missing token. A counter, or reusing the running sign-out promise, would close it. Citation: `apps/mobile/lib/auth/session.ts:315`. Confidence: 85/100.
- **F-m5 (RT5):** The RT32 test polls `deps.api.signOut.mock.calls` in an unbounded loop. A regression would surface as a jest timeout, not as a named assertion, and the test does not check that the refused refresh rejects with `SignedOutDuringRefresh`. Citation: `apps/mobile/lib/auth/session.test.ts:338`. Confidence: 85/100.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, which is opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 110, pinned always) picked; security dropped (score 0, no critical path)
Findings log: written

No member raised a BLOCK, so there was nothing to re-verify at that level. I fact-checked every second-opinion claim against the code and the installed expo-auth-session 58.0.21 `build/providers/Google.js` (lines 89-94, 120-134, 185-231). One claim failed and is dismissed (RT14): the drift test does not duplicate `google.test.ts`, because that test mocks the library and the drift test reads the real installed source. The lead raised no finding of its own beyond what the members raised. I confirmed the zero-context and test-lens items after checking each cited line.

- RT1 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/auth/providers/google-library.test.ts:18 | Drift fact 1 pins only the useAuthRequest code branch, not useIdTokenAuthRequest passing responseType undefined off web; an upgrade asking IdToken on iOS would pass
- RT2 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/auth/providers/google.ts:51 | Two adapter paths are untested: a request that is not loaded, and a request with no codeVerifier, which sends an empty code_verifier to the exchange
- RT3 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/components/CameraLivePill.routes.test.tsx:168 | The capturing and idle route cases assert no pathname, so a guard redirect would pass the no-indicator case vacuously
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:315 | signingOut is one boolean; overlapping sign-outs let the first finally reopen refresh while the second still waits on logout; low impact, tokens already cleared
- RT5 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/auth/session.test.ts:338 | The RT32 case polls without a bound, so a regression shows as a jest timeout, and it does not assert the refused refresh rejection type
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:262 | A refresh refused during sign-out rejects with a non-ApiError, which kindOf reports as unknown to an in-flight loadMe or updateProfile
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/providers/google.ts:34 | Whether Google puts the custom nonce in a code-flow ID token on iOS is unproven; it stays a device check for David before Google is turned on
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/components/CameraLivePill.routes.test.tsx:72 | seed treats every unnamed route as signed in, so a later signed-out-only welcome route would fail loudly, not silently
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/auth/providers/google.ts:51 | The adapter defaults code_verifier with nullish coalescing where the library uses logical or; equal for every realistic value and unpinned by the drift test
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:323 | RT5, RT8, RT15, RT16, RT17, RT26 and RT28 are recorded as fixed in round 1; the lead spot-checked WelcomeScreen, RELEASE-IOS step 11, no-async-storage, _layout and the grep
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/providers/google.ts:46 | The exchange passes request.scopes with library defaults where the hook used config.scopes; harmless for the token endpoint, a deliberate difference
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/providers/google-library.test.ts:17 | The drift test matches regexes on Google.js text, so a reformat in a minor bump fails it without a behaviour change; the intended tripwire
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/components/ScreenHeader.tsx:31 | ScreenHeader adds the top inset and the pill clearance itself; a screen adopting it under TopChrome would double them; recorded in decision 15
- RT14 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/providers/google-library.test.ts:14 | necessity: drop the drift test as a duplicate of google.test.ts; dismissed, google.test.ts mocks the library and cannot see a change in the installed source
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/auth/TopChrome.tsx:22 | The fixed pill clearance shifts the layout when a session goes live and assumes the pill keeps its minimum height at large text sizes

## Lower-confidence notes (below report threshold)

- The second opinion B necessity item (RT14) was raised as SUGGEST with necessity true. I record it as dismissed after the fact-check, kept at its raised severity, SUGGEST. Confidence that it holds: 20/100.
- The pill's height at large Dynamic Type sizes against the fixed `PILL_CLEARANCE` (RT15): `CameraLivePill.tsx` sets `minHeight: PILL_RESERVE`, so a larger text size could make the pill taller than the clearance. This is unverified without a device. Confidence: 60/100.

## Documented Deviations (not findings)

- The drift test resolves `expo-auth-session/package.json` and joins the build path, because the package's `exports` map hides the subpath. Rationale: from the changes log, Additional or Deviating Changes, Step 1.3.
- The drift-test control was restored from a scratch copy checked with `cmp`, because the file is new and untracked. Rationale: Step 1.3.
- The mocked `tokenEndpoint` URL is joined so the repo secret scan sees no literal. Rationale: Steps 1.1 and 5.4.
- Each route seed also replaces `bootstrap` with a no-op and resolves `getMe`, so the root layout's bootstrap does not overwrite the seeded state. Rationale: Step 3.1.
- The adapter throws a named error for an unloaded request. Rationale: Step 1.2.
- No STATUS.json was touched, because the external repository has no delivery folder. Rationale: out-of-band.

## Outstanding (not findings)

- Google sign-in end to end on an iPhone with a real Google iOS client id, including that the code-flow ID token carries the raw nonce (RT20 and RT40 of round 1; RT7 here). This is pending human verification by David and is a precondition for setting `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`.
- The pill does not cover the strip or the account bar on a Dynamic Island iPhone while live. This is pending human verification once WP4 makes a live state reachable.
- A human read of DECISIONS W4 decisions 6, 14 and 15. I read them: every task-named item (RT29, RT30, RT24, RT4, RT5, RT8, RT15, RT16, RT17, RT26, RT28) has a disposition, and every hunk sits inside the W4 section. David's own read is still open.

## Validation Re-run (if performed)

- `git diff --cached 37ee59e` shows only paths under `apps/mobile/`, `docs/DECISIONS.md` and the tracking directory. No `services/`, `infra/`, `package.json` or `package-lock.json` change. Pass.
- The installed `expo-auth-session` is 58.0.21. Its `Google.js` confirms that installed apps get `ResponseType.Code`, that `shouldAutoExchangeCode` is honoured when set, and that the hook's exchange sends `request?.codeVerifier` with `config.scopes`. The adapter's premises hold. Pass.
- `app/_layout.tsx` merge: TopChrome, then the guarded stack with four `Stack.Protected` groups (the dev route only when `devSignInEnabled() && signedOut`), the loading overlay inside the content view, then `LiveAnnouncer` and `CameraLivePill` at the root. It reads as intended. Pass.
- `node scripts/check.mjs` from the worktree root, with the slice staged: exit 0, all 18 steps ok (--fast), including the secret scan, pytest, mobile lint, mobile typecheck and the mobile tests (485 passed, 0 failed). The tree was unchanged afterwards. Pass.

## Follow-Up Work

### Deferred from scope (planned)

- RT35, RT3 and RT31, RT20 and RT40, the API contract items (RT7, RT33, RT45, RT22, RT25), the notes RT10, RT11, RT12, RT41, RT43 and RT44, RT36, the TopChrome and ScreenHeader inset ownership, and decision 12's stale sentences. Source: plan Out of Scope and DECISIONS W4 decision 15.

### Discovered during review (new)

- RT1 to RT5 above. These are cheap test-depth and edge-hardening fixes for a later round of this slice or a follow-up slice. Severity: minor.

## Assumptions

- Only minor findings stand, so I set the status to Complete and did not route to a rework round. The minors stay confirmed and open for the next round to pick up.
- I re-ran `node scripts/check.mjs` myself, not each negative control. For the controls I relied on the changes log's recorded red runs, and the test lens corroborated them.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
