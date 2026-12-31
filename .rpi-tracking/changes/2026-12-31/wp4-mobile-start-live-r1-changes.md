<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-mobile-start-live-r1 | agent: implement:wp4-mobile-start-live-r1 -->
# Changes: wp4-mobile-start-live-r1 (integration round 1 of wp4-mobile-start-live onto main e316212)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-mobile-start-live-r1-plan.md`
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy: pause` names no phase pauses, and nobody is present)

## Summary

Finished round 0's rebase onto main e316212. The two doubled lines in `apps/mobile/AGENTS.md` (the `app/` row and the D6 bullet) are now one line each, holding both slices' additions. The merged D6 bullet says cotraining-D12 lifted the build lock for push and the camera session alike, and that the real-user lock stands. This also fixes the union review's integration Minor. The carried review's four Minors are fixed, each with a test and a negative control: F-m9, the session consent fingerprint now covers the interpolated retention days and `s1-1` is re-recorded; F-m10, `week_not_locked` and `pact_not_active` read as not startable; F-m11, one camera Start per press; F-m12, the partner-session pill test now pins the `user_id` guard. Round 1 is one line (item 15) in the W15a section of `docs/DECISIONS.md`. The i18n catalogues, `_layout.tsx` and DECISIONS keep-both merges were checked and are whole. Verification: every check.mjs step passes except the secret scan. Its only finding is the base-commit line `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149`, which is on main e316212 and not this slice's. So `node scripts/check.mjs` exits 1, the plan's anticipated blocker.

## Changes

### Added

- None (no new file outside the tracking directory).

### Modified

- `apps/mobile/AGENTS.md`: the two `app/` rows merged into one (round 0's row with `session/[session]` and push's `PushMount` clause); the two D6 bullets merged into one placed before the push bullet (cotraining-D12 lifted the build lock for push and the camera session alike; round 0's camera-permission-port sentence; no `push` in the lock or permission lists).
- `apps/mobile/features/pact/rules.test.ts`: F-m9, the session fingerprint takes `{ days: MEDIA_RETENTION_DAYS }`, `s1-1` re-recorded (`9ec91ae8…c12d`), with a comment saying why.
- `apps/mobile/features/session/view.ts`: F-m10, `StartRefusalKey` gains `session.notStartable`; `startRefusalCopyKey` returns it for `week_not_locked` and `pact_not_active`.
- `apps/mobile/features/session/view.test.ts`: F-m10, two rows for those codes.
- `apps/mobile/features/session/queries.ts`: `useCameraStart`'s `start` options take an optional `onSettled` (see Additional or Deviating Changes).
- `apps/mobile/features/session/SessionScreen.tsx`: F-m11, a `starting` ref and state in `Flow`. `begin` returns at once while a Start is in flight, sets `starting` before the permission read and clears it when the permission is not granted, when the read throws, or when the Start settles. `ConsentSheet` gets `busy={starting || start.isPending}`.
- `apps/mobile/features/session/SessionScreen.test.tsx`: F-m11 double-press case (a permission read the test resolves; the Start is busy, the second press reads the permission no second time, one Start is sent); F-m12 partner case renamed, starts the live store, reads a partner camera session that is `submitted`, and asserts the pill stays `live`.
- `docs/DECISIONS.md`: W15a item 15, the round 1 line.

### Removed

- None.

## Validation

### Phase 1: Install

- `npm ci`: pass (exit 0)
- `uv sync --project services/api`: pass (exit 0)

### Phase 2: AGENTS.md merge

- `grep -c '^| \`app/\` |' apps/mobile/AGENTS.md`: 1. The row holds `PushMount` and `session/[session].tsx`.
- `grep -c 'C1 to C4 close (D6)' apps/mobile/AGENTS.md`: 1, at line 56; `- Push is built` follows at line 57.
- `grep -v '^$' apps/mobile/AGENTS.md | sort | uniq -d`: prints only `| --- | --- |`, the separator of each of the file's tables. That is expected, not a doubled rule.

### Phase 3: Carried Minors

- `npm --workspace @cotraining/mobile test -- features/pact/rules.test.ts features/session`: pass (11 suites, 87 tests). The first run failed only on the session-consent fingerprint, as planned, which gave the new hash. The second run also caught a quote in the new test's name, which was fixed.
- Negative control F-m9: with `MEDIA_RETENTION_DAYS = 91`, "the per-session consent sheet is the one its version was recorded for" fails (and the settings mirror test too). Restored; sha1 equals the pre-control copy.
- Negative control F-m11: with the early return and `starting ||` removed, "one press sends one camera Start" fails. Restored; sha1 checked. The control removes both guards because the busy Start key is disabled, so either guard alone blocks the second press.
- Negative control F-m12: with `session.user_id === myId &&` removed from `cameraOver`, "my partner's camera session that is not live leaves my pill as it is" fails. Restored; sha1 checked.

### Phase 4: Record round 1

- `grep -n 'Integration round 1 (main e316212' docs/DECISIONS.md`: line 1173, inside `## W15a decisions` (1155), before `## David's decisions` (1175).

### Phase 5: Project-wide validation

