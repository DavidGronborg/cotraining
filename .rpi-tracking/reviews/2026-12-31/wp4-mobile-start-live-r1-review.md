<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-mobile-start-live-r1 | agent: review:wp4-mobile-start-live-r1 -->
# Review: wp4-mobile-start-live-r1 (integration round 1 of wp4-mobile-start-live onto main e316212)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-mobile-start-live-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-mobile-start-live-r1-research.md`
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d (worktree C:/dev/af-wt/wp4-mobile-start-live-r1 of C:/dev/cotraining, branch run/wp4-mobile-start-live-r1, slice staged)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Round 1 does what the task asks. Each doubled line in `apps/mobile/AGENTS.md` is now a single line holding both slices' additions. The `app/` row (line 11) holds push's `PushMount` clause and round 0's `session/[session]` entries. The D6 bullet (line 56) says cotraining-D12 lifted the build lock for push and the camera session alike, and keeps the real-user lock and round 0's camera-permission-port sentence. The i18n `push` and `session` blocks are siblings, DECISIONS keeps both sections, and the round 1 line is W15a item 15 (`docs/DECISIONS.md:1173`). I checked the four carried Minors (F-m9 to F-m12) against the code, and each is fixed with a test.

The one unmet part of the Verification line is the secret scan. `node scripts/check.mjs` stops on a single finding, and that line is on main e316212 (commit 2e4b732, wp7-expo-push-sender), not in this slice. Round 0's review took the same position. It is pre-existing and outside this change, so it is not a finding here. It stays under Outstanding, for David to decide.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- **F-m1 (RT1):** the live store carries no session id. So the F-m1 effect (`cameraOver`, `apps/mobile/features/session/SessionScreen.tsx:130-133`) ends the global pill whenever the route shows one of my camera sessions that is not live, whatever session is actually live — `apps/mobile/features/session/SessionScreen.tsx:130`, `apps/mobile/lib/live/live-store.ts:12-21` — Confidence: 85/100
  - Why: the zero-context member raised it as REQUEST_CHANGES. I confirmed the code reads that way, and I downgraded it to Minor for three reasons. It is round 0's code, which round 0's review passed. The only in-app link to the route is for a startable session (`apps/mobile/features/checkin/CheckInPanel.tsx:100-104`). And no camera session can go live in this app until wp4-capture-lib mounts the permission adapter (`SessionScreen.tsx:167`), so today only a deep link to an ended session reaches it, and only while another camera session is live, which cannot happen yet.
  - Recommended action: in wp4-capture-lib, which makes the camera path reachable, give the live store the live session's id and end it only when the ids match.
- **F-m2 (RT2, RT6, RT9):** a permission read that throws is rethrown into `void begin(locale)`, so the rejection goes unhandled and the user sees no message. The Start key does clear, because `setStartingBoth(false)` runs first. No test covers this branch — `apps/mobile/features/session/SessionScreen.tsx:143-146`, caller `:180` — Confidence: 90/100
  - Why: raised by three members (zero-context, test lens, second opinion A), plus a NOTE from second opinion B. Round 0 had the same unhandled path; round 1's try/catch only added the clear.
  - Recommended action: catch the error and show `session.refusal.start` (or step to camera-needed) instead of rethrowing, and add a case with a rejecting `status()`. This can go with wp4-capture-lib or the next round.
- **F-m3 (RT7):** the F-m11 double-press test waits for the busy key before its second press. It therefore cannot tell the ref guard from the disabled busy key, as the changes log's negative control admits (it removes both guards) — `apps/mobile/features/session/SessionScreen.test.tsx:184-197` — Confidence: 85/100
  - Recommended action: add a same-tick double press, with no await between the two presses, so the test pins the ref by itself.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: partial (af-crosscheck, other tier than the implementer; implementer opus (assumed)). The one unmet requirement is check.mjs exit 0, blocked only by main's scan line (see Outstanding).
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 277.5, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Fact-checks. RT3 is dismissed. The consent sheet calls `onStart` only when the locale ticked in equals the current locale (`apps/mobile/features/session/ConsentSheet.tsx:65`), so the AGENTS.md line holds. RT5 is dismissed. The camera Start goes through `useCommand`, which writes the answer into the session cache on success (`apps/mobile/features/checkin/queries.ts:48`), so the screen does not drop back to pre-start. RT12 is dismissed as a finding against this change, because the scan line is on main and predates the slice. The fact behind it stands, and it is carried under Outstanding. RT16 is dismissed. The ref stops a press before the state has rendered, and the state renders the busy key, so neither is surplus. I re-ran the targeted jest suites, the mobile typecheck and lint, and the secret scan myself (see Validation Re-run).

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/session/SessionScreen.tsx:130 | The live store carries no session id, so opening my ended camera session ends the pill for another live one; latent until wp4-capture-lib, lead downgraded from REQUEST_CHANGES
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/session/SessionScreen.tsx:145 | A permission read that throws is rethrown into a voided promise, so the rejection is unhandled and the sheet shows no error
- RT3 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/AGENTS.md:118 | Claimed the rule says current locale while the code sends the ticked locale; the sheet starts only when the ticked locale equals the current one
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/pact/rules.test.ts:49 | The fields.py pattern test asserts the exact source string and an exact one-line declaration; acceptable as a drift tripwire
- RT5 | NOTE | dismissed | - | af-reviewer | zero-context | apps/mobile/features/session/SessionScreen.tsx:155 | Asked whether the Start answer reaches the session cache; useCommand writes it on success, so no second Start window opens
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/session/SessionScreen.tsx:141 | The branch where the permission read throws clears the starting flag but has no test
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/features/session/SessionScreen.test.tsx:184 | The double-press test waits for busy before the second press, so it cannot tell the ref guard from the disabled busy key
- RT8 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/session/view.test.ts:103 | No negative control is recorded for the two new F-m10 rows, though they would fail on the old mapping
- RT9 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/session/SessionScreen.tsx:127 | The rethrown permission error is unhandled under the voided call; show the start failure copy instead
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/features/pact/rules.test.ts:80 | The session fingerprint does not cover the partner name placeholder; acceptable, since the name varies per pair
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-r1-changes.md:107 | check.mjs cannot exit 0 while the main-owned wp7 plan line trips the secret scan; David decides
- RT12 | REQUEST_CHANGES | dismissed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-r1-changes.md:1 | Verification unmet since check.mjs exits 1 on the secret scan; dismissed as a finding here because the line is on main, carried as Outstanding
- RT13 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/features/session/queries.ts:1 | useCameraStart gained an optional onSettled, documented in the changes log and needed by the F-m11 fix
- RT14 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-r1-changes.md:1 | One check.mjs run printed a secret-scan file count 6 lower than the others; the lead rerun gives 1504 files and 1 finding
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/session/SessionScreen.tsx:142 | The rethrown permission error is unhandled; the busy flag clears first, so the user can retry
- RT16 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/features/session/SessionScreen.tsx:119 | necessity: ref plus state said to duplicate isPending; each has a role, the ref for a same-tick press and the state for the busy key
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/session/queries.ts:36 | onSettled passed to mutate does not fire after an unmount, but the busy flag lives in the screen and dies with it

