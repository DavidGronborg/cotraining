<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: plan:wp2-mobile-invite-terms-today -->
# Implementation Plan: Mobile invite flow, pact terms and Today (screens 3, 4, 5)

**Research:** `.rpi-tracking/research/2026-12-26/wp2-mobile-invite-terms-today-research.md`
**Date:** 2026-12-26
**Task kind:** new - nothing like screens 3 to 5 exists at 2a8fe8e (research Start Gates)
Recurrence verdict: DOWN - the class "content reachable without a pact, or a new route that escapes the camera-live and modal guards" goes down because a `hasPact` `Stack.Protected` guard makes AC-8.5 structural and route-level negative-control tests (file-system enumerated) fail any route a later slice adds outside it; the class "copy numbers drifting from server settings" goes down through a drift test that reads `services/api/cotraining/settings.py`.

Repository: external, `C:/dev/cotraining` (worktree `C:/dev/af-wt/wp2-mobile-invite-terms-today`, branch `run/wp2-mobile-invite-terms-today`). Rules from its `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`; verification `node scripts/check.mjs`. Every path below is relative to the worktree. Ran unattended: the Agent tool was not available, so the planning work was done in this context.

## Overview

Build screens 3 (invite entry and preview), 4 (pact terms and signing) and 5 (Today) in `apps/mobile`, wired to the landed pact API through typed `lib/api/pact.ts` calls and TanStack Query, with a `hasPact` route guard (AC-8.5) and invite deep links mapped by `app/+native-intent.ts`.

## Objectives

### User Requirements

- Screens 3, 4 and 5 as the UX-SPEC names them: create a pact and share its invite code, or enter or open a code and see its preview; the pact terms to accept; and Today — Source: task (STAGE-INPUT `task`), UX-SPEC section 3 rows 3 to 5.
- Wired to the pact API through typed calls in `lib/api` and TanStack Query — Source: task.
- When the signed-in user has no pact, Today offers only the invite path (AC-8.5) — Source: task; SPEC AC-8.5.
- An invite deep link (`cotraining://i/{code}` and the https `/i/{code}` universal link path) opens the preview, signed in or after sign-in — Source: task.
- Use the landed shared components (PactBand, StreakChip, Cast, ScreenHeader) and tokens; the camera-live pill stays mounted as today — Source: task; `apps/mobile/AGENTS.md` Conventions.
- All strings in da and en — Source: task; AC-8.6.
- States per UX-SPEC section 5 (loading, empty, error, offline) with tests — Source: task; UX-SPEC section 5 rows 3, 4, 5.
- File ownership: `apps/mobile` and a new `W5 decisions (slice wp2-mobile-invite-terms-today, 2026-12-26)` section in `docs/DECISIONS.md`; no edit in `services/`, `infra/`, `apps/web` — Source: task.
- D6 bounds: synthetic only; no secrets, ids or keys; no cloud; no git remote; no camera, push or realtime code; no `eas` command — Source: task; CLAUDE.md Rules.
- Verification: `node scripts/check.mjs` exits 0 with this slice's files staged; negative controls: a user with no pact who sees anything but the invite path on Today fails a test; the modal guard and the camera-live route test still cover the new routes — Source: task.

### Derived Objectives

- Bearer calls go through the session's one `authed` wrapper, exposed additively on `SessionState` — Derived from: research Open Decision 1, `apps/mobile/AGENTS.md` Boundaries ("Only `lib/auth/session.ts` touches the token store").
- The terms screen carries the Snaps row (2 or 3, random), the 90-day line, the screenshot line and the partner receive-consent text — Derived from: UX-SPEC section 5 row 4, section 6 "Partner receive-consent (T8)", SPEC AC-2.3, BRIEF line 365.
- An invite code is never persisted and never survives sign-out; it is shown once — Derived from: research Selected Approach 6, `docs/DECISIONS.md` W4 pact-api decision 4.
- Numbers in copy come from constants mirrored from `cotraining.settings`, pinned by a drift test — Derived from: research Open Decision 3, UX-SPEC section 11 copy rules.
- The TopChrome/ScreenHeader double top inset is settled by this slice, the first to adopt `ScreenHeader` — Derived from: research Evidence (`docs/DECISIONS.md` W4 mobile decisions, last bullet).
- The pact cache and the pending invite are cleared on sign-out, so a second account on the device sees nothing of the first — Derived from: research Selected Approach 6 and `_layout.tsx:16` (one module-level `QueryClient`).

## Root Cause and Fix

N/A - new work (task kind `new`), no defect to remove.

## Context

### Files this plan touches

Added:

