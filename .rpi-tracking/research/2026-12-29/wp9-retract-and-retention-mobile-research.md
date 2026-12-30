<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: research:wp9-retract-and-retention-mobile -->
# Research: wp9-retract-and-retention-mobile (Settings: Download my data and Delete my account; screen 24 deferred)

**Commit:** b9c0a5e60484d0ceade6eefb4e7b8382ed2c795d
**Branch:** run/wp9-retract-and-retention-mobile
**Repo:** cotraining (worktree `C:/dev/af-wt/wp9-retract-and-retention-mobile`)
**Date:** 2026-12-29

CoTraining BUILD wave W11b, slice `wp9-retract-and-retention-mobile` (WP9, pulled forward from W17 by cotraining-D9, `delivery/cotraining/decisions/2026-12-28-1.md` in the platform repo; D6 holds). The mobile half of AC-9.2: two controls in Settings (screen 22), "Download my data" and "Delete my account", on the API that `wp9-erasure-export-retention` landed (d13173a). Screen 24 (retract a snap) is judged for what the spec allows without invention. Research only: nothing in `apps/`, `services/`, `scripts/spikes/` or `infra/` was changed; `node_modules` is absent in the worktree, so the implementer runs `npm ci` first (CLAUDE.md:36).

## Scope and Success Criteria

- Scope in: `lib/api` calls for `DELETE /v1/me`, `POST /v1/me/export`, `GET /v1/me/exports/{id}` (and the file route as a typed call); a Settings section with the two controls; copy in da and en through `lib/i18n`; tests with mocks and `checkEachTest`; the slice's DECISIONS section; the docs that say these screens are open.
- Scope out: `services/`, `scripts/spikes/`, `infra/`, any camera, media, push or realtime I/O, any deploy, any new native dependency, screen 24's code.
- Assumptions (nobody could be asked):
  - A1. The task's "open the ready link" means "make the ready export reachable"; the API has no link (see Evidence, export file route).
  - A2. Screen 24 is a named follow-up, not built (decided below, with citations).
  - A3. New copy is marked for David's read the way `en.ts:480` marks the report reasons, and listed in DECISIONS.
  - A4. Unattended run: the choices below are the recommendations; David may overturn them at the gate.
- Success criteria for this research:
  - The planner can list every file without re-investigating the API shapes, the Settings shell or the test conventions.
  - The selected approach cites the API's real request, response and error behaviour, and every gap is a VERIFY item.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-retract-and-retention-mobile --term retract --term "Download my data" --term useRequestExport --repo <worktree>` exited 1 with 44 hits, all for the word "retract" in older tracking files (`wp9-policy-drafts-*` policy drafts, `wp5-manual-checkin-mobile-research.md`) and the commits 36e7027 and 8dbd90d, which are unrelated slices that mention retraction in prose. No hit for "Download my data" or `useRequestExport`; no branch or worktree carries this slice's change (`git worktree list`: the other worktrees are scenelys, w11b-union, wp8-*, wp9-report-blocker-profile); `grep -rl "requestExport\|deleteMe"` over every worktree's `apps/mobile` finds nothing. Related, not the same: `wp9-erasure-export-retention` (the API half, d13173a) and `wp9-report-block-admin` (screens 23 and 25).
- Task kind: change - STAGE-INPUT `taskKind`: it adds to the existing Settings screen and to the API client.
- Premise: CONFIRMED - the task rests on four claims about today's behaviour, each checked at b9c0a5e: (1) Settings has no export or delete control: `features/settings/SettingsScreen.tsx:1-10` says "export my data and delete account come with WP9" and the screen's body renders only language, profile link, policies and sign-out (`SettingsScreen.tsx:88-139`); `SettingsScreen.test.tsx:86,263,276` hold a negative control that fails if an export or delete control or key renders. (2) The API routes exist: `services/api/cotraining/http/me.py:219-302` (`DELETE /v1/me` 202, `POST /v1/me/export` 202, `GET /v1/me/exports/{id}`, `.../file`). (3) The generated contract holds them: `packages/contracts/openapi.json:363,377,2781,3003,3039,3097`. (4) The app calls none of them: `apps/mobile/lib/api/me.ts:36-60` holds `getMe`, `updateMe`, `registerDevice` and `removeDevice` only, and the all-worktree grep above finds no caller. Screens 23 and 25 and Settings (screen 22) are on main.

## Research Questions

