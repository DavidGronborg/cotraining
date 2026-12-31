<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-signin-live | agent: research:wp1-signin-live -->
# Research: wp1-signin-live (WP1 identity, the user part: a real sign-in on the TestFlight build)

**Commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5
**Branch:** run/wp1-signin-live
**Repo:** cotraining (worktree C:/dev/af-wt/wp1-signin-live of C:/dev/cotraining)
**Date:** 2026-12-31

David asked (cotraining-D12) to build the user part of WP1 so he can sign in with Apple and the other providers. The API (`/v1/auth/*`) and the mobile sign-in screens landed in W3 and W4, but a build from `eas.json` as it stands cannot sign a real user in. This research lists what stops it, and selects one way to close each gap. Real users still wait for C1 to C4: everything runs with David's own Apple ID and synthetic testers. No code, no cloud call and no login to Apple, Google or Expo was made. The platform's `delivery/cotraining/decisions/2026-12-31-2.md` was not read (the task names it; its content is the quoted instruction).

## Scope and Success Criteria

- Scope in: (1) Sign in with Apple end to end on the hosted dev API from the TestFlight build; (2) Google sign-in on iOS with its client id from configuration; (3) a real magic-link `EmailSender` behind a config switch, off by default, plus the universal link for the link; (4) the dev sign-in unchanged; docs (`RELEASE-IOS.md`, `DEPLOY.md`, both AGENTS.md, a DECISIONS section).
- Scope out: any deploy, `az`, `gh`, `eas` call; real users; a new Azure resource in Bicep; Android sign-in; editing `scripts/spikes/`; a migration (none is needed: no table changes).
- Assumptions (nobody could be asked):
  - A1. The preview and production builds David installs come from `apps/mobile/eas.json`; I cannot see expo.dev's environment variables, so whether David already set `COTRAINING_APPLE_SIGNIN=on` there is UNCONFIRMED. The plan makes the committed profiles say it.
  - A2. "Real EmailSender adapter at the cheapest tier" is read as Azure Communication Services Email pay-as-you-go through its REST API with the standard library (no SDK dependency), because the task names ACS and the API has no runtime HTTP client.
  - A3. The universal link for the magic link rides the same link domain, association file and static site as the invite link (`COTRAINING_LINK_DOMAIN`), as a second path `/auth/magic-link`.
  - A4. A name from Apple is the same data category as the display name already collected (AC-X12 is not triggered); an email from Apple is not requested.
- Success criteria for this research:
  - the planner can begin without re-investigating why the Apple button is absent, what audience the API checks, what the first sign-in delivers, or how the magic link reaches a device;
  - every gap has a cited cause and one selected fix; hand steps for David are separated from code.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp1-signin-live --term EmailSender --term AcsEmail --term COTRAINING_APPLE_SIGNIN --term wp1-signin-live --repo C:/dev/af-wt/wp1-signin-live` exited 0 with 90 hits (the script's own `ok:false` summary). All hits are the base slices `wp1-identity-api` (W3: the `EmailSender` port and the logging sender) and `wp1-mobile-signin-profile` (W4: `COTRAINING_APPLE_SIGNIN`), in git history, HEAD's tracking files and 13 worktrees' copies of those files: related, not the same change. The only other hits are this slice's own branch `run/wp1-signin-live` and its union worktree `w14-wp1-signin-live-union` (no commit, clean status); the ledger row W14d is `running` for this run (`delivery/cotraining/build/LEDGER.md:99` in the platform). No `AcsEmail` term hit anywhere.
- Task kind: new - STAGE-INPUT `taskKind`.
- Premise: N/A - new work; no behaviour is assumed beyond what the Evidence cites (each claim about today's code below carries a citation).

## Research Questions

1. What stops a real Sign in with Apple on the TestFlight build today (config, entitlement, button, token, audience)?
2. What does a first Apple sign-in deliver (name, email), and what does the API do with it?
3. Which steps does the spec require around sign-in (16+, profile, sign-out, deletion), and which exist?
4. What stops Google sign-in on iOS, and which parts are code and which are David's?
5. How is the magic link sent today, what must a real sender do, and how does the link reach the app?
6. What does Azure Communication Services Email need (API, auth, cost), without a new Azure resource in Bicep?
7. Which files may change, given three API slices and `wp7-push-client` run in parallel?

## Selected Approach

**Close the gaps in four additive pieces, each behind a switch that is off or inert until David turns it on: commit the Apple flag in the preview and production EAS profiles; ask Apple for the full name only and prefill the profile from it; add an `AcsEmailSender` (standard library, injected transport) selected by `COTRAINING_EMAIL_SENDER=acs`, sent off the event loop after the link commits and never failing the request; and carry the magic link on the existing link domain as `https://<domain>/auth/magic-link?token=…` with an association component, a static fallback page and an app route that verifies it. Google needs no code change beyond a drift test and docs: its blockers are David's.**

