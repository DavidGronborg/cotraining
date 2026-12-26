<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: implement:wp2-mobile-invite-terms-today -->
# Changes: Mobile invite flow, pact terms and Today (screens 3, 4, 5)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp2-mobile-invite-terms-today-plan.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT `autonomy: pause` names the run's gate mode, not pause-per-phase, which needs a person at each phase boundary)

Repository: external, `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp2-mobile-invite-terms-today`, branch `run/wp2-mobile-invite-terms-today` at 2a8fe8e. Rules come from its `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`, and verification is `node scripts/check.mjs`. Every path below is relative to the worktree. The Agent tool was not available, so all the work was done in this context. Nothing in the platform repository was edited.

## Summary

Screens 3, 4 and 5 of UX-SPEC section 3 are built in `apps/mobile` on the landed W4 pact API:

- **Screens.** The invite entry (`/invite`: create a pact and share its code once, or enter or paste a code or link) and the preview (`/invite/[code]`, screen 3). The pact terms with signing (`/pact/terms`, screen 4): the Snaps row, the 90-day line, the screenshot line and the partner receive-consent, a weekly target from 1 to 6, and the waiting states. Today (`/`, screen 5).
- **Data.** Typed calls in `lib/api/pact.ts` and TanStack Query hooks in `features/pact/queries.ts`. Every signed-in call goes through the session's `authed`, now exposed on `SessionState`.
- **AC-8.5.** A `hasPact` `Stack.Protected` guard makes the rule structural, and Today offers only the invite path when there is no pact.
- **Deep links.** `app/+native-intent.ts` maps `cotraining://i/{code}` and `https://<host>/i/{code}` to the preview. The code is held in memory across sign-in and opened by the root layout once the user is signed in.
- **Components and copy.** The landed `Cast`, `PactBand` and `ScreenHeader` are used, the last with a new `underChrome` prop that settles the double top inset. The camera-live pill stays mounted only in the root layout. Every string is in da and en, and the numbers in copy come from `features/pact/rules.ts`, which a drift test pins to `services/api/cotraining/settings.py`.

`node scripts/check.mjs` exits 0 with the slice staged (18 of 18 steps; mobile 655 tests, up from 485). Each negative control the plan names was run red and then restored green.

**Rework round 2.** The review `.rpi-tracking/reviews/2026-12-26/wp2-mobile-invite-terms-today-review.md` read Needs Rework, with 3 major and 6 minor findings. All nine are fixed:

- An unread profile no longer turns a pair into "alone": a pair is decided from the members (F-M1, F-m1).
- The preview query has `gcTime: 0` and is removed on unmount, and the AGENTS.md rule now says exactly that (F-M2). A cache test inspects keys, data and the mutation cache (F-m2).
- The current pact is chosen by rule, not by the server's oldest-first order (F-M3).
- The invite entry offers a new pact beside a completed one (F-m3).
- Today's paused and completed lines have tests (F-m4).
- The offline preview test runs without the real back-off (F-m5).
- The unused `getPact` is gone (F-m6).

`node scripts/check.mjs` exits 0 again, with 670 mobile tests. See `## Rework 2`.

## Changes

### Added

- `apps/mobile/lib/api/pact.ts`: typed `listPacts`, `createPact`, `getPact`, `issueInvite`, `signPact`, `previewInvite` (no bearer) and `acceptInvite`; shape guards; `pactErrorKind` (404 expired, 429 too-many, 409 conflict, 503 unavailable, network, other).
- `apps/mobile/lib/api/pact.test.ts`: method, path, body and bearer per call; the missing bearer on the preview; shape errors; each `pactErrorKind`.
- `apps/mobile/lib/pact/pending-invite.ts` and `.test.ts`: a memory-only Zustand holder (`hold`, `take` once, `clear`). The test pins its imports to `zustand` alone.
- `apps/mobile/lib/pact/invite-link.ts` and `.test.ts`: `parseInvitePath`, `parseInviteInput` and `inviteLink` (the universal link when `extra.linkDomain` is set, else the scheme).
- `apps/mobile/lib/query-client.ts`: the app's one `QueryClient`, moved out of `_layout.tsx` (see Deviations).
- `apps/mobile/features/pact/rules.ts` and `rules.test.ts`: the mirrored numbers and `CONSENT_TEXT_VERSION`. The test is the drift test against `settings.py` (read as text, `\r\n` folded) plus a no-digit check on the `invite`, `pactTerms` and `today` copy.
- `apps/mobile/features/pact/queries.ts` and `queries.test.tsx`:
  - hooks `usePacts`, `useCurrentPact`, `useCreatePact`, `useIssueInvite`, `useInvitePreview`, `useAcceptInvite` and `useSignPact`;
  - helpers `currentPact` and `sides`;
  - each mutation upserts its pact into `['pacts']`, then invalidates it.
