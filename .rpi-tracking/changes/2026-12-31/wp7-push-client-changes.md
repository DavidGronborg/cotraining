<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp7-push-client | agent: implement:wp7-push-client -->
# Changes: wp7-push-client (mobile push client, `apps/mobile/lib/push`)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp7-push-client-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT `autonomy` pause is the workflow's gate, not pause-per-phase)

Written unattended by af-implementer in wf-wave, in the worktree `C:/dev/af-wt/wp7-push-client` (branch `run/wp7-push-client`, base 232603f). No Agent tool: every step ran in this context. Install per the worktree's CLAUDE.md (`npm ci`) and `apps/mobile/AGENTS.md` (`npx expo install`). No `services/`, `scripts/spikes/` or `infra/` edit, no eas, az or gh call, no remote; only synthetic ids and tokens (`opaque()`). The slice is staged, not committed.

## Summary

Rework round 2 fixed the review's two majors and nine minors (see `## Rework 2`): the sign-out unregister without a known row id, tests for both race guards, a sign-out-hook guard against a late registration, the joined second sign-out, the boundary guard on the ask's callers, and the test and comment fixes; `node scripts/check.mjs` exit 0 with the slice staged.

The Expo app gains its push client. `lib/push/` holds a pure trigger table mirrored from the server (`triggers.ts`, pinned to `push_copy.py` by a test that reads it), a pure deep-link router (`links.ts`), the three Android channels and thirteen iOS categories (`channels.ts`), the permission read and the app's one ask (`permission.ts`), the Expo push token (`token.ts`), an in-memory Zustand state machine that registers the device with `/v1/me/devices` on sign-in, permission change and token change, skips an unchanged repeat and unregisters in two layers (`store.ts`), and a render-nothing lifecycle component mounted in the root layout (`PushLifecycle.tsx`), plus a source guard (`boundary.test.ts`). The session gains one optional `beforeSignOut` dep, backed by `lib/auth/sign-out-hooks.ts`, so the DELETE leaves with a valid bearer. Settings (screen 22) gains a Notifications section, the only place the permission is asked. The config adds `COTRAINING_PUSH` (exactly `on`) and, without it, marks the auto-applied `expo-notifications` plugin as already run, so no push entitlement reaches a default build and `app.config.test.ts` is unchanged. Copy in both catalogues is marked for David's read; DECISIONS gains the W14b section and `apps/mobile/AGENTS.md` is updated. One dependency: `expo-notifications ~58.1.12`.

## Changes

### Added

