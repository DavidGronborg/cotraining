<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4b-mobile-chat | agent: implement:wp4b-mobile-chat -->
# Changes: wp4b-mobile-chat (screen 16, the private pair chat, text and reactions)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4b-mobile-chat-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, `/wf-wave` stage; nobody to pause for)

Worktree `C:/dev/af-wt/wp4b-mobile-chat` (repository cotraining, branch `run/wp4b-mobile-chat`, base c34951f). Rules, commands and verification were taken from the worktree's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`. The rpi skill texts were read in the platform (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); `rpi-implement` header v1.0.4 | fc18a1a671ed and `rpi-conventions` header v1.1.13 | 67c025802547 both equal `SKILLS.lock.json`. `fabrik-data` was not run: the slice changes no schema (no migration, no contract, no API file). The Agent tool is not available to this role: no step was delegated.

## Summary

Adds screen 16, the private pair chat at `/chat`, to the mobile app over the landed HTTP chat API (send, list with a cursor, react): text messages and the four closed reactions, loaded on open, on pull to refresh and after a send or a reaction, with no timer, polling loop, focus refetch, socket or live update. It holds the loading, error, offline, stale, empty, not-available (a 404 or a partner who left, worded without a reason, since a block is silent) and ended (409 `chat_closed` or a completed pact: readable, composer replaced) states, sending and failed bubbles with Retry and Discard (in component state only), the trust screens' `ReportPanel` (profile target, since the API cannot target a message) and `BlockPanel`, and Today's "Chat with {{name}}" link as the entry. New copy is in both catalogues and marked for David's read; the slice's DECISIONS section and the AGENTS.md rows ship with it. No new dependency, no contract regeneration (the chat routes were already generated), no file under `services/`, `scripts/spikes/`, `infra/` or `packages/`.

Rework round 2 (review `.rpi-tracking/reviews/2026-12-31/wp4b-mobile-chat-review.md`, Needs Rework, 0 critical, 2 major, 7 minor) works every reported finding: the mid-chat block (a 404 on a send) and the 409 and 404 branches of a reaction are now tested (F-M1, F-M2); a failed "Earlier messages" load has its own line beside that key instead of the refresh error (F-m1); a 404 on a write drops the unsent bubbles and DECISIONS says so (F-m2); the source guard carries a sample per pattern (F-m3); the thread switches TanStack's focus and reconnect refetches off by name and a test shows focus and network events read nothing (F-m4); the iOS tests restore in `finally` (F-m5); Block's Done is tested to read the pacts list again and leave for Today (F-m6); and an accepted send stays on screen when the read after it fails (F-m7). See `## Rework 2`.

## Changes

### Added

