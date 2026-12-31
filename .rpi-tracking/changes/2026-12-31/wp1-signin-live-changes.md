<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-signin-live | agent: implement:wp1-signin-live -->
# Changes: wp1-signin-live (WP1 identity, the user part: a real sign-in on the TestFlight build)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp1-signin-live-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave; nobody asked for pause-per-phase)

Repository: `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-signin-live`, branch `run/wp1-signin-live`, base `232603f`. Verification is the worktree's `node scripts/check.mjs` (its CLAUDE.md), never the platform's chain. Installed as CLAUDE.md says: `uv sync --project services/api`, `npm ci`. No deploy, `az`, `gh` or `eas` call, no git remote, no login to Apple, Google or Expo, no migration, nothing under `scripts/spikes/`. No new dependency. Synthetic values only (`tester@example.test`, `opaque()` tokens, keys derived in-test from fixed byte strings).

Delegation: the Agent tool is not available to this role agent, so every phase ran in this context (rpi-conventions "Running unattended").

## Summary

A TestFlight build from the committed EAS profiles can now sign in with Apple: `preview` and `production` set `COTRAINING_APPLE_SIGNIN=on` (pinned by a test), `ios.usesAppleSignIn` is declared with the flag, the Apple request asks for the full name only, and a first sign-in fills an empty profile name once. Google stays configuration-driven, with a guard that no profile commits a client id and David's steps written down. The magic link has a real sender, `AcsEmailSender` (Azure Communication Services Email over REST, standard library, injected transport), behind `COTRAINING_EMAIL_SENDER=acs`, off by default; a misconfigured `acs` makes the graph answer 503; the send runs off the event loop and never fails the 202. The link rides the existing link domain as a universal link (`/auth/*` association component, token-free static fallback page with no-referrer/no-store) and opens the app route `/welcome/magic-link`, which verifies it with the same 16+ retry; an "email me a link" entry sits behind `EXPO_PUBLIC_MAGIC_LINK` (off). Infra gains three parameters (no resource) and a verify rule. The dev sign-in is unchanged. RELEASE-IOS.md, DEPLOY.md, the three AGENTS.md files and a W14d DECISIONS section carry every hand step and decision.

Rework round 2 (review `.rpi-tracking/reviews/2026-12-31/wp1-signin-live-review.md`, F-M1 and F-m1 to F-m6): the link route now waits for the session bootstrap and never replaces a stored session (a held link is dropped unverified when the session settles signed in), and it shares the entry's `EXPO_PUBLIC_MAGIC_LINK` flag (with the flag off `+native-intent.ts` holds nothing); `acs` refuses an access key that is not strict base64 and a link base that is not https, in the API and in `infra/verify.mjs`; the missing tests and negative controls the review named are added and recorded. See `## Rework 2`.

## Changes

### Added

