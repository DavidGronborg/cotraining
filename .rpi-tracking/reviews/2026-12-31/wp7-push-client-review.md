<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp7-push-client | agent: review:wp7-push-client -->
# Review: wp7-push-client (mobile push client, apps/mobile lib/push)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp7-push-client-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp7-push-client-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp7-push-client-research.md`
**Reviewed at commit:** 232603f3368fca68afb053b27c68a49cb9ff1ea5 with the slice staged, not committed (round 2, after rework round 2)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 8

Written unattended by af-reviewer (lead of the review team) in wf-wave run wf-wave-wp7-push-client, round 2, worktree C:/dev/af-wt/wp7-push-client of C:/dev/cotraining. Skill texts read: rpi-review v1.0.8 1e94c1dec59a and rpi-conventions v1.1.13 67c025802547 (the project copy and the preloaded copy carry the same header; both equal SKILLS.lock.json). No Agent tool: the five checks ran in this context.

Both round-1 majors are fixed and verified in the code and its tests, and so are all nine round-1 minors. Round 2's team raised no BLOCK. The two REQUEST_CHANGES it raised are confirmed only in part, and the lead files them as minor (RT29, RT40). The necessity option is filed as minor too (RT43). Eight confirmed minors remain. They are small, local to lib/push and docs/DECISIONS.md, and none stops the slice's stated goal. They are listed under Follow-Up Work for a hardening pass before real users (C1 to C4), and David may send them back instead.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None. Every plan step has a row marked `[x]` in the changes log, and validation ran and passed in both rounds (check #1 and #4).

### Major

None in round 2. Round 1's F-M1 (RT1, RT16) and F-M2 (RT11) are fixed: see `## Re-review 2`.

### Minor

- **F-m10 (RT29):** the token is held in state, against the module's own rule and the decision record — apps/mobile/lib/push/store.ts:97 — Confidence: 95/100. `lastRegisteredKey` is the JSON of the registration including `expo_push_token` (store.ts:96-97), kept in zustand state (store.ts:107). store.ts:2 and DECISIONS W14b item 3 say the token is never held in state, and item 14 rejects a token cache because "the module's rule forbids" holding it in memory. The rule is false today, and item 14's reason rests on it. Raised as REQUEST_CHANGES by the zero-context reviewer; filed as minor because the value is in memory only, is never persisted, and is not a secret, so the harm is a false statement in a record David reads. Fix: key on a hash of the registration, or correct store.ts:2, item 3 and item 14.
- **F-m11 (RT40, RT30):** a handled tap can be routed again on Android — apps/mobile/lib/push/PushLifecycle.tsx:80 — Confidence: 80/100. The dedupe set `handled` lives in the component (PushLifecycle.tsx:48), and `clearLastNotificationResponse` is never called. Fact-check of second opinion A's claim: the stored response is in-memory per module instance on both platforms (node_modules/expo-notifications ios EmitterModule.swift:12, android NotificationsEmitter.kt:18), so it does not survive a new process as the claim says. But on Android `ExpoNotificationLifecycleListener.onCreate` (line 21) replays the activity intent's FCM extras on every activity creation and removes nothing, so an activity re-created with the old launch intent (for example a relaunch from recents after the process died) routes the old tap again. The expo-notifications docs say to clear the response after routing. Fix: call `clearLastNotificationResponse` after routing, and note that the intent replay may need a check of its own.
- **F-m12 (RT41):** the cold-start read uses a deprecated API — apps/mobile/lib/push/PushLifecycle.tsx:80 — Confidence: 100/100. In the pinned 58.1.12, `getLastNotificationResponseAsync` is marked deprecated in favour of the synchronous `getLastNotificationResponse` (build/NotificationsEmitter.d.ts). It works today; the F-m11 fix is the natural place to change it.
- **F-m13 (RT43):** necessity: `channelForKind` and `categoryForKind` have no caller in the app — apps/mobile/lib/push/triggers.ts:69 — Confidence: 100/100. Grep shows them only in triggers.ts and triggers.test.ts. They encode the sender contract of DECISIONS item 8 and are pinned by tests, so this is an option, not a verdict: keep them as the documented contract, or move them to the sender slice. Raised by second opinion B as a necessity REQUEST_CHANGES, the ceiling for a necessity finding; filed as minor.
- **F-m14 (RT33):** the second `ending` check in `syncOnce` has no test — apps/mobile/lib/push/store.ts:95 — Confidence: 90/100. The changes log's NC3 shows that dropping that check alone fails 0 tests. It guards a sign-out during the token read.
- **F-m15 (RT34):** the ask-caller guard matches only a dotted `.ask` — apps/mobile/lib/push/boundary.test.ts:66 — Confidence: 85/100. A destructured caller (`const { ask } = usePushStore.getState()`) would pass the guard. Today the only caller is Settings, and the no-ask-on-mount and no-ask-on-render tests hold the acceptance criterion.
- **F-m16 (RT35):** the no-row sign-out branch is untested for two permission values — apps/mobile/lib/push/store.ts:156 — Confidence: 85/100. `unsupported` (no local unregister) and `null`, a permission never read (the local unregister runs), have no case. store.test.ts covers granted, denied, blocked and undetermined.
- **F-m17 (RT36):** no test shows that Turn on is disabled while an ask is in flight — apps/mobile/features/settings/SettingsScreen.test.tsx:342 — Confidence: 85/100. The code does it (SettingsScreen.tsx:107-108, `disabled={asking}`), but dropping it would fail no test.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); fidelity ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 599, pinned always); security dropped (score 0, no critical path)
Findings log: written