1. What exactly do the erasure and export routes accept and answer, with which error codes?
2. How does today's Settings shell, session store and test setup take a new section (and which existing test must change)?
3. What does the spec and UX spec say Settings must show for export and deletion, and what does AC-9.2 promise?
4. Can the ready export be "opened" from the app without new dependencies?
5. Can screen 24 be built against an existing port with a stub, or is it a follow-up?
6. Which conventions (a11y, copy, mirrors, modal guard, DECISIONS) bind the new code?

## Selected Approach

**A new feature folder `features/account/` with two inline panels mounted in `SettingsBody`, one new API client file `lib/api/account.ts`, the export's file action behind an injected port that has no adapter in this slice, and screen 24 left as a named follow-up.**

**Rationale:** The API's shapes are small and fully typed in the contract (`ErasureResponse`, `ExportResponse`), so the client is a thin typed layer in the pattern of `lib/api/report.ts`. Deletion and export are destructive or consequential, so they follow screen 23's inline panel pattern (no Modal: `components/modal-guard.test.ts`; `BlockPanel.tsx`). The export file route needs a bearer header and returns a zip, so `Linking.openURL` cannot open it and saving it needs `expo-file-system` and a share sheet, neither installed (`apps/mobile/package.json` has `expo-linking` and `expo-web-browser` only): a native dependency is not this slice's to add, so the action is a port with a fake in tests, and the real adapter is a follow-up that needs David. Screen 24 has no API, no data and an undecided rule (below), so building it would invent.

**Pattern reference:** `features/report/BlockPanel.tsx:1-92` (inline destructive confirmation, safe choice first, done line, `useAnnounce`), `features/report/queries.ts:14-24` (mutations through `useSession` `authed`), `lib/api/report.ts:1-50` (typed call, shape guard, `...ErrorKind`), `features/streak/rules.ts` and `rules.test.ts` (a settings number mirrored with a drift test).

**Implementation impact (preview, not a plan):**

