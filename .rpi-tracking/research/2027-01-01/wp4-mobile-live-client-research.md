<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: research:wp4-mobile-live-client -->
# Research: wp4-mobile-live-client (mobile live socket client and screen 15, partner live view)

**Commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16
**Branch:** run/wp4-mobile-live-client
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-mobile-live-client)
**Date:** 2027-01-01

CoTraining BUILD wave W16b. Build `apps/mobile/features/live`: a WebSocket client for the server's `/v1/live` channel, the partner live view (screen 15, UX-SPEC `/partner`) and the wiring under the existing guards, with da and en copy and fake-socket tests. Snap images are out (the media pipeline lands in parallel): the screen shows session state and leaves a named seam for snaps. The repo has no CLAUDE.md verification beyond `node scripts/check.mjs` (lint, typecheck, jest for mobile, plus the rest of the chain); the task names it. The platform's `scripts/already-shipped.mjs` and `start-gates.mjs` were run from the platform checkout against this worktree.

## Scope and Success Criteria

- Scope in: `apps/mobile/features/live/` (socket client, hook, screen, seam), `apps/mobile/app/partner.tsx` (re-export only), the `Stack.Screen` in `app/_layout.tsx`, one entry link on Today (like `ChatLink`), `lib/i18n/da.ts` and `en.ts`, tests, `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` (a new "W16b decisions" section). Out: snap images or any media fetch, camera code (`features/capture` belongs to wp4-dual-capture-module), server code, contracts, migrations, new dependencies, any deploy or remote.
- Assumptions:
  - The route is `/partner` (UX-SPEC 6 row 15, `delivery/cotraining/design/UX-SPEC.md:104`), under the `hasPact` guard.
  - The channel's frames are not in `packages/contracts` (the OpenAPI note at `packages/contracts/openapi.json:2427` says the channel is outside the schema), so the frame types are written in `features/live` from `services/api/AGENTS.md` "Live channel". This is the one hand-written wire type, decided below (open decision 1).
  - The frame shape is the flat one the server sends (`{"type":"session.state","session_id","pact_id","status"}`), not PATTERNS 10's `{type,v,id,ts,data}` envelope. Evidence: services/api/AGENTS.md "Live channel", Server frames.
  - The design artefact for screen 15 is UX-SPEC's state table (row 15, line 150 of the delivery UX-SPEC) and AC-4.13; prototype "partner-b" is named "built" but is not in the worktree. The screen is built from the state table and the existing components.