**Rationale:** The Apple path is complete in code but off in configuration: `COTRAINING_APPLE_SIGNIN` is read from the environment (`app.config.ts:89`) and no `eas.json` profile sets it (`eas.json:7-38`), so the entitlement is stripped (`app.config.ts:158`) and the welcome screen shows "not set up" instead of the button (`WelcomeScreen.tsx`: `apple === 'not-configured'`). EAS enables the capability itself from the entitlement (Expo docs, verified 2026-12-31), so David's hand step shrinks to confirming it. The API's audience default already equals the bundle id (`config.py:30`, `eas.json` `COTRAINING_IOS_BUNDLE_ID`). The magic link's sender is the only one that is a stub (`composition.py:148`) and its default link is a custom scheme (`config.py:31`) that mail clients do not make tappable, so the universal link is required for the link to work from a mailbox at all.

**Pattern reference:** switches read from config, off by default: `app.config.ts:84-90` (flags), `adapters/auth/config.py:62-98` (env readers), `infra/main.bicep:437-438,565-569` plus `infra/verify.mjs:57,212` (a name-only vault parameter, as `devSigninPassphraseSecretName`); a stdlib adapter over an injected seam: `adapters/auth/providers.py` (`JwksFetch`); the link domain and association: `app.config.ts` (`associatedDomains`), `apps/web/scripts/write-association.mjs:24,70`, `apps/mobile/app/+native-intent.ts`.

**Implementation impact (preview, not a plan):**

- `apps/mobile/eas.json`: `COTRAINING_APPLE_SIGNIN=on` in `preview` and `production`; `apps/mobile/app.config.test.ts`: a guard that reads `eas.json` (as the dev-sign-in test does, `app.config.test.ts:169-180`).
- `apps/mobile/lib/auth/providers/apple.ts`, `lib/auth/session.ts`: request `FULL_NAME` only; carry `fullName` on the held credential; after the first sign-in `PATCH /v1/me {display_name}` when the profile has none.
- `services/api/cotraining/adapters/auth/email_acs.py` (new), `config.py` (three variables), `composition.py` (choose the sender), `app/identity/commands.py` (send off the loop, swallow and log by class), `tests/auth/`, `tests/test_composition.py`.
- `infra/main.bicep`, `infra/main.dev.bicepparam`, `infra/verify.mjs`: three additive parameters (`emailSender`, `emailSenderAddress`, `emailConnectionSecretName`, name-only) and their rules; no resource.
- Link: `apps/web/scripts/write-association.mjs` (component `/auth/*`), a static page `apps/web/app/(da)|(en)/auth/magic-link`, `apps/web` copy and its verify-export test; `apps/mobile/app/+native-intent.ts`, a signed-out route `welcome/link`, a "send me a link" entry on the welcome screen, `lib/api/auth.ts`, `lib/i18n/da.ts` and `en.ts` (additive keys).
- Docs: `docs/RELEASE-IOS.md`, `docs/DEPLOY.md`, `apps/mobile/AGENTS.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md` (section "W14 decisions (slice wp1-signin-live)"; also mark the stale "no dev sign-in screen yet" sentences, W4 decision 12).

