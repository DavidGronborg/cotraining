<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4b-mobile-chat | agent: plan:wp4b-mobile-chat -->
# Implementation Plan: wp4b-mobile-chat (screen 16, the private pair chat, text and reactions)

**Research:** `.rpi-tracking/research/2026-12-31/wp4b-mobile-chat-research.md` (commit c34951f, branch run/wp4b-mobile-chat)
**Date:** 2026-12-31
**Task kind:** change - STAGE-INPUT `taskKind`; a new screen in an existing app over a landed API (research §Start Gates)
Recurrence verdict: DOWN - the class "a mobile screen that drifts from its API or the app's guard rules" goes down because the chat's API shape guard, settings drift test, source scan against timers and realtime, and route-guard rows fail the chain on the next drift

All paths are relative to the worktree `C:/dev/af-wt/wp4b-mobile-chat`, and under `apps/mobile/` unless they start with `docs/`, `packages/` or `services/`. Run unattended: the Open Decisions below carry the assumption the plan acts on; nobody was asked. The research's Agent-tool delegation was not available to this role; all checks were done in this context.

Research checks re-verified in place for this plan (read at c34951f):

- A reaction on one's own message is allowed: `services/api/cotraining/app/chat/commands.py:136-158` checks membership and a duplicate `(item, user, code)` only, never the author; `services/api/tests/http/test_chat_routes.py:154-195` tests 201/200 and 404 on a reaction or unknown target. One member may give several codes to one message (the uniqueness is per code). This settles research Open Decision 6.
- `app/_layout.tsx:48-56` is the `hasPact` group; `features/today/TodayScreen.tsx:239` is the `TodayStreak` line; `app/streak.tsx` is a two-line re-export; `components/CameraLivePill.routes.test.tsx:36-93` mocks each API module; `docs/DECISIONS.md` has the W12a sections at `:1044` and `:1074` and `## David's decisions` at `:1092`; `features/auth/ui.tsx:67` `Field` is the labelled `TextInput`; `@tanstack/react-query ^5.108.9`, `react-native 0.88.2` (`apps/mobile/package.json:14,30`).

## Overview

Add screen 16, the private pair chat at `/chat`, to the mobile app: text messages and the four closed reactions over the landed HTTP chat API, loaded on open, on pull to refresh and after a send, with its states, its report and block entry points and a Today link, and no timer, socket or live update.

## Objectives

### User Requirements

- "screen 16, the private pair chat in the mobile app, over the landed HTTP chat API (send, list with a cursor, react): text messages and reactions only" — Source: STAGE-INPUT task; cotraining-D11 (`delivery/cotraining/decisions/2026-12-31-1.md`).
- "loaded on open, on pull to refresh and after send (no polling loop faster than the spec allows, no WebSocket, no live updates)" — Source: STAGE-INPUT task; research §Design 1-2.
- "empty, loading, error and blocked states (a block ends the chat as the trust section says)" — Source: STAGE-INPUT task; research §Design 5; `docs/DECISIONS.md:1051` (W12a item 4).
- "report and block entry points linked to the existing trust screens (a message is a report target only if the API supports it; otherwise the entry reports the profile)" — Source: STAGE-INPUT task; research §Premise (3), §Design 6.
- "Copy only from the catalogue pattern the app uses; new copy is marked for David's read" — Source: STAGE-INPUT task; research §Design 8.
- "Design-system components and tokens, the a11y rules of pass 1 and 2 (labels, roles, 44 pt hit areas, dynamic type, reduced motion)" — Source: STAGE-INPUT task; research §Codebase (`AGENTS.md` Conventions 91-114).
- "Snaps in chat, nudges in chat and live updates are named follow-ups behind the gate (D6)" — Source: STAGE-INPUT task.
- "Navigation entry from where the spec puts it" — Source: STAGE-INPUT task; research §Design 7, Open Decision 1.
- "Add the slice's own DECISIONS section" — Source: STAGE-INPUT task.
- "The plan must list every file it writes, tests included. No new dependency. Regenerate the mobile API client from packages/contracts only the way CLAUDE.md says, if the chat routes are not yet in it." — Source: STAGE-INPUT task. The routes are in it (research §Premise (1)): no regeneration.
- "node scripts/check.mjs exits 0 with the slice staged" — Source: STAGE-INPUT Verification.
- Bounds: no camera, media, push or realtime I/O; synthetic data only; no secrets; no deploy, az, gh or eas call; no git remote; no edit under `services/`, `scripts/spikes/`, `infra/` — Source: STAGE-INPUT Bounds (D6).

### Derived Objectives

- A typed, shape-guarded API module so an unknown `kind` or `reaction` value never renders raw — Derived from: research §Codebase (`kind`, `reaction` are untyped strings in `schema.d.ts:1918`).
- The 500-character limit comes from one constant with a drift test against `services/api/cotraining/settings.py:99`, and copy interpolates it — Derived from: research §Codebase (settings, `AGENTS.md` "numbers are never constants in copy").
- No chat text in any query key, mutation key, log, announcement or error string — Derived from: research §Design 9 (SPEC §4, THREAT-MODEL).
- A 404 reads as "not available" without a reason (a block is silent) — Derived from: research §Selected Approach rationale (UX-SPEC 8).
- `/chat` exists only under the `hasPact` guard and every route test keeps rendering it offline — Derived from: research §Codebase (`app/_layout.tsx:48-56`, `CameraLivePill.routes.test.tsx`).

