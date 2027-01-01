<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-mobile-live-client | agent: implement:wp4-mobile-live-client -->
# Changes: wp4-mobile-live-client (mobile live socket client, partner live view, screen 15)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md`
**Implementation date:** 2027-01-01
**Cadence:** run-to-handoff (unattended /wf-wave stage; nobody asked for pause-per-phase)

Worktree `C:/dev/af-wt/wp4-mobile-live-client` (repo cotraining, branch `run/wp4-mobile-live-client`, base bf2f5fb). Skill texts read from the platform checkout: `rpi-implement` v1.0.4 fc18a1a671ed and `rpi-conventions` v1.1.13 67c025802547 (the preloaded copy and the project copy carry the same header); both equal `SKILLS.lock.json`. `fabrik-data` was not run: no schema changes. The `Agent` tool is not available to this role agent, so all work ran in its own context. Verification and install commands come from the worktree's `CLAUDE.md`.

## Summary

Added `apps/mobile/features/live/`: a transport `LiveClient` for `/v1/live` over an injected socket factory and timers. It sends the access token from `useSession.authed` as the first `auth` frame, sends one `subscribe` per followed pact after `ready`, pings every 25 s, reconnects with jittered, capped backoff and a REST resync, follows the close-code policy (4401 once, then terminal; 4409, 1008 and 1009 terminal) and logs nothing. It also holds a closed frame allow-list and the `useLive` hook, which opens the socket only while signed in with an active pact that has a partner. Frames only invalidate TanStack Query keys, so REST stays the truth. The hook closes the socket on unmount and on sign-out, and raises a "Reconnecting" notice after 5 s. Screen 15 (`/partner`, `PartnerLiveScreen`) shows the partner's session state from the current week: skeleton, error with Retry, idle with the next slot, live with the start time, alone, and a pact that is not active. It also renders the named snap seam (`snaps.ts`, `PartnerSnaps.tsx`), which draws nothing before the media pipeline. The route sits in the `signedIn && hasPact` guard group, and Today's `LiveLink` opens it in an active pact. The da and en `live` copy groups are marked for David's read. Tests run on a fake socket with no network, and a source guard has a negative control. The slice updates `apps/mobile/AGENTS.md` and adds a `W16b decisions` section to `docs/DECISIONS.md`. No new dependency, no migration, no server change.

**Rework round 2** (review `.rpi-tracking/reviews/2027-01-01/wp4-mobile-live-client-review.md`, 2 major, 7 minor). It fixed both majors and every minor:

- F-M1: a `token()` failure while still signed in now reconnects with backoff instead of ending the channel.
- F-M2: `/partner` has its AC-8.5 route-guard case, with a recorded negative control.
- F-m1: a channel that ends for good reads the week once more and shows "Live updates have stopped." with a Resume key.
- F-m6: an `error` frame, or an `unsubscribed` of the pact, ends the channel the same way.
- F-m5: a missing `pong` drops a half-open socket.
- F-m2: the two skeletons have distinct test ids.
- F-m3: the pact going away has a test.
- F-m4: the client and hook tests have negative controls.
- F-m7: `unfollow` and `MAX_TOPICS` stay for the media slice (decision 11).

`node scripts/check.mjs` exits 0 with the slice staged.

## Changes

### Added