## Evidence

All `file:line` citations are at commit 232603f in `C:/dev/af-wt/wp1-signin-live`.

### Codebase

Apple, mobile:
- `apps/mobile/app.config.ts:89` reads `COTRAINING_APPLE_SIGNIN === 'on'`; `:145` lists the plugin only then; `:150` puts it in `extra.appleSignIn`; `:158` strips the entitlement otherwise. The W4 evidence that prebuild writes the entitlement even unlisted is DECISIONS W4 decision 5.
- `apps/mobile/eas.json:7-38`: the three profiles set bundle id, EAS project id, build profile, and (preview, production) the API address; none sets `COTRAINING_APPLE_SIGNIN` (grep of the file). `docs/RELEASE-IOS.md` lists the variable only in its Configuration table; no step tells David to set it.
- `apps/mobile/lib/auth/flags.ts:19-20`: `appleSignInConfigured()` is `extra.appleSignIn === true`; `lib/auth/providers/apple.ts:15` returns `'not-configured'` when false, so `WelcomeScreen.tsx` prints `auth.apple.notConfigured` text and no button. Today's TestFlight build therefore cannot sign in with Apple, unless expo.dev holds the variable (UNCONFIRMED, A1).
- `apps/mobile/lib/auth/providers/apple.ts:33`: `signInAsync({ nonce: nonce.sha256Hex, requestedScopes: [] })`; `:36` throws without an `identityToken`; `:37` returns `{provider:'apple', idToken, nonce: raw}`. So Apple receives the SHA-256 hex and the API the raw nonce.
- `apps/mobile/lib/auth/session.ts:166-173` (`providerSignIn`): sends `id_token`, `nonce`, `age_confirmed_16_plus`, `locale`, `timezone` only; `:178-196` (`signInWithProvider`): a 422 `age-required` sets `status: 'age-needed'` and holds the credential in memory (`pending`); `PendingCredential` is `{provider, idToken, nonce}` (`session.ts:31`), no name field.
- `apps/mobile/features/profile/ProfileScreen.tsx:27,51`: the display name is edited here, up to 50 characters, sent as `display_name` in `PATCH /v1/me`; there is no step that asks for it after sign-up, and the account bar reaches it (W4 decision 10).
- Sign-out and account deletion exist (W4 decision 10; erasure W10, DECISIONS "W10 decisions" item 1: `DELETE /v1/me`).

Apple, API:
- `services/api/cotraining/adapters/auth/config.py:30,89`: `DEFAULT_APPLE_AUDIENCE = "dk.dsgit.cotraining"`, used when `COTRAINING_APPLE_AUDIENCES` is empty; `infra/main.dev.bicepparam` sets `appleAudiences = ''` (Bicep sets the variable only when non-empty, `main.bicep:509-515`). The bundle id in `eas.json` is the same string, which is the `aud` of a native Apple identity token (Apple behaviour; VERIFY on device, see Open Decisions).
- `adapters/auth/providers.py` (`_expected_nonce`): SHA-256 of the raw nonce for Apple, as sent for Google; `verify` checks issuer, audience, RS256 signature, expiry, nonce, subject; it returns the `email` claim, and the identity service does not store a provider email (DECISIONS W3 decision 7). Display name is `None` at creation (`commands.py:199-200`).
- `http/auth.py`: `POST /v1/auth/apple` and `/google` answer 503 when the provider is not configured (`_provider`), 422 `age_confirmation_required` for an unknown identity without the flag; the 16+ confirmation is stored in the `user_signed_up` event (W3 decision 5, AC-1.5).

