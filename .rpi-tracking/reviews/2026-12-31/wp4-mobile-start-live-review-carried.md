<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-mobile-start-live | agent: review:wp4-mobile-start-live -->
# Review: wp4-mobile-start-live (consent version on the server; screens 7, 8, 9, 10 and 14 on the Start API)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-mobile-start-live-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-mobile-start-live-research.md`
**Reviewed at commit:** e3202f684e8abfd6c8825da596608fcfb9c5d34c (slice staged, uncommitted, worktree C:/dev/af-wt/wp4-mobile-start-live of C:/dev/cotraining), round 2
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

Round 2 verified the rework. All three round-1 majors are fixed. The slice's changes log no longer trips the secret scan: a re-run gives 1 finding over 1468 files, the base-commit wp7 plan line alone. The slice's own part of the check.mjs red is gone. With no camera adapter, the panel offers no camera key, and the route says plainly that camera sessions are not in this version: there is no camera step with untrue copy. All eight round-1 minors are fixed too, and I checked each against the code. Four new minors are confirmed (F-m9 to F-m12). Each is small and none blocks the merge, so they are carried as follow-ups. One item stays David's: `node scripts/check.mjs` cannot exit 0 until the base-commit scan line is cleared on main. This slice did not cause it (plan Step 8.2, `[?]` with a documented blocker; see Outstanding).

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- None open. Round 1's F-M1 (RT1), F-M2 (RT2) and F-M3 (RT3, RT4) are fixed and verified in round 2 (see Re-review 2).

### Minor

- **F-m9 (RT28):** the session consent fingerprint hashes the catalogue templates only. Row 4 is filled with `MEDIA_RETENTION_DAYS` at render (ConsentSheet.tsx:56), so a retention change alters the text the person agrees to while the version stays `s1-1` and the drift test stays green — `apps/mobile/features/pact/rules.test.ts:98` — Confidence: 90/100
  - Why: check #2/#3 (zero-context member, verified). `fingerprint([da.session.consent, en.session.consent])` holds `{{days}}`, not the number. `MEDIA_RETENTION_DAYS` is pinned to the settings.py default by the same file's drift test, so a settings change flows into the shown consent text without a version bump.
  - Recommended action: add `MEDIA_RETENTION_DAYS` (and any other interpolated value) to the fingerprint input, and re-record the `s1-1` hash. That is one test file.
- **F-m10 (RT29):** `startRefusalCopyKey` sends every code it does not name to "Couldn't start the session. Retry.", including refusals that a retry cannot clear (`week_not_locked`, `pact_not_active`). The route can be reached by a link — `apps/mobile/features/session/view.ts:69` — Confidence: 80/100
  - Recommended action: map the non-retryable codes to `session.notStartable` (that copy exists) and add a view test.
- **F-m11 (RT30):** `begin` awaits `permission.status()` before the mutate, so the Start key is not busy during that await, and a double press can send two camera Starts. React Query fires a per-call `onSuccess` only for the last `mutate`, so `startedWith` may never be set. This is the same observation as RT15, and it stays latent while no adapter is mounted — `apps/mobile/features/session/SessionScreen.tsx:128` — Confidence: 80/100
  - Recommended action: a local `starting` flag set before the await, which also feeds the sheet's busy key.
- **F-m12 (RT34):** the partner-session test starts with the live store idle on a manual session, so dropping the `user_id` guard in `cameraOver` would still pass — `apps/mobile/features/session/SessionScreen.test.tsx:342` — Confidence: 85/100
  - Recommended action: start the store live on a partner camera session that is not live, and assert that it stays live.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, a different tier from the implementer's, which is opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 567.5, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Round 2. RT1 to RT24 are round 1's rows, with only their status updated. RT25 onward are this round's. No member raised a BLOCK. I fact-checked every second-opinion claim against its line. Two are dismissed. RT42: no other sign caller exists in this tree, and the full pytest, mobile and web suites are green with the pair required. RT45: the pair check is needed, because a locale without a version records nothing. The three zero-context copy rows (RT25 to RT27) are dismissed as defects of this slice. Each line is the binding UX-SPEC text (UX-SPEC.md:171, :144, :145 row 9), and none of the three screens is reachable without a camera adapter. The tension with the manual mode (cotraining-D8) goes to David's pending copy read under Outstanding. Some members cited lines that do not match the file (view.ts:442 in a 75-line file, LiveSession.tsx:121, MomentCue.test.tsx:188 in a 39-line file). Their rows cite the line that holds the code.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | lead | .rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-changes.md:197 | The slice's own changes log quotes an env-var assignment that the secret scan flags, and the log says the slice adds no finding; a re-run gives 3 findings, 2 of them from this log