- Success criteria for this research:
  - The planner can begin without re-investigating the socket protocol, the guard and boundary rules, or where the token comes from.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-mobile-live-client --term features/live --term LiveClient --term wp4-mobile-live-client --repo C:/dev/af-wt/wp4-mobile-live-client` exited 0 with hits 0 across commits, pickaxe, branches, head files and 8 worktrees. The repo has no `features/live` directory (`ls apps/mobile/features`), and `grep WebSocket` in apps/mobile finds only guard tests (`features/chat/no-realtime.test.ts:29`, `features/verify/SnapSet.test.tsx:221`).
- Task kind: new - STAGE-INPUT `taskKind`; the client and screen do not exist, though the server channel (wp4-live-channel, 2dd20be) does.
- Premise: N/A - new work, no behaviour to confirm. The inputs it rests on were read and are cited under Evidence: the channel exists at `services/api/AGENTS.md:124-140`, the camera session screens exist (`apps/mobile/app/session/[session].tsx`, `features/session/`).

## Research Questions

- Q1. What is the wire protocol the client must speak, and what must it never do? Answered: Evidence, Codebase, "Protocol".
- Q2. Where does the client get the access token without touching the token store, and how does it follow sign-out? Answered below.
- Q3. Where may socket code live, given the repo's boundary guards (`lib/live` state only; chat, verify guards forbid sockets in their files)? Answered below.
- Q4. What data does the partner live view show, and how is REST the truth after a hint? Answered below.
- Q5. Where does screen 15 hang in the routes and navigation? Answered below.
- Q6. How do tests run with a fake socket, and which conventions govern copy, a11y, motion and logs? Answered below.

## Selected Approach

A socket client module in `features/live` with an injected socket factory, a small state machine and a React hook that feeds TanStack Query invalidations, plus the `/partner` screen that reads REST and uses frames only as hints.

**Rationale:** The server defines the channel as a hint channel with no replay, whose client must re-read REST after a reconnect or `resync` (`services/api/AGENTS.md:126`). So the client is a thin, testable transport (`LiveClient`: connect, first-frame auth, subscribe, heartbeat, backoff, close) and the screen's truth is `getSession`/`getCurrentWeek` through TanStack Query, which a frame only invalidates. The repo already has the exact seams: `useSession.authed` returns a refreshed bearer (`lib/auth/session.ts:101,177`), injected-`fetch` API modules are the test convention (`lib/api/http.ts:57`), and guard tests read source text (`features/chat/no-realtime.test.ts`).

**Pattern reference:** `lib/api/checkin.ts:19` (`getSession`, injected fetch); `features/chat/no-realtime.test.ts:1-40` (source guard style, to be mirrored for `features/live`); `features/pact/queries.ts:100-113` (`usePacts`, `useCurrentPact`); `features/chat/ChatLink.tsx` (entry link on Today).

**Implementation impact (preview, not a plan):**

- `apps/mobile/features/live/client.ts`: `LiveClient` over an injected `SocketFactory` (default `(url) => new WebSocket(url)`), a pure reducer or state machine for `connecting | authenticating | ready | reconnecting | closed`, frame parsing with a closed allow-list, jittered backoff, heartbeat `ping` every 25 s, close codes handling (4401 re-auth through `authed` once, 4409 evicted, 4408 idle, 1013 retry).
- `apps/mobile/features/live/url.ts`: the `wss://` URL derived from `apiBaseUrl()` (`http`->`ws`, `https`->`wss`, path `/v1/live`), never a component literal.
- `apps/mobile/features/live/useLive.ts`: the hook mounted by the partner screen (and only while signed in and with a pact): get the token via `authed((b) => Promise.resolve(b))`, subscribe to `pact_id`, on `session.state` invalidate the week and the session queries, on reconnect or `resync` invalidate the same (REST resync), close on unmount and on sign-out.
- `apps/mobile/features/live/PartnerLiveScreen.tsx` plus parts: state line from REST plus frame; "not training" with the next slot; skeleton; error with Retry; "Reconnecting" after 5 s (UX-SPEC row 9 wording for a lost socket).
- `apps/mobile/features/live/snaps.ts`: the named seam (`PartnerSnaps`, renders nothing; a typed prop later takes snap items), as `features/verify/snaps.ts` does for screen 17.
- `apps/mobile/app/partner.tsx` (re-export), `_layout.tsx` (`Stack.Screen name="partner"` in the `signedIn && hasPact` group), Today link (`LiveLink`, shown only with a partner).
- `lib/i18n/da.ts`, `en.ts`, `catalogues.test.ts` key-set parity; tests for client, hook, screen, guard; `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` W16b section.

## Evidence

### Codebase

Protocol (all from `services/api/AGENTS.md:124-140` at the recorded commit):
- services/api/AGENTS.md:126 - REST is the truth; no replay; after a reconnect and after `resync` read `GET /v1/sessions/{id}`, `GET /v1/pacts/{id}/weeks/current`, `GET /v1/pacts/{id}/timeline`.
- services/api/AGENTS.md:128 - first frame `{"type":"auth","token":...}` within `ws_auth_timeout_seconds` (5), never in the URL, a query or a header; the server answers `ready`; the socket closes at the token `exp` (one reconnect per `access_token_minutes`, 15: `services/api/cotraining/settings.py:149`).
- services/api/AGENTS.md:129 - client frames: `ping`, `subscribe`/`unsubscribe` with exactly one of `pact_id` or `session_id`, `moment.ack` (not used here). Server frames: `ready`, `pong`, `session.state {session_id, pact_id, status}`, `unsubscribed {topic}`, `resync`, `error {code: not_found | limit}`.
- services/api/AGENTS.md:130 - every refusal is one byte-identical `not_found` frame and the socket stays open; more than `ws_max_subscriptions` (8, DECISIONS.md:1237) answers `limit`.
- services/api/AGENTS.md:132-133 - frames carry ids and states only; terminal statuses `verified`, `missed`, `rescued` are followed by `unsubscribed`.
- services/api/AGENTS.md:134-136 - close codes: 4401 auth (timeout, bad or expired token, erased user, token expiry), 4408 idle (no client frame for 75 s), 4409 evicted, 1008 protocol (includes more than 20 frames per 10 s, any unknown key), 1009 over 2048 bytes, 1013 unavailable.
- services/api/cotraining/settings.py:125,206-210 - `ws_heartbeat_seconds` 25, `ws_auth_timeout_seconds` 5, `ws_idle_seconds` 75, `ws_rate_frames` 20 per 10 s.
- services/api/AGENTS.md:139 - never log a token, a frame's text or a payload's text; a failure logs its exception class only. The client mirrors this (no token in logs, a test spies on `console`).