- `apps/mobile/lib/push/triggers.ts` — the 20 triggers, 13 actions, each trigger's action, `channelForKind`, `categoryForKind` (pure)
- `apps/mobile/lib/push/triggers.test.ts` — pins the lists and the trigger-to-action map against `services/api/cotraining/domain/push_copy.py` (read only); channel per trigger
- `apps/mobile/lib/push/links.ts` — `routeForNotification(data, {signedIn, hasPact})`: validated ids, Today fallback, never throws; names the `snap_now` capture follow-up
- `apps/mobile/lib/push/links.test.ts` — all 20 triggers, bad UUID and date, path injection, non-object data, unknown and inherited kinds, signed out, no pact, a throwing getter
- `apps/mobile/lib/push/channels.ts` — `snap-now` (MAX), `reminders` (HIGH), `nudges` (DEFAULT); 13 categories with one foreground button; `installChannels(deps)`, a no-op on web, never throws
- `apps/mobile/lib/push/channels.test.ts` — channel ids and importances, the 13 categories, labels from the catalogue and equal to the server's `ACTION_LABELS` in da and en
- `apps/mobile/lib/push/permission.ts` — `readPermission`, `askPermission` (the only `requestPermissionsAsync` call), `classify`, `openSystemSettings`; `unsupported` on web, without `extra.push`, or when the module throws
- `apps/mobile/lib/push/permission.test.ts` — the five states, read never asks, no ask where push cannot work, settings link never throws
- `apps/mobile/lib/push/token.ts` — `readPushToken` from `extra.eas.projectId`; `no-project-id` (no call) or `unavailable`; never throws
- `apps/mobile/lib/push/token.test.ts` — a token, no project id, a rejected call, malformed answers (empty, non-string, over 200 characters)
- `apps/mobile/lib/push/store.ts` — `createPushStore(deps)` / `usePushStore`: `refresh`, `ask`, `sync` (single flight, skips an unchanged token and capability), `onTokenChange`, `unregister` (DELETE via `authed`, local `unregisterForNotificationsAsync` on failure); subscribes to the session and registers its sign-out hook
- `apps/mobile/lib/push/store.test.ts` — register on signed-in, not while not granted or signed out, one POST per unchanged token, concurrent syncs, a new token, a later grant, retry after failure, no token or web; ask only through `ask`; DELETE with the bearer before logout, local unregister on a failed DELETE and on a session that ends without sign-out, nothing sent with nothing registered, the next sign-in registers again
- `apps/mobile/lib/push/PushLifecycle.tsx` — foreground handler (banner, list, sound, no badge), channels, permission read, token, response and AppState listeners, cold-start response read once; routes a tap once when ready; cleans up on unmount; every native call guarded
- `apps/mobile/lib/push/PushLifecycle.test.tsx` — no ask on mount, verify tap, snap_now to Today via `navigate`, cold start waits for ready and routes once, signed-out tap dropped, token and foreground sync, cleanup, a module that throws
- `apps/mobile/lib/push/boundary.test.ts` — source guard: `requestPermissionsAsync` only in `permission.ts` (in `lib/push`, and app-wide among files importing `expo-notifications`), no `scheduleNotificationAsync` app-wide, no `fetch(` in `lib/push`
- `apps/mobile/lib/auth/sign-out-hooks.ts` — `onBeforeSignOut`, `runBeforeSignOut(timeoutMs = 3000)`: errors swallowed, bounded by the timeout; imports nothing of the app
- `apps/mobile/lib/auth/sign-out-hooks.test.ts` — resolve, reject, never-settling hook with fake timers, removal
- `apps/mobile/app.config.push.test.ts` — flag off (7 values): no plugin, no `extra.push`, no `aps-environment`, the history mark; the installed plugin is a no-op under the mark and writes the entitlement without it (control); flag on: plugin with `mode` per profile, `extra.push`, the plugin registers its mod; no camera permission with it

### Modified

- `apps/mobile/package.json` — `"expo-notifications": "~58.1.12"` (via `npx expo install`)
- `package-lock.json` — `expo-notifications 58.1.12` and its `abort-controller`, `badgin`, `event-target-shim`; `expo-application 58.1.2` hoisted from under `expo-auth-session` (same version)
- `apps/mobile/lib/auth/session.ts` — import of `runBeforeSignOut`; optional `beforeSignOut` in `SessionDeps`; `beforeSignOut: () => runBeforeSignOut()` in `defaultDeps`; first statement of `signOut` runs it when present (6 added lines, none changed)
- `apps/mobile/lib/auth/session.test.ts` — two cases: the hook runs first with the bearer still valid (order hook, bearer, logout, clear); a rejecting hook does not stop the sign-out
- `apps/mobile/app/_layout.tsx` — import of `PushLifecycle`; a `PushMount` function (session, pact, navigator readiness); `<PushMount />` after `<CameraLivePill />` (12 added lines, none changed)
- `apps/mobile/features/settings/SettingsScreen.tsx` — `NotificationsSection` (header, state line in a polite live region once read, Turn on while undetermined, Open settings when denied or blocked, 44 pt via `ui.linkTarget`, no Modal); header comment
- `apps/mobile/features/settings/SettingsScreen.test.tsx` — the WP7 negative control narrowed to "push copy only inside the Notifications section" with a liveness check; new cases for each state, the ask, the settings link, the unread state, no ask on render, English; `expo-notifications` mocked
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — a `push` group appended (section, five states, turnOn, openSettings, three channel names, 13 action labels), marked "drafted unattended, for David's read (UX-SPEC 11)"
- `apps/mobile/app.config.ts` — `COTRAINING_PUSH` read as exactly `on`; plugin with `mode` and `extra.push` when on; `withoutPush` (a `History.addHistoryItem` mark) when off; header comment
- `apps/mobile/AGENTS.md` — overview sentence, `_layout` row, Settings row, `lib/auth` row, a `lib/push` row, the D6 boundary split (push lifted by cotraining-D12, camera, upload and realtime unchanged), `COTRAINING_PUSH` in the configuration table
- `docs/DECISIONS.md` — `## W14b decisions (slice wp7-push-client, 2026-12-31)`, 13 items, before `## David's decisions`; item 14 added in rework round 2
- `apps/mobile/lib/api/me.ts` — rework round 2 (F-m8): the `registerDevice` comment now says lib/push/store.ts calls it (comment only)