Round 2. The rows RT1 to RT28 are round 1's, kept byte for byte except for their status: each one marked fixed was verified in the round-2 tree, and the notes and dismissed rows stand as they were. RT29 onward are round 2's. No member raised a BLOCK. The lead fact-checked every second-opinion claim. Second opinion A's REQUEST_CHANGES (RT40) holds in part: it does not hold for a new process, but it does hold for an Android activity re-created with the old intent. It is filed as SUGGEST, and the zero-context reviewer's NOTE on the same line (RT30) is the same defect. Second opinion B's necessity option (RT43) holds and is filed as SUGGEST. The zero-context REQUEST_CHANGES (RT29) holds and is filed as SUGGEST because the harm is a false record, not a defect in behaviour. The fidelity member's three notes repeat RT24, RT25 and RT27 and are recorded as RT47 to RT49.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/lib/push/store.ts:141 | Sign-out returns early when this process has no deviceId, so neither the DELETE nor the local unregister runs and an earlier launch's row keeps pushing to the signed-out device
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/lib/push/store.ts:97 | A POST that completes after the session left signed-in is dropped and leaves a live server row; call the local unregister in that branch
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/lib/auth/session.ts:311 | A second sign-out tap during the bounded hook runs the hooks twice and sends a second DELETE; harmless but surprising
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/lib/push/boundary.test.ts:41 | The guard pins only requestPermissionsAsync, not the callers of ask, so it proves less than the header and DECISIONS item 1 claim
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/push/PushLifecycle.tsx:69 | Only one tap waits in pending, so a second tap before ready replaces the first; undocumented and untested
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/push/store.ts:93 | lastRegisteredKey is per process, so each cold launch with permission granted sends one POST and one server event
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/app.config.ts:63 | With the flag off the entitlement stays out only while the expo-notifications plugin stays run-once; no automated prebuild check guards an upgrade
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | - | The member ran 13 jest suites, 190 tests, all passing; the lead reran the same set with the same result
- RT9 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/app.config.push.test.ts:37 | The off block says the flag must be exactly on, but value trims, so a padded on turns push on; state the trim in the title
- RT10 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/lib/push/boundary.test.ts:41 | Raised as a major; downgraded because no-ask on mount and render is tested elsewhere, and the guard covers only requestPermissionsAsync
- RT11 | REQUEST_CHANGES | fixed | - | af-reviewer | test | apps/mobile/lib/push/store.ts:139 | Unregister waiting for an in-flight registration and the signed-out check after the POST have no test
- RT12 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/lib/push/store.test.ts:114 | The concurrent-syncs test is named one registration but asserts two calls, one from the earlier refresh
- RT13 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/lib/push/token.test.ts:31 | No test shows a token of exactly the 200-character limit is accepted
- RT14 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/lib/push/store.test.ts:181 | No negative control is shown failing for the sign-out ordering or the links fallback; only boundary.test has one
- RT15 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/me.ts:45 | The registerDevice comment still says it is not called and that WP7 supplies the token; store.ts now calls it
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/store.ts:141 | Same defect as RT1, raised independently: a sign-out before the first sync completes skips both unregister layers
- RT17 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/store.ts:125 | A sign-out during the permission read in refresh lets a registration start and complete after the hook has run
- RT18 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/store.ts:88 | Every foreground return fetches the Expo push token over the network before the unchanged-key skip
- RT19 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/PushLifecycle.tsx:103 | Claim that the signed-out drop is documented for cold start only; the comment states it for every signed-out tap
- RT20 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/links.ts:4 | Claim that the deep-link follow-up may be lost; it is already named in DECISIONS W14b item 8 and the changes log
- RT21 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/channels.ts:31 | necessity: drop the iOS categories; dismissed because the task asks for the categories the trigger table needs
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/push/links.ts:3 | The outbox sends no data payload yet, so every tap opens Today until the sender slice lands; documented
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/auth/session.ts:311 | The hook waits at most 3 s; a DELETE still in flight can lose its bearer and fall back to the local layer; documented
- RT24 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/push/links.ts:41 | Documented deviation: nudge and call_out open chat, following the server action open_chat
- RT25 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app.config.ts:56 | Documented deviation: with the flag off a run-once history mark replaces the planned strip mod, so app.config.test.ts is untouched
- RT26 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/push/permission.ts:7 | Documented deviation: permission reads unsupported in a build without extra.push, stricter than the plan
- RT27 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:100 | The layout edit is 12 added lines, a PushMount wrapper, not the planned 2; additive, documented
- RT28 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:1121 | The root CLAUDE.md D6 bounds line still lists push as locked, against cotraining-D12; left for David or the union review
- RT29 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/push/store.ts:97 | lastRegisteredKey holds the registration JSON with the push token in state, against store.ts line 2 and DECISIONS W14b items 3 and 14; hash the key or correct the rule
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/push/PushLifecycle.tsx:80 | The cold-start tap is deduped only in an in-memory set; same defect as RT40, consider clearing the last response after routing
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/push/channels.ts:33 | iOS category buttons carry the action label but each only opens the app, mostly to Today until the sender sends data
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/push/PushLifecycle.tsx:101 | A response without a string identifier skips the dedupe, so the cold-start read and the listener could both route it
- RT33 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/push/store.ts:95 | No test drives the second ending check, a sign-out during the token read; NC3 shows dropping it alone fails 0 tests
- RT34 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/push/boundary.test.ts:66 | The ask-caller guard matches only a dotted ask, so a destructured caller of the push store escapes it
- RT35 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/push/store.ts:156 | The no-row sign-out branch has no test for permission unsupported or for a permission never read
- RT36 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/settings/SettingsScreen.test.tsx:342 | No test shows Turn on is disabled while an ask is in flight, so a double press could ask twice without a failing test
- RT37 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/app.config.push.test.ts:28 | RT9 still stands: the off block says exactly on, but a padded on is trimmed and turns push on
- RT38 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/push/PushLifecycle.tsx:69 | RT5 still stands: a second tap before ready replaces the first in pending; no test covers it
- RT39 | NOTE | confirmed | - | af-reviewer | test | - | The lens reran 13 suites, 200 passed, 0 failed; the lead reran the same set with the same result
- RT40 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/push/PushLifecycle.tsx:80 | The last response is never cleared; on Android an activity re-created with the old launch intent routes the old tap again; not across a new process as claimed
- RT41 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/push/PushLifecycle.tsx:80 | getLastNotificationResponseAsync is deprecated in the pinned expo-notifications 58.1.12 in favour of the synchronous call
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:1132 | The client depends on a sender payload that services does not send yet; documented, and the fallback is Today
- RT43 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/triggers.ts:69 | necessity: channelForKind and categoryForKind have no caller in the app, only tests; keep as the sender contract or move them to the sender slice
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/store.ts:90 | The ending flag clears only on a session status change; a logout that throws leaves it set until a restart
- RT45 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/push/links.ts:36 | The tap contract is checked only against the client mirror of push_copy; the sender must emit that shape or taps fall back to Today
- RT46 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/auth/sign-out-hooks.ts:46 | The 3 s hook cap can revoke the bearer while the DELETE is in flight; the local unregister then runs, so it degrades safely
- RT47 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app/_layout.tsx:99 | Repeats RT27: the layout edit is 12 added lines for the PushMount wrapper, documented as deviation 6
- RT48 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/app.config.ts:56 | Repeats RT25: a run-once history mark replaces the strip mod, documented as deviation 9
- RT49 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/push/links.ts:37 | Repeats RT24: nudge and call_out open chat, the server action open_chat, documented as deviation 1

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- A tap that arrives while signed out is marked handled, so the same notification re-delivered after sign-in does not open its screen — apps/mobile/lib/push/PushLifecycle.tsx:100 — Confidence: 60/100 — whether Expo re-delivers the same identifier is not shown.
- The F-m11 fix (clearing the last response) may not stop the Android intent replay, because onCreate reads the intent again — apps/mobile/lib/push/PushLifecycle.tsx:80 — Confidence: 60/100 — whether a re-created activity keeps the FCM extras depends on the device and was not run here.