- `services/api/cotraining/adapters/auth/email_acs.py` — `AcsEmailSender`, `parse_connection_string`, `sign_request` (HMAC-SHA256), `urllib_transport`, `EmailSendFailed`; stdlib only, logs the link id only
- `services/api/tests/auth/test_email_acs.py` — known-answer signature, request shape, non-202 and transport errors, ids-only logs, connection-string refusals, no third-party import
- `apps/mobile/lib/auth/apple-name.ts`, `apple-name.test.ts` — the display name from Apple's first-sign-in full name
- `apps/mobile/lib/auth/magic-link.ts` — `parseMagicLinkPath` (scheme, path and https forms; invite paths never match)
- `apps/mobile/lib/auth/pending-magic-link.ts` — the in-memory token holder (hold, take once, clear)
- `apps/mobile/lib/auth/magic-link.test.ts` — parser and holder tests (one file for both; see Additional or Deviating Changes)
- `apps/mobile/features/auth/MagicLinkRequestScreen.tsx`, `MagicLinkRequestScreen.test.tsx` — ask for a link; "check your mail" whatever the API answers; 503 and network errors
- `apps/mobile/features/auth/MagicLinkOpenScreen.tsx`, `MagicLinkOpenScreen.test.tsx` — take the held token once and verify; invalid, 503 states
- `apps/mobile/app/welcome/email-link.tsx`, `apps/mobile/app/welcome/magic-link.tsx` — route re-exports (renamed from the plan's `email.tsx`, `link.tsx`; see deviations)
- `apps/web/components/MagicLinkPage.tsx` — the token-free fallback body (server component, no script)
- `apps/web/app/(da)/auth/magic-link/page.tsx`, `apps/web/app/(en)/en/auth/magic-link/page.tsx` — the two fallback pages, `referrer: 'no-referrer'`, not indexed
- `.rpi-tracking/changes/2026-12-31/wp1-signin-live-changes.md` — this log

### Modified

- `services/api/cotraining/settings.py` — `email_send_timeout_seconds: int = 10`
- `services/api/tests/test_settings.py` — the new key in `EXPECTED`; the key count 103 → 104
- `services/api/cotraining/adapters/auth/config.py` — `COTRAINING_EMAIL_SENDER`, `..._SENDER_ADDRESS`, `COTRAINING_ACS_EMAIL_CONNECTION`, `EmailSenderConfig`, `email_sender_config()`; docstring
- `services/api/tests/auth/test_config.py` — the reader's cases (default log, acs with companions, a missing companion, an unknown value; no value in a message)
- `services/api/cotraining/composition.py` — `email_sender(clock, settings)`; `build_container` reads it inside the existing `try`, before any engine is created
- `services/api/tests/test_composition.py` — default logging sender; acs gives `AcsEmailSender` with no network at build; three misconfigurations give `ServiceUnavailable("AuthNotConfigured")` and no engine
- `services/api/cotraining/app/identity/commands.py` — `request_magic_link` sends with `asyncio.to_thread` and logs a failure by class and link id; module logger
- `services/api/tests/app/test_identity_commands.py` — a raising sender leaves the 202 and the link row, one warning without the address; the send runs off the loop thread
- `services/api/cotraining/adapters/auth/email_logging.py` — docstring names both senders
- `infra/main.bicep` — params `emailSender` (`@allowed log, acs`, default `log`), `emailSenderAddress`, `emailConnectionSecretName`; the secret name in `apiSecretNames` and the env entries only with `acs`; no resource
- `infra/main.dev.bicepparam` — the three params at their off values, with a pointer to DEPLOY.md
- `infra/verify.mjs` — `emailConnectionSecretName` name-only; `emailSenderProblems` (template default `log`; `acs` needs an address-shaped `emailSenderAddress` and a secret name); nine self-test cases; the main-run check
- `apps/mobile/eas.json` — `COTRAINING_APPLE_SIGNIN: "on"` in `preview` and `production`
- `apps/mobile/app.config.ts` — `EXPO_PUBLIC_MAGIC_LINK` → `extra.magicLink`; `ios.usesAppleSignIn` with the Apple flag; header comments
- `apps/mobile/app.config.test.ts` — Apple on in each hosted profile (plugin present, no strip, `usesAppleSignIn`), set by the hosted profiles only; the magic-link flag cases; no profile commits a Google client id
- `apps/mobile/lib/auth/flags.ts`, `flags.test.ts` — `magicLinkEnabled()`
- `apps/mobile/lib/auth/providers/apple.ts`, `apple.test.ts` — `requestedScopes: [FULL_NAME]`, `displayName` on the credential; the email scope never requested
- `apps/mobile/lib/auth/session.ts`, `session.test.ts` — `PendingCredential.displayName`, `PendingLink`, `PendingSignIn`; the one-time name prefill in `completeSignIn`; `requestMagicLink`, `signInWithMagicLink`; `confirmAge` for a held link; sign-out clears a held token; new test blocks for the name and the magic link
- `apps/mobile/lib/api/auth.ts`, `auth.test.ts` — `requestMagicLink` (202), `verifyMagicLink` (401, 422 age-required, 503 mapping)
- `apps/mobile/app/+native-intent.ts` — a magic link is held and routed to `/welcome/magic-link`, before the invite branch
- `apps/mobile/features/pact/native-intent.test.ts` — the magic-link cases; an invite link is never read as one (the existing native-intent test file, per the plan's "whichever exists")
- `apps/mobile/app/_layout.tsx` — additive: `magicLinkEnabled` import, a `Stack.Protected` for `welcome/email-link` (flag and signed out) and one for `welcome/magic-link` (signed out)
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — additive: the two new routes are seeded signed out, and `magicLinkEnabled` is mocked on for `/welcome/email-link` (the suite renders every route under `app/`; see deviations)
- `apps/mobile/features/auth/routes.test.tsx` — the two routes' guards, negative control with the flag off, and a blocked route still falling back to screen 1 with the flag on
- `apps/mobile/features/auth/WelcomeScreen.tsx`, `WelcomeScreen.test.tsx` — the entry link behind the flag
- `apps/mobile/lib/i18n/da.ts`, `en.ts` — `auth.provider.email` and the `auth.magicLink.*` block, appended inside `auth`
- `apps/web/scripts/write-association.mjs`, `write-association.test.mjs` — `AUTH_COMPONENT = '/auth/*'` beside `/i/*`
- `apps/web/public/staticwebapp.config.json` — `/en/auth/*` and `/auth/*` with `Referrer-Policy: no-referrer`, `Cache-Control: no-store`
- `apps/web/lib/copy.ts` — `magicLinkHeading`, `magicLinkBody`, `magicLinkNotHere` in both locales
- `apps/web/scripts/verify-export.mjs`, `verify-export.test.mjs` — the two pages (lang, referrer meta, no form/iframe, no query-string read in their HTML), the `/auth/*` component, the `/auth/*` headers, and a source rule keeping the page a server component; fixtures and negative cases
- `docs/RELEASE-IOS.md` — step 12 (a)–(f): the Apple capability check, Google client, link domain, the magic-link flag, a new native build, the device test; configuration rows and troubleshooting
- `docs/DEPLOY.md` — "Email sender (magic link, W14d)" (eight hand steps), settings-table rows, the stale dev-sign-in sentence replaced
- `docs/DECISIONS.md` — "W14d decisions (slice wp1-signin-live, 2026-12-31)", 13 entries; W4 decision 7 marked superseded; W4 decision 12 marked done
- `services/api/AGENTS.md`, `apps/mobile/AGENTS.md`, `apps/web/AGENTS.md` — the new pieces, variables and rules

### Modified in rework round 2

- `apps/mobile/features/auth/MagicLinkOpenScreen.tsx` — reads the session status; takes the held token only once the status has settled `signed-out`; any other settled status clears it unverified (F-M1)
- `apps/mobile/features/auth/MagicLinkOpenScreen.test.tsx` — the `network` failure (F-m6); waits while loading, then verifies once signed out; drops the link when the session settles signed in (F-M1)
- `apps/mobile/app/_layout.tsx` — additive: `usePendingMagicLink` import, `useDropMagicLinkWhenSignedIn` (a held link is cleared while signed in, F-M1), and the link route's guard `magicLinkEnabled() && signedOut` (F-m2)
- `apps/mobile/app/+native-intent.ts` — with `extra.magicLink` off a magic link maps to `/` and nothing is held (F-m2)
- `apps/mobile/features/pact/native-intent.test.ts` — `magicLinkEnabled` mocked (on by default); the flag-off cases
- `apps/mobile/features/auth/routes.test.tsx` — `verifyMagicLink` mocked; the link route with the flag on, unreachable with it off (`false`, `undefined`, `'on'`); a cold start with a stored session and a held link (never verified, session stays, token cleared) and without one (verified after bootstrap) (F-M1, F-m2)
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — the magic-link flag mocked on for `/welcome/magic-link` too
- `services/api/cotraining/adapters/auth/email_acs.py` — `parse_connection_string` decodes the access key with `validate=True` and refuses an empty decode (F-m1)
- `services/api/tests/auth/test_email_acs.py` — four refusal cases: bad padding, a foreign character, a space inside, padding only (F-m1)
- `services/api/cotraining/adapters/auth/config.py` — `email_sender_config` refuses `acs` unless `COTRAINING_MAGIC_LINK_BASE_URL` starts `https://` (F-m3)
- `services/api/tests/auth/test_config.py` — the base set in the acs cases; a missing base named; the custom-scheme and http bases refused (F-m3)
- `services/api/tests/test_composition.py` — the base in the email env list and the acs case; a non-base64 key and a missing https base make the graph 503 with no engine (F-m1, F-m3)
- `infra/verify.mjs` — `emailSenderProblems` refuses `acs` without an https `magicLinkBaseUrl`; three self-test cases; `emailOn` carries the base (F-m3)
- `apps/web/scripts/verify-export.test.mjs` — the source rule's `searchParams` branch fails for a page reading its `searchParams` prop, `useSearchParams` and `URLSearchParams`, each without `'use client'` or `location` (F-m5)
- `docs/DECISIONS.md` — W14d decisions 14 and 15; decisions 6 and 7 point at them
- `docs/DEPLOY.md` — "Email sender" step 5 (the https base and the base64 key are refused), step 7 (the app's flag on, in a new build, before the link is tapped; signed in, a link is ignored)
- `docs/RELEASE-IOS.md` — step 12.4: without the flag the app has no link route and drops a mailed link
- `apps/mobile/AGENTS.md`, `services/api/AGENTS.md` — the guard, the wait, the drop, the native-intent flag-off mapping; the https base and the base64 key

### Removed

- none

## Validation

### Characterisation (before changing behaviour)

- The existing suites the plan names ran green at the start of each phase and stay unchanged in what they pin: `tests/app/test_identity_commands.py` (always 202, single-use link, unconsumed on age-required), `tests/auth`, `lib/auth/session.test.ts`, `features/auth/routes.test.tsx` (dev route unreachable with the flag off), `features/pact/native-intent.test.ts` (invite routing). `routes.test.tsx`'s existing cases are what caught the route-name fallback (see deviations): 6 existing cases went red with the plan's names and are green again with the renamed routes.

### Phase 1: The API email sender

- `uv run pytest tests/auth/test_email_acs.py tests/auth/test_config.py tests/test_settings.py` — pass
- `uv run pytest tests/test_composition.py` — pass (15)
- `uv run pytest tests/app/test_identity_commands.py tests/auth tests/test_composition.py` — pass
- `uv run ruff check`, `uv run ruff format` — pass; `uv run mypy` — pass (313 files, strict)
- `uv run python -m tools.scan` — clean (no LIT001: 202 is `HTTPStatus.ACCEPTED`, the timeout is a settings key)

### Phase 2: Infra parameters

- `node infra/verify.mjs --self-test` — pass, the nine new cases ok
- `node infra/verify.mjs` — all checks ok (Bicep CLI 0.43.8: build and build-params 0 diagnostics; "email sender ok")

### Phase 3: Apple on the hosted builds

- `npx jest app.config` — 140 passed
- `npx jest native-intent magic-link apple-name providers/apple flags` — 64 passed
- `npx jest lib/auth` — 140 passed; `npx tsc --noEmit` — clean

### Phase 4: The magic link as a universal link

- `npx jest lib/api/auth` — 12 passed
- `npx jest features/auth/routes` — 21 passed
- `npx jest MagicLink WelcomeScreen AgeScreen catalogues` — 33 passed
- `npm run lint -w @cotraining/mobile` — clean (one `react-hooks/set-state-in-effect` fixed inline: the open screen's initial state is computed in a lazy initializer)
- `node --test scripts/*.test.mjs lib/*.test.mjs` (apps/web) — 88 passed
- `npm run build -w @cotraining/web` — `out/auth/magic-link/` and `out/en/auth/magic-link/` built; `write-association: wrote 3 files`; `verify-export: ok`
- `npm run lint -w @cotraining/web`, `npm run typecheck -w @cotraining/web` — clean

### Negative controls (run once each, restored from a byte copy and checked with `cmp`)

- `COTRAINING_APPLE_SIGNIN` removed from `eas.json` `production`: `npx jest app.config` → 2 failed, 138 passed (the hosted-profile test and the hosted-only test). Restored.
- `AcsEmailSender` logging `to`: `test_logs_carry_the_link_id_only` failed. Restored.
- `request_magic_link` calling the sender directly again: `test_a_failing_send_never_fails_the_request` and `test_the_send_runs_off_the_event_loop` failed. Restored.
- `emailSender = 'acs'` with an empty secret name: the self-test case "email sender acs without the secret name" (findings 1, expected 1) is that planted control, run in every `--self-test`.
- The magic-link flag off: `routes.test.tsx` asserts `/welcome/email-link` unreachable for `false`, `undefined` and `'on'` (the string), and reachable only for `true`.

### Phase 6: Project-wide validation

- `node scripts/check.mjs` with the slice staged (`git add -A`, no commit) — **pass, run 7: `check: all 18 steps ok (--fast)`, exit 0** (pytest 2584 passed in 1120 s; mobile jest 110 suites, 1766 tests; web lint, typecheck, test and build ok). The runs before it, each noted:
  - run 1: FAIL, secret scan, `docs/DEPLOY.md:68 generic-assignment` (this slice's wording of the vault name as `emailConnectionSecretName = '…'`): reworded, see deviations.
  - run 2: FAIL, pytest `tests/test_scan.py::test_the_real_tree_is_clean` (1 failed, 2615 passed): its two LIT001 findings named files under `C:/dev/af-wt/wp7-expo-push-sender/services/api/` (a parallel slice's worktree), not this tree; the test passed alone here right after (`uv run pytest tests/test_scan.py`, 39 passed) and in every later run. Not this slice's; how another worktree's package reached this run is not explained (this venv's editable `.pth` points at this worktree). Treated as cross-worktree interference under load and rerun.
  - run 3: FAIL, mobile test, three jest "Exceeded timeout of 5000 ms" in `PactTermsScreen`, `RecapScreen`, `RescueScreen` (files this slice does not touch): the three passed alone (81 tests). The task's "jest timeout under load" retry.
  - run 4: FAIL, mobile test, `components/CameraLivePill.routes.test.tsx` 2 cases for the new routes: this slice's, fixed (see deviations); full mobile jest then 1766 passed alone.
  - run 5: FAIL, pytest `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner` (the five `ct_*` roles missing mid-test; 1 failed, 2583 passed): the shared local Postgres's cluster-wide roles, with parallel slices running their DB tests. The task's `tests/db` contention retry (the `ct_owner` class).
  - run 6: FAIL, pytest `tests/db/test_migration.py::test_downgrade_drops_the_roles_nothing_else_uses` (same role-set assertion; 1 failed, 2583 passed): the same class, retried.
  - run 7: pass, as above.

### Manual verification (pending human)

- Sign in with Apple on a TestFlight build against the hosted dev API with David's own Apple ID: 16+ screen, name prefilled, sign-out, sign-in again, account deletion — How to verify: `docs/RELEASE-IOS.md` step 12.6 after a new native build and a deploy (both David's) — Status: **pending human verification**
- The hosted API accepts the native token's `aud` (the bundle id) — How to verify: the same device test answers 200, not 401 — Status: **pending human verification**
- Google sign-in on iOS — How to verify: after David creates the client id and sets both values (step 12.2), RT20 and RT40 on device — Status: **pending human verification**
- A real magic-link mail arrives and opens the app — How to verify: `docs/DEPLOY.md` "Email sender" steps 1 to 7, tap the link on the iPhone — Status: **pending human verification**
- The ACS send endpoint, body shape and api-version are current, and Email can still be created — How to verify: David's portal check (step 1) and the first real send (step 7) — Status: **pending human verification**

## Rework 2

Work list: the review log's open findings F-M1 and F-m1 to F-m6 (RT1, RT3/RT4, RT18, RT16, RT8, RT9, RT10). Its NOTE items (RT5, RT6, RT7, RT11 beyond F-M1's test, RT12 to RT15, RT17) and the deferred RT2 are not on the list and are untouched. No path that was dirty at the start and not written by this slice was touched; no stray path found.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT11) | `features/auth/MagicLinkOpenScreen.tsx`, `app/_layout.tsx`, `features/auth/MagicLinkOpenScreen.test.tsx`, `features/auth/routes.test.tsx` | The screen takes the held token only once the status has settled `signed-out`; a settled `signed-in` (or `age-needed`) clears it unverified; the layout's `useDropMagicLinkWhenSignedIn` clears a held link while signed in, because the route is removed then and the screen may unmount first. Tests: a cold start with a stored session and a held link (getMe held until the test resolves it: no verify while loading, none after, session signed in, token cleared) and without one (verified once, after bootstrap); screen-level wait and drop |
| F-m1 (RT3, RT4) | `adapters/auth/email_acs.py`, `tests/auth/test_email_acs.py`, `tests/test_composition.py` | Strict base64 decode in the parser (`binascii.Error` is a `ValueError`, so no new import and the stdlib-only test stays as it was); composition maps it to `AuthNotConfigured`, 503 |
| F-m2 (RT18) | `app/_layout.tsx`, `app/+native-intent.ts`, `features/auth/routes.test.tsx`, `features/pact/native-intent.test.ts`, `components/CameraLivePill.routes.test.tsx`, `docs/DEPLOY.md`, `docs/RELEASE-IOS.md` | The link route is guarded by `magicLinkEnabled() && signedOut`; with the flag off native-intent maps a link to `/` and holds nothing. DEPLOY.md step 7 now turns the flag on before the link is tapped, as the review said it would have to |
| F-m3 (RT16) | `adapters/auth/config.py`, `tests/auth/test_config.py`, `tests/test_composition.py`, `infra/verify.mjs` | Both sides: the API refuses `acs` without an https `COTRAINING_MAGIC_LINK_BASE_URL` (503), and `emailSenderProblems` refuses it in the parameter file |
| F-m4 (RT8) | none (controls only) | Applied-and-reverted negative controls for the mobile parser (3), native-intent routing (2) and the Apple name prefill (2): see Validation, Rework round 2 |
| F-m5 (RT9) | `apps/web/scripts/verify-export.test.mjs` | The `searchParams` branch fails for three planted page bodies, each without the other two rules' triggers; negative control recorded |
| F-m6 (RT10) | `features/auth/MagicLinkOpenScreen.test.tsx` | The `network` outcome shows `auth.error.network`, not the invalid-link text |

### Validation, rework round 2

Targeted, before the full check:

- `npx jest features/auth/MagicLinkOpenScreen features/pact/native-intent` — 25 passed
- `npx jest features/auth/routes` — 26 passed (the `[Layout children]` warnings for routes the test map omits are pre-existing)
- `npx jest features/auth lib/auth features/pact/native-intent components/CameraLivePill` — 308 tests; the first run failed 1 (`CameraLivePill.routes` on `/welcome/magic-link`, its seed had the flag off for the now-gated route: fixed in the seed), then `components/CameraLivePill` 69 passed
- `npm run lint -w @cotraining/mobile` — clean; `npx tsc --noEmit` — clean
- `uv run ruff check cotraining tests`, `uv run ruff format --check` — pass; `uv run mypy` — pass (313 files); `uv run pytest -q tests/auth tests/test_composition.py tests/app/test_identity_commands.py` — pass. The first pytest run failed `test_module_imports_no_third_party_package` on a `binascii` import this round added: removed (caught as `ValueError`)
- `node infra/verify.mjs --self-test` — exit 0, the three new cases ok; `node infra/verify.mjs` — all checks ok, "email sender ok"
- `node --test scripts/verify-export.test.mjs` (apps/web) — 74 passed

Negative controls, each applied to the working file, run, and restored from a byte copy (`Buffer.compare` equal after every one; scripts kept in the session scratchpad, not the repo):

| Control (what was broken) | Run | Result |
|---|---|---|
| F-M1: the round-1 `MagicLinkOpenScreen.tsx` (from the index) put back | `jest features/auth/routes features/auth/MagicLinkOpenScreen` | RED, 3 failed: the cold start with a stored session (verify called while loading), the screen's wait, the screen's drop |
| F-M1: the screen's `status === 'loading'` wait removed | same | RED, 2 failed (verify after bootstrap; the screen's wait). With it removed a loading status falls into the drop branch, so the stored-session case stays green: the round-1 control above is the one that shows the race |
| F-M1: the layout's `useDropMagicLinkWhenSignedIn` call removed | `jest features/auth/routes` | RED, 1 failed: the cold start with a stored session (token still held) |
| F-M1: the screen's clear on a settled signed-in removed | screen + routes | RED, 1 failed: the screen's drop |
| F-m2: the link route's guard back to `signedOut` | `jest features/auth/routes` | RED, 3 failed: unreachable with `false`, `undefined`, `'on'` |
| F-m2: native-intent's flag check removed | `jest features/pact/native-intent` | RED, 2 failed |
| F-m4 parser: token alphabet relaxed to any character | `jest lib/auth/magic-link features/pact/native-intent` | RED, 1 failed (`token=has%20space`) |
| F-m4 parser: the `auth/magic-link` path check removed | same | RED, 1 failed (`/auth/magic-link/extra?token=`) |
| F-m4 parser: the two-token refusal removed | same | RED, 1 failed |
| F-m4 native-intent: the token not held | `jest features/pact/native-intent` | RED, 3 failed |
| F-m4 native-intent: the link passed through instead of `/welcome/magic-link` | same | RED, 3 failed |
| F-m4 Apple name: the prefill overwrites a named profile | `jest lib/auth/session` | RED, 1 failed ("never overwrites a profile that has a name") |
| F-m4 Apple name: the 50-character cap removed | `jest lib/auth/apple-name` | RED, 1 failed |
| F-m1: `validate=True` dropped | `pytest tests/auth/test_email_acs.py tests/test_composition.py` | RED, 1 failed (the space-inside key; the other planted keys also fail a lenient decode) |
| F-m1: no decode in the parser | same | RED, 5 failed (four parser cases, one composition case) |
| F-m3: the API's https check disabled | `pytest tests/auth/test_config.py tests/test_composition.py` | RED, 4 failed |
| F-m3: the infra rule's push removed | `node infra/verify.mjs --self-test` | RED (exit 1) |
| F-m5: the `searchParams` source rule removed | `node --test scripts/verify-export.test.mjs` | RED |

Project-wide, with the slice staged (`git add -A`, no commit):

- `node scripts/check.mjs` — **pass, rework run 1: `check: all 18 steps ok (--fast)`, exit 0** (pytest 2593 passed in 760 s; secret scan, infra verify and self-test, ruff, mypy, scan, contracts, mobile lint, typecheck and test, web lint, typecheck, test and build all ok). No retry was needed. Only this log was edited after that run (and restaged); it is a tracking file the check does not test.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `settings.py` `email_send_timeout_seconds`; `test_settings.py` updated (key list and count) |
| Step 1.2 | `[x]` | `adapters/auth/config.py` |
| Step 1.3 | `[x]` | `adapters/auth/email_acs.py` |
| Step 1.4 | `[x]` | `tests/auth/test_email_acs.py` |
| Step 1.5 | `[x]` | `composition.py`: the parser's `ValueError` becomes `AuthNotConfigured` inside `email_sender` (the plan's narrower spot); the clock is created before the existing `try` |
| Step 1.6 | `[x]` | `tests/test_composition.py` |
| Step 1.7 | `[x]` | `app/identity/commands.py` |
| Step 1.8 | `[x]` | `tests/app/test_identity_commands.py` |
| Step 1.9 | `[x]` | `email_logging.py` docstring |
| Step 2.1 | `[x]` | `infra/main.bicep` |
| Step 2.2 | `[x]` | `infra/main.dev.bicepparam` |
| Step 2.3 | `[x]` | `infra/verify.mjs`; `check.mjs` runs `--self-test` (confirmed in `scripts/check.mjs:102`) |
| Step 3.1 | `[x]` | `apps/mobile/eas.json` |
| Step 3.2 | `[x]` | `app.config.test.ts` |
| Step 3.3 | `[x]` | `lib/auth/apple-name.ts`, test |
| Step 3.4 | `[x]` | `lib/auth/providers/apple.ts`, test |
| Step 3.5 | `[x]` | `lib/auth/session.ts` (a `PendingSignIn` union beside `PendingCredential`; see deviations) |
| Step 3.6 | `[x]` | `lib/auth/session.test.ts` |
| Step 4.1 | `[x]` | `write-association.mjs`, test |
| Step 4.2 | `[x]` | `MagicLinkPage.tsx`, the two pages, `copy.ts` (`copy.test.mjs` enumerates no key: unchanged) |
| Step 4.3 | `[x]` | `staticwebapp.config.json` |
| Step 4.4 | `[x]` | `verify-export.mjs`, test: page HTML only, plus a source rule (see deviations) |
| Step 4.5 | `[x]` | `magic-link.ts`, `pending-magic-link.ts`; token alphabet confirmed against `secrets_util.new_opaque_token` (`token_urlsafe`); 512 < `credential_field_max_chars` (8192), so 512 stays |
| Step 4.6 | `[x]` | `+native-intent.ts`; `features/pact/native-intent.test.ts` extended |
| Step 4.7 | `[x]` | `lib/api/auth.ts`, test |
| Step 4.8 | `[x]` | `lib/auth/session.ts`, test |
| Step 4.9 | `[x]` | `app.config.ts`, `flags.ts`, tests |
| Step 4.10 | `[x]` | the two screens and route files (`welcome/email-link`, `welcome/magic-link`) |
| Step 4.11 | `[x]` | `WelcomeScreen.tsx`, test |
| Step 4.12 | `[x]` | `_layout.tsx` (additive), `routes.test.tsx` |
| Step 4.13 | `[x]` | `da.ts`, `en.ts` |
| Step 5.1 | `[x]` | `docs/RELEASE-IOS.md` step 12 (a)–(f), table, troubleshooting |
| Step 5.2 | `[x]` | `docs/DEPLOY.md` "Email sender", settings rows |
| Step 5.3 | `[x]` | three AGENTS.md files |
| Step 5.4 | `[x]` | `docs/DECISIONS.md` W14d section; W4 decisions 7 and 12 marked |
| Step 6.1 | `[x]` | installed; staged; `node scripts/check.mjs` (result above) |
| Step 6.2 | `[x]` | inline fixes: ruff format, one mypy `func-returns-value` in a test lambda, one eslint `set-state-in-effect`, the settings key count |
| Step 6.3 | `[x]` | nothing beyond minor stopped the slice |
| Step 3.1a (added) | `[x]` | `ios.usesAppleSignIn` in `app.config.ts` (see deviations) |