- RT2 | REQUEST_CHANGES | fixed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-changes.md:107 | check.mjs does not exit 0; part of the cause is a base-commit plan file, and part is the slice's own log line
- RT3 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/checkin/CheckInPanel.tsx:95 | Start with camera shows on every device, but with no adapter the permission port answers blocked, so the key leads only to a dead end
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/features/session/permission.ts:24 | The no-adapter port answers request as blocked and openSettings as a no-op, so screen 8 falsely says the camera is off in phone settings
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/session/LiveSession.tsx:45 | The live store starts on mount and ends only through EndSend, so an End elsewhere or a missed session leaves the pill showing until restart
- RT6 | SUGGEST | fixed | - | af-reviewer | zero-context | apps/mobile/features/session/view.ts:130 | A camera session with ended_at maps to ended and reads as Sent, even when it was later disputed or missed
- RT7 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/session/SessionScreen.test.tsx:154 | The never-renders-a-moment control cannot fail, because the mocked answers carry no moment field; inject one and assert that it is absent
- RT8 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/session/SessionScreen.test.tsx:118 | AC-9.5, permission before the Start, has a test but no recorded negative control that drops the status check
- RT9 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/pact/queries.test.tsx:185 | The sign body locale is asserted only as da, so a hard-coded da would pass; add an en case
- RT10 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/pact/rules.test.ts:56 | The server ConsentVersion pattern is copied as a literal; read it from fields.py, as the file's other drift tests do
- RT11 | SUGGEST | fixed | - | af-reviewer | test | apps/mobile/features/session/SessionScreen.tsx:142 | The grant path, from undetermined to granted, back to consent and then the Start, is tested only in CameraNeeded and never through SessionScreen
- RT12 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/consent.ts:8 | The consent locale is read when the act is sent, not when the text was shown, so a language switch while the sheet is open records another locale
- RT13 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-changes.md:108 | Each full pytest run failed one different cluster-role test that passed alone; no single full run was green
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | - | The new session copy and consent version s1-1 are marked for David and counsel to read; that manual check is pending
- RT15 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/session/SessionScreen.tsx:106 | begin awaits the permission status before the mutate, so a double tap can send two Starts; the second is refused live_session and leaves a stale error
- RT16 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/session/SessionScreen.tsx:142 | After the camera is granted, the consent sheet remounts with its checkbox cleared, so the owner has to tick it again
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/pacts.py:66 | PactSign now requires the consent pair, so an older app build gets 422 on sign; there are no real users yet
- RT18 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/session/MomentCue.test.tsx:37 | Platform.OS and the announce spy are restored inline after the asserts, so a failing assert leaks ios into later tests
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/pacts.py:66 | PactSign requiring the consent pair is a breaking contract change; the only caller, mobile useSignPact, is updated
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/commands.py:420 | A camera Start means planned_minutes is set and the session is not disputed; a disputed re-proof with a body stays manual and stores no consent
- RT21 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/fields.py:57 | The server checks only the version's shape, so a typo in the app constant would be stored silently; this is intended by decision 3
- RT22 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/checkin.ts:82 | The new codes consent_required, planned_minutes_out_of_range and session_too_short match what the server emits as 409
- RT23 | NOTE | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/pacts.py:66 | PactSign is a non-additive contract change that the decisions section should name as such
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/pact/commands.py:349 | necessity: sign keeps consent_version optional for internal callers, a branch the HTTP route never takes; it could be required instead
- RT25 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:656 | The decline line says a session cannot be proven without consent while the manual Start still proves one; the line is UX-SPEC 171 text, unreachable without an adapter, and goes to David's copy read
- RT26 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:662 | The camera-needed body says a session cannot start without the camera; it is UX-SPEC row 8 text, screen 8 is unreachable without an adapter, and the D8 tension goes to David's copy read
- RT27 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:673 | The live line promises Snap now alerts that nothing sends yet; it is UX-SPEC row 9 text for the camera-off state, and the live screen is unreachable without an adapter
- RT28 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/rules.test.ts:98 | The session consent fingerprint hashes templates only, so a retention-days change alters row 4 as shown without a version bump and the drift test stays green
- RT29 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/session/view.ts:69 | Refusals a retry cannot clear, such as week_not_locked and pact_not_active, map to the Retry copy; the route can be reached by a link
- RT30 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/session/SessionScreen.tsx:128 | The Start key is not busy while begin awaits the permission status, so a double press can send two camera Starts; latent while no adapter is mounted
- RT31 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/http/pacts.py:65 | PactSign requires the consent pair, a non-additive change named in W15a decision 4; confirm no TestFlight build that signs is in testers' hands before the API ships
- RT32 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/session/LiveSession.tsx:45 | LiveSession sets the indicator to off on every mount; once a capture slice arms the camera, a remount would reset the pill, a hazard for wp4-capture-lib
- RT33 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/checkin/commands.py:420 | A re-proof Start with a consent body is treated as manual and stores no consent, by design and tested
- RT34 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/session/SessionScreen.test.tsx:342 | The partner-session case starts the live store idle on a manual session, so removing the user_id guard in cameraOver would still pass
- RT35 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/checkin/CheckInPanel.test.tsx:113 | The manual-End case ends the live store inline after its asserts, and afterEach does not reset it, so a failing assert leaks a live store into later tests
- RT36 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/session/ConsentSheet.test.tsx:68 | The F-m8 locale cases have tests but no recorded negative control, unlike controls d, e and f
- RT37 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/session/MomentCue.test.tsx:26 | RT18 still stands: Platform.OS and the announce spy are restored inline, so a failing assert leaks ios into later tests
- RT38 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149 | The secret scan keeps one finding, a base-commit plan line this slice does not touch; check.mjs cannot exit 0 until David clears it on main
- RT39 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/session/permission.ts:24 | The new copy and consent version s1-1 still await the reading by David and counsel, the same pending manual check as RT14
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/http/pacts.py:66 | An older app build that signs without the pair gets 422; fine before launch, worth naming in the rollout notes
- RT41 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/checkin/commands.py:420 | A camera-bodied Start on a disputed session is a manual re-proof and records no consent; view.ts never offers the camera path there
- RT42 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/pacts.py:66 | Asked to confirm no other caller posts a bare weekly_target; a grep of apps, services and the parallel worktrees finds none beyond the updated mobile call and tests
- RT43 | SUGGEST | deferred | contract-change | af-crosscheck | second-opinion-b | apps/mobile/features/session/SessionScreen.tsx:135 | The planned length reaches the live screen only through component state; after a remount the of-about line is hidden, since the session read carries no planned_minutes
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/checkin/commands.py:421 | A consent body on a disputed session is accepted and its consent dropped, because a re-proof is always manual
- RT45 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/http/checkin.py:77 | necessity: the both-or-neither consent validator adds a 422 path beside 409; dismissed, because a half pair records nothing true and the 422 keeps a malformed body out