- `apps/mobile/lib/api/pact.ts` — add: typed calls `listPacts`, `createPact`, `getPact`, `issueInvite`, `signPact`, `previewInvite`, `acceptInvite`, shape guards, `pactErrorKind`
- `apps/mobile/lib/api/pact.test.ts` — add
- `apps/mobile/lib/pact/pending-invite.ts` — add: in-memory Zustand holder for one invite code
- `apps/mobile/lib/pact/pending-invite.test.ts` — add
- `apps/mobile/lib/pact/invite-link.ts` — add: `inviteLink(code)` and `parseInvitePath(path)` / `parseInviteInput(text)` (pure)
- `apps/mobile/lib/pact/invite-link.test.ts` — add
- `apps/mobile/features/pact/rules.ts` — add: mirrored numbers, each with its source line
- `apps/mobile/features/pact/rules.test.ts` — add: drift test against `services/api/cotraining/settings.py` (read as text)
- `apps/mobile/features/pact/queries.ts` — add: `usePacts`, `useCurrentPact`, `useCreatePact`, `useIssueInvite`, `useInvitePreview`, `useAcceptInvite`, `useSignPact`
- `apps/mobile/features/pact/queries.test.tsx` — add
- `apps/mobile/features/pact/Skeleton.tsx` — add: token-built skeleton blocks (no animation)
- `apps/mobile/features/pact/InviteEntryScreen.tsx` and `.test.tsx` — add (route `/invite`)
- `apps/mobile/features/pact/InvitePreviewScreen.tsx` and `.test.tsx` — add (route `/invite/[code]`, screen 3)
- `apps/mobile/features/pact/PactTermsScreen.tsx` and `.test.tsx` — add (route `/pact/terms`, screen 4)
- `apps/mobile/features/pact/routes.test.tsx` — add: guards (AC-8.5), deep link before and after sign-in, sign-out clears
- `apps/mobile/features/today/TodayScreen.tsx` and `.test.tsx` — add (route `/`, screen 5)
- `apps/mobile/app/invite/index.tsx`, `apps/mobile/app/invite/[code].tsx`, `apps/mobile/app/pact/terms.tsx` — add: re-exports only
- `apps/mobile/app/+native-intent.ts` — add: `redirectSystemPath`
- `apps/mobile/features/pact/native-intent.test.ts` — add (tests for `app/+native-intent.ts`; route tests never live in `app/`)

Modified:

- `apps/mobile/app/index.tsx` — re-export `features/today/TodayScreen` instead of `features/home/HomeScreen`
- `apps/mobile/app/_layout.tsx` — new `Stack.Screen`s, `hasPact` guard, pending-invite effect, cache and holder clear on sign-out
- `apps/mobile/lib/auth/session.ts` — additive: `authed` on `SessionState` (Open Decision 1)
- `apps/mobile/lib/auth/session.test.ts` — tests for `authed`
- `apps/mobile/components/ScreenHeader.tsx` — additive prop settling the double inset (Open Decision 2)
- `apps/mobile/components/ScreenHeader.test.tsx` — add if absent, else modify (no test file exists at 2a8fe8e: `components/` listing)
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — mock `lib/api/pact`, seed `authed` and a pact for `/pact/terms`
- `apps/mobile/features/auth/routes.test.tsx` — `/` now renders Today: mock `lib/api/pact`, replace the `da.home.title` landmarks with Today's no-pact landmark, add the new route modules to its route map
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — new groups `invite`, `pactTerms`, `today`
- `apps/mobile/app.config.ts`, `apps/mobile/app.config.test.ts` — `COTRAINING_LINK_DOMAIN` gives `ios.associatedDomains` and `extra.linkDomain`
- `apps/mobile/AGENTS.md` — layout table, configuration table, conventions
- `docs/DECISIONS.md` — new section `## W5 decisions (slice wp2-mobile-invite-terms-today, 2026-12-26)`, placed after the last W4 section and before `## David's decisions`

Read-only references:

- `packages/contracts/src/schema.d.ts:167-200,271-335,435-448,537-560,635-710` — operations and schemas
- `apps/mobile/lib/api/me.ts:190-255`, `apps/mobile/lib/api/http.ts:1-118` — call and error patterns
- `apps/mobile/features/home/HomeScreen.tsx:89-120` — query state pattern
- `apps/mobile/components/PactBand.tsx`, `Cast.tsx`, `ScreenHeader.tsx`, `metrics.ts`, `modal-guard.test.ts`
- `apps/mobile/lib/testing/fixtures.ts` — `opaque()`, `response()`, `me()`
- `services/api/cotraining/settings.py:54-56,65,69-70,110,136-140` — read as text by the drift test only
- `services/api/cotraining/http/invites.py:22-70`, `docs/DECISIONS.md:337-344` — refusal semantics

### Standards to follow

- `apps/mobile/AGENTS.md` Conventions — route files only re-export; every string in both catalogues; no raw colour or size; no URL in a component; pill only in the root layout; no `Modal` outside `LiveAwareModal`, no modal `presentation`; route-level tests outside `app/`.
- `apps/mobile/AGENTS.md` Boundaries — only `session.ts` touches the token store; no camera, push or realtime code; no `eas` command.
- `CLAUDE.md` Rules — no secrets, synthetic data only (`user-synthetic-a`, codes built by `opaque('invite')`), D6 bounds, AC-X12 stop list (this slice changes no pact rule and no camera use).
- UX-SPEC section 11 copy rules — sentence case, "Retry" not "Try again", numbers from config, never shaming.
- `docs/DECISIONS.md` section numbering — W5 section numbers its decisions from 1.

### External dependencies

- `@tanstack/react-query` ^5.108.9, `expo-router` ~58.1.1 (`+native-intent` `redirectSystemPath({path, initial})`, `node_modules/expo-router/build/types.d.ts:20,43`), `react-native` `Share` — all installed; no new dependency, so `package-lock.json` is unchanged.
- `@cotraining/contracts` (workspace) — types only.

## Adjacent Code

- `apps/mobile/features/home/HomeScreen.tsx` — the W1a home; Today replaces it at `/`. It stays unrouted with its test green (research Open Decision 4); its `home.language.*` strings stay because `ProfileScreen.tsx:85` uses them.
- `apps/mobile/features/auth/TopChrome.tsx:18-22` — takes the top inset and, while live, `PILL_CLEARANCE`; it does not change, `ScreenHeader` adapts (Open Decision 2).
- `apps/mobile/lib/api/http.ts:43-54` — `errorFor` drops the 409 `detail`; it does not change: the screens map by `status` only (research Evidence, recommendation "no `http.ts` change").
- `apps/mobile/features/profile/AccountBar` — stays above every signed-in screen; `/profile` stays reachable with no pact (Open Decision 4).
- `apps/web/app/(da)/i/[code]/page.tsx` — the web `/i/{code}` placeholder; untouched (out of ownership, `wp0-web-invite-links`).

