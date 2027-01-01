<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-dual-capture-module-r2 | agent: union-review:wp4-dual-capture-module-r2 -->
# Review: union review of wave wf-wave-wp4-dual-capture-module-r2 (W16d, one slice: wp4-dual-capture-module-r2)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-dual-capture-module-r2-plan.md` (in the slice worktree C:/dev/af-wt/wp4-dual-capture-module-r2)
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-dual-capture-module-r2-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2027-01-01/wp4-dual-capture-module-r2-research.md` (slice worktree; research commit 14750ffe)
**Slice review:** `.rpi-tracking/reviews/2027-01-01/wp4-dual-capture-module-r2-review.md` (slice worktree; Complete, 0 critical, 0 major, 8 minor)
**Reviewed at commit:** 14750ffe23430cd4425e6e01cbb34ac476509be0 (main of C:/dev/cotraining) with the slice staged, uncommitted, on branch run/wp4-dual-capture-module-r2
**Review date:** 2027-01-01

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave holds one slice, so there is no second slice in this union to collide with. The union check is therefore the slice against main as it stands (14750ff, which already carries ed449a4, wp4-mobile-live-client) and against the wave running beside it (W16c, wp4-media-pipeline-r4). The slice's base equals main's tip, so it needs no rebase. The three files it shares with main's latest slice are hand-merged soundly. Its camera permission change is consistent with every config test on main. Only `docs/DECISIONS.md` overlaps with W16c, and that is a landing-order note, not a defect. No integration finding.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None. The slice review's eight Minor findings (F-m1 to F-m8) belong to the slice alone and are not repeated here. None of them is an integration defect.

## Review team

Posture: union
Findings log: written

Union lead: af-reviewer. One slice, diffed from its research commit 14750ffe with `git -C C:/dev/af-wt/wp4-dual-capture-module-r2 diff --cached 14750ff`. The integration worktree C:/dev/af-wt/w16d-dual-r2-union holds none of the slice's changes.

- RT1 | NOTE | confirmed | - | af-reviewer | lead | .rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md:149 | The repo secret scan is red on main at a plan line ed449a4 committed; the slice adds no finding, but its check.mjs cannot exit 0 until main fixes that line
- RT2 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:1265 | W16c media-pipeline-r4 also inserts a DECISIONS section before David's decisions; whichever lands second resolves by keeping both sections, expect an integration-edit seal refusal there

## Lower-confidence notes (below report threshold)

None.

## Documented Deviations (not findings)

- STAGE-INPUT `declared` names round 2's files only. The staged tree also carries round 1's work (the app config and its two tests, `boundary.test.ts`, `errors.ts`, the module's Gradle, manifest, podspec, `expo-module.config.json`, `index.ts` and `src/native.ts`). That is by design: round 1 stayed staged and uncommitted under round 2 (research metadata), and the slice review covered the whole staged tree.

## Outstanding (not findings)

- **Before landing (carried from the slice review):** main's secret-scan finding at `.rpi-tracking/plans/2027-01-01/wp4-mobile-live-client-plan.md:149` must be fixed on main, then `node scripts/check.mjs` rerun with the slice and exit 0 seen (RT1). I re-ran the scan in the slice worktree: 1629 files, 1 finding, at that line only. `git show main:` confirms the file is on main.
- Manual, pending David: S-1 V2, V4, V11 and V14 on devices (from the slice review). No agent compiled the Swift or Kotlin.
- A10: this is a client repository (C:/dev/cotraining). Committing the slice and the fast-forward of main are David's to accept. Nothing in this review merged or pushed.

## Integration checks performed

- **Base:** `git rev-parse HEAD` in the slice worktree and `main` in C:/dev/cotraining are both 14750ffe. The slice sits on main's tip, with nothing to rebase and no citation drift.
- **Files shared with main's latest slice (ed449a4, wp4-mobile-live-client):**
  - `apps/mobile/AGENTS.md`: the layout table gains the `features/capture/` and `modules/dual-capture/` rows. The Boundaries bullet keeps the live-client socket text whole and replaces only the old "no camera permission until then" sentence. It now states the camera declared always and no microphone or photo permission, which matches `app.config.ts`.
  - `docs/DECISIONS.md`: the W16b dual-capture section sits after the W16b live-client section, both before `## David's decisions`. Neither section's text is touched by the other.
  - `app.config.ts`, `app.config.test.ts` and `app.config.push.test.ts`: the old D6 assertions (no Camera key) are rewritten, not left to fail. The push-on test now expects exactly `NSCameraUsageDescription` and `android.permission.CAMERA`. A grep for `NSCamera`, `android.permission` and the camera key regex across `apps`, `packages`, `scripts` and `e2e` finds no other test that asserts their absence.
- **The live client's guards:** `features/live/source-guard.test.ts` names no capture path. The new `features/capture` code opens no socket, and the live suites pass beside it.
- **`lib/auth/capability.ts`:** it still reports `dual_capture: 'none'` to the server. Wiring the module's capability into the device report is out of this slice's scope (plan), and no test on main or in the slice depends on it changing.
- **W16c (wp4-media-pipeline-r4, worktree C:/dev/af-wt/wp4-media-pipeline-r4, base bf2f5fb):** its staged files are under `services/api`, `infra`, `packages/contracts` and `docs`. The only overlap with this slice is `docs/DECISIONS.md` (RT2). Neither slice touches `apps/mobile/app.config.ts`, the contracts or `package-lock.json`.
- **`package-lock.json`:** unchanged in the staged diff, as declared.

## Validation Re-run (if performed)

- `npx jest --ci features/capture app.config features/live` (apps/mobile, slice worktree) — pass: 13 suites, 407 tests.
- `npx tsc --noEmit` (apps/mobile, slice worktree) — pass, exit 0.
- `node scripts/secret-scan.mjs` (slice worktree) — 1 finding, main's `wp4-mobile-live-client-plan.md:149` only (RT1).
- The full `node scripts/check.mjs --keep-going` was run by the slice review (every step green except that scan). I did not repeat it.

## Follow-Up Work

### Deferred from scope (planned)

- Reporting the module's capability in the device registration (`lib/auth/capability.ts`) and wiring `createAppDualCapture` to `dual_capture_max_gap_ms`. Source: slice plan §Out of Scope (wp4-capture-lib).

### Discovered during review (new)

- Land order with W16c: `docs/DECISIONS.md` will conflict textually for whichever slice lands second. Keep both sections as they are, then re-seal as the integrator rules require (RT2). Severity: note.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