- `apps/mobile/features/live/frames.ts`: client and server frame types, `parseServerFrame` (closed allow-list, exact keys, non-empty strings, never throws), `encodeClientFrame`, `topicKey`.
- `apps/mobile/features/live/url.ts`: `liveUrl(base)`, http→ws, https→wss, `/v1/live`; refuses any other scheme or a query.
- `apps/mobile/features/live/backoff.ts`: `backoffMs` (full jitter over `min(30 s, 1 s·2^n)`, floor 500 ms), `HEARTBEAT_MS` 25 s, `RECONNECTING_NOTICE_MS` 5 s.
- `apps/mobile/features/live/client.ts`: `LiveClient`, `LiveSocket`, `SocketFactory`, `Timers`, `defaultTimers`, `LiveStatus`, `MAX_TOPICS` (8).
- `apps/mobile/features/live/fake-socket.ts`: `FakeSocket` and `fakeFactory` for the tests (imports no network API).
- `apps/mobile/features/live/useLive.ts`: the hook (client lifetime, query invalidation, reconnecting notice); the only `new WebSocket` in the app.
- `apps/mobile/features/live/view.ts`: `partnerView(week, partnerId, now)`, pure.
- `apps/mobile/features/live/snaps.ts`: the snap seam (`PartnerSnapItem`, `partnerSnaps` returning no items).
- `apps/mobile/features/live/PartnerSnaps.tsx`: the seam's component, draws nothing.
- `apps/mobile/features/live/PartnerLiveScreen.tsx`: screen 15.
- `apps/mobile/features/live/LiveLink.tsx`: Today's entry link to `/partner`.
- `apps/mobile/features/live/frames.test.ts`, `url.test.ts`, `client.test.ts`, `useLive.test.tsx`, `view.test.ts`, `LiveLink.test.tsx`, `PartnerLiveScreen.test.tsx`, `source-guard.test.ts`: the tests.
- `apps/mobile/app/partner.tsx`: the route file (re-export only).

### Modified

- `apps/mobile/app/_layout.tsx`: `<Stack.Screen name="partner" />` in the `signedIn && hasPact` group, after `chat`; the guard comment names it.
- `apps/mobile/features/today/TodayScreen.tsx`: renders `<LiveLink pact={pact} me={me} />` after `ChatLink`; the header comment names it.
- `apps/mobile/features/today/TodayScreen.test.tsx`: two cases: the live link in an active pact (named, navigates, still one key), and no live link in a pending pact.
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts`: a new `live` group (title, link, idle, next, training, started, error, reconnecting, alone) before `admin`, marked "drafted unattended, for David's read (UX-SPEC 11)".
- `apps/mobile/AGENTS.md`: an Overview sentence, the `app/` row names `partner` among the `hasPact` routes, a `features/live/` row, a Boundaries sentence (socket code only in `features/live/`), and a Conventions bullet (the live client).
- `docs/DECISIONS.md`: `## W16b decisions (slice wp4-mobile-live-client, 2027-01-01)` (decisions 1 to 9) before `## David's decisions`, and one "Spec inconsistencies" bullet (PATTERNS 10 envelope against the server's flat frames).

### Modified in rework round 2

- `apps/mobile/features/live/client.ts`: adds `LiveClientDeps.signedIn`. A rejecting `token()` closes for good only when signed out; otherwise `drop()` closes the socket normally, ignores its late callbacks and backs off. Each `ping` starts a `pong` timer that drops a half-open socket. Header comment updated.
- `apps/mobile/features/live/backoff.ts`: `PONG_TIMEOUT_MS` (10 s).
- `apps/mobile/features/live/useLive.ts`: passes `signedIn`, and `Live` gains `stopped` and `resume()`. An `error` frame or an `unsubscribed` of the pact closes the client, and a close the hook did not ask for reads the week once more. Header comment updated.
- `apps/mobile/features/live/PartnerLiveScreen.tsx`: `Shell` takes the `Live` and shows the stopped line with a Resume key. The pact's skeleton is `partner-loading-pact`; the week's stays `partner-loading`.
- `apps/mobile/features/live/client.test.ts`: the heartbeat test answers its pings, and the signed-out token case passes `signedIn: false`. New cases: a token failure while signed in reconnects, a missing pong drops the socket, and a token settling after its socket was replaced sends nothing (RT11).
- `apps/mobile/features/live/useLive.test.tsx`: `toMatchObject` for the wider `Live`. New cases: the pact going away, the three channel ends with `stopped` and `resume()`, an `unsubscribed` of another topic, a token failure while signed in, and a token failure that signed out.
- `apps/mobile/features/live/PartnerLiveScreen.test.tsx`: the pact's and the week's skeletons each in their own case, plus the stopped line and Resume. The override carries the new fields.
- `apps/mobile/features/pact/routes.test.tsx`: `partner: PartnerRoute` in the route map, the case "/partner does not exist" under `signed in with no pact (AC-8.5)`, and the slice named in the header comment.
- `apps/mobile/lib/i18n/da.ts`, `en.ts`: `live.stopped`, `live.resume`, marked drafted unattended, for David's read.
- `apps/mobile/AGENTS.md`: the live-client convention (pong, the token rule, the stopped state) and the `features/live/` row.
- `docs/DECISIONS.md`: W16b decision 3 amended (the token rule, pong); new decisions 10 (a channel that ends says so) and 11 (`unfollow` and `MAX_TOPICS` stay).