## Simplest Version Considered

The smallest change meeting the requirements: three screens calling `fetch` directly, Today switching on an inline query, and an `app/i/[code].tsx` redirect route. It fails three requirements: it needs a second token path (rejected, research Alternative B), a redirect route drops the code while signed out (Alternative C), and an unguarded `/pact/terms` is reachable by URL with no pact (Alternative D). This plan adds the `authed` exposure, the in-memory pending-invite holder plus `+native-intent`, and the `hasPact` guard, each because one requirement needs it; nothing else (no pause, leave, renew, plan week, no NetInfo).

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the worktree's toolchain at the repository root of the worktree: `npm ci` and `uv sync --project services/api`
  - Why: the worktree is fresh (task); CLAUDE.md Commands
  - Success: both exit 0; `node_modules/expo-router/build/types.d.ts` exists
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 0.2: Record the baseline: `npm test -w @cotraining/mobile` passes on the unchanged tree (characterisation of the guards, the pill route test, the modal guard, the catalogue test)
  - Why: brownfield characterisation before change (CLAUDE.md non-negotiable 2); the route and modal tests are acceptance criteria to preserve
  - Success: exit 0; note the pass count in the changes log
  - Validation: `npm test -w @cotraining/mobile`

### [ ] Phase 1: Data layer

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `authed: <T>(call: (bearer: string) => Promise<T>) => Promise<T>` to `SessionState` in `apps/mobile/lib/auth/session.ts:56-71` and return the existing closure (`session.ts:136-148`) from the store object
  - Why: research Selected Approach 2, Open Decision 1
  - Success: no other behaviour changes; `authed` runs the call with the current token, refreshes once on a 401, and signs out with `auth.error.expired` on a second 401
  - Validation: `npm test -w @cotraining/mobile -- lib/auth/session.test.ts` with three new cases (valid token; one 401 then success; two 401s sign out)
- [ ] Step 1.2: Add `apps/mobile/lib/api/pact.ts` mirroring `me.ts:196-255`: each call `(baseUrl, bearer, ..., fetchImpl?)` via `requestJson`, types from `components['schemas']` (`PactResponse`, `PactCreate`, `PactSign`, `InviteResponse`, `InvitePreviewResponse`), shape guards `asPact`, `asPacts`, `asInvite`, `asPreview`; `previewInvite(baseUrl, code, fetchImpl?)` sends no bearer; `encodeURIComponent` on the code and id; `pactErrorKind(err)` returns `'expired'` (404), `'too-many'` (429), `'conflict'` (409), `'network'`, `'unavailable'` (503), `'other'`
  - Why: research Selected Approach 1; Evidence `schema.d.ts`, `invites.py:22-70`
  - Success: `pact.test.ts` covers each call's method, path and body, the missing bearer on the preview, a shape error, and each `pactErrorKind`
  - Validation: `npm test -w @cotraining/mobile -- lib/api/pact.test.ts`
- [ ] Step 1.3: Add `apps/mobile/lib/pact/pending-invite.ts`: a Zustand store `{ code: string | null; hold(code); take(): string | null; clear() }`, memory only (no storage import)
  - Why: research Selected Approach 6 (copies `session.ts:41,114` `pending`)
  - Success: `take()` returns the held code once then null; `clear()` empties; `lib/auth/no-async-storage.test.ts` still passes
  - Validation: `npm test -w @cotraining/mobile -- lib/pact/pending-invite.test.ts lib/auth/no-async-storage.test.ts`
- [ ] Step 1.4: Add `apps/mobile/lib/pact/invite-link.ts`: `parseInvitePath(path)` accepts `/i/{code}`, `i/{code}`, `cotraining://i/{code}` and `https://<any host>/i/{code}` (query and fragment ignored) and returns the code or null; `parseInviteInput(text)` accepts a bare code or any of those links, trimmed; `inviteLink(code)` returns `https://<extra.linkDomain>/i/{code}` when the config carries `linkDomain`, else `cotraining://i/{code}`, reading `expo-constants` like `lib/api/config.ts`
  - Why: task (both link forms); `AGENTS.md` "No URL in a component"; research Selected Approach 3 (`parseInviteInput.ts`), merged into one module with the path parser
  - Success: tests cover each form, an empty or whitespace input, a path with an extra segment (null), and both `inviteLink` branches
  - Validation: `npm test -w @cotraining/mobile -- lib/pact/invite-link.test.ts`
- [ ] Step 1.5: Add `apps/mobile/features/pact/rules.ts` with `SNAPS_PER_SESSION_MIN = 2`, `SNAPS_PER_SESSION_MAX = 3`, `MEDIA_RETENTION_DAYS = 90`, `WEEKLY_TARGET_MIN = 1`, `WEEKLY_TARGET_MAX = 6`, `DEFAULT_LENGTH_WEEKS = 4`, `RELIABILITY_SCALE = 100`, `CONSENT_TEXT_VERSION = 'w5-1'`, each with a comment naming its `settings.py` line; and `rules.test.ts` that reads `services/api/cotraining/settings.py` as text (path from `__dirname`, `\r\n` folded) and fails when any mirrored default differs
  - Why: research Open Decision 3 and 5; UX-SPEC section 11 (numbers from config)
  - Success: test green; a negative control (temporarily set `MEDIA_RETENTION_DAYS = 91`) fails it, then restore with `git checkout --` or the edit reversed
  - Validation: `npm test -w @cotraining/mobile -- features/pact/rules.test.ts`