## Root Cause and Fix

N/A - change: a new screen, not a defect.

## Context

### Files this plan touches

Added (all under `apps/mobile/`):

- `app/chat.tsx` — add: route re-export of `features/chat/ChatScreen`.
- `lib/api/chat.ts` — add: `getTimeline`, `sendMessage`, `addReaction`, `asTimelinePage`, `asTimelineItem`, `chatErrorKind`, `REACTION_CODES`.
- `lib/api/chat.test.ts` — add: tests of the API module.
- `features/chat/rules.ts` — add: `CHAT_MESSAGE_MAX_CHARS`, `CHAT_PAGE_LIMIT`, `sendableText`.
- `features/chat/rules.test.ts` — add: drift test against `settings.py` and the copy scan of the `chat` namespace.
- `features/chat/view.ts` — add: pure thread view (messages, reactions grouped by `ref_id`, my reactions, removed body, unknown kinds skipped).
- `features/chat/view.test.ts` — add: tests of the view.
- `features/chat/queries.ts` — add: `chatKey`, `useChatThread`, `useSendMessage`, `useAddReaction`.
- `features/chat/queries.test.tsx` — add: tests of the hooks (keys, invalidation, no refetch interval, retry rule, no text in caches).
- `features/chat/Bubble.tsx` — add: one message bubble with its reaction keys and its sending/failed state.
- `features/chat/Composer.tsx` — add: the labelled text field, characters left and Send.
- `features/chat/ChatScreen.tsx` — add: screen 16.
- `features/chat/ChatScreen.test.tsx` — add: screen tests, a11y and negative controls (covers Bubble and Composer).
- `features/chat/ChatLink.tsx` — add: the Today entry (`TextLink` to `/chat`).
- `features/chat/ChatLink.test.tsx` — add: tests of the entry.
- `features/chat/no-realtime.test.ts` — add: source scan of `features/chat/` and `lib/api/chat.ts` for timers, polling and realtime.

Modified:

- `app/_layout.tsx` — modify: `<Stack.Screen name="chat" />` in the `hasPact` group and the doc comment's guarded-route list.
- `features/today/TodayScreen.tsx` — modify: mount `ChatLink`.
- `features/today/TodayScreen.test.tsx` — modify: the link's presence and absence, and still one primary key (AC-8.3).
- `features/pact/routes.test.tsx` — modify: `/chat` in the guarded-routes table and a no-pact case.
- `components/CameraLivePill.routes.test.tsx` — modify: mock `lib/api/chat` and seed it.
- `lib/i18n/en.ts` — modify: the `chat` namespace.
- `lib/i18n/da.ts` — modify: the `chat` namespace, marked for David's read.
- `lib/testing/fixtures.ts` — modify: `timelineMessage`, `timelineReaction`, `timelinePage` factories.
- `docs/DECISIONS.md` — modify: `## W13a decisions (slice wp4b-mobile-chat, 2026-12-31)` before `## David's decisions`.
- `apps/mobile/AGENTS.md` — modify: Overview sentence, layout rows (`app/`, `features/chat/`, `lib/api/`), one Conventions bullet on the chat.

Read-only references:

- `packages/contracts/src/schema.d.ts` (`:777`, `:799`, `:1113`, `:1771`, `:1918`) — the generated types; not regenerated.
- `services/api/cotraining/settings.py:99` — read by the drift test only.
- `features/streak/StreakScreen.tsx`, `features/streak/queries.ts`, `features/streak/rules.test.ts`, `lib/api/stats.ts`, `lib/api/report.ts`, `lib/api/http.ts`, `features/report/ReportPanel.tsx`, `features/report/BlockPanel.tsx`, `features/report/queries.ts`, `features/pact/PactProfileScreen.tsx`, `features/pact/queries.ts`, `features/pact/Skeleton.tsx`, `features/auth/ui.tsx`, `components/ScreenHeader.tsx`, `components/announce.ts`, `lib/testing/a11y.ts`, `lib/tokens/tokens.contrast.test.ts`, `lib/theme.ts`, `lib/i18n/catalogues.test.ts` — patterns mirrored.

### Standards to follow

- `CLAUDE.md` (worktree) — commands, bounds, `node scripts/check.mjs` as the verification.
- `AGENTS.md` (worktree root) and `apps/mobile/AGENTS.md` Conventions — API types from contracts; every string in both catalogues; routes only re-export; tokens only; `Modal` only in `LiveAwareModal`; no `Animated` outside `components/streak-motion.tsx`; label and role on every control; `minHeight: MIN_TARGET` (44), never `hitSlop`; no `numberOfLines`, `allowFontScaling={false}`, `maxFontSizeMultiplier`, `adjustsFontSizeToFit`; a section title is a `header`; one `progressbar` per loading row; `checkEachTest()` in each `describe`; `a11y.refreshed` only after a user-pressed Retry.
- `docs/DECISIONS.md` W7 wp8-copy-catalogue decisions 1-3 (`:533-541`) — catalogue rules; template keys for reaction labels.
- Synthetic fixtures through `lib/testing/fixtures.ts`; credential-shaped values via `opaque()`.

### External dependencies