Google:
- `apps/mobile/app.config.ts:91,106-108,128-130`: `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` is validated in strict mode and becomes the reversed-client-id URL scheme; `lib/auth/providers/google.ts` runs the code flow with PKCE and exchanges the code once itself; `googleAvailability()` is `'not-configured'` without the id or off iOS.
- The API side: `config.py:92-95` `google_audiences()` has no default, so `/v1/auth/google` answers 503 until `COTRAINING_GOOGLE_AUDIENCES` holds the iOS client id; `infra/main.dev.bicepparam` sets `googleAudiences = ''`. Neither value exists; creating the client is David's (DECISIONS W3 decision 13 "the Google Cloud client id"). Open device checks RT20 and RT40 (does Google put the custom nonce in a code-flow ID token; the `oauthredirect` link) are in W4 decision 15 and still unproven.

Magic link:
- `services/api/cotraining/composition.py:148`: `email_sender=LoggingEmailSender()` is the only sender; `adapters/auth/email_logging.py` logs `link_id` and sends nothing. The port is `app/ports.py:837-841` (`send_magic_link(*, to, link, link_id)`, synchronous).
- `app/identity/commands.py:289-323`: the link row commits (`run_command`), then `self._email.send_magic_link(...)` is called directly on the event loop. A sender that blocks stalls the loop; one that raises answers 500 and leaves a live link nobody received (W3 decision 19, "the real sender's slice decides"). The rate limit is per process (decision 8).
- `config.py:31,98`: the default base is `cotraining://auth/magic-link`; `COTRAINING_MAGIC_LINK_BASE_URL` overrides it; `_with_token` adds `token`. The verify route takes `token`, `age_confirmed_16_plus`, `timezone`, `locale` (`http/auth.py` `MagicLinkVerify`).
- The app has no magic-link screen and no route for it: UX-SPEC places it on no screen and W4 decision 7 says "No magic link on screen 1"; `grep -il magic apps/mobile` finds no screen. `lib/api/auth.ts` has no `requestMagicLink` or `verifyMagicLink`.
- Link plumbing: `app.config.ts:121` `associatedDomains: ['applinks:<host>']` from `COTRAINING_LINK_DOMAIN`; `apps/web/scripts/write-association.mjs:24,70` writes the single component `/i/*`; `apps/web/public/staticwebapp.config.json:4-13` rewrites `/i/*` and `/en/i/*` to a placeholder page; `apps/mobile/app/+native-intent.ts` maps an invite link to `/invite/{code}` and holds the code until sign-in; `lib/pact/invite-link.ts` parses `cotraining://i/{code}` and `https://<host>/i/{code}`.

Infrastructure and docs:
- `infra/main.bicep:437-438,565-569` and `infra/verify.mjs:57,212`: the pattern for a vault secret named by a parameter (name-only) and a guard that refuses a secret-shaped value in a committed parameter.
- `docs/DEPLOY.md` "The api's settings" table lists the identity parameters; `docs/RELEASE-IOS.md` Configuration table lists the mobile variables; `docs/STORE-METADATA.md:119,177` has the email-collected answers marked VERIFY (David): which sign-in the submitted build has.
- `infra/main.dev.bicepparam` already turns the dev sign-in on for the two synthetic testers (`devSignin = 'on'`), which stays (task item 4).
- The sub-processor register is in the platform (`SUB-PROCESSORS.md`; `docs/legal/QUESTIONS-FOR-COUNSEL.md:162` "choose the email and crash providers (O-P2) and add them to SUB-PROCESSORS"). Adding the mail provider there is not this slice's file.

### External