- [ ] Step 1.6: Add `apps/mobile/features/pact/queries.ts`: query keys `['pacts']`, `['invite', code]`; `usePacts()` (`authed(b => listPacts(apiBaseUrl(), b))`); `useCurrentPact()` returns the first pact whose status is not `ended`, or null; `useCreatePact()` (body `{ length_weeks: DEFAULT_LENGTH_WEEKS }`), `useIssueInvite(pactId)` (result kept in component state only, never in the query cache), `useInvitePreview(code)` (`retry` false on 404 and 429), `useAcceptInvite(code)`, `useSignPact(pactId)`; every mutation invalidates `['pacts']` on success
  - Why: research Selected Approach 3; assumption "has a pact" = status in pending, active, paused, completed (research Scope assumptions)
  - Success: `queries.test.tsx` (QueryClientProvider wrapper, mocked `lib/api/pact`, session `authed` stubbed) shows `useCurrentPact` is null for `[]` and for only-ended pacts, and a mutation invalidates `['pacts']`
  - Validation: `npm test -w @cotraining/mobile -- features/pact/queries.test.tsx`

### [ ] Phase 2: Copy

<!-- parallelizable: false -->

- [ ] Step 2.1: Add groups `invite`, `pactTerms`, `today` to `apps/mobile/lib/i18n/da.ts` and `en.ts` (Danish first, English typed as `typeof da`): entry (create, share, code shown once, enter or paste a code, invalid input), preview (inviter fallback "Not set", reliability `{{score}} of {{scale}}`, terms length with `_one`/`_other`, forfeit fallback, Accept), states ("This invite has expired or been used. Ask for a new link.", "Couldn't load the invite. Retry.", too many previews, "Retry"), terms (Snaps row `{{min}} or {{max}}, random`, kept `{{days}}` days line, the screenshot line `{{partner}} can screenshot a snap. Only share what you'd be fine with them keeping.`, receive-consent "Each of you receives automatic camera snaps from the other's sessions.", weekly target `{{min}} to {{max}}`, Sign, "Couldn't save your signature. Retry.", `Waiting for {{partner}} to sign`, "Waiting for your partner to join"), Today (no-pact heading and the one invite key, Sign the terms, Share invite, "Couldn't refresh. Retry.", last updated `{{time}}`, `{{partner}}'s day is loading`). Numbers enter only by interpolation from `rules.ts`
  - Why: task (da and en); UX-SPEC section 5 rows 3 to 5 and section 6 T8; AC-2.3
  - Success: `lib/i18n/catalogues.test.ts` passes; no digit literal in the new copy for a configured number
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts`

### [ ] Phase 3: Shared header and screens

<!-- parallelizable: false -->

- [ ] Step 3.1: Add an optional prop `underChrome?: boolean` to `apps/mobile/components/ScreenHeader.tsx`: when true the header takes no top inset and no `PILL_CLEARANCE` (TopChrome in the root layout already reserves both); default false keeps today's behaviour; add or extend `components/ScreenHeader.test.tsx` for both values
  - Why: research Evidence (double inset, "this slice adopts `ScreenHeader`, so it settles it"); Open Decision 2
  - Success: with `underChrome` the header's `paddingTop` is 0; without it, unchanged; `components/nav.test.tsx` still passes
  - Validation: `npm test -w @cotraining/mobile -- components/ScreenHeader.test.tsx components/nav.test.tsx`
- [ ] Step 3.2: Add `apps/mobile/features/pact/Skeleton.tsx`: still blocks (no animation, so no reduced-motion branch needed) in `themes.light['surface-sunken']` with `radius` and `space` tokens, `accessibilityLabel` from the catalogue ("Loading")
  - Why: UX-SPEC section 5 (skeletons); AGENTS.md (no raw colour or size)
  - Success: renders with the label; no hex or number literal outside tokens
  - Validation: covered by the screen tests in 3.3 to 3.6
- [ ] Step 3.3: Add `apps/mobile/features/pact/InviteEntryScreen.tsx` (`/invite`): `ScreenHeader` (`underChrome`, back to `/`); with no current pact a "Create a pact" key (`useCreatePact`, then `useIssueInvite`); with a pending pact alone, "Share invite" issues a new code; the issued code shows once with a Share key (`Share.share({ message: inviteLink(code) })` from `react-native`) and is dropped from state on unmount; a text field takes a code or a link (`parseInviteInput`) and navigates to `/invite/{code}`; invalid input shows its words; create or issue failure shows the error text with Retry
  - Why: task (create and share, or enter a code); research Selected Approach 3; W4 pact-api decision 4 (code returned once)
  - Success: `InviteEntryScreen.test.tsx` covers create then share (Share called with the link), the code shown once (gone after remount), enter a code navigates, invalid input, a `network` error with Retry
  - Validation: `npm test -w @cotraining/mobile -- features/pact/InviteEntryScreen.test.tsx`
- [ ] Step 3.4: Add `apps/mobile/features/pact/InvitePreviewScreen.tsx` (`/invite/[code]`, screen 3): takes `code` from `useLocalSearchParams`, calls `pendingInvite.take()` on mount; states: loading = skeleton of the inviter card; 404 = "This invite has expired or been used. Ask for a new link." (also for a 404 or 409 on Accept: the conflict never says who used it); 429 = too-many text; network or 503 = "Couldn't load the invite. Retry."; success = inviter name (fallback "Not set"), reliability `{{score}} of {{scale}}`, length in weeks, forfeit text when set, and an Accept key (`useAcceptInvite`, spinner while pending) that on success replaces to `/pact/terms`
  - Why: UX-SPEC section 5 row 3; AC-2.2; research Evidence `invites.py:22-48`
  - Success: `InvitePreviewScreen.test.tsx` covers each state, the conflict text without any name, a null inviter name, and Accept navigating to `/pact/terms`
  - Validation: `npm test -w @cotraining/mobile -- features/pact/InvitePreviewScreen.test.tsx`
- [ ] Step 3.5: Add `apps/mobile/features/pact/PactTermsScreen.tsx` (`/pact/terms`, screen 4): `ScreenHeader` (`underChrome`, back to `/`); the current pact's terms (length, forfeit), the Snaps row, the 90-day line, the screenshot line and the receive-consent text with the partner's name (fallback "your partner"), a weekly-target picker of buttons `WEEKLY_TARGET_MIN..MAX` with no preselection (Sign disabled until one is picked; each button `accessibilityState.selected`), Sign (`useSignPact`, disabled with spinner while pending); states: only one member = "Waiting for your partner to join" and no Sign key; I signed and partner not = `Waiting for {{partner}} to sign`; both signed or status active = the signed line and a key to Today; sign error = "Couldn't save your signature. Retry." (409 `awaiting_partner` maps to the waiting text by refetching, other 409s to the error text); loading = skeleton
  - Why: UX-SPEC section 5 row 4 and section 6 T8; AC-2.3 (targets 1 to 6, may differ); research Open Decision 5 (consent version kept, not sent)
  - Success: `PactTermsScreen.test.tsx` covers the four lines present in da and en, Sign disabled before a pick, the body `{ weekly_target: n }`, each waiting state, the error with Retry, and no target outside 1 to 6 offered
  - Validation: `npm test -w @cotraining/mobile -- features/pact/PactTermsScreen.test.tsx`
- [ ] Step 3.6: Add `apps/mobile/features/today/TodayScreen.tsx` (`/`, screen 5): `usePacts`; loading = skeleton of both people and the band; no current pact = only an invite heading and one key to `/invite` (no `Cast`, no `PactBand`, no `StreakChip`, no terms key); a pact = `Cast` (you from `useSession` `me.display_name`, partner from `members`, fallback words when missing, `{{partner}}'s day is loading` when the partner is not yet a member), `PactBand` with `state: 'building', weeks: 0` only when `status === 'active'` (none while pending; Open Decision 3), and the one primary key owed: Sign the terms (I have not signed and two members), Share invite (alone in a pending pact), or none; error with no cache = error text with Retry; error with cache = the cached pact plus "Couldn't refresh. Retry." and `Last updated {{time}}` from `dataUpdatedAt`
  - Why: task (AC-8.5, shared components); UX-SPEC section 5 row 5; AC-8.3 (one primary button, the thing owed)
  - Success: `TodayScreen.test.tsx` holds the AC-8.5 negative-control test: with `listPacts` resolving `[]` (and separately only `ended` pacts) the screen shows the invite key and `queryByTestId` finds no `cast`, `pact-band`, `streak-chip` or terms key, and exactly one button besides the account link; plus loading, active pact, pending alone, pending two unsigned, error, stale
  - Validation: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx`

### [ ] Phase 4: Routes, guards and deep links

<!-- parallelizable: false -->

- [ ] Step 4.1: Add route files that only re-export: `apps/mobile/app/invite/index.tsx` (InviteEntryScreen), `apps/mobile/app/invite/[code].tsx` (InvitePreviewScreen), `apps/mobile/app/pact/terms.tsx` (PactTermsScreen); change `apps/mobile/app/index.tsx` to re-export `features/today/TodayScreen`
  - Why: research Selected Approach 4 and Implementation impact; AGENTS.md Conventions
  - Success: each file is one comment and one `export { default } from …` line
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 4.2: In `apps/mobile/app/_layout.tsx`: inside the signed-in guard add `invite/index` and `invite/[code]`; add `<Stack.Protected guard={signedIn && hasPact}><Stack.Screen name="pact/terms" /></Stack.Protected>`, where `hasPact` comes from `useCurrentPact()` (false while loading or on error with no cache); no `presentation` option on any screen; keep `CameraLivePill` and `LiveAnnouncer` where they are
  - Why: research Selected Approach 5; Alternative D (guard makes AC-8.5 structural); AC-4.11
  - Success: signed in with no pact, `/pact/terms` renders Today; with a pact it renders the terms
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx`
- [ ] Step 4.3: In `apps/mobile/app/_layout.tsx` add two effects: when `status` becomes `signed-in` and `pendingInvite.code` is set, `router.replace('/invite/' + code)` (the preview screen takes it); when `status` becomes `signed-out`, `queryClient.clear()` and `pendingInvite.clear()`. Move `queryClient` creation so the effect can reach it (same module-level instance)
  - Why: research Selected Approach 6 and Evidence `_layout.tsx:32` (the guard drops the initial URL while loading or signed out); Derived objective (sign-out clears)
  - Success: a code held while signed out opens its preview right after sign-in; after sign-out the cache and the holder are empty
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx`
- [ ] Step 4.4: Add `apps/mobile/app/+native-intent.ts` exporting `redirectSystemPath({ path, initial })`: when `parseInvitePath(path)` finds a code, `pendingInvite.hold(code)` and return `/invite/{code}`; otherwise return `path` unchanged (never throws: a parse failure returns `path`). Test it in `apps/mobile/features/pact/native-intent.test.ts` (imports `../../app/+native-intent`)
  - Why: research Selected Approach 6, Alternative C; `types.d.ts:20,43`
  - Success: each link form maps and holds the code; other paths (Google's `oauthredirect`, `/profile`) pass through unchanged; `CameraLivePill.routes.test.tsx` still skips the `+` file
  - Validation: `npm test -w @cotraining/mobile -- features/pact/native-intent.test.ts`
- [ ] Step 4.5: Add `apps/mobile/features/pact/routes.test.tsx` (real root layout through `renderRouter`, `lib/api/pact`, `me`, `health`, token store mocked as in `features/auth/routes.test.tsx:1-40`, session seeded with `authed: (call) => call(opaque('access'))`): (a) signed in, no pact: `/`, `/pact/terms` and `/invite/synthetic-x` reachable as listed, `/pact/terms` lands on Today's invite path; (b) with a pact `/pact/terms` renders the terms; (c) signed out with a held code, `/invite/{code}` shows welcome, then setting `signed-in` lands on `/invite/{code}` showing the preview; (d) signed in, a held code opens the preview at once; (e) sign-out clears the held code and the pacts cache
  - Why: task (deep link signed in or after sign-in; AC-8.5 negative control); research Pattern reference `routes.test.tsx`
  - Success: all cases pass; negative control: temporarily change the guard to `signedIn` alone and case (a) fails, then restore
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx`