- `@tanstack/react-query` `^5.108.9` (installed version confirmed in Step 1.1) — `useInfiniteQuery`, `useMutation`; already a dependency.
- `react-native` `0.88.2` — `RefreshControl`, `ScrollView`, `TextInput` (core; no new dependency).
- No new dependency of any kind.

## Adjacent Code

- `features/report/ReportPanel.tsx`, `features/report/BlockPanel.tsx` — mounted as they are, with `targetKind="profile"`; not changed. Their Done path (`useLeaveBlockedPact`, `features/report/queries.ts:34-39`) drops the pact and so the `/chat` route; nothing new is needed.
- `features/pact/PactProfileScreen.tsx:252-256` — the existing safety group stays; the chat's group is a second mount of the same panels, not a move.
- `features/pact/queries.ts:79-86` `sides()` — read to find the partner and `alone`; not changed.
- `lib/api/http.ts:30-60` `ApiError`, `errorFor` — read by `chatErrorKind`; not changed.
- `lib/query-client.ts:6` — default client, no focus wiring; not changed (adding focus refetch would be a live-update path).
- `features/streak/queries.ts` `statsKey` — the chat does not invalidate stats; a message is not a verdict.
- `app/_layout.tsx` `useForgetOnSignOut` — already clears the whole query cache on sign-out, so chat pages leave with it; not changed.
- `services/api/cotraining/http/chat.py` — the API; read only, never edited (bounds).

## Simplest Version Considered

The smallest version is one `useQuery` of the newest page, a text field and Send, no reactions, and a Today link (research Alternative A). It fails the task: reactions are named in the task, and since reaction items share the 50-item page, a short chat would hide its start with no way back. This plan adds the cursor (one `useInfiniteQuery` with an "Earlier messages" key), the four reactions, the failed-send list in component state, and the report and block group. It adds no polling, no drawn reaction marks (words in labelled keys, research Alternative E), and no per-message report key (the API cannot target a message).

## Implementation Checklist

### [ ] Phase 1: Install and confirm the toolchain

<!-- parallelizable: false -->

- [ ] Step 1.1: Install per `CLAUDE.md` Commands and confirm the library versions at the worktree root (`C:/dev/af-wt/wp4b-mobile-chat`)
  - Why: research §External (no `node_modules` in the checkout; `useInfiniteQuery` and `RefreshControl` confirmed by installed version)
  - Success: `npm ci` and `uv sync --project services/api` exit 0; `npm ls @tanstack/react-query -w @cotraining/mobile` prints a 5.x version; `git status --short` shows no lockfile change
  - Validation: `npm ci && uv sync --project services/api && npm ls @tanstack/react-query -w @cotraining/mobile && git status --short package-lock.json`
- [ ] Step 1.2: Record the baseline: `npm test -w @cotraining/mobile` before any edit, and note the pass count in the changes log
  - Why: characterisation before behaviour changes (CLAUDE.md non-negotiable 2); the route tests and Today tests are existing behaviour the slice must keep
  - Success: the suite exits 0 on the untouched tree (if not, stop and record it as pre-existing)
  - Validation: `npm test -w @cotraining/mobile`

### [ ] Phase 2: Rules, fixtures and the API module

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `features/chat/rules.ts`: `CHAT_MESSAGE_MAX_CHARS = 500`, `CHAT_PAGE_LIMIT = 50`, and `sendableText(raw: string): string | null` (trims; `null` when empty after trim or longer than the maximum, measured as the API does, by `String.length` of the trimmed text)
  - Why: research §Codebase (`settings.py:99`, `http/chat.py:14` strips and refuses empty), §Design 3
  - Success: the file exports the three names; no other file holds the literal 500
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.2: Add `features/chat/rules.test.ts` mirroring `features/streak/rules.test.ts:1-20`: read `services/api/cotraining/settings.py` with `\r\n` folded, match `^\s+chat_message_max_chars: int = (\d+)`, expect `CHAT_MESSAGE_MAX_CHARS`; `sendableText` cases (empty, spaces only, 500 chars passes, 501 fails, surrounding spaces trimmed); and a scan of `en.chat` and `da.chat` values for any digit and for the banned words "capture", "media", "content" (and Danish "medie", "indhold"), as the checkin and rescue rules tests do
  - Why: research §Codebase (drift-test pattern), §Design 8 (no digit, banned vocabulary, UX-SPEC 11)
  - Success: the test passes; changing the constant to 499 makes it fail (negative control, run once and restored with `git checkout --` or by re-editing)
  - Validation: `npm test -w @cotraining/mobile -- features/chat/rules.test.ts`
