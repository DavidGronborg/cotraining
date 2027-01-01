<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: plan:wp4-mobile-live-client -->
# Implementation Plan: wp4-mobile-live-client (mobile live socket client, partner live view, screen 15)

**Research:** `.rpi-tracking/research/2027-01-01/wp4-mobile-live-client-research.md`
**Date:** 2027-01-01
**Task kind:** new - the client and screen 15 do not exist; the server channel `/v1/live` (wp4-live-channel, 2dd20be) does
Recurrence verdict: DOWN - the class "a realtime client that leaks its token or trusts a hint over REST" goes down because a source guard test plus fake-socket tests pin first-frame auth, no token in logs and REST resync after every reconnect

Worktree: `C:/dev/af-wt/wp4-mobile-live-client` (repo cotraining, branch `run/wp4-mobile-live-client`, base bf2f5fb). All paths below are relative to it. The research's start gates are all non-blocking (already shipped: NO; task kind: new; premise: N/A). Unattended run: every open decision below carries a recommendation that Implement follows; none blocks.

## Overview

Add `apps/mobile/features/live`: an injected-socket `LiveClient` for `/v1/live`, a `useLive` hook that turns frames into TanStack Query invalidations, and the partner live view `/partner` (screen 15) showing the partner's session state with a named seam for snaps, wired under the `signedIn && hasPact` guard, with da and en copy, tests on a fake socket, and the docs.

## Objectives

### User Requirements

- "Build apps/mobile features/live: the WebSocket client (first-frame auth with the access token, subscribe per pact, reconnect with backoff and resync, close on sign-out, no token in logs)" — Source: STAGE-INPUT task
- "the partner live view and screen 15 as SPEC and the design artefacts define it, wired into the routes under the existing guards" — Source: STAGE-INPUT task; UX-SPEC.md:104,150; AC-4.13 (SPEC.md:170)
- "da and en copy in the catalogue (new copy marked for David's read)" — Source: STAGE-INPUT task
- "tests with a fake socket (no network)" — Source: STAGE-INPUT task
- "Snap images are NOT shown yet ... show the session state only and leave a named seam for snaps" — Source: STAGE-INPUT task
- "Record the slice's decisions in its own DECISIONS section" — Source: STAGE-INPUT task
- Bounds: edit only `apps/mobile` and docs; no new dependency; no migration; synthetic data only; no secrets; no deploy, az, gh, eas or git remote — Source: STAGE-INPUT task
- "node scripts/check.mjs exits 0 with the slice staged" — Source: STAGE-INPUT task (Verification)

### Derived Objectives

- Speak the server's flat frame shape exactly (client frames `auth`, `ping`, `subscribe`, `unsubscribe`; server frames `ready`, `pong`, `session.state`, `unsubscribed`, `resync`, `error`) and accept only those keys — Derived from: research §Evidence "Protocol" (services/api/AGENTS.md:128-130), open decision 1
- Heartbeat `ping` every 25 s so the server's 75 s idle close (4408) never fires on a healthy socket, and stay under 20 frames per 10 s — Derived from: research §Evidence (settings.py:125,206-210; AGENTS.md:134-136)
- Handle close codes: 4401 re-auth through `useSession.authed` once then `closed`; 4409 evicted and 1008/1009 go to `closed` without a retry loop; 4408, 1013, 1006 and any other code reconnect with jittered backoff — Derived from: research §Evidence close codes, open decision 4
- REST stays the truth: on `ready` after a reconnect, on `resync`, and on every `session.state`, invalidate `currentWeekKey(pactId)` and `sessionKey(sessionId)` — Derived from: research §Selected Approach (services/api/AGENTS.md:126)
- The token is fetched only through `useSession.authed`, never from the token store, and never written to a log, a URL or a query — Derived from: research §Evidence "App rules" (apps/mobile/AGENTS.md Conventions; `lib/auth/session.ts:101,177`)
- Socket code stays out of `lib/live/`, `features/chat/`, `features/verify/` (their guards forbid it) — Derived from: research §Q3, Alternative A
- The connection lives for the partner screen's lifetime only (Alternative C rejected) — Derived from: research §Selected Approach, open decision 2

## Root Cause and Fix

N/A - new work, not a bug fix.

## Context

### Files this plan touches

