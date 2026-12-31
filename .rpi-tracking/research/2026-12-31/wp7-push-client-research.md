<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp7-push-client | agent: research:wp7-push-client -->
# Research: wp7-push-client (mobile push client, `apps/mobile/lib/push`)

**Commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5
**Branch:** run/wp7-push-client
**Repo:** cotraining (worktree C:/dev/af-wt/wp7-push-client)
**Date:** 2026-12-31

W14b slice of the CoTraining BUILD (pipeline `cotraining`, WP7). cotraining-D12 lifts D6's build lock and the 2026-12-27 hold on this slice: push is built for real and runs on David's own devices with the synthetic testers only; real users wait for C1 to C4 (decision file `delivery/cotraining/decisions/2026-12-31-2.md` in the platform repo). The slice adds the Expo app's push client: the notification permission ask, the Expo push token registered and removed through the landed `/v1/me/devices` API, the Android channels and iOS categories the trigger table needs, deep links from a tapped notification, the denied and settings states with copy, the config for the notification entitlement, and the DECISIONS section and AGENTS.md update. Research only; no code was written. `node_modules` does not exist in the worktree (`ls node_modules | wc -l` = 0), so no test or build was run; the two npm packages were inspected as downloaded tarballs in a scratch directory and never executed.

## Scope and Success Criteria

- Scope in: `apps/mobile/lib/push/*` (new), a mount point in `app/_layout.tsx`, a notifications row in Settings (screen 22) and its test, an additive `app.config.ts` change, i18n keys (da and en), two dependencies in `apps/mobile/package.json` and `package-lock.json`, `docs/DECISIONS.md` section, `apps/mobile/AGENTS.md`.
- Scope out: `services/`, `scripts/spikes/`, `infra/` (task bound); the server's Expo sender (slice `wp7-expo-push-sender`, running in parallel in `C:/dev/af-wt/wp7-expo-push-sender`); the capture screen and the live session (`wp4-*`); any eas, az, gh call; real users.
- Assumptions (nobody could be asked; all recorded again in the result):
  1. The push payload the server will send is not defined yet (see Evidence, "The payload gap"); the client reads a `data.kind` and optional ids defensively and falls back to Today.
  2. `app.config.test.ts`'s D6 block (lines 134-153) is the "what it guards" and stays byte-identical; push config is therefore off by default behind a flag, as Sign in with Apple is.
  3. `expo-device` is not needed (see Selected Approach); only `expo-notifications` is added.