- [ ] Step 2.3: Add to `lib/testing/fixtures.ts`: `timelineMessage(overrides)`, `timelineReaction(overrides)` (kind `reaction`, `ref_id`, `reaction`, `body: null`) and `timelinePage(items, {older, newer})`, typed from `components['schemas']['TimelineItemResponse']` and `['TimelinePageResponse']`, with synthetic UUIDs in the file's `0000...-7000-8000-` style and cursors via `opaque()`, and synthetic message text only (for example "Run at seven?")
  - Why: research §Conventions Observed (fixtures are synthetic and built here)
  - Success: the factories typecheck against the contracts types
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.4: Add `lib/api/chat.ts` mirroring `lib/api/stats.ts` and `lib/api/report.ts`: `getTimeline(baseUrl, bearer, pactId, { before?, limit? })` (GET `/v1/pacts/{pact_id}/timeline`, query built with `URLSearchParams`, never `after`), `sendMessage(baseUrl, bearer, pactId, text)` (POST `/v1/pacts/{pact_id}/timeline/messages`, body `{ text }`), `addReaction(baseUrl, bearer, itemId, reaction)` (POST `/v1/timeline/{item_id}/reactions`, body `{ reaction }`); `REACTION_CODES` as a readonly tuple typed `ReactionCode[]` from contracts with a compile-time exhaustiveness check; `asTimelinePage` and `asTimelineItem` shape guards that throw a `shape` error on a missing field, and keep an item whose `kind` is unknown as `{ kind: 'other' }` without its body so the view can skip it; `chatErrorKind(err)` returning `'not-found' | 'closed' | 'invalid' | 'network' | 'unavailable' | 'shape' | 'other'` (409 with `ApiError.code === 'chat_closed'` is `closed`). No error message or thrown value carries message text
  - Why: research §Codebase (`schema.d.ts`, `lib/api/http.ts:30-60`), §Design 1, 3, 5
  - Success: the module typechecks; no `after` parameter exists in it
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.5: Add `lib/api/chat.test.ts`: each call's URL, method, bearer header and body against a mocked `fetch` with `BASE`; `limit` and `before` encoded; a page with an unknown `kind` and an unknown `reaction` code parses (unknown kept as `other`, its body dropped); a missing `items` throws `shape`; `chatErrorKind` for 404, 409 `chat_closed`, 422, 503, a network `TypeError`; a thrown error's `message` never contains the sent text (negative control)
  - Why: research §Design 10 (b), §Design 9
  - Success: the test passes
  - Validation: `npm test -w @cotraining/mobile -- lib/api/chat.test.ts`

### [ ] Phase 3: The thread view and the queries

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `features/chat/view.ts`, pure: `threadView(pages, meId)` takes the infinite query's pages (newest page first), returns messages oldest first in server order, each `{ id, mine, authorId, body: string | null, createdAt, reactions: Record<ReactionCode, number>, myReactions: Set<ReactionCode> }`; reaction items are folded onto their message by `ref_id` (a reaction whose message is not loaded is dropped, never shown as a bubble); `other` kinds are skipped; a duplicate item id across pages is kept once. No clock read; no time text in this slice
  - Why: research §Design 1, 4, 5 (removed body), §Codebase (`kind` untyped)
  - Success: the function is deterministic and imports nothing from React
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.2: Add `features/chat/view.test.ts`: order across two pages; reactions counted per code and `myReactions` for `meId`; a reaction on an unloaded message is dropped; an `other` item is skipped and its id never appears; `body: null` stays `null` (rendered as removed by the screen); a duplicate id appears once; iterating `REACTION_CODES` every code has a count key
  - Why: research §Design 10 (b, h)
  - Success: the test passes
  - Validation: `npm test -w @cotraining/mobile -- features/chat/view.test.ts`
- [ ] Step 3.3: Add `features/chat/queries.ts` mirroring `features/streak/queries.ts`: `chatKey = (pactId) => ['chat', pactId] as const`; `useChatThread(pactId, enabled)` as `useInfiniteQuery` with `initialPageParam: undefined as string | undefined`, `queryFn: ({ pageParam }) => authed((b) => getTimeline(apiBaseUrl(), b, pactId, { before: pageParam, limit: CHAT_PAGE_LIMIT }))`, `getNextPageParam: (p) => p.older ?? undefined`, `refetchOnMount: 'always'`, no `refetchInterval`, `retry` false for `not-found`, `invalid`, `shape`, else `count < 2`; `useSendMessage(pactId)` (`useMutation`, no `mutationKey` holding text, `onSuccess` invalidates `chatKey`); `useAddReaction(pactId)` (`useMutation` with `{ itemId, reaction }`, `onSuccess` invalidates `chatKey`). Header comment states: loaded on open, pull and after a write; no timer, focus or realtime
  - Why: research §Design 1-4
  - Success: the hooks typecheck
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.4: Add `features/chat/queries.test.tsx` (the `features/pact/queries.test.tsx` pattern): the thread fetches page one on mount and `older` on `fetchNextPage`; a successful send and a successful reaction each trigger one refetch; a 404 is not retried; after a send, no query key and no mutation-cache entry's key contains the sent text (inspect `queryClient.getQueryCache().getAll()` keys and `getMutationCache().getAll()` `options.mutationKey`); the query's `options.refetchInterval` is undefined
  - Why: research §Design 1, 2, 9
  - Success: the test passes
  - Validation: `npm test -w @cotraining/mobile -- features/chat/queries.test.tsx`

### [ ] Phase 4: Copy

<!-- parallelizable: false -->