## Lower-confidence notes (below report threshold)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- `useCameraStart` takes an optional `onSettled` — Rationale: plan Step 3.3 needs the flag cleared on settle, and the wrapper passed only `onSuccess` (changes log §Additional or Deviating Changes).
- F-m11 uses a ref beside the state — Rationale: the ref guards a press before the state renders, and the state feeds the sheet's busy key (changes log §Additional or Deviating Changes).
- The characterisation run came after the edits, because `node_modules` was still installing. The full mobile suite in check.mjs is the regression evidence, and round 0's counts are in round 0's changes log — Rationale: changes log §Additional or Deviating Changes.
- `s1-1` was re-recorded rather than bumped — Rationale: no build carrying it has shipped (plan Open Decisions; DECISIONS W15a item 15; comment at `apps/mobile/features/pact/rules.test.ts:75-76`).

## Outstanding (not findings)

- Step 5.2 `[?]`: `node scripts/check.mjs` exits 1 on one secret-scan finding, `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` (generic-assignment). That file is on main e316212 and is unchanged in this slice's index. The changes log records every other check.mjs step green in run 2: pytest (2638 passed), mobile lint, typecheck and test (126 suites, 1910 tests), web, contracts and scan. The five steps whose output pytest overwrote in that run were each re-run alone and exited 0. David decides how to clear the line: reword it on main, add one exact allowlist entry to the scanner, or accept the red step. Every W15a slice is affected.
- Manual: read the merged D6 bullet (`apps/mobile/AGENTS.md:56`) and the push bullet (`:57`) against cotraining-D12 (platform `delivery/cotraining/decisions/2026-12-31-2.md`). This is pending human verification.
- Carried from round 0, still David's: the consent and session copy read by David and counsel (RT14, RT39 of round 0), and AC-X12.
- Merging into C:/dev/cotraining is an A10 action that David accepts first.

## Validation Re-run (if performed)

- `npm --workspace @cotraining/mobile test -- features/pact features/session features/checkin lib/i18n` — pass (25 suites, 334 tests)
- `npm --workspace @cotraining/mobile run typecheck` — pass (exit 0)
- `npm --workspace @cotraining/mobile run lint` — pass (no output beyond the command)
- `node scripts/secret-scan.mjs` — 1504 files, 1 finding, the main-owned wp7 plan line alone; the slice adds none
- `grep -c` of the `app/` row in `apps/mobile/AGENTS.md` — 1. The only repeated non-empty line is the table separator.
- Not re-run: the full `node scripts/check.mjs`, including pytest and the DB tests. Parallel slices share the Postgres, and the changes log's run 2 covers them.

## Follow-Up Work

### Deferred from scope (planned)

- RT43 of round 0 (planned minutes on the session read) — Source: plan §Out of Scope (contract change, wp4-capture-lib)
- RT32 of round 0 (`LiveSession` resets the indicator on mount) — Source: plan §Out of Scope

### Discovered during review (new)

- F-m1, F-m2 and F-m3 above — Reason: they become reachable when wp4-capture-lib mounts the adapter, so fix them before or with that slice. Severity: minor
- The base-commit secret-scan line on cotraining main — Reason: every W15a slice's check.mjs is red on it. Severity: major, owner David

## Iteration Path

- ✅ Complete → review done. David may proceed with commit and merge (an A10 action on the client repository), after he clears the Outstanding items: the secret-scan line on main and the manual read of the D6 bullet.
