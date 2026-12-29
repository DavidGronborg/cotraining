<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: review:wp10-runbook-release-config-r2 -->
# Review: wp10-runbook-release-config, rework round 2 (store privacy classification, Android version code, submit checks)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp10-runbook-release-config-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp10-runbook-release-config-r2-research.md`
**Reviewed at commit:** 09966081dc4bbc1d09c171593acfd3a3f0854799 (round 1 and round 2 staged, uncommitted)
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Rework round 2 fixes every finding of the latest review (`wp10-runbook-release-config-review.md`, Re-review 2) and keeps round 1's fixes. F-M2/RT13 is fixed: session records are declared as fitness data on both stores, marked VERIFY (David), with a VERIFY table row. The earlier major on the Android version code is fixed in config (`android.autoIncrement`), in the test, and in RELEASE-ANDROID and the RUNBOOK rollback. F-m3/RT19 is fixed: the no-iOS check covers every submit profile. One new minor remains: the version code test does not assert `cli.appVersionSource: remote`, which its own name relies on. It is a one-line assertion and does not block. Worktree `C:/dev/af-wt/wp10-runbook-release-config-r2` of `C:/dev/cotraining`. Commands are from that repository's `CLAUDE.md`.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None. The two majors of the earlier passes are fixed and verified:

- **Earlier F-M2 (RT13): fixed.** `docs/STORE-METADATA.md:123` adds the Apple row "Health and fitness: fitness" for sessions, VERIFY (David). `docs/STORE-METADATA.md:132` no longer lists fitness data as not collected; it names only health data (HealthKit, Health Connect, body measurements). `docs/STORE-METADATA.md:144` adds the Play row "Health and fitness: fitness info", VERIFY (David), "as on Apple". `docs/STORE-METADATA.md:171` adds the VERIFY table row. The two stores agree.
- **Earlier F-M1 (RT1), versionCode under remote versioning: fixed.** `apps/mobile/eas.json:31-33` sets `build.production.android.autoIncrement: true` beside the unchanged `ios` block, under `cli.appVersionSource: remote` (line 4). `docs/RELEASE-ANDROID.md:26`, `docs/RUNBOOK.md:32` (rollback), `docs/RELEASE-IOS.md:10`, `apps/mobile/AGENTS.md:34` and `docs/DECISIONS.md:767` say the same. Each marks the remote behaviour VERIFY or inert until the application id lands.

### Minor

- **Earlier F-m3 (RT19): fixed.** `apps/mobile/eas-submit.test.ts:71-76` loops over every submit profile and names the offending one. Negative control (e) in the changes log fails with `preview`.
- **Task minor, runbook overview: fixed.** `docs/RUNBOOK.md:5` names only the application id: "(Prerequisite: the application id)".
- **Task minor, VERIFY table wording: kept.** It was fixed in round 1 and still reads "step 11 and the Configuration section" (`docs/STORE-METADATA.md:175`).
- **F-m1 (RT6): the version code test does not pin `cli.appVersionSource: remote`** — `apps/mobile/eas-submit.test.ts:78` — Confidence: 85/100
  - Why: the test lens raised it, and the lead checked it. The test's name and the header rule (line 5) say the Android increment works with remote versioning. Line 79 asserts only `android.autoIncrement`. `git grep appVersionSource` finds no test that asserts it, so deleting `eas.json:4` passes every test. The key predates this slice (it is the iOS path, `docs/DECISIONS.md:41`), but this round's rule depends on it.
  - Recommended action: add one assertion, `expect(eas.cli.appVersionSource).toBe('remote')`, with a negative control. This can go in the follow-up application-id slice, which edits `eas.json` anyway. It does not hold this slice.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 40.5, pinned always) ran; security dropped (score 0, no critical path). Budget 2, total 134.4, not small, no fallback.
Findings log: written

This review is the first of the r2 slice, so it starts a new row series at RT1. The earlier slice's rows (RT1 to RT30 in `wp10-runbook-release-config-review.md`) keep their own log. No member raised a BLOCK. The lead checked each claim against the worktree:

- Fidelity: each of the ten requirements was re-read at its cited line. All are met.
- Re-cited: the zero-context member's citations `docs/DECISIONS.md:149`, `docs/RELEASE-ANDROID.md:191` and `docs/RUNBOOK.md:297` point past the lines they describe. The rows cite `docs/DECISIONS.md:766` and `docs/RELEASE-ANDROID.md:26` (the RUNBOOK half is line 32).
- Dismissed: RT3. The test passes: the lead ran `npm test -w @cotraining/mobile -- --ci eas-submit app.config`, 133 of 133 (the dependencies are hoisted to the root `node_modules`).
- Lowered: RT9 from SUGGEST to NOTE. `eas.json` has one submit profile, and the track and draft rule (DECISIONS W10 decision 1) is stated for `submit.production`. Widening it is an option, not a defect.
- Second opinion A: its two claims hold (`eas.json:31-33`, `STORE-METADATA.md:132`, `:144`, `:171`).