### Removed

- None.

## Validation

### Phase 0: Setup and characterisation

- `npm ci`: pass (exit 0). `uv sync --project services/api`: pass (exit 0).
- Baseline on bf2f5fb before any edit: `npm run lint -w @cotraining/mobile`: pass; `npm run typecheck -w @cotraining/mobile`: pass; `npm test -w @cotraining/mobile`: pass, 130 suites, 2017 tests. The plan's `-w apps/mobile` was run as `-w @cotraining/mobile`, the workspace name CLAUDE.md uses.

### Phase 1: Transport

- `npx jest features/live` (frames, url, client): pass, 3 suites, 58 tests.

### Phase 2: Hook and view model

- `npx jest features/live` (adds useLive): pass, 4 suites, 66 tests. `view.test.ts` passed in the Phase 3 run.

### Phase 3: Screen, seam, entry, routes

- First run of `npx jest features/live features/today`: `PartnerLiveScreen.test.tsx` ran out of memory. The test's `useLive` wrapper passed a new `random` function on every render, so the effect reconnected on every render (a render loop). Fixed in the test with a module-constant `mockRandom`; `LiveDeps` now documents that the seams must keep their identity. A remaining assertion used an API this Testing Library version does not have (`UNSAFE_queryAllByType`) and was removed (the source guard covers images).
- `npx jest features/live features/today components/CameraLivePill.routes lib/i18n`: pass, 12 suites, 250 tests. `-t partner` on the route test: 3 `/partner` cases pass (the route is found on disk and rendered through the real root layout with its seeded pending pact, so no socket opens).
- `npm run lint`: pass. `npm run typecheck`: first failed on the `authed` jest mock's generic type in `useLive.test.tsx`; replaced by a typed generic function that counts calls; then pass.
- Source guard negative control (Step 3.5): appended `console.log('x');` to `client.ts`, and `npx jest features/live/source-guard` failed (1 failed, 23 passed). The line was then removed by truncating exactly that suffix; the sha1 before and after is the same (`a874923d01b5…`), and the guard passed (24 passed).

### Phase 4: Copy and docs

- `lib/i18n/catalogues.test.ts` (in the Phase 3 run): pass. Key parity holds, every new key is used, and no literal copy appears.
- `grep -n "W16b decisions" docs/DECISIONS.md`: line 1249.

### Phase 5: Project-wide validation

