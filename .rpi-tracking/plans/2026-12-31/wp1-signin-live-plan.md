<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-signin-live | agent: plan:wp1-signin-live -->
# Implementation Plan: wp1-signin-live (WP1 identity, the user part: a real sign-in on the TestFlight build)

**Research:** `.rpi-tracking/research/2026-12-31/wp1-signin-live-research.md`
**Date:** 2026-12-31
**Task kind:** new - STAGE-INPUT `taskKind`; research Start Gates record "Task kind: new"
Recurrence verdict: DOWN - the class "a sign-in path that exists in code but stays off in the shipped build" goes down because a jest test pins the Apple flag in every hosted `eas.json` profile, an infra verify rule pins the email switch's companions, and every hand step David owes is written in RELEASE-IOS.md and DEPLOY.md

Repository: `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-signin-live`, branch `run/wp1-signin-live`, base `232603f`. Every path below is relative to the worktree. The rules are the worktree's `CLAUDE.md`, `apps/mobile/AGENTS.md`, `services/api/AGENTS.md`, `apps/web/AGENTS.md` and `infra/AGENTS.md`. Verification is `node scripts/check.mjs` (the worktree's CLAUDE.md), never the platform's chain.

Unattended assumptions (nobody could be asked; logged here as rpi-conventions "Running unattended" says):

- P-A1. The research's four selected pieces and its assumptions A1-A4 hold; its open decisions are taken on their recommendations (magic-link UI option (a); Apple name option (a)).
- P-A2. A misconfigured `COTRAINING_EMAIL_SENDER=acs` (missing address or connection) makes `build_container` raise `ServiceUnavailable`, like a missing signing key does (`composition.py` `build_container`), so a bad hosted setting is loud, never a silent fall-back to the logging sender.
- P-A3. The web fallback page at `/auth/magic-link` never reads, shows or forwards the token: it says to open the link on the iPhone that has the app. The token stays out of web JavaScript entirely.
- P-A4. The magic-link entry in the app is behind a new flag `EXPO_PUBLIC_MAGIC_LINK`, exactly `on` turns it on, off by default, set on expo.dev (never in `eas.json`) once David has turned the API sender on. The link-opening route needs no flag: a link only exists once the sender runs.

## Overview

Make a real sign-in possible on the TestFlight build: commit the Apple flag in the hosted EAS profiles and prefill the profile name from Apple's first sign-in, keep Google configuration-driven with David's steps written down, add an Azure Communication Services Email sender behind an off-by-default switch, carry the magic link as a universal link on the existing link domain with an app route that opens it, and document every hand step.

## Objectives

### User Requirements

