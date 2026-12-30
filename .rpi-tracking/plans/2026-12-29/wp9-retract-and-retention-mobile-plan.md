<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: plan:wp9-retract-and-retention-mobile -->
# Implementation Plan: wp9-retract-and-retention-mobile (Settings: Download my data and Delete my account; screen 24 a named follow-up)

**Research:** `.rpi-tracking/research/2026-12-29/wp9-retract-and-retention-mobile-research.md`
**Date:** 2026-12-29
**Task kind:** change - STAGE-INPUT `taskKind`; it adds two controls to the existing Settings screen (22) and a new API client file
Recurrence verdict: DOWN - the class "app copy and calls drifting from the API's real numbers and shapes" goes down by mirrored settings constants with a drift test, shape guards on every answer and tests that mock the exact contract shapes

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp9-retract-and-retention-mobile`, branch `run/wp9-retract-and-retention-mobile`, base b9c0a5e. Every path below is relative to the worktree. Build, test and lint commands come from the worktree's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`), never the platform's. Unattended run: the Selected Approach of the research is planned as recommended; every choice nobody could be asked about is under Open Decisions and in the slice's DECISIONS section, overridable by David at the gate. This plan was written in the planner's own context (no Agent tool).

## Overview

Add a "Your data" section to Settings (screen 22) with "Download my data" (request an export, show ready or expired with its expiry, open the file only through an injected port) and "Delete my account" (an inline confirmation that states what is deleted and within how many days, then signs out), on a new typed client `lib/api/account.ts` for `DELETE /v1/me`, `POST /v1/me/export`, `GET /v1/me/exports/{id}` and its `/file` route; screen 24 (retract a snap) is recorded as a named follow-up.

## Objectives

### User Requirements

- "the mobile half of erasure and export in Settings: 'Download my data' (request an export, show its state, open the ready link) and 'Delete my account' (a confirm step that says what is deleted and when, per AC-9.2's 30 days; signs out afterwards)" — Source: STAGE-INPUT `task`
- "Build lib/api calls against the API's actual request and response shapes and error codes, mocked in tests; anything the contract leaves unclear is a VERIFY item." — Source: STAGE-INPUT `task`
- "Screen 24 (retracting a snap) needs the media pipeline, which D6 holds: build no camera or media I/O; either build screen 24 against an existing port with a stub, or leave it as a named follow-up in the slice's DECISIONS section, whichever the spec allows without inventing." — Source: STAGE-INPUT `task`
- "New Danish and English copy goes through the copy catalogue (lib/i18n) and is marked for David's read." — Source: STAGE-INPUT `task`
- "Accessibility per the a11y checks the repo runs (checkEachTest)." — Source: STAGE-INPUT `task`
- "Add the slice's own DECISIONS section." — Source: STAGE-INPUT `task`
- "The plan must list every file it writes, tests included." — Source: STAGE-INPUT `task`
- Bounds (D6): no camera, media, push or realtime I/O; no real users; synthetic only (`lib/testing/fixtures`); no secrets; no deploy, az, gh or eas call; no git remote; no edit to `services/`, `scripts/spikes/` or `infra/`. — Source: STAGE-INPUT `task`
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT `task`

### Derived Objectives

- The new calls live in their own file so every existing `jest.mock('../../lib/api/me', ...)` stays intact — Derived from: research §Alternatives A
- The ready export is opened only through a port (`ExportFileOpener`) with no adapter in this slice, because the file route needs a bearer and a zip cannot go through a browser link or `requestJson` — Derived from: research §Selected Approach, §Alternatives B and C, Evidence `me.py:273-302`, `http.ts:97`
- The 30 days and 24 hours in copy come from `features/account/rules.ts`, mirrored from `services/api/cotraining/settings.py` with a drift test — Derived from: research §Conventions (mirrored numbers), `settings.py:171,173`
- Confirmations are inline (no Modal), safe choice first, nothing auto-focused — Derived from: research §Alternatives E, `UX-SPEC.md:206`, `apps/mobile/AGENTS.md:97`
- No copy promises a link or a mail for the export, and the delete copy does not say "your snaps are deleted now" — Derived from: research §Open Decisions (export wording, delete timing)
- The Settings WP9 negative control narrows to the WP7 (push) part only — Derived from: research Evidence `SettingsScreen.test.tsx:86,263,276-278`
- Docs ship with the code: `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`, `docs/STORE-METADATA.md:155` — Derived from: research §Implementation impact; CLAUDE.md non-negotiable 7

## Root Cause and Fix

N/A - a change, not a bug: Settings gains controls the earlier slice deliberately left out (`SettingsScreen.tsx:1-10`).

## Context

### Files this plan touches

Added (all under `apps/mobile/`):

- `apps/mobile/lib/api/account.ts` — add: `requestErasure`, `requestExport`, `getExport`, `getExportFile`, shape guards `asErasure` and `asExport`, `accountErrorKind`
- `apps/mobile/lib/api/account.test.ts` — add: the calls' URLs, methods, bearer, shapes, refusals
- `apps/mobile/features/account/rules.ts` — add: `ERASURE_COMPLETION_DAYS = 30`, `EXPORT_TTL_HOURS = 24`
- `apps/mobile/features/account/rules.test.ts` — add: drift test against `settings.py`, and no digit in the `account` copy
- `apps/mobile/features/account/view.ts` — add: pure `exportState(exp, now)` and `expiryText(iso, language)`
- `apps/mobile/features/account/view.test.ts` — add
- `apps/mobile/features/account/export-file.ts` — add: the `ExportFileOpener` port type, `ExportFileContext` (default `null`) and `useExportFileOpener()`
- `apps/mobile/features/account/queries.ts` — add: `useRequestErasure`, `useRequestExport` through `useSession` `authed`
- `apps/mobile/features/account/DeleteAccountPanel.tsx` — add
- `apps/mobile/features/account/DeleteAccountPanel.test.tsx` — add
- `apps/mobile/features/account/DownloadDataPanel.tsx` — add
- `apps/mobile/features/account/DownloadDataPanel.test.tsx` — add