- Expo docs, https://docs.expo.dev/build-reference/ios-capabilities/ — Sign In with Apple (`com.apple.developer.applesignin`) is a synced capability: "If a supported entitlement is present in the entitlements file, then running `eas build` will enable it"; a capability enabled remotely but missing from the entitlements is disabled; setting `EXPO_NO_CAPABILITY_SYNC=1` turns syncing off. (verified 2026-12-31)
- Microsoft Learn, https://learn.microsoft.com/en-us/azure/communication-services/tutorials/hmac-header-tutorial — access-key requests are signed `Authorization: HMAC-SHA256 SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature=<sig>`, where the string to sign is `POST\n<path and query>\n<x-ms-date>;<host>;<content hash>`, the content hash is base64 SHA-256 of the body, and the signature is base64 HMAC-SHA256 with the base64-decoded access key; the Python example uses only `base64`, `hashlib`, `hmac`, `json`, `urllib`. (verified 2026-12-31)
- Microsoft Learn, https://learn.microsoft.com/en-us/azure/communication-services/concepts/email/email-overview — email needs its own Email Communication resource (not created with the Communication Services resource); an Azure-managed domain `<guid>.azurecomm.net` or a custom domain; pay for use. The page carries a banner: from 2026-10-23 new customers cannot sign up for ACS services "that are being retired", and resources created after that date will not have the retiring services; the banner does not name email. (verified 2026-12-31; the banner makes "can David still create an ACS Email resource" a VERIFY item.)
- Not verified today, taken from knowledge and marked VERIFY: the send endpoint `POST {endpoint}/emails:send?api-version=2023-03-31`, its body shape (`senderAddress`, `recipients.to[].address`, `content.subject|plainText`), 202 on accept, and the price per email.

### Conventions Observed

- A feature switch is read once from configuration, off by default, and a test reads `eas.json` or the settings as text to pin it — `app.config.test.ts:169-180`, `features/pact/rules.test.ts` (W5 decision 4).
- No credential in the repository; a secret reaches the API by Key Vault name through a Container Apps `secretRef` — `infra/main.bicep:565-569`, `adapters/auth/config.py:1-6`.
- A port call that may block runs off the loop with `asyncio.to_thread` — `services/api/AGENTS.md` Conventions (W3 decision 17), `IdentityService.sign_in_with_provider`.
- A network adapter takes its transport as an argument, so no test opens a socket — `adapters/auth/providers.py` (`JwksFetch`), `services/api/AGENTS.md` ("Identity tests…").
- Event payloads and logs carry ids, never an address, link or token — W3 decisions 6 and 8, `adapters/auth/email_logging.py`.
- Numeric rules live in `settings.py`, and `tools/scan.py` fails on a settings-default literal elsewhere — so the ACS timeout and the API version string need a settings key or an allowlist entry decided in the plan.
- The same-file parallel-edit rule: `app/_layout.tsx`, `lib/i18n/da.ts` and `en.ts`, and `infra/` are edited additively (task bounds); `scripts/spikes/` is not touched.

## Alternatives Evaluated

### Alternative A: Apple in `expo.dev` environment variables only (no `eas.json` change)

- Summary: leave `eas.json` alone; David sets `COTRAINING_APPLE_SIGNIN=on` on expo.dev, as for the dev sign-in.
- Pros: nothing committed that could be mistaken for a release setting.
- Cons: the committed profiles keep producing a build with no button, the very state that stops sign-in today; the variable is invisible to review.
- Rejected because: the dev sign-in is kept out of `eas.json` for a safety reason (it must be off for release, `app.config.test.ts:176-180`); Apple sign-in carries no such risk and the task wants the button in the production build. A test can pin it.

### Alternative B: Request name and email from Apple

- Summary: `requestedScopes: [FULL_NAME, EMAIL]`, store the email.
- Pros: a fuller profile.
- Cons: the provider email is deliberately not stored (W3 decision 7); a new stored field is a schema change and an AC-X12 stop (new category of personal data); Apple delivers name and email only on the first authorization, so a lost first response cannot be repaired.
- Rejected because: the full name alone serves the one real need (the partner sees a name, `inviter_display_name` is null today) with no schema change; email adds nothing the app uses.

### Alternative C: A hosted mail provider via SMTP, or ACS through its SDK

- Summary: `smtplib` to ACS SMTP or another provider, or `azure-communication-email`.
- Pros: SDK handles signing.
- Cons: the SDK is a new runtime dependency with its own transitive set, against "new dependencies only those the spec needs"; SMTP needs credentials of a different shape (Entra app, username) and a blocking socket.
- Rejected because: the HMAC REST call is 40 lines of standard library over an injected transport, and the port keeps any provider swappable.

### Alternative D: Send the link inside the transaction, or through an outbox

