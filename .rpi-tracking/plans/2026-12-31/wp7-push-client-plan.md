<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp7-push-client | agent: plan:wp7-push-client -->
# Implementation Plan: wp7-push-client (mobile push client, `apps/mobile/lib/push`)

**Research:** `.rpi-tracking/research/2026-12-31/wp7-push-client-research.md`
**Date:** 2026-12-31
**Task kind:** new - nothing in `apps/mobile/lib/push` exists; `registerDevice` is built and called by nothing (research §Start Gates)
Recurrence verdict: DOWN - the class "a signed-out or never-registered device that silently misses or wrongly receives pushes" goes down because registration, unregistration and link routing become one tested state machine with pure, unit-tested routing and a flag-gated config guarded by tests

Written unattended by af-planner inside wf-wave (no Agent tool; the research was read in full and the key citations re-checked in the worktree at 232603f: `lib/auth/session.ts:306-341`, `app/_layout.tsx:120-135`, `app.config.ts:18-24, 140-161`, `features/settings/SettingsScreen.test.tsx:98, 297-320`, `apps/mobile/AGENTS.md:54, 116`). The research's Start Gates record is non-blocking (Already shipped NO, Task kind new, Premise N/A).

## Overview

Add the Expo push client to `apps/mobile`: a `lib/push` module (permission, token, register/unregister through `/v1/me/devices`, Android channels and iOS categories, a pure deep-link router), a lifecycle component in the root layout, a Notifications row in Settings that is the only place the permission is asked, a flag-gated `expo-notifications` config, the copy in both catalogues, a DECISIONS section and the AGENTS.md update.

## Objectives

### User Requirements

- "ask for notification permission at the moment the spec or design puts it (never at first launch unless the spec says so)" — Source: STAGE-INPUT task; research §Evidence Spec (no moment named; BRIEF.md:322 lists a Settings "Notifications" row)
- "get the Expo push token and register and unregister it with the landed /v1/me/devices API (on sign-in, token change and sign-out)" — Source: STAGE-INPUT task
- "the notification categories and channels the trigger table needs (snap-now, reminders, nudges)" — Source: STAGE-INPUT task
- "deep links from a tapped notification to the screen each trigger names (only to screens that exist; a snap-now link to a screen not built yet goes to Today and is a named follow-up)" — Source: STAGE-INPUT task
- "Permission-denied and settings states with copy from the catalogue pattern (new copy marked for David's read)" — Source: STAGE-INPUT task
- "Add the needed config in app.config.ts (notification entitlement) without touching what app.config.test.ts guards" — Source: STAGE-INPUT task
- "Add the slice's DECISIONS section and update apps/mobile/AGENTS.md" — Source: STAGE-INPUT task
- "New dependency only expo-notifications (and expo-device if needed), at the version the Expo SDK in package.json pins, installed the way CLAUDE.md says" — Source: STAGE-INPUT task bounds
- "Do not edit services/, scripts/spikes/ or infra/"; no deploy, az, gh or eas call; no git remote; synthetic only; no secrets — Source: STAGE-INPUT task bounds
- "keep edits to shared mobile files (app/_layout.tsx, lib/i18n, fixtures) minimal and additive" — Source: STAGE-INPUT task (parallel slices wp1-signin-live and the API slices)
- "node scripts/check.mjs exits 0 with the slice staged" — Source: STAGE-INPUT task verification

### Derived Objectives

- Only `expo-notifications@~58.1.12` is added; no `expo-device` — Derived from: research §Selected Approach decision 3, §External (`expo@58.1.4` `bundledNativeModules.json:75`)
- Unregister reaches the server with a still-valid bearer through a minimal optional hook before the session's logout, and falls back to `unregisterForNotificationsAsync()` locally — Derived from: research §Selected Approach decision 4, §Alternatives C
- A repeated registration with the same token and capability is skipped within one process (each call costs one server event) — Derived from: research §Evidence (`docs/DECISIONS.md:297-299`, W3 items 19 and 21)
- The client publishes the payload contract it reads (`data: {kind, session_id?, week_start?}`, `channelId`, `categoryId`) in DECISIONS for the parallel sender slice — Derived from: research §Evidence "The payload gap", Open Decision 2
- The Settings WP7 negative control narrows from "no push control" to "the one Notifications row and nothing else" — Derived from: research §Evidence (`SettingsScreen.test.tsx:297-320`, `docs/DECISIONS.md:476, 994`)

## Root Cause and Fix

N/A - new work, not a bug fix.

## Context

### Files this plan touches

All paths are relative to the worktree `C:/dev/af-wt/wp7-push-client`.