- [ ] Step 4.1: Add a `chat` namespace to `lib/i18n/en.ts`: `title`, `link` (`Chat with {{name}}`), `empty` (`Say something to {{name}}.`), `loadError`, `refreshError`, `offline`, `unavailable` ("This chat isn't available."), `closed` ("This chat has ended. You can still read it."), `earlier`, `sending`, `sent`, `notSent`, `discard`, `removed`, `send`, `composeLabel`, `composePlaceholder`, `charsLeft` (`{{count}} characters left`), `tooLong`, `safetyHeading` (`Reports about {{name}}`), `you`, `reaction.thumbs_up|strong|clap|heart` (words), `reactionKey` (accessible name with `{{reaction}}`, `{{count}}`, `{{name}}`), `reactionsOf` (group label). Retry reuses the root `retry`; the refresh announcement reuses `a11y.refreshed`. No digit in any value
  - Why: research §Design 8, `UX-SPEC.md:151`
  - Success: the catalogue test passes once the keys are used (Phase 5)
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` (after Phase 5)
- [ ] Step 4.2: Add the same keys and placeholders to `lib/i18n/da.ts`, drafted in Danish, with the comment `// W13a wp4b-mobile-chat: drafted unattended, for David's read (UX-SPEC 11).` above the namespace, as at `da.ts:73,449`
  - Why: research §Conventions Observed (copy), task ("new copy is marked for David's read")
  - Success: both catalogues hold the same keys and placeholders
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` (after Phase 5)

### [ ] Phase 5: The screen, its parts and the entry

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `features/chat/Composer.tsx`: `Field` (`features/auth/ui.tsx:67`) with `label={t('chat.composeLabel')}`, `placeholder`, `multiline`, controlled value; a live "characters left" line from `CHAT_MESSAGE_MAX_CHARS - trimmed length` through `t('chat.charsLeft', { count })`, and `t('chat.tooLong')` over the limit; `ActionButton` primary labelled `t('chat.send')`, `disabled` (and `accessibilityState.disabled`) when `sendableText(value) === null` or a send is pending; Send calls `onSend(text)` with the trimmed text and clears the field only on success. Tokens only; `minHeight: MIN_TARGET` on the field
  - Why: research §Design 3, `UX-SPEC.md:29` (Send is the primary key)
  - Success: typechecks; covered in Step 5.5
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.2: Add `features/chat/Bubble.tsx`: a `View` with `accessibilityRole` none and a label `{{name}}: body` built from catalogue strings; plain `Text` for the body (no markdown, no link detection, no `numberOfLines`); `t('chat.removed')` when `body === null`; background `themes.light['you-soft']` for mine and `['partner-soft']` for the partner's, text `ink` (pairs already in `lib/tokens/tokens.contrast.test.ts:36-37`); a row of four reaction keys from `REACTION_CODES`, each a `Pressable` with `accessibilityRole="button"`, `accessibilityLabel={t('chat.reactionKey', ...)}`, `accessibilityState={{ checked, disabled: checked }}`, `minHeight`/`minWidth` `MIN_TARGET`, the word and its count as text; a checked key is disabled (the API has no un-react); a pending bubble shows `t('chat.sending')`; a failed bubble shows `t('chat.notSent')` with secondary `ActionButton`s Retry and Discard. No `Animated`, no `hitSlop`
  - Why: research §Design 4, 5, `DESIGN-SYSTEM.md:61` (sending, failed, sent per bubble), Open Decision 2
  - Success: typechecks; covered in Step 5.5
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.3: Add `features/chat/ChatScreen.tsx` mirroring `features/streak/StreakScreen.tsx:34-110`: `Shell` with `ScreenHeader title={t('chat.title')} underChrome`; the pact and partner from the existing pact query and `sides(pact, me.id)`; a `ScrollView` with `refreshControl={<RefreshControl refreshing={isRefetching && !isFetchingNextPage} onRefresh={() => void refetch()} />}`; states by testID: `chat-loading` (`Skeleton`, one progressbar), `chat-error` (`ErrorText` `loadError` or `offline` by kind, secondary Retry; `useAnnounce(a11y.refreshed)` only after a user-pressed Retry, the `errorUpdatedAt` pattern), `chat-stale` (cached items plus `refreshError` and Retry), `chat-empty` (`empty` with the partner name), `chat-unavailable` (a 404 or `alone`: `unavailable`, no composer, no reason given), `chat-closed` (a 409 `chat_closed` on send, or a `completed` pact: `closed` line replaces the composer, the thread stays readable); `chat-earlier` secondary `ActionButton` `earlier` when `hasNextPage`; the thread from `threadView`; the pending and failed sends in `useState` only (text kept for Retry, never in the query cache, a key or storage), Retry re-posts that text and on success removes the entry, Discard removes it; on a successful send `announce(t('chat.sent'))` (never the body). The safety group `testID="chat-safety"` with a `header` text `safetyHeading`, `ReportPanel targetKind="profile" targetId={partner.user_id} name={partnerName}` whenever a partner id is known, and `BlockPanel pactId={pact.id}` only when the pact status is in `BLOCKABLE` and the state is not unavailable. No per-message Report key
  - Why: research §Design 1-9, §Selected Approach, task (states, report and block entry points)
  - Success: typechecks; covered in Step 5.5
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.4: Add `app/chat.tsx`: the two-line re-export with its comment, as `app/streak.tsx`
  - Why: research §Conventions Observed (routes only re-export)
  - Success: file exists and re-exports `features/chat/ChatScreen`
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.5: Add `features/chat/ChatScreen.test.tsx` with `checkEachTest()` in each `describe`, mocking `lib/api/chat` and the pact and me APIs with fixtures: loading shows one progressbar; empty names the partner; messages render oldest first and a removed body reads `removed`; the composer never sends an empty, whitespace-only or 501-character text (Send disabled, `sendMessage` not called) and sends a 500-character one trimmed (negative control a); an unknown kind is not rendered (b); a 404 shows `chat-unavailable`, no composer, and no text containing "block" in either language (c); there is no per-message Report key and filing a report posts `target_kind: "profile"` with the partner's id (d); a failed send keeps its text with Not sent, Retry posts once more and on success the bubble leaves the failed list, and a send that succeeded is not re-posted (g); a 409 `chat_closed` shows `chat-closed` and hides the composer; a `completed` pact reads history with the closed line; each reaction key has its label for every `REACTION_CODES` entry, a checked key is disabled, pressing an unchecked key calls `addReaction(itemId, code)` (h); pull to refresh calls the timeline again; `a11y.refreshed` is announced after a user-pressed Retry only, not on open or pull (j); the "Earlier messages" key fetches with `before` = `older`; the sent announcement never contains the body; every control has a label and role and a 44 pt area, text scales, the screen has a header (i)
  - Why: research §Design 10 (a-d, g-j)
  - Success: the test passes
  - Validation: `npm test -w @cotraining/mobile -- features/chat/ChatScreen.test.tsx`
- [ ] Step 5.6: Add `features/chat/ChatLink.tsx`: `TextLink href="/chat" label={t('chat.link', { name })} testID="today-chat-link"` shown when the current pact has a partner (`sides(...).partner` present and not `alone`), for statuses pending, active, paused and completed; nothing otherwise. No unread dot
  - Why: research §Design 7, Open Decisions 1 and 7, `TodayScreen.tsx:1-5` (one primary key)
  - Success: typechecks
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.7: Add `features/chat/ChatLink.test.tsx` with `checkEachTest({ header: false })`: shown with a partner and names them; absent when `alone`; it is a link (role `link`) with a 44 pt target
  - Why: research §Design 7
  - Success: the test passes
  - Validation: `npm test -w @cotraining/mobile -- features/chat/ChatLink.test.tsx`
- [ ] Step 5.8: Add `features/chat/no-realtime.test.ts`: read every `.ts`/`.tsx` file under `features/chat/` and `lib/api/chat.ts` (`\r\n` folded, test files excluded), and fail on `setInterval`, `setTimeout`, `refetchInterval`, `AppState`, `focusManager`, `WebSocket`, `EventSource`, `expo-camera`, `expo-image-picker`, `expo-notifications`, `expo-av`, `Animated`, `Modal`, `hitSlop`, `numberOfLines`, the `after` query parameter, or a `/chat-message` report target
  - Why: research §Design 2 (source-reading pattern), task bounds (D6)
  - Success: passes; adding `refetchInterval: 1000` to `queries.ts` makes it fail (negative control e, run once and reverted)
  - Validation: `npm test -w @cotraining/mobile -- features/chat/no-realtime.test.ts`

### [ ] Phase 6: Navigation, guard and route tests

<!-- parallelizable: false -->

- [ ] Step 6.1: Edit `app/_layout.tsx`: add `<Stack.Screen name="chat" />` after `<Stack.Screen name="streak" />` in the `signedIn && hasPact` group (`:48-56`) and add `/chat` (screen 16) to the doc comment's guarded-route list
  - Why: research §Codebase (`app/_layout.tsx:48-56`)
  - Success: the route is declared once, inside the `hasPact` guard
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 6.2: Edit `features/today/TodayScreen.tsx`: import and mount `<ChatLink pact={pact} me={me} />` directly after the `TodayStreak` line (`:239`), before the status lines
  - Why: research §Codebase (`TodayScreen.tsx:239`), Open Decision 1
  - Success: Today renders the link with a partner
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 6.3: Edit `features/today/TodayScreen.test.tsx`: the chat link is present with a partner and absent when alone; Today still has exactly one primary `ActionButton` (AC-8.3)
  - Why: research §Codebase (AC-8.3 header comment)
  - Success: the test passes and the existing Today cases still pass
  - Validation: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx`