### Removed

- none

## Validation

### Characterisation (before any edit)

- `npx jest lib/auth/session features/settings app.config` (apps/mobile) — pass (4 suites, 179 tests)

### Phase 1: Dependency and inspection

- `npm ci` (root) — pass
- `npx expo install expo-notifications` (apps/mobile) — pass; resolved `~58.1.12` (58.1.12); no `expo-device`
- `npm ls react --all` — one `react@19.3.0`, every other entry deduped
- Step 1.2, the names in `node_modules/expo-notifications/build/` used by the code, each as the plan expected:
  - `index.d.ts` — `getExpoPushTokenAsync`, `unregisterForNotificationsAsync`, `setNotificationChannelAsync`, `setNotificationCategoryAsync`, `useLastNotificationResponse` (not used: the imperative `getLastNotificationResponseAsync` is)
  - `NotificationsHandler.d.ts` — `setNotificationHandler(handler | null)`, `handleNotification: (n) => Promise<NotificationBehavior>`
  - `Notifications.types.d.ts:684-696` — SDK 58 `NotificationBehavior`: `shouldShowBanner`, `shouldShowList`, `shouldPlaySound`, `shouldSetBadge` (`shouldShowAlert` deprecated); `NotificationResponse {notification, actionIdentifier, userText?}`; `NotificationAction {identifier, buttonTitle, options.opensAppToForeground}`
  - `NotificationsEmitter.d.ts` — `addNotificationResponseReceivedListener`, `getLastNotificationResponseAsync`
  - `TokenEmitter.d.ts` — `addPushTokenListener(listener: (token: DevicePushToken) => void)`: it gives the native device token, not the Expo token, so the store's `onTokenChange()` takes no argument and reads the Expo token again (difference from the plan's `onToken(token)`; logged below)
  - `NotificationChannelManager.types.d.ts:24-36` — `AndroidImportance` `DEFAULT = 5`, `HIGH = 6`, `MAX = 7`
  - `NotificationPermissions.d.ts` — `getPermissionsAsync`, `requestPermissionsAsync` returning `NotificationPermissionsStatus` (`status`, `granted`, `canAskAgain`)
  - `plugin/build/withNotificationsIOS.js:45-79` — `mode` default `development`; writes `aps-environment` only when absent; `remote-notification` background mode only with `enableBackgroundRemoteNotifications`
  - `@expo/prebuild-config/build/plugins/withDefaultPlugins.js:149-170` — `expo-notifications` is in `versionedExpoSDKPackages`, applied by prebuild whenever installed; the package's plugin is `createRunOncePlugin(withNotifications, 'expo-notifications', …)`
  - Under jest-expo the module's functions return `undefined` (a probe test, deleted): the lifecycle therefore guards every native call and subscription