- Success criteria for this research:
  - the planner can begin without re-investigating where the permission ask goes, how sign-out unregisters, what the deep-link map is, or how the config stays inside the guarded test;
  - the approach is supported by cited evidence, and each point the code cannot settle is an Open Decision with a default.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp7-push-client --repo C:/dev/af-wt/wp7-push-client --term expo-notifications --term lib/push --term wp7-push-client --term registerDevice` exited 1 with 370 hits (19 pickaxe, 27 head-file, 324 worktree-file). Every one is dispositioned unrelated or related: the pickaxe commits are earlier slices whose messages or plans mention "expo-notifications", "lib/push" or `registerDevice` as future work (wp0-mobile-shell f958906, wp8-shared-components 98895c4/c846dd0/3a12b6d, wp8-pact-profile-settings-shell 4c9e607 "without ... push controls", wp1-mobile-signin-profile 0d60986/e8843ec which built `registerDevice` and did not call it, wp1-identity-api 8fa110e/4464c7a/5e3d779/968aae7 which built the endpoint); the head-file and worktree-file hits are `.rpi-tracking` plans, research and changes logs of those slices and of `wp7-triggers-nudges` (67bdffe, "wp7-push-client" named as the follow-up, DECISIONS item 15); the worktrees `wp7-push-client` and `w14-wp7-push-client-union` are this slice's own and `wp7-expo-push-sender` is the server half. Direct check: `apps/mobile/lib` has no `push` directory (listing at the recorded commit: api, auth, i18n, live, pact, query-client.ts, testing, theme.test.ts, theme.ts, tokens), `grep -rln "expo-notifications"` over the app's source finds only tests that forbid it (`app.config.test.ts`, `features/chat/no-realtime.test.ts`, `features/settings/SettingsScreen.test.tsx`, `features/verify/SnapSet.test.tsx`, `lib/auth/no-async-storage.test.ts` hits are the word in guards or comments), and `package.json` lacks both packages. No same-change hit.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; nothing in `lib/push` exists, `registerDevice` is built and called by nothing (`apps/mobile/lib/api/me.ts:45-53`, docs/DECISIONS.md W4 item 9).
- Premise: N/A - new work; the task rests on no claim about today's behaviour beyond the ones cited under Evidence (each verified there).

## Research Questions

1. Where does the spec or design put the notification permission ask?
2. What does the landed device API take and give, and what is already built on the client?
3. Which session events must register and unregister the token, and how, given the session store's sign-out order and that `wp1-signin-live` edits the same area in parallel?
4. What does the trigger table need as channels and categories, and what does the server put in a push that a tap can route on?
5. Which screens exist for each trigger's action, so a deep link goes only to a screen that exists?
6. How does the config change fit inside `app.config.test.ts`, and what do the two packages pin to?
7. Which existing guards and tests forbid push today and must change with this slice?
8. How are the denied, blocked and unsupported states shown, and with what copy convention?

## Selected Approach

**A small `lib/push/` module of injected-dependency parts, a Zustand store for the permission and registration state, one lifecycle component mounted in the root layout, a notifications row in Settings that is the one place the ask can be made by a tap, a flag-gated config, and the one unavoidable additive hook in `session.signOut`.**

**Rationale:** the codebase already has the shape: `createSessionStore(deps)` with injected deps and a default (`apps/mobile/lib/auth/session.ts:36-75, 111-125`), typed API wrappers that are built and waiting (`lib/api/me.ts:45-62`), and a capability report that is built to take the token (`lib/auth/capability.ts:6-7, 40-47`). The Apple sign-in flag (`app.config.ts:62-64, 140-158`) is the proven way to put a native capability behind an env flag so the default config, and the test that guards it, do not move.

**Pattern reference:** `apps/mobile/lib/auth/session.ts:111-125` (deps with a `defaultDeps`), `apps/mobile/lib/auth/session.ts:333-340` (a `store.subscribe` that reacts to leaving `signed-in`), `apps/mobile/app.config.ts:44-47, 158` (the entitlement strip) and `apps/mobile/app/+native-intent.ts:13-23` (a link that never throws and falls back).

**Implementation impact (preview, not a plan):**

- `apps/mobile/lib/push/` new: `permission.ts` (read and request, `canAskAgain`, platform support), `token.ts` (`getExpoPushTokenAsync` with the project id from `extra.eas.projectId`, errors mapped to named states), `register.ts` (register on sign-in with permission granted, on a token change, unregister), `channels.ts` (Android channels, iOS categories), `links.ts` (pure `routeForNotification(data, ctx)`; the deep-link map), `store.ts` (state machine) and `PushLifecycle.tsx` (the mounted effect: response listener, last-response read on cold start, token listener, foreground handler), each with a test; the module reaches the network only through `lib/api/me.ts` and `useSession.authed`.
- `apps/mobile/app/_layout.tsx`: one additive mount of `<PushLifecycle />` inside the `QueryClientProvider` (the layout already hosts `LiveAnnouncer` and `CameraLivePill` the same way, lines 132-133).
- `apps/mobile/lib/auth/session.ts`: one optional dep `beforeSignOut` called, best effort, at the start of `signOut` before `generation += 1` and the logout (the only way to unregister with a still-valid bearer; see Evidence). `wp1-signin-live` edits the same file in parallel (its worktree `C:/dev/af-wt/wp1-signin-live`); keep this edit to a few lines so the merge is mechanical.
- `apps/mobile/features/settings/SettingsScreen.tsx` and `.test.tsx`: a notifications row (state line, "Turn on", "Open settings") and the negative control changes from "no push control" to "no push control other than this one" (the file's own header, `SettingsScreen.tsx:5-7`, says push comes with WP7).
- `apps/mobile/lib/i18n/da.ts` and `en.ts`: a `push` group (permission, denied, blocked, unsupported, channel names, category labels), comments marking the new copy "drafted unattended, for David's read (UX-SPEC 11)" as `da.ts:73, 449, 562` do.
- `apps/mobile/app.config.ts`: a `COTRAINING_PUSH` flag (exactly `on`), `expo-notifications` in `plugins` and `extra.push` only when on, a strip of the plugin's `aps-environment` when off if the package auto-applies (to be verified once installed, see Alternatives and Open Decision 5).
- `apps/mobile/package.json`, `package-lock.json`: `expo-notifications@~58.1.12` only.
- `docs/DECISIONS.md` (W14b section), `apps/mobile/AGENTS.md` (the overview paragraph, the D6 rule at line 54, the Settings sentence).

### Decisions the approach makes, each with its evidence

1. **The permission is asked only from a user tap, never at launch or sign-in.** Spec and design name no moment (see Evidence, Spec), so the safest reading of the task's "never at first launch unless the spec says so" is a tap on a row or a prompt whose own key is the ask. Default: a Settings row; plus an optional one-key prompt on Today once the pact is active (Open Decision 1).
2. **Registration is a function of three facts: signed in, permission granted, a token.** It runs on each of: session reaching `signed-in`, a permission change observed on return to the foreground, and the token listener firing. Each call is `POST /v1/me/devices` (an upsert keyed by the token: W3 decision 19, `docs/DECISIONS.md:297`), so a repeat is harmless; the response `id` is kept in memory only.
3. **No `expo-device`.** The task allows it "if needed". It is not: `capabilityReport` already derives platform, OS and app version from `Platform` and `Constants` (`lib/auth/capability.ts:50-56`), and `getExpoPushTokenAsync` rejects where push cannot work (a simulator, no project id), which the client maps to an `unavailable` state. One dependency, not two.
4. **Unregister is best effort in two layers.** Layer one: `DELETE /v1/me/devices/{id}` with the bearer before the session's logout (needs the `session.ts` hook). Layer two, when that fails (offline, 401): `Notifications.unregisterForNotificationsAsync()` (exported by the installed package, `build/index.d.ts:2`) so the token the server holds stops being valid and the drain records `unregistered` and gives up that device (DECISIONS W5 item 4, `docs/DECISIONS.md:309`). Without layer two a signed-out device keeps receiving the previous user's pushes, which carry the partner's first name (`push_copy.render`).
5. **A tap routes by `data.kind` to the screen that exists, else to Today** (see the map below). It never builds a route from a field it did not validate (UUID or `YYYY-MM-DD` shape, the same checks `+native-intent.ts` makes on an invite code) and never throws.
6. **The config change is flag-gated so `app.config.test.ts` is not edited.** The test builds `buildConfig({...ids}, base)` with no push flag and asserts no `expo-notifications` plugin and no `aps-environment` (`app.config.test.ts:145-153`); a flag defaulting to off keeps both true, and new tests cover the on case. This is exactly how `appleSignIn` coexists with its tests (`app.config.test.ts` Apple block, `app.config.ts:158`).

### Deep-link map (the "only to screens that exist" rule)

Routes that exist at the recorded commit: `/` (Today), `/plan`, `/streak`, `/chat`, `/pact`, `/pact/terms`, `/settings`, `/profile`, `/verify/[session]`, `/rescue/[session]`, `/recap/[week]`, `/invite`, `/invite/[code]`, `/admin/reports` (`apps/mobile/app/` listing; guards `app/_layout.tsx:41-57`). `plan`, `verify`, `rescue`, `streak`, `chat`, `recap` and `pact` exist only with a pact (`hasPact` guard, `_layout.tsx:48-57`), so a link that cannot be honoured (no pact, or signed out) must land on Today and not on a dropped route.

Trigger, action (`push_copy.CATALOGUE`), and the target:

| Trigger (recipient) | Action | Target | Needs an id the server must send |
| --- | --- | --- | --- |
| `plan_not_set` (self) | `plan_week` | `/plan` | none |
| `plan_locked` (both) | `view_week` | `/plan` | none |
| `slot_starting` (self) | `start_session` | `/` (Today holds the Start key: `CheckInPanel`) | none |
| `partner_due` (partner) | `nudge` | `/` (Today) | none |
| `session_started` (partner) | `react` | `/` (Today shows the partner's live session) | none |
| `snap_now` (self) | `snap_now` | `/` and a **named follow-up**: the capture screen `cotraining://capture/<session_id>` (`design/ARCHITECTURE.md:152`) is built by `wp4-*` | `session_id` later |
| `partner_live_snap` (partner) | `react` | `/` (no snap screen exists; `features/verify/SnapSet` is static) | none |
| `session_finished` (partner) | `verify` | `/verify/<session_id>` when the id is present and valid, else `/` (Today lists "waiting for my verdict": `features/today/TodayScreen.tsx` header, `PendingVerify`) | `session_id` |
| `verification_pending` (verifier) | `verify` | same as `session_finished` | `session_id` |
| `proof_approved` (owner) | `view` | `/` | none |
| `proof_disputed` (owner) | `view` | `/` (the dispute is on the session row on Today) | none |
| `slot_overdue` (partner) | `call_out` | `/` | none |
| `day_ending` (self) | `prove_it` | `/` | none |
| `session_missed` (partner) | `rescue` | `/rescue/<session_id>` when present and valid, else `/` (Today lists open offers: `RescueOffers`) | `session_id` |
| `rescue_expiring` (partner) | `rescue` | same as `session_missed` | `session_id` |
| `week_closed` (both) | `week_recap` | `/recap/<week_start>` when present and valid, else `/` (Today carries `RecapLink`) | `week_start` |
| `nudge`, `call_out` (recipient) | `view` or none | `/` | none |
| `chat_message`, `reaction` (recipient) | `open_chat` | `/chat` | none |

