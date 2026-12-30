<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-retract-and-retention-mobile | agent: implement:wp9-retract-and-retention-mobile -->
# Changes: wp9-retract-and-retention-mobile (Settings: Download my data and Delete my account; screen 24 a named follow-up)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-retract-and-retention-mobile-plan.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-retract-and-retention-mobile-research.md`
**Implementation date:** 2026-12-29 (the run's date; the session clock passed midnight to 2026-12-30 during the run)
**Cadence:** run-to-handoff (unattended, wf-wave)
**Repository:** external `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp9-retract-and-retention-mobile`, branch `run/wp9-retract-and-retention-mobile`, base b9c0a5e. I took the commands from the worktree's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`). No Agent tool was available, so I did all the work in my own context. The slice is staged (`git add -A apps/mobile docs`) as the plan's verification requires. It is not committed.

## Summary

Settings (screen 22) gains a "Your data" section with two inline panels, on a new typed client `lib/api/account.ts` for `DELETE /v1/me`, `POST /v1/me/export`, `GET /v1/me/exports/{id}` and its `/file` route:

- **Download my data.** Requests an export, then shows it as ready (with its expiry, in a polite live region, announced on iOS) or expired (with Request again). The file opens only through an injected `ExportFileOpener` port. No adapter exists in this slice, so the panel says the app cannot open the file yet.
- **Delete my account.** An inline confirmation states the scope and the `{{days}}`-day window. Keep my account comes first. Delete account sends once, then signs out once.

The 30 days and 24 hours are mirrored from `settings.py` with a drift test, and the copy holds no digit. The new da and en copy is in the catalogue as `accountData`, marked for David's and counsel's read. Screen 24 (retract a snap) is recorded as a named follow-up in the slice's DECISIONS section (item 10), not built. `node scripts/check.mjs` exits 0 with the slice staged: 18 steps, mobile 97 suites and 1485 tests.

## Changes

### Added

- `apps/mobile/lib/api/account.ts`: `requestErasure`, `requestExport`, `getExport`, `getExportFile` (zip, bearer, `errorFor` mapping), `asErasure`, `asExport`, `accountErrorKind`; contract types from `@cotraining/contracts`.
- `apps/mobile/lib/api/account.test.ts`: URLs, methods, bearer, no body, shapes, shape refusals (including status `'preparing'`), 401/404/503 for every route, the file route's zip, non-zip 200, 404 and network cases, and `accountErrorKind`.
- `apps/mobile/features/account/rules.ts`: `ERASURE_COMPLETION_DAYS = 30`, `EXPORT_TTL_HOURS = 24`.
- `apps/mobile/features/account/rules.test.ts`: drift test against `settings.py` (`\r\n` folded); no digit in any `accountData` leaf, da and en.
- `apps/mobile/features/account/view.ts`: pure `exportState(exp, now)` and `expiryText(iso, language)`.
- `apps/mobile/features/account/view.test.ts`: ready, expired at and after `expires_at`, expired by server status; expiry formatting in da and en.
- `apps/mobile/features/account/export-file.ts`: `ExportFileOpener`, `ExportFileContext` (default `null`), `useExportFileOpener()`; no native import.
- `apps/mobile/features/account/queries.ts`: `useRequestErasure`, `useRequestExport` through `useSession` `authed`.
- `apps/mobile/features/account/DeleteAccountPanel.tsx`: the inline delete confirmation (screen 22, AC-9.2, UX-SPEC 9).
- `apps/mobile/features/account/DeleteAccountPanel.test.tsx`: closed state; confirmation with 30 interpolated and Keep first; Keep sends nothing; Delete once with the bearer then `signOut` once; busy; 503, network and 500 lines without sign-out; English; `checkEachTest({ header: false })`.
- `apps/mobile/features/account/DownloadDataPanel.tsx`: request, ready or expired, Open only with an opener, errors with Retry.
- `apps/mobile/features/account/DownloadDataPanel.test.tsx`: note with 24 interpolated; one request with the bearer; ready line and `notHere` with no opener; Open hands the fake opener the id; iOS announcement; expired by status and by a past `expires_at`, and Request again; 503, network and 500 with Retry; English; `checkEachTest({ header: false })`.

### Modified

- `apps/mobile/lib/api/http.ts`: `errorFor` is exported, with a one-line comment. `requestJson` is unchanged.
- `apps/mobile/lib/i18n/da.ts`: new top-level `accountData` block after `settings`, with the "awaits David's and counsel's read" comment.
- `apps/mobile/lib/i18n/en.ts`: the same block in English, with the same placeholders.
- `apps/mobile/features/settings/SettingsScreen.tsx`: mounts the section (header `accountData.title`, `intro`, both panels, `testID="settings-data"`) between the policies and sign-out. Header comment rewritten.
- `apps/mobile/features/settings/SettingsScreen.test.tsx`: QueryClient wrapper (fresh per test, cleared in `afterEach`) and the `lib/api/account` mock. `FORBIDDEN` narrowed to `/push|notifikation|notification/i`. New describe "the data section (WP9)" renders the section in da and en, and checks it is absent while the profile loads. The negative control is renamed "the WP7 negative control", and its key check covers the `settings` and `accountData` keys against `/push/i`. `checkEachTest()` stays in every describe.
- `apps/mobile/AGENTS.md`: overview sentences for screen 22 and this slice, the `features/settings/` row, and a new `features/account/` row.
- `docs/DECISIONS.md`: new section `## W11 decisions (slice wp9-retract-and-retention-mobile, 2026-12-29)`, items 1 to 11, placed before `## David's decisions`. Additions only.
- `docs/STORE-METADATA.md`: the deletion-request line now says the in-app controls have landed. Opening the file in the app and the web link stay open, and the VERIFY (David) stays.

### Removed

- None.

## Validation

### Phase 0: Install

- `npm ci`: pass. `git status --short package-lock.json` prints nothing.
- Characterisation on the untouched base, before any edit: `npm test -w @cotraining/mobile -- features/settings lib/i18n lib/api/http.test.ts` passed, 5 suites and 45 tests.

### Phase 1: API client

- `npm test -w @cotraining/mobile -- lib/api/account.test.ts lib/api/http.test.ts`: pass, 2 suites and 40 tests.
- `npm run typecheck -w @cotraining/mobile`: pass.

### Phase 2 and 3: Numbers, view, copy, port, queries, panels

- `npm test -w @cotraining/mobile -- features/account`: pass, 4 suites and 28 tests. This covers rules, view and both panels.
- `npm run typecheck -w @cotraining/mobile`: pass.

### Phase 4: Settings screen

- `npm test -w @cotraining/mobile -- features/settings lib/i18n components/modal-guard`: pass, 5 suites and 43 tests. That includes `catalogues.test.ts`: every key in da and en, every key used, no rendered literal.

### Negative controls (each patched, run, then restored)

The scripted restore failed: the backup path in the scratchpad was an existing directory, so `cp` refused. Each patch was then reversed by hand and checked with `grep`; `git diff lib/i18n/en.ts` again shows additions only. All four controls went red as expected:

- `ERASURE_COMPLETION_DAYS = 31` in `rules.ts`: `rules.test.ts` 1 failed and 3 passed.
- `signOut` removed from the Delete `onSuccess` (`erase.mutate(undefined, {})`): `DeleteAccountPanel.test.tsx` 1 failed and 8 passed.
- Open rendered without the opener check (`{true ? (`): `DownloadDataPanel.test.tsx` 2 failed and 8 passed (the no-provider case and the English `notHere` case).
- `title: 'Push your data'` in `en.ts`: `features/settings` 1 failed and 19 passed (the WP7 negative control).

### Phase 6: Project-wide validation

- `git -C C:/dev/af-wt/wp9-retract-and-retention-mobile add -A apps/mobile docs`, then `node scripts/check.mjs`: **exit 0**. All 18 steps passed: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test (97 suites, 1485 tests), web lint, web typecheck, web test, web build. Runtime 8 min 36 s.
- Bounds: `git status --short -- services scripts/spikes infra packages apps/mobile/package.json package-lock.json` prints nothing. Grepping the import and require lines of `features/account` and `lib/api/account.ts` for `expo-camera|expo-media|expo-file-system|expo-sharing|expo-notifications|WebSocket` finds nothing. `export-file.ts` names `expo-file-system` and `expo-sharing` only in its header comment, as the plan allows. After the check, `git status` shows no file beyond the slice's staged ones and the two untracked tracking inputs.

### Manual verification (pending human)

- The Danish and English `accountData` copy reads right and is legally acceptable: the scope, "within 30 days", the shared history, and "email address" for "address". How to verify: David and counsel read the `accountData` block in `apps/mobile/lib/i18n/da.ts` and `en.ts`, and DECISIONS W11 item 5, which lists the keys. Status: **pending human verification**.
- VoiceOver and TalkBack read the confirmation in order, focus does not land on Delete, the ready line is spoken, and the section holds at the largest text size. How to verify: David on a TestFlight build, in da and en. Status: **pending human verification**.
- Deferring the file opener (no `expo-file-system` or `expo-sharing` in this slice) is acceptable. How to verify: David reads DECISIONS W11 item 3 at the gate. Status: **pending human verification**.

### Conformance rerun (2026-12-30)

- Cause: the `diff` check had no baseline (STAGE-INPUT `since` empty: head `""`, ts `""`, dirty `[]`), so it could not separate this stage's writes from the predecessor research and plan files. That is a workflow baseline gap, not a change in the slice; no source, test or doc file was touched on the rerun.
- Evidence for a baseline: HEAD is `b9c0a5e60484d0ceade6eefb4e7b8382ed2c795d` (unchanged since the stage started). The predecessors were written before this stage: research 2026-12-29 21:04:57, plan 21:10:17 (both untracked, neither edited by implement). This stage's writes are the 20 staged slice files listed under Changes and this log.
- `node scripts/check.mjs` re-run with the slice staged: exit 0, all 18 steps ok.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`; lockfile unchanged |
| Step 1.1 | `[x]` | `lib/api/http.ts` `export function errorFor` plus a comment |
| Step 1.2 | `[x]` | `lib/api/account.ts` |
| Step 1.3 | `[x]` | `lib/api/account.test.ts` |
| Step 2.1 | `[x]` | `features/account/rules.ts` |
| Step 2.2 | `[x]` | `features/account/rules.test.ts` (block is `accountData`; see Deviations) |
| Step 2.3 | `[x]` | `features/account/view.ts` |
| Step 2.4 | `[x]` | `features/account/view.test.ts` |
| Step 2.5 | `[x]` | `lib/i18n/da.ts` `accountData` block (see Deviations) |
| Step 2.6 | `[x]` | `lib/i18n/en.ts` `accountData` block |
| Step 3.1 | `[x]` | `features/account/export-file.ts` |
| Step 3.2 | `[x]` | `features/account/queries.ts` |
| Step 3.3 | `[x]` | `features/account/DeleteAccountPanel.tsx` |
| Step 3.4 | `[x]` | `features/account/DeleteAccountPanel.test.tsx` |
| Step 3.5 | `[x]` | `features/account/DownloadDataPanel.tsx` |
| Step 3.6 | `[x]` | `features/account/DownloadDataPanel.test.tsx` |
| Step 4.1 | `[x]` | `features/settings/SettingsScreen.tsx` |
| Step 4.2 | `[x]` | `features/settings/SettingsScreen.test.tsx` |
| Step 5.1 | `[x]` | `docs/DECISIONS.md` W11 section, items 1 to 11 |
| Step 5.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.3 | `[x]` | `docs/STORE-METADATA.md` deletion-request line |
| Step 6.1 | `[x]` | staged, `node scripts/check.mjs` exit 0 |
| Step 6.2 | `[x]` | bounds clean |
| Step 6.3 | `[x]` | nothing minor to fix; lint and typecheck green on the first full run |
| Step 6.4 | `[x]` | no contract or catalogue mismatch beyond the `account` key name (small adjustment, Deviations) |

## Additional or Deviating Changes

- **The copy block is `accountData`, not `account`.**
  - Reason: `da.ts` already has a top-level `account` block (`profile`, `settings`, `pact`: the account bar's links, used by `features/profile/AccountBar.tsx`). A second `account` key would be a duplicate property, and merging the data section into it would mix two screens' copy. The keys under the block are exactly the plan's. Every test the plan wrote against `da.account` / `en.account` reads `da.accountData` / `en.accountData`. The rename is recorded in the catalogue comment and in DECISIONS W11 item 5.
  - Trace: Steps 2.2, 2.5, 2.6, 3.3, 3.5, 4.1, 4.2, 5.1.
- **"address" is written "e-mailadresse" / "email address" in the delete confirmation.**
  - Reason: W10 item 12 says the address being freed is the sign-in email address. A bare "address" could read as a postal address, which the app does not hold. The wording is still for David's and counsel's read.
  - Trace: Steps 2.5 and 2.6.
- **The section renders `accountData.intro` under its header,** with `testID="settings-data"` on the block.
  - Reason: the plan lists the `intro` key, and the catalogue test fails on a key the code does not use. The testID lets the Settings test show that the section is absent in the loading state, as Step 4.1's success criterion asks.
  - Trace: Step 4.1.
- **Wording of the error and unavailable lines** (`export.error`, `export.unavailable`, `delete.error`, `delete.unavailable`, `intro`, Danish `export.note`).
  - Reason: the plan named these keys without fixing their words. I wrote them in the catalogue's register, with no digit and no push word.
  - Trace: Steps 2.5 and 2.6.
- **Settings test: one extra case.** "is not shown while the profile is read" verifies Step 4.1's success criterion ("the section renders inside `SettingsBody` only").
  - Trace: Step 4.2.

## Blockers

None.

## Release Summary

- **Files:** 20 in the slice: 12 added under `apps/mobile` (6 source, 6 tests) and 8 modified (5 in `apps/mobile`, plus `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` and `docs/STORE-METADATA.md`). Nothing in `services/`, `scripts/spikes/`, `infra/` or `packages/`, and no dependency or lockfile change.
- **Deployment:** none. No new native module, so no new development build is needed for this slice. On a TestFlight build the section shows in Settings; Download my data cannot open the file in the app until the follow-up adapter lands (DECISIONS W11 item 3).
- **Operator notes:** the copy awaits David's and counsel's read (W11 item 5). Screen 24 is a named follow-up (item 10). Hosted, a deletion request cuts access at once, but its completion stays off until the erasure login is wired (W10 item 7).
- **The slice is staged, not committed.** The main session owns the commit, and on this client repository the merge is David's (A10).