### Phase 2: Pure `lib/push` parts

- `npx jest lib/push/links lib/push/channels lib/push/permission lib/push/token lib/push/triggers` — pass (after the catalogue step for the channel labels; one test-helper fix in `token.test.ts`, a default parameter that swallowed `undefined`)

### Phase 3: Sign-out hook

- `npx jest lib/auth/session lib/auth/sign-out-hooks` — pass; every existing session test unchanged and green

### Phase 4: Store and lifecycle

- `npx jest lib/push/store lib/push/PushLifecycle lib/push/boundary` — pass
- Negative control for `boundary.test.ts`: appended `export const probe = () => requestPermissionsAsync;` to `lib/push/store.ts` — 2 of 5 failed ("asks for the permission only in permission.ts", "no other file that imports expo-notifications asks, app-wide"); restored from a byte copy taken before the edit (`store.ts` is untracked, so `git checkout --` could not restore it), `grep -c probe` = 0, rerun 5 of 5 pass
- `npm test -w @cotraining/mobile` after Step 4.4 — pass (layout and route suites included)

### Phase 5: Copy and Settings

- `npx jest features/settings lib/i18n` — pass (4 suites, 37 tests); `catalogues.test.ts` failed once mid-slice on the unused `push.section`, `push.state.*`, `push.turnOn`, `push.openSettings` keys before the Settings section existed, as expected, and passes now
- The rewritten negative control asserts liveness: the whole tree does hold push copy, so the "outside the section" filter is not vacuous

### Phase 6: Config

- `npx jest app.config` — pass (2 suites, 142 tests); `git diff --quiet apps/mobile/app.config.test.ts` exits 0
- Step 6.3, `npx expo config --type introspect --json` from apps/mobile (`EXPO_OFFLINE=1`, no network to EAS):
  - `COTRAINING_PUSH=off`: `aps-environment: undefined`, `UIBackgroundModes: undefined`, `extra.push: undefined`; plugins `expo-router, ["expo-secure-store",{"faceIDPermission":false}], expo-web-browser`
  - `COTRAINING_PUSH=on`: `aps-environment: "development"`, `UIBackgroundModes: undefined`, `extra.push: true`; plugins as above plus `["expo-notifications",{"mode":"development"}]`
  - `COTRAINING_PUSH=on COTRAINING_BUILD_PROFILE=production` (synthetic ids, `https://api.synthetic.test`): `aps-environment: "production"`

### Phase 7: Docs

- `grep -n "W14b decisions (slice wp7-push-client" docs/DECISIONS.md` — line 1121
- `grep -n "D6\|COTRAINING_PUSH\|lib/push" apps/mobile/AGENTS.md` — the `lib/push` row (33), the D6 line for camera, upload and realtime (55), the push boundary (56), the configuration row (88)

### Phase 8: Project-wide validation