- `apps/mobile/features/pact/Skeleton.tsx`: still, token-built skeleton blocks (card, people).
- `apps/mobile/features/pact/InviteEntryScreen.tsx` and `.test.tsx`: `/invite`.
- `apps/mobile/features/pact/InvitePreviewScreen.tsx` and `.test.tsx`: `/invite/[code]`, screen 3.
- `apps/mobile/features/pact/PactTermsScreen.tsx` and `.test.tsx`: `/pact/terms`, screen 4.
- `apps/mobile/features/pact/native-intent.test.ts`: tests `app/+native-intent.ts`.
- `apps/mobile/features/pact/routes.test.tsx`: the real root layout under `renderRouter`. It covers the AC-8.5 guard (including the loading case that only the guard passes), the deep links before and after sign-in, the flow from accept to the terms, and the clear on sign-out.
- `apps/mobile/features/today/TodayScreen.tsx` and `.test.tsx`: screen 5. The test holds the AC-8.5 negative control.
- `apps/mobile/app/invite/index.tsx`, `apps/mobile/app/invite/[code].tsx`, `apps/mobile/app/pact/terms.tsx`: re-exports only.
- `apps/mobile/app/+native-intent.ts`: `redirectSystemPath`.
- `apps/mobile/components/ScreenHeader.test.tsx`: `underChrome` true, absent and false.

### Modified

- `apps/mobile/lib/auth/session.ts`: `authed` added to `SessionState` and returned from the store (additive).
- `apps/mobile/lib/auth/session.test.ts`: three `authed` cases (valid token; one 401 then success; two 401s sign out).
- `apps/mobile/components/ScreenHeader.tsx`: optional `underChrome` prop. The default is unchanged.
- `apps/mobile/app/_layout.tsx`:
  - the invite routes are added under the signed-in guard, and `pact/terms` gets its own `signedIn && hasPact` guard;
  - an effect opens a held invite code once the user is signed in and the navigation is ready;
  - an effect clears the query cache and the held code only on the step from signed-in to signed-out;
  - the `Stack` moved into a `Routes` child, and the query client comes from `lib/query-client.ts`;
  - the pill and the announcer are unchanged.
- `apps/mobile/app/index.tsx`: re-exports `features/today/TodayScreen`.
- `apps/mobile/lib/i18n/da.ts`, `en.ts`: top-level `loading` and `retry`, and the groups `invite`, `pactTerms` and `today`.
- `apps/mobile/lib/testing/fixtures.ts`: `USER_A`, `USER_B`, `member()`, `pact()`, `twoMembers()` and `invitePreview()`, all synthetic.
- `apps/mobile/components/CameraLivePill.routes.test.tsx`:
  - `lib/api/pact` is mocked;
  - signed-in routes are seeded with `authed` and a synthetic two-member pending pact in the app's query cache, so `/pact/terms` exists;
  - `afterEach` restores `authed` and clears the cache;
  - a new enumeration case asserts that the W5 routes are present. The route list is still read from the file system.