- `apps/mobile/package.json` — modify (add `expo-notifications`, via `npx expo install`)
- `package-lock.json` — modify (the root workspace lockfile the install rewrites)
- `apps/mobile/lib/push/permission.ts` — add
- `apps/mobile/lib/push/permission.test.ts` — add
- `apps/mobile/lib/push/token.ts` — add
- `apps/mobile/lib/push/token.test.ts` — add
- `apps/mobile/lib/push/channels.ts` — add
- `apps/mobile/lib/push/channels.test.ts` — add
- `apps/mobile/lib/push/links.ts` — add
- `apps/mobile/lib/push/links.test.ts` — add
- `apps/mobile/lib/push/store.ts` — add
- `apps/mobile/lib/push/store.test.ts` — add
- `apps/mobile/lib/push/PushLifecycle.tsx` — add
- `apps/mobile/lib/push/PushLifecycle.test.tsx` — add
- `apps/mobile/lib/push/boundary.test.ts` — add (source guard)
- `apps/mobile/lib/auth/sign-out-hooks.ts` — add
- `apps/mobile/lib/auth/sign-out-hooks.test.ts` — add
- `apps/mobile/lib/auth/session.ts` — modify (one optional dep, a few lines, at `:39` type, `:107` default, `:306` `signOut`)
- `apps/mobile/lib/auth/session.test.ts` — modify (two cases for the hook)
- `apps/mobile/app/_layout.tsx` — modify (one import, one `<PushLifecycle />` line after `<CameraLivePill />`, `:133`)
- `apps/mobile/features/settings/SettingsScreen.tsx` — modify (Notifications section; header comment `:4-7`)
- `apps/mobile/features/settings/SettingsScreen.test.tsx` — modify (the WP7 negative control `:297-320` and new row cases)
- `apps/mobile/lib/i18n/da.ts` — modify (new `push` group, additive)
- `apps/mobile/lib/i18n/en.ts` — modify (new `push` group, additive)
- `apps/mobile/app.config.ts` — modify (`COTRAINING_PUSH` flag, plugin, `extra.push`, strip when off, header comment `:1-24`)
- `apps/mobile/app.config.push.test.ts` — add (the flag-on and flag-off cases; `app.config.test.ts` is not edited)
- `apps/mobile/AGENTS.md` — modify (`:54` boundary sentence, overview and Settings sentences, a `lib/push` paragraph)
- `docs/DECISIONS.md` — modify (a `## W14b decisions (slice wp7-push-client, 2026-12-31)` section before `## David's decisions`, `:1121`)
- Read-only references: `apps/mobile/lib/api/me.ts:45-62`, `apps/mobile/lib/auth/capability.ts`, `apps/mobile/app/+native-intent.ts`, `apps/mobile/app.config.test.ts:134-153`, `apps/mobile/lib/i18n/catalogues.test.ts`, `apps/mobile/features/chat/no-realtime.test.ts`, `services/api/cotraining/domain/push_copy.py:42-100`, `services/api/cotraining/domain/notify.py:111-135`, `packages/contracts/openapi.json:304-421`, `node_modules/expo-notifications/build/*.d.ts` and its README after install.

### Standards to follow

- `CLAUDE.md` (worktree) — `npm ci` to install; `node scripts/check.mjs` is the verification; synthetic data; no secrets.
- `apps/mobile/AGENTS.md:116` — install Expo packages with `npx expo install <pkg>` from `apps/mobile`; keep one `react` in the root lockfile (`npm ls react`).
- `apps/mobile/AGENTS.md` boundaries — no eas command; ids from the environment; tokens only through `lib/auth/session.ts`.
- `lib/auth/session.ts:111-125` — injected deps with a `defaultDeps`; tests use fakes.
- API wrappers are called only through `useSession.getState().authed` (session header comment, W5 decision 1).
- `lib/i18n/catalogues.test.ts` — every key in both languages, same placeholders, every key used; no copy literal in `app`, `components`, `features`.
- New copy carries the comment "drafted unattended, for David's read (UX-SPEC 11)" (`da.ts:73, 449, 562`).
- `SettingsScreen.tsx:8-12` — section headers, 44 pt rows via `ui.linkTarget`, inline states in a polite live region, never a Modal.
- Source guards fold `\r\n` before parsing (`features/chat/no-realtime.test.ts:18-22`).
- `fabrik-ui` rules from the platform CLAUDE.md: tokens, not raw values; existing components first.

### External dependencies

- `expo-notifications` `~58.1.12` — pinned by `expo@58.1.4` `bundledNativeModules.json:75` (research §External, verified 2026-12-31); brings `expo-application ~58.1.2` transitively.
- `expo-device` — not added (research §Selected Approach decision 3).
- The `/v1/me/devices` API (landed): `POST` upsert keyed by token, `DELETE /v1/me/devices/{id}` (`packages/contracts/openapi.json:304-421`, `docs/DECISIONS.md:293-299`).