- "byg det hele, også bruger delen så vi kan logge ind med apple osv." — Source: cotraining-D12 (`delivery/cotraining/decisions/2026-12-31-2.md` in the platform, quoted in STAGE-INPUT `task`).
- (1) Sign in with Apple works end to end on the hosted dev environment: the capability in the app config, the Apple button in the production build, the ID token sent to `/v1/auth/apple`, the audience the hosted API checks, first-sign-in name and email handling, the profile and 16+ steps, sign-out, account deletion already landed — Source: STAGE-INPUT `task` item (1).
- (2) Google sign-in works on iOS with its client id read from configuration; a VERIFY item and David's step in `docs/RELEASE-IOS.md`; no credential in the repo — Source: `task` item (2).
- (3) The magic link has a real `EmailSender` adapter behind a config switch off by default (ACS Email at the cheapest tier, its connection from Key Vault by name; the logging sender stays the default; no new Azure resource in Bicep unless the spec requires it, otherwise David's step in `docs/DEPLOY.md`), the universal link handled by the existing web invite-links setup — Source: `task` item (3).
- (4) The dev sign-in stays as it is — Source: `task` item (4).
- Update `docs/RELEASE-IOS.md`, `docs/DEPLOY.md` with every hand step of David's, `apps/mobile/AGENTS.md`, `services/api/AGENTS.md`, and add the slice's DECISIONS section — Source: `task`.
- Bounds: no real users, synthetic only, no secrets, no deploy/az/gh/eas call, no git remote, no login to Apple/Google/Expo, no edit of `scripts/spikes/`, no migration, new dependencies only those the Expo SDK and the spec need; shared mobile files and infra edited minimally and additively — Source: `task` Bounds and Parallel.
- `node scripts/check.mjs` exits 0 with the slice staged — Source: `task` Verification.

### Derived Objectives

- The committed preview and production profiles build with the Apple entitlement and show the button — Derived from: research Evidence "Apple, mobile" (`eas.json:7-38` sets no `COTRAINING_APPLE_SIGNIN`; `app.config.ts:89,158`).
- A first Apple sign-in fills an empty display name once, from the full name only; no email scope, no stored provider email — Derived from: research Alternative B, Open Decision "Apple first-sign-in name" (a), W3 decision 7.
- A failing or slow mail send never blocks the event loop and never fails the 202 — Derived from: research Evidence "Magic link" (`commands.py:289-323`), Alternative D.
- The magic link reaches the app from a mailbox: an `https://<link domain>/auth/magic-link?token=…` link, an association component `/auth/*`, a static fallback page, and an app route that verifies the token with the existing 16+ retry — Derived from: research Selected Approach, Alternative E, `commands.py` `verify_magic_link` (link stays unconsumed on `AgeConfirmationRequired`).
- No log line, event payload or test fixture carries an address, a link, a token or a name — Derived from: research Conventions Observed (W3 decisions 6 and 8).

## Root Cause and Fix

N/A - new work (task kind new): no defect is being fixed; the gaps are features configured off or not yet built, listed in research Evidence.

## Context

### Files this plan touches

API (`services/api/`):

- `services/api/cotraining/settings.py` — modify: one key `email_send_timeout_seconds`.
- `services/api/cotraining/adapters/auth/config.py` — modify: three env names and the reader `email_sender_config()`.
- `services/api/cotraining/adapters/auth/email_acs.py` — add: `AcsEmailSender`, `parse_connection_string`, the HMAC signer, the urllib transport.
- `services/api/cotraining/adapters/auth/email_logging.py` — modify: the module docstring only (it is no longer "the only sender").
- `services/api/cotraining/composition.py` — modify: `email_sender(...)` chooser, used by `build_container`.
- `services/api/cotraining/app/identity/commands.py` — modify: `request_magic_link` sends off the loop and swallows a send failure, logged by class.
- `services/api/cotraining/app/ports.py` — read-only reference (`EmailSender`, lines 837-841; unchanged).
- `services/api/tests/auth/test_email_acs.py` — add.
- `services/api/tests/auth/test_config.py` — modify: the reader's cases.
- `services/api/tests/test_composition.py` — modify: the chooser's cases.
- `services/api/tests/app/test_identity_commands.py` — modify: the failing-sender case.
- `services/api/tests/auth/test_email_logging.py` — read-only reference (must stay green).
- `services/api/tools/scan.py`, `services/api/tools/scan_allowlist.py` — read-only reference (literal scan; no allowlist entry is planned: the timeout lives in settings).

Infra (`infra/`, additive only):

- `infra/main.bicep` — modify: params `emailSender`, `emailSenderAddress`, `emailConnectionSecretName`; their env entries and secret name.
- `infra/main.dev.bicepparam` — modify: the three params at their off values.
- `infra/verify.mjs` — modify: `NAME_ONLY_PARAMS` gains `emailConnectionSecretName`; a rule for `emailSender == 'acs'`; self-test cases.

Mobile (`apps/mobile/`):

- `apps/mobile/eas.json` — modify: `COTRAINING_APPLE_SIGNIN: "on"` in `preview` and `production`.
- `apps/mobile/app.config.ts` — modify: `EXPO_PUBLIC_MAGIC_LINK` → `extra.magicLink`.
- `apps/mobile/app.config.test.ts` — modify: the Apple-in-hosted-profiles guard, the no-Google-id-in-eas.json guard, the magic-link flag cases.
- `apps/mobile/lib/auth/flags.ts`, `flags.test.ts` — modify: `magicLinkEnabled()`.
- `apps/mobile/lib/auth/providers/apple.ts`, `apple.test.ts` — modify: `FULL_NAME` scope, `fullName` on the credential.
- `apps/mobile/lib/auth/session.ts`, `session.test.ts` — modify: `PendingCredential` union (provider or email link), the name prefill, `requestMagicLink`, `signInWithMagicLink`, `confirmAge` for a link.
- `apps/mobile/lib/auth/apple-name.ts`, `apple-name.test.ts` — add: the pure display-name builder.
- `apps/mobile/lib/auth/magic-link.ts`, `magic-link.test.ts` — add: `parseMagicLinkPath`.
- `apps/mobile/lib/auth/pending-magic-link.ts`, `pending-magic-link.test.ts` — add: the in-memory token holder.
- `apps/mobile/app/+native-intent.ts` — modify: a magic link is held and routed to `/welcome/link`.
- `apps/mobile/app/+native-intent.test.ts` — add or modify (whichever exists; Implement checks with a glob first).
- `apps/mobile/lib/api/auth.ts`, `auth.test.ts` — modify: `requestMagicLink`, `verifyMagicLink`.
- `apps/mobile/features/auth/MagicLinkRequestScreen.tsx`, `MagicLinkRequestScreen.test.tsx` — add.
- `apps/mobile/features/auth/MagicLinkOpenScreen.tsx`, `MagicLinkOpenScreen.test.tsx` — add.
- `apps/mobile/app/welcome/email.tsx`, `apps/mobile/app/welcome/link.tsx` — add: route re-exports.
- `apps/mobile/features/auth/WelcomeScreen.tsx`, `WelcomeScreen.test.tsx` — modify: the "email me a link" entry behind the flag.
- `apps/mobile/app/_layout.tsx` — modify (shared with wp7-push-client, additive): two `Stack.Screen` lines.
- `apps/mobile/features/auth/routes.test.tsx` — modify: the two routes' guards.
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — modify (shared, additive): new `auth.magicLink.*` keys.
- `apps/mobile/lib/i18n/catalogues.test.ts` — read-only reference (key parity).
- `apps/mobile/lib/pact/invite-link.ts`, `apps/mobile/lib/pact/pending-invite.ts` — read-only reference (the pattern; unchanged).
- `apps/mobile/features/profile/ProfileScreen.tsx` — read-only reference (`DISPLAY_NAME_MAX = 50`).

Web (`apps/web/`):

- `apps/web/scripts/write-association.mjs`, `write-association.test.mjs` — modify: component `/auth/*`.
- `apps/web/public/staticwebapp.config.json` — modify: headers for `/auth/*` and `/en/auth/*`.
- `apps/web/app/(da)/auth/magic-link/page.tsx`, `apps/web/app/(en)/en/auth/magic-link/page.tsx` — add.
- `apps/web/components/MagicLinkPage.tsx` — add.
- `apps/web/lib/copy.ts`, `apps/web/lib/copy.test.mjs` — modify: the page's copy keys in both locales.
- `apps/web/scripts/verify-export.mjs`, `verify-export.test.mjs` — modify: the two pages exist, carry `no-referrer`, and hold no script that reads `location.search`.

Docs:

- `docs/RELEASE-IOS.md` — modify: Apple capability check, Google client, magic-link flag, link domain, new native build.
- `docs/DEPLOY.md` — modify: the email switch hand steps and the settings table rows.
- `docs/DECISIONS.md` — modify: section "W14d decisions (slice wp1-signin-live, 2026-12-31)"; mark W4 decision 7 ("No magic link on screen 1") as superseded by it.
- `apps/mobile/AGENTS.md`, `services/api/AGENTS.md`, `apps/web/AGENTS.md` — modify.
- `docs/STORE-METADATA.md` — read-only reference (VERIFY lines 119, 177 stay David's).

Not touched: `scripts/spikes/`, `packages/contracts/` (no API surface change: the magic-link routes and schemas exist, `schema.d.ts:1412-1418`), migrations, `services/api/cotraining/adapters/auth/dev_signin.py`, `apps/mobile/features/auth/DevSignInScreen.tsx`.

### Standards to follow

- `CLAUDE.md` (worktree) — no secrets; numbers in `cotraining.settings`; time and randomness injected; `node scripts/check.mjs` is the verification.
- `services/api/AGENTS.md` — a blocking port call runs with `asyncio.to_thread`; a network adapter takes its transport as an argument and no test opens a socket; logs and events carry ids only; request caps.
- `apps/mobile/AGENTS.md` — route files only re-export screens; credentials in memory or Keychain only, never AsyncStorage (`no-async-storage.test.ts`); typed i18n catalogues in both locales.
- `apps/web/AGENTS.md` — zero runtime calls beyond the preview; ids from configuration only; no cookie, no storage.
- `infra/AGENTS.md` and `infra/verify.mjs` — a secret reaches a container by Key Vault name through `secretRef`; a name-only parameter is checked against the vault name shape.

### External dependencies

- `expo-apple-authentication` — already a dependency; `AppleAuthenticationScope.FULL_NAME`, `credential.fullName` (Expo SDK docs). No new package.
- Azure Communication Services Email REST — HMAC-SHA256 signing per https://learn.microsoft.com/en-us/azure/communication-services/tutorials/hmac-header-tutorial (verified 2026-12-31 in research). Endpoint `POST {endpoint}/emails:send?api-version=2023-03-31`, body `senderAddress`, `recipients.to[].address`, `content.subject`/`plainText`, 202 on accept: VERIFY (not verified in research; Open Decisions).
- Python standard library only (`base64`, `hashlib`, `hmac`, `json`, `urllib.request`, `email.utils`). No new Python package.
- EAS capability sync, https://docs.expo.dev/build-reference/ios-capabilities/ (verified 2026-12-31).

## Adjacent Code

- `services/api/cotraining/adapters/auth/email_logging.py` — the other `EmailSender`; it stays the default and its test stays as is; only its docstring changes.
- `services/api/cotraining/app/identity/commands.py:225-270` — `sign_in_with_provider` already calls the verifier with `asyncio.to_thread`; the magic-link send copies that shape. Unchanged.
- `services/api/cotraining/app/identity/commands.py:325-355` — `verify_magic_link` leaves the link unconsumed on `AgeConfirmationRequired`, which is what lets the app retry after screen 2; unchanged.
- `services/api/cotraining/http/auth.py:203-240` — the request and verify routes; unchanged (always 202; 401 and 422 mapping).
- `apps/mobile/app/+native-intent.ts` / `lib/pact/invite-link.ts` — invite parsing stays first-match on `/i/`; the magic-link parser runs before it on `/auth/magic-link` only, so neither shape is read as the other.
- `apps/mobile/app.config.ts:158` `stripAppleSignInEntitlement` — unchanged: still strips without the flag (development profile keeps it off).
- `apps/mobile/app.config.test.ts:169-180` — the dev-sign-in eas.json guards; unchanged and must stay green (no profile but development sets `EXPO_PUBLIC_DEV_SIGNIN`).
- `infra/main.bicep:509-530` — the identity env entries (`appleAudiences`, `googleAudiences`, `magicLinkBaseUrl`); unchanged; the new entries are appended in the same `union`.
- `apps/web/components/InvitePage.tsx` — the invite page; unchanged.

## Simplest Version Considered

The smallest change that meets the four items: set `COTRAINING_APPLE_SIGNIN=on` in two `eas.json` profiles, add `AcsEmailSender` with its switch, and write the hand steps. That leaves the magic link unusable (a `cotraining://` link is not tappable in common mail clients, and nothing in the app can request or open one) and a first Apple sign-in with a nameless profile the partner sees as null. This plan adds: the universal link with its association component, fallback page and app route (because item 3 asks for the link "handled by the existing web invite-links setup" and AC-1.2 says the link works); the off-the-loop, never-failing send (because a blocking or raising sender stalls the loop or answers 500 with a live link nobody got); the name prefill (because item 1 names first-sign-in name handling); and the drift guards (the recurrence verdict).

## Implementation Checklist

### [ ] Phase 1: The API email sender

<!-- parallelizable: true -->

- [ ] Step 1.1: Add `email_send_timeout_seconds: int = 10  # W14d: one ACS send` to `Settings` at `services/api/cotraining/settings.py`, beside the magic-link keys (lines 140-145)
  - Why: research Conventions Observed ("Numeric rules live in settings.py"; `tools/scan.py` LIT001)
  - Success: `Settings().email_send_timeout_seconds == 10`; `tests/test_settings.py` stays green
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 1.2: Add to `services/api/cotraining/adapters/auth/config.py` the names `EMAIL_SENDER_ENV = "COTRAINING_EMAIL_SENDER"`, `EMAIL_SENDER_ADDRESS_ENV = "COTRAINING_EMAIL_SENDER_ADDRESS"`, `ACS_EMAIL_CONNECTION_ENV = "COTRAINING_ACS_EMAIL_CONNECTION"` (with `# noqa: S105 - a variable name` as `DEV_SIGNIN_PASSPHRASE_ENV` has), a frozen dataclass `EmailSenderConfig(kind: Literal["log", "acs"], sender_address: str | None, connection: str | None)` and `email_sender_config()`: unset, empty or `log` → `kind="log"`; exactly `acs` → requires both other variables non-empty, else `AuthNotConfigured` naming the missing variable; any other value → `AuthNotConfigured(f"{EMAIL_SENDER_ENV} must be log or acs")`. No message holds a value.
  - Why: research Selected Approach ("selected by `COTRAINING_EMAIL_SENDER=acs`"), Pattern reference `config.py:62-98`; user requirement (3) "off by default"
  - Success: the reader returns `log` with nothing set and raises naming the variable on each bad case
  - Validation: `uv run --directory services/api pytest tests/auth/test_config.py`
- [ ] Step 1.3: Add `services/api/cotraining/adapters/auth/email_acs.py`: `parse_connection_string(text) -> AcsConnection(endpoint, access_key)` (keys `endpoint` and `accesskey`, case-insensitive, `https` endpoint only; `ValueError` naming the missing key, never the value); `sign_request(method, path_and_query, host, date, body, access_key) -> dict[str,str]` (`x-ms-date`, `x-ms-content-sha256` = base64 SHA-256 of body, `Authorization: HMAC-SHA256 SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature=<base64 HMAC-SHA256(base64-decoded key, "POST\n<path>\n<date>;<host>;<hash>")>`); `EmailTransport = Callable[[str, bytes, Mapping[str, str], float], int]` and `urllib_transport` (the only network code; returns the status, raises nothing but `OSError`/`urllib.error` which the sender wraps); `class AcsEmailSender` implementing `EmailSender.send_magic_link(*, to, link, link_id)`: builds a plain-text bilingual body (Danish first, then English; the link; the expiry from `settings.magic_link_minutes`), posts to `/emails:send?api-version=2023-03-31` with the date from the injected `Clock` (`email.utils.format_datetime(..., usegmt=True)`), raises `EmailSendFailed(status)` on anything but 202 and wraps transport errors in `EmailSendFailed`; logs `magic link sent link_id=%s` at INFO and never the address, link, token or key. Module constant `API_VERSION = "2023-03-31"` (a string, outside LIT001).
  - Why: research Selected Approach, Alternative C (stdlib REST over an injected transport), External (HMAC tutorial); user requirement (3) "real EmailSender adapter … ACS"
  - Success: the module imports no third-party package; `mypy` strict is clean
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.4: Add `services/api/tests/auth/test_email_acs.py`: (a) a known-answer signature test with a synthetic base64 key (generated in the test from a fixed byte string, never a real key) against a value computed independently in the test with `hmac`/`hashlib` from the documented string-to-sign; (b) the request a fake transport receives: URL, headers present, JSON body with `senderAddress`, one recipient `to[0].address`, `content.subject`, `content.plainText` containing the link; (c) 202 returns, 400/401/500 raise `EmailSendFailed`; (d) a transport raising `OSError` raises `EmailSendFailed`; (e) `caplog` holds the link id and never the synthetic address `tester@example.test`, the link or the token; (f) `parse_connection_string` refuses a missing `accesskey`, a missing `endpoint` and an `http://` endpoint, with no value in the message. No socket is opened (fake transport only).
  - Why: research Conventions Observed ("no test opens a socket"; "logs carry ids"); user requirement "no secrets"
  - Success: the new tests pass
  - Validation: `uv run --directory services/api pytest tests/auth/test_email_acs.py`
- [ ] Step 1.5: Add `email_sender(clock: Clock, settings: Settings) -> EmailSender` to `services/api/cotraining/composition.py` (beside `crash_reporter`): `log` → `LoggingEmailSender()`; `acs` → `AcsEmailSender(parse_connection_string(cfg.connection), cfg.sender_address, clock, settings, urllib_transport)`. In `build_container` call `config.email_sender_config()` inside the existing `try` (a `ValueError` from the connection string is caught there too: add `ValueError` to that `except` tuple only if Implement finds no narrower spot; otherwise raise `AuthNotConfigured` from the parser call) and replace `email_sender=LoggingEmailSender()` (line 148) with `email_sender=email_sender(clock, settings)`. The clock is created before the call (move the call after `clock = SystemClock()`, line 131, inside its own `try` mapping to `ServiceUnavailable` the same way).
  - Why: research Implementation impact (`composition.py` "choose the sender"); assumption P-A2
  - Success: unset env gives `LoggingEmailSender`; `acs` with synthetic values gives `AcsEmailSender`; `acs` without the address raises `ServiceUnavailable`
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 1.6: Add those three cases to `services/api/tests/test_composition.py` with `monkeypatch.setenv` and a synthetic connection string `endpoint=https://acs.example.test/;accesskey=<base64 of a fixed test byte string>`; assert no network is touched (the transport is not called at build time).
  - Why: Step 1.5
  - Success: the three cases pass
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 1.7: In `services/api/cotraining/app/identity/commands.py` `request_magic_link` (lines 320-323), replace the direct call with `try: await asyncio.to_thread(self._email.send_magic_link, to=address, link=..., link_id=link_id)` / `except Exception as err:  # noqa: BLE001 - a failed send never fails the 202` `_log.warning("magic link send failed link_id=%s error=%s", link_id, type(err).__name__)`. Add a module logger if the file has none (`logging.getLogger(__name__)`).
  - Why: research Evidence "Magic link" (`commands.py:289-323`, W3 decision 19), Alternative D
  - Success: a raising sender leaves `request_magic_link` returning `None`, the link row committed, one WARNING with the class name and link id
  - Validation: `uv run --directory services/api pytest tests/app/test_identity_commands.py`
- [ ] Step 1.8: Add to `services/api/tests/app/test_identity_commands.py` (using `tests/app/identity_support.py`'s builders) a test with a sender that raises `RuntimeError`: the call returns, the store holds the link, `caplog` has `RuntimeError` and the link id and not the address; and a test that the sender ran in a worker thread (`threading.get_ident()` recorded by the fake differs from the loop's).
  - Why: Step 1.7
  - Success: both tests pass; every existing magic-link test still passes
  - Validation: `uv run --directory services/api pytest tests/app/test_identity_commands.py tests/auth`
- [ ] Step 1.9: Update the docstring of `services/api/cotraining/adapters/auth/email_logging.py` (lines 1-6): the default sender; `email_acs.py` is the real one behind `COTRAINING_EMAIL_SENDER=acs` (W14d).
  - Why: CLAUDE.md "docs ship with the code"
  - Success: docstring names both senders
  - Validation: `uv run --directory services/api ruff check`

### [ ] Phase 2: Infra parameters (no resource)

<!-- parallelizable: true -->

- [ ] Step 2.1: Append to `infra/main.bicep`, after `magicLinkBaseUrl` (line 55): `@allowed(['log', 'acs']) @description('COTRAINING_EMAIL_SENDER: log (default, sends nothing) or acs.') param emailSender string = 'log'`; `@description('COTRAINING_EMAIL_SENDER_ADDRESS: the ACS sender, e.g. DoNotReply@<domain>.') param emailSenderAddress string = ''`; `@description('Key Vault secret NAME holding the ACS connection string (never the value).') param emailConnectionSecretName string = ''`. In `apiSecretNames` (line 434) add `emailSender == 'acs' && !empty(emailConnectionSecretName) ? [emailConnectionSecretName] : []`; in the api env `union` (after the dev-sign-in entries, before `spikeS2`) add, only when `emailSender == 'acs'`, `COTRAINING_EMAIL_SENDER` = `emailSender`, `COTRAINING_EMAIL_SENDER_ADDRESS` = `emailSenderAddress`, `COTRAINING_ACS_EMAIL_CONNECTION` with `secretRef: emailConnectionSecretName`. No `resource` is added.
  - Why: research Implementation impact (three additive parameters, no resource); user requirement (3) "connection from Key Vault by name … no new Azure resource in Bicep"
  - Success: the template builds; with defaults it emits no new env entry
  - Validation: `node infra/verify.mjs` (needs the Bicep CLI; run through `node scripts/check.mjs`)
- [ ] Step 2.2: Append to `infra/main.dev.bicepparam` (after line 33) `param emailSender = 'log'`, `param emailSenderAddress = ''`, `param emailConnectionSecretName = ''` with a comment pointing to `docs/DEPLOY.md` "Email sender".
  - Why: user requirement (3) "off by default"
  - Success: the committed dev parameters keep the logging sender
  - Validation: `node infra/verify.mjs`
- [ ] Step 2.3: In `infra/verify.mjs` add `emailConnectionSecretName` to `NAME_ONLY_PARAMS` (line 57), and a rule beside the dev-sign-in rule (line ~205): when `paramLiteral(paramText, 'emailSender') === 'acs'`, both `emailSenderAddress` and `emailConnectionSecretName` must be non-empty, and `emailSenderAddress` must look like an address (`/^[^@\s]+@[^@\s]+$/`); add self-test cases (acs with both set passes; acs without the secret name fails; acs without the address fails; a secret-shaped value in `emailConnectionSecretName` is refused by the name-only check) to the self-test list (lines ~390-510).
  - Why: research Pattern reference (`verify.mjs:57,212`); recurrence verdict (the switch's companions are pinned)
  - Success: `node infra/verify.mjs --self-test` (the mode `check.mjs` runs; Implement confirms the exact flag in `scripts/check.mjs`) passes with the new cases counted
  - Validation: `node scripts/check.mjs` steps "infra verify self-test" and "infra verify"

### [ ] Phase 3: Apple on the hosted builds

<!-- parallelizable: true -->

- [ ] Step 3.1: In `apps/mobile/eas.json` add `"COTRAINING_APPLE_SIGNIN": "on"` to `build.preview.env` and `build.production.env`; leave `development` unchanged.
  - Why: research Evidence "Apple, mobile" (`eas.json:7-38`, `app.config.ts:89,158`), Alternative A rejected; user requirement (1) "the Apple button shown in the production build"
  - Success: `buildConfig(eas.build.production.env, base).extra.appleSignIn === true` and the plugin list holds `expo-apple-authentication`
  - Validation: `npm test -w @cotraining/mobile -- app.config`
- [ ] Step 3.2: In `apps/mobile/app.config.test.ts` (after line 180) add: (a) "Apple sign-in is on in every hosted profile": for `preview` and `production`, `env.COTRAINING_APPLE_SIGNIN === 'on'`, `extra.appleSignIn === true`, and the config is not stripped (the entitlement mod is absent); (b) "no eas.json profile commits a Google client id": no profile env has `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` (it comes from expo.dev, RELEASE-IOS.md); the existing dev-sign-in guards stay as they are.
  - Why: recurrence verdict; research Conventions Observed (a test reads `eas.json` to pin a switch); user requirement (2) "client id read from configuration … no credential in the repo"
  - Success: the tests pass, and fail when the line from Step 3.1 is removed (negative control, Testing)
  - Validation: `npm test -w @cotraining/mobile -- app.config`
- [ ] Step 3.3: Add `apps/mobile/lib/auth/apple-name.ts`: `displayNameFromApple(fullName: { givenName?: string | null; familyName?: string | null; nickname?: string | null } | null | undefined): string | null` — given + family joined by one space, trimmed, whitespace collapsed, cut to 50 characters (export `DISPLAY_NAME_MAX` from here and import it in nothing else in this slice; ProfileScreen keeps its own constant, noted in DECISIONS), `null` when empty. Add `apple-name.test.ts` with synthetic names (`Test Person`, given only, family only, all null, 60 characters).
  - Why: research Open Decision "Apple first-sign-in name" (a); `ProfileScreen.tsx:19` (50)
  - Success: the pure function's cases pass
  - Validation: `npm test -w @cotraining/mobile -- apple-name`
- [ ] Step 3.4: In `apps/mobile/lib/auth/providers/apple.ts` request `requestedScopes: [AppleAuthentication.AppleAuthenticationScope.FULL_NAME]` (line 33) and return `displayName: displayNameFromApple(result.fullName)` on the credential (line 37); update the file's header comment ("No name or email scope" → "the full name only, never the email"). Update `apple.test.ts`: the scope passed, a credential with and without a name.
  - Why: research Alternative B (name only), A4; user requirement (1) "first-sign-in name and email handling"
  - Success: the mocked `signInAsync` receives `[FULL_NAME]`; the email scope is never requested
  - Validation: `npm test -w @cotraining/mobile -- providers/apple`
- [ ] Step 3.5: In `apps/mobile/lib/auth/session.ts` change `PendingCredential` (line 31) to `{ provider: Provider; idToken: string; nonce: string; displayName?: string | null } | { provider: 'email'; linkToken: string }` (the email arm is used in Phase 4; `providerSignIn` narrows on `provider !== 'email'`), and in `completeSignIn` take an optional `displayName`: after `getMe`, when `me.display_name` is null or empty and `displayName` is non-null, call `deps.api.updateMe(base, access, { display_name: displayName })` once and apply its result; a failure there is swallowed like the profile read (the sign-in succeeded). Pass the credential's `displayName` from `signInWithProvider` and `confirmAge`. The name is never written to the token store or any log.
  - Why: research Implementation impact (`session.ts`: carry `fullName`, `PATCH /v1/me` when empty); user requirement (1) "the profile and 16+ steps"
  - Success: session tests below pass; the existing session tests stay green
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/session`
- [ ] Step 3.6: Add to `apps/mobile/lib/auth/session.test.ts`: a first sign-in with a name and an empty profile patches once; a profile that has a name is not patched; a 16+ retry (`age-needed` then `confirmAge`) still patches; a failing patch leaves `status: 'signed-in'`; the token store's saved value never contains the name.
  - Why: Step 3.5
  - Success: the new cases pass
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/session`

### [ ] Phase 4: The magic link as a universal link

<!-- parallelizable: false -->

- [ ] Step 4.1: In `apps/web/scripts/write-association.mjs` add `export const AUTH_COMPONENT = '/auth/*'` and emit `components: [{ '/': INVITE_COMPONENT }, { '/': AUTH_COMPONENT }]` (line 70); update the header comment. Update `write-association.test.mjs` to expect both components.
  - Why: research A3, Alternative E (second component on the same domain and file)
  - Success: the written `apple-app-site-association` lists `/i/*` and `/auth/*`
  - Validation: `node --test apps/web/scripts/write-association.test.mjs`
- [ ] Step 4.2: Add `apps/web/components/MagicLinkPage.tsx` (a server component, no `'use client'`, no script): a heading and one paragraph saying the link opens in the CoTraining app on the iPhone it was requested on, and that this page does not sign anyone in; copy from `COPY[locale]` keys `magicLinkHeading`, `magicLinkBody` added to both locales in `apps/web/lib/copy.ts` (and `copy.test.mjs` if it enumerates keys). Add `apps/web/app/(da)/auth/magic-link/page.tsx` and `apps/web/app/(en)/en/auth/magic-link/page.tsx` with `metadata = { referrer: 'no-referrer', robots: { index: false, follow: false } }`, as `app/(da)/i/[code]/page.tsx` does.
  - Why: research Implementation impact ("a static page"), assumption P-A3; Alternative E ("a web fallback for a phone without the app")
  - Success: `next build` writes `out/auth/magic-link/index.html` and `out/en/auth/magic-link/index.html` (`trailingSlash: true`, `next.config.mjs:14`)
  - Validation: `node scripts/check.mjs` step "web build"; `npm run build -w @cotraining/web`
- [ ] Step 4.3: In `apps/web/public/staticwebapp.config.json` add routes `/en/auth/*` and `/auth/*` (before the association routes) with headers `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, no rewrite (the pages are real files).
  - Why: the token is in the query string (research Evidence "Magic link", `config.py:31,98` `_with_token`): no referrer, no cache
  - Success: the JSON parses and holds both routes
  - Validation: `node --test apps/web/scripts/verify-export.test.mjs`
- [ ] Step 4.4: In `apps/web/scripts/verify-export.mjs` require the two magic-link pages to exist with `lang` `da`/`en`, to carry `<meta name="referrer" content="no-referrer">`, and to contain no `location.search` and no `token` read (a plain text scan of the page's HTML and the chunks it names; if naming chunks is not practical, scan the HTML only and say so in the changes log); extend `verify-export.test.mjs` with a passing export and one failing case per rule.
  - Why: assumption P-A3; research Conventions Observed (a check pins a rule)
  - Success: the verifier fails on a planted page without the meta tag, passes on the real export
  - Validation: `node --test apps/web/scripts/verify-export.test.mjs`
- [ ] Step 4.5: Add `apps/mobile/lib/auth/magic-link.ts`: `parseMagicLinkPath(path: string): string | null` for `cotraining://auth/magic-link?token=…`, `/auth/magic-link?token=…` (expo-router's path form) and `https://<any host>/auth/magic-link?token=…`; the token must be 1 to 512 characters of `[A-Za-z0-9_-]` (the opaque token's URL-safe alphabet; Implement confirms against `new_opaque_token` in `services/api/cotraining/app/identity/secrets_util.py` and uses the API's `credential_field_max_chars` value if it is smaller); anything else → `null`; never throws. Add `apps/mobile/lib/auth/pending-magic-link.ts`, a zustand holder with `hold`, `take` (once), `clear`, in memory only, mirroring `lib/pact/pending-invite.ts`. Tests for both, with synthetic tokens; `/i/abc` is `null` here.
  - Why: research Implementation impact (`+native-intent.ts`, a signed-out route); Conventions (credentials in memory only)
  - Success: parser and holder tests pass; `no-async-storage.test.ts` stays green
  - Validation: `npm test -w @cotraining/mobile -- magic-link`
- [ ] Step 4.6: In `apps/mobile/app/+native-intent.ts` try `parseMagicLinkPath(path)` first: a token → `usePendingMagicLink.getState().hold(token)` and return `'/welcome/link'`; otherwise the invite branch as today. Update the header comment. Add or extend the native-intent test: a magic link routes to `/welcome/link` and holds the token; an invite link is unchanged; garbage passes through.
  - Why: research Selected Approach ("an app route that verifies it"), Pattern reference (`+native-intent.ts`)
  - Success: the tests pass; the existing invite behaviour is unchanged
  - Validation: `npm test -w @cotraining/mobile -- native-intent`
- [ ] Step 4.7: In `apps/mobile/lib/api/auth.ts` add `requestMagicLink(baseUrl, body: Schemas['MagicLinkRequest'], fetchImpl?)` (resolves on 202) and `verifyMagicLink(baseUrl, body: Schemas['MagicLinkVerify'], fetchImpl?) -> TokenPair`, following `signInWithProviderToken`'s error mapping (401, 422 `age-required`, 503). Tests in `auth.test.ts` with a fake fetch.
  - Why: research Evidence ("`lib/api/auth.ts` has no `requestMagicLink` or `verifyMagicLink`"); contract types exist (`schema.d.ts:1412-1418`)
  - Success: the request body and the error kinds match the provider sign-in's
  - Validation: `npm test -w @cotraining/mobile -- lib/api/auth`
- [ ] Step 4.8: In `apps/mobile/lib/auth/session.ts` add `requestMagicLink(email): Promise<Outcome>` and `signInWithMagicLink(linkToken): Promise<Outcome>` (verify with `age_confirmed_16_plus: false`; a 422 `age-required` sets `status: 'age-needed'` and `pending: { provider: 'email', linkToken }`; `confirmAge` verifies the held link with `true`; a 401 → `signed-out` with notice `auth.error.expired`); extend `SessionDeps.api` with the two calls; clear the pending magic-link holder on sign-out. Tests in `session.test.ts`: success, age retry, expired link, used link.
  - Why: research Evidence (`verify_magic_link` keeps the link on age-required; `session.ts:178-196` the provider retry pattern); user requirement (1) "16+ steps"
  - Success: the new cases pass; the provider and dev cases stay green
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/session`
- [ ] Step 4.9: In `apps/mobile/app.config.ts` read `EXPO_PUBLIC_MAGIC_LINK === 'on'` into `extra.magicLink` (next to `devSignIn`, line 87); in `lib/auth/flags.ts` add `magicLinkEnabled()` (`extra().magicLink === true`). Tests in `app.config.test.ts` (off for `'off'`, `'On'`, `''`; on for `'on'`; set by no `eas.json` profile) and `flags.test.ts`.
  - Why: assumption P-A4; research Open Decision "Magic link UI" ("`EXPO_PUBLIC_MAGIC_LINK=on`, a new flag, off by default")
  - Success: flag cases pass
  - Validation: `npm test -w @cotraining/mobile -- app.config flags`
- [ ] Step 4.10: Add `apps/mobile/features/auth/MagicLinkRequestScreen.tsx` (an email field, a send button, then the "check your mail" state whatever the API answers, since the API always answers 202; a 503 or network failure shows the existing `auth.error.*` text) and `apps/mobile/features/auth/MagicLinkOpenScreen.tsx` (on mount `usePendingMagicLink.take()`; none → the "link no longer valid" text and a back link to `/welcome`; one → `signInWithMagicLink`; the guards then move the user to `welcome/age` or home). Use the existing `features/auth/ui.tsx` components and design tokens only. Route files `apps/mobile/app/welcome/email.tsx` and `apps/mobile/app/welcome/link.tsx` re-export them. Tests for both screens with React Native Testing Library and synthetic `tester@example.test`.
  - Why: research Open Decision "Magic link UI" (a); `apps/mobile/AGENTS.md` (route files re-export)
  - Success: screen tests pass
  - Validation: `npm test -w @cotraining/mobile -- MagicLink`
- [ ] Step 4.11: In `apps/mobile/features/auth/WelcomeScreen.tsx` add, below the provider buttons, a text link `auth.magicLink.entry` to `/welcome/email`, rendered only when `magicLinkEnabled()`; tests in `WelcomeScreen.test.tsx` (absent by default, present with the flag).
  - Why: research Open Decision "Magic link UI" (a: "the entry stays off unless the email switch is on")
  - Success: tests pass; the Apple and Google parts of the screen are unchanged
  - Validation: `npm test -w @cotraining/mobile -- WelcomeScreen`
- [ ] Step 4.12: In `apps/mobile/app/_layout.tsx` add, additively, `<Stack.Screen name="welcome/link" />` inside the existing `signedOut` `Stack.Protected` (line 59) and a new `<Stack.Protected guard={magicLinkEnabled() && signedOut}><Stack.Screen name="welcome/email" /></Stack.Protected>` after the dev one (line 66). No other line of the file changes. Extend `features/auth/routes.test.tsx`: `welcome/email` unreachable with the flag off (negative control, as for the dev route), reachable with it on; `welcome/link` reachable signed out, not signed in.
  - Why: task "Parallel" (shared file, minimal and additive); research Implementation impact
  - Success: route tests pass
  - Validation: `npm test -w @cotraining/mobile -- routes`
- [ ] Step 4.13: Add the `auth.magicLink.*` keys (entry, request title, email label, send, sent, open title, invalid, back) to `apps/mobile/lib/i18n/da.ts` and `en.ts`, appended at the end of the `auth` block only.
  - Why: task "Parallel" (`lib/i18n` additive); `catalogues.test.ts` parity
  - Success: `tsc --noEmit` and `catalogues.test.ts` pass
  - Validation: `npm run typecheck -w @cotraining/mobile`; `npm test -w @cotraining/mobile -- catalogues`

### [ ] Phase 5: Docs and decisions

<!-- parallelizable: false -->

- [ ] Step 5.1: `docs/RELEASE-IOS.md`: in "Steps" add David's hand steps, each marked VERIFY where unproven: (a) the first signed build with `COTRAINING_APPLE_SIGNIN=on` (now in `eas.json`) — confirm in the Apple Developer portal that App ID `dk.dsgit.cotraining` lists Sign in with Apple (EAS syncs it from the entitlement unless `EXPO_NO_CAPABILITY_SYNC=1`); (b) Google: create the iOS OAuth client in Google Cloud for bundle id `dk.dsgit.cotraining`, set `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` on expo.dev (never in `eas.json`), set `googleAudiences` in `infra/main.dev.bicepparam` to the same id, deploy; then the device checks RT20 and RT40 (W4 decision 15); (c) the link domain: `COTRAINING_LINK_DOMAIN` on expo.dev, the same host in `COTRAINING_APPLE_APP_IDS` for the web deploy; (d) `EXPO_PUBLIC_MAGIC_LINK=on` on expo.dev only after the API sender is on; (e) a new native build and TestFlight upload, because the entitlement, URL schemes and associated domains are native and an update cannot carry them; (f) a device test with David's own Apple ID: sign in, 16+, name prefilled, sign out, sign in again (existing user, no 16+ screen), delete account. Update the Configuration table rows for `COTRAINING_APPLE_SIGNIN` (on in preview and production) and add `EXPO_PUBLIC_MAGIC_LINK`.
  - Why: user requirement "Update docs/RELEASE-IOS.md … with every hand step of David's"; research Open Decisions (Apple capability, Google, a new native build)
  - Success: each of (a)-(f) is a numbered step; the table names both variables
  - Validation: `(manual verification)` — Review reads it
- [ ] Step 5.2: `docs/DEPLOY.md`: a section "Email sender (magic link)" with David's steps: check in the portal that a new Email Communication Services resource can still be created (the 2026-10-23 banner, VERIFY); create it and an Azure-managed domain, connect it to a Communication Services resource in `swedencentral`'s data location (Europe), pay as you go (price per email VERIFY, no spend beyond the spec's targets without David's decision); store the connection string in Key Vault under a name (e.g. `acs-email-connection`); set `emailSender = 'acs'`, `emailSenderAddress`, `emailConnectionSecretName` and `magicLinkBaseUrl = 'https://<link domain>/auth/magic-link'`; deploy; request a link for a synthetic `@example.test`-style tester he controls before any real user (real users wait for C1 to C4); add the provider to the sub-processor register (platform, O-P2). Add the four rows to "The api's settings" table (line ~43).
  - Why: user requirement (3) "otherwise David's step in docs/DEPLOY.md"; research Open Decisions "ACS availability", "Price"
  - Success: the section and the rows exist; no value in them is a secret
  - Validation: `(manual verification)`; `node scripts/secret-scan.mjs` runs in `check.mjs`
- [ ] Step 5.3: `services/api/AGENTS.md`: the identity paragraph names `AcsEmailSender` behind `COTRAINING_EMAIL_SENDER=acs`, the off-loop never-failing send; the env table (line ~64) gains the three variables. `apps/mobile/AGENTS.md`: Apple on in hosted profiles (pinned by test), the name prefill, the magic-link routes and `EXPO_PUBLIC_MAGIC_LINK`, the held token. `apps/web/AGENTS.md`: the `/auth/*` component and the token-free fallback page.
  - Why: CLAUDE.md non-negotiable 7 (AGENTS.md ship with the code); user requirement
  - Success: each file names its new pieces
  - Validation: `(manual verification)`
- [ ] Step 5.4: `docs/DECISIONS.md`: append "## W14d decisions (slice wp1-signin-live, 2026-12-31)" before "## David's decisions" (line 1121), one numbered decision per choice: Apple flag committed (why not expo.dev), full name only and the one-time prefill, the ACS REST sender with stdlib and injected transport, send off-loop and never failing (closes W3 decision 19), the `/auth/*` component and token-free page, the in-app magic-link entry as a recorded UX-SPEC deviation behind its flag (supersedes W4 decision 7), the misconfigured-sender-is-503 rule (P-A2), the VERIFY items; and add "superseded by W14d decision N" to W4 decision 7. Also mark the stale "no dev sign-in screen yet" sentences the research names (W4 decision 12) as superseded, one line each.
  - Why: user requirement "add the slice's DECISIONS section"; research Implementation impact (Docs)
  - Success: the section exists with one entry per decision above
  - Validation: `(manual verification)`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Install as CLAUDE.md says (`uv sync --project services/api`, `npm ci`) if the worktree lacks them, stage the slice (`git -C C:/dev/af-wt/wp1-signin-live add -A`, staging only, never a commit), then run `node scripts/check.mjs` from the worktree root.
  - Commands: `uv sync --project services/api`; `npm ci`; `node scripts/check.mjs`
  - Success: exit 0. If it fails only in `tests/db` with `XX000` on `ct_owner` or a deadlock, or a jest timeout under load: wait, rerun, up to 12 times, and note each retry in the changes log (task "Parallel").
- [ ] Step 6.2: Fix minor issues inline (ruff, format, eslint, tsc, a missed i18n key).
- [ ] Step 6.3: For anything beyond minor (a failing infra verify rule that needs a template redesign, a contract drift, a guard test failing on another slice's file): stop, document it in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole verification passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification.
- Hosted profiles carry Apple and no Google id — Command: `npm test -w @cotraining/mobile -- app.config` — Traces to: user requirements (1), (2).
- The ACS sender signs, posts and logs ids only, with no socket — Command: `uv run --directory services/api pytest tests/auth/test_email_acs.py` — Traces to: user requirement (3).
- The default sender is still the logging one; `acs` needs its companions — Command: `uv run --directory services/api pytest tests/test_composition.py tests/auth/test_config.py` — Traces to: user requirement (3) "off by default".
- A failing send never fails the request — Command: `uv run --directory services/api pytest tests/app/test_identity_commands.py` — Traces to: research Alternative D.
- The association and fallback pages — Command: `node --test apps/web/scripts/write-association.test.mjs apps/web/scripts/verify-export.test.mjs` — Traces to: research A3, P-A3.
- The infra rules — Command: `node scripts/check.mjs` steps "infra verify self-test", "infra verify" — Traces to: user requirement (3).
- The dev sign-in is unchanged — Command: `uv run --directory services/api pytest tests/auth/test_dev_signin.py` and `npm test -w @cotraining/mobile -- DevSignIn routes app.config` — Traces to: user requirement (4).

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Sign in with Apple on a TestFlight build against the hosted dev API with David's own Apple ID: 16+ screen, name prefilled, sign-out, sign-in again, account deletion — How to verify: RELEASE-IOS.md step (f) after a new native build and a deploy (both David's) — Traces to: user requirement (1).
- The hosted API accepts the native token's `aud` (the bundle id) — How to verify: the same device test answers 200, not 401 — Traces to: research Evidence "Apple, API" (VERIFY on device).
- Google sign-in on iOS — How to verify: after David creates the client id and sets both values, RT20 and RT40 on device — Traces to: user requirement (2).
- A real magic-link mail arrives and opens the app — How to verify: after DEPLOY.md "Email sender" steps, request a link to an address David controls, tap it on the iPhone — Traces to: user requirement (3).
- The ACS send endpoint, body shape and api-version are current, and Email can still be created — How to verify: David's portal check and the first real send — Traces to: research External (VERIFY).

## Testing

Characterisation first: before changing `request_magic_link`, `providerSignIn`/`completeSignIn` and `+native-intent.ts`, Implement runs their existing suites (`tests/app/test_identity_commands.py`, `tests/auth`, `lib/auth/session.test.ts`, `features/auth/routes.test.tsx`, the native-intent and invite tests) green at the base and keeps them unchanged; every behaviour they pin (always 202, single-use link, unconsumed on age-required, invite routing, dev route unreachable with the flag off) is preserved as an acceptance criterion (CLAUDE.md non-negotiable 2).

Suites: pytest (unit and app, no database change; `tests/db` runs in `check.mjs` unchanged), jest-expo for mobile, `node --test` for the web scripts and `scripts/`, `infra/verify.mjs` self-test, ruff, mypy strict, eslint and tsc for mobile and web, the secret scan.

Negative controls (Implement runs each once and records the failing output in the changes log, then restores with `git -C <worktree> checkout -- <file>`):

- Remove `COTRAINING_APPLE_SIGNIN` from `eas.json` `production`: the Step 3.2 test fails.
- Make `AcsEmailSender` log `to`: the caplog test in Step 1.4 fails.
- Call the sender directly again in `request_magic_link` with a raising fake: Step 1.8 fails.
- Set `emailSender = 'acs'` with an empty secret name in a self-test parameter text: the Step 2.3 rule fails.
- Turn the `EXPO_PUBLIC_MAGIC_LINK` flag off: `welcome/email` is unreachable in `routes.test.tsx` (the test asserts exactly that).

Why it was not caught: N/A - new work; the gaps are features configured off or not built, not defects existing tests missed.

## Falsifiable Verification

- The committed preview and production profiles build with the Apple entitlement and button. Fails when: `npm test -w @cotraining/mobile -- app.config` reports the hosted-profile Apple test failing, or `buildConfig(eas.build.production.env, base).plugins` lacks `expo-apple-authentication`.
- The logging sender stays the default everywhere. Fails when: `tests/test_composition.py` finds an `AcsEmailSender` with no env set, or `infra/main.dev.bicepparam` holds `emailSender = 'acs'`.
- No credential is committed. Fails when: `node scripts/check.mjs` step "secret scan" reports a finding, or `infra/verify.mjs` refuses `emailConnectionSecretName`'s value, or any eas.json profile holds `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`.
- A mail send failure never fails the 202 nor leaks an address. Fails when: the Step 1.8 test sees an exception from `request_magic_link`, or `caplog.text` contains `tester@example.test`.
- The ACS request is signed as Microsoft documents. Fails when: the Step 1.4 known-answer test's computed `Signature=` differs from the independently computed HMAC.
- The magic link opens the app route, never the invite route. Fails when: the native-intent test maps `https://links.example.test/auth/magic-link?token=abc` to anything but `/welcome/link`, or maps `/i/CODE` differently from the base.
- The web fallback never touches the token. Fails when: `verify-export.mjs` finds `location.search` or a missing `no-referrer` meta in either magic-link page.
- The dev sign-in is unchanged. Fails when: `git -C C:/dev/af-wt/wp1-signin-live diff 232603f -- services/api/cotraining/adapters/auth/dev_signin.py apps/mobile/features/auth/DevSignInScreen.tsx` is non-empty, or `routes.test.tsx`'s dev negative control fails.
- The shared files changed additively only. Fails when: `git -C C:/dev/af-wt/wp1-signin-live diff 232603f -- apps/mobile/app/_layout.tsx apps/mobile/lib/i18n/da.ts apps/mobile/lib/i18n/en.ts infra/main.bicep` shows a removed line other than a moved closing bracket or comma.

## Bug Class and Guard

N/A - new work (task kind new): no defect class is being fixed; the drift guards this plan adds (the eas.json Apple test, the infra email rule) serve the recurrence verdict, not a bug count.

## Risks

- Apple's native token `aud` differs from the bundle id on the hosted API — Mitigation: the API default already equals the bundle id; the device test is a manual criterion; `appleAudiences` in the bicepparam is the one-line fix, David's.
- EAS capability sync does not enable Sign in with Apple (sync off on David's account) — Mitigation: RELEASE-IOS.md step (a) tells David to check the portal and how to enable it by hand.
- ACS Email cannot be created for a new customer after 2026-10-23, or its REST shape changed — Mitigation: the sender is off by default and behind the port; DEPLOY.md makes the portal check the first step; another provider is a follow-up slice on the same port.
- The ACS send blocks a worker thread for up to the timeout under load — Mitigation: `email_send_timeout_seconds` (10) bounds it; the rate limits (3 per address, 10 per client per hour) bound the volume.
- A parallel slice (wp7-push-client) edits `_layout.tsx` or `lib/i18n` — Mitigation: two added lines in `_layout.tsx`, keys appended at the end of the `auth` block; the landing rebase resolves appends by keeping both sides (rpi-conventions "Merging a reviewed slice").
- Three API slices edit `infra/main.bicep` or `composition.py` — Mitigation: additive params after `magicLinkBaseUrl`, env entries appended before `spikeS2`, one replaced line in `composition.py`.
- The Apple full name is a personal-data field — Mitigation: it is the display name already collected (A4), used once, never logged or persisted outside the existing `users.display_name`; DECISIONS records it; no email scope.
- A token in a URL query reaches a web server log or referrer — Mitigation: the static host gets the URL only when the app is absent; `no-referrer`, `no-store`; the page has no script; the link is single-use and expires in 15 minutes (`magic_link_minutes`).
- The magic-link UI is a UX-SPEC deviation — Mitigation: off by default behind `EXPO_PUBLIC_MAGIC_LINK`; recorded as a DECISIONS entry; Open Decision 1 below lets David drop it.

## Open Decisions (resolve before implementing)

- OD-1 Magic-link UI in the app (UX-SPEC has none) — Recommended: build the request and open screens behind `EXPO_PUBLIC_MAGIC_LINK` (off), recorded as a deviation (research option (a)), because a link nothing in the app can open is not a working sign-in. Impact if deferred: drop Steps 4.5-4.13; the API sender and web pieces still land, and links stay unusable from a phone.
- OD-2 Apple first-sign-in name — Recommended: request `FULL_NAME` only, prefill an empty `display_name` once, no forced name step (research option (a)). Impact if deferred: profiles stay nameless until the user edits them; the partner sees no name.
- OD-3 A misconfigured `acs` sender — Recommended: the container is unavailable (503 everywhere), like a missing signing key (P-A2), so the mistake is seen at the first request. Impact if deferred: the alternative (fall back to logging) silently sends nothing.
- OD-4 ACS availability and price (VERIFY, David) — Recommended: David checks the portal before DEPLOY.md's steps; no spend is made in this slice. Impact if deferred: the sender stays off; nothing else changes.
- OD-5 The ACS REST endpoint, body and `api-version=2023-03-31` (VERIFY) — Recommended: implement as planned, pinned by a module constant, confirmed by the first real send. Impact if deferred: none until David turns the sender on.
- OD-6 The Apple button's look (Apple guideline expects `AppleAuthenticationButton`) — Recommended: out of this slice (research Potential Next Research); David may ask for it before App Review. Impact if deferred: none for TestFlight internal testing.

## Out of Scope

- Any deploy, `az`, `gh`, `eas` call, any git remote, any login to Apple, Google or Expo — Reason: task Bounds; A10 (David's).
- Creating the ACS resource, the Google client or the Key Vault secret; turning any switch on in a hosted environment — Reason: David's hand steps (DEPLOY.md, RELEASE-IOS.md).
- A new Azure resource in Bicep — Reason: task Bounds ("unless the spec requires it"); research found no such requirement.
- Real users — Reason: they wait for C1 to C4 (cotraining-D12).
- Android sign-in — Reason: research Scope out; this slice is iOS.
- The Apple button restyle to `AppleAuthenticationButton` — Reason: OD-6, research Potential Next Research.
- A shared magic-link rate-limit store and `COTRAINING_FORWARDED_ALLOW_IPS` — Reason: research Potential Next Research; a separate slice.
- Account linking across providers — Reason: David's decision (W3 decision 7).
- The sub-processor register entry — Reason: it lives in the platform repository, not this worktree; DEPLOY.md names it as David's step.
- `scripts/spikes/`, a migration, a contract regeneration — Reason: task Bounds; no table or API surface changes.
- `docs/STORE-METADATA.md` VERIFY items — Reason: David's answers to App Store Connect.
