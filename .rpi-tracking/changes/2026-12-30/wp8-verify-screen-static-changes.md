<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp10-admin-metrics-crash | agent: implement:wp8-verify-screen-static -->
# Changes: wp8-verify-screen-static (the partner's verify screen, static form)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp8-verify-screen-static-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended, STAGE-INPUT autonomy `pause` is the workflow's gate setting, not a per-phase pause request)
**Rework round 2:** 2026-12-30, work list `.rpi-tracking/reviews/2026-12-30/wp8-verify-screen-static-review.md` (F-M1 to F-M4, F-m1 to F-m5)

Repository: external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp8-verify-screen-static`, branch `run/wp8-verify-screen-static`, base `ea24027`. Commands taken from the worktree's `CLAUDE.md`. Ran unattended in one context; no subagent was used (none is available to this role).

## Summary

Screen 17 (`apps/mobile/features/verify/VerifyScreen.tsx`, from wp5-manual-checkin-mobile) is evolved in place with a snap area in its static form. A pure view-model (`snaps.ts`) derives the area from the session's `snap_count` (the empty state with the pact's snap range read from `features/pact/rules.ts`; a counted snap with no read as "Couldn't load") or from synthetic slots passed by tests (missed snaps with a closed set of reasons). The presentational `SnapSet.tsx` draws it from Views and tokens: a section header, the empty line, a missed line in singular or plural, and one accessible slot per snap (a striped plate with a cross, or a dashed box, with its state in words). It loads no image and captures nothing (D6), is never red, and the approve/dispute wiring is unchanged. Copy goes through both catalogues (Danish marked for David's read), a source guard and render controls hold the D6 bound, and the slice has its own DECISIONS section.

Rework round 2 fixed the review's four Majors. On the owner's own session the snap area now takes `own` and uses owner copy without "you decide" (`verify.snaps.emptyOwn`, `missedOwn_one`/`_other`), with owner tests in da and en recorded failing before the fix. Every render-level D6 control (image host, `source` prop, `danger-*` colour, and the screen-level host walk) was shown failing on a planted defect and reverted byte for byte. Of the Minors, the source guard now refuses `ImageBackground` and other network names and strips comments with a string-aware scanner, the empty copy states the pact's range as a random draw, and the fixtures no longer import from a feature module. F-m5 (speculative reasons) is left as the review's option.

## Changes

### Added

- `apps/mobile/features/verify/snaps.ts` — pure view-model: `SNAP_MISSED_REASONS`, `SnapSlot`, `SnapArea`, `snapMissedReasonKey`, `snapAreaOf`; header states the proof-read gap and the gated follow-ups
- `apps/mobile/features/verify/snaps.test.ts` — empty, empty-slot-list, counted-unavailable and pass-through cases; reason keys; copy free of capture/media/content (da/optag/medie/indhold)
- `apps/mobile/features/verify/SnapSet.tsx` — the snap area component (header, empty, missed line, slots; striped plate with cross; dashed "Couldn't load" box)
- `apps/mobile/features/verify/SnapSet.test.tsx` — da/en render cases with `checkEachTest({ header: false })`, per-slot accessible names, singular form, D6 controls (no image host, no `source`/`uri`/`src` prop, no `danger-*` colour), and the source guard
- `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md` — this log

### Modified

- `apps/mobile/features/verify/VerifyScreen.tsx` — imports `SnapSet` and `snapAreaOf`, renders `<SnapSet area={snapAreaOf(session)} name={ownerName} />` after the lead/own line; header comment updated
- `apps/mobile/features/verify/VerifyScreen.test.tsx` — `hostTypes()` helper; negative control "loads no image" for 0 and 2 snaps; empty snap area in da/en with Approve and Dispute kept; two counted snaps read "Couldn't load" and Approve still approves
- `apps/mobile/lib/testing/fixtures.ts` — synthetic `snapSlot()` (type-only import of `SnapSlot`)
- `apps/mobile/lib/i18n/da.ts` — `verify.lead` shortened; `verify.snaps.*` added (drafted, for David's read)
- `apps/mobile/lib/i18n/en.ts` — the same keys
- `apps/mobile/AGENTS.md` — `features/verify/` row names `SnapSet` and `snaps.ts`; one Conventions line on the D6 bound of the snap area
- `docs/DECISIONS.md` — new section `## W12b decisions (slice wp8-verify-screen-static, 2026-12-30)`, 11 decisions, before `## David's decisions`