### [ ] Phase 5: Keep the landed guards covering the new routes

<!-- parallelizable: false -->

- [ ] Step 5.1: In `apps/mobile/components/CameraLivePill.routes.test.tsx`: `jest.mock('../lib/api/pact', …)` with `listPacts` resolving one synthetic pending pact of two members (`pact-demo-1`, `user-synthetic-a`, `user-synthetic-b`, ids from a fixture helper) so `/pact/terms` exists, `previewInvite` resolving a synthetic preview, mutations as `jest.fn()`; `seed()` also sets `authed: async (call) => call(opaque('access'))` for signed-in routes; `afterEach` restores the real `authed`; the route list stays read from the file system
  - Why: research Evidence (`CameraLivePill.routes.test.tsx:36-45,94-111`); task (the camera-live route test still covers the new routes)
  - Success: the enumeration lists `/`, `/invite`, `/invite/synthetic-1`, `/pact/terms`, `/profile`, `/welcome`, `/welcome/age`, `/welcome/dev`; each passes the three cases and `toHavePathname(route)`
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx`
- [ ] Step 5.2: Add a synthetic `pact()` and `invitePreview()` builder to `apps/mobile/lib/testing/fixtures.ts` (UUID-shaped synthetic ids like `me()`'s, names `user-synthetic-a`/`-b`) and use them in every new test
  - Why: CLAUDE.md synthetic data; fixtures convention (research Conventions Observed)
  - Success: no invite code literal anywhere: codes come from `opaque('invite')`; `node scripts/secret-scan.mjs` clean
  - Validation: `node scripts/secret-scan.mjs`
- [ ] Step 5.3: In `apps/mobile/features/auth/routes.test.tsx`: add `jest.mock('../../lib/api/pact', …)` (`listPacts` resolving `[]`), seed `authed` for signed-in cases, add the new route modules to its route map, and replace the three `da.home.title` landmarks (`:63`, `:102`, `:110` in the file's numbering) with Today's no-pact landmark (`da.today.none.title` or the name Step 2.1 gives it); the guard assertions themselves stay as they are
  - Why: `/` now renders Today (Step 4.1); characterisation of the D8 guard must keep passing (CLAUDE.md non-negotiable 2)
  - Success: every case passes with the same pathnames as at 2a8fe8e
  - Validation: `npm test -w @cotraining/mobile -- features/auth/routes.test.tsx`
- [ ] Step 5.4: Run the modal guard with its negative control: `components/modal-guard.test.ts` passes over the new files; temporarily add `options={{ presentation: 'modal' }}` to the `pact/terms` `Stack.Screen` and confirm the guard fails, then restore with `git checkout -- apps/mobile/app/_layout.tsx` only if `_layout.tsx` is committed-clean, else reverse the edit by hand and diff
  - Why: task (the modal guard still covers the new routes); memory note "verify the verification step"
  - Success: green, red with the control, green after restore
  - Validation: `npm test -w @cotraining/mobile -- components/modal-guard.test.ts`

### [ ] Phase 6: Configuration and docs

<!-- parallelizable: false -->

- [ ] Step 6.1: In `apps/mobile/app.config.ts` read `COTRAINING_LINK_DOMAIN`: when set to a bare hostname (letters, digits, dots, hyphens; no scheme, path or port) add `ios.associatedDomains: ['applinks:' + domain]` and `extra.linkDomain: domain`; when unset add neither; a malformed value throws in strict mode and is ignored outside it; extend `app.config.test.ts` with synthetic `links.synthetic.test` for set, unset, malformed (strict and not)
  - Why: research Selected Approach 7, Open Decision 7 (no domain in any file); task (app.config.ts only for associated domains from configuration)
  - Success: `npx expo config --type public` (from `apps/mobile`) unchanged with the variable unset
  - Validation: `npm test -w @cotraining/mobile -- app.config.test.ts`
- [ ] Step 6.2: Update `apps/mobile/AGENTS.md`: overview sentence for W5; layout rows for `features/pact/`, `features/today/`, `lib/pact/`, `lib/api/pact.ts`, the new routes and `+native-intent.ts`; the configuration row for `COTRAINING_LINK_DOMAIN`; conventions: bearer calls go through `useSession` `authed`, `ScreenHeader underChrome` inside the root layout, the pending invite is memory only, `features/home` is unrouted
  - Why: CLAUDE.md non-negotiable 7 (docs ship with code)
  - Success: every new path in this plan appears in the layout table
  - Validation: (manual verification) read the diff
- [ ] Step 6.3: Add `## W5 decisions (slice wp2-mobile-invite-terms-today, 2026-12-26)` to `docs/DECISIONS.md` after the `## W4 decisions (slice wp1-mobile-signin-profile, 2026-12-22)` section and before `## David's decisions`, numbered from 1: `authed` exposed; `ScreenHeader underChrome` settles the inset; `PactBand` placeholder until W6; the mirrored rules and their drift test; consent text version kept, not sent (left over for an API slice); `/profile` reachable with no pact; `COTRAINING_LINK_DOMAIN`; "has a pact" excludes `ended`; first non-ended pact is current; no preselected weekly target; the home screen unrouted; 409 mapped by status only; taken unattended on the plan's recommendations, David may override any
  - Why: task (the named section); research Open Decisions 1 to 7
  - Success: section exists with that exact heading; no other section edited
  - Validation: `git -C . diff --stat docs/DECISIONS.md` shows insertions only

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation with the slice's files staged: `git add apps/mobile docs/DECISIONS.md` (staging only, never commit), then `node scripts/check.mjs`
  - Commands: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, `node scripts/check.mjs`
  - Success: every command exits 0; `git diff --cached --name-only` lists nothing under `services/`, `infra/`, `apps/web/`