## Lower-confidence notes (below report threshold)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- `startCameraSession` and `useCameraStartSession` are new calls beside the unchanged manual ones. Rationale: the manual Start stays byte-identical (changes log, Additional or Deviating Changes).
- The consent cases are in `test_snap_moment_draw.py`. Rationale: that file owns every camera-Start case.
- `test_checkin_analytics.py` and `test_snap_moments_store.py` pass the consent. Rationale: a camera Start now needs it.
- `features/pact/consent.ts` was added. Rationale: there is one reader of the locale store.
- There is no separate `starting` phase. Rationale: the consent sheet's busy key covers it.
- The panel's camera entry is a secondary ActionButton, not a TextLink. Rationale: the expo-router mocks.
- `{{step}}`, not `{{count}}`, and three `checkin.refusal` keys were added.
- Round 2: the permission port gains `available`, and the route's `session.noCamera` line is a new key outside `session.consent`, so the `s1-1` fingerprint holds (changes log, Rework 2, F-M3).

## Outstanding (not findings)

- Step 8.2 `[?]`: `node scripts/check.mjs` is red on `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, one finding over 1468 files. That file was committed at base e3202f6 and is still on cotraining main (e316212), so every W15a slice hits it. Every other check.mjs step passed in one run in Rework 2, the full pytest included (2638 passed). David decides how to clear it: (a) one exact `value` allowlist entry in `scripts/secret-scan.mjs`, (b) reword that plan line, or (c) accept the red step. The scanner change is a security decision, not this slice's.
- Manual verification is pending human review. The consent, camera-needed, no-camera, live and end copy in en and da needs David's read, and counsel's for row 6 and the receive-consent text (C1, C4). The read should also settle the tension between the UX-SPEC lines and the manual mode (cotraining-D8): the decline line (en.ts:656), the camera-needed body (:662) and the camera-off line (:673) are UX-SPEC text, and the first two say a session cannot be proven or started without the camera (RT25 to RT27). The screens need a walk on a simulator against UX-SPEC 4 to 7, with a granting test adapter for live and end.
- AC-X12: David decides at merge whether the consent sheet counts as a change to how the camera is used (plan Open Decisions).
- RT31: before the API ships, confirm that no TestFlight build that signs a pact is in testers' hands, because `PactSign` is non-additive.

## Validation Re-run (if performed)

- `node scripts/secret-scan.mjs` (worktree, slice staged): exit 1, 1 finding over 1468 files. It is `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, from the base commit. The slice adds none.
- `npm test -w @cotraining/mobile -- features/session features/checkin/CheckInPanel features/pact components/CameraLivePill lib/api`: pass, 35 suites and 505 tests.
- `npm run typecheck -w @cotraining/mobile` and `npm run lint -w @cotraining/mobile` (zero warnings): pass.
- `uv run --directory services/api pytest -q` over `tests/app/test_snap_moment_draw.py`, `test_checkin_commands.py`, `test_pact_commands.py`, `test_checkin_analytics.py`, `tests/http/test_start_draw_routes.py`, `test_pact_routes.py`, `test_checkin_routes.py` and `test_pact_membership.py`: pass, no failure.
- `uv run ruff check`: pass. `uv run mypy`: pass, 319 source files.
- Not re-run: the full `node scripts/check.mjs` and the DB tests, because parallel slices are using the shared Postgres. Rework 2's check.mjs run in the changes log covers them: every step green except the secret scan.