## Adjacent Code

- `apps/mobile/lib/api/me.ts:45-62` — `registerDevice` and `removeDevice` read and write the same device rows; reused unchanged.
- `apps/mobile/lib/auth/capability.ts:40-56` — `deviceReport()` builds the registration minus the token; reused unchanged, the token is merged in `store.ts`.
- `apps/mobile/lib/auth/session.ts:333-340` — the existing `store.subscribe` on leaving `signed-in` (admin token); unchanged; the push store adds its own subscription in `store.ts`, not here.
- `apps/mobile/app/_layout.tsx:86-96` — `useForgetOnSignOut` clears the query cache on sign-out; unchanged: push state lives in its own store and is reset by the store's own subscription.
- `apps/mobile/app/+native-intent.ts:13-23` — `redirectSystemPath` handles system-opened links; unchanged: this slice routes taps from `data.kind` in `links.ts` and does not rely on `data.url`.
- `apps/mobile/app.config.test.ts:134-153` — the D6 guard: unchanged and must stay green; the flag defaults off.
- `apps/mobile/features/chat/no-realtime.test.ts` — forbids `expo-notifications` only inside `features/chat/*` and `lib/api/chat.ts`; unchanged, `lib/push` is outside its list.
- `apps/mobile/features/today/TodayScreen.tsx` — the landing target of every fallback; unchanged (no Today prompt in this slice, Open Decision 1).

## Simplest Version Considered

The smallest version that meets the requirements: install `expo-notifications`, request permission from a Settings row, register the token on sign-in, route every tap to Today, no config flag. It fails three requirements: it touches what `app.config.test.ts` guards (an unconditional plugin puts `aps-environment` in every build), it leaves sign-out unregister impossible (no bearer after `signedOut`), and it ignores "the screen each trigger names". This plan adds the flag-gated config (requirement), the `beforeSignOut` hook through a tiny registry with a local-unregister fallback (requirement: unregister on sign-out), the token listener (requirement: token change) and a pure route map with validated ids that falls back to Today (requirement: deep links only to screens that exist). It deliberately leaves out the Today prompt, quiet-hours switches and local scheduling.

## Implementation Checklist

### [ ] Phase 1: Dependency and inspection

<!-- parallelizable: false -->

- [ ] Step 1.1: Install dependencies with `npm ci` at the worktree root, then from `apps/mobile` run `npx expo install expo-notifications`; record the resolved version in the changes log
  - Why: research §External; `apps/mobile/AGENTS.md:116`; task bound "only expo-notifications"
  - Success: `apps/mobile/package.json` lists `"expo-notifications": "~58.1.12"`; `package-lock.json` changed; `npm ls react` shows one `react`; no `expo-device` entry
  - Validation: `npm ls react expo-notifications --workspace apps/mobile`
- [ ] Step 1.2: Read `node_modules/expo-notifications/build/index.d.ts`, `NotificationsHandler.d.ts`, `Tokens.types.d.ts`, `Notifications.types.d.ts`, `plugin/build/withNotificationsIOS.js` and the README; record in the changes log the exact names and shapes used below (`setNotificationHandler` behaviour fields for SDK 58, `getLastNotificationResponseAsync` or `useLastNotificationResponse`, `addNotificationResponseReceivedListener`, `addPushTokenListener`, `setNotificationChannelAsync`, `AndroidImportance`, `setNotificationCategoryAsync`, `getPermissionsAsync` / `requestPermissionsAsync` result with `canAskAgain`, `unregisterForNotificationsAsync`)
  - Why: research §Potential Next Research item 1 (the link flow names were confirmed from typings only)
  - Success: the changes log lists each name with its file; where a name differs from this plan, the installed name is used and the difference is logged
  - Validation: (manual verification)

### [ ] Phase 2: Pure `lib/push` parts

<!-- parallelizable: true -->

- [ ] Step 2.1: Add `apps/mobile/lib/push/links.ts` with `routeForNotification(data: unknown, ctx: {signedIn: boolean; hasPact: boolean}): string` implementing the research §Deep-link map: `plan_not_set`, `plan_locked` → `/plan`; `chat_message`, `reaction` → `/chat`; `session_finished`, `verification_pending` → `/verify/<session_id>` when `session_id` is a UUID; `session_missed`, `rescue_expiring` → `/rescue/<session_id>` when a UUID; `week_closed` → `/recap/<week_start>` when `YYYY-MM-DD`; every other kind, including `snap_now`, and every invalid or missing field → `/`. When `!signedIn` or `!hasPact` every result is `/`. Never throws. A code comment names the follow-up "`snap_now` opens `cotraining://capture/<session_id>` when the `wp4-*` capture screen lands"
  - Why: user requirement "deep links ... only to screens that exist"; research §Selected Approach decision 5 and §Deep-link map
  - Success: `links.test.ts` covers each of the 20 trigger kinds, a bad UUID, a bad date, a non-object `data`, an unknown kind, signed out and no pact; all pass
  - Validation: `npx jest lib/push/links` from `apps/mobile`
