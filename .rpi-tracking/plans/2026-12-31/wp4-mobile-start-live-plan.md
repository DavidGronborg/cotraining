<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-mobile-start-live | agent: plan:wp4-mobile-start-live -->
# Implementation Plan: wp4-mobile-start-live (consent version on the server; screens 7, 8, 9, 10, 14 on the Start API)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-mobile-start-live-research.md` (in the worktree `C:/dev/af-wt/wp4-mobile-start-live`)
**Date:** 2026-12-31
**Task kind:** new - STAGE-INPUT `taskKind`; extends the landed Start route and pact sign with consent payload fields and adds the session screens
Recurrence verdict: DOWN - the class "consent agreed to but no server record of which text" goes down because the Start and the pact signature now carry a version token the server stores in the append-only event, a camera Start without one is refused by the existing machine, and a drift test ties each version constant to its catalogue text so a wording change without a bump fails the chain

Repository: every path below is relative to the worktree `C:/dev/af-wt/wp4-mobile-start-live` (branch `run/wp4-mobile-start-live`, cut from `main` e3202f6). Rules: the worktree's `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`, `services/api/AGENTS.md`. The verification command is the worktree CLAUDE.md's `node scripts/check.mjs` (= `--fast`), never the platform's chain.

Start gates (research `### Start Gates`): Already shipped NO, task kind new, premise N/A. Nothing blocks. No migration is needed (research §Selected Approach: `domain_events` payload is free JSON), so the "stop at plan if a migration is unavoidable" bound does not fire.

## Overview