- `git -C C:/dev/af-wt/wp4-mobile-live-client add -A apps/mobile docs` (staging only, no commit), then `node scripts/check.mjs`. Run 1: exit 1. Only `mobile test` failed: `lib/auth/no-async-storage.test.ts` (a) found the literal name of the plaintext store in `features/live/source-guard.test.ts` (the plan's Step 3.5 listed it). Not a flake. Fixed by dropping that name from the live guard (the app-wide guard already refuses it) and restaging. Every other step passed: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck.
- Run 2: see the final result below.

- Run 2 (after restaging): `node scripts/check.mjs` exited 0, `check: all 18 steps ok (--fast)`: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (2601 passed, 354 skipped; the skips are in services/api, which this slice does not touch, and their reasons were not investigated), scan, contracts, mobile lint, mobile typecheck, mobile test (138 suites, 2143 tests; the baseline was 130 and 2017), web lint, web typecheck, web test, web build. No flake retry was needed.

- No new dependency: `git diff --cached --stat bf2f5fb -- package-lock.json apps/mobile/package.json` prints nothing.
- Only `apps/mobile`, `docs` and `.rpi-tracking` changed: `git status --short` (staged: `apps/mobile/**`, `docs/DECISIONS.md`; untracked: `.rpi-tracking/`).
- The route sits only under the pact guard: `grep -n 'name="partner"' apps/mobile/app/_layout.tsx` gives line 59, between `<Stack.Protected guard={signedIn && hasPact}>` (line 51) and its closing tag.

### Rework round 2

- `npx jest features/live/client`: the first run failed one case, "pings every heartbeat", because it never answered a ping, so the new pong timer dropped its socket as designed. The test now answers each ping; the run then passed with 27 tests.
- `npx jest features/live`: pass, 8 suites, 133 tests. `npx jest features/pact/routes -t "partner does not exist"`: pass.
- Negative controls, each a temporary mutation restored from a scratchpad copy. The restore was checked with `cmp`, and for `_layout.tsx` with `git diff --quiet` against the index:
  - F-M2: `<Stack.Screen name="partner" />` moved from the `hasPact` group to the `signedIn` group, and the new route case failed. After the restore it passed. (A first attempt matched no test, because Git Bash rewrote the leading `/` of the `-t` pattern into a path. It was rerun without the slash.)
  - C1, token first: a `ping` sent before the token; "sends the token as the first frame" failed.
  - C2, terminal: `TERMINAL` emptied; the three terminal-code cases failed.
  - C3, transient token: `drop()` disabled for a signed-in rejection; both "still signed in" cases (client and hook) failed.
  - C4, session ended: `close()` replaced by `drop()` for a signed-out rejection; the client case failed. The hook's sign-out case still passed, because the sign-out itself closes the hook's client. The client case is that rule's control.
  - C5, pong: the `pong` no longer cleared the timer; the pong case failed.
  - C6, hook close: the cleanup's `client.close()` removed; the sign-out and pact-gone cases failed.
  - C7, error frame: the hook no longer closed on `error` or `unsubscribed`; both cases failed.
- `git -C C:/dev/af-wt/wp4-mobile-live-client add apps/mobile docs` (staging only), then `node scripts/check.mjs`: exit 0 on the first run, `check: all 18 steps ok (--fast)`. Mobile test: 138 suites, 2156 tests. Pytest, lint, typecheck, contracts, secret scan and the web steps all passed. No flake retry was needed.

### Manual verification (pending human)

- The da copy reads naturally. How to verify: David reads the `live` group in `apps/mobile/lib/i18n/da.ts` (and `en.ts`). Status: **pending human verification**
- The partner sees the state change on a device within seconds, against a local API with two synthetic testers. How to verify: run the API and the app locally (no hosted environment), start a session as tester A, and watch `/partner` as tester B. Status: **pending human verification**
- Round 2 copy: `live.stopped` and `live.resume` read naturally in da and en. How to verify: David reads them. Status: **pending human verification**

## Rework 2

Work list: the review log named in STAGE-INPUT `reviewPath` (round 2).

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT3) | `client.ts`, `useLive.ts`, `client.test.ts`, `useLive.test.tsx`, `docs/DECISIONS.md`, `apps/mobile/AGENTS.md` | A rejecting `token()` ends the channel only when `signedIn()` is false. Otherwise the socket is dropped and reconnected with backoff. Tested at client and hook level, with negative controls C3 and C4. Decision 3 and the header comment are updated. |
| F-M2 (RT7) | `features/pact/routes.test.tsx` | Added `partner` to the route map and the case "/partner does not exist" under AC-8.5, and named the slice in the header. The negative control failed with the screen moved out of the guard and passed after the restore. |
| F-m1 (RT2, RT12) | `useLive.ts`, `PartnerLiveScreen.tsx`, catalogues, tests | Adds `stopped` and `resume()`. An end the hook did not ask for reads the week once more, and the screen shows the stopped line and the Resume key. Decision 10. |
| F-m2 (RT8) | `PartnerLiveScreen.tsx`, `PartnerLiveScreen.test.tsx` | The pact's skeleton is now `partner-loading-pact`. The week-skeleton case asserts that the pact answered and the week was requested. |
| F-m3 (RT9) | `useLive.test.tsx` | Rerendering without a pact closes the socket with 1000 and opens no new one; negative control C6. |
| F-m4 (RT10) | none (the controls were run and restored) | Controls C1 to C7, recorded under Validation, Rework round 2. |
| F-m5 (RT15) | `client.ts`, `backoff.ts`, `client.test.ts` | A `pong` is due 10 s after each `ping`, and a missing one drops and reconnects the socket; negative control C5. |
| F-m6 (RT16) | `useLive.ts`, `useLive.test.tsx` | An `error` frame, or an `unsubscribed` of this pact's topic, closes the client, which leads into F-m1's stopped state. Negative control C7. |
| F-m7 (RT17) | `docs/DECISIONS.md` | Kept for the media slice, the review's acceptable option. Decision 11 records it. |
| RT11 (note) | `client.test.ts` | A token settling after its socket was replaced sends nothing; covered because the test was cheap. |

