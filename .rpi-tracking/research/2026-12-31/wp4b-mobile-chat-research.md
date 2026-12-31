<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4b-mobile-chat | agent: research:wp4b-mobile-chat -->
# Research: wp4b-mobile-chat (screen 16, the private pair chat in the mobile app)

**Commit:** c34951fb5759bfe3067e985c086f80cc5ae60ee6
**Branch:** run/wp4b-mobile-chat
**Repo:** cotraining (worktree C:/dev/af-wt/wp4b-mobile-chat)
**Date:** 2026-12-31

Screen 16 of UX-SPEC (AC-4.14), pulled forward before the WP4 gate by cotraining-D11 as text messages and reactions over the landed HTTP chat API (`wp4b-pair-chat-api`, fc3248e). This research fixes what the API offers, which app patterns the screen must mirror, and the one approach the plan will write. Every `file:line` is at the commit above, in `apps/mobile` unless a path says otherwise. Spec and design files are in the platform repository (`delivery/cotraining/...`). The checkout has no `node_modules`; the implement phase runs `npm ci` and `uv sync --project services/api` (CLAUDE.md Commands). Nothing was installed or run here.

## Scope and Success Criteria

- Scope in: route `/chat` (screen 16) under the `hasPact` guard; a typed API module for the three chat calls; TanStack Query hooks; the screen with empty, loading, error, offline, closed/blocked and message-failed states; text send with a 500-character limit; the four closed reactions; pull to refresh; a Report entry (the partner's profile) beside the existing Block panel; a navigation entry; da and en copy; tests; the slice's DECISIONS section; the AGENTS.md rows.
- Scope out (D6, D11): chat snaps, nudges in chat, system items, replies, realtime or any polling loop, push, media, camera, unread dots, a message as a report target (API does not support it), new dependencies, `services/`, `scripts/spikes/`, `infra/`. Contracts are not regenerated (see Evidence: the chat routes are already in `packages/contracts/src/schema.d.ts`).
- Assumptions (nobody to ask; each is also an Open Decision where David may differ):
  - A1. The entry is a link on Today, not the AccountBar and not the live screen (the live screen's chat chip is WP4, behind the gate).
  - A2. Reactions are shown as words in labelled 44 pt keys, not drawn marks, in this slice.
  - A3. The last-loaded page is the newest 50; earlier items load behind an "Earlier messages" key.
  - A4. A failed send stays in the thread in memory only, with Not sent and Retry; nothing is persisted.
- Success criteria for this research:
  - The planner can write every file of the slice, tests included, without re-investigating the API, the guards, the catalogue tests or the a11y helpers.
  - The selected approach cites the existing screen, query, panel and copy patterns it mirrors.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4b-mobile-chat --term wp4b-mobile-chat --term pair-chat --term chat --repo C:/dev/af-wt/wp4b-mobile-chat` (run from the platform) hit only the API slice `wp4b-pair-chat-api` (fc3248e, review log 71619bb) and its tracking files: RELATED, not the same change (it ships routes, not a screen). Other hits are unrelated (wp7 triggers, wp4-session-start-draw dad4878, earlier `chat` word hits). `git ls-files apps/mobile | grep -i chat` lists nothing; `git branch -a --list "*mobile-chat*"` lists only this slice's branch; `git worktree list` shows no other worktree on this change (wp9-export-chat-messages is the export, unrelated).
- Task kind: change - STAGE-INPUT `taskKind`; the slice adds a screen to an existing app on an existing API.
- Premise: CONFIRMED - (1) the chat routes exist and are typed: `packages/contracts/src/schema.d.ts:777` (`getTimeline`), `:799` (`sendMessage`), `:1113` (`addReaction`), operations at `:4005`, `:4059`, `:4945`, and `TimelineItemResponse` at `:1918`; (2) no mobile chat code exists (the grep above, and `apps/mobile/AGENTS.md` layout table lists no `features/chat/`); (3) a report targets `profile` or `session` only: `schema.d.ts:1771` (`ReportTargetKind: "profile" | "session"`) and `docs/DECISIONS.md:1059` (W12a item 12: "A chat message is not yet a report target", follow-up `wp9-report-chat-message`); (4) a block ends the chat with a 404 for both: `docs/DECISIONS.md:1051` (item 4); (5) there is no `RefreshControl`, `refetchInterval` or `FlatList` anywhere in `apps/mobile` (`grep -rn "RefreshControl\|refetchInterval\|FlatList"` returned nothing), so pull to refresh is new to the app, and `lib/query-client.ts:6` is a default `new QueryClient()`.

## Research Questions

1. What exactly does the chat API give the screen (shape, cursor, errors, limits)?
2. How does a block end the chat as seen from each side, and what may the copy say?
3. What can the report entry point report?
4. Where do navigation, the route guard and the camera-pill route test constrain a new route?
5. Which patterns must the screen, hooks, API module, copy, rules mirror and tests follow (a11y, catalogue, tokens, drift tests)?
6. Which loads are allowed (open, pull, after send), and is any polling allowed?
7. Which files does the slice write?

## Selected Approach

**A read-and-send chat screen at `/chat`, on one infinite query of the timeline, with a hand-guarded API module, a Today link as the entry, and the existing ReportPanel (profile) and BlockPanel mounted inline.**

**Rationale:** The API is plain request/response with an opaque cursor, so one `useInfiniteQuery` keyed on the pact id gives "newest page on open", "earlier messages" via `older`, and a full refetch on pull and after send, with no timer (the API's `after` polling form is deliberately left unused: D6 forbids a realtime loop and the spec names no mobile polling interval). The app already has the needed shape in `features/streak` (a read screen with loading, error, offline, empty and Retry), `lib/api/stats.ts` (typed call plus shape guard that refuses an unknown value) and `features/report` (inline panels, no Modal). A 404 from the chat is one state, "the chat is not available", worded without saying why, because a block is silent (UX-SPEC 8, "Mette isn't told why"). Words, not drawn marks, for reactions keep to the closed vocabulary (no emoji, no icon library, `AGENTS.md` Conventions) without inventing four drawn marks the design system does not yet specify.

**Pattern reference:** `features/streak/StreakScreen.tsx:34-110` (Shell, states, Retry and the `a11y.refreshed` announcement), `features/streak/queries.ts:11-19` (authed query, retry rule on not-found), `lib/api/report.ts:18-45` (typed call, `ReportErrorKind`), `features/report/ReportPanel.tsx:46-` (inline panel with `targetKind`, `targetId`, `name`), `features/pact/PactProfileScreen.tsx:252-256` (mount of Report and Block on the partner row).

**Implementation impact (preview, not a plan; every file the slice writes):**

New, under `apps/mobile/`:
- `app/chat.tsx` (route re-export, as `app/streak.tsx`).
- `lib/api/chat.ts` and `lib/api/chat.test.ts`: `getTimeline(baseUrl, bearer, pactId, {before?, limit?})`, `sendMessage`, `addReaction`; shape guards (`asTimelinePage`, `asTimelineItem`); `chatErrorKind` reading 404, 409 `chat_closed` (via `ApiError.code`, `lib/api/http.ts:30`), 422, network, 503.
- `features/chat/ChatScreen.tsx` and `ChatScreen.test.tsx`; `features/chat/ChatLink.tsx` and `ChatLink.test.tsx` (the Today entry); `features/chat/Composer.tsx`, `Bubble.tsx` (if split; each with the screen test covering it); `features/chat/queries.ts` and `queries.test.tsx` (key holds a pact id only; no message text in any key); `features/chat/view.ts` and `view.test.ts` (pure: group reactions onto their message by `ref_id`, my reactions, removed-body rule, order by server order, `now` passed in if a time is shown); `features/chat/rules.ts` and `rules.test.ts` (`CHAT_MESSAGE_MAX_CHARS = 500`, drift test against `services/api/cotraining/settings.py:99`, the pattern of `features/streak/rules.test.ts:1-20`).

Edited:
- `app/_layout.tsx`: add `<Stack.Screen name="chat" />` in the `hasPact` group (`:48-56`) and its doc comment.
- `features/today/TodayScreen.tsx`: mount `ChatLink` near `:239`; `TodayScreen.test.tsx` for the link and for AC-8.3 (still one primary key).
- `features/pact/routes.test.tsx`: add `/chat` to the guarded-routes table (`:127-128` shows the pattern) and a does-not-exist-without-a-pact case (`:256-261` pattern).
- `components/CameraLivePill.routes.test.tsx`: it renders every route under `app/`, so it needs a mock of `lib/api/chat` (the file mocks each API module; see `:44-79`), or the new route reaches the network.
- `lib/i18n/da.ts` and `en.ts`: a `chat` namespace, with the Danish drafted and marked for David's read (the comment pattern at `da.ts:73`, `:449`). `lib/i18n/catalogues.test.ts` needs no edit (it reads the tree).
- `lib/testing/fixtures.ts`: `timelineItem()` and `timelinePage()` factories.
- `docs/DECISIONS.md`: a new `## W13a decisions (slice wp4b-mobile-chat, 2026-12-31)` section (the wave name W13a is the one STAGE-INPUT gives; heading style at `:1044`).
- `apps/mobile/AGENTS.md`: Overview sentence, the layout rows for `app/`, `features/chat/`, `lib/api/` and a Conventions bullet (chat rules below).
- Possibly `packages/contracts`: no change (routes already generated).

## Evidence

### Codebase

- `packages/contracts/openapi.json` (paths `/v1/pacts/{pact_id}/timeline`, `/timeline/messages`, `/v1/timeline/{item_id}/reactions`) and `schema.d.ts:777,799,1113,1918` - the API exists and is generated; no regeneration needed. Shapes: `TimelinePageResponse {items, older, newer}`; `TimelineItemResponse {id, kind, actor_id, created_at, body|null, ref_id|null, reaction|null}`; `kind` is a plain string (the schema does not enumerate it), `reaction` a plain string; `MessageCreate {text 1..500}`; `ReactionCode` enum `thumbs_up | strong | clap | heart`. Because `kind` and `reaction` are untyped strings, the shape guard must refuse or skip an unknown kind (the `isStreakState` pattern, `lib/api/stats.ts:34-37`). Recommendation: render only `message` and `reaction`; skip any other kind silently inside `view.ts`, never as raw text.
- `docs/DECISIONS.md:1048-1060` (W12a, slice wp4b-pair-chat-api): item 3 the chat is writable while the pact is pending, active or paused and both members are current and not blocked, else 409 `chat_closed`; item 4 a block makes both sides 404 (blocker has `left_at`, the blocked person is still a member but the service 404s); item 5 a remaining member reads an ended pact's history; item 6 oldest first, opaque cursor, `before` (older) and `after` (newer), page 50 default and 100 max, 422 `invalid_cursor`, and an accepted residual that an `after` poller can miss a late commit; item 7 reactions closed, one per member, message and code, same again 200 no-op, a new one 201, a reaction on a reaction or unknown item 404; item 8 no text in events; item 10 erasure clears a deleted member's body, so `body` is null for a message whose author was erased; item 13 no client idempotency key (a retry after a lost response posts a duplicate), snaps, nudges in chat, replies and realtime are follow-ups.
- `services/api/cotraining/settings.py:99` - `chat_message_max_chars: int = 500` (SPEC.md:358). The API strips text and refuses empty (`services/api/cotraining/http/chat.py:14`). A number in copy comes from `rules.ts` by interpolation (`AGENTS.md` Conventions; UX-SPEC 11, "numbers are never constants in copy").
- `app/_layout.tsx:48-56` - the `hasPact` stack group; `:20-` its doc comment lists the guarded routes; a block by me ends my pact so `hasPact` falls false and `/chat` ceases to exist for the blocker (AC-8.5 mechanism, `W10 decision 13`). For the blocked person the pact stays, the partner has `left_at` so `sides()` says `alone` (`features/pact/queries.ts:79-86`), and the API answers 404.
- `features/today/TodayScreen.tsx:239` - `{pact.status === 'active' && <TodayStreak pact={pact} />}`; header comment `:1-5` says Today keeps one primary key (AC-8.3). A chat entry must therefore be a link (`TextLink`, `features/auth/ui.tsx:92-100`, 44 pt `linkTarget` at `:185`), as the recap link and the streak chip are, never an `ActionButton` primary.
- `features/profile/AccountBar.tsx:20-24` - Pact, Settings and Profile links live here. The alternative entry (Alternatives, B).
- `features/report/ReportPanel.tsx:46-` and `lib/api/report.ts:16-26` - Report takes `targetKind` (`profile` or `session` only), `targetId`, `name`; reasons `harassment`, `unsafe`, `other`; body is codes and an id, never text (THREAT-MODEL T13). `features/pact/PactProfileScreen.tsx:252-256` mounts `ReportPanel` (profile) and `BlockPanel` (only for statuses pending, active, paused: `BLOCKABLE`, `:41`). The chat entry points mount the same two panels with the partner's `user_id` and `pact.id`. Block then report: `docs/DECISIONS.md:800` (decision 14) and `:895` (W11b) keep Report reachable after a block, because `BlockPanel`'s Done calls `useLeaveBlockedPact` (`features/report/queries.ts:34-39`), which drops the pact and so the route.
- `features/streak/StreakScreen.tsx:34-110` - the read screen pattern: `Shell` with `ScreenHeader underChrome`, `ScrollView`, states by testID, `ErrorText` plus secondary `ActionButton` Retry, `useAnnounce(a11y.refreshed)` only for a Retry the user pressed (`errorUpdatedAt`), `Skeleton` as a labelled progressbar (`features/pact/Skeleton`). `features/streak/queries.ts:11-19` - `authed(...)` query, `retry` skips not-found.
- `lib/api/http.ts:30-33,48-60` - `ApiError.code` carries a 409's string detail; `errorFor` maps 404 to kind `not-found`, 422 to `invalid`, 503 to `unavailable`. `chat_closed` is read from `err.code`.
- `lib/query-client.ts:6` - default client; React Query does not refetch on RN focus unless wired, and nothing wires it (`grep -rn "focusManager|AppState" apps/mobile` finds only `lib/live/live-store.test.ts`, the guard that forbids it). So a `refetchOnMount: 'always'` on the chat query gives "loaded on open", and no timer exists.
- `apps/mobile/AGENTS.md` Conventions (lines 91-114): API types from contracts; every string in both catalogues; routes only re-export; no typed routes; tokens only (`lib/theme.ts`, `lib/tokens`); `Modal` only in `LiveAwareModal` (`components/modal-guard.test.ts`); no `Animated` outside `components/streak-motion.tsx` (`components/motion-guard.test.ts`), so the chat adds no animation at all and reduced motion is satisfied by construction (state it in DECISIONS); accessibility: label and role on every control, `minHeight` `MIN_TARGET` 44 (never `hitSlop`; note `ScreenHeader`'s back uses hitSlop, which is existing), no `numberOfLines`, `allowFontScaling={false}`, `maxFontSizeMultiplier` or `adjustsFontSizeToFit`, a section title is a `header`, a loading row is one `progressbar`, `checkEachTest()` in each `describe` (`lib/testing/a11y.ts:241`), a user-pressed Retry that brings data back says `a11y.refreshed` on iOS.
- `lib/tokens`: chat bubble pairs already exist in the contrast test: `lib/tokens/tokens.contrast.test.ts:36-37` (`ink` on `you-soft`, `ink` on `partner-soft`, "my chat bubble", "partner chat bubble"), so the bubbles use `themes.light['you-soft']` and `['partner-soft']` and need no new pair; any other new text/background pair goes into that test (`AGENTS.md` layout row for `lib/tokens`).
- `lib/i18n/catalogues.test.ts` (W7 wp8-copy-catalogue decisions 1-3, `docs/DECISIONS.md:533-541`) - every key in both languages, same placeholders, every key used by code, no JSX literal outside the catalogue, `ALLOWED` list empty. A reaction code to label map therefore uses template keys (`` t(`chat.reaction.${code}`) ``), which the test accepts by prefix.
- `components/CameraLivePill.routes.test.tsx:11-79` - renders every file under `app/`, seeded per route, with each API module mocked; a new route without a mock reaches `fetch`. `features/pact/routes.test.tsx:127-128,256-261` - the guard cases to copy.
- `features/checkin/rules.test.ts` and `features/streak/rules.test.ts:1-20` - the settings drift test, reading `settings.py` with `\r\n` folded and an `int` default regex; `chat_message_max_chars: int = 500` matches `^\s+name: int = (\d+)`.
- `components/MemberAvatar.tsx`, `components/Cast.tsx` - initials avatars, never photos; a partner name comes from `sides(pact, me.id).partner?.display_name ?? t('today.partner')` (`PactProfileScreen.tsx:229-231`).
- Spec: `SPEC.md:171` (AC-4.14: visible only to members; report and block on every message and snap, AC-9.1; no gallery picker), `:358` (500 chars), `:327` (routes), `:216` (AC-8.9: streak in the chat header; the band is Today's and Streak's today, so out of this slice, see Open Decisions). `design/UX-SPEC.md:105` (route `/chat`), `:151` (states: empty "Say something to Mette, or send a snap." (the snap half is out: see copy), skeleton rows, error "Couldn't load the chat. Retry.", conflict "Not sent. Retry", slow "sending state on the bubble"), `:29` (primary button is Send), `:194` (report sheet reasons are snap-specific; the panel's profile reasons stand), `:229` (screen readers: polite live regions for state changes). `design/DESIGN-SYSTEM.md:61` names `ChatThread`, `Bubble`, `Composer` with "sending, failed, sent per bubble".
- `delivery/cotraining/decisions/2026-12-31-1.md` (cotraining-D11) - text and reactions only, refresh on open and on pull, no live updates, report and block entry points to the existing trust screens; snaps, nudges and live updates stay behind the gate.
- `delivery/cotraining/build/WAVE-PLAN.md:151` - the slice row: "Screen 16, report and block entry points stubbed" (D11 supersedes "stubbed": the panels exist, so they are linked, not stubbed).

### External

- None needed. Expo, React Native and TanStack Query behaviour was read from the installed-package conventions already in the repository; the checkout has no `node_modules`, so `RefreshControl` and `useInfiniteQuery` exist by the SDK 58 and TanStack Query versions in `apps/mobile/package.json` and must be confirmed in the plan's first step with `npm ls @tanstack/react-query` (not verified today, no install). This is a plan-time check, not a claim.

### Conventions Observed

- Typed API module with shape guards and an error-kind function - `lib/api/stats.ts`, `lib/api/report.ts`, `lib/api/checkin.ts`.
- Feature folder with `queries.ts`, a pure `view.ts`, `rules.ts` plus a drift test, screen and tests - `features/streak/*`, `features/checkin/*`.
- Route files only re-export - `app/streak.tsx`.
- Inline panels, never a Modal or sheet - `features/report/*`.
- Copy: namespace in `da.ts` and `en.ts`, new Danish marked "for David's read" in a comment - `lib/i18n/da.ts:73,288,449`.
- Test fixtures are synthetic and built through `lib/testing/fixtures.ts`; credential-shaped values via `opaque()`.
- Every screen test calls `checkEachTest()` inside each `describe`; negative controls are written in the screen test (`StreakScreen.test.tsx`).

## Design of the selected approach (what the plan must settle, all within the evidence)

1. **Reading.** `useInfiniteQuery` on `['chat', pactId]`, `initialPageParam: undefined` (newest page), `getNextPageParam: (p) => p.older ?? undefined`. Pages are stored newest first; the view reverses for display (oldest first, as the server orders). `refetchOnMount: 'always'`; pull to refresh calls `refetch()` through `RefreshControl` on the `ScrollView` (core RN, no dependency); after a send, invalidate. `enabled` only with a pact that has a partner and is not terminal for writing. Retry rule: no retry on a not-found (the `streak/queries.ts:16-18` pattern) and none on a 422.
2. **No polling, no listener.** No `refetchInterval`, no `setInterval`, no `AppState`, no `focusManager` wiring. A test asserts the source holds none of them (the `lib/live` source-reading pattern named in `AGENTS.md` Boundaries). A `chat.title` header gives the screen its `header` element.
3. **Sending.** `useMutation` with `authed`; the text is trimmed by the screen to the same rule as the API (non-empty after trim, at most `CHAT_MESSAGE_MAX_CHARS`); Send is disabled while empty or over the limit; the screen counts characters left without a literal number in copy. A pending send shows as a bubble with a sending state; a failed one stays in a component-state list (never in the query cache, never in a key, never in storage; chat contents are the data class that may not pass through AI or analytics, SPEC section 4 and THREAT-MODEL) with "Not sent. Retry" and a Discard. Retry posts again; because the API has no idempotency key (item 13 above), a retry after a lost response can duplicate: say so in DECISIONS as an accepted residual and an Open Decision (it is an API follow-up, out of this slice's files).
4. **Reactions.** Each message offers four 44 pt keys (Thumbs up, Strong, Clap, Heart), labelled with the message's author in the accessible name; the counts per code come from reaction items by `ref_id`; my reaction is shown as a checked state (`accessibilityState={{checked}}`); pressing the same code again is a no-op (200), so a checked key is disabled rather than toggling (no un-react exists in the API). A reaction goes through `addReaction`; the answer (200 or 201) invalidates the thread. A reaction on my own message is allowed by the API per item 7 (only "reaction on a reaction or unknown item 404"); the plan confirms in `services/api/tests/http` and does not forbid it unless the API does. Reaction rows are never listed as thread bubbles.
5. **States.** loading (skeleton, one progressbar), empty ("Say something to {{name}}." without the snap half, a new string marked for David), error with Retry, offline (network kind, its own line), unavailable (404 or `alone`: "This chat isn't available." with no reason and no composer; Today stays reachable), closed (409 `chat_closed` on send: the composer is replaced by a line "This chat has ended. You can still read it." for a terminal pact, per item 5), removed message (`body` null: "Message removed"), not sent (per message), stale-with-error (an error over cached items keeps the thread and shows "Couldn't refresh. Retry." as Today does). Messages are rendered as plain `Text` (no markdown, no link detection; chat text is user input, THREAT-MODEL T19).
6. **Block, report.** The header area holds the safety group `testID="chat-safety"`, as `pact-profile-safety`: `ReportPanel targetKind="profile" targetId={partner.user_id}` and `BlockPanel pactId` (only for `BLOCKABLE` statuses). After a block the panel's Done leaves the route (the pact drops and `hasPact` removes `/chat`). No per-message report key: the API cannot report a message (`DECISIONS.md:1059`), and a key that files a profile report from a message would mislead; the safety group states "Reports about {{name}}" so the target is the person. The named follow-up `wp9-report-chat-message` adds the per-message key.
7. **Navigation.** `ChatLink` (a `TextLink` to `/chat`) on Today, shown with a pact that has a partner, in statuses pending, active, paused (when the API lets members write; for a completed pact, read-only history stays reachable as a link too, since item 5 allows reading, but `currentPact` returns completed pacts only when nothing is running, so the plan keeps this simple: show for any current pact with a partner). The name of the link says the partner ("Chat with Mette"); no unread dot (no unread API; UX-SPEC's unread dot is a follow-up behind realtime).
8. **Copy.** One `chat` namespace: title, empty, loadError, offline, unavailable, closed, sending, notSent, retry (reuse root `retry`), discard, removed, send, compose label and placeholder (placeholder is a catalogue string), charsLeft (`{{count}}`), refreshError, reaction.{thumbs_up,strong,clap,heart}, reactionCount, safety heading, earlier, refreshed. No digit and no banned word in the copy (the checkin and rescue rules tests scan their namespaces; the plan adds the same scan for `chat` in `features/chat/rules.test.ts`). Danish drafted unattended and marked "for David's read". Banned vocabulary from UX-SPEC 11: never "capture", "media", "content".
9. **Privacy.** No chat text in any query key, log, announcement for a received message (announce the state "Sent", never the body), or error string; the test inspects the query cache keys and the mutation cache (the `features/pact/queries.test.tsx` pattern named in `AGENTS.md`). Sign-out already clears the cache (`app/_layout.tsx` `useForgetOnSignOut`).
10. **Tests (negative controls).** (a) the composer never sends an empty, whitespace-only or 501-character body; (b) an unknown `kind` item is skipped, never rendered raw; (c) a 404 reads as unavailable and never says "blocked"; (d) no per-message Report key exists and the report posts `target_kind: "profile"`; (e) no timer, polling or realtime import in the chat source; (f) `/chat` does not exist without a pact; (g) a failed send keeps its text and offers Retry, and Retry does not duplicate a send that succeeded; (h) each reaction code has its label (iterate `ReactionCode`); (i) a11y: labels, roles, 44 pt, text scales, header; (j) `a11y.refreshed` after a user-pressed Retry only.

## Alternatives Evaluated

### Alternative A: `useQuery` of the newest page only, no paging back

- Summary: one `useQuery`, refetch on open, pull and send; no "Earlier messages".
- Pros: smallest diff; no cursor handling.
- Cons: a thread past 50 items hides its start with no way to read it; a pact of weeks passes 50 items quickly (messages plus reactions count as items, so a short chat does).
- Rejected because: the API's cursor exists to page back (`DECISIONS.md:1053`), and reactions share the item count, so the cap bites early.

### Alternative B: The chat entry in the AccountBar (`features/profile/AccountBar.tsx:20-24`)

- Summary: add a Chat link next to Pact, Settings and Profile.
- Pros: visible on every screen; one line.
- Cons: the bar is account chrome (profile, settings), not a pact surface; it would show on the invite and settings routes, and its test surface (every route test renders the bar) grows; AC-8.9 and UX-SPEC place the chat chip on the live and Today surfaces.
- Rejected because: Today is where the partner is on screen (UX-SPEC 1); an entry there matches the spec's chip location better and keeps the AccountBar untouched. David may prefer the bar (Open Decision 1).

### Alternative C: Polling with the API's `after` cursor on a timer

- Summary: refetch `newer` every N seconds while the screen is open.
- Pros: near-live feel without a socket.
- Cons: D11 and D6 name "no live updates"; the spec states no mobile interval; the API's residual (a late commit missed by an `after` poller, `DECISIONS.md:1053`) means polling would also lose items.
- Rejected because: cotraining-D11 forbids it.

### Alternative D: A per-message Report key that files a profile report

- Summary: put Report on each bubble but send `target_kind: "profile"`.
- Pros: matches AC-9.1's "report on every message" visually.
- Cons: misleads (the admin sees a profile report, not the message); the message text is not in the report; the API cannot do better until `wp9-report-chat-message`.
- Rejected because: `DECISIONS.md:1059`; the task says the entry reports the profile when messages are not targets.

### Alternative E: Drawn marks for reactions

- Summary: four drawn View marks for thumbs up, strong, clap, heart.
- Pros: closer to the prototype's tone; the API comment says "drawn marks in the app".
- Cons: four new drawn marks need an art decision (the closed mark vocabulary is the lens, chevron and band marks, `AGENTS.md` Conventions); a hand-drawn heart or hand from Views is hard to make legible at 44 pt and needs motion-free design review.
- Rejected because: out of proportion for a before-the-gate slice; words satisfy a11y and the vocabulary rule. A follow-up can swap the label for a mark without changing the API module.

## Open Decisions for the User

1. Where the entry lives - recommended: a link on Today (`ChatLink`). Options: Today link; AccountBar; both. The live screen's chip is WP4.
2. Reaction presentation - recommended: words in labelled keys now; drawn marks later. Also the reaction list itself (`thumbs_up`, `strong`, `clap`, `heart`) is the API's proposal for David (`DECISIONS.md:1054`, item 7).
3. Copy - all new `chat.*` strings, Danish and English, are drafted for David's read (UX-SPEC 11). Specifically the empty line without "or send a snap" and the unavailable line that gives no reason after a block.
4. The streak band in the chat header (AC-8.9, `SPEC.md:216`) - recommended: leave to a follow-up, because it needs the stats read on this screen and the spec's header composition is not drawn for the mobile build; Today and Streak already show it.
5. Retry duplicates - the API has no idempotency key (`DECISIONS.md:1060`), so Retry after a lost response may post twice. Recommended: accept for the slice and record it; the fix (a nullable `client_id`) is an API revision outside this slice's files.
6. A reaction on one's own message - follow whatever the API allows; confirm in the plan from `services/api/tests/http` (not read here).
7. Reading an ended pact's chat - the API allows a remaining member to read (item 5); recommended: the screen shows the history read-only with the closed line. The alternative is to hide the link for a completed pact.

## Potential Next Research

- `wp9-report-chat-message` - per-message report target; Reason: AC-9.1 for messages stays open until then (`DECISIONS.md:1059`).
- Chat snaps, nudges in chat, system items, replies, unread dot and realtime (`chat.item`) - Reason: behind the WP4 gate (D6, D11, `ARCHITECTURE.md:163`).
- Chat messages in the data export - Reason: AC-9.3, "must land before any real user" (`DECISIONS.md:1060`); runs in `wp9-export-chat-messages`.
- A client idempotency key on `POST .../timeline/messages` - Reason: duplicate on retry (above).
- Verification note for the plan: install (`npm ci`, `uv sync --project services/api`), then `node scripts/check.mjs` exits 0 with the slice staged (STAGE-INPUT). The shared compose Postgres may be in use by `wp9-export-chat-messages`; this slice touches no DB test, so a `tests/db` failure with XX000 on `ct_owner` is the other run: wait and rerun up to 12 times, noting each retry.
