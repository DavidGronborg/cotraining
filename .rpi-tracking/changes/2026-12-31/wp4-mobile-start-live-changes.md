<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-mobile-start-live | agent: implement:wp4-mobile-start-live -->
# Changes: wp4-mobile-start-live (consent version on the server; screens 7, 8, 9, 10, 14 on the Start API)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-mobile-start-live-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended, wf-wave)
**Repository:** worktree `C:/dev/af-wt/wp4-mobile-start-live` of `C:/dev/cotraining`, branch `run/wp4-mobile-start-live`, base `e3202f6`. Verification command from the worktree `CLAUDE.md`: `node scripts/check.mjs`.

## Summary

The server now records which consent text a person agreed to, in the existing append-only event store and with no migration. The camera Start (`POST /v1/sessions/{id}/start` with `planned_minutes`) also carries `consent_version` and `consent_locale`. `session_started` stores them beside `started_at`, and a camera Start without a version is refused with 409 `consent_required`, before the draw and before any write. The pact signature (`PactSign`) now requires the receive-consent version and locale (422 without them), and the sign event stores both. That closes W5 decision 5 and T8's record gap. The manual bodyless Start is unchanged and records no consent. Contracts were regenerated. On mobile, the new route `/session/[session]` (under `hasPact`) shows screens 7 (pre-start with the planned length, then the inline consent sheet), 8 (camera needed, behind a `CameraPermission` port with no adapter), 9 (live, with the pill store set to `off`), 10 (a presentational cue that nothing mounts yet) and 14 (end and send on the landed End). Plan week and Today get a secondary "Start with camera" key in the check-in panel, below the unchanged manual Start. The app sends `SESSION_CONSENT_TEXT_VERSION = 's1-1'` and the pact `CONSENT_TEXT_VERSION`. A fingerprint test fails when either consent text changes without a version bump. The new copy (da, en) is marked for David's and counsel's read. Snap capture is the named follow-up: wp4-capture-lib and wp4-mobile-snapnow. One gate item is open (see Blockers): `node scripts/check.mjs` fails its secret-scan step on a tracked file that was already committed at base `e3202f6`. This slice did not cause it, and every other step passed.

Round 2 (see Rework 2) worked the review's three majors and eight minors. The camera permission port now says whether an adapter is `available`. With none, the check-in panel offers no camera key, and the route says plainly that camera sessions are not in this app yet: there is no camera step with untrue "blocked in settings" copy. This log no longer quotes the scanned assignment. The live store also ends when a camera session ends elsewhere. Sent shows only for a submitted or verified session. The consent locale is the one shown at the agreeing act. The tests gained the controls the review asked for. The base-commit secret-scan line stays David's to clear.

## Changes

### Added

- `apps/mobile/app/session/[session].tsx`: the route, which re-exports `SessionScreen`
- `apps/mobile/features/session/SessionScreen.tsx`: the route's screen. Pre-start (slot, planned length radios, "Start with camera"), the phase switch, the load, not-found, offline and unavailable states, and the camera Start after a permission check
- `apps/mobile/features/session/ConsentSheet.tsx`: screen 7's inline consent sheet. The six UX-SPEC 6 rows, one checkbox reset on every mount, Start session (disabled until ticked, busy while pending), a refusal line, "How snaps work", the decline line with "Pause the pact", and "Not now"
- `apps/mobile/features/session/CameraNeeded.tsx`: screen 8. Allow camera goes through the port; blocked offers Open Settings; granted returns to the sheet; there is never a way to start without the camera
- `apps/mobile/features/session/LiveSession.tsx`: screen 9. Minutes elapsed (big), "of about" the planned length, three dashed slots and "Snaps will appear here", the camera-off line, and End gated at `SESSION_MIN_MINUTES`. On mount it calls `startLive()` then `setIndicator('off')`
- `apps/mobile/features/session/MomentCue.tsx`: screen 10's 3, 2, 1 numerals with a spoken label. Presentational and mounted by nothing yet
- `apps/mobile/features/session/EndSend.tsx`: screen 14. Sending; couldn't send with Retry; sent with the minutes and a Today key. It calls `endLive()` once sent
- `apps/mobile/features/session/view.ts`: the pure phases (`openingFor`, `phaseOf`), `canEndAt` and `startRefusalCopyKey`
- `apps/mobile/features/session/queries.ts`: `cameraStartBody`, `useCameraStart`, and a re-export of `useEndSession`
- `apps/mobile/features/session/permission.ts`: the `CameraPermission` port, `noCameraPermission` (never granted), `CameraPermissionProvider` and `useCameraPermission`
- `apps/mobile/features/session/rules.ts`: `PLANNED_MINUTES_OPTIONS` `[30, 45, 60, 90]`, `PLANNED_MINUTES_DEFAULT` 45
- `apps/mobile/features/session/{SessionScreen,ConsentSheet,CameraNeeded,LiveSession,MomentCue,EndSend,queries,permission}.test.tsx`, `{view,rules}.test.ts`: tests for all of the above, 62 cases
- `apps/mobile/features/pact/consent.ts`: `consentLocale()`, the app's current language from the locale store
- `.rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-changes.md`: this log