- `npm run typecheck -w @cotraining/mobile` — pass
- `npm run lint -w @cotraining/mobile` — pass after one fix (`react-hooks/set-state-in-effect` in `PushLifecycle.tsx`: the pending tap moved from state to a ref with an arrival counter)
- `npm test -w @cotraining/mobile` — pass (116 suites, 1808 tests)
- `git -C C:/dev/af-wt/wp7-push-client add -A -- apps/mobile docs package-lock.json` — staged, 30 files; `git diff --cached --name-only` lists nothing under `services/`, `scripts/spikes/` or `infra/`
- `node scripts/check.mjs` (slice staged), attempt 1 — fail: only `pytest`, 1 failed, 2551 passed in 22:38, `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner` (`assert set() == {'ct_api', 'ct_jobs', 'ct_readonly', 'ct_erasure', 'ct_owner'}`: the ct_* roles a parallel checkout still used were gone after the downgrade). Every other step passed: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy; the mobile steps did not run after the pytest failure. This slice changes no file under `services/`, so the Python tree is byte-identical to 232603f; the failure is the shared compose Postgres under the parallel wave (the task's named tests/db class)
- `uv run --directory services/api pytest -q tests/db/test_migration_admin.py` alone, 4 runs: fail, fail, pass, fail (`test_upgrade_as_the_admin_fails_without_the_fix[0009-without-schema-create]` in the fourth): flaky on the shared server, not a code failure
- `node scripts/check.mjs` attempt 2 — **pass** (exit 0, all 18 steps); see `### Retries of check.mjs`

### Retries of check.mjs

The task allows up to 12 reruns for a jest timeout under load or a tests/db failure on the ct_* roles; each is noted here.

| Attempt | Finished | Result |
|---|---|---|
| 1 | about 14:55 | exit 1: pytest only, `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner` (shared-server ct_* roles; see Phase 8) |
| 2 | 15:55 | **exit 0**: `check: all 18 steps ok (--fast)`: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (2552 passed in 23:22), scan, contracts, mobile lint, mobile typecheck, mobile test (1808 passed), web lint, web typecheck, web test, web build |

One rerun was needed (attempt 2), after a 60 s wait; no code changed between attempts 1 and 2.

### Rework 2

- `npx jest lib/push/store lib/push/token lib/auth/sign-out-hooks` (apps/mobile) — pass, 3 suites, 42 tests
- `npx jest lib/push lib/auth/session lib/auth/sign-out-hooks app.config.push features/settings` (apps/mobile) — pass, 13 suites, 200 tests (190 in round 1, 10 added)
- `npm run typecheck` and `npm run lint` (apps/mobile) — pass
- Negative controls (F-m7 and the new guards). Each: the file copied to the scratchpad, one patch applied (the script stops on a patch that matches nothing), the suite run, the copy restored and `cmp` clean:

| Control | Patch | Suite | Result |
|---|---|---|---|
| NC1 F-M1 | drop the no-row `forgetLocally` in `unregister` | lib/push/store | 3 failed |
| NC2 sign-out ordering, push side | drop `if (running !== null) await running;` | lib/push/store | 1 failed |
| NC3 F-m3 | drop both `ending ||` checks in `syncOnce` | lib/push/store | 1 failed (dropping only the second check: 0 failed, the first check catches the tested path; the second guards a sign-out during the token read) |
| NC4 F-m2 | drop `forgetLocally` in the post-POST signed-out branch | lib/push/store | 1 failed |
| NC5 F-m4 | drop the join of a run in flight | lib/auth/sign-out-hooks | 1 failed |
| NC6 sign-out ordering, session side | drop the `beforeSignOut` call in `signOut` | lib/auth/session | 1 failed |
| NC7 links fallback, signed out | drop `if (!ctx.signedIn \|\| !ctx.hasPact) return TODAY;` | lib/push/links | 1 failed |
| NC8 links fallback, default | `default:` returns `/plan` | lib/push/links | 10 failed |
| NC9 links fallback, throw | the `catch` returns `/plan` | lib/push/links | 1 failed |
| NC10 F-m1 | append a `usePushStore.getState().ask()` caller to PushLifecycle.tsx | lib/push/boundary | 1 failed |

- `git add` of the nine files changed in this round — staged; nothing under `services/`, `scripts/spikes/` or `infra/`, `app.config.test.ts` untouched
- `node scripts/check.mjs` (slice staged), rework attempt 1 — **pass**, exit 0, `check: all 18 steps ok (--fast)`: pytest 2552 passed in 15:36, mobile test 116 suites, 1818 tests. No retry needed. (An interim look at the log at about 28% of pytest showed two `F` marks; the finished log has none and its summary is 2552 passed, 0 failed.)

### Manual verification (pending human)

- A push arrives on David's physical iPhone and Android device with the expected channel and sound, and a tap opens the mapped screen — How to verify: David enables Push Notifications and Time Sensitive Notifications on the App ID (Team 6CKS8R2J26), adds the APNs key in EAS and FCM credentials for Android, builds with `COTRAINING_PUSH=on`, signs in as a synthetic tester and sends a test push once `wp7-expo-push-sender` lands — Status: **pending human verification**
- The new copy reads right in Danish and English — How to verify: David reads the `push` group at the end of `apps/mobile/lib/i18n/da.ts` and `en.ts` — Status: **pending human verification**
- The introspect output with and without the flag — How to verify: the reviewer reads Phase 6 above — Status: **pending human verification**

## Rework 2

Work list: the review log `.rpi-tracking/reviews/2026-12-31/wp7-push-client-review.md` (round 1 review, Needs Rework: 2 major, 9 minor findings). Every finding below was addressed; its notes (RT5-RT9, RT22-RT28) are not findings and were left as they are. No path dirty at the start that this stage did not write was restored, reverted or deleted.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT16) | `apps/mobile/lib/push/store.ts`, `apps/mobile/lib/push/store.test.ts` | `unregister` with no row id known runs the local layer (`unregisterForNotificationsAsync`) unless the permission is `undetermined` or `unsupported`. Tests: granted, a failed sync, then sign-out calls `unregisterLocal` before the logout; the same with `denied` and `blocked`. The existing "nothing registered sends nothing" case (undetermined) still holds |
| F-M2 (RT11) | `apps/mobile/lib/push/store.test.ts` | Two tests with a held POST: a sign-out while it is pending waits for it and DELETEs the row it created (order register, remove, logout); a session that leaves signed-in while it is pending keeps nothing and unregisters on the device |
| F-m1 (RT4, RT10) | `apps/mobile/lib/push/boundary.test.ts` | Two app-wide guards: `askPermission` is named only in permission.ts and store.ts; the push store's `.ask` is reached only from `features/settings/SettingsScreen.tsx`. Header states what the file proves and which tests prove the rest |
| F-m2 (RT2) | `apps/mobile/lib/push/store.ts` | A POST that completes after the session left signed-in calls `forgetLocally` and keeps nothing; comment corrected (no server behaviour assumed) |
| F-m3 (RT17) | `apps/mobile/lib/push/store.ts`, `apps/mobile/lib/push/store.test.ts` | An `ending` flag set by the sign-out hook, cleared by the next session status change; `syncOnce` starts no POST while it is set (checked before and after the token read). Test: the hook during a held permission read, then no registration; the next sign-in registers |
| F-m4 (RT3) | `apps/mobile/lib/auth/sign-out-hooks.ts`, `apps/mobile/lib/auth/sign-out-hooks.test.ts` | `runBeforeSignOut` joins a run in flight, so a second tap runs no hook twice and sends no second DELETE; `lib/auth/session.ts` untouched (shared with wp1-signin-live). Test: two calls, one hook run; a later call runs again |
| F-m5 (RT12) | `apps/mobile/lib/push/store.test.ts` | `register.mockClear()` after the first refresh; the test now asserts one call, matching its name |
| F-m6 (RT13) | `apps/mobile/lib/push/token.test.ts` | A token of exactly 200 characters is taken |
| F-m7 (RT14) | none (evidence below) | Negative controls run and shown failing, each file restored from a scratchpad copy and checked with `cmp` (table in Validation, Rework 2) |
| F-m8 (RT15) | `apps/mobile/lib/api/me.ts` | Comment fixed; no code change |
| F-m9 (RT18) | `docs/DECISIONS.md` (W14b item 14) | Recorded the cost rather than caching: one `getExpoPushTokenAsync` per foreground return with the permission granted; caching would hold the token in memory, which the module's rule forbids |