- [ ] Step 7.2: Re-run the negative controls of Steps 1.5, 3.6 (temporarily render `PactBand` for no pact: the AC-8.5 test fails), 4.5 and 5.4 and record each red and green in the changes log
- [ ] Step 7.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 7.4: For anything beyond minor (for example `infra/verify.mjs` failing for a missing Bicep CLI, or a router behaviour that differs from the research): stop, document, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- With no pact, Today shows only the invite path — Command: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx` — Traces to: AC-8.5, task negative control
- `/pact/terms` is unreachable with no pact; a deep link opens the preview signed in and after sign-in — Command: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx` — Traces to: task, research Selected Approach 5 and 6
- The camera-live route test enumerates and passes the four new or changed routes — Command: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx` — Traces to: task, AC-4.11
- The modal guard passes over the new files and fails its control — Command: `npm test -w @cotraining/mobile -- components/modal-guard.test.ts` — Traces to: task
- Both catalogues hold the same keys — Command: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` — Traces to: AC-8.6
- Mirrored numbers equal `settings.py` defaults — Command: `npm test -w @cotraining/mobile -- features/pact/rules.test.ts` — Traces to: research Open Decision 3
- No secret-shaped literal — Command: `node scripts/secret-scan.mjs` — Traces to: D6, CLAUDE.md Rules

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- `cotraining://i/{code}` and the universal link open the preview on a development build — How to verify: David, on a device with a build carrying `COTRAINING_LINK_DOMAIN` and an AASA file on that domain — Traces to: research Potential Next Research (no `eas` in this slice)
- Copy reads natively in da and en, never shaming — How to verify: David reads the three screens at gate:experience — Traces to: AC-8.6
- Labels, focus order and dynamic type on a device — How to verify: device check in both languages — Traces to: AC-8.7