## Documented Deviations (not findings)

All ten come from the changes log §Additional or Deviating Changes, each with its reason; check #2 found none undocumented in either round.

- nudge and call_out open the chat (server action open_chat) — Rationale: the screen each trigger names.
- `onTokenChange()` takes no token — Rationale: `addPushTokenListener` gives the native device token, not the Expo token.
- An added pure `lib/push/triggers.ts` — Rationale: keeps `expo-notifications` out of the pure router.
- Permission `unsupported` without `extra.push` — Rationale: do not spend the one iOS answer on a build that cannot receive.
- Local unregister when a session ends without sign-out — Rationale: research decision 4, layer two.
- `PushMount` in `app/_layout.tsx`, 12 lines — Rationale: the pact query needs the QueryClientProvider; lib imports nothing from features.
- Today via `router.navigate('/')` — Rationale: push would stack a second Today.
- Settings shows the header alone before the first read — Rationale: no guessed state.
- History mark instead of a strip mod — Rationale: app.config.test.ts's Apple block must stay untouched.
- Root CLAUDE.md not edited — Rationale: parallel slices share it; the task named apps/mobile/AGENTS.md.

Rework round 2 kept `lib/auth/session.ts` untouched (shared with wp1-signin-live) and put the second-tap join in `lib/auth/sign-out-hooks.ts`; F-m9 was answered by recording the cost in DECISIONS item 14 rather than by caching, an option the round-1 finding offered.