Rework round 2 (same files, no new path):

- `apps/mobile/features/verify/SnapSet.tsx` — `own` prop; owner copy keys without the decide clause; header comment
- `apps/mobile/features/verify/VerifyScreen.tsx` — passes `own={own}` to `SnapSet`; header comment
- `apps/mobile/features/verify/VerifyScreen.test.tsx` — `within` import, `DECIDE` patterns, owner snap-area case in da and en
- `apps/mobile/features/verify/SnapSet.test.tsx` — owner describe (empty, missed plural, missed singular, partner keeps the clause) in da and en; string-aware comment stripper; wider `FORBIDDEN`; scanner and pattern self-tests
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — `verify.snaps.empty` reworded (range as a random draw); `emptyOwn`, `missedOwn_one`, `missedOwn_other` added (Danish for David's read)
- `apps/mobile/lib/testing/fixtures.ts` — `SyntheticSnapSlot` declared locally, the feature import removed, `snapSlot()` built without a cast
- `apps/mobile/AGENTS.md` — one sentence on the owner variant
- `docs/DECISIONS.md` — W12b items 3, 6, 9 and 10 extended for the round
- `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md` — this log, extended

### Removed

- None.

## Validation

### Phase 0: Install and characterisation

- `npm ci` — pass (exit 0); `package-lock.json` unchanged
- `uv sync --project services/api` — pass (exit 0); `services/api/uv.lock` unchanged
- `npm test -w @cotraining/mobile -- features/verify lib/i18n features/checkin/rules.test.ts` on the untouched tree — pass: 4 suites, 48 tests. (The three catalogue/view-model edits already begun were set aside to the scratchpad and the two catalogues restored with `git checkout --` for this run, then put back byte for byte; see Additional or Deviating Changes.)

### Phase 1: View-model

- `npx tsc --noEmit` (apps/mobile) — pass
- `npm test -w @cotraining/mobile -- features/verify/snaps.test.ts` — pass (with Phase 2/3 run below)

### Phase 2: Copy and fixtures

- `npm test -w @cotraining/mobile -- features/verify/snaps.test.ts features/verify/SnapSet.test.tsx lib/i18n features/checkin/rules.test.ts` — pass: 5 suites, 39 tests (catalogue completeness, placeholders, every key used, no digit and no banned word in `verify`)

### Phase 3: Component

- `npm test -w @cotraining/mobile -- features/verify/SnapSet.test.tsx` — pass
- Source-guard negative control: `import { Image, StyleSheet, Text, View } from 'react-native'` planted in `SnapSet.tsx` → `-t "source guard"`: `Tests: 1 failed, 9 skipped, 1 passed` with `Received: ["Image"]`; the line reverted and the file compared byte for byte against the kept copy (`cmp` identical) → `Tests: 9 skipped, 2 passed`

### Phase 4: Screen

- `npm test -w @cotraining/mobile -- features/verify` — pass: 3 suites, 60 tests (every existing `VerifyScreen.test.tsx` case kept)

### Phase 6: Project-wide validation

- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `npm run typecheck -w @cotraining/mobile` — pass
- `node scripts/check.mjs` with the slice staged — pass, exit 0: `check: all 18 steps ok (--fast)` (secret scan, scripts test, infra verify self-test, infra verify with Bicep CLI 0.43.8, uv sync, ruff check, ruff format, mypy, pytest 2135 passed, scan, contracts, mobile lint, mobile typecheck, mobile test 94 suites / 1461 tests, web lint, web typecheck, web test, web build); the run left the tree unchanged beyond the staged slice
- `git diff --cached --stat` — pass: 14 paths, all under `apps/mobile/` (the plan's eleven files), `docs/DECISIONS.md` and `.rpi-tracking/` (this log, plus the research and plan files staged unchanged as Step 6.1 directs); nothing under `services/`, `scripts/spikes/`, `infra/`, and no `package.json` or lockfile

### Rework round 2

- Owner test before the fix: `npm test -w @cotraining/mobile -- features/verify/VerifyScreen.test.tsx -t "snap area says no snaps"` — fail as intended: `Tests: 2 failed, 37 skipped` (da and en), both at `VerifyScreen.test.tsx:149` `expect(area.queryAllByText(DECIDE[locale])).toEqual([])` (the decide clause found in the owner's snap area). After the fix: pass, 39/39 in the file.
- F-M3 plant A, an `Image` host in `SnapSet.tsx` (`Image` added to the react-native import and `<Image source={{ uri: 'about:blank' }} ... />` before the header): `Tests: 10 failed, 14 passed, 24 total`; 9 at `SnapSet.test.tsx:70` (the image host check, `Received: ["Image"]`) and 1 at the source guard. Restored with `cp` from the kept copy; `cmp` identical.
- F-M3 plant B, a `source` prop spread onto the area's plain `View` (no image host and no import, so neither the host check nor the guard can see it): `Tests: 9 failed, 15 passed`, all 9 at `SnapSet.test.tsx:71` (the `source`/`uri`/`src` prop check). Restored; `cmp` identical.
- F-M3 plant C, `missedPlate: { backgroundColor: light['danger-solid'] }`: `Tests: 4 failed, 20 passed`, all at `SnapSet.test.tsx:72` (the `danger-*` check): the four cases that render missed plates and call the control. Restored; `cmp` identical; 24/24 pass.
- F-M4 plant, an `Image` right after `SnapSet` on screen 17 in `VerifyScreen.tsx`: `-t "loads no image"` gave `Tests: 2 failed, 37 skipped` (0 and 2 snaps), both at `VerifyScreen.test.tsx:176` with `"Image"` received. Restored; `cmp` identical; 2 passed.
- `npx tsc --noEmit` (apps/mobile): pass. `npm run lint -w @cotraining/mobile`: pass (zero warnings).
- `npm test -w @cotraining/mobile -- features/verify lib/i18n features/checkin/rules.test.ts`: pass, 6 suites, 91 tests (76 before the round).
- `node scripts/check.mjs` with the slice staged: **exit 1, twice, on pytest only** (run 1: 4 failed, 3 errors of 2135; run 2: 17 failed, 57 errors). Every failure is under `services/api/tests/db/` and reads `setting the password of role ct_owner failed` (SQLSTATE XX000 or 42501). Postgres roles are cluster-wide, and other slices of this wave were running their DB tests against the same local Postgres at the same time; the run-to-run spread is the tell. This slice changes nothing under `services/` (`git diff --cached --stat -- services` is empty). The steps before pytest all passed: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy.
- The steps after pytest, run one by one with the slice staged, the same commands `check.mjs` runs: `python -m tools.scan` exit 0; contracts `check-stale.mjs` exit 0; mobile jest `--ci` exit 0, 94 suites, 1476 tests (1461 before the round); web lint, web typecheck, web test and web build exit 0; `pytest --ignore=tests/db` exit 0.

### Round 2 (re-review on main a961e6a)

Round 2 (re-review on main a961e6a, which gained wp10-admin-metrics-crash, wp10-metrics-analytics and wp6-mobile-recap): no defect and no code change; node scripts/check.mjs exit 0 on attempt 1 of 8; apps/mobile eslint, tsc and jest 94/94 suites, 1489 tests pass; RT27 and RT28 marked for David's read in DECISIONS item 9.

### Manual verification (pending human)

- Danish copy reads well (including round 2's `emptyOwn`, `missedOwn_*` and the reworded `empty`) — How to verify: David reads `verify.lead` and `verify.snaps.*` in `apps/mobile/lib/i18n/da.ts` — Status: **pending human verification**
- The striped plate and cross look like DESIGN-SYSTEM's `SnapStrip`, not red, at the largest text size, and VoiceOver reads each slot as one phrase — How to verify: on a development build or TestFlight (E8-6), open a verify link for a synthetic session — Status: **pending human verification**

## Rework 2

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `features/verify/SnapSet.tsx`, `features/verify/VerifyScreen.tsx`, `lib/i18n/da.ts`, `lib/i18n/en.ts` | `SnapSet` takes `own`; owner keys `emptyOwn`, `missedOwn_one`, `missedOwn_other` leave out "you decide"; the partner's copy keeps it |
| F-M2 (RT2) | `features/verify/VerifyScreen.test.tsx`, `features/verify/SnapSet.test.tsx` | owner case in da and en, recorded failing on the unfixed tree (Validation, Rework round 2); component-level owner cases and a partner-keeps-the-clause case |
| F-M3 (RT3) | none kept (plants reverted) | image host, `source` prop and `danger-solid` each planted in `SnapSet.tsx`; the failure recorded per check line; reverted and compared with `cmp` |
| F-M4 (RT4) | none kept (plant reverted) | `Image` planted on screen 17; both "loads no image" cases failed; reverted and compared |
| F-m1 (RT5) | `features/verify/SnapSet.test.tsx` | `FORBIDDEN` uses `\bImage\w*` and adds `XMLHttpRequest`, `WebSocket`, `EventSource`, `axios`; pinned by `refuses %s` cases |
| F-m2 (RT6) | `features/verify/SnapSet.test.tsx` | string-aware comment stripper `strip()`, with self-tests for a double slash in a string, a block opener in a template literal, and real comments |
| F-m3 (RT7, RT8) | `lib/i18n/da.ts`, `lib/i18n/en.ts`, `docs/DECISIONS.md` | "No snaps. A session gets 2 or 3 at random; {name} ended with 0. You decide."; Danish in David's read |
| F-m4 (RT9, RT19, RT22) | `lib/testing/fixtures.ts` | local `SyntheticSnapSlot`; no feature import; no cast (also answers note RT13) |
| F-m5 (RT10) | none | not changed: the review files it as an option, the task asks for the missed-snap state from fixtures, and DECISIONS W12b item 5 already names it |

Notes RT11 to RT25 were not on the work list (NOTE severity) and are unchanged, except RT13 as above. No path dirty at the round's start was restored, reverted or deleted that this slice did not write; the review log and the findings file were read only.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync`; no lockfile change |
| Step 0.2 | `[x]` | 4 suites / 48 tests on the untouched tree (see deviation 1) |
| Step 1.1 | `[x]` | `features/verify/snaps.ts` |
| Step 1.2 | `[x]` | `features/verify/snaps.test.ts` |
| Step 2.1 | `[x]` | `lib/i18n/da.ts` (`missed` as `_one`/`_other`, deviation 2) |
| Step 2.2 | `[x]` | `lib/i18n/en.ts` (same) |
| Step 2.3 | `[x]` | `lib/testing/fixtures.ts` `snapSlot()` |
| Step 3.1 | `[x]` | `features/verify/SnapSet.tsx` |
| Step 3.2 | `[x]` | `features/verify/SnapSet.test.tsx`; guard shown failing once, then reverted (deviation 3) |
| Step 4.1 | `[x]` | `features/verify/VerifyScreen.tsx` |
| Step 4.2 | `[x]` | `features/verify/VerifyScreen.test.tsx` (deviation 3) |
| Step 5.1 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.2 | `[x]` | `docs/DECISIONS.md` (11 decisions; deviation 4) |
| Step 6.1 | `[x]` | `node scripts/check.mjs` with the slice staged |
| Step 6.2 | `[x]` | staged paths are only the plan's files |
| Step 6.3 | `[x]` | no minor fix was needed after lint/typecheck |
| Step 6.4 | `[x]` | see Validation |
| Rework 2: F-M1 to F-M4, F-m1 to F-m4 (added) | `[x]` | see Rework 2; F-m5 left as the review's option |

## Additional or Deviating Changes

1. Characterisation ran after the first edits had been written, not strictly before them.
   - Reason: `npm ci` was still installing when the catalogues and `snaps.ts` were drafted. To characterise the untouched tree, the edits were copied to the scratchpad, `da.ts`/`en.ts` restored with `git checkout --`, the two new files moved out, the tests run (48/48), and the edits copied back unchanged.
   - Trace: Step 0.2.
2. `verify.snaps.missed` is a plural pair `missed_one` / `missed_other` instead of one string.
   - Reason: the plan's single string ("{{count}} snap was missed") is ungrammatical for two or more in both languages; i18next's `count` picks the form, and `catalogues.test.ts` already understands plural suffixes.
   - Trace: Steps 2.1, 2.2, 3.1.
3. The no-image controls walk the rendered host tree for an `Image` type instead of `UNSAFE_queryAllByType(Image)`.
   - Reason: React Native Testing Library 14.1.1 (the installed version) no longer has the `UNSAFE_*` queries. The walk is stricter: it refuses any host whose type matches `/image/i`, and in `SnapSet.test.tsx` any `source`, `uri` or `src` prop. The `danger-*` check covers the dark theme's two tokens as well as the light theme's.
   - Trace: Steps 3.2, 4.2.
4. DECISIONS has 11 entries, not 10: the plan's list plus one on the never-red plate and its controls (decision 10), and decision 5 notes that the snap-level reason names are the app's until the proof read contract names them.
   - Reason: the plan's recurrence guard and the missed plate's colour rule are decisions a later slice must find.
   - Trace: Step 5.2.
5. `snapSlot({ kind: 'unavailable' })` returns `{ kind: 'unavailable' }` without a stray `reason`.
   - Reason: spreading the missed default under an `unavailable` override would build a slot outside the `SnapSlot` union.
   - Trace: Step 2.3.
6. The source guard also refuses `lib/api/` imports other than `lib/api/planning` (the `PlannedSession` type).
   - Reason: the plan's Step 1.1 success line ("no import of ... `lib/api` beyond the `PlannedSession` type") made testable.
   - Trace: Steps 1.1, 3.2.

7. Rework round 2 adds three catalogue keys beyond the plan's list (`emptyOwn`, `missedOwn_one`, `missedOwn_other`).
   - Reason: the review's recommended fix for F-M1; an owner variant keeps each view's sentence whole instead of assembling it from fragments.
   - Trace: review F-M1; Steps 2.1, 2.2, 3.1, 4.1.

## Blockers

- `node scripts/check.mjs` did not exit 0 in this round: only the DB tests failed, on the shared local Postgres role `ct_owner` while other wave slices ran theirs (see Validation, Rework round 2). This is not a defect of the slice, but the task's verification bar is `check.mjs` exit 0. Options: (a) re-run `node scripts/check.mjs` in this worktree when no other slice is running DB tests (one DB-test run at a time); (b) accept the per-step record above. Recommended: (a), before the review seal.

## Release Summary

14 staged paths: 4 new source and test files under `apps/mobile/features/verify/`, 7 modified files (screen, screen test, fixtures, both catalogues, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`), and the tracking files. No dependency, migration, schema, API or contract change; nothing deploys. The app shows the snap area on screen 17 from the next build; before the gate it never loads an image. Open for David: the Danish copy of `verify.lead` and `verify.snaps.*` (DECISIONS W12b decision 9) and the device check of the plate and VoiceOver phrasing (E8-6). Nothing was committed; the main session commits. Rework round 2 changed only the files above (no new path); the owner's own verify view no longer tells the owner to decide.