- RT1 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/STORE-METADATA.md:132 | Health data is listed as not collected while sessions are declared fitness; consistent, and the VERIFY row covers the classification
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/eas-submit.test.ts:73 | The Android increment is pinned to android.autoIncrement only; appVersionSource remote sits in the header comment, not in a test
- RT3 | NOTE | dismissed | - | af-reviewer | zero-context | apps/mobile/eas-submit.test.ts:42 | The new test was not run by the member for want of node_modules; dismissed: the lead ran it, 133 of 133 pass with root-hoisted dependencies
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/eas-submit.test.ts:49 | The deny-list lacks an Android applicationId under submit; a store id rather than a credential, low risk
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:766 | Decision 1 ends with two consecutive and-on clauses listing the test rules; readability only
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/eas-submit.test.ts:78 | The version code test relies on cli.appVersionSource remote but asserts only android.autoIncrement; removing appVersionSource passes every test
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | docs/RELEASE-ANDROID.md:26 | android.autoIncrement is inert until the application id lands; RELEASE-ANDROID and the RUNBOOK rollback both say so and mark it VERIFY
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/eas-submit.test.ts:72 | The test asserts the flag only; EAS raising the Android code on the first two builds is unproven and already VERIFY in RELEASE-ANDROID
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/eas-submit.test.ts:57 | necessity: track and releaseStatus are read from submit.production only; one profile exists, iterating all is optional; lowered from SUGGEST
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/STORE-METADATA.md:144 | Play fitness info row agrees with the Apple fitness row and the VERIFY table row; no contradiction with the health-data line

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Fitness or other user content — `docs/STORE-METADATA.md:123` — Confidence: 55/100 — declaring fitness is the cautious answer, and the doc marks it VERIFY (David) on both stores; the stores' own definitions were not fetched (plan Out of Scope).
- EAS remote version codes with no `android.package` — `apps/mobile/eas.json:31` — Confidence: 50/100 — the setting cannot be exercised until the application id lands; documented as inert and VERIFY.

## Documented Deviations (not findings)

- The characterisation run came after the `eas.json` edit — Rationale: `npm ci` was still installing; round 1's rules read only `submit`, so the run characterises them unchanged (changes log, Additional or Deviating Changes).
- `RELEASE-ANDROID.md`'s "already holds" bullet names the widened test rules — Rationale: leaving it would contradict the test.
- The test header comment was rewrapped — Rationale: formatting.

## Outstanding (not findings)

- Manual criteria pending human verification (changes log): the sessions classification on both stores, EAS's remote version code on the first two Android builds, and a read of the negative-control and store-table evidence.
- The Android application id belongs to David and a follow-up slice (DECISIONS W10 decision 2).

## Validation Re-run (if performed)

- `npm test -w @cotraining/mobile -- --ci eas-submit app.config` — pass (2 suites, 133 tests)
- `node scripts/secret-scan.mjs` — pass (976 files, 0 findings)
- `git diff 0996608 --stat` — 15 paths, none under `services/`, `scripts/spikes/` or `infra/`
- `node scripts/check.mjs` was not re-run by the lead: its DB steps share the compose postgres that other worktrees use, and this round changed docs, `eas.json` and one test. The changes log records exit 0 on the second run, after a first-run PactBand jest timeout in a file outside the slice.

Five checks. (1) Plan coverage: steps 1.1 to 4.5 are all `[x]` in the log's Plan step status, each with its file. (2) Research fidelity: HEAD equals the research commit 0996608, so no citation has drifted. The selected approach (add `android.autoIncrement` beside `ios`, research Alternative D kept out) is what was built. (3) Conventions: the docs ship with the config, `apps/mobile/AGENTS.md` names the guard, and no secret, key or store id is present. (4) Validation: green, with negative controls (e) and (f) for the two changed rules, each restored and hash-checked. (5) Scope: docs, `eas.json` and one test, inside the plan's scope.

## Follow-Up Work

### Deferred from scope (planned)

- The `android.package` wiring from `COTRAINING_ANDROID_PACKAGE` — Source: plan Out of Scope, DECISIONS W10 decision 2
- Fetching the stores' data-type definitions — Source: plan Out of Scope; VERIFY (David)

### Discovered during review (new)

- Pin `cli.appVersionSource: remote` in `eas-submit.test.ts`, with a negative control (F-m1, RT6) — Reason: the version code rule depends on it and nothing asserts it, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