Not addressed: notes RT4 (AppState reconnect), RT5 (the current due slot), RT6 (clock skew), RT13 (4401 with no backoff), RT14 (hosted checks), RT18 and RT19 (documented deviations). None is a finding, and RT4 is already listed as follow-up work in the review. No stray path was found: every dirty path at the start of this round is this slice's.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync --project services/api`: exit 0 |
| Step 0.2 | `[x]` | baseline lint, typecheck, jest 130/2017 green |
| Step 1.1 | `[x]` | `features/live/frames.ts` |
| Step 1.2 | `[x]` | `features/live/url.ts` |
| Step 1.3 | `[x]` | `features/live/backoff.ts` |
| Step 1.4 | `[x]` | `features/live/client.ts` |
| Step 1.5 | `[x]` | `features/live/fake-socket.ts` |
| Step 1.6 | `[x]` | `frames.test.ts`, `url.test.ts`, `client.test.ts` (all 11 listed cases, plus backoff bounds, topic limit, late callbacks, frames before ready) |
| Step 2.1 | `[x]` | `features/live/view.ts` (`now` in ms, see deviations) + `view.test.ts` |
| Step 2.2 | `[x]` | `features/live/useLive.ts` |
| Step 2.3 | `[x]` | `features/live/useLive.test.tsx` |
| Step 3.1 | `[x]` | `snaps.ts`, `PartnerSnaps.tsx` |
| Step 3.2 | `[x]` | `PartnerLiveScreen.tsx` |
| Step 3.3 | `[x]` | `LiveLink.tsx`, `LiveLink.test.tsx` |
| Step 3.4 | `[x]` | `app/partner.tsx`, `app/_layout.tsx`, `TodayScreen.tsx` (+ two cases in `TodayScreen.test.tsx`) |
| Step 3.5 | `[x]` | `source-guard.test.ts`; negative control failed then passed (see Validation) |
| Step 3.6 | `[x]` | `PartnerLiveScreen.test.tsx`: a jest module mock of `./useLive` wraps the real hook with the fake factory |
| Step 4.1 | `[x]` | `lib/i18n/da.ts`, `en.ts` `live` group |
| Step 4.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 4.3 | `[x]` | `docs/DECISIONS.md` W16b section |
| Step 5.1 | `[x]` | `node scripts/check.mjs` with the slice staged (run 2) |
| Step 5.2 | `[x]` | minor fixes inline: the typecheck mock type, the test render loop, the guard naming the plaintext store |
| Step 5.3 | `[x]` | nothing beyond minor; no blocker |
| Rework 2: F-M1 (added) | `[x]` | `client.ts`, `useLive.ts` and their tests |
| Rework 2: F-M2 (added) | `[x]` | `features/pact/routes.test.tsx` |
| Rework 2: F-m1 to F-m7 (added) | `[x]` | see `## Rework 2` |
| Rework 2: check.mjs (added) | `[x]` | exit 0 with the slice staged |

## Additional or Deviating Changes

- The socket and the week read run only in an **active** pact with a partner, not in every pact with a partner.
  - Reason: a session can be live only in an active pact (the same rule as `LiveLink`, plan Step 3.3). It also keeps the route test (which renders `/partner` with a seeded pending pact) from opening a real socket, without editing that test (plan Risks, last-but-one bullet). A pending, paused or completed pact shows "isn't training now" without a next slot.
  - Trace: Steps 2.2, 3.2; DECISIONS W16b decisions 2 and 5.