Modified:

- `apps/mobile/lib/api/http.ts` — modify: export the existing `errorFor` (one keyword) so `getExportFile` maps a non-2xx answer exactly as `requestJson` does
- `apps/mobile/lib/i18n/da.ts` — modify: a new top-level `account` block, marked for David's read
- `apps/mobile/lib/i18n/en.ts` — modify: the same block in English
- `apps/mobile/features/settings/SettingsScreen.tsx` — modify: mount the section; header comment
- `apps/mobile/features/settings/SettingsScreen.test.tsx` — modify: QueryClient wrapper, `lib/api/account` mock, the negative control narrowed to push, a positive render test
- `apps/mobile/AGENTS.md` — modify: overview sentence, layout rows for `features/account/` and `features/settings/`
- `docs/DECISIONS.md` — modify: new section `## W11 decisions (slice wp9-retract-and-retention-mobile, 2026-12-29)` before `## David's decisions` (line 891)
- `docs/STORE-METADATA.md` — modify: line 155, the in-app screens are no longer open (the file opener and the web link stay open)

Read-only references:

- `services/api/cotraining/http/me.py:30-39,128-133,152-155,219-302` — the routes, shapes and refusals
- `services/api/cotraining/settings.py:171,173,180` — `erasure_completion_days`, `export_ttl_hours`, `export_reuse_minutes`
- `packages/contracts/src/schema.d.ts:1146-1175` — `ErasureResponse`, `ExportResponse` (generated)
- `apps/mobile/lib/api/report.ts`, `apps/mobile/features/report/queries.ts`, `apps/mobile/features/report/BlockPanel.tsx`, `apps/mobile/features/report/BlockPanel.test.tsx` — patterns
- `apps/mobile/features/streak/rules.ts`, `apps/mobile/features/streak/rules.test.ts` — the drift-test pattern
- `apps/mobile/lib/auth/session.ts:152-160,306-322` — `authed` and `signOut`
- `apps/mobile/lib/testing/a11y.ts`, `apps/mobile/lib/testing/fixtures.ts` — `checkEachTest`, `opaque`, `BASE`, `response`, `USER_A`
- `apps/mobile/lib/i18n/catalogues.test.ts` — the catalogue rules the new block must pass
- `apps/mobile/features/admin/AdminReportsScreen.tsx:31` — the date-time formatting pattern
- `delivery/cotraining/SPEC.md:221,252`, `delivery/cotraining/design/UX-SPEC.md:113,124,156,195,206,215,257` — AC-9.2, Settings states, destructive pattern, screen 24
- `docs/DECISIONS.md:832-890` — the W10 erasure section (items 1, 2, 7, 13, 14 A1-A3)

Not touched: `services/`, `scripts/spikes/`, `infra/`, `packages/contracts` (generated), `apps/mobile/package.json` and `package-lock.json` (no dependency is added), `app/` routes (both controls sit on `/settings`).

### Standards to follow

- `CLAUDE.md` (worktree) — the commands, synthetic data only (`:78`), no camera or media code until C1-C4 (`:79`), `Repeat threshold: 3` (`:85`)
- `apps/mobile/AGENTS.md:90` — contract types only from `@cotraining/contracts`, never hand-written
- `apps/mobile/AGENTS.md:91` — every screen string through the catalogue, da and en, `en` typed as `typeof da`
- `apps/mobile/AGENTS.md:92` — panels live in `features/`, routes only re-export
- `apps/mobile/AGENTS.md:97` — no `Modal` outside `LiveAwareModal`; confirmations inline
- `apps/mobile/AGENTS.md:100` — bearer calls only through `useSession` `authed`
- `apps/mobile/AGENTS.md:103-106` — numbers in copy by interpolation from a mirrored `rules.ts`
- `apps/mobile/AGENTS.md:110` — accessibility: label, role, `minHeight` 44 pt targets through the shared `ui.tsx` controls, `header` role on section titles, `checkEachTest()` in every `describe` (`{ header: false }` in a component test), `useAnnounce` plus `accessibilityLiveRegion="polite"` for a line after an action, no `numberOfLines` or font-scaling overrides
- `UX-SPEC.md:206,215` — destructive confirmation: consequence and scope stated, the button names the action, the safe choice first and never auto-focused
- `docs/DECISIONS.md:783,832` — a slice's section is `## W<n> decisions (slice <slug>, <date>)`, numbered, each choice marked unattended and overridable
- The worktree is LF; a source-text test folds `\r\n` first (the `rules.test.ts` pattern does)

### External dependencies

- None new. `@tanstack/react-query`, `react-i18next`, `expo-router` and `@testing-library/react-native` are already in `apps/mobile/package.json`. No `expo-file-system`, `expo-sharing` (research §External).

## Adjacent Code