- [ ] Step 2.2: Add `apps/mobile/lib/push/channels.ts`: Android channel ids `snap-now` (importance MAX), `reminders` (HIGH) and `nudges` (DEFAULT) with names from `i18n.t('push.channel.*')`; `channelForKind(kind)` mapping (`snap_now` only → `snap-now`; `plan_not_set`, `slot_starting`, `day_ending`, `rescue_expiring`, `verification_pending` → `reminders`; every other kind → `nudges`); iOS categories, one per server action (13, `push_copy.py:42-79`) whose identifier is the action name and whose single button label is `i18n.t('push.action.<action>')`, `opensAppToForeground: true`; `installChannels(deps)` calls the module functions through injected deps and is a no-op on web
  - Why: user requirement "categories and channels the trigger table needs (snap-now, reminders, nudges)"; research §Evidence server side, `design/ARCHITECTURE.md:70, 152`
  - Success: `channels.test.ts` asserts the three channel ids and importances, the 13 category ids, that every trigger kind maps to exactly one channel, and that labels come from the catalogue in da and en
  - Validation: `npx jest lib/push/channels`
- [ ] Step 2.3: Add `apps/mobile/lib/push/permission.ts`: `readPermission(deps)` and `askPermission(deps)` return one of `granted | undetermined | denied | blocked | unsupported` (`denied` when `canAskAgain` is true, `blocked` when false, `unsupported` on web or when the module throws); `openSystemSettings()` wraps `Linking.openSettings()`
  - Why: user requirement "permission-denied and settings states"; research §Selected Approach `permission.ts`
  - Success: `permission.test.ts` covers the five results and that `askPermission` is the only function that calls `requestPermissionsAsync`
  - Validation: `npx jest lib/push/permission`
- [ ] Step 2.4: Add `apps/mobile/lib/push/token.ts`: `readPushToken(deps)` calls `getExpoPushTokenAsync({projectId})` with `projectId` from `Constants.expoConfig.extra.eas.projectId`; returns `{ok: true, token}` or `{ok: false, reason: 'no-project-id' | 'unavailable'}`, never throws
  - Why: user requirement "get the Expo push token"; research §Selected Approach `token.ts`, §External `Tokens.types.d.ts:77-84`
  - Success: `token.test.ts` covers a token, a missing project id (no call made) and a rejected call
  - Validation: `npx jest lib/push/token`

### [ ] Phase 3: Sign-out hook in the session

<!-- parallelizable: true -->

- [ ] Step 3.1: Add `apps/mobile/lib/auth/sign-out-hooks.ts`: `onBeforeSignOut(fn): () => void` (register, returns unregister) and `runBeforeSignOut(timeoutMs = 3000): Promise<void>` that runs every registered hook, swallows each error, and resolves after the timeout at the latest; no import from `lib/push` (no cycle)
  - Why: research §Selected Approach decision 4, Open Decision 4 (unregister needs a valid bearer)
  - Success: `sign-out-hooks.test.ts` covers a hook that resolves, one that rejects, one that never resolves (timeout with fake timers) and unregistering
  - Validation: `npx jest lib/auth/sign-out-hooks`
- [ ] Step 3.2: In `apps/mobile/lib/auth/session.ts` add `beforeSignOut?: () => Promise<void>` to `SessionDeps` (`:39`), `beforeSignOut: () => runBeforeSignOut()` to `defaultDeps` (`:107`), and as the first statement of `signOut` (`:306`, before `generation += 1`) `await deps.beforeSignOut?.().catch(() => undefined);`. No other line changes, so the parallel `wp1-signin-live` merge stays mechanical
  - Why: research §Evidence `session.ts:306-323`, §Alternatives C
  - Success: `session.test.ts` gains two cases: the hook runs before `api.signOut` while `authed` still has the bearer, and a rejecting hook does not stop the sign-out; every existing session test passes unchanged
  - Validation: `npx jest lib/auth/session`