- [ ] Step 6.4: Edit `features/pact/routes.test.tsx`: add `/chat` to the guarded-routes table (pattern `:127-128`) and a case that `/chat` does not exist without a pact (pattern `:256-261`), mocking `lib/api/chat` there if the file renders the screen
  - Why: research §Design 10 (f)
  - Success: the test passes; the new rows fail if the `Stack.Screen` is moved out of the guard (negative control, run once and reverted)
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx`
- [ ] Step 6.5: Edit `components/CameraLivePill.routes.test.tsx`: add `jest.mock('../lib/api/chat', ...)` with `jest.requireActual` plus `getTimeline` resolving `timelinePage([])`, `sendMessage` and `addReaction` as `jest.fn()`, and the per-route seed the file uses for `/chat`
  - Why: research §Codebase (`CameraLivePill.routes.test.tsx:11-79` renders every route; an unmocked module reaches `fetch`)
  - Success: the test passes and renders `/chat` without network
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx`

### [ ] Phase 7: Docs

<!-- parallelizable: false -->

- [ ] Step 7.1: Add `## W13a decisions (slice wp4b-mobile-chat, 2026-12-31)` to `docs/DECISIONS.md` directly before `## David's decisions` (`:1092`), numbered items in the style of `:1044`: (1) scope per cotraining-D11, text and reactions only; (2) reading: one infinite query, newest page first, loaded on open, pull and after a write, no timer, focus refetch, `after` cursor or socket; (3) the entry is a Today link (Open Decision 1); (4) reactions are words in labelled 44 pt keys, several codes per member allowed, a given code cannot be taken back (the API has no delete); a reaction on one's own message is allowed because the API allows it (`app/chat/commands.py:136-158`); (5) a 404 or an `alone` pact reads "not available" with no reason (a block is silent); a 409 `chat_closed` or a completed pact reads history with the composer replaced; (6) report targets the partner's profile, no per-message key, follow-up `wp9-report-chat-message`; Block only for `BLOCKABLE` statuses; (7) failed sends live in component state only; Retry after a lost response can duplicate (no idempotency key; accepted residual, API follow-up); (8) no chat text in keys, logs, announcements or errors; (9) no animation in the chat, so reduced motion holds by construction; the pull spinner is the platform's; (10) copy drafted unattended for David's read; (11) the AC-8.9 streak band in the chat header is a follow-up; (12) follow-ups behind the gate (D6): snaps in chat, nudges in chat, system items, replies, unread dot, live updates
  - Why: task ("Add the slice's own DECISIONS section"), research Open Decisions
  - Success: the section exists once, with the heading as a line of its own
  - Validation: `grep -n "^## W13a decisions (slice wp4b-mobile-chat" docs/DECISIONS.md`
