<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-mobile-start-live-r1 | agent: plan:wp4-mobile-start-live-r1 -->
# Implementation Plan: wp4-mobile-start-live-r1 (integration round 1 of wp4-mobile-start-live onto main e316212)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-mobile-start-live-r1-research.md`
**Date:** 2026-12-31
**Task kind:** change - integration round 1 of an existing, reviewed slice (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "keep-both conflict resolutions that leave a doubled rule line" goes down because each doubled AGENTS.md line is merged into one and the round's re-review reads the merged lines against main's

Repository: `C:/dev/cotraining` (worktree `C:/dev/af-wt/wp4-mobile-start-live-r1`, branch `run/wp4-mobile-start-live-r1`, HEAD e316212, round 0 staged). Its rules are `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md` and `services/api/AGENTS.md`; the commands below come from `CLAUDE.md` "Commands".

## Overview

Finish round 0's rebase onto main e316212: merge the two doubled lines in `apps/mobile/AGENTS.md`, fix the carried review's four Minors (F-m9 to F-m12), record round 1 in the W15a DECISIONS section, and verify with `node scripts/check.mjs`.

## Objectives

### User Requirements

- "the app/ row appears TWICE ... and so does the D6 bullet ...: merge each pair into one line that holds both slices' additions and states that D12 lifted the build lock for push and the camera session alike" — Source: task (STAGE-INPUT `task`)
- "apps/mobile/lib/i18n/da.ts and en.ts keep push's `push` block and round 0's `session` block as sibling keys (check the nesting and that every key the copy tests expect is present)" — Source: task
- "docs/DECISIONS.md both sections" kept — Source: task
- "fix its Minors and the union's integration Minor if cheap" — Source: task; the Minors are F-m9 to F-m12 of `.rpi-tracking/reviews/2026-12-31/wp4-mobile-start-live-review-carried.md`
- "Record round 1 in one line in the slice's DECISIONS section" — Source: task
- "Read CLAUDE.md ...; install what CLAUDE.md says" — Source: task; `npm ci` and `uv sync --project services/api`
- "node scripts/check.mjs exits 0 with the slice staged" — Source: task, Verification
- Bounds: no deploy, az, gh or eas call; no git remote; no edit to `infra/` or `scripts/spikes/`; no new dependency; no migration; synthetic data only — Source: task

### Derived Objectives

- The union review's integration Minor is the AGENTS.md doubled-line pair (research Assumption 1), so the AGENTS.md merge fixes it — Derived from: research §Scope
- The i18n, DECISIONS and `_layout.tsx` merges are already whole and change only if the mobile tests say otherwise — Derived from: research §Start Gates Premise (c), (d), (f)
- Every check.mjs step other than the base-commit secret-scan line is green — Derived from: research §Evidence (secret scan), carried review Outstanding

## Root Cause and Fix

N/A - change task: an integration round, not a defect fix.

## Context

### Files this plan touches

- `apps/mobile/AGENTS.md` — modify: merge lines 11+12 (`app/` row) and 57+59 (D6 bullet)
- `apps/mobile/features/pact/rules.test.ts` — modify: F-m9, the session consent fingerprint input and its `s1-1` hash (`:77-79`, `:97-99`)
- `apps/mobile/features/session/view.ts` — modify: F-m10, `StartRefusalKey` and `startRefusalCopyKey` (`:66-75`)
- `apps/mobile/features/session/view.test.ts` — modify: F-m10 cases (`:95-110`)
- `apps/mobile/features/session/SessionScreen.tsx` — modify: F-m11, a `starting` flag in `Flow` (`:109-139`, `:160`)
- `apps/mobile/features/session/SessionScreen.test.tsx` — modify: F-m11 double-press case; F-m12 partner-session case (`:342-347`)
- `docs/DECISIONS.md` — modify: one round 1 line in the W15a section (`:1155-1173`)
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — read-only check (nesting of `push` and `session`); modify only if a copy test fails on a missing key
- `apps/mobile/app/_layout.tsx` — read-only check (`PushMount` and `session/[session]` both present)
- `apps/mobile/features/session/ConsentSheet.tsx` — read-only reference (`:56` interpolates `days: MEDIA_RETENTION_DAYS`)
- `apps/mobile/features/pact/rules.ts` — read-only reference (`MEDIA_RETENTION_DAYS = 90`, `SESSION_CONSENT_TEXT_VERSION`)
- `apps/mobile/lib/api/checkin.ts` — read-only reference (`CHECKIN_CODES` holds `pact_not_active`, `week_not_locked`)
- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` — read-only

### Standards to follow

- `CLAUDE.md` (cotraining) "Commands" — install and verify commands.
- `apps/mobile/AGENTS.md` — the D6 and push rules being merged; tests read source text with CRLF folded.
- `docs/DECISIONS.md:1062` — the `### Integration round N` style; here condensed to one line as the task asks.
- Copy rule: no new catalogue string; `session.notStartable` already exists (`en.ts:676`).

### External dependencies

- None new. `npm ci` and `uv sync --project services/api` install the locked dependencies.

## Adjacent Code

- `apps/mobile/AGENTS.md:58` — the push bullet (main line 56): reads the same D12 rule; it stays unchanged.
- `apps/mobile/AGENTS.md:36` — the `lib/live/` row with round 0's W15a sentence: not doubled, unchanged.
- `apps/mobile/features/session/SessionScreen.tsx:161` — the only caller of `startRefusalCopyKey`; the widened key type flows through `t()` unchanged.
- `apps/mobile/features/session/SessionScreen.tsx:121-124` — `cameraOver` and its effect, which F-m12's test pins; the code does not change.
- `apps/mobile/features/session/ConsentSheet.tsx:63` — takes `busy`; F-m11 feeds it, the component does not change.
- `apps/mobile/features/pact/rules.test.ts:93-95` — the receive-consent fingerprint (`w5-1`): its text has no interpolated number from rules, so it does not change.

## Simplest Version Considered

The smallest change is the AGENTS.md merge, the DECISIONS line and the install plus check run. This plan adds the four carried Minors because the task asks for them "if cheap": each is one or two edits in a file the slice owns, with a test, and F-m9 must land before any retention change (carried review Follow-Up). Nothing else is added.

## Implementation Checklist

### [ ] Phase 1: Install

<!-- parallelizable: false -->

- [ ] Step 1.1: Install the Node workspaces and the Python environment in the worktree root `C:/dev/af-wt/wp4-mobile-start-live-r1`
  - Why: task "install what CLAUDE.md says"; research §Evidence (`node_modules` absent)
  - Success: both commands exit 0; `apps/mobile/node_modules` or the root `node_modules` exists
  - Validation: `npm ci` then `uv sync --project services/api`

### [ ] Phase 2: Merge the doubled AGENTS.md lines

<!-- parallelizable: false -->

- [ ] Step 2.1: In `apps/mobile/AGENTS.md`, replace lines 11 and 12 (the two `app/` rows) with one row: line 12's text (round 0's, with `session/[session]` in the `hasPact` guard list and the `session/[session].tsx` route entry), with push's clause from line 11 inserted after "the test sign-in strip and the account link": `; \`PushMount\` mounts \`lib/push/PushLifecycle\` with the session, the pact and the navigator's readiness`, so the parenthesis ends `... the test sign-in strip and the account link; \`PushMount\` mounts \`lib/push/PushLifecycle\` with the session, the pact and the navigator's readiness)`
  - Why: task (merge each pair); research §Evidence `AGENTS.md:11`, `:12` (line 11 equals main's row, push's only edit is the `PushMount` clause)
  - Success: `grep -c '^| \`app/\` |' apps/mobile/AGENTS.md` prints 1; that row contains both `PushMount` and `session/[session].tsx`
  - Validation: `grep -n '^| \`app/\` |' apps/mobile/AGENTS.md | grep -c 'PushMount.*\|session/\[session\]'` and a read of the row