### [ ] Phase 4: Push store and lifecycle

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `apps/mobile/lib/push/store.ts`: `createPushStore(deps)` (Zustand, `defaultDeps` with the real module functions, `useSession`, `registerDevice`/`removeDevice` from `lib/api/me.ts`, `deviceReport()`) holding `permission`, `deviceId` and `lastRegisteredKey` in memory only. Actions: `refresh()` (read permission; then `sync()`), `ask()` (only from a tap: `askPermission`, then `sync()`), `sync()` (when signed in, permission `granted` and a token: `POST` via `authed` unless token plus capability equal `lastRegisteredKey`; keep the returned `id`), `onToken(token)` (token listener: `sync()` with the new token), `unregister()` (when `deviceId` is set: `DELETE` via `authed`; on failure call `unregisterForNotificationsAsync()`; then clear `deviceId` and `lastRegisteredKey`). The store registers `unregister` with `onBeforeSignOut` and subscribes to `useSession` so reaching `signed-in` calls `sync()` and leaving it clears in-memory state
  - Why: user requirement "register and unregister ... on sign-in, token change and sign-out"; research §Selected Approach decisions 2 and 4, `docs/DECISIONS.md:297-299`
  - Success: `store.test.ts` with fakes covers: register on reaching signed-in with permission granted; no register while undetermined or signed out; no second `POST` with the same token and capability; a new token re-registers; sign-out sends `DELETE` with the bearer before logout; a failed `DELETE` calls `unregisterForNotificationsAsync`; `ask()` is the only path to `requestPermissionsAsync`; nothing calls it on creation
  - Validation: `npx jest lib/push/store`
- [ ] Step 4.2: Add `apps/mobile/lib/push/PushLifecycle.tsx`, rendering nothing: on mount sets the foreground handler (banner and list shown, sound on, no badge, using the SDK 58 field names recorded in Step 1.2), calls `installChannels`, `store.refresh()`, adds the push token listener, the response listener and reads the last response once on cold start; a response routes with `router.push(routeForNotification(response.notification.request.content.data, {signedIn, hasPact}))`, handling each response id once; `AppState` change to `active` calls `store.refresh()`; all listeners removed on unmount; does nothing on web
  - Why: user requirements "token change" and "deep links from a tapped notification"; research §Selected Approach `PushLifecycle.tsx`
  - Success: `PushLifecycle.test.tsx` with `jest.mock('expo-notifications')` and `jest.mock('expo-router')` covers: no permission request on mount; a tap on `session_finished` with a valid id pushes `/verify/<id>`; a cold-start response is routed once; `snap_now` pushes `/`; listeners are removed on unmount
  - Validation: `npx jest lib/push/PushLifecycle`
- [ ] Step 4.3: Add `apps/mobile/lib/push/boundary.test.ts`, a source guard (folding `\r\n`) that fails when a `lib/push/*.ts(x)` file other than `permission.ts` calls `requestPermissionsAsync`, when any file calls `scheduleNotificationAsync`, or when any file calls `fetch` (the network goes only through `lib/api/me.ts`)
  - Why: research §Alternatives A and F (no ask at launch, no local scheduling), §Conventions (API through wrappers)
  - Success: the guard passes on the slice; a temporary negative control (add `requestPermissionsAsync` to `store.ts`) makes it fail, then is reverted with `git checkout --` and logged
  - Validation: `npx jest lib/push/boundary`
- [ ] Step 4.4: In `apps/mobile/app/_layout.tsx` add `import { PushLifecycle } from '../lib/push/PushLifecycle';` and `<PushLifecycle />` on the line after `<CameraLivePill />` (`:133`); nothing else in the file changes
  - Why: research §Selected Approach (`_layout.tsx:132-133` pattern); task "minimal and additive"
  - Success: `git diff apps/mobile/app/_layout.tsx` shows exactly two added lines; the layout tests pass
  - Validation: `npx jest app` from `apps/mobile`

### [ ] Phase 5: Copy and Settings row

<!-- parallelizable: false -->

- [ ] Step 5.1: Add a `push` group to `apps/mobile/lib/i18n/da.ts` and `en.ts` (appended, nothing else moved), preceded by the comment "drafted unattended, for David's read (UX-SPEC 11)": `push.section` ("Notifikationer" / "Notifications"), `push.state.granted`, `push.state.undetermined`, `push.state.denied`, `push.state.blocked`, `push.state.unsupported`, `push.turnOn`, `push.openSettings`, `push.channel.snapNow`, `push.channel.reminders`, `push.channel.nudges`, and `push.action.<action>` for the 13 actions copied verbatim from `services/api/cotraining/domain/push_copy.py:82-100` `ACTION_LABELS` (read only)
  - Why: user requirement "copy from the catalogue pattern (new copy marked for David's read)"; research Open Decision 7, §Evidence `catalogues.test.ts`
  - Success: `catalogues.test.ts` passes (both languages, every key used); the 13 action labels equal the server's
  - Validation: `npx jest lib/i18n`