- [ ] Step 7.2: Edit `apps/mobile/AGENTS.md`: Overview sentence names screen 16; layout rows for `app/` (`chat.tsx`), `features/chat/` (new row) and `lib/api/` (`chat.ts`); one Conventions bullet: the chat loads on open, pull and after a write, never on a timer or a socket, and never holds message text in a key, log or announcement (`features/chat/no-realtime.test.ts`)
  - Why: CLAUDE.md (docs ship with the code), research §Selected Approach (AGENTS.md rows)
  - Success: the rows exist
  - Validation: `grep -n "features/chat" apps/mobile/AGENTS.md`

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation with the slice staged
  - Commands: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, `npm run check -w @cotraining/contracts`, then `git add -A apps/mobile docs/DECISIONS.md .rpi-tracking` and `node scripts/check.mjs` (exit 0). A jest timeout under load or a `tests/db` failure with XX000 on `ct_owner` is the parallel `wp9-export-chat-messages` run: wait, rerun up to 12 times, and note each retry in the changes log. Staging is not committing; the main session owns commits
- [ ] Step 8.2: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 8.3: For anything beyond minor: stop, document in the changes log, hand back to Review
- [ ] Step 8.4: Confirm the bounds: `git status --short` lists no path under `services/`, `scripts/spikes/`, `infra/`, `packages/`, and no `package.json` or `package-lock.json` change
  - Validation: `git status --short`

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole verification passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification
- The chat tests pass — Command: `npm test -w @cotraining/mobile -- features/chat lib/api/chat.test.ts` — Traces to: research §Design 10
- Route guard and route rendering hold — Command: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx components/CameraLivePill.routes.test.tsx` — Traces to: research §Design 10 (f)
- Both catalogues match and every key is used — Command: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` — Traces to: task (catalogue pattern)
- The 500 limit matches the API — Command: `npm test -w @cotraining/mobile -- features/chat/rules.test.ts` — Traces to: research §Codebase (`settings.py:99`)
- No new dependency, no regenerated client, no forbidden path — Command: `git status --short` (no `package*.json`, `packages/`, `services/`, `scripts/spikes/`, `infra/`) — Traces to: STAGE-INPUT Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The Danish and English `chat.*` copy reads right, especially the empty line without the snap half and the unavailable line without a reason — How to verify: David reads `lib/i18n/da.ts` and `en.ts` `chat` — Traces to: task ("new copy is marked for David's read"), Open Decision 3
- The screen reads right under VoiceOver and at the largest text size on a device — How to verify: David runs the app on a simulator or TestFlight build (not in this slice) — Traces to: task (a11y passes 1 and 2)

## Testing

Characterisation first: Step 1.2 runs the mobile suite on the untouched tree and records the count; the Today, route-guard and every-route tests are the existing behaviour the slice must keep, and they rerun after the edits (Steps 6.3-6.5). The new suites are `lib/api/chat.test.ts`, `features/chat/rules.test.ts`, `view.test.ts`, `queries.test.tsx`, `ChatScreen.test.tsx`, `ChatLink.test.tsx` and `no-realtime.test.ts`, each with `checkEachTest()` where it renders. Negative controls: the drift test fails at 499 (Step 2.2); the source scan fails with a `refetchInterval` (Step 5.8); the route rows fail with the screen outside the guard (Step 6.4); in-test controls (a) empty, whitespace and 501-character text never sent, (b) unknown kind never rendered, (c) a 404 never says "block", (d) no per-message report and the report is a profile report, (g) Retry does not duplicate a success. Each temporary control edit is reverted with `git checkout -- <file>` for a tracked file, or by re-editing a new one, and the revert is checked with `git diff`. No DB test, no API test and no network: all API calls are mocked with synthetic fixtures.

Why it was not caught: N/A - change, not a defect.

## Falsifiable Verification