- Summary: W3 decision 19 left the choice open.
- Pros: an outbox retries; in-transaction send avoids an orphan link.
- Cons: the outbox is for pushes with a drain job and a table (a schema change, and an I/O job the tick does not have); in-transaction send holds the database transaction open over a network call.
- Rejected because: the request answers 202 whether or not the address is known; a failed send leaves a link that expires in `magic_link_minutes` and the user asks again. Log by class name and link id, never fail the request.

### Alternative E: A different path for the link (`/i/<token>`, or no web page)

- Summary: reuse `/i/*`, or mail the custom-scheme link.
- Pros: no association change.
- Cons: `/i/` is the invite shape the app and web parse as an invite code (`invite-link.ts`, `invite.mjs`), so a token there would be read as an invite; a `cotraining://` link in a mail body is not tappable in common mail clients.
- Rejected because: a second component `/auth/*` on the same domain and file is a one-line change, keeps the invite parsers intact, and gives a web fallback for a phone without the app.

## Open Decisions for the User

Taken unattended on the recommendation; David may change any of them.

- **Magic link UI in the app.** UX-SPEC has no magic-link screen. Options: (a) API sender + universal link + web page + app route that verifies a link and an "email me a link" entry on the welcome screen (adds two small screens, a deviation recorded in DECISIONS); (b) API and link plumbing only, entry by API call. Recommendation: (a), because AC-1.2 says the link "works" and a link nothing in the app can request or open is not a sign-in; the entry stays off unless the email switch is on (the app learns it from `GET` of nothing: it shows the entry only when `EXPO_PUBLIC_MAGIC_LINK=on`, a new flag, off by default). Assumed (a).
- **Apple first-sign-in name.** Options: (a) request `FULL_NAME`, prefill `display_name` once when empty; (b) request nothing and prompt in the profile; (c) force a name step. Recommendation: (a), no forced step. Assumed (a).
- **ACS availability.** The Microsoft banner on ACS pages (2026-10-23) may refuse a new Email resource. David checks in the portal before the hand step; if it is refused, the same port takes another provider in a follow-up slice. VERIFY (David).
- **Price.** ACS Email has no tiers, only pay per message and data; the price per email is unverified today and a sub-processor entry (O-P2) is owed to the register in the platform before real users. Spend beyond the spec's targets is David's: none is made here. VERIFY (David).
- **Apple capability.** EAS syncs it from the entitlement, so no portal click is needed unless syncing is switched off; David confirms the first signed build lists Sign in with Apple in the Apple Developer portal (App ID `dk.dsgit.cotraining`). VERIFY (David).
- **Google.** David creates the iOS OAuth client in the Google Cloud console (bundle id `dk.dsgit.cotraining`), sets `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` on expo.dev and `googleAudiences` in `infra/main.dev.bicepparam` to the same id, builds and deploys. Then the device checks RT20 and RT40.
- **A new native build.** The entitlement and the new URL scheme are native: a build and TestFlight upload is David's step; an over-the-air update cannot carry them.

## Potential Next Research

- The Apple button's look — Reason: the app draws its own button; Apple's review guideline expects `AppleAuthenticationButton`. Reference: `apps/mobile/features/auth/WelcomeScreen.tsx`.
- Android sign-in (Google on Android, no Apple) — Reason: the spec's AC-1.1 says "on a device", this slice is iOS. Reference: `apps/mobile/lib/auth/providers/google.ts` (`Platform.OS !== 'ios'`), `docs/RELEASE-ANDROID.md`.
- A shared magic-link rate-limit store and the ingress hop address (`COTRAINING_FORWARDED_ALLOW_IPS`) — Reason: per-process limits and a shared client key weaken the limit once a real sender exists. Reference: W3 decision 8, `docs/DEPLOY.md`.
- Account linking across providers by verified email — Reason: today the same person on Apple and Google is two users (W3 decision 7); David's decision.
- Expo SDK's Google sign-in guide replacing the deprecated provider — Reason: noted in W4 decision 6.