## Additional or Deviating Changes

- Route names `welcome/email-link` and `welcome/magic-link` instead of the plan's `welcome/email` and `welcome/link`.
  - Reason: expo-router sends a URL that a `Stack.Protected` guard blocks to the first unguarded route sorted by name length (`build/layouts/GuardContext.js` `findDefaultRedirectRouteInNavigator`, `build/sortRoutes.js`). `welcome/link` (12) is shorter than `welcome/index` (13), so it became the signed-out fallback and six existing `routes.test.tsx` cases failed (a signed-out `/profile` opened the link screen); moving it to its own `Protected` block did not help. With names longer than `welcome/index` every existing case is green, and a new case pins the fallback with the magic-link flag on. The URL the mail carries is still `/auth/magic-link` (the web path); only the in-app route name changed. DECISIONS W14d decision 9.
  - Trace: Steps 4.6, 4.10, 4.12.
- `welcome/magic-link` sits in its own `Stack.Protected guard={signedOut}` after the email-link block, not inside the existing `signedOut` block.
  - Reason: leaves the existing block's lines untouched (shared file with wp7-push-client, "minimal and additive").
  - Trace: Step 4.12.
- `ios.usesAppleSignIn: true` with the Apple flag (added step 3.1a).
  - Reason: the task names "the usesAppleSignIn capability in the app config"; the plan relied on the plugin's entitlement alone. Harmless and explicit; pinned in `app.config.test.ts`. DECISIONS W14d decision 8.
  - Trace: out-of-plan addition beside Step 3.1.