## Outstanding (not findings)

- A push arrives on David's iPhone and Android device and a tap opens the mapped screen — from changes log §Manual verification (pending human); needs App ID capabilities, the APNs key, FCM credentials and the sender slice.
- David reads the new `push` copy in `apps/mobile/lib/i18n/da.ts` and `en.ts` — from changes log §Manual verification (pending human).
- The introspect output with and without `COTRAINING_PUSH`: read by this review in the changes log Phase 6 (off: no aps-environment, no extra.push; on: aps-environment development, production in the production profile). Not re-run here.
- Landing on the client repository C:/dev/cotraining is an A10 action David accepts first.

## Validation Re-run (if performed)

- `npx jest lib/push lib/auth/session lib/auth/sign-out-hooks app.config.push features/settings` (apps/mobile, round 2 tree) — pass, 13 suites, 200 tests (190 in round 1, 10 added by the rework)
- `git diff --cached --stat 232603f -- services scripts/spikes infra apps/mobile/app.config.test.ts` — empty: no forbidden path, and the guarded config test is untouched
- `node scripts/check.mjs` — not re-run by the lead (a full chain of about 25 minutes on the shared compose Postgres beside the parallel wave). The changes log records exit 0 for the rework attempt with the slice staged, all 18 steps, mobile 116 suites and 1818 tests, with no retry needed.