### Modified

- `services/api/cotraining/http/fields.py`: `ConsentVersion`, the pattern `^[a-z0-9][a-z0-9.-]{0,31}$`, with the bound inside the regex string
- `services/api/cotraining/http/checkin.py`: `StartBody` gains optional `consent_version` and `consent_locale`, with a validator that the two go together (422 otherwise). `start_session` passes them. Docstrings updated
- `services/api/cotraining/app/checkin/commands.py`: `start(..., *, consent_version, consent_locale)`. The camera path feeds `Start(consent=consent_version is not None)`, and the camera `session_started` payload gains both keys. The manual Start and re-proofs are unchanged. Module and method docstrings updated
- `services/api/cotraining/http/pacts.py`: `PactSign` requires `consent_version` and `consent_locale`; `sign_pact` passes them
- `services/api/cotraining/app/pact/commands.py`: `sign(..., *, consent_version=None, consent_locale=None)`. The sign event payload gains both keys when a version is given
- `services/api/tests/app/checkin_support.py`: the `Consent` TypedDict, `CONSENT` (synthetic `s1-1`, `en`) and `CONSENT_KEYS`
- `services/api/tests/app/test_snap_moment_draw.py`: camera Starts pass `**CONSENT`; the payload key set includes the consent; new tests that a camera Start stores the version, locale and time, and that a camera Start without a version is refused before the draw (no moment, event, push or session change); a re-proof records no consent
- `services/api/tests/app/test_checkin_commands.py`: a manual Start records no consent even when one is passed
- `services/api/tests/app/test_checkin_analytics.py`: camera Starts pass `**CONSENT`
- `services/api/tests/app/test_pact_commands.py`: both sign events record version and locale
- `services/api/tests/db/test_checkin_events.py`: DB twin. A camera Start's stored `domain_events.payload` holds `consent_version`, `consent_locale`, `mode` and `started_at`; a manual Start stores no consent key
- `services/api/tests/db/test_pact_events.py`: DB twin of both sign payloads
- `services/api/tests/db/test_snap_moments_store.py`: camera Starts pass `**CONSENT`
- `services/api/tests/http/test_start_draw_routes.py`: camera posts carry the consent. New cases: 409 `consent_required` without a version (draws nothing, writes no event); 200 records the consent in `session_started` and never echoes it; 422 for version-only, locale-only, a space, 33 characters, a leading dash and an unknown locale; 422 for a consent without `planned_minutes`. The response-schema enumeration also refuses `planned_minutes`, `consent_version` and `consent_locale`
- `services/api/tests/http/test_pact_routes.py`: sign posts carry `SIGN_CONSENT`. New cases: 422 without the pair, with half of it, with a bad token or an unknown locale; the route records the consent
- `services/api/tests/http/test_checkin_routes.py`: characterisation that a bodyless Start is manual with no consent key
- `services/api/AGENTS.md`: the Pact commands bullet (sign requires the pair; the event stores it) and the Check-in bullet (the camera Start body, the 409 before the draw, payload keys only on a camera Start, no echo, no analytics property)
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts`: regenerated with `npm run generate -w @cotraining/contracts`
- `apps/mobile/lib/api/checkin.ts`: `CameraStartBody`, `startCameraSession` (the camera Start with its body). `CHECKIN_CODES` gains `consent_required`, `planned_minutes_out_of_range` and `session_too_short`
- `apps/mobile/lib/api/checkin.test.ts`: the camera Start posts its body
- `apps/mobile/lib/api/pact.test.ts`: the sign body carries the consent pair
- `apps/mobile/features/pact/rules.ts`: the `CONSENT_TEXT_VERSION` comment (now sent); `SESSION_CONSENT_TEXT_VERSION = 's1-1'`
- `apps/mobile/features/pact/rules.test.ts`: both versions pass the server pattern, plus the fingerprint drift tests per version
- `apps/mobile/features/pact/queries.ts`: `useSignPact` sends `consent_version: CONSENT_TEXT_VERSION` and `consent_locale: consentLocale()`
- `apps/mobile/features/pact/queries.test.tsx`, `apps/mobile/features/pact/PactTermsScreen.test.tsx`: assert the sign body
- `apps/mobile/features/checkin/queries.ts`: `useCameraStartSession(pactId)`, added beside the unchanged `useStartSession`
- `apps/mobile/features/checkin/CheckInPanel.tsx`: a secondary "Start with camera" key (`router.push('/session/<id>')`) below the manual Start, shown when the session is startable and not a re-proof. The manual Start is untouched
- `apps/mobile/features/checkin/CheckInPanel.test.tsx`: the key's presence and target; no camera key on a re-proof. Existing cases unchanged
- `apps/mobile/app/_layout.tsx`: one line, `<Stack.Screen name="session/[session]" />` in the `signedIn && hasPact` group, and the guard comment extended
- `apps/mobile/features/pact/routes.test.tsx`: the route in the map, plus a guard case (no pact: `/session/<id>` lands on the invite path and reads no session)
- `apps/mobile/components/CameraLivePill.routes.test.tsx`: the route in the enumeration expectation, and the route renders its view under the pill
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts`: additive. The `session` group at the end (marked `COPY FOR DAVID AND COUNSEL TO READ (C1, C4)`), and three `checkin.refusal` keys for the new codes
- `apps/mobile/AGENTS.md`: the `app/` row (the route under `hasPact`), a new `features/session/` row, the `lib/live/` row (who starts and ends it), the D6 boundary bullet (the permission port), and a conventions bullet (consent versions, the fingerprint test, `startCameraSession` vs `startSession`, the pill stays `off`)
- `docs/DECISIONS.md`: the `## W15a decisions (slice wp4-mobile-start-live, 2026-12-31)` section, 14 items, before `## David's decisions`. W5 decision 5 and W12a decision 11 are each marked closed or done by W15a