- `apps/mobile/lib/api/me.ts:36-60` — the other `/v1/me` client; not changed, because tests mock it as exactly `{ getMe, updateMe }` (`SettingsScreen.test.tsx:46`) (research §Alternatives A).
- `apps/mobile/lib/api/http.ts:46-61` (`errorFor`) — gains `export` only; `requestJson` behaviour is unchanged, and `http.test.ts` keeps passing as it stands.
- `apps/mobile/lib/auth/session.ts:306-322` (`signOut`) — called after the 202, not changed: its best-effort API sign-out fails harmlessly (the refresh token is already revoked, `DECISIONS.md:850`) and the device clears the pair; the layout's sign-out cache clear then forgets every query.
- `apps/mobile/lib/auth/session.ts:152-160` (`authed`) — not changed; a lost 202 followed by a second Delete answers 401 twice and signs out with `auth.error.expired` (research §Open Decisions "A lost 202").
- `apps/mobile/features/settings/SettingsScreen.tsx:88-139` (`SettingsBody`) — changes: the section is mounted between the policies block and sign-out.
- `apps/mobile/features/settings/SettingsScreen.test.tsx:86,263-279` — changes: the WP9 half of the negative control is retired by this slice; the WP7 (push) half stays.
- `apps/mobile/app/_layout.tsx` — not changed: it already provides `QueryClientProvider` and clears the cache on sign-out.

## Simplest Version Considered

The smallest change: two buttons in `SettingsBody` calling `requestJson` directly, a ready line, and a Delete with a confirm. It would break the bearer rule (`authed` through a query hook), put numbers as literals in copy, and leave the export with no way to the file and no record of why. This plan adds, each for a cited reason: a typed client with shape guards (contract fidelity, the task's "actual shapes"), mirrored numbers with a drift test (AC-9.2's 30 days can never silently differ from `settings.py`), a port for the file opener (the bearer-only zip route, research §Alternatives B, C), and a pure `view.ts` (expiry and state testable without rendering). It adds no new route, no dependency, no `getExport` polling hook and no screen 24.

## Implementation Checklist

### [ ] Phase 0: Install

<!-- parallelizable: false -->

- [ ] Step 0.1: Run `npm ci` at the worktree root (`node_modules` is absent).
  - Why: research header; worktree `CLAUDE.md:37`
  - Success: `apps/mobile/node_modules` (or the root hoisted `node_modules`) exists; `package-lock.json` is unchanged (`git -C C:/dev/af-wt/wp9-retract-and-retention-mobile status --short package-lock.json` prints nothing)
  - Validation: `npm ci`

### [ ] Phase 1: API client

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `export` to `function errorFor` at `apps/mobile/lib/api/http.ts:46`, with a one-line comment that `account.ts`'s file call maps refusals through it.
  - Why: research Evidence `http.ts:97` (the zip cannot go through `requestJson`), §Selected Approach (`getExportFile`)
  - Success: `errorFor` is exported; no other line of `http.ts` changes
  - Validation: `npm test -w @cotraining/mobile -- lib/api/http.test.ts`