- [ ] Step 5.2: In `apps/mobile/features/settings/SettingsScreen.tsx` add a Notifications section (header `push.section`) with one state line in the existing polite live region and one link row: `push.turnOn` calling `usePushStore.getState().ask()` when the state is `undetermined`, `push.openSettings` calling `openSystemSettings()` when `denied` or `blocked`, no row when `granted` or `unsupported`; 44 pt via `ui.linkTarget`, tokens only, no Modal; update the header comment `:4-7` (the WP7 negative control becomes "this row is the only push control")
  - Why: user requirements "ask ... at the moment the spec or design puts it" (BRIEF.md:322 Settings Notifications row; research Decision 1 option a) and "permission-denied and settings states"
  - Success: the screen shows the row and state for each of the five states
  - Validation: `npx jest features/settings`
- [ ] Step 5.3: In `apps/mobile/features/settings/SettingsScreen.test.tsx` rewrite the WP7 negative control (`:297-320`): push text appears only inside the Notifications section, the `settings` and `accountData` groups still hold no push key; add cases: undetermined shows "Turn on" and a press calls `ask` once; denied and blocked show "Open settings" and a press calls `Linking.openSettings`; granted and unsupported show the state line and no row; rendering never calls `requestPermissionsAsync`
  - Why: research §Evidence `SettingsScreen.test.tsx:98, 299-320`, `docs/DECISIONS.md:476, 994`
  - Success: all Settings tests pass, the new ones included
  - Validation: `npx jest features/settings`

### [ ] Phase 6: Config

<!-- parallelizable: true -->

- [ ] Step 6.1: In `apps/mobile/app.config.ts` read `COTRAINING_PUSH` as exactly `on` (as `appleSignIn`, `:60-64`); when on, add `['expo-notifications', { mode: profile === 'production' ? 'production' : 'development' }]` to `plugins` and `push: true` to `extra`; when off, register a strip mod (pattern `:40-47, 158`) that removes `aps-environment` from the entitlements and `remote-notification` from `UIBackgroundModes`, applied whether or not the installed package auto-applies its plugin; document `COTRAINING_PUSH` in the header comment `:1-17` and change `:23` to say push is declared only with the flag (cotraining-D12). `app.config.test.ts` is not edited
  - Why: user requirement "needed config ... without touching what app.config.test.ts guards"; research §Selected Approach decision 6, Open Decision 5
  - Success: `app.config.test.ts` passes unchanged; `git diff --quiet apps/mobile/app.config.test.ts` exits 0
  - Validation: `npx jest app.config` from `apps/mobile`
- [ ] Step 6.2: Add `apps/mobile/app.config.push.test.ts` with synthetic ids: flag absent or not exactly `on` → no `expo-notifications` plugin, no `extra.push`, the strip mod is registered and drops `aps-environment` and `remote-notification` from a sample plist; flag `on` → the plugin with `mode: 'development'` for `development` and `preview` profiles and `mode: 'production'` for `production`, `extra.push === true`, no strip
  - Why: research Open Decision 5 ("adds a test per outcome")
  - Success: the new tests pass
  - Validation: `npx jest app.config.push`
- [ ] Step 6.3: Run `npx expo config --type introspect` from `apps/mobile` with and without `COTRAINING_PUSH=on` (local, no network call to EAS) and record in the changes log whether `aps-environment` appears in each
  - Why: research Open Decision 5 (whether the package is auto-applied)
  - Success: with the flag off no `aps-environment`; with it on `aps-environment` is `development`
  - Validation: (manual verification) — the output is pasted into the changes log

### [ ] Phase 7: Docs

<!-- parallelizable: true -->

- [ ] Step 7.1: Add `## W14b decisions (slice wp7-push-client, 2026-12-31)` to `docs/DECISIONS.md` before `## David's decisions` (`:1121`), numbered items: cotraining-D12 lifts D6 for push on David's devices with synthetic testers; the ask is a Settings tap only (Today prompt deferred, Open Decision 1); register on signed-in, token change and foreground permission change, skipped when unchanged; two-layer unregister and its residual gap (server-side unregister on logout is a follow-up); no `expo-device`; the three channels and the trigger-to-channel map; 13 categories from `ACTION_LABELS`; the payload contract for the sender (`data: {kind, session_id?, week_start?}`, Android `channelId`, iOS `categoryId`, `interruptionLevel: 'timeSensitive'` for `snap_now`); the deep-link map and the Today fallback; the named follow-up `snap_now` → capture screen (`wp4-*`); the `COTRAINING_PUSH` flag and mode; David's steps (Push Notifications and Time Sensitive capabilities on the App ID, Team 6CKS8R2J26, the APNs key in EAS, FCM credentials for Android) which no agent performs; the drain row lock (W12a item 15) stays the sender's
  - Why: user requirement "Add the slice's DECISIONS section"; research Open Decisions 2, 3, 6
  - Success: the section exists with every item above
  - Validation: `grep -n "W14b decisions (slice wp7-push-client" docs/DECISIONS.md`
