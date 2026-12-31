# Releasing the iOS app to TestFlight (internal testing)

David's hand steps, from nothing to the CoTraining shell running on his iPhone through TestFlight internal testing. Every step here is David's: an agent never logs in to Apple or Expo, never runs `eas build` or `eas submit`, and never writes a key or token, or any Apple id but the App Store Connect app id David decided on (step 7), into this repository.

Scope: TestFlight **internal** testing only (no beta review, no external testers, no real users under D6). The listing text and privacy-label answers are in `docs/STORE-METADATA.md`, the Play internal track in `docs/RELEASE-ANDROID.md` and the operations runbook in `docs/RUNBOOK.md`; screenshots are still to come.

## What the repository already holds

- `apps/mobile/app.config.ts` reads the identifiers from the environment and refuses to build without them (see [Configuration](#configuration)).
- `apps/mobile/eas.json` has three build profiles: `development` (internal, development client), `preview` (internal) and `production` (store; EAS raises the iOS build number and the Android version code). Each sets `COTRAINING_BUILD_PROFILE`, which switches the config to strict.
- `apps/mobile/assets/icon.png` is a flat placeholder icon (the art-direction icon is a later design slice).
- No credential. EAS creates and holds the signing certificate and provisioning profile remotely.

## Prerequisites

- An Apple Developer Program membership (paid, individual or organisation) for the Apple ID David uses.
- An Expo account (free tier is enough for a few builds a month).
- EAS CLI 28 or later: `npm install -g eas-cli`, or prefix every `eas` command below with `npx eas-cli@28`. It is deliberately not a dependency of this repository.
- The repository installed: `npm ci` at the root.
- No Mac is needed: the build runs on EAS's macOS builders.

## Steps

1. **Find the Apple Developer Team ID.** Sign in at <https://developer.apple.com/account>, open *Membership details*, and note the Team ID (ten characters). EAS asks for the team when it first creates credentials; nothing goes into the repository.

2. **Choose the bundle identifier (closes open item O1).** Reverse-DNS on a domain David controls, for example `dk.<domain>.cotraining`. It is permanent for the App Store record, so choose it once. There is nothing to register by hand: EAS registers the identifier in the Apple Developer portal on the first build. Record the choice in `docs/DECISIONS.md`.

3. **Create the App Store Connect app record.** At <https://appstoreconnect.apple.com>, *Apps*, *+*, *New App*: platform iOS, name "CoTraining" (or the O1 name), primary language Danish, the bundle id from step 2 (if it is not in the list yet, run step 6 first and come back: EAS registers it), any SKU (for example `cotraining-ios`), access *Full Access*.

4. **Create the EAS project.** In a terminal:

   ```bash
   eas login
   cd apps/mobile
   eas init
   ```

   `eas init` creates the project on expo.dev and prints its project id (a UUID). Because the config is dynamic (`app.config.ts`), it cannot write the id into the config and says so: that is expected. Copy the id.

5. **Give the build its identifiers.** Done for this project: every profile in `apps/mobile/eas.json` sets `COTRAINING_IOS_BUNDLE_ID=dk.dsgit.cotraining` and `COTRAINING_EAS_PROJECT_ID=427d868c-8c2a-404e-8268-90caca56f70d`, because the EAS builder evaluates `app.config.ts` again on its own machine. The first build (2026-12-21) failed in *Read app config* while the two ids were set only in the local shell. Both are decided identifiers, not secrets. A shell variable of the same name overrides them locally only, so change them in `eas.json`.

6. **Build for the store.**

   ```bash
   cd apps/mobile
   eas build -p ios --profile production
   ```

   On the first run EAS asks David to sign in with his Apple ID, picks the team from step 1, registers the bundle id, and creates and stores the distribution certificate and provisioning profile. Let EAS manage them; never download them into the repository. EAS owns the build number (`appVersionSource: remote`, `autoIncrement`). The build takes 10 to 30 minutes; the link it prints shows progress.

   The config declares `ITSAppUsesNonExemptEncryption = false` (the app uses only the platform's HTTPS). That is a declaration to Apple in David's name: confirm it, or remove `usesNonExemptEncryption` from `app.config.ts` and answer the export-compliance question in App Store Connect per build.

7. **Submit the build to App Store Connect.**

   ```bash
   eas submit -p ios --profile production --latest
   ```

   `submit.production.ios.ascAppId` in `eas.json` names the App Store Connect app, `6850206434` (David, 2026-12-31): its numeric Apple ID, not a credential. With it the submit asks nothing; EAS uses the App Store Connect API key it stores on expo.dev, not here (on the first submit it asks for the Apple ID and creates that key). Never submit without it: `eas submit` then reads the bundle id from the local `app.config.ts`, which outside a build is the placeholder `invalid.cotraining.placeholder`, creates a new App Store Connect app for that id and uploads there, and Apple rejects the binary (ITMS-90053, ITMS-90055; seen 2026-12-31 with build 7). If the id is ever removed, set `COTRAINING_IOS_BUNDLE_ID=dk.dsgit.cotraining` in the shell before submitting. Nothing else Apple's is committed: no Apple ID, team id or key, and `apps/mobile/eas-submit.test.ts` fails if one is. `submit.production.android` holds the Android track (`internal`, `draft`, `docs/RELEASE-ANDROID.md`). Apple processes the build for 5 to 30 minutes.

8. **Add himself as an internal tester and install.** In App Store Connect, the app, *TestFlight*, *Internal Testing*, *+* to create a group (for example "Team"), add David's App Store Connect user, and add the processed build to the group. Install the *TestFlight* app on the iPhone, sign in with the same Apple ID, accept the invite, and install CoTraining. Internal testing needs no beta review.

   What David sees: the CoTraining title, the server status and a Dansk/English switch. Until step 9 the status shows the error state ("Serveren kan ikke nås lige nu."), because the default API address `http://localhost:4710` is the phone itself. That is correct: it proves the build, signing and delivery path.

9. **Point the build at the hosted API.** Done on 2026-12-21: `eas.json` sets `EXPO_PUBLIC_API_BASE_URL` in the preview and production profiles to the hosted API's `https://` address, the `apiFqdn` the deploy run prints in its summary (docs/DEPLOY.md). If the environment is ever redeployed to a new address, change both profiles and build again (steps 6 to 8).

   A preview or production build refuses an address that is missing, plain `http` (iOS blocks it) or local (localhost, loopback, a private network), so a build like TestFlight build 1, which called the phone itself, cannot happen again. The home screen then shows "Serveren svarer: alt er i orden." (AC-0.4).

10. **A development build, for the development client** (optional; for running the app against a local Metro server):

    ```bash
    eas device:create                               # register the iPhone (ad hoc), once
    eas build -p ios --profile development
    ```

    Install it from the link EAS prints, then run `npx expo start` in `apps/mobile` on the same network. This is a development build with `expo-dev-client`, never Expo Go (AC-0.4).

11. **Test sign-in for a TestFlight build (D8)** (optional; for a tester who must sign in before Sign in with Apple is set up). Since slice `wp1-mobile-signin-profile` the app opens on the sign-in screen, and while neither Apple nor Google is configured it says so in plain words: "Log ind med Apple er ikke sat op i denne version endnu." The test sign-in is off in every build unless David turns it on:

    1. Turn on the API side first: `docs/DEPLOY.md`, "The identity API's variables and the dev sign-in" (the passphrase as a Key Vault secret, `COTRAINING_DEV_SIGNIN=on`, the synthetic `@example.test` addresses, `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`). Without it the screen answers "Test-login er slået fra på serveren." (the API's 404).
    2. Turn the app side on outside the repository: on expo.dev, the project's *Environment variables*, add `EXPO_PUBLIC_DEV_SIGNIN` with the value `on` to the environment of the profile he builds, usually `production` (steps 6 and 7). Only the exact value `on` turns it on. The EAS builder evaluates `app.config.ts` with it, as it does with the step 5 identifiers. Do not put the line in `apps/mobile/eas.json`: `app.config.test.ts` fails on purpose when any profile but `development` sets the variable, so `node scripts/check.mjs`, and the pre-commit run with it, turns red on that edit. That test is the guard that no committed profile ships the test sign-in. The `development` profile sets it to `off` and keeps it there.
    3. Build and submit as in steps 6 to 8. The build shows the strip "Test-login er slået til" on every screen, and the sign-in screen links to *Test-login*: the passphrase, the 16+ toggle (needed only the first time an account signs in), one button each for tester A and tester B, and a field for another synthetic `@example.test` address. With *Husk adgangsfrasen på denne telefon* on, the passphrase is kept in the phone's Keychain after a successful sign-in, so the next sign-in is one tap (W9 decisions, slice wp1-dev-signin-onetap). A build without the strip did not get the variable: check its environment on expo.dev.
    4. When the testing ends, delete the variable on expo.dev and build again, then turn the API side off (`docs/DEPLOY.md`).

    **The test sign-in must be off before any external release or store submission beyond internal testing (W18).** A build whose sign-in screen shows the strip is a test build.

12. **A real sign-in on the TestFlight build (W14d, slice `wp1-signin-live`).** Since this slice the committed `preview` and `production` profiles set `COTRAINING_APPLE_SIGNIN=on`, so the next build from `eas.json` shows the *Log ind med Apple* button and carries the Sign in with Apple entitlement. Real users still wait for C1 to C4 (cotraining-D12): sign in only with your own Apple ID and the synthetic testers. Items marked VERIFY are unproven until you do them.

    1. **The Apple capability on the bundle id.** EAS enables Sign in with Apple on the App ID `dk.dsgit.cotraining` itself when the entitlement is in the build (Expo, *iOS capabilities*), unless `EXPO_NO_CAPABILITY_SYNC=1` is set on your machine or on expo.dev. After the first signed build with the flag, open <https://developer.apple.com/account/resources/identifiers/list>, the identifier `dk.dsgit.cotraining`, and check that *Sign In with Apple* is ticked (VERIFY). If it is not, tick it there (*Enable as a primary App ID*), save, and build again. Nothing else is needed on the API: its Apple audience defaults to the bundle id (`appleAudiences = ''` in `infra/main.dev.bicepparam`).
    2. **Google on iOS (optional).** In the Google Cloud console (<https://console.cloud.google.com/apis/credentials>), in a project you own, configure the OAuth consent screen (External, testing, your own Google account as a test user), then *Create credentials*, *OAuth client ID*, type *iOS*, bundle id `dk.dsgit.cotraining`. Copy the client id (`<digits>-<id>.apps.googleusercontent.com`; it is public, not a secret, and Google gives no client secret for iOS). Then:
       - on expo.dev, the project's *Environment variables*, add `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` with that id to the `production` (and `preview`) environment. Never in `apps/mobile/eas.json`: `app.config.test.ts` fails when a profile commits one;
       - in `infra/main.dev.bicepparam` set `googleAudiences` to the same id, and deploy (`docs/DEPLOY.md`). Until both are set the app says Google sign-in is not set up and `/v1/auth/google` answers 503;
       - after the build, the device checks RT20 (Google puts the app's nonce in the code-flow ID token) and RT40 (the `…:/oauthredirect` link returns to the app) from W4 decision 15 (VERIFY).
    3. **The link domain (needed for the mailed sign-in link; the invite link uses it too).** On expo.dev set `COTRAINING_LINK_DOMAIN` to the bare host of the static web site (for example `<name>.azurestaticapps.net`, no scheme), and deploy the web site with `COTRAINING_APPLE_APP_IDS=<Team ID>.dk.dsgit.cotraining` so its `apple-app-site-association` claims `/i/*` and `/auth/magic-link` for the app (`apps/web/AGENTS.md`). In `infra/main.dev.bicepparam` set `magicLinkBaseUrl` to `https://<that host>/auth/magic-link` (`docs/DEPLOY.md`, "Email sender").
    4. **The "email me a link" entry.** Only after the API sends mail (`docs/DEPLOY.md`, "Email sender"): add `EXPO_PUBLIC_MAGIC_LINK=on` on expo.dev for the profile you build. Never in `eas.json` (`app.config.test.ts` fails on it). Without it the welcome screen shows no such entry and the app has no link route: a mailed link opens the app on its first screen and is dropped unverified (W14d decision 14).
    5. **A new native build.** The entitlement, the Google URL scheme and the associated domain are native: build and submit again (steps 6 to 8). An over-the-air update cannot carry them.
    6. **The device test, with your own Apple ID** (VERIFY, the slice's manual criteria): open the app, *Log ind med Apple*, share your name (Apple asks once), confirm 16+ on screen 2, and see your name prefilled on the profile; sign out from the profile; sign in again (no 16+ screen this time, the same account); then delete the account from *Indstillinger*. A 401 on the first sign-in means the hosted API refused the token's audience: set `appleAudiences` to `dk.dsgit.cotraining` explicitly and deploy.

## Configuration

| Variable | Used for | Default |
| --- | --- | --- |
| `COTRAINING_IOS_BUNDLE_ID` | `ios.bundleIdentifier` (open item O1) | none; outside a build the plainly invalid `invalid.cotraining.placeholder` |
| `COTRAINING_EAS_PROJECT_ID` | `extra.eas.projectId` | none; omitted outside a build |
| `EXPO_PUBLIC_API_BASE_URL` | the API the app calls (`extra.apiBaseUrl`); set in `eas.json` for preview and production | `http://localhost:4710` (the local compose api) outside a build and in development; none in preview and production |
| `COTRAINING_BUILD_PROFILE` | strict mode; set by every `eas.json` profile | unset outside a build |
| `EXPO_PUBLIC_DEV_SIGNIN` | the D8 test sign-in screen (`extra.devSignIn`); exactly `on` turns it on, set as an expo.dev environment variable, never in `eas.json` (step 11). Must be off before any external release (W18) | off; `development` sets `off` explicitly |
| `COTRAINING_APPLE_SIGNIN` | Sign in with Apple (`extra.appleSignIn`, `ios.usesAppleSignIn`). With `on` the build carries the `com.apple.developer.applesignin` entitlement, which EAS syncs to the App ID (step 12.1); without it the entitlement is stripped and the screen says Apple sign-in is not set up. Set to `on` in `eas.json` for `preview` and `production` since W14d (`app.config.test.ts` pins it) | off; `development` leaves it unset |
| `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` | the public Google iOS client id (`extra.googleIosClientId`) and its reversed redirect scheme; strict mode refuses a malformed one. Set on expo.dev, never in `eas.json` (step 12.2) | unset: the screen says Google sign-in is not set up |
| `COTRAINING_LINK_DOMAIN` | the host of the invite and magic links (`ios.associatedDomains` `applinks:<host>`, `extra.linkDomain`); set on expo.dev (step 12.3) | unset: links use the `cotraining://` scheme only |
| `EXPO_PUBLIC_MAGIC_LINK` | the "email me a link" entry and route (`extra.magicLink`, W14d); exactly `on` turns it on, set on expo.dev once the API sends mail, never in `eas.json` (step 12.4) | off |

## Troubleshooting

- `cotraining app.config: COTRAINING_IOS_BUNDLE_ID is not set (open item O1) for build profile "production". See docs/RELEASE-IOS.md.` Step 5 was skipped in this shell, or the EAS environment variable is not set for this environment.
- `cotraining app.config: COTRAINING_IOS_BUNDLE_ID "…" is not a usable bundle identifier.` The id is not reverse-DNS (letters, digits and hyphens, at least two dot-separated parts, each starting with a letter) or still contains `placeholder`.
- `cotraining app.config: COTRAINING_EAS_PROJECT_ID is not set …` or `… is not an EAS project id (a UUID).` Run step 4 and copy the UUID it prints.
- `cotraining app.config: EXPO_PUBLIC_API_BASE_URL is not set …`, `… is not https …` or `… is a local address the phone cannot reach …` The preview or production profile in `eas.json` lost its hosted address or holds an unusable one. Use the deploy run's `apiFqdn` with `https://` (step 9).
- `cotraining app.config: EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID "…" is not a Google iOS client id.` The value is not the iOS client id from the Google Cloud console (`<digits>-<id>.apps.googleusercontent.com`). Leave the variable unset until that client exists.
- A signed build fails on the Sign in with Apple entitlement: the App ID lacks the capability and EAS did not sync it (capability sync off). Enable it on the App ID (step 12.1) and build again.
- The welcome screen still says "Log ind med Apple er ikke sat op i denne version endnu." on a TestFlight build: the build predates W14d or came from a profile without `COTRAINING_APPLE_SIGNIN=on`; build again from `preview` or `production`.
- App Store Connect rejects the upload for a missing icon or encryption answer: see steps 6 and 3; the placeholder icon is 1024x1024 without alpha, as Apple requires.

## What never goes into the repository

Apple ID, password or app-specific password, Team ID, App Store Connect API key (`.p8`), distribution certificate (`.p12`), provisioning profile, Expo access token. EAS and App Store Connect hold them.