Check notes:

- **Check #1, plan coverage:** every step is `[x]` except 8.2 `[?]`, and 8.2's blocker is documented. The added Rework 2 row is `[x]`.
- **Check #2, research fidelity:** HEAD equals the research commit (e3202f6), so there is no citation drift. I re-verified `app/checkin/commands.py`: the consent check feeds `Start` before the draw at :420-430, and the payload keys are camera-only at :446-450. I also re-verified `http/checkin.py` StartBody and its pair validator at :68-84, and the port pattern in `features/session/permission.ts`. The selected approach is followed.
- **Check #3, conventions:** tokens and `auth/ui` components are used, and there is no Modal. The new copy is additive, inside the marked `session` group.
- **Check #4, validation:** see above. The one red step has a pre-existing cause outside this change.
- **Check #5, scope:** round 2 added no path. There is no API, contract, migration, dependency, `infra/` or `scripts/` change in the round.

## Re-review 2

Round 2 worked every round-1 REQUEST_CHANGES and SUGGEST row. I verified each fix against the code. RT1 and RT2: the scan re-run gives the base line alone. RT3 and RT4: `available` is on the port (permission.ts:15, :29), the panel checks it (CheckInPanel.tsx:100), and the route shows `NoCameraLine` (SessionScreen.tsx:149). RT5: `cameraOver` is at SessionScreen.tsx:123, and the panel End is covered too. RT6: view.ts:39. RT7: the LEAK fields are at SessionScreen.test.tsx:93, with the negative assert at :218. RT8: the AC-9.5 case is at :142. RT9: the en case is at queries.test.tsx:204. RT10: fields.py is read as text at rules.test.ts:56-63. RT11: the grant path is at SessionScreen.test.tsx:157. RT12: the locale at the tick is at ConsentSheet.test.tsx:68. RT23: DECISIONS W15a decision 4 names the non-additive change. The members found four new small items (F-m9 to F-m12). None reaches Major, so this round passes.

### Re-review 2 status

✅ Complete

## Follow-Up Work

### Deferred from scope (planned)

- These items are deferred to wp4-capture-lib and wp4-mobile-snapnow: the camera adapter (`available: true`), `setIndicator('live')`, the cue trigger and the strip prints. Source: plan, Out of Scope.
- The server refusal of a second live session, the "How snaps work" page, and the session mode in later product events. Source: plan Step 7.1, item 12.

### Discovered during review (new)

- F-m9 to F-m12 (RT28, RT29, RT30, RT34). Fix them before or with wp4-capture-lib, which makes the camera path reachable. F-m9 should land before any change to the retention days. Severity: minor.
- RT43: the session read carries no `planned_minutes`, so a remounted live screen hides "of about". Echoing it is a contract change, which wp4-capture-lib decides. Severity: minor.
- RT32: wp4-capture-lib must not reset the indicator to off when LiveSession remounts. Severity: note.
- The base-commit secret-scan line on cotraining main. Reason: every W15a slice's check.mjs is red on it. Severity: major. Owner: David.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