- [ ] Step 7.2: Update `apps/mobile/AGENTS.md`: rewrite `:54` so the D6 lock no longer covers push (cotraining-D12; real users still wait for C1 to C4), keep camera, upload and realtime as they are; add a `lib/push` paragraph (the parts, the ask only from Settings, unregister hook, `boundary.test.ts`, `COTRAINING_PUSH`); update the Settings sentence to name the Notifications row
  - Why: user requirement "update apps/mobile/AGENTS.md"; research §Evidence `AGENTS.md:54`
  - Success: `grep -n "COTRAINING_PUSH" apps/mobile/AGENTS.md` finds the paragraph; the camera, upload and realtime restrictions remain
  - Validation: `grep -n "D6\|COTRAINING_PUSH\|lib/push" apps/mobile/AGENTS.md`

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Stage the slice (`git -C C:/dev/af-wt/wp7-push-client add -A -- apps/mobile docs package-lock.json`, no commit) and run project-wide validation
  - Commands: `node scripts/check.mjs` from the worktree root (secret scan, ruff, mypy, pytest, contracts, mobile lint, mobile typecheck, mobile test). On a jest timeout under load or a `tests/db` XX000 on `ct_owner`, wait and rerun, at most 12 times, each retry noted in the changes log
- [ ] Step 8.2: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 8.3: Confirm the bounds: `git -C C:/dev/af-wt/wp7-push-client diff --cached --name-only` lists nothing under `services/`, `scripts/spikes/`, `infra/`, and `app.config.test.ts` is unchanged
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task verification
- Only `expo-notifications` is added at `~58.1.12` — Command: `git diff apps/mobile/package.json` — Traces to: task bounds, research §External
- The D6 config guard is untouched and green — Command: `git diff --quiet apps/mobile/app.config.test.ts && npx jest app.config` — Traces to: task "without touching what app.config.test.ts guards"
- The route map sends every trigger only to an existing screen — Command: `npx jest lib/push/links` — Traces to: task deep-link requirement
- Register and unregister on sign-in, token change and sign-out — Command: `npx jest lib/push/store lib/auth/session lib/auth/sign-out-hooks` — Traces to: task register requirement
- No permission ask outside the Settings tap — Command: `npx jest lib/push/boundary lib/push/PushLifecycle features/settings` — Traces to: task "never at first launch"
- Copy in both catalogues and used — Command: `npx jest lib/i18n` — Traces to: task copy requirement
- No forbidden path edited — Command: `git -C C:/dev/af-wt/wp7-push-client diff --cached --name-only` — Traces to: task bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- A push arrives on David's physical iPhone and Android device with the expected channel and sound, and a tap opens the mapped screen — How to verify: David enables the App ID capabilities and APNs key, builds with `COTRAINING_PUSH=on`, signs in as a synthetic tester, sends a test push once the sender slice lands — Traces to: AC-7.5, research Open Decision 6
- The new copy reads right in Danish and English — How to verify: David reads the `push` group in `da.ts` and `en.ts` — Traces to: task "new copy marked for David's read"
- `npx expo config --type introspect` output with and without the flag — How to verify: the reviewer reads the changes log paste from Step 6.3 — Traces to: research Open Decision 5

## Testing

Characterisation first: before any edit, run `npx jest lib/auth/session features/settings app.config` from `apps/mobile` and record the pass counts; these suites cover the behaviour this slice must preserve (sign-out order, Settings rendering, the D6 config guard). Then each new module gets a sibling test written with the module (Phases 2 to 6), using fakes injected through deps and `jest.mock('expo-notifications')` at the module boundary, synthetic ids only. Negative controls: the boundary guard (Step 4.3) is made to fail once by a temporary edit, then restored with `git checkout --`; the rewritten Settings negative control is checked by temporarily adding a push string outside the Notifications section, then restored. The full suite is `node scripts/check.mjs`.

Why it was not caught: N/A - new work, no defect.

## Falsifiable Verification