- [ ] Step 2.2: In `apps/mobile/AGENTS.md`, replace lines 57 and 59 (the two D6 bullets) with one bullet placed where line 57 stands (before the push bullet), text:
  `- No camera, upload or realtime code reaches real users before conditions C1 to C4 close (D6); cotraining-D12 lifted D6's build lock for push and the camera session alike (David's devices and the synthetic testers only). \`lib/live/\` holds state only: no camera, \`AppState\`, timer or network code (its test reads the source). No gallery or media-library picker (AC-4.14). No camera, microphone or photo permission in \`app.config.ts\` until then. The camera permission is a port, \`features/session/permission.ts\` (W15a decision 8): no adapter exists yet, so it is not \`available\`: the check-in panel offers no camera Start and the session route says camera sessions are not in this app yet (never a false "blocked in settings"); wp4-capture-lib supplies the adapter through \`CameraPermissionProvider\`.`
  This keeps push's edit (no `push` in the lock list or the permission list, main line 55) and round 0's addition (the camera-permission port sentence), and drops round 0's stale `push` words, which predate push's removal of them (`git show 0d00a6f^:apps/mobile/AGENTS.md:54`).
  - Why: task (one line holding both slices' additions, stating D12 lifted the lock for push and the camera session alike); research §Evidence `AGENTS.md:57`, `:59`; cotraining-D12 (platform `delivery/cotraining/decisions/2026-12-31-2.md`: build lock lifted, real-user lock stands)
  - Success: `grep -c 'before conditions C1 to C4 close (D6)' apps/mobile/AGENTS.md` prints 1; the bullet holds `cotraining-D12`, `push and the camera session` and `CameraPermissionProvider`; the push bullet (`- Push is built`) still follows it
  - Validation: `grep -n 'C1 to C4 close (D6)\|^- Push is built' apps/mobile/AGENTS.md`
- [ ] Step 2.3: Confirm no other line of `apps/mobile/AGENTS.md` is doubled after the merge
  - Why: research §Evidence `:5`, `:35`, `:36` (intro, `lib/push`, `lib/live` single); union Minor
  - Success: the command prints nothing
  - Validation: `grep -v '^$' apps/mobile/AGENTS.md | sort | uniq -d`

### [ ] Phase 3: Carried Minors

<!-- parallelizable: false -->

- [ ] Step 3.1 (F-m9): In `apps/mobile/features/pact/rules.test.ts`, make the session consent fingerprint cover the interpolated retention days: in the test at `:97-99` call `fingerprint([da.session.consent, en.session.consent, { days: rules.MEDIA_RETENTION_DAYS }])`; run the test once, take the new hash from the failure, and replace the `s1-1` value in `SESSION_CONSENT` (`:78`) with it. Add a comment line above `SESSION_CONSENT` saying the session fingerprint includes every value the sheet interpolates (`days`, ConsentSheet.tsx:56), so a retention change bumps the version. `s1-1` is re-recorded, not bumped: no build carrying it has shipped (the slice is unmerged; carried review F-m9's recommended action).
  - Why: carried review F-m9 (RT28)
  - Success: the rules test passes; changing `MEDIA_RETENTION_DAYS` to 91 locally makes the session-consent test fail (negative control, reverted with `git checkout -- apps/mobile/features/pact/rules.ts` only if it was staged-unchanged, else by hand-undoing the one digit)
  - Validation: `npm --workspace @cotraining/mobile test -- features/pact/rules.test.ts`
- [ ] Step 3.2 (F-m10): In `apps/mobile/features/session/view.ts`, add `'session.notStartable'` to `StartRefusalKey` (`:66`) and in `startRefusalCopyKey` return `'session.notStartable'` for `week_not_locked` and `pact_not_active` (refusals a retry cannot clear), before the fallback; update the fallback comment. In `view.test.ts` (`:96-103`) add the rows `['week_not_locked', 'session.notStartable']` and `['pact_not_active', 'session.notStartable']`.
  - Why: carried review F-m10 (RT29); `CHECKIN_CODES` has both codes (`lib/api/checkin.ts:82-83`); the copy exists (`en.ts:676`, and its da twin)
  - Success: the two new cases pass, the existing cases still pass, typecheck accepts the widened key in `t()`
  - Validation: `npm --workspace @cotraining/mobile test -- features/session/view.test.ts`
- [ ] Step 3.3 (F-m11): In `apps/mobile/features/session/SessionScreen.tsx` `Flow`, add `const [starting, setStarting] = useState(false);`. In `begin`: return at once when `starting || start.isPending`; `setStarting(true)` before `await permission.status()`; `setStarting(false)` on the not-granted path and in a `onSettled` (or both `onSuccess` and `onError`) of the `start.start` options, keeping the existing `onSuccess` body. Pass `busy={starting || start.isPending}` to `ConsentSheet` (`:160`).
  - Why: carried review F-m11 (RT30, same as RT15)
  - Success: a test that presses the consent Start twice before the permission promise resolves sees the Start mutation called once (Step 3.4)
  - Validation: Step 3.4's test
- [ ] Step 3.4: In `apps/mobile/features/session/SessionScreen.test.tsx`, add a case in the camera-session describe that gives a permission whose `status` returns a promise resolved by the test, presses the consent Start twice, resolves it, and asserts the start API mock (the one the existing Start tests assert on) was called once and the sheet's Start key is busy before the resolve.
  - Why: F-m11's guard; the existing permission doubles at `:65`, `:143`, `:160` are the pattern
  - Success: the case passes with Step 3.3, and fails with Step 3.3's early return removed (negative control, restored after)
  - Validation: `npm --workspace @cotraining/mobile test -- features/session/SessionScreen.test.tsx`
- [ ] Step 3.5 (F-m12): In `SessionScreen.test.tsx`, change the partner case at `:342-347` so it starts the live store first (`act(() => useLiveStore.getState().startLive())`, as `:330-332` does), reads a partner session with `check_in_mode: 'camera'` and `status: 'submitted'`, and asserts `useLiveStore.getState().status` is `'live'` afterwards (renaming the case: "my partner's camera session that is not live leaves my pill as it is").
  - Why: carried review F-m12 (RT34): the guard `session.user_id === myId` in `cameraOver` (`SessionScreen.tsx:122`)
  - Success: the case passes, and fails when `session.user_id === myId &&` is removed from `cameraOver` (negative control, restored after)
  - Validation: `npm --workspace @cotraining/mobile test -- features/session/SessionScreen.test.tsx`

### [ ] Phase 4: Record round 1

<!-- parallelizable: false -->

- [ ] Step 4.1: In `docs/DECISIONS.md`, at the end of the W15a section (after item 14, before `## David's decisions` at `:1174`), add one line: `15. **Integration round 1 (main e316212, 2026-12-31).** Round 0 applied onto main after wp7-push-client (0d00a6f), conflicts kept both sides (DECISIONS W14b and W15a; i18n \`push\` and \`session\` as sibling groups; AGENTS.md \`lib/push\` and \`lib/live\` rows), the doubled \`app/\` row and D6 bullet in \`apps/mobile/AGENTS.md\` merged into one each (D12 lifted the build lock for push and the camera session alike), and the carried Minors F-m9 to F-m12 fixed (the session consent fingerprint covers the retention days; \`week_not_locked\` and \`pact_not_active\` read as not startable; one camera Start per press; the partner-session pill test).`
  - Why: task "Record round 1 in one line in the slice's DECISIONS section"; research §Conventions Observed
  - Success: `grep -c 'Integration round 1 (main e316212' docs/DECISIONS.md` prints 1, inside the W15a section
  - Validation: `grep -n 'Integration round 1 (main e316212\|^## W15a\|^## David' docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Check the merges the research found whole: `push` and `session` are top-level sibling keys in both catalogues, `_layout.tsx` holds `PushMount` and the `session/[session]` screen, DECISIONS holds `## W14b` before `## W15a`, and no conflict marker remains
  - Why: task (check the nesting); research Premise (c), (d), (f)
  - Success: each grep finds its line; the marker grep finds nothing
  - Validation: `grep -n '^  push: {\|^  session: {' apps/mobile/lib/i18n/da.ts apps/mobile/lib/i18n/en.ts`; `grep -n 'PushMount\|session/\[session\]' apps/mobile/app/_layout.tsx`; `git -C C:/dev/af-wt/wp4-mobile-start-live-r1 grep -n '^<<<<<<<\|^>>>>>>>' -- . ':!node_modules'`
- [ ] Step 5.2: Stage the round's edits and run the project check with the slice staged
  - Commands: `git -C C:/dev/af-wt/wp4-mobile-start-live-r1 add -A -- apps docs services packages .rpi-tracking` then `node scripts/check.mjs` from the worktree root
  - Success: exit 0; or, if the decision below stands unresolved, every step green except the secret scan, whose only finding is `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` (the base-commit line); then run the remaining steps individually (CLAUDE.md "Commands": ruff check, ruff format --check, mypy, pytest, tools.scan, contracts, mobile lint, typecheck, test) and record each result
  - If it fails only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load: wait, rerun, up to 12 times, and note each retry in the changes log (task)
- [ ] Step 5.3: Fix minor issues inline (lint, formatting, obvious type errors) in the files this plan touches
- [ ] Step 5.4: For anything beyond minor, or any red outside this slice's files other than the known scan line: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- One `app/` row and one D6 bullet in `apps/mobile/AGENTS.md`, holding both slices' additions — Command: `grep -c '^| \`app/\` |' apps/mobile/AGENTS.md` (1) and `grep -c 'C1 to C4 close (D6)' apps/mobile/AGENTS.md` (1) — Traces to: task
- No duplicate non-empty line in `apps/mobile/AGENTS.md` — Command: `grep -v '^$' apps/mobile/AGENTS.md | sort | uniq -d` (empty) — Traces to: union Minor
- The mobile tests pass, including the copy tests over both catalogues and the new F-m9 to F-m12 cases — Command: `npm --workspace @cotraining/mobile test` — Traces to: task (copy test keys), carried review
- Mobile lint and typecheck pass — Command: `node scripts/check.mjs` (its mobile lint and typecheck steps) — Traces to: CLAUDE.md
- `node scripts/check.mjs` exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification (blocked only by the base-commit scan line; see Open Decisions)
- Round 1 is recorded once in the W15a section — Command: `grep -c 'Integration round 1 (main e316212' docs/DECISIONS.md` (1) — Traces to: task

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The merged D6 bullet states D12 correctly for push and the camera session and leaves the real-user lock standing — How to verify: read `apps/mobile/AGENTS.md` D6 and push bullets against cotraining-D12 — Traces to: task, cotraining-D12
- The base-commit secret-scan line is cleared on main — How to verify: David picks an option under Open Decisions — Traces to: carried review Outstanding

## Testing

Characterisation first: before editing, run `npm --workspace @cotraining/mobile test -- features/session features/pact` on the staged tree and record the counts, so the round's changes are compared with round 0's reviewed behaviour on main e316212. The suites are the mobile jest suites (view, SessionScreen, rules, copy tests over `da.ts` and `en.ts`) and the full `node scripts/check.mjs`. Negative controls: F-m9 (retention 91 makes the session-consent test fail), F-m11 (removing the early return makes the double-press case fail), F-m12 (dropping the `user_id` guard makes the partner case fail); each is reverted by undoing the one edit and the test rerun green. No API code changes, so the Python suites only confirm nothing regressed.

Why it was not caught: N/A - change task; the Minors were caught by round 0's review and carried here.

## Falsifiable Verification

- The `app/` row is single and holds both slices' additions. Fails when: `grep -c '^| \`app/\` |' apps/mobile/AGENTS.md` prints 2, or the row lacks `PushMount` or `session/[session].tsx`
- The D6 rule is stated once and names D12 for push and the camera session. Fails when: `grep -c 'C1 to C4 close (D6)' apps/mobile/AGENTS.md` prints other than 1, or the bullet still lists `push` as locked
- A retention change cannot slip past the consent version. Fails when: with `MEDIA_RETENTION_DAYS = 91` the rules test still passes
- `week_not_locked` and `pact_not_active` read as not startable. Fails when: the view test rows for those codes return `session.refusal.start`
- One press sends one camera Start. Fails when: the double-press case sees the start mock called twice
- My partner's session leaves my live pill alone. Fails when: the F-m12 case reads `idle` after render
- The catalogues hold both groups as siblings and every copy-tested key. Fails when: the mobile copy tests report a missing key, or the sibling grep finds `push` or `session` at a deeper indent
- check.mjs is green apart from the base-commit scan line. Fails when: any check.mjs step other than the secret scan is red, or the scan reports a finding other than `wp7-expo-push-sender-plan.md:149`

## Bug Class and Guard

N/A - change task: no defect class is fixed; the guard for the merged lines is the round's re-review.

## Risks

- The re-recorded `s1-1` hash breaks the "never edited" rule of the version table — Mitigation: `s1-1` has not shipped (the slice is unmerged); the round 1 DECISIONS line and the comment above `SESSION_CONSENT` say so; if Review prefers, bump to `s1-2` in `rules.ts` instead (one constant)
- The F-m11 flag leaves the Start key stuck busy when the mutation errors — Mitigation: clear `starting` on settle, not on success only; the existing refusal tests (Start retry) cover the error path
- Parallel slices (wp4-media-pipeline-r1, wp4-live-channel-r1, wp1-signin-live-r1, wp4-moment-job-r1) edit the same AGENTS.md or i18n files — Mitigation: this round touches only the two doubled lines and the files the slice owns; the next rebase resolves by keep-both again
- DB tests flake under parallel load (XX000 on `ct_owner`, deadlocks, jest timeouts) — Mitigation: the task's up-to-12 reruns, each noted

## Open Decisions (resolve before implementing)

- The secret-scan finding at `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` (on main, not this slice's) keeps `node scripts/check.mjs` from exiting 0 on every W15a slice — Recommended: David rewords that plan line on main (a constant name in prose; no scanner change); until then this round treats it as the known baseline, runs every other step, and marks Step 5.2 `[?]` with the blocker. Impact if deferred: the task's Verification ("check.mjs exits 0") stays unmet for this and every sibling slice.
- Re-record `s1-1` or bump to `s1-2` for F-m9 — Recommended: re-record `s1-1` (carried review's action; nothing shipped). Impact if deferred: none for this round; Review may ask for the bump.
- The consent and session copy awaits David's and counsel's read (RT14, RT39), and AC-X12 (whether the consent sheet changes how the camera is used) — Recommended: unchanged from round 0; David decides at merge. Impact if deferred: none for this round.

## Out of Scope

- RT43 (`planned_minutes` on the session read) — Reason: a contract change, deferred to wp4-capture-lib (carried review)
- RT32 (`LiveSession` resets the indicator on mount) — Reason: a note for wp4-capture-lib
- The camera adapter, `setIndicator('live')`, the cue trigger, strip prints — Reason: wp4-capture-lib and wp4-mobile-snapnow
- Editing the wp7 plan line or `scripts/secret-scan.mjs` — Reason: another slice's committed file and a scanner choice; David's decision
- `infra/`, `scripts/spikes/`, a new dependency, a migration, any deploy, az, gh or eas call, any git remote — Reason: task bounds
- Redoing the rebase — Reason: research Alternative A (the keep-both resolution is whole outside AGENTS.md)