- `apps/mobile/app/chat.tsx` — route re-export of `features/chat/ChatScreen` (screen 16).
- `apps/mobile/lib/api/chat.ts` — `getTimeline` (newest page, `before`, `limit`; never `after`), `sendMessage`, `addReaction`, `REACTION_CODES` (compile-time exhaustive against the contract's `ReactionCode`), `asTimelinePage`/`asTimelineItem` (unknown kind or reaction code kept as `{ kind: 'other' }` without its body; a missing field is `shape`), `chatErrorKind`.
- `apps/mobile/lib/api/chat.test.ts` — URLs, methods, bearer and bodies; cursor and limit encoding, no `after`; the guards; error kinds; no sent text in any error (negative control).
- `apps/mobile/features/chat/rules.ts` — `CHAT_MESSAGE_MAX_CHARS` (500), `CHAT_PAGE_LIMIT` (50), `sendableText`.
- `apps/mobile/features/chat/rules.test.ts` — drift test against `settings.py` `chat_message_max_chars`; `sendableText` cases; digit and banned-word scan of `da.chat` and `en.chat`.
- `apps/mobile/features/chat/view.ts` — pure `threadView`: pages to messages oldest first, reactions folded by `ref_id` with counts and mine, unknown kinds skipped, duplicates kept once.
- `apps/mobile/features/chat/view.test.ts` — the view's order, reactions, drops and skips.
- `apps/mobile/features/chat/queries.ts` — `chatKey`, `useChatThread` (infinite query, `refetchOnMount: 'always'`, no interval, no retry on not-found/invalid/shape), `useSendMessage` (`gcTime: 0`, invalidates), `useAddReaction` (invalidates).
- `apps/mobile/features/chat/queries.test.tsx` — paging, refetch after writes, retry rules, no refetch interval, no text in query keys or (once unobserved) the mutation cache.
- `apps/mobile/features/chat/Bubble.tsx` — `Bubble` (body, removed, four reaction keys as words with counts, checked = disabled) and `PendingBubble` (Sending; Not sent with Retry and Discard).
- `apps/mobile/features/chat/Composer.tsx` — labelled `Field`, characters left / too long, Send (primary, disabled unless `sendableText`).
- `apps/mobile/features/chat/ChatScreen.tsx` — screen 16.
- `apps/mobile/features/chat/ChatScreen.test.tsx` — 26 cases: states, a11y via `checkEachTest()` in every describe, negative controls a, b, c, d, g, h, j, the Sent announcement.
- `apps/mobile/features/chat/ChatLink.tsx` — Today's entry, a 44 pt link to `/chat`.
- `apps/mobile/features/chat/ChatLink.test.tsx` — shown per status with a partner, absent alone, after the partner left and for an ended pact; link role; 44 pt.
- `apps/mobile/features/chat/no-realtime.test.ts` — source guard over `features/chat/*` and `lib/api/chat.ts` (comments dropped, tests skipped).
- `.rpi-tracking/changes/2026-12-31/wp4b-mobile-chat-changes.md` — this log.

### Modified

- `apps/mobile/app/_layout.tsx` — `<Stack.Screen name="chat" />` in the `signedIn && hasPact` group after `streak`; the doc comment names `chat` (screen 16).
- `apps/mobile/features/today/TodayScreen.tsx` — imports and mounts `<ChatLink pact={pact} me={me} />` after the streak chip; header comment names it.
- `apps/mobile/features/today/TodayScreen.test.tsx` — the link with a partner (named, a link, Plan your week still the one key, pushes `/chat`) and its absence when alone.
- `apps/mobile/features/pact/routes.test.tsx` — mocks `lib/api/chat`; `chat` in the routes table; `/chat` does not exist without a pact; `/chat` renders with a pact; header comment.
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — mocks `lib/api/chat` (an empty thread), so the enumerated `/chat` route renders without a network.
- `apps/mobile/lib/i18n/da.ts` — the `chat` namespace, marked "drafted unattended, for David's read (UX-SPEC 11)".
- `apps/mobile/lib/i18n/en.ts` — the `chat` namespace, same keys and placeholders, marked the same.
- `apps/mobile/lib/testing/fixtures.ts` — `timelineMessage`, `timelineReaction`, `timelinePage` (synthetic text, synthetic UUIDs).
- `docs/DECISIONS.md` — `## W13a decisions (slice wp4b-mobile-chat, 2026-12-31)`, twelve items, before `## David's decisions`.
- `apps/mobile/AGENTS.md` — Overview sentence (screen 16), `app/` row (`chat` guard and `chat.tsx`), new `features/chat/` row, `lib/api/` row (`chat.ts`), one Conventions bullet on the chat.

Rework 2 changed, beyond the above: `features/chat/ChatScreen.tsx` (`end()`, the `sent` list, `chat-earlier-error`), `features/chat/queries.ts` (focus and reconnect refetches off), `features/chat/ChatScreen.test.tsx` (+6 cases, `finally`, the router mock), `features/chat/queries.test.tsx` (+1 case, the options asserted `false`), `features/chat/no-realtime.test.ts` (samples per pattern, allowed forms, the focus/reconnect pattern), `lib/i18n/en.ts` and `da.ts` (`chat.earlierError`), `apps/mobile/AGENTS.md` (the chat row and Conventions bullet), `docs/DECISIONS.md` (W13a items 2, 5, 7, 10).

### Removed

- None.

## Validation

### Phase 1: Install and confirm the toolchain

- `npm ci` — pass (exit 0; deprecation warnings only).
- `uv sync --project services/api` — pass (exit 0).
- `npm ls @tanstack/react-query -w @cotraining/mobile` — pass (`@tanstack/react-query@5.108.9`).
- `git status --short package-lock.json` — pass (no lockfile change).
- Baseline `npm test -w @cotraining/mobile` on the untouched tree — pass: 99 suites, 1545 tests.

### Phase 2: Rules, fixtures and the API module

- `npm test -w @cotraining/mobile -- lib/api/chat.test.ts` — pass (23 tests).
- `npm test -w @cotraining/mobile -- features/chat/rules.test.ts` — pass (after Phase 4's copy existed).
- Negative control, drift: `CHAT_MESSAGE_MAX_CHARS = 499` made `rules.test.ts` fail ("CHAT_MESSAGE_MAX_CHARS (499) = settings.chat_message_max_chars"); restored from a scratch copy, then checked (`= 500;` present).
- `npm run typecheck -w @cotraining/mobile` — failed only on `da.chat` missing until Phase 4 (expected order of the plan), then pass.

### Phase 3: The thread view and the queries

- `npm test -w @cotraining/mobile -- features/chat/view.test.ts` — pass (9 tests).
- `npm test -w @cotraining/mobile -- features/chat/queries.test.tsx` — pass (9 tests; one assertion first read a stale `result.current` and was put in `waitFor`).

### Phase 4: Copy

- `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` — pass (every `chat.*` key in both languages, same placeholders, all used, no literal copy).

### Phase 5: The screen, its parts and the entry

- `npm test -w @cotraining/mobile -- features/chat/ChatScreen.test.tsx` — pass (26 tests). First run: 11 failures from the test harness (RNTL 14's `fireEvent` is async and was not awaited; `UNSAFE_getByType` does not exist in RNTL 14; the hook's own retry rule retried a once-only rejection; `JSON.stringify` of the host tree is circular), fixed in the test; no screen behaviour changed for them.
- `npm test -w @cotraining/mobile -- features/chat/ChatLink.test.tsx` — pass (8 tests).
- `npm test -w @cotraining/mobile -- features/chat/no-realtime.test.ts` — pass (14 tests). First run flagged the testID `chat-message-<id>` under the report-target pattern; the pattern was narrowed to `chat-message-report` or a `targetKind` other than `"profile"`.
- Negative control e: `refetchInterval: 1000` added to `queries.ts` made `no-realtime.test.ts` fail ("has no a polling interval"); restored, then checked (`grep -c refetchInterval` = 0).

### Phase 6: Navigation, guard and route tests

- `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx features/pact/routes.test.tsx components/CameraLivePill.routes.test.tsx lib/i18n/catalogues.test.ts features/chat` — pass (10 suites, 219 tests).
- Negative control f: `<Stack.Screen name="chat" />` moved from the `hasPact` group into the `signedIn` group made `routes.test.tsx` fail ("/chat does not exist: it lands on the invite path"); restored from a scratch copy and checked with `git diff app/_layout.tsx` (the screen sits after `streak` in the `hasPact` group).

### Phase 7: Docs

- `grep -n "^## W13a decisions (slice wp4b-mobile-chat" docs/DECISIONS.md` — pass (one line, 1092).
- `grep -n "features/chat" apps/mobile/AGENTS.md` — pass (layout row and Conventions bullet).

### Phase 8: Project-wide validation

- `npm run lint -w @cotraining/mobile` — pass (zero warnings).
- `npm run typecheck -w @cotraining/mobile` — pass.
- `npm test -w @cotraining/mobile` — pass: 106 suites, 1651 tests (baseline 99 / 1545; +7 suites, +106 tests).
- `npm run check -w @cotraining/contracts` — pass ("committed client is current and type-checks").
- `git add -A apps/mobile docs/DECISIONS.md .rpi-tracking` then `node scripts/check.mjs` — pass, exit 0, first run, no retry needed: "check: all 18 steps ok (--fast)" (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest 2542 passed in 537 s, scan, contracts, mobile lint, mobile typecheck, mobile test 106 suites / 1651 tests, web lint, web typecheck, web test, web build). No jest timeout and no `tests/db` XX000 from the parallel `wp9-export-chat-messages` run. Staging is not committing; nothing was committed.
- `git status --short` bounds — pass: no path under `services/`, `scripts/spikes/`, `infra/` or `packages/`, and no `package.json` or `package-lock.json` change.

### Rework 2

- `npm test -w @cotraining/mobile -- features/chat` — pass, 6 suites, 95 tests (first run: 2 failures in `no-realtime.test.ts` from the new pattern's backtracking bug, which the new allowed-forms check caught; fixed, then green).
- Negative controls (see `## Rework 2`) — 4 expected failures on the reverted copies; restored, green.
- `npm run typecheck -w @cotraining/mobile` — pass.
- `npm run lint -w @cotraining/mobile` — pass, zero warnings.
- `npm test -w @cotraining/mobile -- features/chat lib/api/chat.test.ts features/today features/pact/routes.test.tsx components/CameraLivePill.routes.test.tsx lib/i18n` — pass, 12 suites, 263 tests (review's re-run: 244).
- `git add apps/mobile docs/DECISIONS.md` then `node scripts/check.mjs` — pass, exit 0, first run, no retry: "check: all 18 steps ok (--fast)"; pytest 2542 passed in 497 s; mobile test 106 suites / 1670 tests (round 1: 1651). No jest timeout and no `tests/db` XX000 from the parallel `wp9-export-chat-messages` run. Two doc-only edits (`apps/mobile/AGENTS.md`, `docs/DECISIONS.md`) were written while the check ran and staged after it; the check reads no code from them beyond the secret scan of tracked files, and they hold no secret. Nothing committed.

### Manual verification (pending human)

- The Danish and English `chat.*` copy reads right, especially the empty line without the snap half, the unavailable line without a reason, and "Rapporter om {{name}}" / "Reports about {{name}}" as the safety heading — How to verify: David reads the `chat` namespace in `apps/mobile/lib/i18n/da.ts` and `en.ts` — Status: **pending human verification**
- The screen reads right under VoiceOver and at the largest text size on a device (reaction keys, the bubble names, the pull to refresh) — How to verify: David runs the app on a simulator or a TestFlight build (not in this slice; no eas call) — Status: **pending human verification**

## Rework 2

Work list: the review log's reported findings (F-M1, F-M2, F-m1 to F-m7; NOTE rows and dismissed rows are not findings). Paths dirty at this round's start that this round did not write were left as they were; none looked stray.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT12) | `apps/mobile/features/chat/ChatScreen.test.tsx` | New case: a send rejected with `ApiError('not-found', …, 404)` shows `chat-unavailable`, no `chat-input`, no composer, no Block key, no thread, and no "block" or "blok" text (as negative control c) |
| F-M2 (RT13) | `apps/mobile/features/chat/ChatScreen.test.tsx` | Two new cases: a reaction answered 409 `chat_closed` shows `chat-closed` with the thread still readable and no reaction error; a reaction answered 404 shows `chat-unavailable` without naming a block |
| F-m1 (RT6) | `apps/mobile/features/chat/ChatScreen.tsx`, `apps/mobile/lib/i18n/en.ts`, `apps/mobile/lib/i18n/da.ts`, `apps/mobile/features/chat/ChatScreen.test.tsx`, `docs/DECISIONS.md` | Branches on `isFetchNextPageError`: the stale row is not shown for it; `chat-earlier-error` says "Couldn't load earlier messages." / "Kunne ikke hente tidligere beskeder." (new copy key `chat.earlierError`, in the namespace already marked for David's read) beside the Earlier key, which stays and is the Retry; test shows the error, the thread kept, and the key loading the page with `before` |
| F-m2 (RT7) | `apps/mobile/features/chat/ChatScreen.tsx`, `apps/mobile/features/chat/ChatScreen.test.tsx`, `docs/DECISIONS.md` | Recorded rather than kept: a 404 on a write calls `end()`, which sets `gone` and clears the pending and accepted lists, so no text is held for a chat that is gone; DECISIONS W13a item 5 states it, and that `gone` lasts for the screen's life (RT20). The F-M1 case asserts the unsent text is not on screen |
| F-m3 (RT14) | `apps/mobile/features/chat/no-realtime.test.ts` | `SAMPLES`: at least one string per FORBIDDEN pattern that it must match (one `it.each` per pattern), and `ALLOWED`: the forms it must let through (`refetchOnWindowFocus: false`, `targetKind="profile"`, `afterEach`, `older`). The allowed check caught a backtracking bug in the first draft of the new focus pattern (`\s*(?!false)`), fixed to `:(?!\s*false\b)` |
| F-m4 (RT15) | `apps/mobile/features/chat/queries.ts`, `apps/mobile/features/chat/queries.test.tsx`, `apps/mobile/features/chat/no-realtime.test.ts`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` | `useChatThread` sets `refetchOnWindowFocus: false` and `refetchOnReconnect: false`; the options test asserts `false`, and a new test toggles `focusManager` and `onlineManager` and sees no read. The guard now forbids either option unless it is `false`, and `onlineManager` beside `focusManager` |
| F-m5 (RT16) | `apps/mobile/features/chat/ChatScreen.test.tsx` | Both iOS tests restore `Platform.OS` and the announce spy in `finally` |
| F-m6 (RT17) | `apps/mobile/features/chat/ChatScreen.test.tsx` | Mocks `expo-router`'s `useRouter` (as `PactProfileScreen.test.tsx` does); new case: Block, confirm, `block-done`, then Done calls `router.replace('/')` and reads the pacts list again |
| F-m7 (RT23) | `apps/mobile/features/chat/ChatScreen.tsx`, `apps/mobile/features/chat/ChatScreen.test.tsx`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` | The item `sendMessage` answers goes into a `sent` list in component state and is drawn as the newest page through `threadView`, whose first-seen dedupe lets the thread's own copy win once a read holds it; new case: a send succeeds, the read after it fails, the message is on screen with the stale row, and a later good read draws it once in the thread's place |

Negative controls for the round (each run on a copy, restored with `cp` from the scratchpad and confirmed by grep): removing the two `false` options from `queries.ts`, and restoring the stale row on any error plus drawing the pages without `sent` in `ChatScreen.tsx`, failed 4 tests (the options test, the focus test, the Earlier test, the accepted-send test); restored, all pass.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci`, `uv sync`; react-query 5.108.9; no lockfile change |
| Step 1.2 | `[x]` | baseline 99 suites / 1545 tests, green |
| Step 2.1 | `[x]` | `features/chat/rules.ts` |
| Step 2.2 | `[x]` | `features/chat/rules.test.ts`; negative control at 499 failed as expected, restored |
| Step 2.3 | `[x]` | `lib/testing/fixtures.ts` factories |
| Step 2.4 | `[x]` | `lib/api/chat.ts` |
| Step 2.5 | `[x]` | `lib/api/chat.test.ts` |
| Step 3.1 | `[x]` | `features/chat/view.ts` |
| Step 3.2 | `[x]` | `features/chat/view.test.ts` |
| Step 3.3 | `[x]` | `features/chat/queries.ts` (plus `gcTime: 0` on the send, see deviations) |
| Step 3.4 | `[x]` | `features/chat/queries.test.tsx` |
| Step 4.1 | `[x]` | `lib/i18n/en.ts` `chat` (plus `bubble`, `reactError`, plural `charsLeft_*`, see deviations) |
| Step 4.2 | `[x]` | `lib/i18n/da.ts` `chat`, marked for David's read |
| Step 5.1 | `[x]` | `features/chat/Composer.tsx` (clears on hand-off, see deviations) |
| Step 5.2 | `[x]` | `features/chat/Bubble.tsx` |
| Step 5.3 | `[x]` | `features/chat/ChatScreen.tsx` |
| Step 5.4 | `[x]` | `app/chat.tsx` |
| Step 5.5 | `[x]` | `features/chat/ChatScreen.test.tsx` |
| Step 5.6 | `[x]` | `features/chat/ChatLink.tsx` (Pressable + router, see deviations) |
| Step 5.7 | `[x]` | `features/chat/ChatLink.test.tsx` |
| Step 5.8 | `[x]` | `features/chat/no-realtime.test.ts`; negative control e failed as expected, restored |
| Step 6.1 | `[x]` | `app/_layout.tsx` |
| Step 6.2 | `[x]` | `features/today/TodayScreen.tsx` |
| Step 6.3 | `[x]` | `features/today/TodayScreen.test.tsx` |
| Step 6.4 | `[x]` | `features/pact/routes.test.tsx`; negative control f failed as expected, restored |
| Step 6.5 | `[x]` | `components/CameraLivePill.routes.test.tsx` |
| Step 7.1 | `[x]` | `docs/DECISIONS.md` W13a section |
| Step 7.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 8.1 | `[x]` | see Phase 8 and the final run |
| Step 8.2 | `[x]` | no minor fix needed beyond the test-harness fixes logged above |
| Step 8.3 | `[x]` | nothing beyond minor |
| Step 8.4 | `[x]` | see the final run |
| Rework 2 (added) | `[x]` | the review's nine reported findings, see `## Rework 2` |

## Additional or Deviating Changes

- `features/chat/ChatLink.tsx` is a `Pressable` with `accessibilityRole="link"` and `router.push('/chat')`, not the shared `TextLink`.
  - Reason: `TodayScreen.test.tsx` mocks `expo-router` as `{ useRouter }` only, so `TextLink`'s `Link` would be undefined there; `RecapLink` and `TodayStreak` use the same `Pressable` + router pattern for the same reason. Same 44 pt box, role and label.
  - Trace: Step 5.6.
- The composer clears its field when it hands the text to the thread (the text then lives in the Sending / Not sent bubble), not only after the API accepted it.
  - Reason: with "clear only on success" a refused text would sit both in the field and in the failed bubble with Retry, and a second Send would post it twice; the plan's own rule "a failed send keeps its text with Not sent and Retry" is met by the bubble.
  - Trace: Step 5.1 and 5.3.
- `useSendMessage` has `gcTime: 0`.
  - Reason: the send's variables (the text) sit in the mutation cache; `gcTime: 0` drops them once unobserved, which the queries test checks (Derived Objective "no chat text in any ... mutation key").
  - Trace: Step 3.3 / 3.4.
- Copy keys beyond the plan's list: `chat.bubble` (the bubble's accessible name "{{name}}: {{body}}"), `chat.reactError` (a refused reaction says so instead of failing silently), and `charsLeft` as the plural pair `charsLeft_one` / `charsLeft_other` (i18next plural; the catalogue test accepts the base key), and `tooLong` takes `{{max}}`.
  - Reason: the plan's Step 5.2 builds the bubble label "from catalogue strings", which needs a key; a reaction error state was not listed; English needs the singular.
  - Trace: Steps 4.1, 4.2, 5.2, 5.3.
- In `PendingBubble`, Retry is absent once the chat has ended (409 `chat_closed` or a completed pact); Discard stays.
  - Reason: posting again would be refused again.
  - Trace: Step 5.3.
- `no-realtime.test.ts` checks a report target with `chat-message-report|targetKind=(?!"profile")` rather than `/chat-message`.
  - Reason: the bubble's testID `chat-message-<id>` matched the plan's literal; the narrowed pattern still fails on a per-message report key or a non-profile target.
  - Trace: Step 5.8.
- `ChatScreen.test.tsx` pulls to refresh by calling the `refreshControl` prop's `onRefresh` from the `chat-scroll` host (RNTL 14 has no `UNSAFE_getByType`), as the plan's Risks allowed.
  - Trace: Step 5.5.
- `features/pact/routes.test.tsx` also gained a positive case (`/chat` renders with a pact), beside the guard case.
  - Trace: Step 6.4.
- Out-of-band observation, not changed: `useLeaveBlockedPact` (`features/report/queries.ts`) forgets the plan reads after a block but not the chat's; the route closes and sign-out clears the cache. Recorded in DECISIONS W13a item 12; the file is outside this slice's plan.

## Blockers

None.

## Release Summary

All 32 plan steps done; `node scripts/check.mjs` exits 0 with the slice staged. 27 files written: 16 added under `apps/mobile/` (one route, `lib/api/chat.ts` and its test, 13 in `features/chat/`), 10 modified (`app/_layout.tsx`, Today and its test, two route tests, both catalogues, the fixtures, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`), and this changes log; the research and plan files are staged as they were written. No dependency, contract, API, migration or infrastructure change, so nothing to deploy beyond the app bundle; the app needs the landed chat API (fc3248e, migration 0014) on whatever server it talks to. Operator notes: the new Danish and English copy awaits David's read; the reaction list and its words-not-marks presentation, the Today entry and the read-only history of a completed pact are unattended decisions David may overturn (`docs/DECISIONS.md` W13a); a Retry after a lost response can duplicate a message until the API takes a client id. Device and VoiceOver checks are David's (no eas call here).

Rework 2: 10 files changed again (`ChatScreen.tsx`, `queries.ts`, three chat tests, both catalogues, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`, this log), no new file, no dependency. One new copy key, `chat.earlierError`, joins David's read. Behaviour changes an operator would notice: a failed "Earlier messages" load has its own line; an accepted send stays visible when the read after it fails; a 404 on a write ends the chat and drops unsent texts; the thread never refetches on focus or reconnect.