- The chat never loads on a timer, a focus event or a socket. Fails when: `features/chat/no-realtime.test.ts` reports a match, or `queries.test.tsx` finds `refetchInterval` set.
- The composer never sends empty, whitespace-only or over-limit text. Fails when: `ChatScreen.test.tsx` sees `sendMessage` called for any of them.
- The client limit equals the API's. Fails when: `rules.test.ts` reads a `chat_message_max_chars` other than `CHAT_MESSAGE_MAX_CHARS`.
- A block is never named to the blocked person. Fails when: the 404 case in `ChatScreen.test.tsx` finds "block" (or "blok") in the rendered text.
- The report entry reports the profile and no message carries a Report key. Fails when: `reportUser`/the report call's body has `target_kind` other than `profile`, or a `chat-message-report` testID renders.
- `/chat` exists only with a pact. Fails when: `features/pact/routes.test.tsx` renders the chat screen for a signed-in user with no pact.
- No chat text reaches a key or an announcement. Fails when: `queries.test.tsx` finds the sent text in a query or mutation key, or `ChatScreen.test.tsx` finds it in an `announce` call.
- No new dependency and no forbidden path changed. Fails when: `git status --short` lists `package.json`, `package-lock.json`, or a path under `services/`, `scripts/spikes/`, `infra/` or `packages/`.
- The slice passes the project verification. Fails when: `node scripts/check.mjs` exits non-zero after the allowed retries.

## Bug Class and Guard

N/A - change: no defect class is fixed; the guards it adds (drift test, source scan, route rows) are part of the feature's contract.

## Risks

- Parallel `wp9-export-chat-messages` loads the shared compose Postgres and the machine, so `node scripts/check.mjs` fails on a jest timeout or XX000 on `ct_owner` — Mitigation: wait and rerun up to 12 times, note each retry (task note); the slice adds no DB test.
- `CameraLivePill.routes.test.tsx` or `routes.test.tsx` reaches the network through the new route — Mitigation: Step 6.5 mocks `lib/api/chat`; Step 6.4 mocks it where that file renders screens.
- `RefreshControl` in jest-expo needs the scroll view's `refreshControl` prop invoked by hand — Mitigation: the test calls `onRefresh` from the `RefreshControl` element's props (`UNSAFE_getByType` or the scroll view's `props.refreshControl.props.onRefresh`), never a gesture.
- Retry after a lost response duplicates a message — Mitigation: accepted residual written in DECISIONS (Step 7.1) and Open Decision 5; the fix is an API follow-up.
- A partner's display name in an accessible label is user text — Mitigation: it is already shown in Cast and PactProfile; only the name, never a message body, goes into labels other than the bubble's own.
- The new Danish copy is unread by a native reviewer — Mitigation: marked for David's read; Manual criterion.
- The catalogue test rejects template keys not used by prefix — Mitigation: use `` t(`chat.reaction.${code}`) `` exactly as the W7 rule allows (research §Codebase).

## Open Decisions (resolve before implementing)

Each is decided as recommended for this run (nobody to ask) and recorded in the DECISIONS section; David may overturn any at the plan gate.

- Where the entry lives — Recommended: a `ChatLink` on Today, after the streak chip; AccountBar untouched (research Alternative B). Impact if deferred: none for the build; moving it later is one mount and one test.
- Reaction presentation — Recommended: words in labelled 44 pt keys now; drawn marks are a follow-up; the code list (`thumbs_up`, `strong`, `clap`, `heart`) is the API's proposal for David (`DECISIONS.md:1054`). Impact if deferred: none; the keys swap label for mark without an API change.
- Copy — Recommended: ship the drafted `chat.*` strings marked for David's read; the empty line drops "or send a snap"; the unavailable line gives no reason. Impact if deferred: copy edits only.
- The AC-8.9 streak band in the chat header — Recommended: a follow-up; Today and Streak already show it. Impact if deferred: AC-8.9 stays open for the chat header.
- Retry duplicates (no idempotency key on the API) — Recommended: accept for this slice and record; a nullable `client_id` is an API revision outside this slice. Impact if deferred: a rare duplicate message after a lost response.
- Reaction on one's own message — Decided: allowed, because the API allows it (`services/api/cotraining/app/chat/commands.py:136-158`). Impact if deferred: none.
- Reading an ended pact's chat — Recommended: the link stays for a completed pact and the screen shows the history read-only with the closed line (W12a item 5). Impact if deferred: the alternative hides the link for a completed pact, one condition in `ChatLink`.

## Out of Scope

- Snaps in chat, nudges in chat, system items, replies, unread dot, live updates and realtime — Reason: behind the WP4 gate (D6, cotraining-D11).
- Any polling loop, focus refetch, push, camera, media or socket — Reason: task bounds (D6), cotraining-D11.
- A chat message as a report target — Reason: the API cannot target one (`schema.d.ts:1771`, `DECISIONS.md:1059`); follow-up `wp9-report-chat-message`.
- Regenerating `packages/contracts` — Reason: the chat routes are already generated (`schema.d.ts:777,799,1113`).
- Any edit to `services/`, `scripts/spikes/`, `infra/` — Reason: task bounds.
- A client idempotency key for sends — Reason: an API change; recorded as a follow-up.
- Chat messages in the data export — Reason: `wp9-export-chat-messages`, running in parallel.
- Drawn reaction marks and the AC-8.9 header band — Reason: follow-ups (Open Decisions 2 and 4).
- Device, simulator, EAS or TestFlight runs — Reason: task bounds (no eas call); David runs them.