Docs: `docs/DECISIONS.md` W14b item 14 and one sentence in `apps/mobile/AGENTS.md`'s boundary bullet (the sign-out guarantee and the new guard).

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `expo-notifications ~58.1.12`; one `react`; `package.json`, `package-lock.json` |
| Step 1.2 | `[x]` | names recorded under Phase 1; `addPushTokenListener` gives the device token (deviation 2) |
| Step 2.1 | `[x]` | `lib/push/links.ts`, `links.test.ts`; `nudge` and `call_out` open `/chat` (deviation 1) |
| Step 2.2 | `[x]` | `lib/push/channels.ts`, `channels.test.ts`; trigger table in the added `triggers.ts` (deviation 3) |
| Step 2.3 | `[x]` | `lib/push/permission.ts`, `permission.test.ts`; `extra.push` gate (deviation 4) |
| Step 2.4 | `[x]` | `lib/push/token.ts`, `token.test.ts` |
| Step 3.1 | `[x]` | `lib/auth/sign-out-hooks.ts`, `sign-out-hooks.test.ts` |
| Step 3.2 | `[x]` | `lib/auth/session.ts` (6 added lines), `session.test.ts` (2 cases) |
| Step 4.1 | `[x]` | `lib/push/store.ts`, `store.test.ts`; local unregister also when a session ends without sign-out (deviation 5) |
| Step 4.2 | `[x]` | `lib/push/PushLifecycle.tsx`, `PushLifecycle.test.tsx`; props from the layout, `navigate` for Today (deviations 6, 7) |
| Step 4.3 | `[x]` | `lib/push/boundary.test.ts`; negative control run and restored (Phase 4) |
| Step 4.4 | `[x]` | `app/_layout.tsx`: 12 added lines, not 2 (deviation 6) |
| Step 5.1 | `[x]` | `lib/i18n/da.ts`, `en.ts`: `push` group appended |
| Step 5.2 | `[x]` | `features/settings/SettingsScreen.tsx`: `NotificationsSection`; no state line before the first read (deviation 8) |
| Step 5.3 | `[x]` | `features/settings/SettingsScreen.test.tsx` |
| Step 6.1 | `[x]` | `app.config.ts`; the off case is a history mark, not a strip mod (deviation 9) |
| Step 6.2 | `[x]` | `app.config.push.test.ts` |
| Step 6.3 | `[x]` | introspect output under Phase 6 |
| Step 7.1 | `[x]` | `docs/DECISIONS.md` W14b section |
| Step 7.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 8.1 | `[x]` | staged; `node scripts/check.mjs` exit 0 on attempt 2 after one tests/db rerun (Retries) |
| Step 8.2 | `[x]` | the one lint fix (Phase 8) |
| Step 8.3 | `[x]` | no forbidden path staged; `app.config.test.ts` unchanged |
| Step 8.4 | `[x]` | nothing beyond minor in the slice's own code; the pytest flake is recorded, not worked around |
| Step 2.5 (added) | `[x]` | `lib/push/triggers.ts`, `triggers.test.ts` (deviation 3) |