- `apps/mobile/features/auth/routes.test.tsx`: `lib/api/pact` is mocked (`listPacts` gives `[]`), the new routes are in its route map, the cache is cleared before each case, and the two `da.home.title` landmarks are now `da.today.none.title`, the first awaited with `findByText`. The guard assertions are unchanged.
- `apps/mobile/app.config.ts`, `app.config.test.ts`: `COTRAINING_LINK_DOMAIN` gives `ios.associatedDomains` and `extra.linkDomain`. A malformed value throws in strict mode and is ignored outside it. The tests cover set, unset, malformed outside a build (5 forms) and strict mode.
- `apps/mobile/AGENTS.md`: the W5 overview sentence; layout rows for the new routes, `+native-intent.ts`, `features/pact`, `features/today`, `lib/pact`, `lib/query-client.ts` and `lib/api/pact.ts`; the `COTRAINING_LINK_DOMAIN` configuration row; four conventions (`authed`, `underChrome`, the invite code as a credential, the `hasPact` guard and numbers from `rules.ts`).
- `docs/DECISIONS.md`: a new section `## W5 decisions (slice wp2-mobile-invite-terms-today, 2026-12-26)` with 14 decisions, after the last W4 section and before `## David's decisions`. Insertions only (19 lines).

### Removed

- None. `features/home/HomeScreen.tsx` and its test stay, unrouted (W5 decision 11).
- Round 2: `getPact` is removed from `apps/mobile/lib/api/pact.ts`, because nothing called it (F-m6). Its test case went with it.

## Validation

### Phase 0: Install and baseline

- `npm ci` passed. `uv sync --project services/api` passed. `node_modules/expo-router/build/types.d.ts` exists.
- `npm test -w @cotraining/mobile` on the unchanged tree passed: 39 suites, 485 tests. The run started before the first edit. The additive `session.ts` edit landed while it ran and may have been picked up; it changes no existing behaviour.

### Phase 1: Data layer

- `npx jest lib/auth/session.test.ts lib/api/pact.test.ts lib/pact features/pact/rules.test.ts lib/auth/no-async-storage.test.ts` passed (93).
- Drift control: with `MEDIA_RETENTION_DAYS = 91` the test failed (1 of 8), and passed again after the restore. It was re-run at Step 7.2 (1 of 9 red, then green).
- `npx jest features/pact/queries.test.tsx` passed (14).

### Phase 2: Copy

- `npx jest lib/i18n/catalogues.test.ts` passed. The no-digit check in `rules.test.ts` passed.

### Phase 3: Shared header and screens

- `npx jest components/ScreenHeader.test.tsx components/nav.test.tsx features/today` passed.
- `npx jest features/pact/InviteEntryScreen.test.tsx features/pact/InvitePreviewScreen.test.tsx` passed (23).
- `npx jest features/pact/PactTermsScreen.test.tsx` passed (12).
- `npm run typecheck -w @cotraining/mobile` passed.

### Phase 4: Routes, guards and deep links

- `npx jest features/pact/routes.test.tsx features/pact/native-intent.test.ts` passed (routes 12, native intent 11).
- Guard control: with the guard reduced to `signedIn`, case "/pact/terms does not exist while the pacts list is still loading" failed, and all passed after the restore. On the first try the control stayed green; see Deviations.

### Phase 5: Keep the landed guards covering the new routes

- `npx jest components/CameraLivePill.routes.test.tsx` passed (28). It enumerates `/`, `/invite`, `/invite/synthetic-1`, `/pact/terms`, `/profile`, `/welcome`, `/welcome/age` and `/welcome/dev`, each with the three pill cases and `toHavePathname(route)`.
- `npx jest features/auth/routes.test.tsx` passed (9).
- `npx jest components/modal-guard.test.ts` passed (14).
- Modal control: with `options={{ presentation: 'modal' }}` on `pact/terms` the guard failed (1 of 14), and passed after the restore. The control was re-run at Step 7.2 with the same result.
- `node scripts/secret-scan.mjs` passed (it ran inside `check.mjs` over the tracked tree and the staged diff).

### Phase 6: Configuration and docs

- `npx jest app.config.test.ts` passed (127).
- With `COTRAINING_LINK_DOMAIN` unset, `npx expo config --type public` (from `apps/mobile`) carries no `associatedDomains` and no `linkDomain`.
- `git diff --stat docs/DECISIONS.md` shows 19 insertions and 0 deletions.

### Phase 7: Project-wide validation

