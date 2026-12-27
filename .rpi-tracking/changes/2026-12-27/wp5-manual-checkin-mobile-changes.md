<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp5-manual-checkin-mobile | agent: implement:wp5-manual-checkin-mobile -->
# Changes: wp5-manual-checkin-mobile (the mobile half of cotraining-D8's manual loop)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-manual-checkin-mobile-plan.md`
**Research (context):** `.rpi-tracking/research/2026-12-27/wp5-manual-checkin-mobile-research.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy` is `pause`, but nobody is present inside a workflow stage, so the run went straight through and every manual criterion is handed to Review as pending)
**Repository:** `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp5-manual-checkin-mobile`, branch `run/wp5-manual-checkin-mobile`, base `b9eac95`. Commands come from the repo's `CLAUDE.md`. Nothing is committed: the slice is staged only (`git add -A apps/mobile docs/DECISIONS.md`), as the task's verification asks.

## Summary

This slice adds the manual check-in to the Expo app, using only the check-in API that already landed (f75adbd). On Plan week, the owner of a locked-week session gets an inline panel through the existing `CheckInEntry` mount. It offers Start session from the slot start until the day end, and says when the session can start if the slot has not begun. While the session runs, it shows the start time, the minutes so far, when the session ends by itself, and a warning under `SESSION_MIN_MINUTES`. End session then submits the session with no photo. A disputed session can be started once more.

The partner gets a new route, `/verify/[session]`, under `hasPact`. It is reached from a pending item on Today and from the partner's submitted row on Plan week. The view shows the planned time, the actual start and end, the minutes, "no snaps" and the auto-approval time. It offers Approve, and Dispute with an inline reason that must not be blank. The owner sees their own session read-only. The view covers the UX-SPEC 5 states: loading, error, offline, not found, stale, profile unread, and already decided.

The verdict states appear on Today, on every Plan week row and on the pact profile: submitted, approved, auto-approved, disputed with its reason, missed with why, and unknown in words. So does the week's progress against the target, which counts only verified sessions.

All new strings are in two new `checkin` and `verify` blocks in `da.ts` and `en.ts`. The mirrored server numbers live in `features/checkin/rules.ts` and have their own drift test.

Both negative controls were proven to bite. The mobile suite went from 58 suites and 807 tests to 65 suites and 965 tests, all passing. `node scripts/check.mjs` exits 0 with the slice staged.

**Rework round 2** fixed the review's six open findings (see `## Rework 2`):

- F-M1: a session of mine still live from the week before (started late on Sunday) can now be ended on Today, with secondary keys.
- F-m1: Today's pending list goes through `canVerify`, so a session past its verdict window is not offered.
- F-m2: the below-minimum warning reads bold at body size.
- F-m3: the panel's confirmation lasts only one status.
- F-m4: the dead Plan week assertions were replaced by one that can fail.
- F-m5: a test covers Dispute's already-decided path.

The suite is now 65 suites and 975 tests, and `node scripts/check.mjs` exits 0 again with the slice staged.

## Changes

### Added