New (all under `apps/mobile/`, the plan lists them with their tests):
- `lib/api/account.ts` and `lib/api/account.test.ts`: `requestErasure`, `requestExport`, `getExport`, `getExportFile`, shape guards `asErasure` and `asExport`, `accountErrorKind`.
- `features/account/`: `DeleteAccountPanel.tsx`, `DownloadDataPanel.tsx`, `queries.ts`, `rules.ts` (ERASURE_COMPLETION_DAYS 30, EXPORT_TTL_HOURS 24) and `rules.test.ts`, `export-file.ts` (the port), component tests with `checkEachTest`.
- Copy: `lib/i18n/da.ts` and `en.ts` (an `account` block, marked for David's read).
Changed:
- `features/settings/SettingsScreen.tsx` (mount the two panels; header comment), `SettingsScreen.test.tsx` (the WP9 negative control narrows to push only; the key check likewise).
- `apps/mobile/AGENTS.md` (overview, layout table, a convention line), `docs/DECISIONS.md` (the slice's section), `docs/STORE-METADATA.md:155` (the in-app screens are no longer open) and possibly `docs/RUNBOOK.md`.
Not touched: `services/`, `scripts/spikes/`, `infra/`, `packages/contracts` (generated).

## Evidence

### Codebase

API (read only), request and response shapes:
- `services/api/cotraining/http/me.py:219-236` - `DELETE /v1/me`, no body, 202 `{erasure_request_id: uuid}`; 404 "no such user"; a repeated request answers the open request's id (docstring 227-231). `me.py:30-39` - 401 and 503 on every route.
- `me.py:239-254` - `POST /v1/me/export`, no body, 202 `ExportResponse {export_id, status: 'ready'|'expired', created_at, expires_at, size_bytes}` (`me.py:128-133`); 404; 503 when no export sink is configured (`me.py:152-155,250-251`). The zip is built in the request, so the status is `ready` in the 202: there is no "preparing" server state and no mail or link is sent (UX-SPEC 5's "We'll send a link" has no backing).
- `me.py:257-270` - `GET /v1/me/exports/{id}` the same shape; 404 for another user's, an unknown id. There is no list route, so an export id exists only in the response that made it.
- `me.py:273-302` - `GET /v1/me/exports/{id}/file`, `application/zip`, `Content-Disposition: attachment`, `Cache-Control: no-store`, bearer required (route-level dependency, `me.py:33`); 404 for another user's, unknown or expired; 503 without a sink.
- `packages/contracts/src/schema.d.ts:1146-1175` - `ErasureResponse`, `ExportResponse` types (generated; never hand-written in the app, `apps/mobile/AGENTS.md:90`).
- `docs/DECISIONS.md:836` (W10 item 1) - the request cuts access at once, leaves every pact, completes within `erasure_completion_days` (30); the completion anonymises in place and keeps the user row as a nameless pseudonym so the partner keeps shared history. `:850` (item 14 A1) - from the request on, every route answers the same 401, so after a 202 no further authed call can succeed; sign-in and refresh refuse the user. `:851` (A2) - completion waits while an active or paused pact is open and while a legal hold stands, so "within 30 days" is the target, not a guarantee (`:839`, hold defers it: "counsel confirms"). `:853` (A3) - a ready export under 60 minutes old is returned again (reuse, no new event). `:838` - the zip is readable only by its own user until `expires_at` (24 h, `export_ttl_hours`). `:842` - the hosted erasure login is not wired, so the completion step is off hosted; `:848` - the mobile settings screens were named as "a later `apps/mobile` slice": this one.
- `services/api/cotraining/settings.py:171,173,180` - `erasure_completion_days: int = 30`, `export_ttl_hours: int = 24`, `export_reuse_minutes: int = 60`.

Mobile, the existing shell:
- `apps/mobile/features/settings/SettingsScreen.tsx:88-139` - `SettingsBody` (language chips, saved and error lines, profile link, policies, sign-out); `:142-186` the loading, error and offline states through `useSession` `me`. `signOut` is `useSession((s) => s.signOut)` (`:72`).
- `apps/mobile/lib/auth/session.ts:152-160` - `authed` runs a bearer call with one refresh and, on a second 401, signs out with notice `auth.error.expired`; `:306-322` `signOut` calls the API sign-out with the stored refresh token best effort (it throws away any failure), then clears the pair and sets `signed-out`. After a 202 the refresh token is revoked, so the best-effort call fails harmlessly and the device still clears.
- `apps/mobile/lib/api/http.ts:15-28,46-61,67-102` - `ApiError` kinds (`network`, `unauthorized`, `not-found`, `unavailable` for 503, `http`, `shape`); `requestJson` refuses a 2xx body that is not JSON as `shape` (`:97`), so the zip file route cannot go through it; a 409 carries `code` (neither route documents a 409).
- `apps/mobile/lib/api/report.ts:1-50` and `features/report/queries.ts:14-24` - the pattern: typed call, shape guard, `...ErrorKind`, a mutation through `authed`.
- `apps/mobile/features/report/BlockPanel.tsx:1-92` - the inline destructive panel: "Keep pact" first and nothing focused, the action button named for the action, a done line with a polite live region and `useAnnounce`, offline and error lines.
- `apps/mobile/features/settings/SettingsScreen.test.tsx:86` (`FORBIDDEN = /export|eksport|delete|slet|push|notifikation|notification/i`), `:263` (the render negative control), `:276-278` (no key matching `/export|delete|push/i` in the settings copy): these fail the moment the new section renders and must change in this slice. The test mocks `lib/api/me` as `{ getMe, updateMe }` only (`:46`), which is why the new calls go in their own file.
- `apps/mobile/lib/i18n/catalogues.test.ts:1-5,60-65` - every key is in da and en with equal placeholders, every key is used by code, and no screen renders a string literal; `en.ts:480` shows how copy awaiting David's read is marked (a comment).
- `apps/mobile/features/streak/rules.ts` and `rules.test.ts:6-23` - a mirrored settings number read as text with `\r\n` folded and compared with the `settings.py` default.
- `apps/mobile/lib/testing/a11y.ts:1-30` - `checkEachTest()` checks label, role and a computed 44 pt target on every control, scaling text and a header; `apps/mobile/AGENTS.md:110` says every screen test calls it in each `describe` (a component test passes `{ header: false }`, as `ReportPanel.test.tsx:50` does).
- `apps/mobile/AGENTS.md:97` - `Modal` only in `LiveAwareModal`; a confirmation is inline.
- `apps/mobile/lib/testing/fixtures.ts:33-44` - `me()` and `opaque()`; ids `USER_A`/`USER_B`; every value synthetic (CLAUDE.md:78).

Spec:
- `delivery/cotraining/SPEC.md:221` (AC-9.2) - "`POST /me/export` returns the user's data, and `DELETE /me` completes within 30 days; in a test, deletion removes the user's blobs at once and anonymises the user's events". `:252` GDPR: in-app export and deletion, both within 30 days.
- `delivery/cotraining/design/UX-SPEC.md:156` - Settings: "export in progress: 'Preparing your data. We'll send a link.'; delete account: a destructive confirmation (section 9)". `:206` - destructive actions: the button names the action, the confirmation states consequence and scope, the safe choice is the default and never auto-focused as destroy; the example "Delete your account? Your snaps are deleted now and your pact ends. This can't be undone." `:215` - canonical labels: Delete (destroys), Done, Retry; domain actions stay fixed.
- Screen 24: `UX-SPEC.md:113` ("Retract a snap | sheet on 9's strip and 14 | T1 | new, spec only [C1]"), `:124` (the Retract affordance sits on a taken print of the live session, screen 9), `:195` (30 s proposal; retract removes the partner's copy and counts the moment missed; "David's call (AC-X12)"), `:257` ("David has not decided retraction; it is drawn only as a proposal"). The app has no snap, no strip, no retract route: `grep -il retract` over `services`, `apps` and `packages` code and contract finds nothing, and `snap_retract_seconds` is in no settings file. `apps/mobile/AGENTS.md:52` and CLAUDE.md:79 bar camera and media code until C1-C4.

### External

- None. No library claim is made; Expo SDK 58 packages are read from `apps/mobile/package.json` (`expo-linking ~58.0.17`, `expo-web-browser ~58.1.0`; no `expo-file-system`, `expo-sharing` or `expo-document-picker`).

### Conventions Observed

- Typed calls with an injected `fetch`, a shape guard and an `...ErrorKind` per API area - `lib/api/report.ts:20-50`, `lib/api/pact.ts`, `lib/api/stats.ts`.
- Bearer calls only through `useSession` `authed`, never a token of its own - `apps/mobile/AGENTS.md:100`; `features/report/queries.ts:14-24`.
- Inline panels for anything destructive, no Modal or sheet - `AGENTS.md:97,111`; `BlockPanel.tsx`.
- Mirrored settings numbers with a drift test; copy takes numbers by interpolation, never literals - `features/streak/rules.ts`, `features/checkin/rules.ts`; `AGENTS.md:103-106`.
- Screen strings only through the catalogue, both languages, `en` typed as `typeof da` - `AGENTS.md:91`; `catalogues.test.ts`.
- `useAnnounce` for a line that appears after an action, iOS only, plus `accessibilityLiveRegion="polite"` for Android - `components/announce.ts:1-25`; `SettingsScreen.tsx:77,113-121`.
- Tests mock `lib/api/*` and `lib/api/config`, set `useSession` with `authed: async (call) => call(bearer)`, restore the locale in `afterEach`, call `checkEachTest` - `ReportPanel.test.tsx:1-50`.
- Route files only re-export screens; panels live in `features/` - `AGENTS.md:92`. No new route is needed: both controls sit on `/settings`.
- A feature's DECISIONS section is `## W<n> decisions (slice <slug>, <date>)`, numbered items, each choice marked as unattended and overridable - `docs/DECISIONS.md:783,832`.

## Alternatives Evaluated

### Alternative A: put the new calls in `lib/api/me.ts`

- Summary: extend the existing `/v1/me` client.
- Pros: one file per path prefix.
- Cons: `SettingsScreen.test.tsx:46` and other tests mock `lib/api/me` as exactly `{ getMe, updateMe }`; the new calls would be undefined there, and the file's header ("Not called in this slice") convention would grow.
- Rejected because: a separate `account.ts` leaves every existing mock intact and keeps this slice's blast radius to files it owns.

### Alternative B: open the export with `Linking.openURL` or `expo-web-browser`

- Summary: treat the file route as a link and hand it to the browser.
- Pros: no dependency.
- Cons: the route needs `Authorization: Bearer` (`me.py:33`) and answers 401 without it; a bearer in a URL is not offered (no query-token form exists) and would put a credential in a browser history.
- Rejected because: it cannot work against the real API and the only workaround is a credential in a URL.

### Alternative C: download with `fetch` and save and share it now (`expo-file-system`, `expo-sharing`)

- Summary: fetch the zip with the bearer, write it to the device, open the share sheet.
- Pros: the member gets the file; the feature is whole.
- Cons: two native modules the project does not have; adding them changes the development build David runs through EAS (AGENTS.md:56, no `eas` by an agent) and a share sheet is a new surface the camera-live pill rule must be checked against (a native sheet is not a `Modal` import, but `modal-guard.test.ts` cannot see third-party sheets, AGENTS.md:97); no save-to-device decision has been made.
- Rejected because: a new native dependency and a platform surface are David's decision; the slice builds the state, the typed `getExportFile` call and the port, and records the adapter as a follow-up.

### Alternative D: build screen 24 against a stub port

- Summary: a Retract sheet with a stub that always succeeds.
- Pros: the screen exists for design review.
- Cons: it needs a snap to attach to (screen 9's strip, screen 14), which the app does not have and D6 forbids (no camera or media I/O); the rule is undecided (`UX-SPEC.md:195,257`: David's call, AC-X12 "a change to when or how the camera is used" stops); the API has no retract command and `snap_retract_seconds` is in no settings.
- Rejected because: every part of it (target, command, copy numbers, consequence "counts as missed") would be invented. It is a named follow-up for after the WP4 gate and David's retract decision.

### Alternative E: a Modal for the delete confirmation

- Rejected because: `components/modal-guard.test.ts` fails on any `Modal` import outside `LiveAwareModal`, and the camera-live pill must stay visible (`AGENTS.md:97`).

## Open Decisions for the User

- Opening the ready export (VERIFY, David) - the API serves the zip only to a bearer request, so a browser link cannot work. Options: (1) recommended: this slice builds the state, `getExportFile` and a port with no adapter, and the Open action shows only when an adapter is registered; a follow-up adds `expo-file-system` and `expo-sharing` via `npx expo install` and a new development build (David's); (2) add the two modules in this slice; (3) change the API to issue a short-lived signed link (a `services/` change, out of this slice's bounds, and a new credential-in-URL surface).
- Export "Preparing ... We'll send a link" (UX-SPEC 5 `:156`) - the API builds synchronously and sends nothing. Recommended: the pending state is the request in flight, the ready state shows the expiry, and no copy promises a link or a mail. Alternative: keep the UX words once a mail exists.
- Export lookup after leaving the screen - there is no list route, so the export id lives only in the query cache and is lost when the app restarts; the member requests again and the API returns the same ready export for 60 minutes (`DECISIONS.md:853`), otherwise a new one. Recommended: accept. Alternative: a list route in a later API slice.
- What "Delete my account" says about timing - AC-9.2 promises "within 30 days"; the completion can wait on an open active or paused pact and on a legal hold (`DECISIONS.md:839,851`), and hosted it is off until David wires the erasure login (`:842`). Recommended copy: access ends now, you leave your pacts, your name, address and profile are removed within `{{days}}` days, and the shared history stays without your name; the number comes from `rules.ts`. It does not say "your snaps are deleted now" (UX-SPEC `:206`): no snap exists before WP4. David and counsel read this copy (the text is marked in the catalogue and in DECISIONS).
- After deletion - recommended: call `signOut()` straight after the 202 (the refresh token is already revoked) and show nothing further, since every route answers 401 from the request on (`DECISIONS.md:850`) and the sign-out screen is the end state. Alternative: a "request received" end screen before sign-out; it needs state that outlives sign-out and the layout's cache clear.
- A lost 202 - if the response is lost and the member presses Delete again, the second call gets 401, `authed` signs out with the "expired" notice: the account is in fact being deleted. Recommended: accept and record it; the notice wording is the existing `auth.error.expired`.
- Screen 24 - recommended: a named follow-up in this slice's DECISIONS section ("retract a snap: after the WP4 gate and David's retract decision, Q3 and UX-SPEC `:257`"). Alternative: none the spec allows without inventing (Alternative D).

## Potential Next Research

- The export file adapter (fetch with bearer, write, share) - Reason: the one thing this slice cannot finish. Reference: `me.py:273-302`, Alternative C; needs David's dependency decision.
- Screen 24 and the retract API - Reason: needs snaps, `snap_retract_seconds` and David's decision. Reference: `UX-SPEC.md:113,195,257`.
- A deletion-pending state - Reason: `DECISIONS.md:850` names the option "refuse writes only, leave reads open so the app can show 'deletion pending'"; today the account answers 401 at once. Reference: W10 item 14 A1.
- Inactive-account deletion and an overdue-deletion alarm - Reason: named follow-ups of the API slice. Reference: `DECISIONS.md:848,851`.
