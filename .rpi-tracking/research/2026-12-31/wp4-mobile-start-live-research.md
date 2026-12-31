<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-mobile-start-live | agent: research:wp4-mobile-start-live -->
# Research: wp4-mobile-start-live (screens 7, 8, 9, 10, 14 on the Start API, and the consent version stored on the server)

**Commit:** e3202f684e8abfd6c8825da596608fcfb9c5d34c
**Branch:** run/wp4-mobile-start-live
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-mobile-start-live of C:/dev/cotraining)
**Date:** 2026-12-31

W15a, cotraining-D12 lifts D6's build lock; real users still wait for C1 to C4. The counsel brief found two consent gaps: no per-session consent sheet at Start, and the server stores no consent text version (only the app knows `w5-1`). This slice stores the version on the server (Start, pact sign) as event payload fields, and builds screens 7, 8, 9, 10 and 14 against the Start API. Snap capture is the next slice (wp4-capture-lib, wp4-mobile-snapnow). All `file:line` citations are at the commit above, paths relative to the worktree; UX-SPEC and SPEC paths are in the platform repo `delivery/cotraining/`.

## Scope and Success Criteria

- Scope in: (1) API: `POST /v1/sessions/{id}/start` takes the consent text version (and locale) with `planned_minutes`; `session_started` stores them; `POST /v1/pacts/{id}/sign` takes and the sign event stores the text version; no migration; a camera Start without a consent version is refused; the manual Start (no body) unchanged. (2) Mobile: the five screens, the consent copy (new, marked for David's and counsel's read), the camera-live state on Start, the end path into the landed End. (3) DECISIONS section, both AGENTS.md files, contracts regenerated.
- Scope out: any camera, upload, queue, push or realtime code (capture is wp4-capture-lib / wp4-mobile-snapnow); a second-live-session refusal (named follow-up in W12a decision 11); the "How snaps work" first-use page beyond a link target; migration 0016 (wp4-media-pipeline's); the live channel (wp4-live-channel); push client (wp7-push-client); sign-in (wp1-signin-live).
- Assumptions: no real users; synthetic data only; no new dependency, so no `expo-camera`; `node scripts/check.mjs` is the verification (CLAUDE.md:38, :59); the worktree has no `.rpi-tracking` of its own beyond this file.
- Success criteria for this research:
  - the planner can begin without re-investigating where the Start, the sign command, the event payloads, the live store, the check-in panel and the i18n catalogues live;
  - the selected approach rests on cited evidence, and each choice only David can make is under Open Decisions.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-mobile-start-live --term consent_version --term start-live --term "consent sheet" --repo C:/dev/af-wt/wp4-mobile-start-live` exited 1 with 29 hits, all dispositioned. Pickaxe `8dbd90d wp9-policy-drafts` and the head-file and worktree-file hits for "consent sheet" are the DRAFT privacy policy's and the wp9 plan and research text (docs for counsel): related, not the same change. The worktree hit `C:/dev/af-wt/w15-wp4-mobile-start-live-union` is this wave's own union worktree, checked clean at e3202f6 (`git log`, `git status`: no change). No commit, branch or STATUS hit for the terms `consent_version` or `start-live`. The sibling `wp4-live-channel` worktree holds staged live-channel API files and no start or consent change.
- Task kind: new - STAGE-INPUT `taskKind`; the work also extends the existing Start route and pact sign, so the premises are cited under Premise as a courtesy, and none is refuted.
- Premise: N/A - STAGE-INPUT `taskKind` is `new`. For the record, the claims were checked: the Start takes only `planned_minutes` (`services/api/cotraining/http/checkin.py:62-67`), the camera Start hard-codes `Start(consent=True, ...)` (`services/api/cotraining/app/checkin/commands.py:404-409`), `PactSign` carries only `weekly_target` (`services/api/cotraining/http/pacts.py:57-62`) and the sign event payload only `weekly_target` (`commands.py:362` of `app/pact/commands.py`), and `CONSENT_TEXT_VERSION = 'w5-1'` is kept in the app and not sent (`apps/mobile/features/pact/rules.ts:24-28`, DECISIONS W5 decision 5, `docs/DECISIONS.md:418`).

## Research Questions

1. Where does the Start take its body, decide consent and write `session_started`, and can a consent version ride in the event payload with no migration?
2. How does pact signing store its event, and what carries the receive-consent text version?
3. What does the mobile app have today for Start, the live indicator, End, i18n, and what rules constrain a new screen (Modal ban, motion guard, a11y, route test)?
4. What does the design draw for screens 7, 8, 9, 10, 14, and what in it can this slice build without camera code or a new dependency?
5. What must stay secret (the moment draw), and how does the app avoid learning it?

## Selected Approach

**Store the consent as event payload fields on the two existing commands; one session route `/session/[session]` with four in-screen phases (consent, camera, live, end); the camera step behind an injected permission port with no adapter; the manual Start path untouched.**

**Rationale:** The event store is append-only `domain_events` with a free JSON payload (`checkin_event(..., **payload)`, `app/checkin/commands.py:176-192`; the sign event is built the same way), so `consent_version` and `consent_locale` are new payload keys, no schema change (W12a decision 5 already says `session_started` is the Start's event). The planned-session machine already refuses `consent=False` with `consent_required` (`domain/planned_session.py:316-317`, `domain/state_machine.py:37`), so the "reject a camera Start without a consent version" rule is the existing machine fed `consent = version is not None`, decided before the draw, so nothing is written. On the app, the sheet and every phase are inline in one routed screen because a `Modal` or modal presentation is banned (it would cover the camera-live pill: `apps/mobile/AGENTS.md:99`, `components/modal-guard.test.ts`), exactly as W7 decision 2 and W8 decision 1 resolved UX-SPEC's "sheet" (`docs/DECISIONS.md:583, :631`).

**Pattern reference:** the draw's body and refusals: `http/checkin.py:62-67, :88-106` and `app/checkin/commands.py:383-454`; the payload style: `app/checkin/commands.py:438-446`; a port with no adapter: `apps/mobile/features/account/export-file.ts` (`ExportFileOpener`, no adapter mounted; `apps/mobile/AGENTS.md:18`); an inline panel instead of a sheet: `features/checkin/CheckInPanel.tsx`.

**Implementation impact (preview, not a plan):**

API (`services/api`):
- `cotraining/http/checkin.py`: `StartBody` gains optional `consent_version` (a bounded token such as `^[a-z0-9][a-z0-9.-]{0,31}$`, same shape as `w5-1`) and `consent_locale` (`da`|`en`, reuse `fields.py` locale type if present, `http/fields.py:19` has `DEFAULT_LOCALE`); `extra="forbid"` stays; `planned_minutes` stays required inside a body (a body with only a consent version is 422).
- `cotraining/app/checkin/commands.py`: `start(user_id, session_id, planned_minutes, consent)`; for the camera path `Start(consent=consent is not None, at=now)`, so no version is `409 consent_required` before `_draw`; the `session_started` payload gains `consent_version` and `consent_locale` for a camera Start only (a manual Start has no camera, so no consent to record: `commands.py:403`). A re-proof stays manual and records none.
- `cotraining/http/pacts.py:57-62` and `app/pact/commands.py:332-366`: `PactSign` gains `consent_version`; `sign(...)` passes it into `_event(..., weekly_target=..., consent_version=...)` (and the locale of the signer). The receive-consent has no separate command today (AC-2.3: the signing screen states it and the signature records the version), so the sign event is the record (THREAT-MODEL T8, `THREAT-MODEL.md:56`).
- No new analytics property: `EventProperties` is pinned to `mode` and `reproof` (`tests/analytics/test_recorder.py`, `test_posthog.py:28`), so the version stays out of the product event.
- Tests: fake-world tests in `tests/app/test_checkin_commands.py`, `test_snap_moment_draw.py`, `test_pact_commands.py`; DB twins `tests/db/test_checkin_events.py`, `test_pact_events.py`; HTTP tests `tests/http/test_start_draw_routes.py`, `test_pact_routes.py` (lines 72-73, 99-101, 116, 189-192 post `{"weekly_target": n}` and need the field); the response-schema enumeration test must still show no moment, no count (`test_start_draw_routes.py`).
- `packages/contracts/openapi.json` and `src/schema.d.ts` regenerated with `npm run generate -w @cotraining/contracts`, never by hand (`AGENTS.md:51`).
- `services/api/AGENTS.md`: the Check-in bullet (line 108) and the pact bullet gain the two payload fields and the 409.

Mobile (`apps/mobile`):
- `lib/api/checkin.ts`: `startSession(..., body?)` sends the body only for the camera Start; `CHECKIN_CODES` gains `consent_required` and `planned_minutes_out_of_range`, `session_too_short` (read by `checkinErrorKind`).
- `lib/api/pact.ts:94-101` and `features/pact/queries.ts:160`: send `CONSENT_TEXT_VERSION` with the signature (closes W5 decision 5), and `features/pact/rules.ts` gets a second constant `SESSION_CONSENT_TEXT_VERSION` (e.g. `s1-1`) with the same bump rule and a drift test against the catalogue.
- New `features/session/`: `SessionScreen` (phases), `ConsentSheet`, `CameraNeeded`, `LiveSession`, `MomentCue`, `EndSend`, `view.ts` (pure phase logic), `queries.ts` (start with body, End reuses `features/checkin/queries.ts` `useEndSession`), `permission.ts` (the `CameraPermission` port, no adapter), their tests.
- `app/session/[session].tsx` re-exports the screen; `app/_layout.tsx` adds it to the `signedIn && hasPact` group (one additive line; `features/pact/routes.test.tsx` enumerates).
- `features/checkin/CheckInPanel.tsx`: the camera path is an entry key "Start with camera" linking to `/session/[session]`; the existing manual Start stays as it is (cotraining-D8, W12a decision 2). Minimal and additive, as Today is shared with parallel slices.
- `lib/live/live-store.ts` stays unchanged in shape; `startLive` / `endLive` are called by the live phase (see Open Decision 2 on when the pill may read "Camera live").
- i18n: a `session.*` group in `lib/i18n/en.ts` and `da.ts` (the catalogue key-set test, `lib/i18n/catalogues.test.ts`, forces both).
- `apps/mobile/AGENTS.md` (rows for `features/session/`, `app/session/[session].tsx`, the guard note) and `docs/DECISIONS.md` (a W15a section); `docs/legal` untouched (the wording is marked, counsel's file is separate).

## Evidence

### Codebase

- `services/api/cotraining/http/checkin.py:62-67` - `StartBody` has one field, `planned_minutes: int`, `extra="forbid"`.
- `services/api/cotraining/http/checkin.py:95-106` - `start_session` takes `body: StartBody | None`, passes `planned_minutes` or `None` to `container.checkin.start`; refusals become 409 with `detail` the code (`_answer`, `:78-85`).
- `services/api/cotraining/app/checkin/commands.py:383-454` - `CheckInService.start`: the member session under the week lock (`:399`), `decide_now(... Start(consent=True, at=now) ...)` (`:404-409`), the refusal raised before any write (`:410`), then, when `planned_minutes` is given and it is not a re-proof, `_draw` and `insert_moments` (`:417-425`), the `push` of `session_started` (`:427-437`), and the one event with `reproof` and `started_at` (`:438-446`).
- `services/api/cotraining/domain/planned_session.py:119-121, :316-329` - `Start.consent: bool`; false is `consent_required` ("the session needs consent", and for a re-proof "the re-proof needs consent"). Machine already holds the rule; no domain change is needed except what feeds it.
- `services/api/cotraining/app/checkin/commands.py:176-192` - `checkin_event(kind, pact_id, actor, session, **payload)` writes ids, mode and the given payload keys; its docstring forbids label, tags, dispute text. A version token and a locale are neither personal text nor a moment.
- `services/api/cotraining/app/checkin/commands.py:35-43` and `docs/DECISIONS.md:1074-1090` (W12a items 1, 2, 5, 8) - the draw is in the Start's one transaction, no event, response or log carries a moment's time or count; `ct_api` can only INSERT `snap_moments`, no read (`fire_at` unreadable by the API).
- `services/api/cotraining/http/planning.py:104-129` - `SessionResponse` has `check_in_mode`, `snap_count`, `started_at`; no moment field, no `planned_minutes` (the app learns nothing about the draw).
- `services/api/cotraining/http/pacts.py:57-62, :200-211` - `PactSign` holds `weekly_target`; `signPact` calls `container.pacts.sign(user_id, pact_id, body.weekly_target)`.
- `services/api/cotraining/app/pact/commands.py:332-366` - `sign` writes the member columns and `_event(domain_event.kind.value, pact_id, user_id, weekly_target=weekly_target)` at `:362`; no consent anywhere in the sign command (`grep -n -i consent` finds only `ConsentPause`, the pause consent, at `:58, :396-404`).
- `apps/mobile/features/pact/rules.ts:24-28` - `CONSENT_TEXT_VERSION = 'w5-1'`, "kept here and not sent"; `docs/DECISIONS.md:418` (W5 item 5) records that AC-2.3's version record is unmet on the server.
- `apps/mobile/features/pact/queries.ts:160` - `signPact(apiBaseUrl(), bearer, pactId, { weekly_target })`.
- `apps/mobile/lib/api/checkin.ts:35-37` - `startSession` posts with `undefined` body; `:60-72` the code list and `checkinErrorKind`.
- `apps/mobile/features/checkin/CheckInPanel.tsx:84-105` - the manual Start and End inline; "no photo" label; End asks nothing more. `features/plan/CheckInEntry.tsx`, `features/today/TodayScreen.tsx`, `features/rescue/RescueScreen.tsx` mount it.
- `apps/mobile/lib/live/live-store.ts:1-35` - `status` idle|live, `indicator` live|ready|capturing|off; "holds no camera, app-state, timer or network code" (its test reads the source). Only `components/` and `TopChrome` use it today; no feature starts it.
- `apps/mobile/components/LiveAwareModal.tsx:1-23` and `AGENTS.md:99` - `Modal` only there; `components/modal-guard.test.ts` scans every source file.
- `apps/mobile/AGENTS.md:98, :113` - the pill and announcer are mounted only in `app/_layout.tsx`; a screen announces its own changes with `useAnnounce`; every control has a label, a role and a 44 pt target (`MIN_TARGET`, `components/metrics.ts`); `checkEachTest()` in every `describe`; `components/motion-guard.test.ts` bans `Animated` builders and `LayoutAnimation` outside `components/streak-motion.tsx`; no `numberOfLines`, `allowFontScaling={false}`.
- `apps/mobile/AGENTS.md:54` - no camera permission in `app.config.ts`; `apps/mobile/app.config.ts:24` says the same; `apps/mobile/package.json:12-37` has no `expo-camera` and `modules/` does not exist yet.
- `apps/mobile/features/auth/ui.tsx:18, :52, :92, :102` - `ActionButton`, `Checkbox`, `TextLink`, `Screen`: the shared controls to reuse (design-system components before custom ones).
- `apps/mobile/lib/tokens/source.ts:64-66, :131-133, :188-190` - `live`, `live-soft`, `on-live` tokens in both themes (the one second colour, camera-live only).
- `delivery/cotraining/design/UX-SPEC.md:84-114` (screens 7-10, 14 and their routes `/session/start` sheet, `/session/camera`, `/session/live`, overlay on 9, `/session/end`), `:116-131` (screen 9 hierarchy and the Preview-on label), `:133-157` (states; row 7: "Start key spinner while the server draws", 409 "You already have a session running", "This session is for another day"; row 8: never a way to start without the camera; row 9: "Snaps will appear here", never "first snap can come after the first minutes"; row 14: "Sending your session", "Couldn't send. Retry. The session stays ended"), `:158-173` (the six consent rows and the single checkbox reset every Start; the Start key is the acknowledgement stored with the consent version; "Pause the pact" for a decliner), `:175-185` (the indicator numbers).
- `delivery/cotraining/SPEC.md:159, :224` - AC-4.5 (the Start carries the consent acknowledgement; refused without), AC-9.5 (the sheet text; the server stores it in `session_started`; camera permission requested before the first Start, and a session cannot start without it).
- `delivery/cotraining/THREAT-MODEL.md:56, :102` - T8: `session_started` stores consent text version and locale; the partner's receive-consent is recorded as an event at signing; whether it suffices in law is counsel's (C4).
- `docs/DECISIONS.md:262, :266` (W3: the pill states, the "Snap now" wording of the capturing state), `:583` and `:631` (no sheet, inline), `:1074-1090` (W12a Start draw, item 11 lists "the camera consent acknowledgement at Start (AC-4.5, AC-9.5)" as a named follow-up behind the gate: this slice).

### External

- None. No external documentation is claimed; no new dependency is proposed.

### Conventions Observed

- Event payload keys as keyword arguments of one `_event`/`checkin_event` call, ids and tokens only, never free text - `app/checkin/commands.py:438-446`, `app/pact/commands.py:362`.
- Refusals are 409 with a stable code from the domain, raised before any write - `commands.py:410`, W12a decision 7 (`docs/DECISIONS.md:1074+`).
- Numbers and versions in copy come by interpolation from a `rules.ts` mirror with a drift test - `features/pact/rules.ts`, `features/checkin/rules.ts`, `features/rescue/rules.ts`.
- A routed screen is `app/<route>.tsx` re-exporting a screen in `features/`; guarded routes sit in the `signedIn && hasPact` group - `apps/mobile/AGENTS.md:11, :94`.
- A port with no adapter mounted for a capability that is not wired yet - `features/account/export-file.ts`.
- Screen tests call `checkEachTest()`; iOS announcements have spy tests - `apps/mobile/AGENTS.md:113`.
- Contracts generated, never edited - `AGENTS.md:51`.

## Alternatives Evaluated

### Alternative A: a new `consent` table or columns (migration)

- Summary: store the acknowledgement in a table with version, locale and time.
- Pros: queryable; a proper audit shape.
- Cons: a migration (revision 0017 beside wp4-media-pipeline's 0016); grants for `ct_api`/`ct_erasure`; the task says no migration.
- Rejected because: `domain_events` is append-only and the spec names the event as the record ("the server stores it as part of the `session_started` event", SPEC AC-9.5, `SPEC.md:224`; T8, `THREAT-MODEL.md:56`).

### Alternative B: consent as a boolean `consent: true` in the body

- Summary: the Start's body carries only an acknowledgement.
- Pros: one field; fits `Start(consent: bool)`.
- Cons: records no text version, which is the gap the counsel brief names.
- Rejected because: T8 needs the version agreed to, not only that something was.

### Alternative C: a separate route `POST /v1/sessions/{id}/consent` before Start

- Summary: record the acknowledgement first, Start then checks it.
- Pros: separates the two acts.
- Cons: two commands and two events for one act; a Start with no preceding consent needs a second lookup; the spec says the Start key is the acknowledgement (UX-SPEC 6, `UX-SPEC.md:170`).
- Rejected because: AC-4.5 and AC-9.5 put the acknowledgement in the Start request.

### Alternative D: server-side allow-list of known consent versions

- Summary: settings hold the accepted versions; unknown is refused.
- Pros: a forged or stale version is refused; a text bump forces an app update.
- Cons: the text lives in the app's catalogue, so a second list must change in lockstep (two places drift); counsel may bump the text often; it adds a numeric/config rule in `settings`.
- Rejected for this slice because: the format check keeps the server a recorder, not a judge of the text; listed under Open Decision 3 for David.

### Alternative E: sheet as a `Modal` or expo-router modal presentation

- Summary: draw the consent sheet as UX-SPEC 7 says.
- Pros: matches the drawing.
- Cons: covers the camera-live pill; `modal-guard.test.ts` fails the chain.
- Rejected because: `apps/mobile/AGENTS.md:99` and W7 decision 2 (`docs/DECISIONS.md:583`). `LiveAwareModal` is permitted but the pill is only present while a session is live, and at consent no session is live.

### Alternative F: four routes (`/session/start`, `/camera`, `/live`, `/end`) as UX-SPEC 3 names

- Summary: one route per screen.
- Pros: matches the inventory names.
- Cons: the camera-live route test and the `hasPact` guard enumerate every route (four additions); the session id must reach each; state between routes (consent given, permission) must live in a store.
- Rejected because: one dynamic route `/session/[session]` with phases keeps state local and follows W8 decision 1 (`docs/DECISIONS.md:631`); deep links to the inventory's paths do not exist yet.

## Open Decisions for the User

1. **Camera permission (screen 8) without `expo-camera`.** SPEC AC-9.5 says no permission, no session. This slice may add no dependency and `app.config.ts` declares no camera permission (D6, `AGENTS.md:54`). Options: (a) a `CameraPermission` port with no adapter; the app reads "not granted" until wp4-capture-lib supplies the adapter, so the camera Start is unreachable on a device in this slice and the manual Start remains; a test adapter proves the flow; (b) allow the permission through a minimal Expo module or `expo-camera` (new dependency and a config plugin: outside the bounds); (c) treat permission as granted. **Recommendation: (a).** It meets "no way to start without the camera" and the bounds; the cost is that the camera flow is exercised only by tests until the capture slice.
2. **When the pill may say "Camera live".** UX-SPEC 5 row 9 says the pill is "Camera live" only once the camera is truly armed; this slice arms nothing. Options: (a) the live phase calls `startLive()` and sets the indicator to `off` ("Camera off") until a capture slice arms the camera; (b) `live` at once (would claim a camera that is not on). **Recommendation: (a)**, so the indicator never overstates; the manual session keeps no pill, as today.
3. **Consent version check on the server.** Format-only token (recommended) or an allow-list in settings (Alternative D). Also whether `PactSign.consent_version` is required (recommended: required, 422 without; no real users, the app is updated here, T8 needs the record) or optional (an old client keeps signing without a record, which keeps the gap silently).
4. **Locale stored with the version.** T8 says version and locale (`THREAT-MODEL.md:56`). Recommended: the app sends `consent_locale` from its current language, stored as given, `da`|`en` only.
5. **New copy is marked, not final.** The six consent rows (UX-SPEC 6, `UX-SPEC.md:160-165`), the "Camera needed" text, the pause-the-pact line and the end copy are written as English and Danish catalogue entries, each key group commented `COPY FOR DAVID AND COUNSEL TO READ (C1, C4)`; row 6 (bystanders) is counsel's wording, so it carries the UX-SPEC text verbatim and the marker. The counsel brief may change the words; the version token (`s1-1`) bumps then.
6. **AC-X12 touch.** "A change to when or how the camera is used" stops for David. This slice writes no camera code, so it only records how a Start is acknowledged; if David reads the consent sheet and the camera Start key as that change, the stop applies to merging, not to building (cotraining-D12 allows the build).
7. **Screen 10 and 14 content without capture.** Screen 10 (moment cue) is a presentational overlay driven by props: no trigger exists until the live channel and capture slices, so it is mounted behind no feed. Screen 14 shows minutes and "sent", not snap counts or missed counts (the API returns `snap_count` 0 for manual and the server never exposes the draw). Recommended as stated; David may want the strip placeholder only.

## Potential Next Research

- wp4-capture-lib / wp4-mobile-snapnow - Reason: they supply the `CameraPermission` adapter, arm the camera and feed screen 10; their plan must pick up `startLive`/`setIndicator('live')`. Reference: this artefact, Open Decisions 1 and 2.
- Second live session for one user (`live_session` refusal) - Reason: UX-SPEC row 7 says "You already have a session running"; the server does not refuse yet (W12a item 11, `docs/DECISIONS.md:1074+`); the mobile `live_session` code exists in `lib/api/checkin.ts:60-72`.
- The "How snaps work" first-use page - Reason: UX-SPEC 6 names it and the purpose string; here only a link target; Reference: `UX-SPEC.md:170`.
- Session mode in later product events (W12a item 12 VERIFY) - Reason: drawn sessions' later events still record `manual`.
- Interaction with parallel slices: `app/_layout.tsx`, `lib/i18n/*`, `lib/testing/fixtures.ts`, `CheckInPanel`/Today are shared; keep edits additive and one-line where possible; `wp4-live-channel` stages `docs/DECISIONS.md`, `services/api/AGENTS.md`, `openapi.json` and `composition.py`, so those files conflict at integration (resolve keeping both sides, regenerate contracts, do not hand-merge).