App rules and seams:
- apps/mobile/AGENTS.md (Boundaries): `lib/live/` holds state only (its test reads the source), so socket code does not go there; cotraining-D12 lifted the build lock for realtime (David's devices and synthetic testers only). `lib/live/live-store.ts:1-5` states "no camera, app-state, timer or network code".
- apps/mobile/AGENTS.md (Conventions): a feature's bearer call goes through `useSession.authed`; only `lib/auth/session.ts` touches the token store; `lib/auth/no-async-storage.test.ts` enforces. `lib/auth/session.ts:101` declares `authed`, `:177` implements one refresh on a 401 and sign-out on a second.
- apps/mobile/AGENTS.md (Conventions): no URL in a component; base URL from `lib/api/config.ts:13-19` (`apiBaseUrl()`), default `http://localhost:4710`; in strict profiles https only, so `wss` in hosted builds.
- apps/mobile/AGENTS.md (Conventions): the chat loads without a socket and its guard forbids `WebSocket` (`features/chat/no-realtime.test.ts:29`), as does `SnapSet.test.tsx:221`: the live client must therefore sit outside `features/chat/`, `features/verify/SnapSet.tsx` and `snaps.ts`, and lib/api/chat.ts. `features/live` is not scanned by either, so no guard needs loosening. The camera-live pill is never mounted per screen (AGENTS.md Conventions), and `CameraLivePill.routes.test.tsx` renders every route file under `app/`, so a new `app/partner.tsx` is covered without edits.
- apps/mobile/app/_layout.tsx:49-60 - the `signedIn && hasPact` Stack.Protected group holds `chat`, `streak`, `session/[session]`; `partner` is added there (AC-8.5 route-exists-only-with-pact).
- apps/mobile/app/chat.tsx:1-2 - route files only re-export the screen.
- apps/mobile/features/pact/queries.ts:70-98 - `sides(pact, myId)` gives the partner member; `useCurrentPact` at :110.
- apps/mobile/features/plan/queries.ts:34 - `useCurrentWeek(pactId, enabled)`; `lib/api/planning.ts:55` `getCurrentWeek`, `:13-16` types from contracts (`WeekResponse`, `SessionResponse`, `status: string`, `started_at`, `ended_at`, `snap_count` at schema.d.ts:1872-1876).
- apps/mobile/lib/api/checkin.ts:19 - `getSession(baseUrl, bearer, sessionId, fetchImpl)` reads a partner's session too.
- apps/mobile/features/verify/SnapSet.tsx and `snaps.ts` - the existing static snap area with no image, the model for the "named seam for snaps".
- apps/mobile/lib/i18n/da.ts:580, en.ts:576 - the convention "drafted unattended, for David's read (UX-SPEC 11)" comment above a new group; `lib/i18n/catalogues.test.ts` compares key sets.
- apps/mobile/AGENTS.md (Conventions) a11y and motion rules: every control a label, a role and `MIN_TARGET`; no `numberOfLines`, `hitSlop`, `Modal`; animation only when `useReduceMotionSetting()` is `false`; announcements only through `components/announce.ts`, never the camera state; avatars are initials, never photos.

Design and spec:
- delivery/cotraining/design/UX-SPEC.md:104 - screen 15 is the partner live view at `/partner` (AC-4.13); :150 - its states: empty "Mette isn't training now" with her next slot; skeleton; error "Couldn't load Mette's session. Retry."; populated: her snaps as prints and reactions; stale "Last snap 12 min ago"; unavailable image placeholder "This snap couldn't be loaded". UX-SPEC row 9 (live, "unavailable"): a lost socket reconnects silently and resyncs, a small "Reconnecting" after 5 s. Screen 23 (Report and Block) is a sheet on 15, 16 and 17: out of scope here (the Report panel is a separate slice; noted as potential next research).
- delivery/cotraining/SPEC.md:170 - AC-4.13: a captured snap becomes visible to the partner as it happens, under `live_snap_target_seconds` (10 s) p90; measured in the WP4 gate, not here.
- delivery/cotraining/design/PATTERNS.md:86-91 - frames carry ids and states, "reconnect with jittered backoff, then resync"; the envelope there does not match the server's flat frames (assumption above).
- delivery/cotraining/build/WAVE-PLAN.md:136 - the W11 row for this slice, depends on the channel.

### External

- None. The React Native global `WebSocket` is the runtime's; no library is added (task: no new dependency). Not verified against external docs; the client uses only `onopen`, `onmessage`, `onclose`, `onerror`, `send`, `close`, which tests fake through an injected factory.

### Conventions Observed

- Injected network seam for tests: `fetchImpl` (`lib/api/http.ts:57`, `lib/api/checkin.ts:19`); the socket gets the same via a factory.
- Source guards read files as text with `\r\n` folded and comments dropped: `features/chat/no-realtime.test.ts:18-24`.
- Route files only re-export: `app/chat.tsx`, `app/session/[session].tsx:1-2`.
- A query key family per feature with invalidation after writes: `features/plan/queries.ts:21-24`.
- Copy for new screens marked "drafted unattended, for David's read": `lib/i18n/da.ts:580`.
- Slice decisions recorded in a dated section of `docs/DECISIONS.md`: `docs/DECISIONS.md:1155` (W15a), `:1225` (W14e).

## Alternatives Evaluated

### Alternative A: Socket code in `lib/live/`

- Summary: extend the existing live store with the client.
- Pros: one place for "live" things.
- Cons: `lib/live` holds state only and its test reads the source for network and timer code (AGENTS.md Boundaries; `lib/live/live-store.ts:1-5`).
- Rejected because: it would break that guard, and the task names `features/live`.

### Alternative B: Poll REST instead of a socket

- Summary: refetch the week on an interval.
- Pros: no protocol code.
- Cons: the task and the server's channel exist for a socket; chat's no-polling rule (AGENTS.md Conventions) shows the repo avoids timers for data.
- Rejected because: the slice is the socket client (AC-4.13 latency target rests on push frames).

### Alternative C: A global, always-on connection mounted in the root layout

- Summary: one connection for the whole signed-in session, shared by Today, the camera session and the partner view.
- Pros: frames arrive before the screen opens; Today could refresh live.
- Cons: larger blast radius (root layout, every route test renders through it); the server caps connections per user and evicts the older with 4409 (`services/api/AGENTS.md:134`), so a second future user (the capture module) would fight it; it reaches the network for every signed-in user even with no partner session to show.
- Rejected because: scope. Selected approach scopes the connection to the partner screen's lifetime and exports the client so a later slice can lift it to a provider. Recorded as a decision to be confirmed.

### Alternative D: Hand-written envelope types into `packages/contracts`

- Summary: add frame types to the contracts package.
- Cons: the task restricts edits to `apps/mobile` and docs; contracts are generated from OpenAPI.
- Rejected because: out of the allowed paths; the frame types stay in `features/live` with a test pinning the allow-list to the server document.

## Open Decisions for the User

- Frame types written by hand in `features/live` (the channel is outside OpenAPI). Recommendation: keep them there, with a parser that accepts only the documented keys and a test; move to contracts when the server publishes a schema. Nobody blocks on this.
- Connection lifetime: per partner screen (selected) or a root provider. Recommendation: per screen now; lift it when `wp4-dual-capture-module` or Today needs live updates, to avoid a 4409 eviction between two hooks of one user.
- Copy: new da and en strings for screen 15 are drafted unattended and marked for David's read (UX-SPEC 11); UX-SPEC's English wording is used as given ("isn't training now", "Couldn't load ...'s session. Retry."), the Danish is drafted.
- Sign-in on token expiry: the server closes at the token's `exp` every 15 minutes with 4401, so the client reconnects through `authed` (a fresh or refreshed token) without user-visible change. Recommendation: treat 4401 as "refresh then reconnect once"; a second 4401 in a row goes to `closed` (sign-out is `authed`'s job).
- Where the entry sits on Today: a link row like `ChatLink`, shown when there is a partner. Recommendation: this, since UX-SPEC gives the route but not the entry.

## Potential Next Research

- Snap display on screen 15 (prints, reactions, `snap_ready`, "developing", expiry placeholder) - Reason: the media pipeline lands in parallel (wp4-media-pipeline-r3); the named seam is `features/live/snaps.ts`. Reference: UX-SPEC.md:150, AC-4.13.
- Report and Block sheet on screen 15 (screen 23) - Reason: a separate slice; the inline-panel rule (AGENTS.md Conventions) applies. Reference: UX-SPEC.md:110.
- Hosted verification of the ingress idle timeout against the 25 s heartbeat and scale-out listener resets - Reason: "Hosted VERIFY, not measured here" (`services/api/AGENTS.md:141`).
- A root-level live provider shared with the capture module - Reason: avoids per-user eviction (4409). Reference: `services/api/AGENTS.md:134`.
- Whether `moment.ack` and moment frames matter to the mobile client - Reason: the server accepts the ack with no effect until the moment job's frames exist.