- `PendingCredential` stays the provider credential (with an optional `displayName`); the union is a new `PendingSignIn = PendingCredential | PendingLink` used for `pending`.
  - Reason: `features/admin/queries.ts` takes a `PendingCredential` for the admin sign-in; making that type the union would let an email arm reach the admin call. Same behaviour as the plan's union for the session.
  - Trace: Step 3.5.
- `auth.provider.email` added to the `auth.provider` block (not only the `auth.magicLink` block at the end).
  - Reason: `AgeScreen` names `auth.provider.<pending.provider>` in its failure text, and a held link's provider is `email`.
  - Trace: Step 4.13.
- The "check your mail" copy names no number of minutes.
  - Reason: the app does not know the server's `magic_link_minutes`; a literal 15 would drift (the i18n header keeps numbers out of copy).
  - Trace: Step 4.13.
- One test file `lib/auth/magic-link.test.ts` covers both the parser and the holder (the plan lists a separate `pending-magic-link.test.ts`).
  - Reason: the holder is eight lines and is exercised with the parser; no separate file was needed.
  - Trace: Step 4.5.
- `verify-export.mjs` scans only the magic-link pages' HTML for a query-string read, and adds a source rule (`'use client'`, `location`, `searchParams` refused in `MagicLinkPage.tsx` and the two pages; comments stripped).
  - Reason: Next's shared runtime chunks read `location.search` for their router, so naming chunks would always fail; the source rule keeps the page a server component, which is the property the plan wanted. A missing page source is left to `verifyExport` (the export lacks it), so `verifySource` on a planted tree without the pages stays as it was.
  - Trace: Step 4.4.