Sources: trigger and action names `services/api/cotraining/domain/push_copy.py:42-79`; recipients `services/api/cotraining/domain/notify.py:111-135`; routes and guards as above. Where the table says "else `/`" the planner implements the fallback as the single code path; the id-bearing rows light up the day the server sends the id (see "The payload gap").

## Evidence

### Codebase

- `apps/mobile/lib/api/me.ts:45-62` - `registerDevice(baseUrl, bearer, device, fetchImpl)` and `removeDevice(baseUrl, bearer, deviceId)` are typed, tested (`lib/api/me.test.ts`) and called by nothing; the comment says "Not called in this slice: it needs a push token, which WP7 supplies".
- `packages/contracts/openapi.json` `DeviceRegistration` (lines 304-362): required `expo_push_token` (1 to 200 characters), `platform` (ios or android), `dual_capture` (`simultaneous`, `sequential`, `none`), optional `os_version` and `app_version` (200 characters); `additionalProperties: false`. `DeviceResponse` (363-421) has `id` and never carries the token (DECISIONS W3 item 15, `docs/DECISIONS.md:293`).
- `apps/mobile/lib/auth/capability.ts:6-7, 17-33, 40-47` - `capabilityReport` and `deviceReport()` build everything of the registration except the token, `dual_capture` defaults to `none` "until `modules/dual-capture` reports more"; `deviceReport()` is null on web.
- `docs/DECISIONS.md:297` (W3 item 19) - a token registered by another user moves to the new user with no trace; RT43 (item 21, `:299`) records no per-user device cap and an event per re-registration, so registering on every sign-in and token change is allowed and each costs one event: the client should skip a call whose token and capability equal what it last registered in this process.
- `apps/mobile/lib/auth/session.ts:306-323` - `signOut` bumps `generation`, sets `signingOut`, waits for refreshes, loads the stored pair, calls `api.signOut` (logout, best effort), then `signedOut(null)` which clears the tokens. After `signedOut` there is no bearer, so a `store.subscribe` on `status` (the pattern at `:333-340`) cannot call `DELETE /v1/me/devices/{id}`. `authed` (`:152-160`) refreshes once on a 401.
- `apps/mobile/lib/auth/session.ts:333-340` - an existing `store.subscribe` that reacts to any step out of `signed-in`; the push store may use the same mechanism for the registration half (sign-in), which needs no edit to `session.ts`.
- `apps/mobile/app/_layout.tsx:41-65` (routes and guards), `:86-96` (`useForgetOnSignOut` clears the query cache and the held invite on the step out of `signed-in`), `:132-133` (`LiveAnnouncer` and `CameraLivePill` mounted after the stack).
- `apps/mobile/app/+native-intent.ts:13-23` - `redirectSystemPath` is called for every link the system opens; an invite link is rewritten to `/invite/<code>`, any other path passes through, and it never throws. Expo Router also calls it for a notification response whose `data.url` is set (the same hook is documented for notification taps in the Expo Router notifications guide; not fetched in this run, verify at plan time, see Potential Next Research). The client's own `links.ts` is the one place that maps `data.kind`, so the `redirectSystemPath` hook is only the fallback for a payload that carries a `url`.
- `apps/mobile/app.config.ts:21-23` - "No camera, microphone, photo library or push permission is declared (D6)"; `:60-64` `appleSignIn` read as exactly `on`; `:140-146` `plugins` list with `...(appleSignIn ? ['expo-apple-authentication'] : [])`; `:158` the strip registered when the flag is off. The header comment block `:1-20` documents each env variable and must gain `COTRAINING_PUSH`.
- `apps/mobile/app.config.test.ts:134-153` - the guard: "D6: the shell declares no camera, microphone, photo or push capability": no `Camera|Microphone|PhotoLibrary` key in `infoPlist`, no `expo-camera` or `expo-notifications` plugin, no `aps-environment` in `ios.entitlements`, for a config built from `{COTRAINING_IOS_BUNDLE_ID, COTRAINING_EAS_PROJECT_ID}` only. An off-by-default flag leaves all three assertions true.
- `apps/mobile/app.config.ts:157-158` and the test's Apple block - the pattern for "with the flag off the entitlement is stripped because Expo auto-applies a plugin for an installed package". Whether `expo-notifications` is auto-applied the same way is not known from the code; see Open Decision 5.
- `apps/mobile/package.json:12-34` - `expo ~58.1.4`, the other `expo-*` packages `~58.x`, `react-native 0.88.2`; no `expo-notifications`, no `expo-device`.
- `apps/mobile/features/settings/SettingsScreen.tsx:5-7` and `SettingsScreen.test.tsx:98, 299-320` - Settings renders no push or notification text (`FORBIDDEN = /push|notifikation|notification/i`) and the catalogue `settings` and `accountData` groups hold no key matching `/push/i`; the test is named "the WP7 negative control" and `docs/DECISIONS.md:476` (W6 item 7) and `:994` (W11 item 9) say it narrows or lifts at WP7. A notifications row needs this test to be changed in the same commit, and the new copy must live outside the `settings` group (a `push` group) or the key check must be rewritten.
- `apps/mobile/AGENTS.md:54` - "No camera, upload, push or realtime code before conditions C1 to C4 close (D6) ... No camera, microphone, photo or push permission in `app.config.ts` until then." Superseded for push by cotraining-D12 (lifts D6's build lock; real users still wait); the slice rewrites the sentence and says why. Camera, upload and realtime stay as they are.
- `apps/mobile/features/chat/no-realtime.test.ts:1-28, 30, 56` - reads only `features/chat/*` and `lib/api/chat.ts` and names `expo-notifications` as forbidden there; `lib/push` is outside its file list, so it does not fire. `lib/live`'s own guard "reads its source" for `AppState` (AGENTS.md:54): `lib/push` is a different directory and may use `AppState`.
- `apps/mobile/lib/i18n/da.ts:73, 449, 562` and `en.ts:74, 558` - comment convention for new copy "drafted unattended, for David's read (UX-SPEC 11)". `lib/i18n/catalogues.test.ts:1-60` enforces: every key in both languages, same placeholders, every key used by code, and no copy as a string literal in `app`, `components` or `features` (`lib` is scanned for use, not for literals), so the channel names and category labels used by `lib/push` come from the catalogue through `i18n.t`.
- `apps/mobile/jest.config.js` - preset `jest-expo`; tests mock native modules with `jest.mock('expo-router', ...)` (`features/*/*.test.tsx`, ten call sites), so `expo-notifications` is mocked the same way at the module boundary.

### The server side the client must match

- `services/api/cotraining/domain/notify.py:111-135` (`POLICY`) - 20 triggers with recipient, timing and quiet policy; `snap_now` is `exempt` (never held, never switched off) and `unwired`; `partner_live_snap` is `silent` and `unwired`; `chat_message` and `reaction` are `unwired`; `session_finished`, `verification_pending` and `session_missed` carry `opt_out_allowed=False`.
- `services/api/cotraining/domain/push_copy.py:42-79, 82-100` - `Trigger` (20 values) and `Action` (13 values, each trigger one action) and `ACTION_LABELS` in da and en (for example `verify` = "Godkend" / "Verify"). These are the labels a notification category's buttons would show.
- **The payload gap.** `services/api/cotraining/app/ports.py:477-486` - `PushMessage` is `token`, `kind`, `body`, `silent`: no data object, no entity id, no channel, no category, no interruption level. `services/api/cotraining/app/outbox.py:107-142` - `enqueue_push` stores `payload = {body, tz, quiet}` and `kind = trigger.value`, and takes an `entity_id` that is used only for the dedupe key. So today a push cannot carry a `session_id`, a `week_start`, a channel id or a category; the id-bearing deep links in the map are not possible until the Expo sender slice (`wp7-expo-push-sender`, in parallel, untouched at the recorded commit: its worktree `git status` is clean and it holds no research for this topic) or a later one adds them. `docs/DECISIONS.md:1018` (W12a item 15) says the same: "the drain's row lock while sending is for `wp7-push-client` to revisit", which is a server matter, outside this slice (no `services/` edits).
- `design/ARCHITECTURE.md:70` (platform repo `delivery/cotraining/design/`) - `lib/push/` is "expo-notifications: device token registration, channels (`snap-now` high importance), category actions, deep links to the capture screen". `:152` - the snap-now push is "text only, time-sensitive on iOS, the `snap-now` channel on Android, deep link `cotraining://capture/<session_id>`".

### Spec (platform repo `delivery/cotraining/`)

- `SPEC.md:195-202` (WP7, AC-7.1 to AC-7.6): `AC-7.3` snap now, proof to verify and session missed cannot be switched off and snap now is never held; a partner live snap inside quiet hours is silent; `AC-7.5` delivery to a physical iOS and Android device "with the sound and priority the platform allows", and what a platform refuses is an architecture finding; `AC-7.6` once per moment.
- `SPEC.md:341` and `BRIEF.md:333-359` - every push names the partner and carries exactly one action; copy lives in a catalogue with three variants.
- **Where the permission is asked: nothing in the spec, brief, UX-SPEC or ARCHITECTURE says.** `grep -n -i "permission"` over `SPEC.md` finds only the camera (AC-4.8, AC-9.5: "The camera permission is requested with a purpose string before the first Start"); `design/UX-SPEC.md:38-40, 97, 144` is the camera-needed screen 8 only; `BRIEF.md:322` lists a Settings row "Notifications, quiet hours, language, export, delete account, blocked users". The one thing the documents do say is that Settings holds a Notifications row, which is the anchor for Decision 1. `design/ARCHITECTURE.md:65` puts "permission" in the Start sheet, which is the camera.
- `design/UX-SPEC.md:100` - screen 11, "Snap now: lock-screen alert", is an OS notification "built as placeholder (lock)".

### External

- npm registry (read-only `npm view`, verified 2026-12-31): `expo-notifications` dist-tag `latest` 58.1.12, versions 58.1.10 to 58.1.12 exist; `expo-device` `latest` 58.0.5.
- `expo@58.1.4` tarball `bundledNativeModules.json:75` pins `"expo-notifications": "~58.1.12"` and `:43` `"expo-device": "~58.0.5"` (downloaded to the session scratch directory with `npm pack`, read, not executed; verified 2026-12-31). So `npx expo install expo-notifications` from `apps/mobile` resolves to `~58.1.12`, the version this research inspected.
- `expo-notifications@58.1.12` package (same method): peer dependencies `expo`, `react`, `react-native` (`package.json:43-47`); dependencies `expo-application ~58.1.2`, `expo-constants ~58.0.16`, `badgin`, `@expo/image-utils`, `abort-controller` (`:28-34`) - `expo-application` is a new transitive native module, `expo-constants` is already installed. `build/index.d.ts` exports `getExpoPushTokenAsync`, `unregisterForNotificationsAsync`, `setNotificationChannelAsync`, `setNotificationCategoryAsync`, `useLastNotificationResponse`, the token and notification emitters, `NotificationPermissions` and `NotificationsHandler`. `build/Tokens.types.d.ts:77-84` - `getExpoPushTokenAsync({projectId})` defaults to `Constants.expoConfig.extra.eas.projectId`. `build/Notifications.types.d.ts:450-454` - `InterruptionLevel` is `passive | active | timeSensitive | critical`.
- `expo-notifications@58.1.12` config plugin (`app.plugin.js` -> `plugin/build/withNotifications`): `withNotificationsIOS` (`plugin/build/withNotificationsIOS.js:45-79`) takes `mode` (default `development`), `sounds`, `enableRemoteNotifications` (default true), writes `aps-environment = mode` into the entitlements when absent and adds `remote-notification` to `UIBackgroundModes`; `withNotificationsAndroid` takes `icon`, `largeIcon`, `color`, `sounds`, `defaultChannel` and writes manifest metadata. The `mode` is `development` by default, so a production build needs `mode: 'production'`; the plugin options are therefore build-profile dependent (Open Decision 5).
- Expo Router and Expo notification-response docs (the exact `redirectSystemPath` behaviour for a tapped notification, and the cold-start read `useLastNotificationResponse`) were not fetched in this run; the package typings above confirm the API names only. Marked for the planner to confirm against the installed package's README before the link code is written.

### Conventions Observed

- Injected-deps store with a default: `lib/auth/session.ts:36-75, 111-125` and its tests with a fake (`lib/auth/session.test.ts`).
- API wrappers take `(baseUrl, bearer, ..., fetchImpl?)`, are called only through `useSession.authed` (`session.ts` header comment, W5 decision 1), and have a sibling `.test.ts`.
- Route files only re-export screens (`app/verify/[session].tsx`); screens live in `features/<name>/` with `queries.ts`, `rules.ts`, `view.ts` and tests.
- New copy is drafted unattended, marked in a comment as "for David's read (UX-SPEC 11)", in both catalogues (`da.ts:73, 449, 562`).
- A native capability sits behind an env flag read as exactly `on`, with the default config and its test untouched (`app.config.ts:62-64`).
- A guard test reads source as text with `\r\n` folded (`features/chat/no-realtime.test.ts:18-22`); any new source guard folds the same.
- Tests: synthetic ids only (`app.config.test.ts:3-6`, `lib/testing/fixtures.ts`); a flaky jest timeout under load is retried, per the task (up to 12 reruns, each noted in the changes log).
- Settings sections are headers, link rows reach 44 pt by `minHeight` through `ui.linkTarget`, states are inline text in a polite live region, never a Modal (`SettingsScreen.tsx` header comment lines 8-12; `components/modal-guard.test.ts` named there).

## Alternatives Evaluated

### Alternative A: ask for permission at sign-in or first launch

- Summary: call `requestPermissionsAsync()` when the session reaches `signed-in`, so registration is automatic.
- Pros: one fewer tap; every signed-in device registers.
- Cons: the prompt arrives before the user has a pact or any reason to want a push; on iOS one refusal is permanent (the OS never asks again), which would spend the only ask at the worst moment; the task forbids first launch unless the spec says so, and the spec does not.
- Rejected because: the spec names no moment (Evidence, Spec) and the task forbids it.

### Alternative B: ask in the Start sheet, next to the camera permission

- Summary: ride on the Start sheet of ARCHITECTURE.md:65 ("consent, intended length, permission").
- Pros: the user is mid-intent; `snap_now` needs push exactly when a session runs.
- Cons: the Start sheet is `features/session/`, built by `wp4-*` slices that do not exist at this commit (no `features/session` directory); it would couple this slice to an unbuilt screen and to the camera permission ask; AC-9.5 puts only the camera permission there.
- Rejected because: the screen does not exist; recorded as the right home for a later re-ask (Potential Next Research).

### Alternative C: unregister from a `store.subscribe` on the step out of `signed-in`

- Summary: no edit to `session.ts`; the push store watches `status`.
- Pros: zero change to a file a parallel slice edits.
- Cons: by the time `status` is `signed-out` the Keychain pair is cleared (`session.ts:306-323`), so `DELETE /v1/me/devices/{id}` has no bearer and cannot succeed; only the local `unregisterForNotificationsAsync()` layer would run, which leaves the server row until a drain finds the token invalid.
- Rejected as the only mechanism: kept as layer two, with the small `beforeSignOut` hook as layer one.

### Alternative D: add `expo-device` for an `isDevice` guard and the device name

- Summary: refuse push on a simulator before the token call.
- Pros: a clearer unsupported state.
- Cons: a second native dependency; `getExpoPushTokenAsync` already fails there and the client maps the failure; the registration takes no device name (`DeviceRegistration` has none).
- Rejected because: nothing in the registration needs it and the task allows it only "if needed".

### Alternative E: put push config unconditionally in `app.config.ts` and edit `app.config.test.ts`

- Summary: declare the plugin and the entitlement always and rewrite the D6 test block.
- Pros: simplest config.
- Cons: the task says not to touch what the test guards; a build without the capability on its App ID fails signing, which is why the Apple entitlement is flag-gated and stripped; a flagged build keeps today's `eas.json` profiles building.
- Rejected because: the flagged form meets the task and has precedent (`app.config.ts:62-64, 158`).

### Alternative F: client-side local scheduling of reminders instead of server push

- Summary: `scheduleNotificationAsync` for plan and slot reminders.
- Pros: works offline.
- Cons: duplicates the server's trigger table and quiet-hours logic (`notify.py`), which the server judges when due (DECISIONS W12a item 6, `docs/DECISIONS.md:1009`); two sources of truth for AC-7.2 and AC-7.3.
- Rejected because: the spec makes the outbox the one sender (AC-7.1).

## Open Decisions for the User

1. **Where the permission is asked** - the spec, brief and design name no moment (Evidence, Spec). Options: (a) only a tap on a Settings row (BRIEF.md:322 lists Settings "Notifications"); (b) (a) plus a one-key prompt on Today once the pact is active ("Turn on notifications" / "Not now"), the first moment a push has value. **Recommendation: (b)**, because a Settings-only ask is found by nobody and the prompt is a single additive mount on Today, with a stored "not now" so it never nags. The plan implements (a) in all cases and (b) behind the decision; if David wants the ask inside the Start sheet it moves to `wp4-*` (Alternative B).
2. **Server payload for deep links (the payload gap)** - today a push carries only text. For `session_finished`, `verification_pending`, `session_missed`, `rescue_expiring` and `week_closed` to open the right screen, and for `snap_now` to open the capture screen, the Expo sender (`wp7-expo-push-sender`) must send `data` with `kind` and the ids, and Android `channelId`, iOS `categoryId` and `interruptionLevel`. This slice may not edit `services/`. **Recommendation:** define the contract in this slice's DECISIONS section as `data: {kind, session_id?, week_start?}` and have the planner check, at the union review, that the sender slice emits it; until then every link lands on Today, which already lists each pending verdict and offer. Needs David's coordination of the two W14b slices, not a decision between options.
3. **Snap-now routing before the capture screen exists** - the task says go to Today and name the follow-up. Agreed; the named follow-up is "`snap_now` opens `cotraining://capture/<session_id>` when `wp4-*` lands the capture screen".
4. **Unregister on sign-out depends on a hook in `session.ts`** - `wp1-signin-live` edits that file in parallel. Recommendation: the few-line optional `beforeSignOut` dep; if the union review finds a conflict, the push layer falls back to Alternative C's local-only unregister plus the server's `unregistered` give-up, and the follow-up is a server-side unregister on logout (a `services/` change, not this slice).
5. **Config flag and plugin mode** - recommendation: `COTRAINING_PUSH=on` adds `['expo-notifications', {mode: 'development' | 'production'}]` where `mode` follows `COTRAINING_BUILD_PROFILE` (`production` only for the `production` profile) and sets `extra.push = true`. Two things only an install can show: whether `expo-notifications` is auto-applied when merely installed (as `expo-apple-authentication` is, `app.config.ts:44-47`), which would put `aps-environment` in every build and needs the strip when the flag is off; and the resulting entitlement list from `npx expo config --type introspect` (local, no network). The implementer checks both after `npm ci` and adds a test per outcome.
6. **iOS time-sensitive and the Apple capability** - the snap-now push is "time-sensitive on iOS" (`design/ARCHITECTURE.md:152`); `interruptionLevel: 'timeSensitive'` needs the Time Sensitive Notifications capability on the App ID and the Push Notifications capability itself, both Apple Developer account settings that are David's (Team 6CKS8R2J26), as is any APNs key in EAS. The slice declares what the code needs and lists these as David's steps in DECISIONS; it performs none (task bound: no eas, az, gh call). AC-7.5's device test needs them done.
7. **New copy for David's read** - the push group (the ask, "Not now", denied, blocked-in-system-settings with "Open settings", unsupported on this device, the two channel names, the thirteen category labels reuse `ACTION_LABELS` in da and en so they match the server's text: `push_copy.py:82-100`). All drafted unattended and marked.