- `partnerView` takes `now` as epoch milliseconds, not a `Date`.
  - Reason: the repo's clock (`features/plan/clock.ts` `nowMs`, `useNow`) and `slotIsFuture` use milliseconds.
  - Trace: Step 2.1.
- The started time is formatted with `toLocaleTimeString(language, { hour, minute, timeZone: pact.timezone })`, as Today formats its time, with the pact's zone added; the next slot uses `slotText` from `features/plan/week.ts`.
  - Trace: Step 3.2.
- The copy key for "is training now" is `live.training` (the plan called it `live`, which would read `live.live`). No `retry` or `back` key was added: the screen uses the existing `retry` and `ScreenHeader`'s `nav.back`. `live.title` ("Live") was added for the header that `checkEachTest` requires.
  - Trace: Step 4.1.
- The Danish error line is "Kunne ikke hente træningen for {{name}}." rather than the plan's "{{name}}s træning", so a name that ends in s reads correctly.
  - Trace: Step 4.1; for David's read.
- The source guard does not name the plaintext key-value store the plan listed for Step 3.5.
  - Reason: `lib/auth/no-async-storage.test.ts` fails on any source file that names it, this guard included; the app-wide guard already refuses it everywhere.
  - Trace: Step 3.5; check.mjs run 1.
- `LiveClient` ignores a late or repeated callback of a socket that is no longer its current one (a generation counter plus an identity check).
  - Reason: a repeated close of a lost socket would otherwise have scheduled a second reconnect (found while writing `useLive.test.tsx`).
  - Trace: Step 1.4.
- `LiveDeps` documents that each test seam must keep its identity across renders.
  - Reason: the render loop found in Phase 3.
  - Trace: Step 2.2.
- `apps/mobile/AGENTS.md` also got an Overview sentence and `partner` in the `app/` row's `hasPact` list, beyond the plan's Boundaries and Conventions edits.
  - Reason: docs ship with the code; both places list the screens and guarded routes.
  - Trace: Step 4.2.
- DECISIONS: nine decisions (the plan's D1 to D7, with the REST-truth rule and the no-log rule as their own entries) and a "Spec inconsistencies" bullet for PATTERNS 10.
  - Trace: Step 4.3.

- Rework 2: an `unsubscribed` frame of this pact's topic also ends the channel, beyond the review's `error` frame.
  - Reason: it is the same defect as F-m6. The server drops the one subscription, so no update comes, and the screen would look healthy.
  - Trace: F-m6.
- Rework 2: a Resume key, beyond a notice alone.
  - Reason: F-m1 asks that a dead channel not look healthy. Without a way back, the channel could resume only on remount. `resume()` only bumps an effect dependency, and the key needs a label distinct from the week error's Retry.
  - Trace: F-m1; decision 10; two new copy keys, for David's read.

## Blockers

None.

## Release Summary

28 files in `apps/mobile` and `docs`: 20 added (`features/live/` 19, `app/partner.tsx`) and 8 modified (`_layout.tsx`, `TodayScreen.tsx` and its test, both catalogues, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`). No dependency, migration, server, contract or infra change. Nothing deployed. No eas, az, gh or remote call. Nothing committed: the slice is staged in the worktree for the main session. Operator notes:
- The socket opens only on screen 15, only for a signed-in member of an active pact with a partner, and only against `extra.apiBaseUrl` mapped to ws or wss. Hosted builds are https only, so they use wss.
- Under cotraining-D12 the client is for David's devices and the synthetic testers only; real users still wait for C1 to C4.
- The hosted checks are still open (ingress idle timeout against the 25 s ping, AC-4.13's 10 s p90). They belong to the WP4 gate.
- Snaps on screen 15 come with the media slice through `features/live/snaps.ts`.
- Rework round 2 changed 12 files inside that set and added none (`features/pact/routes.test.tsx` was already a tracked file). Screen 15 now has a stopped state with a Resume key, and the client drops a half-open socket 10 s after a missing `pong`.
- Overlap with the parallel slice wp4-dual-capture-module is likely in `lib/i18n/da.ts`, `en.ts`, `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`. Every edit is an addition in its own block, so a rebase can keep both sides.