- `services/api/tests/test_settings.py` updated (not named in the plan).
  - Reason: it pins the exact key list and count; adding `email_send_timeout_seconds` (Step 1.1) needs both changed. A parallel API slice that adds a key will meet the count line at rebase.
  - Trace: Step 1.1.
- `components/CameraLivePill.routes.test.tsx` edited (not named in the plan).
  - Reason: it enumerates every file under `app/` and renders it in the session state that reaches it; the two new signed-out routes failed it (2 cases, check run 4) until its seed knew them. The edit is additive (a set of signed-out routes, the magic-link flag mock), and the AC-4.11 assertion itself is unchanged.
  - Trace: Steps 4.10, 4.12.
- `docs/DEPLOY.md` step 5 words the secret name as "set `emailConnectionSecretName` to the vault name `acs-email-connection`".
  - Reason: the assignment form (`name = 'value'`) tripped the secret scan's `generic-assignment` rule (check run 1); the name is a vault secret name, not a value, and rewording avoids an allowlist entry.
  - Trace: Step 5.2.
- Rework 2: with the magic-link flag off, `+native-intent.ts` maps a magic link to `/` and holds nothing (the review asked only for the route guard).
  - Reason: with the route gated, a held token could never be taken while the flag is off, and passing the path through would put the token in the navigation state; `/` lands signed-out users on screen 1 and signed-in ones on Today.
  - Trace: F-m2.