- Sibling check: `push: {` and `session: {` sit at two-space indent in both catalogues (da 635/671, en 630/666); `_layout.tsx` holds `PushMount` (101, 146) and `session/[session]` (58); `## W14b` (1136) comes before `## W15a` (1155); `git grep` finds no conflict marker.
- `node scripts/check.mjs` (slice staged), run 1: **fail**, exit 1. It stops at the first step: `secret scan FAIL`, 1504 files, 1 finding: `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149 generic-assignment`. That line is on main e316212 (commit 2e4b732, wp7-expo-push-sender) and not this slice's.
- `node scripts/check.mjs --keep-going` (slice staged), run 2: exit 1, "1 step(s) failed". Recorded ok: scripts test, infra verify self-test, pytest (2638 passed in 18 min 50 s, no XX000 or deadlock, so no rerun was needed), scan, contracts, mobile lint, mobile typecheck, mobile test (126 suites, 1910 tests), web lint, web typecheck, web test, web build. In this run the secret scan printed "1498 files, 0 findings, ok". That was 6 files fewer than every other run, and I can't explain it. pytest's progress output overwrote the log lines of infra verify, uv sync, ruff check, ruff format and mypy, so the failed step is not named in the log.
- Those five steps, each run alone: `node infra/verify.mjs` exit 0; `uv sync --frozen --quiet` 0; `ruff check` 0 ("All checks passed!"); `ruff format --check` 0 (335 files formatted); `mypy` 0 (319 source files).
- `node scripts/secret-scan.mjs`, run three more times: each run finds 1504 files and 1 finding, the same wp7 plan line. The scan is the one red step, and only main's line fails it.

### Manual verification (pending human)

- The merged D6 bullet states D12 correctly for push and the camera session and leaves the real-user lock standing. How to verify: read `apps/mobile/AGENTS.md` lines 56 and 57 against cotraining-D12 (platform `delivery/cotraining/decisions/2026-12-31-2.md`). Status: **pending human verification**
- The base-commit secret-scan line on main is cleared. How to verify: David picks an option under the plan's Open Decisions. Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci`, `uv sync --project services/api` |
| Step 2.1 | `[x]` | `apps/mobile/AGENTS.md` `app/` row |
| Step 2.2 | `[x]` | `apps/mobile/AGENTS.md` D6 bullet |
| Step 2.3 | `[x]` | only table separators repeat |
| Step 3.1 | `[x]` | `features/pact/rules.test.ts` (F-m9) |
| Step 3.2 | `[x]` | `features/session/view.ts`, `view.test.ts` (F-m10) |
| Step 3.3 | `[x]` | `features/session/SessionScreen.tsx`, `queries.ts` (F-m11) |
| Step 3.4 | `[x]` | `SessionScreen.test.tsx` double-press case |
| Step 3.5 | `[x]` | `SessionScreen.test.tsx` partner case (F-m12) |
| Step 4.1 | `[x]` | `docs/DECISIONS.md` W15a item 15 |
| Step 5.1 | `[x]` | sibling, layout, order and marker checks |
| Step 5.2 | `[?]` | every step green except the secret scan on the base-commit wp7 plan line; see Blockers |
| Step 5.3 | `[x]` | the test-name quote fixed inline |
| Step 5.4 | `[x]` | nothing beyond minor outside this slice |

## Additional or Deviating Changes

- `useCameraStart` (`features/session/queries.ts`) gained an optional `onSettled`.
  - Reason: the plan's Step 3.3 clears `starting` "in a `onSettled` (or both `onSuccess` and `onError`) of the `start.start` options", but the wrapper passed only `onSuccess` through. One optional field, passed to TanStack's `mutate`; existing callers are unchanged.
  - Trace: Step 3.3.
- F-m11 uses a ref beside the state.
  - Reason: the ref stops a second press in the same render before the `starting` state is rendered. The state feeds the sheet's `busy`. A permission read that throws also clears the flag, so the Start key never stays busy.
  - Trace: Step 3.3.
- The round 1 DECISIONS line also says `s1-1` was re-recorded because no build carrying it shipped (the plan's Risks asked for this to be stated).
  - Trace: Step 4.1, plan Risks.
- Characterisation run: the plan asked for a run of `features/session features/pact` before editing. `node_modules` was still installing when the AGENTS.md and Minor edits were made, so the first run came after the edits. Round 0's reviewed counts live in `.rpi-tracking/changes/2026-12-31/wp4-mobile-start-live-changes.md`. The full mobile suite in `check.mjs` is the regression evidence.
  - Trace: plan Testing.

## Blockers

- `node scripts/check.mjs` cannot exit 0 on this or any W15a slice. The secret scan finds `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` (generic-assignment; a constant name in the prose of a plan on main e316212, not a secret). That file is outside this slice's scope (plan Out of Scope), and so is the scanner. Options: (a) David rewords that plan line on main, or adds a reasoned allowlist entry in `scripts/secret-scan.mjs`, then every slice reruns check.mjs; (b) accept this slice with every other step green and the scan red only on main's line. Recommended: (a), before the W15 slices land.

## Release Summary

Ten files changed this round beyond round 0's staged commit: `apps/mobile/AGENTS.md`, `apps/mobile/features/pact/rules.test.ts`, `apps/mobile/features/session/{view.ts,view.test.ts,queries.ts,SessionScreen.tsx,SessionScreen.test.tsx}`, `docs/DECISIONS.md`, and this log. No API, contract, schema, migration, dependency, infra or config change. Nothing deploys. `SESSION_CONSENT_TEXT_VERSION` stays `s1-1`; only its recorded fingerprint changed, and no build carrying it has shipped. Merging to the client repository (C:/dev/cotraining) is an A10 action for David.