- `apps/mobile/features/live/frames.ts` — add: client and server frame types, `parseServerFrame` (closed allow-list), `encodeClientFrame`
- `apps/mobile/features/live/frames.test.ts` — add
- `apps/mobile/features/live/url.ts` — add: `liveUrl(base)` from `apiBaseUrl()` (`http`->`ws`, `https`->`wss`, path `/v1/live`)
- `apps/mobile/features/live/url.test.ts` — add
- `apps/mobile/features/live/backoff.ts` — add: `backoffMs(attempt, random)` jittered, capped
- `apps/mobile/features/live/client.ts` — add: `LiveClient`, `SocketFactory`, `LiveStatus`, `Timers` seam
- `apps/mobile/features/live/client.test.ts` — add: fake socket and fake timers
- `apps/mobile/features/live/fake-socket.ts` — add: test helper `FakeSocket` and `fakeFactory` (test-only import; not under `app/`)
- `apps/mobile/features/live/useLive.ts` — add: hook binding client, session status and query invalidation
- `apps/mobile/features/live/useLive.test.tsx` — add
- `apps/mobile/features/live/view.ts` — add: pure `partnerView(week, partnerId, now)` deciding the screen state
- `apps/mobile/features/live/view.test.ts` — add
- `apps/mobile/features/live/snaps.ts` — add: the named snap seam (`PartnerSnapItem` type, `partnerSnaps()` returning `[]`)
- `apps/mobile/features/live/PartnerSnaps.tsx` — add: renders nothing for an empty list (the seam's component)
- `apps/mobile/features/live/PartnerLiveScreen.tsx` — add: screen 15
- `apps/mobile/features/live/PartnerLiveScreen.test.tsx` — add
- `apps/mobile/features/live/LiveLink.tsx` — add: Today's entry link to `/partner`
- `apps/mobile/features/live/LiveLink.test.tsx` — add
- `apps/mobile/features/live/source-guard.test.ts` — add: source guard for `features/live`
- `apps/mobile/app/partner.tsx` — add: re-export only
- `apps/mobile/app/_layout.tsx` — modify: `<Stack.Screen name="partner" />` in the `signedIn && hasPact` group (lines 51-61)
- `apps/mobile/features/today/TodayScreen.tsx` — modify: render `<LiveLink pact={pact} me={me} />` beside `ChatLink` (line 242); header comment line 4 names it
- `apps/mobile/features/today/TodayScreen.test.tsx` — modify only if an existing test counts the links (read first; add one case that the link shows with a partner)
- `apps/mobile/lib/i18n/da.ts` — modify: new `live` group, marked "drafted unattended, for David's read (UX-SPEC 11)" as at da.ts:580
- `apps/mobile/lib/i18n/en.ts` — modify: the same keys (en.ts:576 convention)
- `apps/mobile/AGENTS.md` — modify: Boundaries (where socket code may live) and Conventions (the live client)
- `docs/DECISIONS.md` — modify: new `## W16b decisions (slice wp4-mobile-live-client, 2027-01-01)` before `## David's decisions` (line 1249)
- Read-only references: `services/api/AGENTS.md:124-141`, `services/api/cotraining/settings.py:125,206-210`, `apps/mobile/lib/auth/session.ts:96-101,176-184`, `apps/mobile/lib/api/config.ts:12`, `apps/mobile/lib/api/http.ts:49,57`, `apps/mobile/features/pact/queries.ts:80,110`, `apps/mobile/features/plan/queries.ts:23,34`, `apps/mobile/features/checkin/queries.ts:27,30`, `apps/mobile/features/chat/ChatLink.tsx`, `apps/mobile/features/chat/no-realtime.test.ts`, `apps/mobile/features/verify/snaps.ts`, `apps/mobile/components/announce.ts`, `apps/mobile/lib/i18n/catalogues.test.ts`, `apps/mobile/components/CameraLivePill.routes.test.tsx` (renders every `app/` route file), `delivery/cotraining/design/UX-SPEC.md` (platform repo) rows 9, 15

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` at the worktree root — verification is `node scripts/check.mjs`; install is `npm ci` (plus `uv sync --project services/api` for the python leg of the chain)
- `apps/mobile/AGENTS.md` Boundaries and Conventions — `useSession.authed` is the only bearer path; no URL literal in a component; route files only re-export; every control a label, role and `MIN_TARGET`; no `numberOfLines`, `hitSlop`, `Modal`; no `Animated` unless `useReduceMotionSetting()` is false (this plan uses no animation); announcements only through `components/announce.ts`; avatars are initials
- `services/api/AGENTS.md` "Live channel" — the wire contract; never log a token, a frame's text or a payload's text
- Source guards fold `\r\n` and drop comments before matching (`features/chat/no-realtime.test.ts:18-24`)
- Slice decisions go in a dated `docs/DECISIONS.md` section (`docs/DECISIONS.md:1225` W14e as the model)

### External dependencies

- React Native's global `WebSocket` (runtime-provided; no package added). Only `onopen`, `onmessage`, `onclose`, `onerror`, `send`, `close`, `readyState` are used; tests fake them through `SocketFactory`. Not checked against external docs (research §External).
- TanStack Query, expo-router, react-i18next, zustand (`useSession`): already dependencies of `apps/mobile`.

## Adjacent Code

- `apps/mobile/lib/live/live-store.ts:1-5` — the camera live store, state only and guarded for network and timer code; unchanged, and the client does not import it.
- `apps/mobile/features/chat/no-realtime.test.ts:29` and `features/verify/SnapSet.test.tsx:221` — forbid `WebSocket` in their files; unchanged, `features/live` is outside both scans.
- `apps/mobile/features/checkin/queries.ts:27` `sessionKey` and `features/plan/queries.ts:23` `currentWeekKey` — the query keys the hook invalidates; unchanged, imported.
- `apps/mobile/features/session/` (camera session screens 7-10, 14) — the owner's side of a live session; unchanged. A frame for my own session is not this slice's concern (the camera flow reads REST itself).
- `apps/mobile/features/capture/` — owned by the parallel slice wp4-dual-capture-module; not read or written here.
- `apps/mobile/app/_layout.tsx:51-61` — the guard group gets one line; no other guard changes.

## Simplest Version Considered

The smallest version is a screen that opens a `WebSocket`, sends `auth`, subscribes to the pact and refetches the week on any frame, with no reconnect. It fails the task's explicit requirements (reconnect with backoff and resync, close on sign-out) and the server's 15-minute token expiry (4401 at `exp`) would leave the screen silently stale. This plan adds: a pure transport with injected socket and timers (so the reconnect and close-code paths are testable without network), a frame allow-list (the channel is outside OpenAPI, so this is the one wire-type pin), a heartbeat (the server closes idle sockets at 75 s), and a pure `partnerView` so the screen's states are unit-tested. It does not add a root provider, moment frames or snaps.

## Implementation Checklist

### [ ] Phase 0: Setup and characterisation

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per CLAUDE.md at the worktree root: `npm ci` and `uv sync --project services/api`
  - Why: CLAUDE.md Commands; STAGE-INPUT "install what CLAUDE.md says"
  - Success: both exit 0
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 0.2: Run the mobile leg before any edit and record its counts in the changes log (the baseline the slice must keep green)
  - Why: characterisation before code (CLAUDE.md non-negotiable 2); the route render test and `catalogues.test.ts` must stay green after the additions
  - Success: mobile lint, typecheck and jest pass on bf2f5fb; counts noted
  - Validation: `npm run lint -w apps/mobile && npm run typecheck -w apps/mobile && npm test -w apps/mobile` (take the exact workspace script names from `apps/mobile/package.json`; if they differ, use those and note it)

### [ ] Phase 1: Transport (pure, no React)

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `apps/mobile/features/live/frames.ts`: types `ClientFrame` (`auth {token}`, `ping`, `subscribe {pact_id}|{session_id}`, `unsubscribe` same) and `ServerFrame` (`ready`, `pong`, `session.state {session_id, pact_id, status}`, `unsubscribed {topic}`, `resync`, `error {code: 'not_found'|'limit'}`); `parseServerFrame(text): ServerFrame | null` that `JSON.parse`s in a try, requires `type` in the allow-list and exactly that type's keys with string values, and returns `null` otherwise; `encodeClientFrame(f): string`. A header comment cites `services/api/AGENTS.md` "Live channel" and says the channel is outside OpenAPI (open decision 1).
  - Why: research §Evidence Protocol; open decision 1; Alternative D rejected
  - Success: unknown types, extra keys, non-string ids, non-JSON and binary-like input all return `null`
  - Validation: `frames.test.ts` (Step 1.6)
- [ ] Step 1.2: Add `apps/mobile/features/live/url.ts`: `liveUrl(base: string): string` mapping `http:`->`ws:`, `https:`->`wss:`, trimming a trailing `/`, appending `/v1/live`; throws on any other scheme. No token, no query string.
  - Why: research §Evidence (AGENTS.md "no URL in a component"; `lib/api/config.ts:12`); AGENTS.md:128 token never in the URL
  - Success: `liveUrl('http://localhost:4710')` is `ws://localhost:4710/v1/live`; `https://x/` gives `wss://x/v1/live`
  - Validation: `url.test.ts` (Step 1.6)
- [ ] Step 1.3: Add `apps/mobile/features/live/backoff.ts`: `backoffMs(attempt: number, random: () => number): number` = full jitter over `min(30_000, 1_000 * 2 ** attempt)`, floor 500 ms. Constants `HEARTBEAT_MS = 25_000`, `RECONNECTING_NOTICE_MS = 5_000` exported from here.
  - Why: research §Selected Approach (jittered backoff; PATTERNS.md:86-91); settings.py `ws_heartbeat_seconds` 25; UX-SPEC row 9 "Reconnecting" after 5 s
  - Success: values stay within [500, 30 000] for attempts 0..20 with `random` 0 and 0.999
  - Validation: `client.test.ts` covers it (Step 1.6)
- [ ] Step 1.4: Add `apps/mobile/features/live/client.ts`: `class LiveClient` with constructor deps `{ url: string; socket: SocketFactory; token: () => Promise<string>; timers: Timers; random: () => number; onFrame: (f: ServerFrame) => void; onStatus: (s: LiveStatus) => void; onResync: () => void }`, where `SocketFactory = (url: string) => LiveSocket` (the minimal WebSocket surface) defaulting at the call site to `(u) => new WebSocket(u)`, and `Timers` = `{ setTimeout, clearTimeout, setInterval, clearInterval }` defaulting to the globals. `LiveStatus` = `'idle' | 'connecting' | 'authenticating' | 'ready' | 'reconnecting' | 'closed'`. Behaviour:
  - `open()`: factory, then on `onopen` await `token()` and send `auth` as the first frame; status `authenticating`.
  - On `ready`: status `ready`, reset attempt, send one `subscribe` per topic in the desired set (`follow(topic)` / `unfollow(topic)` keep a set of at most 8, the server's `ws_max_subscriptions`), start the 25 s `ping` interval; if this `ready` follows a reconnect, call `onResync()`.
  - On `resync`: `onResync()`. Every other parsed frame goes to `onFrame`; an unparsable one is dropped silently.
  - On close: stop the heartbeat; 4401 once since the last `ready` reconnects immediately (the next `token()` goes through `authed`, which refreshes an expiring token); a second 4401 in a row, 4409, 1008, 1009 go to `closed` with no retry; `close()` by the caller goes to `closed`; every other code goes to `reconnecting` and schedules `open()` after `backoffMs(attempt++)`.
  - A `token()` rejection (the session ended) goes to `closed`.
  - `close()`: clears every timer, sets a closed flag so no late callback reopens, calls `socket.close(1000)`.
  - No `console.*` call anywhere in the file; a caught error is not logged (no token, frame or payload text may reach a log).
  - Why: STAGE-INPUT task (first-frame auth, subscribe per pact, reconnect with backoff and resync, close); research §Evidence close codes and limits; open decision 4
  - Success: all cases in Step 1.6 pass
  - Validation: `client.test.ts`
- [ ] Step 1.5: Add `apps/mobile/features/live/fake-socket.ts`: `FakeSocket` implementing `LiveSocket` (records `sent: string[]`, `closed` code; helpers `serverOpen()`, `serverSend(obj)`, `serverClose(code)`) and `fakeFactory()` returning the factory plus the list of created sockets. Named without `.test` so both test files import it; it imports no network API.
  - Why: STAGE-INPUT "tests with a fake socket (no network)"; mirrors the server's `live_support.py` `FakeSocket` (services/api/AGENTS.md Tests)
  - Success: imported by Steps 1.6 and 2.3; no `WebSocket` identifier in it
  - Validation: `source-guard.test.ts` (Step 3.5)
- [ ] Step 1.6: Add `frames.test.ts`, `url.test.ts` and `client.test.ts` under `apps/mobile/features/live/`, using jest fake timers and the fake factory. Cases in `client.test.ts`:
  1. the first frame sent is exactly `{"type":"auth","token":"<synthetic>"}` and the URL has no token;
  2. nothing but `auth` is sent before `ready`; after `ready` one `subscribe {pact_id}` per followed pact;
  3. `ping` is sent every 25 s while ready and stops after close;
  4. a 1006 close goes `reconnecting`, reopens after the backoff, re-auths, re-subscribes and calls `onResync` once;
  5. a `resync` frame calls `onResync`;
  6. 4401 reconnects once with a fresh `token()` call; a second 4401 without a `ready` between goes `closed`;
  7. 4409, 1008 and 1009 go `closed` with no new socket after advancing timers 60 s;
  8. `close()` during a pending backoff creates no new socket;
  9. a `token()` rejection goes `closed`;
  10. with `console.log/info/warn/error/debug` spied, a full run (auth, frames, errors, closes) never passes the token or any frame text to them;
  11. an unknown or malformed server frame reaches neither `onFrame` nor throws.
  - Why: STAGE-INPUT tests requirement; research §Q6
  - Success: all pass
  - Validation: `npx jest features/live` from `apps/mobile` (or the workspace test script with the path)

### [ ] Phase 2: Hook and view model

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `apps/mobile/features/live/view.ts`: `partnerView(week: WeekResponse | undefined, partnerId: string | undefined, now: Date)` returning `{ kind: 'live', session }` when the partner has a session with status `live` in the week, else `{ kind: 'idle', next }` where `next` is the partner's earliest `planned` or `due` session whose `slot_start_at` is after `now` (or `undefined`). Statuses come from the contract type (`lib/api/planning.ts:13-16`), compared as strings.
  - Why: UX-SPEC row 15 empty state "isn't training now" with her next slot; research §Q4 (session `status` `live`, `user_id`, `started_at`)
  - Success: unit cases in `view.test.ts`: live partner session; none live with a future slot; none at all; my own live session ignored; a `submitted` or `verified` session not live
  - Validation: `view.test.ts`
- [ ] Step 2.2: Add `apps/mobile/features/live/useLive.ts`: `useLive(pactId: string | undefined, deps?: { socket?: SocketFactory; timers?: Timers })` returning `{ status: LiveStatus; reconnecting: boolean }`. It reads `authed` and `status` from `useSession`, creates one `LiveClient` in an effect only while `status === 'signed-in'` and `pactId` is defined, with `token: () => authed((b) => Promise.resolve(b))`, `url: liveUrl(apiBaseUrl())`, follows `pact:<pactId>` (sends `subscribe {pact_id}`), and:
  - on `session.state` for this pact: `invalidateQueries(currentWeekKey(pactId))` and `invalidateQueries(sessionKey(session_id))`;
  - on `onResync`: invalidate `currentWeekKey(pactId)`;
  - `reconnecting` becomes true only after the status has been `reconnecting` for `RECONNECTING_NOTICE_MS` (a timer through the injected `Timers`), false on `ready`;
  - the effect cleanup calls `client.close()`, so unmount and sign-out (status leaving `signed-in`, which also unmounts the guarded route) both close the socket.
  - Why: STAGE-INPUT (close on sign-out, resync); research §Selected Approach (REST is the truth); open decision 2 (per-screen lifetime)
  - Success: Step 2.3 passes
  - Validation: `useLive.test.tsx`
- [ ] Step 2.3: Add `apps/mobile/features/live/useLive.test.tsx` with a test `QueryClient`, a `useSession` state set to a synthetic signed-in user whose `authed` is a jest fn returning a synthetic token string, and the fake factory. Cases: no socket is created when signed out or without a pact; a `session.state` frame invalidates the week and session keys (spy on `invalidateQueries`); a reconnect then `ready` invalidates the week; the `reconnecting` flag stays false at 4.9 s and is true at 5 s of reconnecting; setting the session status to signed-out closes the socket (`closed` code 1000) and creates no new one; unmount closes the socket.
  - Why: STAGE-INPUT tests and sign-out requirement
  - Success: all pass
  - Validation: `npx jest features/live/useLive` from `apps/mobile`

### [ ] Phase 3: Screen 15, the seam, the entry and the routes

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/features/live/snaps.ts` (type `PartnerSnapItem = { id: string }` placeholder, `partnerSnaps(_sessionId: string): readonly PartnerSnapItem[]` returning `[]`, a header comment naming the seam for wp4-media-pipeline and UX-SPEC row 15's populated, stale and unavailable states) and `PartnerSnaps.tsx` (`PartnerSnaps({ items })` returns `null` for an empty list; no `Image`, no URL, no media import).
  - Why: STAGE-INPUT "leave a named seam for snaps"; research §Evidence `features/verify/snaps.ts` model; Potential Next Research 1
  - Success: the screen renders `<PartnerSnaps items={partnerSnaps(id)} />` and nothing image-like appears; guard in Step 3.5
  - Validation: `PartnerLiveScreen.test.tsx`, `source-guard.test.ts`
- [ ] Step 3.2: Add `apps/mobile/features/live/PartnerLiveScreen.tsx` (default export): reads `useCurrentPact`, `me` from `useSession`, `sides(pact, me?.id)`, `useCurrentWeek(pact.id)`, `useLive(pact.id)`, then `partnerView`. States, in UX-SPEC row 15 wording:
  - loading: the existing skeleton pattern used by Today or the plan screen (reuse, no new component);
  - error: `Couldn't load {{name}}'s session.` with a Retry control (`accessibilityRole="button"`, label, `MIN_TARGET`) calling `refetch`;
  - idle: `{{name}} isn't training now` plus `Next: {{slot}}` when `next` exists (format the slot the way the plan screen formats `slot_start_at`; reuse its helper if one exists, else `Intl.DateTimeFormat` with the app locale);
  - live: `{{name}} is training now` with `Started {{time}}` from `started_at`, then `<PartnerSnaps items={partnerSnaps(session.id)} />`;
  - a small "Reconnecting" text line when `reconnecting` is true (no spinner, no animation, no announcement of it);
  - alone in the pact (no partner): a plain line "No partner in this pact yet" and no socket (pass `undefined` as `pactId` to `useLive`).
  - A back control like the chat screen's. Partner shown by initials if an avatar is used at all. No `numberOfLines`, `hitSlop`, `Modal`, `Animated`, URL literal, or `WebSocket` in the file.
  - Why: STAGE-INPUT screen 15; UX-SPEC.md:104,150 and row 9; apps/mobile/AGENTS.md Conventions; research §Q4
  - Success: Step 3.6 cases pass
  - Validation: `PartnerLiveScreen.test.tsx`
- [ ] Step 3.3: Add `apps/mobile/features/live/LiveLink.tsx` mirroring `features/chat/ChatLink.tsx`: `accessibilityRole="link"`, label `t('live.link', { name })`, `MIN_TARGET`, `router.push('/partner')`, `testID="today-live-link"`, shown only when `sides` gives a partner and the pact status is `active` (a live session only happens in an active pact). Add `LiveLink.test.tsx`: hidden alone, hidden for `pending`/`paused`/`completed`, shown and navigating for `active`.
  - Why: research open decision 5 (entry on Today, like ChatLink); AC-8.3 one primary key on Today (ChatLink header comment)
  - Success: tests pass
  - Validation: `npx jest features/live/LiveLink`
- [ ] Step 3.4: Wire routes: add `apps/mobile/app/partner.tsx` with the two-line re-export pattern of `app/chat.tsx`; add `<Stack.Screen name="partner" />` after `<Stack.Screen name="chat" />` in the `signedIn && hasPact` group of `apps/mobile/app/_layout.tsx` (around line 58); render `<LiveLink pact={pact} me={me} />` directly after `<ChatLink pact={pact} me={me} />` in `apps/mobile/features/today/TodayScreen.tsx:242` and name it in the header comment (line 4 region).
  - Why: STAGE-INPUT "wired into the routes under the existing guards"; research §Q5 (`_layout.tsx:49-60`, AC-8.5)
  - Success: the route render test (which renders every `app/` file) and the Today tests stay green; the route exists only inside the pact guard
  - Validation: `npm test -w apps/mobile` (mobile jest)
- [ ] Step 3.5: Add `apps/mobile/features/live/source-guard.test.ts` in the style of `features/chat/no-realtime.test.ts` (read every non-test `.ts`/`.tsx` in `features/live/` as text, `\r\n` folded, comments dropped). Assert: `WebSocket` appears only in `useLive.ts` (the default factory) — nowhere else; no `console.` in any file; no `token` inside a template literal or string concatenation with the URL (`/\?token|token=/`); no `expo-secure-store`, `AsyncStorage` or `lib/auth/tokens` import (the token comes from `authed` only); no `expo-camera`, `expo-image`, `Image` import or `uri:` (snaps are a seam); no `Animated`, `Modal`, `hitSlop`, `numberOfLines`; no `http://`/`https://`/`ws://`/`wss://` literal except in `url.ts`'s scheme map.
  - Why: recurrence verdict mechanism; STAGE-INPUT "no token in logs"; apps/mobile/AGENTS.md Conventions; research §Conventions Observed
  - Success: the guard passes; a negative control (temporarily add `console.log('x')` to `client.ts`) makes it fail, then is removed with `git -C <worktree> checkout -- apps/mobile/features/live/client.ts` only if the file was committed, otherwise by deleting the added line and re-running
  - Validation: `npx jest features/live/source-guard`
- [ ] Step 3.6: Add `apps/mobile/features/live/PartnerLiveScreen.test.tsx` with synthetic pact, members (synthetic names like "Testa"), and weeks through an injected fetch or mocked query hooks, as `ChatScreen.test.tsx` does, and the fake socket through `useLive`'s deps (jest module mock of `./useLive` is acceptable if the screen has no deps prop; state which in the changes log). Cases: loading; error with Retry calling refetch; idle with next slot; idle with no next slot; live with started time and `PartnerSnaps` rendering nothing; "Reconnecting" shown only when the hook says so; alone in the pact shows the no-partner line and `useLive` gets `undefined`; every pressable has a label and role.
  - Why: STAGE-INPUT tests; UX-SPEC row 15 states
  - Success: all pass
  - Validation: `npx jest features/live/PartnerLiveScreen`

### [ ] Phase 4: Copy and docs

<!-- parallelizable: false -->

- [ ] Step 4.1: Add a `live` group to `apps/mobile/lib/i18n/en.ts` and `da.ts` with the comment "drafted unattended, for David's read (UX-SPEC 11)" above it: `link` (`See {{name}} train` / `Se {{name}} træne`), `title`, `idle` (`{{name}} isn't training now` / `{{name}} træner ikke lige nu`), `next` (`Next: {{slot}}` / `Næste: {{slot}}`), `live` (`{{name}} is training now` / `{{name}} træner nu`), `started` (`Started {{time}}` / `Startede {{time}}`), `error` (`Couldn't load {{name}}'s session.` / `Kunne ikke hente {{name}}s træning.`), `retry` (reuse an existing common retry key if one exists instead of a new one), `reconnecting` ("Reconnecting" / "Forbinder igen"), `alone`, `back` (reuse the existing back key if present). English follows UX-SPEC's wording where it gives one.
  - Why: STAGE-INPUT copy requirement; research open decision 3; `lib/i18n/da.ts:580` convention
  - Success: `catalogues.test.ts` key-set parity passes; no component has a literal user-facing string
  - Validation: `npx jest lib/i18n`
- [ ] Step 4.2: Update `apps/mobile/AGENTS.md`: Boundaries — `features/live/` is the only place socket code lives, `lib/live/` stays state-only; Conventions — a "Live client" bullet (first-frame auth via `authed`, per-screen connection, frames only invalidate REST queries, the allow-list in `frames.ts` pinned to `services/api/AGENTS.md` "Live channel", the snap seam `features/live/snaps.ts`, the source guard).
  - Why: CLAUDE.md non-negotiable 7 (docs ship with code); research §Scope
  - Success: text present; no other section reworded
  - Validation: (manual verification) read the diff
- [ ] Step 4.3: Add `## W16b decisions (slice wp4-mobile-live-client, 2027-01-01)` to `docs/DECISIONS.md` directly before `## David's decisions` (line 1249), one numbered entry per decision under "Open Decisions" below (D1 frame types in `features/live`; D2 per-screen connection, lift to a provider when capture needs it, because 4409 evicts the older socket; D3 close-code policy and 4401 once; D4 the Today entry and active-only; D5 copy drafted for David's read; D6 flat frames, not PATTERNS 10's envelope; D7 snap seam), each with its reason and source.
  - Why: STAGE-INPUT "Record the slice's decisions in its own DECISIONS section"
  - Success: the section exists with those entries
  - Validation: `grep -n "W16b decisions" docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run project-wide validation with the slice staged
  - Commands: `git -C C:/dev/af-wt/wp4-mobile-live-client add -A apps/mobile docs` (staging only, never a commit), then `node scripts/check.mjs` from the worktree root. If it fails only in `tests/db` with `XX000` on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun, up to 12 times, and note each retry in the changes log.
- [ ] Step 5.2: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 5.3: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole chain is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification
- Fake-socket tests of the client, hook, view, screen, link and guard pass — Command: `npx jest features/live` (from `apps/mobile`) — Traces to: STAGE-INPUT tests requirement
- da and en catalogues have the same keys — Command: `npx jest lib/i18n/catalogues` — Traces to: STAGE-INPUT copy requirement
- The route exists only under the pact guard — Command: `grep -n 'name="partner"' apps/mobile/app/_layout.tsx` shows it between the `signedIn && hasPact` opening and its closing tag — Traces to: research §Q5
- No new dependency — Command: `git -C C:/dev/af-wt/wp4-mobile-live-client diff --stat bf2f5fb -- package-lock.json apps/mobile/package.json` prints nothing — Traces to: STAGE-INPUT bounds
- Only `apps/mobile`, `docs` and `.rpi-tracking` changed — Command: `git -C C:/dev/af-wt/wp4-mobile-live-client status --short` — Traces to: STAGE-INPUT bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The da copy reads naturally — How to verify: David reads the `live` group in `apps/mobile/lib/i18n/da.ts` — Traces to: STAGE-INPUT "new copy marked for David's read"
- The partner sees the state change on a device within seconds against a local API with two synthetic testers — How to verify: run the API and the app locally (no hosted environment), start a session as tester A, watch `/partner` as tester B — Traces to: AC-4.13 (the 10 s p90 is measured in the WP4 gate, not here)

## Testing

Characterisation first: Step 0.2 records the mobile leg's baseline on bf2f5fb, so the route render test, Today tests and catalogue parity are known green before the routes and catalogues change. New behaviour is tested without network: `LiveClient` over `FakeSocket` and jest fake timers (auth first, subscribe after `ready`, heartbeat, backoff, every close-code branch, no log leak), `useLive` with a test `QueryClient` and a synthetic `useSession` state (invalidations, sign-out close, reconnecting notice), `partnerView` as a pure function, and the screen and link with React Native Testing Library. The source guard is the mechanical pin for the recurrence class; its negative control (Step 3.5) proves it can fail. Tokens and names in fixtures are synthetic strings.

Why it was not caught: N/A - new work, no earlier defect.

## Falsifiable Verification

- The token is sent only as the first frame. Fails when: `client.test.ts` case 1 or 2 sees a frame before `auth`, or the factory's URL contains `token`.
- No token or frame text reaches a log. Fails when: case 10's `console` spies record any call containing the synthetic token or frame text, or `source-guard.test.ts` finds `console.` in `features/live`.
- A reconnect resyncs from REST. Fails when: `useLive.test.tsx` sees no `invalidateQueries(currentWeekKey(pactId))` after a 1006 close and a new `ready`.
- Sign-out closes the socket and it stays closed. Fails when: after setting the session status to signed-out, the fake socket's `closed` is not 1000, or advancing timers 60 s creates another socket.
- A terminal close does not loop. Fails when: after 4409, 1008, 1009 or a second 4401, advancing timers 60 s creates a new socket.
- Screen 15 is reachable only with a pact. Fails when: `partner` is missing from the `signedIn && hasPact` group, or appears in another group, in `app/_layout.tsx`.
- No snap image is shown. Fails when: `source-guard.test.ts` finds `Image`, `expo-image` or `uri:` in `features/live`, or the live-state test finds rendered children from `PartnerSnaps`.
- The slice holds the chain. Fails when: `node scripts/check.mjs` exits non-zero for a reason other than the named DB or jest-timeout flakes after 12 retries.

## Bug Class and Guard

N/A - new work, not a bug fix; the source guard in Step 3.5 is part of the feature's tests, not a class guard.

## Risks

- The parallel slice wp4-dual-capture-module edits `apps/mobile` too: likely `lib/i18n/da.ts`, `en.ts`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`, maybe `app/_layout.tsx` — Mitigation: additions only, in their own blocks (a new `live` group, a new DECISIONS section before "David's decisions", one `Stack.Screen` line), so a rebase keeps both sides; /wf-wave serialises on the overlap reported in `editedFiles`.
- A second socket of the same user (a future capture-module client) evicts this one with 4409, which this plan treats as terminal — Mitigation: recorded as D2; the screen shows the REST state regardless, and lifting the client to a provider is named next research.
- jest fake timers and async `token()` promises interleave badly — Mitigation: tests flush promises after each timer advance (`await Promise.resolve()` or `jest.advanceTimersByTimeAsync` if the jest version has it).
- The RN `WebSocket` typing differs from the DOM type — Mitigation: `LiveSocket` is the minimal structural interface; the default factory casts once in `useLive.ts`.
- The route render test may need a mock for `useLive` if it renders `/partner` with a real store — Mitigation: `useLive` creates no socket unless signed in with a pact; if the render test is signed out it opens nothing. Check in Step 3.4 and, if a socket would open, inject the fake factory through the existing test setup rather than editing the route test.
- `check.mjs` flakes in `tests/db` under load — Mitigation: the task's retry rule in Step 5.1.

## Open Decisions (resolve before implementing)

- D1 Frame types written by hand in `features/live/frames.ts` (the channel is outside OpenAPI) — Recommended: keep them there with the allow-list parser and tests; move to contracts when the server publishes a schema. Impact if deferred: none; Implement follows the recommendation.
- D2 Connection lifetime: per partner screen or a root provider — Recommended: per screen now; lift to a provider when wp4-dual-capture-module or Today needs frames, to avoid 4409 between two hooks of one user. Impact if deferred: none now; the later lift touches `useLive` only.
- D3 Close-code policy — Recommended: 4401 reconnect once through `authed` (it refreshes an expiring token), a second 4401 in a row, 4409, 1008, 1009 terminal; 4408, 1013, 1006 and others reconnect with jittered backoff capped at 30 s. Impact if deferred: none.
- D4 Today entry — Recommended: a `LiveLink` row after `ChatLink`, shown only with a partner in an `active` pact. Impact if deferred: screen 15 would have no entry.
- D5 Copy — Recommended: UX-SPEC's English as given; Danish drafted and marked for David's read. Impact if deferred: David corrects strings after landing.
- D6 Frame shape — Recommended: the server's flat frames (`services/api/AGENTS.md`), not PATTERNS 10's `{type,v,id,ts,data}` envelope; recorded as a spec inconsistency note in the W16b section. Impact if deferred: none.

## Out of Scope

- Snap images, reactions, developing and expiry states on screen 15 — Reason: the media pipeline (wp4-media-pipeline-r3) lands in parallel; the seam is `features/live/snaps.ts`.
- Report and Block sheet (screen 23) on screen 15 — Reason: a separate slice (research Potential Next Research).
- `moment.ack` and moment frames — Reason: the server accepts the ack with no effect until the moment job's frames exist.
- A root-level live provider shared with capture or Today — Reason: D2; blast radius and 4409.
- `features/capture` and any native module — Reason: wp4-dual-capture-module owns them.
- Server code, `packages/contracts`, infra, migrations, new dependencies — Reason: STAGE-INPUT bounds.
- Hosted verification (ingress idle timeout, scale-out listener resets, AC-4.13 latency p90) — Reason: hosted VERIFY in the WP4 gate; no deploy in this slice.
- Any deploy, az, gh, eas or git remote call, and any commit — Reason: STAGE-INPUT bounds; the main session owns commits.