- `git add apps/mobile docs/DECISIONS.md`: staged only, not committed.
- `npm run lint -w @cotraining/mobile` passed (zero warnings).
- `npm run typecheck -w @cotraining/mobile` passed.
- `npm test -w @cotraining/mobile` passed: 51 suites, 655 tests.
- `node scripts/check.mjs` exited 0 with all 18 steps ok (`--fast`): secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test, web lint, web typecheck, web test, web build.
- `git diff --cached --name-only` lists nothing under `services/`, `infra/` or `apps/web/` (grep exit 1). The 41 staged files are all under `apps/mobile/` plus `docs/DECISIONS.md`.
- Step 7.2 negative controls, each run red and then restored. After the restores, `git diff` between the working tree and the index was empty, and the rerun was green (35 of 35, plus Today 11 of 11).

  | Control | Red | Green after restore |
  |---|---|---|
  | Today renders `PactBand` with no pact | both AC-8.5 cases fail (2 of 11) | 11 of 11 |
  | Retention constant drifted to 91 | 1 of 9 | yes |
  | Modal presentation on `pact/terms` | 1 of 14 | yes |
  | Guard reduced to `signedIn` | 1 of 12 | yes |

### Rework 2: validation

- `npx jest features/pact features/today` passed: 8 suites, 108 tests.
- `npm run lint -w @cotraining/mobile` passed with zero warnings. `npm run typecheck -w @cotraining/mobile` passed.
- `git add apps/mobile docs/DECISIONS.md`, then `node scripts/check.mjs`: exit 0, all 18 steps ok (`--fast`). Mobile: 51 suites, 670 tests. These include the camera-live route test, the modal guard and the AC-8.5 cases.
- `git diff --cached --name-only` shows no path under `services/`, `infra/` or `apps/web/` (grep exit 1). Against 2a8fe8e, `docs/DECISIONS.md` is still insertions only (21 lines).

### Manual verification (pending human)

- `cotraining://i/{code}` and the universal link open the preview on a development build.
  - How to verify: David, on a device with a build carrying `COTRAINING_LINK_DOMAIN` and an association file served on that domain. Open a link while signed out (cold start) and while signed in.
  - Status: **pending human verification**
- Copy reads natively in da and en, and never shames.
  - How to verify: David reads screens 3, 4 and 5 at gate:experience. That includes the Danish screenshot line, the too-many-previews line and the "Invitér eller deltag" key.
  - Status: **pending human verification**
- Labels, focus order and dynamic type on a device.
  - How to verify: a device check in both languages, which includes the weekly-target buttons (number text, a spoken label per target) and the skeleton's progress label.
  - Status: **pending human verification**

## Rework 2