## Testing

Characterisation first: Step 0.2 runs the unchanged mobile suite, so the D8 guard (`features/auth/routes.test.tsx`), the pill route test and the modal guard are known green before any change; Step 5.3 keeps the guard assertions and only swaps the home landmark, because `/` now renders Today. New unit tests per module (`pact.test.ts`, `pending-invite.test.ts`, `invite-link.test.ts`, `rules.test.ts`, `queries.test.tsx`, `native-intent.test.ts`), screen tests per state from UX-SPEC section 5 (loading, empty or invalid, error, offline as a `network` `ApiError`, stale with cache, partial), and route tests through the real root layout (`features/pact/routes.test.tsx`, `CameraLivePill.routes.test.tsx`). All fixtures synthetic, codes via `opaque()`. Negative controls: the AC-8.5 Today test against a Today that renders `PactBand` with no pact; the `hasPact` guard removed; a modal presentation on `pact/terms`; a drifted retention constant. Each is reverted and the revert confirmed by a green rerun and an empty `git diff` on the touched line.

Why it was not caught: N/A - new work, no defect

## Falsifiable Verification

- A signed-in user with no pact sees only the invite path on Today. Fails when: `TodayScreen.test.tsx` finds `cast`, `pact-band`, `streak-chip` or a terms key with `listPacts` resolving `[]`, or the negative control (PactBand rendered for no pact) still passes.
- `/pact/terms` cannot be reached without a pact. Fails when: `routes.test.tsx` case (a) shows the terms screen or pathname `/pact/terms` with no pact, or still passes with the guard reduced to `signedIn`.
- An invite link opens the preview signed in, and after sign-in when it arrived signed out. Fails when: `routes.test.tsx` cases (c) or (d) end on any pathname other than `/invite/<code>`, or `native-intent.test.ts` returns the original path for a `cotraining://i/<code>` or `https://<host>/i/<code>` input.
- Every route, the new ones included, shows the camera-live pill while live. Fails when: `CameraLivePill.routes.test.tsx` lacks `/invite`, `/invite/synthetic-1` or `/pact/terms` in its enumeration, or any case finds no `da.camera.name` label.
- No new code imports `Modal` or uses a modal presentation. Fails when: `modal-guard.test.ts` is red, or stays green with the `presentation: 'modal'` control in place.
- The terms screen states the receive-consent, the Snaps row, the 90-day line and the screenshot line in both languages. Fails when: `PactTermsScreen.test.tsx` cannot find any of the four `da` or `en` strings.
- A conflict on an invite never reveals who used it. Fails when: `InvitePreviewScreen.test.tsx` finds any member or inviter name in the 404 or 409 state.
- The invite code is held only in memory and gone after sign-out. Fails when: `routes.test.tsx` case (e) finds `pendingInvite.code` non-null after sign-out, or `no-async-storage.test.ts` is red.
- Nothing outside the slice's ownership changes. Fails when: `git diff --cached --name-only` lists a path under `services/`, `infra/` or `apps/web/`.