## Additional or Deviating Changes

1. **`nudge` and `call_out` open `/chat`, not Today.**
   - Reason: the server's catalogue gives both triggers the action `open_chat` (`push_copy.py:361-377`), and the task asks for "the screen each trigger names". The research table read them as `view` or none. `links.ts` routes by the trigger's action, so the iOS button label and the tap agree. One map row each.
   - Trace: Step 2.1
2. **`onTokenChange()` takes no token.**
   - Reason: `addPushTokenListener` delivers the native device token, not the Expo push token the API stores; the store reads the Expo token again and the unchanged-key check skips an unchanged one.
   - Trace: Step 1.2, Step 4.1
3. **An added pure file, `lib/push/triggers.ts`, with `triggers.test.ts`.**
   - Reason: `links.ts` (pure) and `channels.ts` (native) both need the trigger table; putting it in `channels.ts` would pull `expo-notifications` into the pure router. The test reads `push_copy.py` as text (never edits it), so the client lists fail on server drift.
   - Trace: Steps 2.1 and 2.2
4. **The permission is `unsupported` in a build without `extra.push`.**
   - Reason: a build without `COTRAINING_PUSH=on` has no `aps-environment` and cannot receive a push; asking there would spend the user's one iOS answer on nothing. The plan set `extra.push` but nothing read it.
   - Trace: Steps 2.3 and 6.1