Work list: the open findings of `.rpi-tracking/reviews/2026-12-26/wp2-mobile-invite-terms-today-review.md` (team rows RT1 to RT22; the REQUEST_CHANGES and SUGGEST rows are F-M1 to F-m6). NOTE rows RT7 and RT8 were fixed in passing because the same change covers them. No path outside this work list was changed. Nothing dirty at the start was restored, reverted or deleted. No stray files.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT2) | `apps/mobile/features/pact/queries.ts`, `apps/mobile/features/today/TodayScreen.tsx`, `apps/mobile/features/today/TodayScreen.test.tsx`, `apps/mobile/features/pact/queries.test.tsx`, `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` | `sides` now returns `{ known, mine, partner, alone }`. It decides `alone` from the members who have not left, with or without `myId`. With `me` null and two members in a pending pact, Today shows `pactTerms.meUnknown` ("Couldn't load your profile. Retry.") with Retry (the session's `loadMe`). It offers no Share invite and no Sign. New tests: me null with two members, me null with a partner who left, and three `sides` cases. |
| F-M2 (RT4) | `apps/mobile/features/pact/queries.ts`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` (W5 decision 14) | `useInvitePreview` has `gcTime: 0` and an unmount effect that removes `['invite', code]` exactly. The AGENTS.md rule and decision 14 now say that the code is in the cache only as the preview's key while the screen is mounted. The code and the rule agree. |
| F-m1 (RT3) | `apps/mobile/features/pact/PactTermsScreen.tsx`, `apps/mobile/features/pact/PactTermsScreen.test.tsx` | The same `sides` fix applies. With the profile unread and two members, the terms stay up, the "waiting to join" line and the sign form do not show, and Retry calls `loadMe`. Test added. |
| F-M3 (RT14; RT8) | `apps/mobile/features/pact/queries.ts`, `apps/mobile/features/pact/queries.test.tsx`, `apps/mobile/features/pact/InvitePreviewScreen.tsx`, `apps/mobile/features/pact/InvitePreviewScreen.test.tsx`, `docs/DECISIONS.md` (W5 decision 9 restated) | `currentPact` ranks a running pact (pending, active, paused) above a completed one. Next it prefers the pact whose last join by a member who has not left is latest, then the newest `created_at`. Tests: a two-pact list in server order (oldest first), a renewal beside a completed pact in both orders, and a tie. The preview's Accept redirect now waits until the current pact is the joined one (`current.pact?.id === accept.data.id`), not just any pact. |
| F-m2 (RT5) | `apps/mobile/features/pact/queries.test.tsx` | `cacheText` serialises every query key and its data, and every mutation's key, variables and data. One test covers the issued code: it is never in the query cache, and it leaves the mutation cache once the hook unmounts. A second test checks that a previewed code leaves the cache, key included, on unmount. |
| F-m3 (RT6, RT15; RT7) | `apps/mobile/features/pact/InviteEntryScreen.tsx`, `apps/mobile/features/pact/InviteEntryScreen.test.tsx`, `docs/DECISIONS.md` (new W5 decision 16) | With a completed pact as current, the entry offers Create a pact, which creates a new pact and issues its code. The code field already worked. "Alone" on the entry now comes from `sides`, so it agrees with Today and Terms when a partner has left (RT7). Tests: create beside a completed pact, the profile unread with a partner, and a partner who left. Renewal proper (AC-2.5) stays a later slice's (decision 16). |
| F-m4 (RT11) | `apps/mobile/features/today/TodayScreen.test.tsx` | One `it.each` covers paused and completed: the line, both people, no band, no "waiting to join" line and no key. |
| F-m5 (RT12) | `apps/mobile/features/pact/InvitePreviewScreen.test.tsx` | The test client sets `retryDelay: 0`, so the preview's own retry rule still runs (three calls) with no real back-off. The 8 s wait and the 15 s test timeout are gone. |
| F-m6 (RT18) | `apps/mobile/lib/api/pact.ts`, `apps/mobile/lib/api/pact.test.ts` | `getPact` is dropped (necessity). Its shape case now runs through `createPact`. Path encoding of the pact id is still exercised through `issueInvite` and `signPact`. |

Negative controls this round, each run red on an edited `queries.ts` and then restored byte for byte from a copy (`cmp` clean):

| Control | Red | Green after restore |
|---|---|---|
| `currentPact` back to "first non-ended" | 3 of 21 in `queries.test.tsx` | yes |
| Preview and issue `gcTime` 300000, no unmount removal | 2 of 21 (both cache tests) | yes |
| Unmount removal only dropped (`gcTime` 0 kept) | 1 of 21 (the preview cache test) | yes |
| `sides` without `myId` back to "alone" | 5 of 108 in `features/pact` and `features/today` | yes |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync` |
| Step 0.2 | `[x]` | baseline 485 of 485 |
| Step 1.1 | `[x]` | `lib/auth/session.ts`, `session.test.ts` |
| Step 1.2 | `[x]` | `lib/api/pact.ts` and test |
| Step 1.3 | `[x]` | `lib/pact/pending-invite.ts` and test |
| Step 1.4 | `[x]` | `lib/pact/invite-link.ts` and test |
| Step 1.5 | `[x]` | `features/pact/rules.ts` and drift test; control red then green |
| Step 1.6 | `[x]` | `features/pact/queries.ts` and test; `useIssueInvite` takes the pact id at `mutate` (see Deviations) |
| Step 2.1 | `[x]` | `lib/i18n/da.ts`, `en.ts` |
| Step 3.1 | `[x]` | `components/ScreenHeader.tsx`, `ScreenHeader.test.tsx` |
| Step 3.2 | `[x]` | `features/pact/Skeleton.tsx` |
| Step 3.3 | `[x]` | `InviteEntryScreen` and test |
| Step 3.4 | `[x]` | `InvitePreviewScreen` and test; Accept redirects by render (see Deviations) |
| Step 3.5 | `[x]` | `PactTermsScreen` and test |
| Step 3.6 | `[x]` | `TodayScreen` and test; AC-8.5 control red then green |
| Step 4.1 | `[x]` | route files |
| Step 4.2 | `[x]` | `_layout.tsx` guard |
| Step 4.3 | `[x]` | `_layout.tsx` effects; `queryClient` in `lib/query-client.ts` |
| Step 4.4 | `[x]` | `app/+native-intent.ts`, `features/pact/native-intent.test.ts` |
| Step 4.5 | `[x]` | `features/pact/routes.test.tsx`; guard control red then green after one added case |
| Step 5.1 | `[x]` | `components/CameraLivePill.routes.test.tsx` |
| Step 5.2 | `[x]` | `lib/testing/fixtures.ts`; codes via `opaque('invite')` |
| Step 5.3 | `[x]` | `features/auth/routes.test.tsx` |
| Step 5.4 | `[x]` | modal guard green; control red then green |
| Step 6.1 | `[x]` | `app.config.ts`, `app.config.test.ts` |
| Step 6.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 6.3 | `[x]` | `docs/DECISIONS.md` W5 section |
| Step 7.1 | `[x]` | `node scripts/check.mjs` exit 0 with the slice staged |
| Step 7.2 | `[x]` | four controls red then green |
| Step 7.3 | `[x]` | lint (`import/namespace` in `rules.test.ts`) and type fixes (`Share` mock type, `userEvent` import) inline |
| Step 7.4 | `[x]` | nothing beyond minor; no blocker |
| Rework 2 (added) | `[x]` | F-M1 to F-m6 fixed; see `## Rework 2` |

## Additional or Deviating Changes

- **The query client moved to `lib/query-client.ts`.**
  - What: the module-level `QueryClient` was in `app/_layout.tsx`; it now has its own module, and the layout imports it.
  - Reason: Step 4.3 says to move the client so the effect can reach it. The route tests (`CameraLivePill.routes.test.tsx`, `features/pact/routes.test.tsx`) must also seed `['pacts']` in that same instance, because `/pact/terms` exists only when `hasPact` holds at the first render.
  - Trace: Step 4.3, Step 5.1.
- **`useIssueInvite()` takes the pact id at `mutate(pactId)`.** The plan wrote `useIssueInvite(pactId)`.
  - Reason: "Create a pact" creates the pact and then issues its invite in one press, so the new pact's id is only known after the hook is mounted.
  - Trace: Step 1.6, Step 3.3.
- **Accept redirects by render, not in a mutation callback.**
  - What: `InvitePreviewScreen` renders `<Redirect href="/pact/terms" />` once the accept has succeeded and the pacts list holds the pact, instead of calling `router.replace` in `onSuccess`.
  - Reason: a navigation in the same tick as the mutation could run before the root layout's `hasPact` guard adds the route. The routes test "accepting an invite opens the terms" covers it.
  - Trace: Step 3.4.
- **A route case was added that only the guard can pass.**
  - What: the first run of the Step 4.5 control (guard reduced to `signedIn`) stayed green. The terms screen's own `<Redirect href="/">` for no pact also sent the user back to Today once the list had answered, which masked the guard. The added case, "/pact/terms does not exist while the pacts list is still loading", checks the guard alone, and the control now fails on it.
  - Reason: a control that stays green proves nothing (the platform memory note "verify the verification step").
  - Trace: Step 4.5, Step 7.2.
- **The sign-out clear runs only on the step from signed-in to signed-out.**
  - What: the clear watches the previous status. It does not fire on every `signed-out` render, as Step 4.3's wording ("when status becomes signed-out") could be read.
  - Reason: a code held while signed out (a link at a cold start) must survive until sign-in. Clearing on any `signed-out` would drop it at once. The routes test "a code held while signed out survives until sign-in" covers it.
  - Trace: Step 4.3.
- **The redirect effect waits for the navigation to be ready.** It runs only when `useRootNavigationState()?.key` is defined.
  - Reason: expo-router refuses a navigation before the root navigator mounts.
  - Trace: Step 4.3.
- **No `{{partner}}'s day is loading` string.**
  - What: Step 2.1 named it. The slice has no partner-day data (no day or week API until W6), so no screen state would show it. Alone in a pending pact, Today says "Waiting for your partner to join" (UX-SPEC 5's "Waiting for Mette" pattern), and a nameless partner reads "Your partner". The string comes with the slice that serves partner-day data.
  - Trace: Step 2.1, Step 3.6.
- **Extra copy keys and a Retry label.**
  - What: top-level `loading` and `retry`, `invite.inPact` (a user who already has a partner opens `/invite`), `invite.error.load`, `invite.preview.acceptError`, `pactTerms.loadError`, `today.loadError`, `today.paused` and `today.completed`. In the invite entry, the failed create or issue keeps the same key relabelled "Retry" instead of adding a second button.
  - Reason: UX-SPEC 5 says nothing renders blank, and a missing value shows its words. AC-8.3 asks for one primary button per screen.
  - Trace: Step 2.1, Step 3.3.
- **The Danish screenshot line names the partner twice** through `{{partner}}` and `{{partnerAgain}}`, so the fallback is "Din partner" at the start of the sentence and "din partner" in its middle. English uses "them".
  - Trace: Step 2.1, Step 3.5.
- **The preview's network retry is slower than its test default.**
  - What: the preview query retries a network or 503 failure twice with TanStack's back-off, about 3 seconds in all, and does not retry 404 or 429. The screen test waits up to 8 seconds, with a 15-second test timeout.
  - Trace: Step 1.6, Step 3.4.
- **The `features/auth/routes.test.tsx` landmark is awaited.** The plan named three `da.home.title` landmarks; the file had two. The first is now `await screen.findByText(...)`, because Today reads the pacts list before its heading shows. The guard assertions are unchanged.
  - Trace: Step 5.3.
- **A no-digit copy check was added to `rules.test.ts`.**
  - What: it fails when the `invite`, `pactTerms` or `today` groups hold a digit in either language.
  - Reason: this turns Step 2.1's success line ("no digit literal in the new copy for a configured number") into a test.
  - Trace: Step 2.1.
- **STATUS.json was not written.** STAGE-INPUT `writes` is `**`, but this worktree has no `delivery/` folder, and the task forbids editing the platform repository, which holds `delivery/cotraining/`.
  - Trace: out-of-band (agent procedure step 6).

## Blockers

None.

## Release Summary

- **Round 2.**
  - The staged set is the same 41 files, and `getPact` is gone from `lib/api/pact.ts`.
  - One new copy key, in both languages: `pactTerms.meUnknown`.
  - W5 decisions 9 and 14 are restated, and decisions 15 and 16 are new.
  - One product question is open for David (W5 decision 9): may a user hold more than one running pact, or should the API refuse a second?

- **Files.** 41 files are staged: 27 added and 14 modified, all under `apps/mobile/` plus `docs/DECISIONS.md`. There is no change under `services/`, `infra/` or `apps/web/`, and no new dependency, so `package-lock.json` is unchanged. The changes log under `.rpi-tracking/` is not staged.
- **Operator notes.**
  - Nothing deploys. `COTRAINING_LINK_DOMAIN` is new and unset by default. To turn on the universal link, David sets it to the bare host in the EAS profile environment and serves the association file on that host; the web slice `wp0-web-invite-links` owns that.
  - Until then, shared links use `cotraining://i/{code}`.
- **Left over for other slices** (W5 decisions 3, 5 and 8):
  - sending the consent text version with a signature (`services/api`);
  - a server `streak_state` for Today's band (W6);
  - a device check of both link forms. The fallback, if `redirectSystemPath` does not fire for the custom scheme, is an `app/i/[code].tsx` redirect route.
- **Before merge.** Characterisation is unchanged: the D8 guard, the pill route test (now 8 routes), the modal guard and the catalogue test all pass.