Store the consent text version and locale on the server (the camera Start's `session_started` event and the pact sign event, as payload fields, no migration), refuse a camera Start without a version, and build the mobile session flow, screens 7, 8, 9, 10 and 14, as one routed screen `/session/[session]` against that Start API, with the camera itself left to wp4-capture-lib / wp4-mobile-snapnow.

## Objectives

### User Requirements

- "API: the Start carries the consent sheet's text version and the session_started event stores it with the time" — Source: STAGE-INPUT task (1)
- "the pact signing and the partner's receive-consent store their text version on the server too" — Source: STAGE-INPUT task (1); counsel brief gap 2; THREAT-MODEL T8 (`THREAT-MODEL.md:56`)
- "both as event payload fields in the existing event store, no migration" — Source: STAGE-INPUT task (1)
- "Reject a camera Start without a consent version; the manual Start stays as it is." — Source: STAGE-INPUT task (1); SPEC AC-4.5, AC-9.5
- "Mobile: screens 7, 8, 9, 10 and 14 as the design draws them against the Start API" (pre-start, per-session consent sheet, started state with the camera-live indicator, in-session screen, end path into the landed End and submit) — Source: STAGE-INPUT task (2); UX-SPEC 3-7 (`UX-SPEC.md:84-185`)
- "the consent copy from the catalogue pattern; the wording is new copy marked for David's and counsel's read" — Source: STAGE-INPUT task (2)
- "the moment draw happens server-side and the app never learns a moment in advance" — Source: STAGE-INPUT task (2); W12a decisions 1, 2, 5, 8 (`docs/DECISIONS.md:1074-1090`)
- "Snap capture itself is the next slice (wp4-capture-lib, wp4-mobile-snapnow): link to it as a named follow-up" — Source: STAGE-INPUT task (2)
- "Design-system components and tokens, a11y pass 1 and 2 rules. Add the slice's DECISIONS section; update both AGENTS.md files and the contracts the way CLAUDE.md says." — Source: STAGE-INPUT task (2)
- Bounds: no real users, synthetic data only, no secrets, no deploy/az/gh/eas call, no git remote, no edit to `infra/` or `scripts/spikes/`, no new dependency — Source: STAGE-INPUT bounds
- Shared mobile files (`app/_layout.tsx`, `lib/i18n`, fixtures, Today) edited minimally and additively — Source: STAGE-INPUT parallel note
- Verification: `node scripts/check.mjs` exits 0 with the slice staged; on a `tests/db` XX000 on `ct_owner`, a deadlock, or a jest timeout under load only, wait and rerun up to 12 times, noting each retry — Source: STAGE-INPUT verification

### Derived Objectives

- The camera Start feeds the existing machine `Start(consent=consent_version is not None)`, so a missing version is `409 consent_required` before `_draw` and before any write — Derived from: research §Selected Approach, `domain/planned_session.py:316-317`, `app/checkin/commands.py:404-410`
- The response schema stays free of any moment field, count or planned length — Derived from: research §Evidence `http/planning.py:104-129`, `tests/http/test_start_draw_routes.py` schema enumeration
- The product analytics event gains no property (`EventProperties` pinned to `mode`, `reproof`) — Derived from: research §Implementation impact, `tests/analytics/test_recorder.py`
- Every phase of the session flow is inline in one routed screen; no `Modal`, no modal presentation — Derived from: research Alternative E, `apps/mobile/AGENTS.md:99`, `components/modal-guard.test.ts`
- Camera permission (screen 8) is a `CameraPermission` port with no adapter mounted; the device reads "not granted" until the capture slice supplies one — Derived from: research Open Decision 1 (a), the no-new-dependency bound
- The pill never claims a camera this slice does not arm: the live phase calls `startLive()` then `setIndicator('off')` — Derived from: research Open Decision 2 (a), UX-SPEC 5 row 9
- The pact sign sends `CONSENT_TEXT_VERSION` (closes W5 decision 5) and a new `SESSION_CONSENT_TEXT_VERSION` mirrors the session sheet with a drift test — Derived from: research §Implementation impact, `features/pact/rules.ts:24-28`, `docs/DECISIONS.md:418`

## Root Cause and Fix

N/A - task kind is new: a feature with two server payload fields and new screens, not a defect fix.

## Context

### Files this plan touches

API (`services/api`):

- `services/api/cotraining/http/fields.py` — modify: add `ConsentVersion` (a bounded token pattern as a string, no numeric literal) beside `LocaleCode` (`:54`)
- `services/api/cotraining/http/checkin.py` — modify: `StartBody` (`:62-67`) gains `consent_version`, `consent_locale`; `start_session` (`:95-106`) passes them
- `services/api/cotraining/app/checkin/commands.py` — modify: `CheckInService.start` (`:383-454`) takes the two fields, feeds consent to the machine on the camera path, writes them in the `session_started` payload
- `services/api/cotraining/http/pacts.py` — modify: `PactSign` (`:57-62`) gains required `consent_version`, `consent_locale`; `signPact` (`:200-211`) passes them
- `services/api/cotraining/app/pact/commands.py` — modify: `sign` (`:332-366`) takes them and writes them into the sign event payload (`:362`)
- `services/api/tests/app/test_checkin_commands.py` — modify: new consent cases
- `services/api/tests/app/test_snap_moment_draw.py` — modify: camera-Start calls carry a version; a no-version case writes no moment
- `services/api/tests/app/test_pact_commands.py` — modify: sign event payload carries the version
- `services/api/tests/app/pact_support.py` — read-only reference (its `sign` helper keeps working through the service's keyword defaults; modify only if a test needs the version)
- `services/api/tests/db/test_checkin_events.py` — modify: DB twin of the camera Start payload
- `services/api/tests/db/test_pact_events.py` — modify: DB twin of the sign payload
- `services/api/tests/http/test_start_draw_routes.py` — modify: body validation, 409 without version, schema still has no moment
- `services/api/tests/http/test_pact_routes.py` — modify: sign posts (`:72-73, :99-101, :116, :189-192`) carry the two fields; a 422 case without them
- `services/api/tests/http/test_checkin_routes.py` — read-only reference: the manual Start (no body) stays green unchanged (characterisation)
- `services/api/AGENTS.md` — modify: the Check-in bullet (`:108`) and the pact bullet
- `services/api/cotraining/domain/planned_session.py`, `cotraining/domain/state_machine.py` — read-only reference (`Start.consent`, `CONSENT_REQUIRED`)
- `services/api/cotraining/settings.py` — read-only reference (no new setting)

Contracts:

- `packages/contracts/openapi.json` — regenerate (never by hand)
- `packages/contracts/src/schema.d.ts` — regenerate (never by hand)

Mobile (`apps/mobile`):

- `apps/mobile/lib/api/checkin.ts` — modify: `startSession` (`:35-37`) takes an optional camera body; `CHECKIN_CODES` (`:60-72`) gains `consent_required`, `planned_minutes_out_of_range`, `session_too_short` where missing
- `apps/mobile/lib/api/checkin.test.ts` — modify
- `apps/mobile/lib/api/pact.ts` — modify: `signPact` (`:94-101`) body type follows the regenerated schema
- `apps/mobile/lib/api/pact.test.ts` — modify
- `apps/mobile/features/pact/rules.ts` — modify: `CONSENT_TEXT_VERSION` comment (now sent), add `SESSION_CONSENT_TEXT_VERSION`
- `apps/mobile/features/pact/rules.test.ts` — modify: format and catalogue drift tests for both constants
- `apps/mobile/features/pact/queries.ts` — modify: `:160` sends `consent_version` and `consent_locale`
- `apps/mobile/features/pact/queries.test.tsx`, `apps/mobile/features/pact/PactTermsScreen.test.tsx` — modify: assert the sign body
- `apps/mobile/features/checkin/queries.ts` — modify: `useStartSession` (`:62`) accepts an optional camera body (additive)
- `apps/mobile/features/checkin/queries.test.tsx` — modify
- `apps/mobile/features/checkin/CheckInPanel.tsx` — modify (additive): a "Start with camera" link key into `/session/[session]` beside the unchanged manual Start (`:84-105`)
- `apps/mobile/features/checkin/CheckInPanel.test.tsx` — modify
- `apps/mobile/features/session/rules.ts` — add: `PLANNED_MINUTES_OPTIONS`, `PLANNED_MINUTES_DEFAULT` within `SESSION_MIN_MINUTES`..`SESSION_MAX_HOURS`
- `apps/mobile/features/session/view.ts` — add: pure phase logic (`pre-start`, `consent`, `camera-needed`, `starting`, `live`, `ending`, `ended`) and refusal-to-copy mapping
- `apps/mobile/features/session/permission.ts` — add: the `CameraPermission` port, a "not granted" default, a provider for tests
- `apps/mobile/features/session/queries.ts` — add: the camera Start mutation (wraps `useStartSession` with the body), reuses `useEndSession`
- `apps/mobile/features/session/SessionScreen.tsx` — add: screen 7 pre-start and the phase switch
- `apps/mobile/features/session/ConsentSheet.tsx` — add: screen 7's inline consent panel (six rows, one checkbox, Start key, "Pause the pact" line, "How snaps work" link)
- `apps/mobile/features/session/CameraNeeded.tsx` — add: screen 8
- `apps/mobile/features/session/LiveSession.tsx` — add: screen 9 (time, strip placeholder "Snaps will appear here", End key gated at `SESSION_MIN_MINUTES`)
- `apps/mobile/features/session/MomentCue.tsx` — add: screen 10, a presentational cue driven by props, mounted behind no feed
- `apps/mobile/features/session/EndSend.tsx` — add: screen 14 (sending, couldn't send / retry, sent with minutes)
- `apps/mobile/features/session/*.test.ts(x)` — add: `view.test.ts`, `rules.test.ts`, `permission.test.ts`, `SessionScreen.test.tsx`, `ConsentSheet.test.tsx`, `CameraNeeded.test.tsx`, `LiveSession.test.tsx`, `MomentCue.test.tsx`, `EndSend.test.tsx`
- `apps/mobile/app/session/[session].tsx` — add: re-exports `SessionScreen`
- `apps/mobile/app/_layout.tsx` — modify (one additive line): `<Stack.Screen name="session/[session]" />` in the `signedIn && hasPact` group (`:48-57`)
- `apps/mobile/features/pact/routes.test.tsx` — modify (additive): the route map (`:127-138`) and a guard case for `/session/[session]`
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify (additive): the new route rendered with a live session shows the pill
- `apps/mobile/lib/i18n/en.ts`, `apps/mobile/lib/i18n/da.ts` — modify (additive): a `session` key group, marked `COPY FOR DAVID AND COUNSEL TO READ (C1, C4)`
- `apps/mobile/lib/i18n/catalogues.test.ts` — read-only reference (forces both catalogues to match)
- `apps/mobile/lib/live/live-store.ts` — read-only reference (unchanged; its test reads the source)
- `apps/mobile/features/auth/ui.tsx` — read-only reference (`ActionButton`, `Checkbox`, `TextLink`, `Screen`)
- `apps/mobile/lib/tokens/source.ts`, `apps/mobile/components/metrics.ts`, `apps/mobile/components/announce.ts`, `apps/mobile/components/useReducedMotion.ts` — read-only reference
- `apps/mobile/features/account/export-file.ts` — read-only reference (the port-with-no-adapter pattern)
- `apps/mobile/lib/testing/fixtures.ts` — modify only if a session-flow fixture is missing, additively
- `apps/mobile/AGENTS.md` — modify: rows for `features/session/`, `app/session/[session].tsx`, the permission port, the pill rule
- `docs/DECISIONS.md` — modify: a `## W15a decisions (slice wp4-mobile-start-live, 2026-12-31)` section before `## David's decisions` (`:1136`)

### Standards to follow

- `CLAUDE.md` (worktree) — commands; `node scripts/check.mjs` is the slice's verification; Repeat threshold 3
- `AGENTS.md` (worktree root) `:51` — contracts generated with `npm run generate -w @cotraining/contracts`, never edited
- `services/api/AGENTS.md` — refusals are 409 with a stable domain code raised before any write; event payload keys are ids and tokens, never free text; `tools.scan` LIT001 (no settings default as a numeric literal outside `settings.py`)
- `apps/mobile/AGENTS.md:11, :94` — a routed screen re-exports a `features/` screen; guarded routes sit in the `hasPact` group
- `apps/mobile/AGENTS.md:98-99, :113` — pill and announcer only in `app/_layout.tsx`; `Modal` only in `LiveAwareModal`; every control has a label, role and `MIN_TARGET` 44 pt; `checkEachTest()` in every `describe`; no `Animated` builders or `LayoutAnimation` outside `components/streak-motion.tsx`; no `numberOfLines`, no `allowFontScaling={false}`; `useAnnounce` for a screen's own changes
- UX-SPEC 6 and 11 — numbers in copy by interpolation from a `rules.ts` mirror, never literals; partner name interpolated
- `fabrik-ui` (platform CLAUDE.md rule 5) — tokens not raw values; design-system components before custom ones; `live` / `live-soft` / `on-live` tokens only for camera-live

### External dependencies

- None new. Existing: FastAPI/Pydantic (API), expo-router, React Query, Zustand, jest-expo + React Native Testing Library (mobile), at the versions pinned in the lockfiles. No `expo-camera`.

## Adjacent Code

- `services/api/cotraining/app/checkin/commands.py:362-381` (`_draw`) — reads `planned_minutes`; unchanged: the consent refusal happens before it is called, so no moment is drawn for a refused Start.
- `services/api/cotraining/app/checkin/commands.py:176-192` (`checkin_event`) — writes the payload keys; unchanged: it already takes `**payload`.
- `services/api/cotraining/http/planning.py:104-129` (`SessionResponse`) — the Start's response; unchanged: no consent, moment or planned length is echoed.
- `services/api/cotraining/app/pact/commands.py:396-404` (`ConsentPause`) — the pause consent; unchanged: a different consent (pause needs the partner), not a text version.
- `apps/mobile/features/checkin/CheckInPanel.tsx:84-105` — the manual Start and End; the manual path is unchanged (cotraining-D8); only an additive link key appears.
- `apps/mobile/lib/live/live-store.ts` — the pill's state; unchanged in shape, newly called by `LiveSession` (`startLive`, `setIndicator('off')`, `endLive`).
- `apps/mobile/components/CameraLivePill.tsx` — reads the store; unchanged.
- `apps/mobile/features/verify/`, `features/rescue/` — mount `CheckInPanel`; unchanged, they inherit the additive link key only where the panel shows Start for the owner of a not-reproof session.

## Simplest Version Considered

The smallest change meeting the API requirement is two optional payload fields and a `consent=version is not None` line. That alone leaves the mobile half unmet, so the plan adds the five screens; it keeps them in one route with in-screen phases (not four routes), puts the permission behind a port with no adapter (not a dependency), and leaves screen 10 presentational with no trigger. It does not add a server allow-list of versions (research Alternative D), a consent table (Alternative A), or a separate consent route (Alternative C).

## Implementation Checklist

### [ ] Phase 1: Characterise what must not change

<!-- parallelizable: false -->

- [ ] Step 1.1: Run the existing API and mobile tests for the Start, sign and panel before any edit, and record pass counts in the changes log: `uv run --directory services/api pytest tests/app/test_checkin_commands.py tests/app/test_snap_moment_draw.py tests/app/test_pact_commands.py tests/http/test_checkin_routes.py tests/http/test_start_draw_routes.py tests/http/test_pact_routes.py` and `npm test -w @cotraining/mobile -- features/checkin features/pact lib/api components/CameraLivePill`
  - Why: platform CLAUDE.md rule 2 (characterisation first; existing behaviour is an acceptance criterion); user requirement "the manual Start stays as it is"
  - Success: both commands pass at e3202f6; counts recorded
  - Validation: the two commands above
- [ ] Step 1.2: Add a characterisation test in `services/api/tests/http/test_checkin_routes.py` (if not already present) that a bodyless `POST /v1/sessions/{id}/start` returns 200, `check_in_mode == "manual"`, and its `session_started` event has no `consent_version` key
  - Why: user requirement "the manual Start stays as it is"; research §Implementation impact (manual Start records no consent)
  - Success: the test passes before Phase 2 and after it unchanged
  - Validation: `uv run --directory services/api pytest tests/http/test_checkin_routes.py`

### [ ] Phase 2: API, the consent version on the Start

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `ConsentVersion = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9.-]{0,31}$")]` to `services/api/cotraining/http/fields.py` after `LocaleCode` (`:54`), with a docstring line "a consent text version token the app sends; recorded, not judged (W15a decision)"
  - Why: research §Implementation impact (bounded token, same shape as `w5-1`); Open Decision 3 (format-only)
  - Success: the type imports; the bound lives in a string pattern, so `tools.scan` LIT001 finds nothing
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 2.2: In `services/api/cotraining/http/checkin.py:62-67`, `StartBody` gains `consent_version: ConsentVersion | None = None` and `consent_locale: LocaleCode | None = None`, plus a `model_validator(mode="after")` that refuses one without the other (422); `planned_minutes` stays required; `extra="forbid"` stays. Update the docstring: the camera Start carries the consent sheet's version (AC-4.5, AC-9.5)
  - Why: user requirement (1); research Open Decision 4 (locale with the version, T8)
  - Success: a body `{planned_minutes, consent_version, consent_locale}` validates; a body with only one of the pair, or only a consent version, is 422
  - Validation: `uv run --directory services/api pytest tests/http/test_start_draw_routes.py`
- [ ] Step 2.3: In `start_session` (`checkin.py:95-106`), pass `consent_version` and `consent_locale` from the body (or `None` without a body) to `container.checkin.start(...)` as keyword arguments; docstring: "a camera Start without a consent version is 409 `consent_required`"
  - Why: user requirement (1)
  - Success: the route compiles under mypy strict
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.4: In `services/api/cotraining/app/checkin/commands.py:383-454`, `start(self, user_id, session_id, planned_minutes=None, *, consent_version: str | None = None, consent_locale: str | None = None)`. Compute `camera = planned_minutes is not None and not reproof` before `decide_now`; pass `Start(consent=(consent_version is not None) if camera else True, at=now)`; keep `self._refuse_if(decision)` before any write; on the camera branch add `consent_version=consent_version, consent_locale=consent_locale` to the `checkin_event(...)` payload (`:438-446`), beside `started_at`; the manual and re-proof branches write no consent key. Update the method and module docstrings (`:35-43`) accordingly, and keep the comment "no camera in the manual mode: no consent to withhold"
  - Why: user requirement (1) "stores it with the time" (`started_at` is the time) and "reject a camera Start without a consent version"; research §Selected Approach; domain `planned_session.py:316-317`
  - Success: a camera Start without a version raises `PlanningConflict("consent_required")`, draws nothing, inserts no moment, pushes nothing, writes no event; with one the event payload holds `consent_version`, `consent_locale`, `started_at`, `reproof`; the analytics `EventProperties` call is unchanged
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_commands.py tests/app/test_snap_moment_draw.py`
- [ ] Step 2.5: Tests in `services/api/tests/app/test_checkin_commands.py` and `test_snap_moment_draw.py`: (a) camera Start with version stores both keys in the `session_started` payload; (b) camera Start without version is `consent_required` with zero `snap_moments` rows, zero events, zero pushes; (c) re-proof with `planned_minutes` and a version stays manual and records no consent key; (d) existing camera-Start calls in `test_snap_moment_draw.py` pass a version
  - Why: user requirement (1); research §Implementation impact (Tests)
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app`
- [ ] Step 2.6: DB twin in `services/api/tests/db/test_checkin_events.py`: a camera Start against the local Postgres stores `consent_version` and `consent_locale` in `domain_events.payload` of the `session_started` row
  - Why: research §Implementation impact (DB twins); the payload is stored, not just built
  - Success: the test passes against localhost compose Postgres only
  - Validation: `uv run --directory services/api pytest tests/db/test_checkin_events.py`
- [ ] Step 2.7: HTTP tests in `services/api/tests/http/test_start_draw_routes.py`: 200 with the full body; 409 `consent_required` with `planned_minutes` and no version; 422 for a version without locale, for an invalid token (`"W5 1"`, 33 chars), and for an unknown field; the response-schema enumeration test still finds no moment, count or planned-length field and no consent field
  - Why: user requirement (1); derived objective (response free of the draw)
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/http/test_start_draw_routes.py`

### [ ] Phase 3: API, the consent version on the pact signature

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/cotraining/http/pacts.py:57-62`, `PactSign` gains required `consent_version: ConsentVersion` and `consent_locale: LocaleCode`; docstring: "the version of the partner receive-consent text the signer read (AC-2.3, T8)". `signPact` (`:200-211`) passes both to `container.pacts.sign(...)` as keywords
  - Why: user requirement "the pact signing and the partner's receive-consent store their text version on the server"; research Open Decision 3 (required, 422 without)
  - Success: a sign body without the pair is 422
  - Validation: `uv run --directory services/api pytest tests/http/test_pact_routes.py`
- [ ] Step 3.2: In `services/api/cotraining/app/pact/commands.py:332-366`, `sign(self, user_id, pact_id, weekly_target, *, consent_version: str | None = None, consent_locale: str | None = None)`; the event at `:362` becomes `_event(..., weekly_target=weekly_target, **consent)` where `consent` holds the two keys only when `consent_version` is given. Docstring: the signature records the receive-consent text version (T8)
  - Why: user requirement (1); keyword defaults keep the 23 existing `.sign(` call sites (`tests/app/pact_support.py`, `test_pact_commands.py`, `tests/db/test_pact_events.py`, `tests/db/test_planning_events.py`) unchanged, while the HTTP layer, the only production caller, requires them (Open Decision 3, assumption)
  - Success: mypy strict passes; existing pact tests pass unchanged
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py tests/db/test_pact_events.py tests/db/test_planning_events.py`
- [ ] Step 3.3: Tests: `tests/app/test_pact_commands.py` (the sign event payload holds `consent_version`, `consent_locale`, `weekly_target`, for both the first signature and the activating one); `tests/db/test_pact_events.py` (DB twin); `tests/http/test_pact_routes.py` (update the posts at `:72-73, :99-101, :116, :189-192` to `{"weekly_target": n, "consent_version": "w5-1", "consent_locale": "da"}` or `"en"`, and add 422 cases without the pair and with a bad token)
  - Why: user requirement (1); research §Implementation impact (Tests)
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py tests/db/test_pact_events.py tests/http/test_pact_routes.py`
- [ ] Step 3.4: Regenerate contracts: `npm run generate -w @cotraining/contracts`, then `npm run check -w @cotraining/contracts`
  - Why: `AGENTS.md:51`; research §Implementation impact
  - Success: `packages/contracts/openapi.json` and `src/schema.d.ts` show `StartBody.consent_version`, `consent_locale` (optional) and `PactSign.consent_version`, `consent_locale` (required); the check exits 0
  - Validation: `npm run check -w @cotraining/contracts`
- [ ] Step 3.5: Update `services/api/AGENTS.md`: the Check-in bullet (`:108`) says the camera Start body is `planned_minutes` + `consent_version` + `consent_locale`, `session_started` stores the pair with `started_at` for a camera Start only, no version is 409 `consent_required` before the draw, the manual Start has no body; the pact bullet says the sign event stores the receive-consent version and locale (T8)
  - Why: user requirement "update both AGENTS.md files"; platform rule 7
  - Success: the two bullets name the fields and the 409
  - Validation: (manual verification) read the diff

### [ ] Phase 4: Mobile, the API clients and version constants

<!-- parallelizable: false -->

- [ ] Step 4.1: In `apps/mobile/features/pact/rules.ts:24-28`, rewrite the `CONSENT_TEXT_VERSION` comment (now sent with the signature, W15a) and add `export const SESSION_CONSENT_TEXT_VERSION = 's1-1';` with a comment: the version of the per-session consent sheet (`session.consent.*`), bump on any change in either catalogue. In `features/pact/rules.test.ts` add: both match `^[a-z0-9][a-z0-9.-]{0,31}$` (the server pattern); and a drift test that hashes `en.pactTerms.consent` + `da.pactTerms.consent` and the `session.consent` rows of both catalogues against recorded hashes beside each version, so a copy change without a version bump fails
  - Why: derived objective (drift test); research §Implementation impact; Recurrence verdict mechanism
  - Success: tests pass; editing a consent row without updating the hash and version fails the test (negative control, Phase 8)
  - Validation: `npm test -w @cotraining/mobile -- features/pact/rules`
- [ ] Step 4.2: In `apps/mobile/lib/api/pact.ts:94-101`, `signPact`'s body type is the regenerated `PactSign`; in `features/pact/queries.ts:160` send `{ weekly_target: weeklyTarget, consent_version: CONSENT_TEXT_VERSION, consent_locale: <current locale from lib/i18n/locale-store> }`. Update `lib/api/pact.test.ts`, `features/pact/queries.test.tsx`, `features/pact/PactTermsScreen.test.tsx` to assert the body
  - Why: user requirement (partner receive-consent version on the server); closes W5 decision 5 (`docs/DECISIONS.md:418`)
  - Success: the tests assert the three fields; typecheck passes
  - Validation: `npm test -w @cotraining/mobile -- features/pact lib/api/pact` and `npm run typecheck -w @cotraining/mobile`
- [ ] Step 4.3: In `apps/mobile/lib/api/checkin.ts:35-37`, `startSession(baseUrl, bearer, sessionId, body?: StartBody)` posts the body only when given (the manual call stays bodyless); in `:60-72` add `consent_required`, `planned_minutes_out_of_range` and `session_too_short` to `CHECKIN_CODES` where missing; `checkinErrorKind` maps them. In `features/checkin/queries.ts:62`, `useStartSession` accepts an optional body in its mutation variables (additive, default undefined). Update `lib/api/checkin.test.ts` and `features/checkin/queries.test.tsx`: bodyless call unchanged, camera body sent as given
  - Why: research §Implementation impact (`lib/api/checkin.ts`); user requirement "manual Start stays as it is"
  - Success: tests pass; existing CheckInPanel tests unchanged and green
  - Validation: `npm test -w @cotraining/mobile -- lib/api/checkin features/checkin`

### [ ] Phase 5: Mobile, the session feature (logic and port)

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `apps/mobile/features/session/rules.ts`: `PLANNED_MINUTES_OPTIONS` (proposal `[30, 45, 60, 90]`) and `PLANNED_MINUTES_DEFAULT = 45`, each a planned length the app offers; `rules.test.ts` asserts every option lies in `[SESSION_MIN_MINUTES, SESSION_MAX_HOURS * 60]` from `features/checkin/rules.ts` and the default is an option
  - Why: UX-SPEC 4 ("of about 45 min"); the Start needs `planned_minutes` (`http/checkin.py:62-67`) and the session carries no duration; numbers by interpolation (UX-SPEC 11); Open Decision 4 below
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/rules`
- [ ] Step 5.2: Add `apps/mobile/features/session/permission.ts`: `type CameraPermissionState = 'granted' | 'undetermined' | 'blocked'`; `interface CameraPermission { status(): Promise<CameraPermissionState>; request(): Promise<CameraPermissionState>; openSettings(): Promise<void> }`; a default `noCameraPermission` that returns `'undetermined'` then `'blocked'` on request (no camera code, no native import); a `CameraPermissionProvider` / `useCameraPermission()` context so tests inject a granting adapter. Header comment: the adapter is wp4-capture-lib's; until then the camera Start is unreachable on a device and the manual Start remains. `permission.test.ts` covers the default and the context
  - Why: research Open Decision 1 (a); `features/account/export-file.ts` pattern; no new dependency bound; UX-SPEC 5 row 8 (never a way to start without the camera)
  - Success: test passes; `grep -rn "expo-camera" apps/mobile --include=*.ts*` finds nothing outside node_modules
  - Validation: `npm test -w @cotraining/mobile -- features/session/permission`
- [ ] Step 5.3: Add `apps/mobile/features/session/view.ts`, pure: `type Phase = 'pre-start' | 'consent' | 'camera-needed' | 'starting' | 'live' | 'ending' | 'ended' | 'unavailable'`; `phaseFor(session, local)` (a `live` camera session opens at `live`; an ended one at `ended`; a session not startable today shows `unavailable` with "This session is for another day."); `canEnd(startedAt, now)` from `SESSION_MIN_MINUTES`; `startRefusalCopyKey(code)` mapping `consent_required`, `session_too_short`, `planned_minutes_out_of_range`, a wrong-day code and a network error to UX-SPEC 5 row 7 copy keys; `view.test.ts` covers each. Nothing in it takes or returns a moment, time-of-moment or count of moments
  - Why: research §Implementation impact (`view.ts`); UX-SPEC 5 rows 7, 9, 14; user requirement "the app never learns a moment in advance"
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/view`
- [ ] Step 5.4: Add `apps/mobile/features/session/queries.ts`: `useCameraStart(pactId)` calls `useStartSession(pactId)` with `{ planned_minutes, consent_version: SESSION_CONSENT_TEXT_VERSION, consent_locale }`; re-export `useEndSession` from `features/checkin/queries.ts` for the end path. A test asserts the body sent
  - Why: research §Implementation impact (`queries.ts`); user requirement "against the Start API" and "end path into the landed end and submit"
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/queries`

### [ ] Phase 6: Mobile, the screens, the route and copy

<!-- parallelizable: false -->

- [ ] Step 6.1: Add the `session` key group to `apps/mobile/lib/i18n/en.ts` and `da.ts` (additive, at the end of the catalogue object): pre-start (title, slot line, planned-length label "About {minutes} min", the "Start with camera" key), consent (the six UX-SPEC 6 rows with `{partner}`, `{retentionDays}` from `MEDIA_RETENTION_DAYS`, row 6 verbatim with its C1 note, "I understand and agree.", "Start session", "How snaps work", the decline line and "Pause the pact"), camera-needed (plain explanation, "Allow camera", "Open Settings"), live ("{minutes} min", "of about {planned} min", "Snaps will appear here", "Ends unlock at {min} min.", "End session"), cue (3, 2, 1 labels), end ("Sending your session", "Couldn't send. Retry. The session stays ended.", "Sent", "{minutes} min"), refusals (row 7: "Couldn't start the session. Retry.", "You already have a session running.", "This session is for another day."). Each group carries the comment `// COPY FOR DAVID AND COUNSEL TO READ (C1, C4): new wording, W15a; bump SESSION_CONSENT_TEXT_VERSION with any change`
  - Why: user requirement "copy from the catalogue pattern; new copy marked for David's and counsel's read"; research Open Decision 5; UX-SPEC 5-6
  - Success: `lib/i18n/catalogues.test.ts` passes (both catalogues have the same key set); no number is a literal in copy
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n`
- [ ] Step 6.2: Add `apps/mobile/features/session/ConsentSheet.tsx`: an inline panel (no `Modal`) with the six rows as text in reading order, one `Checkbox` (reset to unchecked on every mount), an `ActionButton` "Start session" disabled until checked and showing its spinner while the Start is pending, a `TextLink` "How snaps work" (a link target to a named follow-up; announces "not yet available" or links to the pact profile, see Open Decisions), the decline line with a "Pause the pact" `TextLink` to `/pact`. Test `ConsentSheet.test.tsx` with `checkEachTest()`: key disabled until checked, checkbox unchecked on remount, labels/roles/44 pt
  - Why: UX-SPEC 6; AC-4.5; AC-9.5; research Alternative E (inline)
  - Success: test passes; `components/modal-guard.test.ts` still passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/ConsentSheet components/modal-guard`
- [ ] Step 6.3: Add `apps/mobile/features/session/CameraNeeded.tsx` (screen 8): explanation, "Allow camera" calls `permission.request()`, on `blocked` an "Open Settings" key calls `permission.openSettings()`; on `granted` returns to the consent phase; never a key that starts without the camera. Test with the default port (no start key reachable) and an injected granting port (returns to consent)
  - Why: UX-SPEC 5 row 8; AC-9.5 ("a session cannot start without it"); research Open Decision 1 (a)
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/CameraNeeded`
- [ ] Step 6.4: Add `apps/mobile/features/session/LiveSession.tsx` (screen 9): on mount `useLiveStore.getState().startLive()` then `setIndicator('off')` (Open Decision 2 (a): no camera armed in this slice), elapsed minutes from `started_at` (the big number) and "of about {planned}" from the local planned length, the strip as three dashed placeholder slots with "Snaps will appear here" (never a count left or a time), "End session" `ActionButton` disabled with "Ends unlock at {min} min." until `canEnd`, the "Camera isn't available. You can still answer Snap now alerts." line; on unmount after end `endLive()`. Elapsed time ticks by a React Query refetch or a `useEffect` interval with cleanup (no `Animated`). Test: the pill store reads `live`/`off`, End disabled under the minimum and enabled after, no moment text
  - Why: UX-SPEC 4, 5 row 9, 7; user requirement "the started state with the camera-live indicator, the in-session screen"; `apps/mobile/AGENTS.md:98` (pill only in the root layout; the screen only sets the store)
  - Success: test passes; `components/motion-guard.test.ts` passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/LiveSession components/motion-guard`
- [ ] Step 6.5: Add `apps/mobile/features/session/MomentCue.tsx` (screen 10): props `{ step: 3 | 2 | 1 | null }`, renders the numeral with an accessible label and announces it politely; reduced motion and full motion both render numerals only (no flash, no fly; motion is the capture slice's), not mounted by any feed in this slice; header comment names wp4-capture-lib / wp4-mobile-snapnow as the trigger owners. Test: renders each step, null renders nothing visible
  - Why: UX-SPEC 4 "Moment (screen 10)"; research Open Decision 7; user requirement "Snap capture itself is the next slice: link to it as a named follow-up"
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/MomentCue`
- [ ] Step 6.6: Add `apps/mobile/features/session/EndSend.tsx` (screen 14): calls `useEndSession` (the landed End), shows "Sending your session" while pending, "Couldn't send. Retry. The session stays ended." with a Retry key on error, then "Sent" with the minutes and a link to Today (where the landed submit and verify already live); calls `endLive()` once the End succeeds; shows no snap or missed counts (Open Decision 7). Test: pending, error + retry, success calls `endLive`
  - Why: UX-SPEC 5 row 14; user requirement "the end path into the landed end and submit"
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/EndSend`
- [ ] Step 6.7: Add `apps/mobile/features/session/SessionScreen.tsx` (screen 7 pre-start + phase switch): reads the session by `useLocalSearchParams().session` (existing `getSession` query from `features/checkin/queries.ts`), a `ScreenHeader`, the slot line, the planned-length choice (`PLANNED_MINUTES_OPTIONS`, radio role, 44 pt), "Start with camera" moves to `consent`; before the Start, `permission.status()` not `granted` moves to `camera-needed`; the Start key calls `useCameraStart`; on success moves to `live`; on refusal shows the copy from `startRefusalCopyKey` and announces it; End moves to `ending` (`EndSend`). Uses `Screen`, `ActionButton`, `Checkbox`, `TextLink` and tokens only. Test `SessionScreen.test.tsx` with `checkEachTest()`: the flow with an injected granting port sends `{planned_minutes, consent_version: 's1-1', consent_locale}`; with the default port the Start is never called; a `consent_required` 409 shows the retry copy; the screen never renders a moment
  - Why: UX-SPEC 3 screens 7-9, 14; research §Selected Approach (one route, phases); a11y pass 1 and 2 (`apps/mobile/AGENTS.md:113`)
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- features/session/SessionScreen`
- [ ] Step 6.8: Add `apps/mobile/app/session/[session].tsx` re-exporting `SessionScreen` as default; add one line `<Stack.Screen name="session/[session]" />` in the `signedIn && hasPact` group of `apps/mobile/app/_layout.tsx` (`:48-57`, after `recap/[week]`), and extend the guard comment at `:23` by one clause
  - Why: research §Implementation impact; `apps/mobile/AGENTS.md:11, :94`; parallel note (one additive line)
  - Success: typecheck passes
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 6.9: In `apps/mobile/features/pact/routes.test.tsx`, add `'session/[session]': SessionRoute` to the route map (`:127-138`) and a case that `/session/<id>` is unreachable without a pact (the guard); in `apps/mobile/components/CameraLivePill.routes.test.tsx`, add the route to the routes rendered with a live session so the pill shows on it
  - Why: AC-8.5 route guard; AC-4.11 (pill on every route); research §Implementation impact
  - Success: both tests pass
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes components/CameraLivePill`
- [ ] Step 6.10: In `apps/mobile/features/checkin/CheckInPanel.tsx`, where the owner's manual Start shows (`:84-105`) and the session is not a re-proof, add a `TextLink` "Start with camera" to `/session/<id>` below the manual Start; the manual Start key, its label and its behaviour are untouched. Extend `CheckInPanel.test.tsx` with the link's presence and target, and leave the existing manual cases as they are
  - Why: research §Implementation impact (`CheckInPanel`); cotraining-D8 and W12a decision 2 (manual stays); parallel note (Today shared: additive only)
  - Success: existing panel tests unchanged and green; the new case passes
  - Validation: `npm test -w @cotraining/mobile -- features/checkin/CheckInPanel`

### [ ] Phase 7: Docs

<!-- parallelizable: false -->

- [ ] Step 7.1: Add `## W15a decisions (slice wp4-mobile-start-live, 2026-12-31)` to `docs/DECISIONS.md` before `## David's decisions` (`:1136`), numbered: (1) consent as payload fields, no migration (Alternatives A, C rejected); (2) camera Start without version is 409 `consent_required` before the draw, manual Start unchanged; (3) server checks format only, no allow-list (Open Decision 3); (4) `PactSign` requires the pair, the service keyword defaults to none for internal callers; (5) locale stored as given, `da`|`en`; (6) `SESSION_CONSENT_TEXT_VERSION = 's1-1'` and the drift test; (7) one route `/session/[session]` with inline phases, no sheet (W7 decision 2, W8 decision 1); (8) `CameraPermission` port with no adapter, camera Start unreachable on a device until wp4-capture-lib; (9) pill set to `off` in the live phase until the capture slice arms the camera; (10) screen 10 presentational, screen 14 without counts; (11) the copy is marked for David and counsel (C1, C4), AC-X12 applies to merging; (12) named follow-ups: wp4-capture-lib, wp4-mobile-snapnow (adapter, `setIndicator('live')`, cue trigger, strip prints), the second-live-session refusal, the "How snaps work" page, session mode in later product events. Also mark W12a item 11's "camera consent acknowledgement at Start" and W5 decision 5 as done by W15a
  - Why: user requirement "Add the slice's DECISIONS section"
  - Success: the section exists with those items
  - Validation: (manual verification) read the diff
- [ ] Step 7.2: Update `apps/mobile/AGENTS.md`: a row for `features/session/` (phases, the port, no `Modal`, no moment), a row for `app/session/[session].tsx` in the `hasPact` group, a note at the camera-permission line (`:54`) that the permission is a port and no adapter exists yet, and at the live-store row that `LiveSession` is the first feature that starts it and sets `off`
  - Why: user requirement "update both AGENTS.md files"
  - Success: rows present
  - Validation: (manual verification) read the diff

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Negative controls, each reverted with `git -C C:/dev/af-wt/wp4-mobile-start-live checkout -- <file>` after it is seen to fail: (a) change `Start(consent=(consent_version is not None) if camera else True ...)` to `Start(consent=True ...)` and see the Step 2.5 (b) and 2.7 409 tests fail; (b) edit one word of `session.consent` row 1 in `en.ts` without bumping the version and see the Step 4.1 drift test fail; (c) remove the `session/[session]` line from `_layout.tsx` guard group into the `signedIn` group and see the Step 6.9 guard case fail. Record each in the changes log
  - Why: the platform memory "verify the verification step"; Falsifiable Verification below
  - Success: each control fails as stated, and passes again after the restore
  - Validation: the per-step test commands
- [ ] Step 8.2: Run project-wide validation with the slice staged: `git -C C:/dev/af-wt/wp4-mobile-start-live add -A` then `node scripts/check.mjs` from the worktree root. If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load, wait and rerun, up to 12 times, logging each retry with its failure line
  - Commands: `node scripts/check.mjs`
- [ ] Step 8.3: Fix minor issues inline (ruff format, eslint zero-warning, obvious type errors), then rerun Step 8.2
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole slice verifies — Command: `node scripts/check.mjs` (worktree root, slice staged) exits 0 — Traces to: STAGE-INPUT verification
- A camera Start without a consent version is 409 `consent_required` and writes nothing — Command: `uv run --directory services/api pytest tests/app/test_checkin_commands.py tests/http/test_start_draw_routes.py` — Traces to: user requirement (1)
- The camera Start's `session_started` stores `consent_version`, `consent_locale` with `started_at` — Command: `uv run --directory services/api pytest tests/db/test_checkin_events.py` — Traces to: user requirement (1)
- The sign event stores `consent_version`, `consent_locale`; a sign body without them is 422 — Command: `uv run --directory services/api pytest tests/db/test_pact_events.py tests/http/test_pact_routes.py` — Traces to: user requirement (1), T8
- The manual Start is unchanged — Command: `uv run --directory services/api pytest tests/http/test_checkin_routes.py` and `npm test -w @cotraining/mobile -- features/checkin` — Traces to: user requirement "the manual Start stays as it is"
- Contracts are regenerated, not hand-edited — Command: `npm run check -w @cotraining/contracts` — Traces to: `AGENTS.md:51`
- The session flow sends the version, never starts without the camera permission, and renders no moment — Command: `npm test -w @cotraining/mobile -- features/session` — Traces to: user requirement (2)
- No `Modal`, no motion builder, pill on the new route, guard holds — Command: `npm test -w @cotraining/mobile -- components features/pact/routes` — Traces to: `apps/mobile/AGENTS.md:98-99, :113`
- No new dependency — Command: `git -C C:/dev/af-wt/wp4-mobile-start-live diff --stat main -- package-lock.json apps/mobile/package.json services/api/pyproject.toml services/api/uv.lock` prints nothing — Traces to: STAGE-INPUT bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The consent rows, the camera-needed text and the end copy, English and Danish, are acceptable wording — How to verify: David (and counsel for rows 6 and the receive-consent text, C1, C4) read the `session` group in `apps/mobile/lib/i18n/en.ts` and `da.ts` — Traces to: user requirement "new copy marked for David's and counsel's read"
- The screens match UX-SPEC 4-7 in hierarchy and reading order — How to verify: render on a simulator with the dev sign-in and synthetic pact, and walk pre-start, consent, camera-needed (default port), using a test build with a granting port for live and end — Traces to: user requirement (2)
- No edit outside the worktree's allowed scope (`infra/`, `scripts/spikes/` untouched) — How to verify: `git -C C:/dev/af-wt/wp4-mobile-start-live status --short` reviewed — Traces to: STAGE-INPUT bounds

## Testing

Characterisation first (Phase 1): the existing Start, sign and panel suites at e3202f6 are recorded, and a bodyless-Start test pins the manual path. Then fake-world app tests (`tests/app`), DB twins against the localhost compose Postgres only (`tests/db`), and HTTP route tests (`tests/http`) for the API; jest-expo + React Native Testing Library for the mobile client, logic and screens, each `describe` calling `checkEachTest()`. The guard suites that already exist (`modal-guard`, `motion-guard`, `catalogues`, `routes`, `CameraLivePill.routes`, the response-schema enumeration in `test_start_draw_routes.py`, `tools.scan`) carry the cross-cutting rules. Negative controls in Step 8.1 prove three of the new tests can fail. All data synthetic (fixture ids such as `synthetic-1`).

Why it was not caught: N/A - task kind is new, no defect escaped a test.

## Falsifiable Verification

- A camera Start without a consent version is refused before any write. Fails when: `test_start_draw_routes.py` gets 200, or the fake world after the refused call holds a `snap_moments` row, a `session_started` event or a push
- The camera Start's event stores the version, locale and time. Fails when: the `domain_events.payload` of the `session_started` row in `tests/db/test_checkin_events.py` lacks `consent_version`, `consent_locale` or `started_at`
- The manual Start is unchanged. Fails when: a bodyless `POST /v1/sessions/{id}/start` returns other than 200 `manual`, or its event carries a `consent_version` key, or a pre-existing `CheckInPanel.test.tsx` case changes or fails
- The pact signature records the receive-consent version. Fails when: the sign event payload in `tests/db/test_pact_events.py` lacks `consent_version`, or `POST /v1/pacts/{id}/sign` with only `weekly_target` returns 200 instead of 422
- The app never learns a moment. Fails when: the response-schema enumeration in `test_start_draw_routes.py` lists a moment, count or planned-length field, or `SessionScreen.test.tsx` finds moment text rendered from a server field
- A consent text change without a version bump is caught. Fails when: the Step 8.1 (b) control leaves `features/pact/rules.test.ts` green
- The camera Start cannot happen without the camera permission. Fails when: `SessionScreen.test.tsx` with the default port records a call to `startSession`
- The pill never claims an armed camera. Fails when: `LiveSession.test.tsx` reads the store indicator as `live` after mount
- The new route is guarded and shows the pill. Fails when: `routes.test.tsx` reaches `/session/<id>` without a pact, or `CameraLivePill.routes.test.tsx` finds no pill on it with a live session
- The whole slice verifies. Fails when: `node scripts/check.mjs` exits non-zero after the allowed retries

## Bug Class and Guard

N/A - task kind is new; no defect class is fixed. The drift test (Step 4.1) is a guard for the new consent-version invariant, not a bug-class guard.

## Risks

- Parallel slices touch `docs/DECISIONS.md`, `services/api/AGENTS.md`, `openapi.json`, `schema.d.ts`, `app/_layout.tsx`, `lib/i18n/*`, `CheckInPanel`/Today (research §Potential Next Research) — Mitigation: additive edits only, the new section and keys appended at the ends; at integration keep both sides and regenerate the contracts, never hand-merge them
- `PactSign` becoming required breaks any other client of the sign route — Mitigation: the app is the only client and is updated here; no real users (cotraining-D12)
- The camera flow is reachable only in tests until the capture slice supplies the permission adapter — Mitigation: recorded in DECISIONS and AGENTS.md as the named follow-up; the manual Start remains the device path
- Elapsed-time ticking makes jest tests flaky under load — Mitigation: inject the clock (fake timers) in `LiveSession.test.tsx`; the allowed reruns in Step 8.2 cover the known load timeouts only
- `tests/db` XX000 on `ct_owner` or deadlocks under the parallel wave — Mitigation: the STAGE-INPUT rerun rule, each retry logged
- AC-X12 ("a change to when or how the camera is used stops for David") may be read to cover the consent sheet — Mitigation: no camera code is written; the stop is surfaced for merging (Open Decisions)
- A version token's 32-char bound written as a numeric literal would trip `tools.scan` LIT001 — Mitigation: the bound lives inside the regex string (Step 2.1)

## Open Decisions (resolve before implementing)

Nobody can be asked in this unattended run; each recommendation below is the assumption the plan acts on, and af-gate surfaces them to David.

- Camera permission without `expo-camera` (research OD 1) — Recommended: (a) a `CameraPermission` port with no adapter; the camera Start is unreachable on a device until wp4-capture-lib. Impact if deferred: the slice cannot meet AC-9.5 inside the no-dependency bound
- When the pill may say "Camera live" (research OD 2) — Recommended: (a) the live phase starts the store and sets `off` until a capture slice arms the camera. Impact if deferred: the pill would claim a camera that is not on
- Server version check and `PactSign` strictness (research OD 3) — Recommended: format-only token, no allow-list; `PactSign` requires the pair (422 without) while the service keyword defaults to none for internal callers. Impact if deferred: an allow-list later is additive (a setting and a check); optional `PactSign` would keep the T8 gap silently
- Locale with the version (research OD 4) — Recommended: the app sends its current language, `da`|`en`, stored as given, and a Start body with only one of the pair is 422. Impact if deferred: T8's "version and locale" is half met
- New copy is marked, not final (research OD 5) — Recommended: write en and da, mark every new group `COPY FOR DAVID AND COUNSEL TO READ (C1, C4)`, row 6 verbatim from UX-SPEC 6; version `s1-1`. Impact if deferred: none for the build; the copy changes with a bump after counsel
- Planned-length options on the pre-start screen — Recommended: `[30, 45, 60, 90]` minutes, default 45, as a `features/session/rules.ts` proposal within `session_min_minutes`..`session_max_hours`; David may change them. Impact if deferred: none for correctness; they are copy-level numbers
- "How snaps work" link target — Recommended: a `TextLink` to `/pact` (the pact profile) with the first-use page as a named follow-up, rather than a dead link. Impact if deferred: the link is a placeholder
- AC-X12 (research OD 6) — Recommended: build (cotraining-D12 allows it); David decides at merge whether the consent sheet is a change to how the camera is used. Impact if deferred: none for the build
- Screens 10 and 14 without capture (research OD 7) — Recommended: screen 10 presentational behind no feed; screen 14 shows minutes and "sent", no counts. Impact if deferred: David may prefer only a placeholder strip

## Out of Scope

- Camera, upload, queue, push or realtime code; the permission adapter; arming the camera; the cue trigger; prints in the strip — Reason: wp4-capture-lib and wp4-mobile-snapnow (named follow-ups)
- A second-live-session refusal on the server — Reason: W12a decision 11 named follow-up; the mobile copy is mapped but the server does not refuse yet
- The "How snaps work" first-use page — Reason: named follow-up; only a link here
- Migration 0016 and any schema change — Reason: wp4-media-pipeline owns 0016; this slice needs none
- The live channel, the push client, sign-in — Reason: wp4-live-channel, wp7-push-client, wp1-signin-live run in parallel
- A server allow-list of consent versions, a consent table, a separate consent route — Reason: research Alternatives D, A, C
- New analytics properties for the consent — Reason: `EventProperties` is pinned to `mode` and `reproof`
- `docs/legal` and the counsel brief's text — Reason: counsel's files; the wording is only marked here
- `infra/`, `scripts/spikes/`, any deploy, az, gh or eas call, any git remote — Reason: STAGE-INPUT bounds