- Rework 2: F-m3 is fixed in the API (`email_sender_config`) as well as in `infra/verify.mjs` (the review named the verify rule as one option).
  - Reason: the API is what sends the mail; a base set on the running app outside the parameter file would bypass the verify rule. Same 503 path as W14d decision 7 (RT6's wider blast radius applies unchanged; RT6 is a note, not on the work list).
  - Trace: F-m3.
- Rework 2: a link never replaces a session that exists (W14d decision 14): signed in, a held link is dropped, not offered.
  - Reason: the review's first option; the alternative (a redirect after bootstrap) would double-navigate a warm signed-out link. A signed-in user who wants the link's account signs out first.
  - Trace: F-M1.
- DEPLOY.md and services/api/AGENTS.md: the stale "no dev sign-in screen yet" sentences replaced (the plan's Step 5.4 marks them superseded in DECISIONS; the files themselves were edited too because this slice now owns both). DECISIONS W14d decision 10.
  - Trace: Step 5.4.

## Blockers

None. Every plan step is `[x]`. What remains is David's and pending human verification (listed above): the device test, Google's client id, the ACS resource and the first real send, all after a native build and a deploy that no agent performs.

## Release Summary

63 paths staged with this log (about 47 source and test files, 9 docs, 3 infra files, the plan, research and this log), across `services/api`, `infra`, `apps/mobile`, `apps/web` and `docs`. No migration, no contract change (`packages/contracts` untouched; the magic-link routes and schemas already existed), no new dependency, no `scripts/spikes/` edit. Unchanged: `adapters/auth/dev_signin.py`, `features/auth/DevSignInScreen.tsx`.

Rework round 2 changed 20 of those paths again (no new path): 7 mobile source and test files, 5 API source and test files, `infra/verify.mjs`, one web test, 5 docs and this log. Still no migration, no contract change, no new dependency.

Operator notes (all David's, none performed here):

- Turning the magic link on now needs `EXPO_PUBLIC_MAGIC_LINK=on` in the build before a mailed link can be opened (the route has the flag since rework 2), and `acs` needs `magicLinkBaseUrl` set to the https link base in the same deploy, or the api answers 503 (`docs/DEPLOY.md` "Email sender" steps 5 and 7).

- The next EAS build from `preview` or `production` carries the Sign in with Apple entitlement and button. Check the capability on the App ID after it (`docs/RELEASE-IOS.md` 12.1). A new native build is needed; an update cannot carry it.
- Nothing changes on the hosted API until a deploy; with the committed parameters the api still uses the logging sender (`emailSender = 'log'`), and its env gains nothing.
- To send real mail: `docs/DEPLOY.md` "Email sender" (portal availability and price checks first, two ACS resources, a vault secret by name, three parameters plus `magicLinkBaseUrl`, deploy, a test to an address David controls, the sub-processor entry).
- Google: create the iOS client id, set it on expo.dev and in `googleAudiences`, then RT20 and RT40 on device.
- Shared files touched additively for the parallel wp7-push-client slice: `app/_layout.tsx` (one changed import line, two new `Protected` blocks), `lib/i18n/da.ts`, `en.ts` (one provider key and one appended block); `infra/main.bicep` (params after `magicLinkBaseUrl`, env entries before `spikeS2`, one line in `apiSecretNames`).