- The app never asks for notification permission on launch or sign-in. Fails when: `PushLifecycle.test.tsx` or `store.test.ts` records a `requestPermissionsAsync` call on mount or on reaching signed-in, or `boundary.test.ts` finds the call outside `permission.ts`
- Signing out removes the device row with a valid bearer. Fails when: `store.test.ts` sees `api.signOut` called before `removeDevice`, or `removeDevice` called with no bearer
- A tapped notification opens only an existing screen. Fails when: `links.test.ts` produces a route outside `/`, `/plan`, `/chat`, `/verify/<uuid>`, `/rescue/<uuid>`, `/recap/<date>`, or a non-`/` route while signed out or without a pact
- `snap_now` lands on Today. Fails when: `routeForNotification({kind: 'snap_now', session_id: <uuid>}, …)` returns anything but `/`
- The default config declares no push capability. Fails when: `app.config.test.ts` fails, or `app.config.push.test.ts` finds the `expo-notifications` plugin or `aps-environment` with the flag off
- A repeated sign-in with the same token sends one registration. Fails when: `store.test.ts` counts two `POST /v1/me/devices` for an unchanged token and capability
- The slice adds no forbidden edit or dependency. Fails when: `git diff --cached --name-only` lists a path under `services/`, `scripts/spikes/` or `infra/`, or `package.json` gains `expo-device` or any other package

## Bug Class and Guard

N/A - new work, not a bug fix; no class fix count applies.

## Risks

- `wp1-signin-live` edits `lib/auth/session.ts` in parallel — Mitigation: the session edit is three lines in fixed places (Step 3.2) and the hook lives in a new file; if the union review finds a conflict, drop the `session.ts` lines and keep the local unregister (research Open Decision 4)
- Parallel slices append to `da.ts`, `en.ts` and `docs/DECISIONS.md` — Mitigation: additive groups and a new section only; nothing reordered
- SDK 58 API names differ from the research's — Mitigation: Step 1.2 records the installed names before code is written
- The server payload carries no `data` yet, so id-bearing links fall back to Today — Mitigation: the fallback is the one code path; the contract is published in DECISIONS for `wp7-expo-push-sender`
- A signed-out device whose `DELETE` failed keeps the server row until the drain marks the token invalid — Mitigation: local `unregisterForNotificationsAsync()`; server-side unregister on logout named as a follow-up
- `npx expo install` adds a second `react` or changes unrelated lockfile entries — Mitigation: `npm ls react` in Step 1.1; revert and use `npm install expo-notifications@~58.1.12 --workspace apps/mobile` if it does, logged
- Jest timeouts under load from the parallel wave — Mitigation: rerun up to 12 times per the task, each logged

## Open Decisions (resolve before implementing)

- Where the permission is asked — Recommended: Settings tap only in this slice (option a), resolved unattended. The research recommended adding a one-key prompt on Today (option b); this plan defers it because it edits `features/today/TodayScreen.tsx`, which parallel slices touch, and the task asks for minimal shared-file edits. Impact if deferred: a user must find the Settings row; on David's devices with synthetic testers that is acceptable. David may ask for (b) at this gate; it then becomes a follow-up slice
- The payload contract for the sender slice — Recommended: `data: {kind, session_id?, week_start?}`, Android `channelId` from `channelForKind`, iOS `categoryId` = the action name, `interruptionLevel: 'timeSensitive'` for `snap_now`, recorded in DECISIONS; the union review checks `wp7-expo-push-sender` emits it. Impact if deferred: every tap lands on Today
- Snap-now before the capture screen exists — Recommended: route to Today, named follow-up "`snap_now` opens `cotraining://capture/<session_id>` when `wp4-*` lands the capture screen". Impact if deferred: none beyond the follow-up
- The `session.ts` hook — Recommended: the optional `beforeSignOut` dep through `sign-out-hooks.ts`. Impact if deferred: unregister is local only
- Apple and Google capabilities, APNs key, FCM credentials — Recommended: listed as David's steps in DECISIONS; no agent performs them. Impact if deferred: AC-7.5's device test cannot run

## Out of Scope

- The server Expo sender and the payload fields it sends — Reason: slice `wp7-expo-push-sender`; `services/` is out of bounds
- The capture screen and the `snap_now` capture link — Reason: `wp4-*` slices; named follow-up
- A Today or Start-sheet permission prompt — Reason: Open Decision 1; Start sheet belongs to `wp4-*`
- Quiet-hours and per-category switches in Settings — Reason: no preferences API exists (research §Potential Next Research)
- Local notification scheduling — Reason: the outbox is the one sender (AC-7.1, research §Alternatives F)
- `expo-device` — Reason: not needed (research §Selected Approach decision 3)
- Server-side unregister on logout and the drain row lock — Reason: `services/` changes, follow-ups named in DECISIONS
- Any eas, az, gh call, App ID capability, APNs key or remote — Reason: task bounds; David's actions
- Real users — Reason: cotraining-D12; C1 to C4 still open