5. **A session that leaves signed-in without a sign-out (a refused refresh) runs the local unregister when a row is still known.**
   - Reason: no bearer is left for the DELETE, and without it the next person on the device would get the last one's pushes (research decision 4, layer two). Also `unregister` waits for a registration in flight, so the row it removes is the latest.
   - Trace: Step 4.1
6. **`PushLifecycle` takes `{signedIn, hasPact, ready}` as props from a `PushMount` function in `app/_layout.tsx`.**
   - Reason: `RootLayout` renders the `QueryClientProvider`, so the pact query cannot run there, and `lib/` imports nothing from `features/` anywhere in the app. `PushMount` sits after `<CameraLivePill />` inside the provider; the change is additive (12 lines, none changed), not the plan's 2. `ready` holds a cold-start tap until the navigator, the session and the pacts list are read, so a `/verify/<id>` link is not lost to Today while the pact loads.
   - Trace: Steps 4.2 and 4.4
7. **Today is opened with `router.navigate('/')`; every other route with `push`.**
   - Reason: pushing `/` stacks a second Today on each tap.
   - Trace: Step 4.2
8. **Settings shows the section header alone until the first permission read (`permission` null).**
   - Reason: showing `unsupported` before the read would be a guess.
   - Trace: Step 5.2
9. **Without the flag, the config records `expo-notifications` as an already-run plugin (`History.addHistoryItem`) instead of registering an entitlements strip mod.**
   - Reason: `app.config.test.ts`'s Apple block asserts `mods.ios.entitlements` is undefined when `COTRAINING_APPLE_SIGNIN=on`; a push strip mod there would fail it with push off, and the task forbids editing that file. The installed plugin is run-once by name, so the mark makes prebuild's auto-applied copy a no-op, which `app.config.push.test.ts` proves against the real plugin (with and without the mark) and the introspect run confirms (Phase 6). `UIBackgroundModes` needs no strip: the plugin adds `remote-notification` only with `enableBackgroundRemoteNotifications`.
   - Trace: Step 6.1
10. **Root `CLAUDE.md` is not edited.** Its "D6 bounds" line still lists push among the locked WP4 I/O; cotraining-D12 lifts that for push. Left for David or the union review, because parallel slices of W14b edit the same top-level rules and the task named `apps/mobile/AGENTS.md` as this slice's doc.
    - Trace: out-of-band (Step 7.2)

## Blockers

None.

## Release Summary

Rework round 2 (review F-M1, F-M2, F-m1 to F-m9): sign-out now always leaves the device unable to receive the signed-out user's pushes, including after a launch whose registration did not complete; no registration starts between the sign-out hook and the next sign-in; a second sign-out tap runs the hooks once. 31 files staged after the round (`apps/mobile/lib/api/me.ts`, comment only, added to the set).

30 files staged in `C:/dev/af-wt/wp7-push-client` (19 added, 11 modified; 1974 insertions, 27 deletions), nothing committed. New native dependency `expo-notifications 58.1.12` (and the transitive `expo-application`, already present): the next EAS build needs a fresh native build, not an OTA update. A default build declares no push capability; a build with `COTRAINING_PUSH=on` needs, first, David's steps in `docs/DECISIONS.md` W14b item 12 (App ID capabilities, APNs key, FCM). Until `wp7-expo-push-sender` sends `data.kind` and the ids, every tap opens Today. Named follow-ups: `snap_now` to the capture screen (`wp4-*`), the Today permission prompt (research Open Decision 1, option b), a server-side unregister on logout, quiet hours and per-kind switches, the root `CLAUDE.md` D6 line.