## Bug Class and Guard

N/A - new work (task kind `new`); no defect class is fixed.

## Risks

- `redirectSystemPath` may not fire for the custom scheme on a device, or `renderRouter` may not run `+native-intent` — Mitigation: the function is unit-tested directly; the route tests drive the holder plus the layout effect, which do not depend on the router calling it; Alternative C (an `app/i/[code].tsx` redirect) stays the fallback, recorded as a device check for David.
- Real `authed` in route tests would try a refresh with no tokens and sign the seeded user out — Mitigation: Steps 4.5, 5.1, 5.3 seed `authed` as a stub, and `afterEach` restores the real one.
- `hasPact` is false while the pacts query loads, so a cold `/pact/terms` lands on Today first — Mitigation: accepted; Today then offers "Sign the terms" as its one key; recorded in the W5 decisions.
- `infra/verify.mjs` inside `node scripts/check.mjs` needs a Bicep CLI — Mitigation: earlier slices on this machine ran it; if absent, stop at Step 7.4 and report, never skip the step.
- Route suite run time grows with three more routes (about 28 s cold before, `CameraLivePill.routes.test.tsx` comment) — Mitigation: the file-level 60 s timeout already covers per-case time.
- Worktree LF versus main CRLF: the drift test parses `settings.py` text — Mitigation: fold `\r\n` before matching (memory note "Worktree LF, main CRLF").
- `ScreenHeader` is a shared component outside the task's named folders — Mitigation: additive prop with the default unchanged and both branches tested (Open Decision 2).

## Open Decisions (resolve before implementing)

Each was taken unattended on the recommendation below and is recorded in the W5 decisions; David may override any at the plan gate.

- 1. Expose `authed` on `SessionState` (`lib/auth/session.ts`, about five additive lines), outside the task's named folders — Recommended: yes (research Open Decision 1); the only alternative is a second token path, which forks the single-flight refresh. Impact if deferred: no bearer call is possible and the slice cannot proceed.
- 2. Settle the TopChrome/ScreenHeader double inset with an additive `underChrome` prop on `components/ScreenHeader.tsx` — Recommended: yes, TopChrome owns the inset inside the root layout; the default keeps W3 behaviour for a future screen outside it. Alternative: leave `ScreenHeader` out of screens 3 and 4 (drops a component the task names). Impact if deferred: the headers sit one inset plus the pill clearance too low.
- 3. Today's streak with no `streak_state` in the API — Recommended: `PactBand` in `building` with 0 weeks for an `active` pact, none while pending, labelled a placeholder until W6 (research Open Decision 2). Impact if deferred: the band is dropped from Today.
- 4. `/profile` stays reachable with no pact (sign-out lives there) — Recommended: yes; it is an account control, not content (research Open Decision 6). Impact if deferred: none for the build; a stricter reading of AC-8.5 would need a sign-out on the invite path.
- 5. Consent text version: kept as `CONSENT_TEXT_VERSION` in `rules.ts`, not sent (`PactSign` has only `weekly_target`) — Recommended: record as left over, cut a small `services/api` follow-up (research Open Decision 5). Impact if deferred: AC-2.3's "signature records the text version" is not met on the server.
- 6. The universal-link domain from `COTRAINING_LINK_DOMAIN`, unset by default — Recommended: yes (research Open Decision 7); the domain, its AASA file and the device check are David's. Impact if deferred: only the custom scheme works.
- 7. The W1a home screen stays in `features/home`, unrouted — Recommended: keep it, delete in a later slice that owns it (research Open Decision 4). Impact if deferred: none.
- 8. No preselected weekly target on the terms screen (Sign disabled until a pick) — Recommended: yes; the spec names no default target. Impact if deferred: a default would be invented.

## Out of Scope

- Pause, leave and renew UI (AC-2.4, AC-2.5) — Reason: not among screens 3 to 5; the API exists (research Scope).
- Plan week (screen 6) and "Plan your week" as Today's key — Reason: screen 6 is another slice; no plan-week API call is made here.
- Streak and week projection — Reason: no API field until W6 (research Open Decision 2).
- The web `/i/{code}` page and the AASA file — Reason: `apps/web` is outside ownership (`wp0-web-invite-links`).
- Sending the consent text version — Reason: `services/` is outside ownership (Open Decision 5).
- Choosing pact length or forfeit text at create — Reason: the task asks to create and share; the API default is 4 weeks (AC-2.3).
- Network-state offline detection (NetInfo) — Reason: no package installed; offline is a `network` `ApiError` (research Potential Next Research).
- Camera, push, realtime code and any `eas` command — Reason: D6 bounds.
- Device verification of the links — Reason: needs a build, which is David's.