Checks, round 2: #1 plan coverage, every step `[x]` in §Plan step status with files, and the rework table names each finding and its files; #2 research fidelity, research commit 232603f equals the review base, every deviation is logged, and the rework adds no new pattern; #3 conventions, typecheck and lint pass per the changes log; #4 validation, check.mjs exit 0 recorded for the rework, and the ten negative controls are shown failing and each file restored; #5 scope, the rework touched nine files, all in apps/mobile and docs, with nothing under services/, scripts/spikes/ or infra/.

## Re-review 2

Round-1 findings, verified against the round-2 tree:

- F-M1 (RT1, RT16) fixed: `unregister` with no row id runs the local layer unless the permission is undetermined or unsupported (store.ts:151-158). Tests: store.test.ts:230 (a failed sync, then sign-out unregisters locally before the logout) and store.test.ts:240 (denied, blocked).
- F-M2 (RT11) fixed: store.test.ts:251 (a sign-out while the POST is pending removes the row that POST created) and store.test.ts:274 (left signed-in while pending keeps nothing). NC2 and NC4 show each guard can fail.
- F-m1 (RT4, RT10) fixed: boundary.test.ts:58 and :63 guard the callers of askPermission and of the store's ask; NC10 fails. The remaining gap is RT34.
- F-m2 (RT2) fixed: store.ts:103-106 calls `forgetLocally` and keeps nothing.
- F-m3 (RT17) fixed: the `ending` flag (store.ts:84, 92, 95, 147, 173) with a test at store.test.ts:289. The second check's test gap is RT33.
- F-m4 (RT3) fixed: `runBeforeSignOut` joins a run in flight (sign-out-hooks.ts:28); NC5 fails.
- F-m5 (RT12) fixed: `register.mockClear()` and one call asserted (store.test.ts:121-128).
- F-m6 (RT13) fixed: token.test.ts:31.
- F-m7 (RT14) fixed: ten negative controls in the changes log, Rework 2 table.
- F-m8 (RT15) fixed: me.ts registerDevice comment now names store.ts.
- F-m9 (RT18) fixed by the option of recording the cost (DECISIONS W14b item 14). Its stated reason is wrong (RT29).

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- `snap_now` to the capture screen when `wp4-*` lands — Source: changes log Release Summary
- The Today permission prompt (research Open Decision 1, option b) — Source: changes log Release Summary
- A server-side unregister on logout, quiet hours and per-kind switches — Source: changes log Release Summary
- The root CLAUDE.md D6 line for push — Source: changes log deviation 10

### Discovered during review (new)

- A small push-hardening pass before real users, covering RT29 (hash the key or correct the rule and DECISIONS items 3 and 14), RT40 and RT41 (clear the last response after routing with the synchronous API, and check the Android intent replay), RT33 to RT36 (the four test gaps), and the RT43 option — Reason: round-2 minors, confirmed, Severity: minor
- An automated introspect or prebuild check that the push entitlement stays out with the flag off across expo-notifications upgrades — Reason: RT7, Severity: note
- The data payload the outbox must send (kind, session_id, week_start) for the deep links to work end to end — Reason: RT22 and RT45, Severity: note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