- [ ] Step 1.2: Create `apps/mobile/lib/api/account.ts` in the pattern of `lib/api/report.ts`: a header comment naming the four routes (`me.py:219-302`), their refusals (401 and 503 on every route; 404 no such user, another user's or an unknown or expired export; no documented 409), A1 (after the 202 every route answers 401, `DECISIONS.md:850`) and A3 (a ready export under 60 minutes old is returned again, `:853`); types `ErasureResponse = Schemas['ErasureResponse']`, `ExportResponse = Schemas['ExportResponse']`, `ExportStatus = ExportResponse['status']` from `@cotraining/contracts`; and:
  - `asErasure(body)`: throws `ApiError('shape', ...)` unless `erasure_request_id` is a string; returns `{ erasure_request_id }`.
  - `asExport(body)`: throws `shape` unless `export_id`, `created_at`, `expires_at` are strings, `size_bytes` a number and `status` is `'ready'` or `'expired'`.
  - `requestErasure(baseUrl, bearer, fetchImpl?)`: `requestJson(baseUrl, 'DELETE', '/v1/me', undefined, { fetchImpl, bearer })` through `asErasure`.
  - `requestExport(baseUrl, bearer, fetchImpl?)`: `POST /v1/me/export`, no body, through `asExport`.
  - `getExport(baseUrl, bearer, exportId, fetchImpl?)`: `GET /v1/me/exports/${encodeURIComponent(exportId)}` through `asExport`.
  - `getExportFile(baseUrl, bearer, exportId, fetchImpl = fetch)`: `GET .../file` with `Accept: application/zip` and `Authorization: Bearer`; a thrown fetch is `ApiError('network')`; a non-2xx is `errorFor(status, parsedJsonOrUndefined, what)`; a 2xx whose `content-type` does not start with `application/zip` is `shape`; resolves `{ bytes: ArrayBuffer }` from `res.arrayBuffer()`. Comment: no adapter calls it in this slice (the port, Phase 3).
  - `type AccountErrorKind = 'network' | 'unavailable' | 'gone' | 'other'` and `accountErrorKind(err)`: not an `ApiError` → `other`; `network` → `network`; `unavailable` (503) → `unavailable`; 404 → `gone`; else `other`.
  - Why: user requirement "lib/api calls against the API's actual request and response shapes and error codes"; research §Selected Approach, Evidence `me.py`, `schema.d.ts:1146-1175`
  - Success: the file type-checks with no hand-written contract type
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.3: Create `apps/mobile/lib/api/account.test.ts`, mirroring `http.test.ts` and `report.test.ts` (fixtures `BASE`, `opaque`, `response`; a local fake response with `ok`, `status`, `headers.get` and `arrayBuffer` for the file route). Cases: each call's URL, method, no body and `Bearer` header; `requestErasure` resolves the id from a 202; `requestExport` resolves the full shape from a 202 with status `ready`; `getExport` encodes the id; each shape guard refuses a missing field and an unknown status (`'preparing'`) as `shape`; 401, 404 and 503 map to `unauthorized`, `not-found`, `unavailable`; `getExportFile` resolves the bytes on a 200 zip, refuses a JSON 200 as `shape`, maps 404 to `not-found`, a rejected fetch to `network`; `accountErrorKind` for network, 503, 404, 500 and a plain `Error`. All ids synthetic (`opaque`, fixture uuids).
  - Why: user requirement "mocked in tests"; research §Evidence
  - Success: every case passes; no case reaches a network
  - Validation: `npm test -w @cotraining/mobile -- lib/api/account.test.ts`

### [ ] Phase 2: Numbers, view and copy

<!-- parallelizable: false -->

- [ ] Step 2.1: Create `apps/mobile/features/account/rules.ts`: header comment in the pattern of `features/streak/rules.ts` (mirrors `services/api/cotraining/settings.py`; copy never holds the number; this slice's DECISIONS); `export const ERASURE_COMPLETION_DAYS = 30;` (settings `erasure_completion_days`, SPEC AC-9.2) and `export const EXPORT_TTL_HOURS = 24;` (settings `export_ttl_hours`).
  - Why: research Evidence `settings.py:171,173`; §Conventions mirrored numbers
  - Success: both constants exported
  - Validation: Step 2.2's test
- [ ] Step 2.2: Create `apps/mobile/features/account/rules.test.ts` in the pattern of `features/streak/rules.test.ts`: read `settings.py` as text with `\r\n` folded; `it.each` that each constant equals its `int` default; and a second `describe` that no leaf of `da.account` or `en.account` contains a digit (`/\d/`), so the numbers come only by interpolation.
  - Why: research §Conventions; AGENTS.md:103-106
  - Success: passes; changing a constant to 31 fails it (negative control, Testing)
  - Validation: `npm test -w @cotraining/mobile -- features/account/rules.test.ts`
- [ ] Step 2.3: Create `apps/mobile/features/account/view.ts` (pure, `now` passed in): `exportState(exp: ExportResponse, now: Date): 'ready' | 'expired'` (`expired` when `status === 'expired'` or `Date.parse(exp.expires_at) <= now.getTime()`), and `expiryText(iso: string, language: string): string` with `new Date(iso).toLocaleString(language, { dateStyle: 'medium', timeStyle: 'short' })` (the `AdminReportsScreen.tsx:31` pattern).
  - Why: user requirement "show its state"; research Evidence `me.py:128-133` (only `ready` and `expired`; no preparing state)
  - Success: functions exported, no React import
  - Validation: Step 2.4's test
- [ ] Step 2.4: Create `apps/mobile/features/account/view.test.ts`: `exportState` ready before expiry, expired at and after `expires_at`, expired when the server says so even before the time; `expiryText` equals `toLocaleString` with the same options for `da` and `en` on a fixed synthetic ISO time.
  - Why: as Step 2.3
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/account/view.test.ts`
- [ ] Step 2.5: Add a top-level `account` block to `apps/mobile/lib/i18n/da.ts`, after the `settings` block, preceded by a comment in the `en.ts:480` style: "Screen 22's data section (W11, wp9-retract-and-retention-mobile; AC-9.2, UX-SPEC 5 and 9). Awaits David's and counsel's read. Numbers by interpolation from features/account/rules.ts." Keys (Danish wording by the implementer in the catalogue's register; no digit; no word matching `/push|notifikation|notification/i`):
  - `title` (section header, "Dine data"), `intro` (what export and deletion are, one line);
  - `export.action` ("Download mine data"), `export.note` (the file holds your profile, pacts and history and is kept for `{{hours}}` hours; it promises no link or mail), `export.ready` (`Klar til download indtil {{until}}.`), `export.open` ("Åbn filen"), `export.notHere` (the file cannot be opened in this version of the app yet; it is ready on the server until it expires), `export.expired` ("Downloaden er udløbet."), `export.again` ("Bestil igen"), `export.error`, `export.offline`, `export.unavailable` (export is not available right now);
  - `delete.action` ("Slet min konto"), `delete.confirm` (consequence and scope, UX-SPEC 206 form: `Slet din konto? Du logges ud nu og forlader dine pagter. Dit navn, din adresse og din profil fjernes inden for {{days}} dage. Jeres fælles historik bliver, uden dit navn. Det kan ikke fortrydes.`), `delete.keep` ("Behold min konto"), `delete.confirmAction` ("Slet konto", names the action), `delete.error`, `delete.offline` ("Du er offline. Intet blev slettet."), `delete.unavailable`.
  - Why: user requirements "copy through lib/i18n ... marked for David's read", "says what is deleted and when, per AC-9.2's 30 days"; research §Open Decisions (export and delete wording), `DECISIONS.md:836,850,851`
  - Success: `catalogues.test.ts` passes once Step 2.6 and Phase 3 use every key
  - Validation: Step 2.6
- [ ] Step 2.6: Add the same `account` block to `apps/mobile/lib/i18n/en.ts` (typed by `typeof da`), same comment, same placeholders: "Your data"; "Download my data"; `The file holds your profile, pacts and history. It's kept for {{hours}} hours.`; `Ready to download until {{until}}.`; "Open the file"; "This version of the app can't open the file yet. It's kept until it expires."; "This download has expired."; "Request again"; "Delete my account"; `Delete your account? You're signed out now and you leave your pacts. Your name, address and profile are removed within {{days}} days. Your shared history stays, without your name. This can't be undone.`; "Keep my account"; "Delete account"; offline "You're offline. Nothing was deleted." / "You're offline. Nothing was requested."; error lines; unavailable lines.
  - Why: as Step 2.5; AGENTS.md:91
  - Success: da and en have the same keys and placeholders
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` (after Phase 3)

### [ ] Phase 3: Port, queries and panels

<!-- parallelizable: false -->

- [ ] Step 3.1: Create `apps/mobile/features/account/export-file.ts`: `export type ExportFileOpener = (exportId: string) => Promise<void>;`, `export const ExportFileContext = createContext<ExportFileOpener | null>(null);` and `export function useExportFileOpener(): ExportFileOpener | null`. Header comment: the file route needs a bearer and answers a zip (`me.py:273-302`), so neither `Linking` nor `expo-web-browser` can open it; the adapter (fetch through `getExportFile` under `authed`, write with `expo-file-system`, share with `expo-sharing`) is a follow-up that needs David's dependency decision and a new development build; no provider is mounted in this slice.
  - Why: user requirement "open the ready link"; research §Selected Approach, §Alternatives B and C, Open Decision 1
  - Success: exported; no native import
  - Validation: typecheck in Phase 4
- [ ] Step 3.2: Create `apps/mobile/features/account/queries.ts` in the pattern of `features/report/queries.ts`: `useRequestErasure()` = `useMutation({ mutationFn: () => authed((b) => requestErasure(apiBaseUrl(), b)) })`; `useRequestExport()` likewise with `requestExport`. Header comment: every call through `authed`; the export id lives only in the mutation's result (no list route, research Open Decision 3).
  - Why: AGENTS.md:100; research §Pattern reference
  - Success: both hooks exported
  - Validation: exercised by Steps 3.4 and 3.6
- [ ] Step 3.3: Create `apps/mobile/features/account/DeleteAccountPanel.tsx`, in the pattern of `features/report/BlockPanel.tsx`: closed state shows `ActionButton` `account.delete.action` (secondary, `testID="account-delete-open"`); open state (`testID="account-delete-panel"`) shows `account.delete.confirm` with `{ days: ERASURE_COMPLETION_DAYS }`, then "Keep my account" first (secondary, `account-delete-keep`, resets and closes) and "Delete account" (`account-delete-confirm`, `busy` while pending, nothing auto-focused); on success `await signOut()` from `useSession((s) => s.signOut)` once (in `onSuccess`), nothing further rendered by the panel; an error shows `ErrorText` with `account.delete.offline`, `.unavailable` or `.error` by `accountErrorKind`, the confirm staying open so the member can press again. Header comment: screen 22, AC-9.2, UX-SPEC 206, the A1 401 rule and why there is no end screen (Open Decision 5).
  - Why: user requirement "a confirm step that says what is deleted and when ... signs out afterwards"; research §Open Decisions 4-6
  - Success: renders and type-checks
  - Validation: Step 3.4
- [ ] Step 3.4: Create `apps/mobile/features/account/DeleteAccountPanel.test.tsx` in the pattern of `BlockPanel.test.tsx` (QueryClient with retries off, `useSession.setState({ authed: async (call) => call(bearer), signOut: jest.fn() })`, restore in `afterEach`, `jest.mock('../../lib/api/config')`, `jest.mock('../../lib/api/account', ...requireActual, requestErasure: jest.fn())`, `checkEachTest({ header: false })`). Cases: closed shows only the action; open shows the confirm text with 30 interpolated (from `ERASURE_COMPLETION_DAYS`) in da and en, Keep first in tree order; Keep closes and never calls `requestErasure`; Delete calls `requestErasure` once with the bearer and then `signOut` once; a 503, a network error and a 500 show their lines and do not sign out; the button is busy while pending.
  - Why: user requirements (confirm, sign out, a11y, mocked); research §Conventions
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel.test.tsx`
- [ ] Step 3.5: Create `apps/mobile/features/account/DownloadDataPanel.tsx`: idle shows `account.export.note` with `{ hours: EXPORT_TTL_HOURS }` and `ActionButton` `account.export.action` (`account-export-request`, busy while pending). After success, `exportState(data, new Date())`: `ready` shows `account.export.ready` with `{ until: expiryText(expires_at, i18n.language) }` in a polite live region announced through `useAnnounce`, then, if `useExportFileOpener()` is not null, `ActionButton` `account.export.open` (`account-export-open`) calling `opener(export_id)`, else the text `account.export.notHere`; `expired` shows `account.export.expired` and `account.export.again` (re-runs the mutation). An error shows `ErrorText` by `accountErrorKind` (`offline`, `unavailable`, `error`) with Retry (`retry` key, existing). No polling, no `getExport` read (Simplest Version). Header comment: no preparing state exists (the zip is built in the request, `me.py:239-254`), no link or mail is sent, A3 reuse within 60 minutes.
  - Why: user requirement "request an export, show its state, open the ready link"; research §Open Decisions 1-3
  - Success: renders and type-checks
  - Validation: Step 3.6
- [ ] Step 3.6: Create `apps/mobile/features/account/DownloadDataPanel.test.tsx` (same set-up, mocking `requestExport`; `jest.useFakeTimers` or a fixed `expires_at` far ahead and one in the past for the expired case; an `AccessibilityInfo.announceForAccessibility` spy on iOS as `BlockPanel.test.tsx` does). Cases: idle shows the note with 24 interpolated; request calls `requestExport` once with the bearer; a ready answer shows the expiry text and, with no provider, `notHere` and no Open button; with `<ExportFileContext.Provider value={fakeOpener}>` the Open button calls the fake with the synthetic export id; the ready line is announced; a server `expired` status and a past `expires_at` both show expired and Request again, which calls again; 503, network and 500 show their lines with Retry; `checkEachTest({ header: false })`.
  - Why: as Step 3.5
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/account/DownloadDataPanel.test.tsx`

### [ ] Phase 4: Settings screen

<!-- parallelizable: false -->

- [ ] Step 4.1: In `apps/mobile/features/settings/SettingsScreen.tsx`, mount after the policies `View` and before the sign-out button a `View style={ui.block}` with `Text style={ui.label} accessibilityRole="header"` `t('account.title')`, `<DownloadDataPanel />` and `<DeleteAccountPanel />`. Rewrite the header comment's lines 2-5: export and delete account came with WP9 (this slice, `features/account/`); push and quiet hours still come with WP7, and the test fails if a push control renders.
  - Why: user requirement "in Settings"; research §Selected Approach
  - Success: the section renders inside `SettingsBody` only (not in the loading or error states)
  - Validation: Step 4.2
- [ ] Step 4.2: In `apps/mobile/features/settings/SettingsScreen.test.tsx`: wrap the existing `wrapper` in a `QueryClientProvider` with a fresh `QueryClient` per test (retries off, `client.clear()` in `afterEach`); add `jest.mock('../../lib/api/account', () => ({ ...jest.requireActual('../../lib/api/account'), requestErasure: jest.fn(), requestExport: jest.fn() }))`; change `FORBIDDEN` (`:86`) to `/push|notifikation|notification/i`; rename the `describe` at `:262` to "the WP7 negative control" and its first case to "renders no push control (WP7)"; change the key test (`:276-279`) to check `da.settings`, `en.settings`, `da.account` and `en.account` keys against `/push/i`; add a case in an existing `describe` that the data section renders its header and both actions (`account-export-request`, `account-delete-open`) in da and en. Keep `checkEachTest()` in every `describe`.
  - Why: research Evidence `SettingsScreen.test.tsx:46,86,263,276-278`; AGENTS.md:110
  - Success: the suite passes; a negative control for WP7 remains
  - Validation: `npm test -w @cotraining/mobile -- features/settings`

### [ ] Phase 5: Docs and DECISIONS

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `## W11 decisions (slice wp9-retract-and-retention-mobile, 2026-12-29)` to `docs/DECISIONS.md` directly before `## David's decisions` (`:891`), with a lead line (Settings data section, AC-9.2 mobile half, pulled forward by cotraining-D9, D6 holds; taken unattended on the plan's recommendations, David may override any) and numbered items: (1) client in `lib/api/account.ts`, not `me.ts`; (2) the export has no preparing state and promises no link or mail (UX-SPEC 5 `:156` wording not used, VERIFY David); (3) the file opener is a port with no adapter: the Open button shows only with an adapter, otherwise the "can't open yet" line; follow-up: `expo-file-system` and `expo-sharing` via `npx expo install`, a new development build, both David's (VERIFY); (4) the export id lives only in the mutation result (no list route); A3 reuse; (5) the delete copy and why it does not say "snaps are deleted now"; "within 30 days" is the target, a pact or a legal hold can defer completion and hosted completion is off until the erasure login (W10 items 4, 7, 14 A2); copy awaits David's and counsel's read (list the keys); (6) sign-out straight after the 202, no end screen; (7) a lost 202 ends in the existing expired notice; (8) the mirrored numbers and the drift test; (9) the WP9 half of the Settings negative control retired, the WP7 half kept; (10) **screen 24, retract a snap, is a named follow-up, not built**: no snap, strip or retract route exists, `snap_retract_seconds` is in no settings, the rule is David's call (UX-SPEC `:113,124,195,257`, AC-X12), and camera and media code waits on C1-C4 (CLAUDE.md:79); it comes after the WP4 gate and David's retract decision; (11) what only a device can confirm (VoiceOver and TalkBack reading of the confirm, the announcement, the largest text size), David's step on TestFlight.
  - Why: user requirements "Add the slice's own DECISIONS section", screen 24 "a named follow-up in the slice's DECISIONS section"; research §Open Decisions
  - Success: the section exists with those items; no other section edited
  - Validation: `(manual verification)` read the section; `git -C C:/dev/af-wt/wp9-retract-and-retention-mobile diff docs/DECISIONS.md` shows additions only
- [ ] Step 5.2: Update `apps/mobile/AGENTS.md`: in the overview (`:5`) change screen 22's parenthesis to say it holds the data section (Download my data and Delete my account, since W11 `wp9-retract-and-retention-mobile`) and no push control until WP7; append a sentence for this slice; change the `features/settings/` row (`:17`) to say its test holds the WP7 negative control and mounts the data section; add a `features/account/` row after it naming every file of Phase 2 and 3.
  - Why: CLAUDE.md non-negotiable 7; research §Implementation impact
  - Success: the rows name the new files
  - Validation: `(manual verification)`
- [ ] Step 5.3: Update `docs/STORE-METADATA.md:155`: the in-app screens for deletion and export have landed (slice `wp9-retract-and-retention-mobile`); opening the export file in the app and the web link Play asks for are still open; keep the VERIFY (David).
  - Why: research §Implementation impact (`STORE-METADATA.md:155`)
  - Success: the line no longer says the in-app screens are open
  - Validation: `(manual verification)`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation with the slice staged.
  - Commands: `git -C C:/dev/af-wt/wp9-retract-and-retention-mobile add -A apps/mobile docs` (staging only, never a commit), then `node scripts/check.mjs` from the worktree root; exit 0 required. It runs the secret scan on the staged diff, mobile lint, mobile typecheck and mobile test, among the rest.
- [ ] Step 6.2: Check the bounds: `git -C C:/dev/af-wt/wp9-retract-and-retention-mobile status --short -- services scripts/spikes infra packages apps/mobile/package.json package-lock.json` prints nothing; `grep -rnE "expo-camera|expo-media|expo-file-system|expo-sharing|expo-notifications|WebSocket" apps/mobile/features/account apps/mobile/lib/api/account.ts` prints nothing (comments naming a follow-up module are allowed only in `export-file.ts`'s header; restrict the grep to `import` lines there).
- [ ] Step 6.3: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 6.4: For anything beyond minor (a contract shape that differs from `schema.d.ts`, a catalogue rule the new copy cannot meet): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `node scripts/check.mjs` exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement "Verification"
- The client calls the real routes with the real shapes and maps 401, 404, 503 and network — Command: `npm test -w @cotraining/mobile -- lib/api/account.test.ts` — Traces to: user requirement "actual request and response shapes and error codes, mocked in tests"
- The mirrored numbers equal `settings.py`, and the `account` copy holds no digit — Command: `npm test -w @cotraining/mobile -- features/account/rules.test.ts` — Traces to: AC-9.2's 30 days; research §Conventions
- The delete confirm states scope and the days, Keep comes first, Delete signs out once — Command: `npm test -w @cotraining/mobile -- features/account/DeleteAccountPanel.test.tsx` — Traces to: user requirement "Delete my account"
- The export shows ready with its expiry, expired with Request again, opens only through the port — Command: `npm test -w @cotraining/mobile -- features/account/DownloadDataPanel.test.tsx features/account/view.test.ts` — Traces to: user requirement "Download my data"
- Settings renders the section and still renders no push control; `checkEachTest` passes in every touched suite — Command: `npm test -w @cotraining/mobile -- features/settings` — Traces to: user requirement a11y; research Evidence `SettingsScreen.test.tsx`
- Every new key is in da and en, used, and no literal is rendered — Command: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` — Traces to: user requirement copy catalogue
- No Modal was added — Command: `npm test -w @cotraining/mobile -- components/modal-guard.test.ts` — Traces to: AGENTS.md:97
- Nothing outside the allowed paths changed — Command: `git -C C:/dev/af-wt/wp9-retract-and-retention-mobile status --short -- services scripts/spikes infra packages` (empty) — Traces to: task bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The Danish and English `account` copy reads right and is legally acceptable (scope, "within 30 days", shared history) — How to verify: David (and counsel) read the `account` block in `lib/i18n/da.ts` and `en.ts` and the DECISIONS item listing the keys — Traces to: user requirement "marked for David's read"
- VoiceOver and TalkBack read the confirm in order, focus does not land on Delete, the ready line is spoken, the section holds at the largest text size — How to verify: David on a TestFlight build, da and en — Traces to: AGENTS.md:110
- The decision to defer the file opener (no `expo-file-system` / `expo-sharing` in this slice) is acceptable — How to verify: David reads DECISIONS item 3 at the gate — Traces to: research Open Decision 1

## Testing

Characterisation first: before Phase 4, run `npm test -w @cotraining/mobile -- features/settings lib/i18n lib/api/http.test.ts` on the untouched base and record the pass counts in the changes log, so the existing behaviour (language save, policies, sign-out, the push half of the negative control, `requestJson`'s mapping) is pinned before the screen changes. The existing Settings cases are kept as they are, apart from the wrapper and the narrowed WP9 control.

Suites: `lib/api/account.test.ts` (client), `features/account/rules.test.ts` (drift and no-digit), `features/account/view.test.ts` (pure state and expiry), `DeleteAccountPanel.test.tsx` and `DownloadDataPanel.test.tsx` (components with `checkEachTest({ header: false })`), `SettingsScreen.test.tsx` (screen with `checkEachTest()`), and the existing guards (`catalogues.test.ts`, `modal-guard.test.ts`, `motion-guard.test.ts`), all through `node scripts/check.mjs`.

Negative controls (run once each, then restore with `git -C <worktree> checkout -- <file>` or by undoing the edit, and record the red output in the changes log):
- set `ERASURE_COMPLETION_DAYS = 31` in `rules.ts`: `rules.test.ts` fails;
- remove the `onSuccess` `signOut` call in `DeleteAccountPanel.tsx`: the sign-out case fails;
- render the Open button without the opener check in `DownloadDataPanel.tsx`: the no-provider case fails;
- put a push word ("Push") into `account.title` in `en.ts`: the Settings WP7 negative control fails.

Why it was not caught: N/A - a change, no defect is being fixed.

## Falsifiable Verification

- Settings shows a "Your data" section with Download my data and Delete my account. Fails when: `SettingsScreen.test.tsx`'s new case cannot find `account-export-request` or `account-delete-open`.
- Delete asks first, in words that state scope and the 30 days, and signs out after the 202. Fails when: the confirm text lacks the interpolated `ERASURE_COMPLETION_DAYS`, Keep is not before Delete in the tree, `requestErasure` is called from Keep, or `signOut` is called zero or two times after one 202.
- The client matches the API. Fails when: `account.test.ts` sees a method or path other than `DELETE /v1/me`, `POST /v1/me/export`, `GET /v1/me/exports/{id}` or `.../file`, a missing bearer, or a malformed body resolving instead of throwing `shape`.
- The numbers cannot drift from the API. Fails when: `rules.test.ts` passes with a constant different from `settings.py`'s default (the negative control).
- The export never pretends to open a link it cannot open. Fails when: `DownloadDataPanel.test.tsx` finds `account-export-open` with no `ExportFileContext` provider, or the Open press does not call the injected opener with the export id.
- Every control passes the repo's a11y checks. Fails when: `checkEachTest` reports a missing label, role, a target under 44 pt or unscaled text in any of the three component and screen suites.
- The bounds hold. Fails when: `git status --short -- services scripts/spikes infra packages` prints a line, or a camera, media, file-system, sharing, notification or socket import appears in the slice's files.
- The slice verifies. Fails when: `node scripts/check.mjs` exits non-zero with the slice staged.

## Bug Class and Guard

N/A - a change, not a bug; no defect class is being fixed and no guard is added beyond the slice's own drift test.

## Risks

- `toLocaleString` with `dateStyle` differs between Hermes on device and Node in jest — Mitigation: the test compares with the same call rather than a fixed string; device reading is in the manual criteria.
- `SettingsScreen.test.tsx` renders the panels and so needs a QueryClient and the account mock; a forgotten mock would reach `fetch` — Mitigation: Step 4.2 mocks `lib/api/account` and the base URL is already mocked; no case presses the panels' actions there.
- The `catalogues.test.ts` "every key is used" rule fails on a key only a test or a comment names (`export.open` is used only when a provider exists) — Mitigation: the panel names every key in code paths (the Open label is referenced in the component whether or not it renders).
- The negative-control regex: Danish copy containing "push" or "notifikation" would fail the WP7 control — Mitigation: Step 2.5 bans those words; the control itself is the guard.
- Copy wording is legal text (GDPR deletion) — Mitigation: marked for David's and counsel's read; nothing ships to a client from this slice (no deploy, no eas).
- `getExportFile` is called by nothing in this slice and may look dead — Mitigation: its tests and the `export-file.ts` header name the follow-up adapter that calls it; lint does not flag an unused export.
- `npm ci` may need a network the sandbox lacks — Mitigation: Step 0.1 fails loudly; stop and report, never vendor or hand-copy `node_modules`.

## Open Decisions (resolve before implementing)

Each was taken unattended on the research's recommendation; the plan implements the recommendation unless David overturns it at the gate.

- Opening the ready export (VERIFY, David): the API serves the zip only to a bearer request. — Recommended: a port (`ExportFileContext`) with no adapter; Open shows only with one; until then the "can't open yet" line; a follow-up adds `expo-file-system` and `expo-sharing` and a new development build. Impact if deferred: members can request an export but not get the file from the app until the follow-up; AC-9.2's "returns the user's data" holds at the API, not end to end in the app.
- Export wording: UX-SPEC 5 says "Preparing your data. We'll send a link."; the API builds synchronously and sends nothing. — Recommended: no preparing copy beyond the busy button; no promise of a link or mail. Impact if deferred: none; the UX copy can return once a mail exists.
- Export id after leaving the screen (no list route). — Recommended: accept; a new request within 60 minutes returns the same export (A3). Impact if deferred: a member who restarts the app requests again; no data loss.
- Delete timing copy: "within 30 days" is the target; a pact or a legal hold can defer it, and hosted completion is off until the erasure login is wired. — Recommended: the copy in Step 2.5/2.6, without "your snaps are deleted now" (no snap exists before WP4); David and counsel read it. Impact if deferred: the copy stays marked as awaiting a read.
- After deletion. — Recommended: sign out straight after the 202, no end screen. Impact if deferred: none; an end screen can be added with state that outlives sign-out.
- A lost 202 then a second Delete ends in the existing "expired" notice. — Recommended: accept and record. Impact if deferred: a confusing notice in a rare case; the account is deleted as asked.
- Screen 24 (retract a snap). — Recommended: a named follow-up in DECISIONS item 10, not built (no snap, no retract API, no setting, David's undecided rule, D6). Impact if deferred: none for this slice; it waits on the WP4 gate and David's decision.

## Out of Scope

- Screen 24 code, any stub of it — Reason: the spec allows nothing without invention (research §Alternatives D; UX-SPEC `:195,257`); D6 forbids camera and media I/O.
- The export file adapter (`expo-file-system`, `expo-sharing`) and any new native dependency — Reason: David's dependency and development-build decision (research §Alternatives C).
- A signed short-lived export link or a list-exports route — Reason: an API change in `services/`, which this slice may not edit.
- A "deletion pending" read state — Reason: the API answers 401 on every route after the request (W10 item 14 A1); it needs an API change.
- The web deletion link Play asks for — Reason: a web or store task, not the mobile Settings screen (`STORE-METADATA.md:155`).
- Push and quiet-hours settings — Reason: WP7; the negative control stays.
- `docs/RUNBOOK.md` — Reason: nothing operational changes; the erasure follow-ups there are the API slice's and stay true.
- Any deploy, `eas`, `az`, `gh` call, remote, or commit — Reason: task bounds; the main session owns commits.