- `apps/mobile/lib/api/checkin.ts` — typed `getSession`, `startSession`, `endSession`, `approveSession`, `disputeSession` (reusing `asSession`), `CHECKIN_CODES`, `checkinErrorKind`
- `apps/mobile/lib/api/checkin.test.ts` — method, path, bearer and body of each call; path escaping; shape guard; every error kind
- `apps/mobile/features/checkin/rules.ts` — `VERIFY_TIMEOUT_HOURS`, `SESSION_MIN_MINUTES`, `SESSION_MAX_HOURS`, `DISPUTE_REASON_MAX_CHARS`, `REPROOF_LIMIT`
- `apps/mobile/features/checkin/rules.test.ts` — drift test against `settings.py` (`\r\n` folded); no digit outside placeholders and no UX-SPEC 11 banned word in the `checkin`/`verify` copy
- `apps/mobile/features/checkin/verdict.ts` — pure rules: `verdictOf`, `minutesOf`, `elapsedMinutes`, `dayEndOf`, `autoEndAt`, `canStart`, `isBeforeSlot`, `canEnd`, `autoApproveAt`, `canVerify`, `canSendDispute`, `weekProgress`, `pendingForMe`, `previousWeekStart`
- `apps/mobile/features/checkin/verdict.test.ts` — the verdict table, minutes, day end across the 2027-03-28 change, the Start window, the re-proof, both negative controls' pure halves, progress, pending, previous week
- `apps/mobile/features/checkin/queries.ts` — `sessionKey`, `useSessionById`, `useStartSession`, `useEndSession`, `useApproveSession`, `useDisputeSession` (answer written into the session key; the pact's weeks and the session invalidated on settle, not awaited)
- `apps/mobile/features/checkin/queries.test.tsx` — cache write, invalidation on success and on refusal, no bearer in any key
- `apps/mobile/features/checkin/refusal.ts` — `checkinRefusalKey`
- `apps/mobile/features/checkin/VerdictLine.tsx` — one session's state in words, with the missed reason and the dispute reason; optional `prefix`
- `apps/mobile/features/checkin/WeekProgress.tsx` — "<verified> of <target> approved this week" plus the waiting count
- `apps/mobile/features/checkin/CheckInPanel.tsx` — the owner's inline Start, running and End, refusals and the below-minimum warning
- `apps/mobile/features/checkin/CheckInPanel.test.tsx` — Start window, notYet, day end, settled week, refusal (da, en), offline, re-proof 0 and 1, running and End, below minimum, End refusal, no panel past live, no panel on the partner's row (through `SessionRow`)
- `apps/mobile/features/checkin/components.test.tsx` — `VerdictLine` for every state in da and en (never a raw key), reasons, prefix; `WeekProgress`
- `apps/mobile/features/verify/VerifyScreen.tsx` — screen 17 for a manual session
- `apps/mobile/features/verify/VerifyScreen.test.tsx` — both negative controls, the partner's view, Approve, Dispute, Cancel, auto-approved, window closed, and the states
- `apps/mobile/features/verify/PendingVerify.tsx` — Today's pending-verification item with a secondary Verify key
- `apps/mobile/app/verify/[session].tsx` — a comment line plus the re-export of `VerifyScreen`

### Modified

- `apps/mobile/app/_layout.tsx` — `Stack.Screen name="verify/[session]"` in the `signedIn && hasPact` group; the doc comment names it
- `apps/mobile/features/plan/CheckInEntry.tsx` — the stub body replaced: renders `CheckInPanel`; props are now `CheckInPanelProps`
- `apps/mobile/features/plan/SessionRow.tsx` — the mount condition widened past `planned`, a `VerdictLine` on each row, and the partner's Verify key (`plan-verify-<id>`) gated by `canVerify`
- `apps/mobile/features/plan/PlanScreen.tsx` — `LockedWeek` shows `WeekProgress` for me and for the partner; header comment
- `apps/mobile/features/plan/PlanScreen.test.tsx` — a shared `mockRouter`; the `CheckInEntry` mock reads `session.id`; a new describe for verdicts, progress, Verify, the owner negative control, the closed window and the planning week
- `apps/mobile/features/today/TodayScreen.tsx` — a `ThisWeek` block for an active pact once `me` is read: progress, my states, a running session with a key to `/plan`, `PendingVerify` over the current and previous week, and its own loading and error states; header comment
- `apps/mobile/features/today/TodayScreen.test.tsx` — a `lib/api/planning` mock with defaults, `retryDelay: 0`, and a new describe (pending this week and last week, the owner negative control, states, offline, 404 and non-404 on the previous week, a pending pact, profile unread)
- `apps/mobile/features/pact/PactProfileScreen.tsx` — a "This week" section (progress for both members, verdict lines), with its own skeleton and error line plus Retry; header comment
- `apps/mobile/features/pact/PactProfileScreen.test.tsx` — a `lib/api/planning` mock with a default; a new describe (progress and verdicts in da and en, the error with Retry, the skeleton, a pending pact)
- `apps/mobile/features/pact/routes.test.tsx` — the `verify/[session]` route in the map, the `lib/api/checkin` mock, `getWeek` defaulting to 404, and two cases: the guard without a pact, and the route rendering with a pact
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — a `lib/api/checkin` mock, `/verify/synthetic-1` in the enumeration list, and one line asserting that the verify view renders under the pill
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — two top-level blocks `checkin` and `verify` appended after `plan`, as one contiguous addition each (186 added lines, none changed)
- `apps/mobile/AGENTS.md` — the intro's W7 sentence; the `app/`, `features/pact/`, `features/plan/`, `features/today/` and `lib/api/` rows; new `features/checkin/` and `features/verify/` rows; one convention bullet on `canVerify`/`canSendDispute`
- `docs/DECISIONS.md` — new section `## W7 decisions (slice wp5-manual-checkin-mobile, 2026-12-27)` with 11 decisions, inserted before `## David's decisions` (18 added lines, none changed)

### Modified in rework round 2

- `apps/mobile/features/today/TodayScreen.tsx` — End for my session still live in the week before (`today-running-before`); `pendingForMe` gets `useNow()`
- `apps/mobile/features/checkin/verdict.ts` — `pendingForMe(weeks, myId, now)` through `canVerify`; new `myLiveSession`
- `apps/mobile/features/checkin/CheckInPanel.tsx` — `secondary` prop; the confirmation derived from `{ kind, from }`; `styles.warn` bold at body size
- `apps/mobile/features/checkin/verdict.test.ts`, `CheckInPanel.test.tsx`, `features/today/TodayScreen.test.tsx`, `features/verify/VerifyScreen.test.tsx`, `features/plan/PlanScreen.test.tsx` — the round's tests (see `## Rework 2`)
- `docs/DECISIONS.md` — the slice's decision 4 extended, decision 12 added; `apps/mobile/AGENTS.md` — the `features/checkin/` and `features/today/` rows

### Removed

- none

## Validation

### Phase 0: Install

- `uv sync --project services/api` and `npm ci` (worktree root) — pass (npm exited 0; only deprecation warnings)
- Baseline `npm test -w @cotraining/mobile` at b9eac95 — pass. The run showed 60 suites and 840 tests, but it already included the two new files of Steps 1.2 and 1.4 (2 suites, 33 tests; measured alone). So the baseline of existing behaviour is **58 suites, 807 tests, all green**.

### Phase 1: API module and pure rules

- `npm test -w @cotraining/mobile -- lib/api/checkin.test.ts features/checkin/rules.test.ts` — pass (33)
- `npm test -w @cotraining/mobile -- features/checkin/verdict.test.ts` — pass (44)
- `npm run typecheck -w @cotraining/mobile` — pass
- Drift check bites: `SESSION_MIN_MINUTES` set to 16 makes `rules.test.ts` fail, 1 of 7 ("SESSION_MIN_MINUTES (16) = settings.session_min_minutes"). The file was restored from a scratch copy, and `sha256sum -c` confirmed it identical to the pre-edit file (it is untracked, so `git checkout --` cannot restore it).

### Phase 2: Queries, catalogue blocks and shared pieces

- `npm test -w @cotraining/mobile -- features/checkin lib/api/checkin lib/i18n` — pass (7 suites, 95 tests; includes `catalogues.test.ts`: same keys in da and en, no empty leaf)
- `npm run typecheck -w @cotraining/mobile` — pass

### Phase 3: Owner flow on Plan week

- `npm test -w @cotraining/mobile -- features/checkin/CheckInPanel` — pass (16)
- `npm test -w @cotraining/mobile -- features/plan` — the first run had 2 failures in the new verdict case, caused by the test helper (a host element has no `findAll` in this RNTL). The helper was rewritten with RNTL `within`, and the rerun of `features/plan/PlanScreen` passed (53).

### Phase 4: Partner verify route

- `npm test -w @cotraining/mobile -- features/verify` — the first run had 5 failures, all in the tests:
  - two cases did not re-mock `getSession` for the refetch after the verdict;
  - three error cases waited out `useSessionById`'s two retries with their default delay.
  The tests were fixed to re-mock the refetch and use `retryDelay: 0`, and the rerun passed (23).
- `npm test -w @cotraining/mobile -- features/pact/routes` — pass (20)
- `npm test -w @cotraining/mobile -- components/CameraLivePill.routes components/modal-guard` — pass (54; the verify route is enumerated and asserted under the pill)

### Phase 5: Today and the pact profile

- `npm test -w @cotraining/mobile -- features/today` — the first run had 1 failure, again from `useWeek`'s retry delay. With `retryDelay: 0` in the test client, the rerun passed (28).
- `npm test -w @cotraining/mobile -- features/pact/PactProfile` — pass (23)

### Negative controls (each guard removed once, then restored; restores checked by `sha256sum -c`)

- **Negative control 1, verify view and pure:** removing `session.user_id === myId ||` from `canVerify` fails 3 tests:
  - "canVerify ... is false on my own session"
  - "my own submitted session reads as my own, with no Approve and no Dispute" (da)
  - the same test in en
- **Negative control 1, Today and Plan week:** those two surfaces each have their own owner term on top of `canVerify` (`pendingForMe`'s owner filter, and `SessionRow`'s `!mine`). With those terms removed together with the `canVerify` one, 2 tests fail:
  - "Plan week: ... my own submitted session offers no Verify, no Approve and no Dispute"
  - "Today: ... my own submitted session shows its state, and no Verify"
- **Negative control 2:** replacing `!canSendDispute(reason)` in `VerifyScreen` with a never-true test fails 2 tests: "Send with the reason \"\" ..." and "Send with the reason \"   \" ...". In both, `disputeSession` was called and the required line was missing.

### Phase 7: Project-wide validation

- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm test -w @cotraining/mobile` — pass: **65 suites, 965 tests** (baseline 58/807; every existing case is still green)
- `git add -A apps/mobile docs/DECISIONS.md`, then `node scripts/check.mjs` — **exit 0, "all 18 steps ok (--fast)"**. The steps include secret scan, infra verify (the Bicep CLI is present), pytest, contracts, mobile lint, typecheck and test, and the web steps.
- Scope check: `git status --short` lists only `apps/mobile/**`, `docs/DECISIONS.md` and the untracked `.rpi-tracking/**`. Nothing is under `services/`, `packages/`, `infra/` or `apps/web/`.
- `grep -rn "expo-camera\|expo-media\|Notifications\|WebSocket\|...Modal" apps/mobile/features/checkin apps/mobile/features/verify` finds nothing (exit 1).

### Manual verification (pending human)

- The Danish copy reads natively. How to verify: David reads the `checkin` and `verify` blocks at the end of `apps/mobile/lib/i18n/da.ts`. Status: **pending human verification**
- On a device, Start and End and the verify view behave against the local API (`docker compose -f infra/compose.yaml up`) with synthetic users, and the camera-live pill is unaffected. How to verify: David runs the development build; no agent runs an `eas` command. Status: **pending human verification**

## Rework 2

Round 2 of `implement`, run `wf-wave-wp5-manual-checkin-mobile`, on 2026-12-27. The work list is the open findings of `.rpi-tracking/reviews/2026-12-27/wp5-manual-checkin-mobile-review.md`: F-M1 and F-m1 to F-m5. The NOTE rows (RT5, RT8 to RT16) were not filed as findings, so they are not in this round. No path dirty at the start of the round was restored, reverted or deleted. Every changed path below belongs to one of the findings, apart from the slice's own docs, which ship with the code.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `features/today/TodayScreen.tsx`, `features/checkin/verdict.ts` (`myLiveSession`), `features/checkin/CheckInPanel.tsx` (`secondary` prop), `features/today/TodayScreen.test.tsx`, `features/checkin/verdict.test.ts` | Today now finds my live session in the week before as well as this week. It mounts `CheckInPanel` for that session inline (`today-running-before`), with its verdict line and secondary keys, so Plan your week stays the first and only primary key. End works from there. New tests: my session still live from Sunday can be ended on Today after midnight (End is called with its id, and Plan your week stays first). My partner's live session from the week before gets no End. A pure `myLiveSession` case covers the helper. **Negative control:** with `runningBefore` forced to `undefined`, the Today test fails (1 of 31). |
| F-m1 (RT2) | `features/checkin/verdict.ts` (`pendingForMe` takes `now` and filters through `canVerify`), `features/today/TodayScreen.tsx` (passes `useNow()`), `features/checkin/verdict.test.ts`, `features/today/TodayScreen.test.tsx` | Today's pending list now uses the same rule as Plan week's Verify key. New tests: the window boundary (listed 1 ms before it closes, gone at the instant it closes), and on Today a submitted session past its window offers no Verify and no pending block. **Negative control:** with the old `status === 'submitted'` filter put back, 2 tests fail. |
| F-m2 (RT3) | `features/checkin/CheckInPanel.tsx` (`styles.warn`), `features/checkin/CheckInPanel.test.tsx` | The warning is now body size and bold (`fontWeight: '700'`) in ink. Ink on the page is a tested contrast pair, so no new colour or token is added. The below-minimum test asserts it is bold and larger than the label beside it. |
| F-m3 (RT4) | `features/checkin/CheckInPanel.tsx`, `features/checkin/CheckInPanel.test.tsx` | `done` is now derived from `accepted = { kind, from }`. The confirmation shows only while the session still has the status it had when the command was sent. New test, with one panel kept mounted through rerenders: Start is accepted, then the session goes live, so "Session started" goes and End shows. The tick then submits it and the partner disputes it, and the re-proof Start shows again. **Negative control:** with the status comparison removed, this test fails (1 of 17). |
| F-m4 (RT6) | `features/plan/PlanScreen.test.tsx` | The two assertions that could never fail (`verify-approve` and `verify-dispute`, which are testIDs of the verify view) are removed. They are replaced by `getAllByTestId(/^plan-verify-/)`, which must equal my partner's one key. The test is renamed to say what it checks. **Negative control:** with `SessionRow`'s gate replaced by `status === 'submitted'` (my own row would offer Verify), 2 tests fail. |
| F-m5 (RT7) | `features/verify/VerifyScreen.test.tsx` | New `it.each` over `terminal_state`, `illegal_transition` and `window_closed` for Dispute. It enters a reason, sends it, checks that the reason is sent, that "already decided" shows, that the session is read again (now approved), and that the Dispute and Send keys are gone. |
| (docs) | `docs/DECISIONS.md` (the slice's own section: decision 4 extended, decision 12 added), `apps/mobile/AGENTS.md` (the `features/checkin/` and `features/today/` rows) | Docs ship with the code. Both edits stay inside this slice's own section and rows. |

Each negative control was restored from a scratch copy. `sha256sum` matched all four files (`TodayScreen.tsx`, `verdict.ts`, `CheckInPanel.tsx`, `SessionRow.tsx`) to their pre-control copies, and `SessionRow.tsx` has no diff from the staged slice.

Validation, round 2 (in the worktree):

- `npm run lint -w @cotraining/mobile`: pass, zero warnings.
- `npm run typecheck -w @cotraining/mobile`: pass.
- `npm test -w @cotraining/mobile`: pass, **65 suites and 975 tests**. Round 1 had 965. The 10 new tests are 3 verdict, 3 Today, 1 panel and 3 verify cases; no case was removed.
- `git add -A apps/mobile docs/DECISIONS.md`, then `node scripts/check.mjs`: **exit 0, "all 18 steps ok (--fast)"**.
- Scope: the staged paths are only `apps/mobile/**` and `docs/DECISIONS.md`. Nothing is under `services/`, `packages/`, `infra/` or `apps/web/`. No camera, push, media, realtime or Modal code was added.

Left as they are, all NOTE rows that the review did not file: RT5 (an empty route parameter), RT8 (no locked-week render through the real `SessionRow`), RT9 (`CHECKIN_CODES` is not compared with the API's enums; already follow-up work in the review), and RT10 to RT16.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci` |
| Step 0.2 | `[x]` | baseline 58 suites, 807 tests green |
| Step 1.1 | `[x]` | `lib/api/checkin.ts` |
| Step 1.2 | `[x]` | `lib/api/checkin.test.ts` |
| Step 1.3 | `[x]` | `features/checkin/rules.ts` (+ `REPROOF_LIMIT`, see deviations) |
| Step 1.4 | `[x]` | `features/checkin/rules.test.ts`; drift bite checked |
| Step 1.5 | `[x]` | `features/checkin/verdict.ts` (+ `elapsedMinutes`, `autoEndAt`, `isBeforeSlot`) |
| Step 1.6 | `[x]` | `features/checkin/verdict.test.ts` |
| Step 2.1 | `[x]` | `features/checkin/queries.ts` |
| Step 2.2 | `[x]` | `features/checkin/queries.test.tsx` |
| Step 2.3 | `[x]` | `checkin` and `verify` blocks in `da.ts`, `en.ts` |
| Step 2.4 | `[x]` | `features/checkin/refusal.ts` |
| Step 2.5 | `[x]` | `VerdictLine.tsx`, `WeekProgress.tsx` |
| Step 2.6 | `[x]` | `components.test.tsx` |
| Step 3.1 | `[x]` | `CheckInPanel.tsx` |
| Step 3.2 | `[x]` | `features/plan/CheckInEntry.tsx` |
| Step 3.3 | `[x]` | `features/plan/SessionRow.tsx` |
| Step 3.4 | `[x]` | `features/plan/PlanScreen.tsx` |
| Step 3.5 | `[x]` | `CheckInPanel.test.tsx` |
| Step 3.6 | `[x]` | `PlanScreen.test.tsx` |
| Step 4.1 | `[x]` | `features/verify/VerifyScreen.tsx` |
| Step 4.2 | `[x]` | `app/verify/[session].tsx` |
| Step 4.3 | `[x]` | `app/_layout.tsx` |
| Step 4.4 | `[x]` | `VerifyScreen.test.tsx`; both negative controls bite |
| Step 4.5 | `[x]` | `features/pact/routes.test.tsx` |
| Step 4.6 | `[x]` | `components/CameraLivePill.routes.test.tsx` |
| Step 5.1 | `[x]` | `features/verify/PendingVerify.tsx` |
| Step 5.2 | `[x]` | `features/today/TodayScreen.tsx` |
| Step 5.3 | `[x]` | `features/today/TodayScreen.test.tsx` |
| Step 5.4 | `[x]` | `features/pact/PactProfileScreen.tsx` |
| Step 5.5 | `[x]` | `features/pact/PactProfileScreen.test.tsx` |
| Step 6.1 | `[x]` | `docs/DECISIONS.md` new section, additions only |
| Step 6.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 7.1 | `[x]` | lint, typecheck, tests green |
| Step 7.2 | `[x]` | staged; `node scripts/check.mjs` exit 0 |
| Step 7.3 | `[x]` | scope and I/O grep clean |
| Step 7.4 | `[x]` | only the test-side fixes listed under Validation |
| Step 7.5 | `[x]` | nothing beyond minor; no blocker |
| Rework 2: F-M1 (added) | `[x]` | `TodayScreen.tsx`, `verdict.ts`, `CheckInPanel.tsx`; negative control bites |
| Rework 2: F-m1 (added) | `[x]` | `verdict.ts`, `TodayScreen.tsx`; negative control bites |
| Rework 2: F-m2 (added) | `[x]` | `CheckInPanel.tsx` `styles.warn` |
| Rework 2: F-m3 (added) | `[x]` | `CheckInPanel.tsx`; negative control bites |
| Rework 2: F-m4 (added) | `[x]` | `PlanScreen.test.tsx`; the replacement assertion bites |
| Rework 2: F-m5 (added) | `[x]` | `VerifyScreen.test.tsx` |
| Rework 2: validation (added) | `[x]` | lint, typecheck, 65/975, `check.mjs` exit 0 staged |

## Additional or Deviating Changes

- **`REPROOF_LIMIT` (1) was added to `features/checkin/rules.ts`, drift-tested against `reproof_limit`.**
  - Reason: `canStart` needs the re-proof count limit; mirroring it is better than writing a literal `1`.
  - Trace: Steps 1.3, 1.5.
- **Three extra pure helpers were added to `verdict.ts`: `elapsedMinutes`, `autoEndAt` and `isBeforeSlot`.**
  - Reason: the panel's running and notYet lines need them, and keeping them pure makes them testable without the clock.
  - Trace: Steps 1.5, 3.1.
- **`VerdictLine` takes an optional `prefix` (the slot's day and time) instead of the planned `tz` prop.**
  - Reason: the line itself needs no zone. Today and the profile show a line with no row around it, so the line must name its session.
  - Trace: Step 2.5.
- **The partner's `WeekProgress` on Plan week has no `name`.**
  - Reason: the partner block's heading already names them (`plan.partners`), so passing `partnerName` would repeat it.
  - Trace: Step 3.4.
- **The verify view has no `checkin.noPhoto` line.**
  - Reason: that copy speaks to the owner ("your partner decides afterwards"); the partner's view already says "no snaps" in `verify.lead`.
  - Trace: Step 4.1.
- **`VerifyScreen` renders the verdict controls for every viewer and relies on `canVerify` alone; it has no extra `!own` gate.**
  - Reason: the verify-view negative control then fails exactly when the `canVerify` owner term is removed, as the plan's Falsifiable Verification requires. The owner still sees `verify.ownSession` and no keys.
  - Trace: Step 4.4.
- **The dispute reason is sent trimmed.**
  - Reason: the server would otherwise store surrounding blanks.
  - Trace: Step 4.1; W7 check-in-mobile decision 7.
- **`PlanScreen.test.tsx` changes go beyond new cases.** The `expo-router` mock now uses one shared `mockRouter`, so a test can read `push`. The `CheckInEntry` mock reads `session.id`, because the props changed from `sessionId` to `session`. No existing assertion changed.
  - Reason: both are needed by the new cases and by the new props.
  - Trace: Steps 3.2, 3.6.
- **The test `QueryClient` in `TodayScreen.test.tsx` and `VerifyScreen.test.tsx` uses `retryDelay: 0`.**
  - Reason: `useWeek` and `useSessionById` retry a non-404 error twice. With the default delay, the error states take longer than `waitFor` allows. The hooks themselves were not changed.
  - Trace: Steps 4.4, 5.3.
- **`TodayScreen.tsx` puts `ThisWeek` after the Plan your week key.**
  - Reason: this keeps the one primary key first (AC-8.3). The tests assert that the first button is `today.plan` when a Verify key is present.
  - Trace: Step 5.2.
- **The previous-week read on Today shows its own error line with Retry (`today-previous-error`) for a non-404 error.** A 404 still reads as none.
  - Reason: UX-SPEC 5 says never a silent blank.
  - Trace: Step 5.2.
- **`CameraLivePill.routes.test.tsx` gained one assertion line outside the mock block.** It asserts that `/verify/synthetic-1` renders the verify view (`findByTestId('verify')`) under the pill, the same pattern as `/plan`.
  - Reason: without it, the route could pass the pill test while showing only its loading state.
  - Trace: Step 4.6. Merge note: W7c slices may touch this file; the edit is three small hunks.
- **The restores after the bite checks were done from scratch copies and verified with `sha256sum -c`, not with `git checkout --`.**
  - Reason: three of the four files (`verdict.ts`, `VerifyScreen.tsx`, `rules.ts`) are new and untracked, so `git checkout` cannot restore them. `SessionRow.tsx` was restored the same way and verified identical.
  - Trace: Steps 1.4, 4.4.
- **The negative control on Today and Plan week bites on its own surface's owner term, not on `canVerify`'s alone.**
  - Reason: both surfaces are defended twice (`pendingForMe` skips my own plan, and `SessionRow` gates on `!mine`), so removing `canVerify`'s term by itself does not fail those two tests. With the surface terms removed as well, they fail (see Validation).
  - Trace: plan §Falsifiable Verification, first bullet.

- **Rework 2: Today mounts `CheckInPanel` for a session still live in the week before, with secondary keys.** This stretches W7 check-in-mobile decision 4 ("Start lives on Plan week only"): Start still does, but End can now also be on Today.
  - Reason: the review's recommended action (F-M1). Plan week shows only this week and the next, so Today is the one screen that still has that session. The keys are secondary to keep AC-8.3's one primary key.
  - Trace: F-M1; recorded in DECISIONS decision 4.
- **Rework 2: the warning uses bold ink at body size, not `warning-solid`.**
  - Reason: `warning-solid` on the page is not a pair in `tokens.contrast.test.ts`, while ink on the page is.
  - Trace: F-m2.

## Blockers

None. No plan step is `[?]`; nothing needed re-research or re-planning, and no action on the always-ask list (promotion, destructive, client running elements, spend) arose.

## Release Summary

- **Rework round 2** changed 10 files that were already in the slice: no new file and no new route.
- **Files:** 32 under `apps/mobile` plus `docs/DECISIONS.md`. That is 18 added and 14 modified in `apps/mobile`, and the doc. Nothing was removed.
- **Not touched:** `services/`, `packages/`, `infra/` and `apps/web/`.
- **Not added:** no dependency, no native module, no permission, no camera, push, media or realtime code, and no Modal or modal presentation.
- **New route:** `/verify/[session]`, guarded by `hasPact`.
- **Operator notes:**
  - Nothing deploys.
  - The hosted tick still has no database login (W7 check-in decision 14), so hosted sessions are not auto-approved or missed until an `infra/` slice provides one. The app shows whatever the API serves.
  - The Danish copy of the two new catalogue blocks awaits David's read.
  - The device check of Hermes `Intl.DateTimeFormat.formatToParts` (plan-week decision 4) still covers the Start window and the times.
- **Merge risk with W7c:** `lib/i18n/da.ts` and `en.ts` (two appended blocks), `apps/mobile/AGENTS.md` (rows), and `components/CameraLivePill.routes.test.tsx` (mock block, one list entry, one line). On a rebase, keep both sides.