### Removed

- None.

## Validation

### Phase 1: Characterise what must not change

- `uv run --directory services/api pytest tests/app/test_checkin_commands.py tests/app/test_snap_moment_draw.py tests/app/test_pact_commands.py tests/http/test_checkin_routes.py tests/http/test_start_draw_routes.py tests/http/test_pact_routes.py` at e3202f6: pass (109 tests, no failure)
- `npm test -w @cotraining/mobile -- features/checkin features/pact lib/api components/CameraLivePill` at e3202f6: first run 493 passed and 2 failed (under the parallel wave's load), second run 495/495 passed. The first run is logged as a load flake before any edit
- Step 1.2: `tests/http/test_checkin_routes.py::test_a_body_less_start_is_manual_and_records_no_consent` added; it passes after the API change

### Phase 2 and 3: API

- `uv run ruff check`, `uv run ruff format --check`: pass
- `uv run mypy` (strict): pass, 319 source files
- `uv run python -m tools.scan`: clean (clock/random guard and literal scan)
- `uv run pytest tests/app tests/http`: 806 passed
- `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_checkin_events.py tests/db/test_pact_events.py tests/db/test_snap_moments_store.py tests/db/test_planning_events.py` (localhost compose Postgres on 127.0.0.1:4711 only): 30 passed
- `npm run generate -w @cotraining/contracts` then `npm run check -w @cotraining/contracts`: "committed client is current and type-checks"

### Phase 4 to 6: Mobile

- `npm run typecheck -w @cotraining/mobile`: pass
- `npm run lint -w @cotraining/mobile` (zero warnings): pass
- `npm test -w @cotraining/mobile -- features/session`: 62 passed
- `npm test -w @cotraining/mobile` (all): 116 suites, 1745 tests passed, including `modal-guard`, `motion-guard`, `catalogues`, `routes` and `CameraLivePill.routes`
- No `expo-camera` and no new dependency: `git diff --cached --stat -- package-lock.json apps/mobile/package.json services/api/pyproject.toml services/api/uv.lock` prints nothing

### Phase 8: Negative controls (each restored from a scratchpad copy and checked with `cmp`, never `git checkout --`, because the files held uncommitted slice edits)

- (a) `consent = True` in place of `(consent_version is not None) if camera else True` in `app/checkin/commands.py`: `test_a_camera_start_without_a_consent_version_is_refused_before_the_draw` and `test_a_camera_start_without_a_consent_version_is_409_and_draws_nothing` FAIL (2 failed, 36 passed). After the restore: 38 passed
- (b) One word of `session.consent.row1` in `en.ts` changed ("You never choose when.") with no bump: `features/pact/rules.test.ts` FAIL (1 failed, 13 passed). After the restore: 14 passed
- (c) The `session/[session]` line moved from the `hasPact` group into the `signedIn` group of `_layout.tsx`: `features/pact/routes.test.tsx` FAIL (1 failed, 30 passed). After the restore: 31 passed

### Phase N: Project-wide validation (slice staged with `git -C C:/dev/af-wt/wp4-mobile-start-live add -A`)

- `node scripts/check.mjs`, run 1: exit 1 at the first step, `secret scan FAIL`. The one finding is `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149 generic-assignment`, in a file committed at base e3202f6 (by 2e4b732, wp7-expo-push-sender) that this slice does not touch. See Blockers. The scan of 1462 files reported no other finding at that run; a later edit of this log added one, removed in Rework 2 (F-M1)
- `node scripts/check.mjs --keep-going`, run 2 (to see every step): secret scan FAIL (as above); scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, scan, contracts, mobile lint, mobile typecheck, mobile test (116/1745), web lint, web typecheck, web test and web build all ok. pytest FAIL, with 1 failed and 2637 passed: `tests/db/test_migration_admin.py::test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner`. After the downgrade, the cluster's `ct_*` roles read as none (`set() == {'ct_api', ..., 'ct_readonly'}`): a cluster-global role race with a parallel slice's database tests on the shared Postgres, the `ct_owner` class the task names
  - Retry 1 (the task's rerun rule): `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_migration_admin.py` alone: 13 passed
  - Retry 2: the full `pytest` with `COTRAINING_REQUIRE_DB=1`: 1 failed, 2637 passed. This time `tests/db/test_migration.py::test_downgrade_drops_the_roles_nothing_else_uses` failed: the same cluster-global role assertion after a downgrade, a different test, while the wave's other slices ran database tests on the same Postgres
  - Retry 3: `COTRAINING_REQUIRE_DB=1 uv run pytest tests/db/test_migration.py tests/db/test_migration_admin.py` alone: 22 passed. Each run's one failure is a different role-set test, and each passes alone, so the class is the parallel load and not this slice, which changes no migration, role or grant. pytest therefore stood at 2637 passed out of 2638 on each full run, with the one failing test green on its own

### Rework 2 validation

- `npm run typecheck -w @cotraining/mobile`: pass. `npm run lint -w @cotraining/mobile` (zero warnings): pass
- `npx jest features/session`: 69 passed. `features/checkin/CheckInPanel`: 24 passed. `features/pact/rules`: 15 passed. `features/pact/queries`, `features/session/{ConsentSheet,queries,CameraNeeded,permission}`: 40 passed
- Negative controls (d), (e) and (f): see Rework 2. Each was seen red, then restored and confirmed with `cmp`
- `node scripts/secret-scan.mjs` (slice staged): 1 finding over 1468 files, `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` (base). This log adds none
- `node scripts/check.mjs --keep-going` (slice staged with `git -C C:/dev/af-wt/wp4-mobile-start-live add -A`): exit 1, with one step failed. That step is `secret scan FAIL`, on the base-commit wp7 plan line alone: 1 finding over 1468 files. Every other step passed in one pass, with no retry: scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy (319 files), pytest (2638 passed in one full run, the DB tests included), scan, contracts, mobile lint, mobile typecheck, mobile test (116 suites, 1758 tests), web lint, web typecheck, web test and web build. After the run, this log was restaged and the scan run again: 1 finding, the same base line

### Manual verification (pending human)

- The consent rows, the camera-needed text and the end copy, in English and Danish, are acceptable wording. How to verify: David (and counsel for row 6 and the receive-consent text, C1, C4) reads the `session` group in `apps/mobile/lib/i18n/en.ts` and `da.ts`. Status: **pending human verification**
- The screens match UX-SPEC 4 to 7 in hierarchy and reading order. How to verify: render on a simulator with the dev sign-in and a synthetic pact. Walk pre-start, consent and camera-needed with the default port; use a test build with a granting `CameraPermissionProvider` for live and end. Status: **pending human verification**
- Nothing outside the allowed scope was edited (`infra/` and `scripts/spikes/` untouched). How to verify: `git -C C:/dev/af-wt/wp4-mobile-start-live status --short`. Status: **pending human verification** (the implementer's own `git diff --cached --stat` shows no path under `infra/` or `scripts/`)

## Rework 2

Round 2 of wf-wave run wf-wave-wp4-mobile-start-live. The work list is the review log `.rpi-tracking/reviews/2026-12-31/wp4-mobile-start-live-review.md` (Needs Rework: 0 critical, 3 major, 8 minor) and its findings log. Every REQUEST_CHANGES and SUGGEST row was worked; the NOTE rows (RT13 to RT24) need no change, except RT23, which cost one sentence in decision 4. No API file changed in this round. Negative controls were restored from a scratchpad copy and checked with `cmp`, because the files hold uncommitted slice edits.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | this log | The Blockers entry names the wp7 plan file and line without quoting the assignment, and the Phase N claim is corrected. After staging, `node scripts/secret-scan.mjs` reports 1 finding over 1468 files: the base-commit wp7 plan line alone. This log adds none |
| F-M2 (RT2) | this log | The slice's part is removed (F-M1). The remaining red is the base-commit file, still unchanged on cotraining `main` e316212; clearing it is David's (Blockers). The scanner and the other slice's plan were not touched. `check.mjs` results are under Validation, Rework 2 |
| F-M3 (RT3, RT4) | `features/session/permission.ts`, `permission.test.tsx`, `features/checkin/CheckInPanel.tsx`, `CheckInPanel.test.tsx`, `features/session/SessionScreen.tsx`, `SessionScreen.test.tsx`, `features/session/CameraNeeded.tsx`, `CameraNeeded.test.tsx`, `lib/i18n/en.ts`, `lib/i18n/da.ts` | The port gains `available`. The default is `available: false`, and asking it answers `undetermined`, never `blocked`. The panel shows "Start with camera" only when an adapter is available. The route, reached by a link with no adapter, shows `session.noCamera` ("Sessions with the camera aren't in this version of the app yet. Start this session from Plan week or Today.") and a Go to Today key, instead of pre-start, the sheet or screen 8. The new key is additive in both catalogues, inside the marked `session` group, for David's read; it is outside `session.consent`, so the `s1-1` fingerprint holds. Tests: no camera key without an adapter; the key with one; the route's no-camera line, with nothing sent; screen 8 with no adapter never shows the blocked line; a real OS block still offers Open Settings. Negative control (f): the panel key shown without the `available` check makes 1 panel test fail; restored, 24/24 |
| F-m1 (RT5) | `features/checkin/CheckInPanel.tsx`, `CheckInPanel.test.tsx`, `features/session/SessionScreen.tsx`, `SessionScreen.test.tsx` | An End from the panel on a camera session ends the live store; a manual End leaves it alone (tested both ways). The session route ends the store when my camera session is read as no longer live (ended elsewhere, missed, disputed). A missed session that no screen reads keeps the pill until it is read; that is latent until wp4-capture-lib arms the camera and owns the lifecycle |
| F-m2 (RT6) | `features/session/view.ts`, `view.test.ts` | A camera session opens as ended (Sent) only when it is `submitted` or `verified`. Disputed or missed with `ended_at` reads not-startable |
| F-m3 (RT7) | `features/session/SessionScreen.test.tsx` | The Start answer and the re-read now carry injected moment fields (`moments`, `fire_at`, `moment_count`, `next_moment_at`, synthetic values). The test asserts that none of them renders. Negative control (e): `LiveSession` rendering `JSON.stringify(session)` makes it fail (1 failed); restored |
| F-m4 (RT8) | `features/session/SessionScreen.test.tsx` | AC-9.5 has its own case (an adapter not granted: Camera needed, no Start sent). Negative control (d): the permission check in `begin` replaced by `if (false)` makes 2 SessionScreen tests fail (19 passed); restored, 21/21 |
| F-m5 (RT9) | `features/pact/queries.test.tsx` | An `en` sign case, plus an `afterEach` locale reset |
| F-m6 (RT10) | `features/pact/rules.test.ts` | The server pattern is read from `services/api/cotraining/http/fields.py` as text (LF-folded), like the settings drift tests, and asserted to refuse a leading dash and 33 characters |
| F-m7 (RT11) | `features/session/SessionScreen.test.tsx` | The grant path through SessionScreen: undetermined, Start, Camera needed, Allow camera granted, back to the sheet, tick again (RT16: the sheet is a fresh agreement), Start, live. One camera Start is sent, with the version |
| F-m8 (RT12) | `features/session/ConsentSheet.tsx`, `ConsentSheet.test.tsx`, `features/session/queries.ts`, `queries.test.tsx`, `features/session/SessionScreen.tsx`, `features/pact/queries.ts`, `queries.test.tsx`, `features/pact/consent.ts` | The sheet keeps the language its box was ticked in. A switch after the tick unticks it, and `onStart(locale)` passes that language through `useCameraStart` into the body. The pact sign reads the locale when Sign is pressed, before the bearer wait. Tested: switch-unticks, the given locale wins, and a switch during the bearer wait leaves `da` |
| RT23 (NOTE) | `docs/DECISIONS.md` | Decision 4 names the `PactSign` change as non-additive |
| docs | `docs/DECISIONS.md`, `apps/mobile/AGENTS.md` | Decision 5 (the locale at the agreeing act), decision 8 (`available`, the no-camera line), decision 9 (the store's other ends, Sent only when submitted or verified); the AGENTS.md `features/session/` row and the D6 bullet |

Stray? None. Every path dirty at the start of this round was this slice's own or the reviewer's (the review and findings logs, staged here unchanged with `git add -A`, never edited).

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | baseline counts recorded above |
| Step 1.2 | `[x]` | `tests/http/test_checkin_routes.py` characterisation case |
| Step 2.1 | `[x]` | `http/fields.py` `ConsentVersion` |
| Step 2.2 | `[x]` | `StartBody` fields and pair validator |
| Step 2.3 | `[x]` | `start_session` passes them |
| Step 2.4 | `[x]` | `CheckInService.start` |
| Step 2.5 | `[x]` | consent cases live in `test_snap_moment_draw.py`, plus one manual case in `test_checkin_commands.py` (see Deviations) |
| Step 2.6 | `[x]` | `tests/db/test_checkin_events.py` |
| Step 2.7 | `[x]` | `tests/http/test_start_draw_routes.py` |
| Step 3.1 | `[x]` | `PactSign` and `sign_pact` |
| Step 3.2 | `[x]` | `PactService.sign` |
| Step 3.3 | `[x]` | app, DB and HTTP pact tests |
| Step 3.4 | `[x]` | contracts regenerated and checked |
| Step 3.5 | `[x]` | `services/api/AGENTS.md` |
| Step 4.1 | `[x]` | `rules.ts` and the fingerprint tests |
| Step 4.2 | `[x]` | the sign body (`features/pact/consent.ts` added, see Deviations) |
| Step 4.3 | `[x]` | `startCameraSession` and `useCameraStartSession` beside the unchanged manual calls (see Deviations) |
| Step 5.1 | `[x]` | `features/session/rules.ts` |
| Step 5.2 | `[x]` | `features/session/permission.ts` (test is `.tsx`) |
| Step 5.3 | `[x]` | `features/session/view.ts` (no separate `starting` phase, see Deviations) |
| Step 5.4 | `[x]` | `features/session/queries.ts` |
| Step 6.1 | `[x]` | `session` group in both catalogues |
| Step 6.2 | `[x]` | `ConsentSheet.tsx` |
| Step 6.3 | `[x]` | `CameraNeeded.tsx` |
| Step 6.4 | `[x]` | `LiveSession.tsx` (ticks through `useNow`) |
| Step 6.5 | `[x]` | `MomentCue.tsx` |
| Step 6.6 | `[x]` | `EndSend.tsx` |
| Step 6.7 | `[x]` | `SessionScreen.tsx` |
| Step 6.8 | `[x]` | route file and one layout line |
| Step 6.9 | `[x]` | `routes.test.tsx`, `CameraLivePill.routes.test.tsx` |
| Step 6.10 | `[x]` | `CheckInPanel.tsx` secondary key (see Deviations) |
| Step 7.1 | `[x]` | `docs/DECISIONS.md` W15a section |
| Step 7.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 8.1 | `[x]` | three negative controls, all seen red and green again |
| Step 8.2 | `[?]` | `node scripts/check.mjs` stays red on the base-commit secret-scan finding; every other step is green (see Blockers) |
| Step 8.3 | `[x]` | ruff import-order fix in `tests/db/test_snap_moments_store.py` (`ruff check --fix`) |
| Step 8.4 | `[x]` | the one non-minor item is documented under Blockers |
| Rework 2 (added) | `[x]` | F-M1 to F-M3 and F-m1 to F-m8 worked; see Rework 2 |

## Additional or Deviating Changes

- A new `startCameraSession` instead of an optional body on `startSession`
  - Reason: `startSession(baseUrl, bearer, sessionId, fetchImpl?)` takes `fetchImpl` fourth, and existing tests pass it there. A separate call leaves the manual Start byte-identical and its tests untouched. `useCameraStartSession` sits beside `useStartSession` for the same reason
  - Trace: Step 4.3
- Consent tests live in `tests/app/test_snap_moment_draw.py`, not `test_checkin_commands.py`
  - Reason: that file owns every camera-Start case and its `_refused_writing_nothing` helper. `test_checkin_commands.py` (the manual loop) got the one manual case
  - Trace: Step 2.5
- Plan-unlisted test files that call the camera Start were updated with `**CONSENT`: `tests/app/test_checkin_analytics.py`, `tests/db/test_snap_moments_store.py`
  - Reason: a camera Start without a version is now `consent_required`, so these existing camera-path tests needed the version to keep testing what they tested
  - Trace: Step 2.4
- `features/pact/consent.ts` (`consentLocale()`) added
  - Reason: both the pact sign and the session Start need the locale; one reader of the locale store keeps `rules.ts` free of i18n imports
  - Trace: Steps 4.2, 5.4
- No separate `starting` phase in `view.ts`
  - Reason: "Start key spinner while the server draws" (UX-SPEC 5 row 7) is the consent sheet's busy key, so a phase of its own would add nothing
  - Trace: Step 5.3
- The check-in panel's camera entry is a secondary `ActionButton` (`router.push`), not a `TextLink`
  - Reason: `TextLink` needs expo-router's `Link`, and every test that mounts the panel (Plan week, Today, rescue) mocks expo-router with `useRouter` only. A key keeps those mocks and Today's one-primary-key rule
  - Trace: Step 6.10
- `session.cue.label` uses `{{step}}`, not `{{count}}`
  - Reason: `count` would switch on i18next's plural lookup for a label that has no plural
  - Trace: Step 6.1
- Three `checkin.refusal` keys added (`consent_required`, `planned_minutes_out_of_range`, `session_too_short`)
  - Reason: `CHECKIN_CODES` gained the codes, and `checkinRefusalKey` maps every code to a catalogue key
  - Trace: Step 4.3
- `delivery/<slug>/STATUS.json` not written
  - Reason: the worktree is the cotraining repository, which has no `delivery/` folder. Stage status went to CENTRAL through `fabrikken_emit_event`
  - Trace: out-of-band
- Assumptions taken unattended, as the plan's Open Decisions recommend: permission port with no adapter; pill `off`; format-only version check; `PactSign` required; locale `da`|`en` stored as given; version `s1-1`; planned lengths 30, 45, 60, 90 with default 45; "How snaps work" links to `/pact`; AC-X12 applies at merge
  - Trace: plan § Open Decisions

## Blockers

- The `node scripts/check.mjs` secret-scan step fails on `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`. The file was committed at base e3202f6 by 2e4b732 and is still unchanged on `main` (e316212). The match is a constant that names an environment variable (the Expo access token's variable name, on that line of that plan), not a secret value; this log does not quote it, because a quote is itself a finding (round-1 review, F-M1). This slice changes no line the scan flags: see Rework 2 for the scan run after this log's last edit. Every W15a slice run on this base will hit it. Options: (a) one `value` allowlist entry in `scripts/secret-scan.mjs` for that exact text, with its reason (the W1b rule), as its own small slice or at integration; (b) reword line 149 of that plan file so it does not read as an assignment; (c) accept the red step for this slice only. Recommended: (a), decided by David, because silencing a scanner is a security decision and not this slice's to take. The implementer did not edit the scanner or the other slice's plan
- The pytest `tests/db/test_migration_admin.py` failure in run 2 is the shared-cluster role race of the parallel wave, not this slice: the slice changes no migration, role or grant. The retries are logged under Validation

## Release Summary

60 paths written by this stage: 23 added (the route file, `features/pact/consent.ts`, 10 source and 10 test files under `features/session/`, and this log) and 37 modified. The research and plan artefacts are staged with them, unchanged. No migration, no new dependency, no new setting, no `infra/` or `scripts/` change. API: a camera Start (body with `planned_minutes`) now needs `consent_version` and `consent_locale`, or it gets 409 `consent_required`. `POST /v1/pacts/{id}/sign` needs both (422 without them). Any old client that signs with only `weekly_target` stops working; the app in this slice is updated, and there are no real users (cotraining-D12). Deployment: none from this slice (no deploy, az, gh or eas call). At integration, regenerate the contracts rather than hand-merging them, keep both sides in `docs/DECISIONS.md`, `services/api/AGENTS.md`, `app/_layout.tsx`, `lib/i18n/*` and the CheckInPanel, and bump `SESSION_CONSENT_TEXT_VERSION` (adding its fingerprint line) if David or counsel change the `session.consent` wording. On a device no camera Start is offered until wp4-capture-lib supplies the `CameraPermission` adapter (`available: true`), and the manual Start is the device path (round 2, F-M3). Round 2 rewrote 20 of the slice's files and added no new path: one `session.noCamera` key in each catalogue (marked for David's read), and no API, contract, migration, dependency, `infra/` or `scripts/` change.