## Potential Next Research

- Confirm in the installed package and the Expo Router notifications guide how a tapped notification reaches `redirectSystemPath` (`data.url`) and how a cold-start response is read (`useLastNotificationResponse` is exported, `build/index.d.ts:26`) - Reason: the only part of the link flow not verified from source in this run. Reference: `expo-notifications@58.1.12` README after `npm ci`.
- The capture screen and the snap-now deep link - Reason: the named follow-up of this slice. Reference: `design/ARCHITECTURE.md:152`, the `wp4-*` slices.
- The Start-sheet re-ask for a user who declined - Reason: AC-4 needs push for `snap_now`; Alternative B's home once `features/session` exists. Reference: `design/ARCHITECTURE.md:65`.
- Quiet-hours and per-category switches in Settings (BRIEF.md:322 "Notifications, quiet hours") - Reason: the server's `opt_out_allowed` flags exist (`notify.py:111-135`) but no preferences API does; out of this slice. Reference: `docs/DECISIONS.md:1004`.
- The drain's row lock while sending (W5 item 4, W12a item 15) - Reason: the Expo sender slice's concern, named for it by `docs/DECISIONS.md:1018`. Reference: `docs/DECISIONS.md:309`.
- Server-side unregister on logout - Reason: closes the "signed-out device keeps receiving" gap that this slice only narrows (Selected Approach, decision 4). Reference: `apps/mobile/lib/auth/session.ts:306-323`.
