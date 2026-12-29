<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin | agent: review:wp10-runbook-release-config -->
# Review: wp10-runbook-release-config (store metadata, Play internal track, operations runbook)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp10-runbook-release-config-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp10-runbook-release-config-research.md`
**Reviewed at commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14 (slice staged, uncommitted; round 2)
**Review date:** 2026-12-28

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 1

Round 2. All three round-1 findings are fixed and verified (F-M1, F-m1 and F-m2). The team found one new major in this round. The App Store privacy label states, with no VERIFY mark, that the app collects no fitness data. Yet the app records training sessions, the Play table has no Fitness info row, and the listing itself is filed under Health and Fitness with "fitness" as a keyword. The task requires every fact the record does not settle to be marked VERIFY for David, and a store data declaration is a consequential one. The fix is a few lines in one doc. Worktree `C:/dev/af-wt/wp10-runbook-release-config` of `C:/dev/cotraining`. Commands are from that repo's `CLAUDE.md`.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

- **F-M1 (RT1), round 1: fixed.** `docs/RELEASE-ANDROID.md:24-26` now names the version code increment under Prerequisites. Line 12 no longer says "as for iOS". Step 7 (line 43), `docs/DECISIONS.md` W10 decision 2 and `docs/RUNBOOK.md:32` say the same. `eas.json`'s build profiles are unchanged, as the plan scopes them.
- **F-M2 (RT13):** The privacy label declares fitness data as not collected, with no VERIFY mark — `docs/STORE-METADATA.md:131`, `docs/STORE-METADATA.md:122`, `docs/STORE-METADATA.md:137-147` — Confidence: 85/100
  - Why: the zero-context member raised this, and the lead verified it against the doc. Line 131 lists "health and fitness data in Apple's sense" under "Not collected, now or planned", justified by "no HealthKit; the app records only when and how long someone trains". Line 122 files those same session records under "User content: other user content". The Play table (lines 137-147) has no "Health and fitness: Fitness info" row and files sessions under App activity. Both stores define their fitness type by what the data is, not by the API that produced it. Apple's Fitness type is fitness and exercise data. Play's Fitness info is information about exercise or other physical activity. A record of when and how long someone trained plausibly belongs there. The doc's own listing points the same way: category Health & Fitness (lines 85, 110) and "fitness" as a keyword (lines 23, 55). The task requires every fact the record does not settle to be marked VERIFY for David. This one is asserted as settled, and it is absent from the VERIFY table (lines 165-184). A wrong data declaration is the kind of error a store review acts on. Confidence is not 100 because the stores' classification of manual workout logs is a judgement call, which is exactly why it needs the mark.
  - Recommended action: in `/rpi-implement`, take fitness out of line 131's "Not collected" sentence. Mark the classification of sessions (Apple Fitness or other user content; Play Fitness info or App activity) VERIFY (David), next to the rows at lines 122 and 142. Add a row to the VERIFY table. Docs only, with no change to `eas.json` or the test. Re-run `node scripts/secret-scan.mjs` and the mobile jest suite. `check.mjs`'s DB steps are unaffected by a doc change.

### Minor

- **F-m1 (RT6), round 1: fixed.** `docs/RUNBOOK.md:5` now qualifies the Android path: "once the follow-up slice … lands; until then an Android build fails".
- **F-m2 (RT4), round 1: fixed.** `docs/STORE-METADATA.md:172` reads "step 11 and the Configuration section".
- **F-m3 (RT19):** The no-iOS check reads only `submit.production` — `apps/mobile/eas-submit.test.ts:66-67` — Confidence: 85/100
  - The test lens raised this as SUGGEST. It is the same gap as round 1's RT7, a NOTE then. The credential walk at line 57 covers all of `submit`, but the iOS check does not, so a `submit.preview.ios` block would pass. A loop over `Object.values(eas.submit)` closes the gap. It is cheap enough to do in the same rework round. If it is changed, add a negative control for it.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 34.5, pinned always) ran; security dropped (score 0, no critical path). Budget 2, total 147.1, not small, no fallback.
Findings log: written

Round 2. RT1 to RT12 are round 1's rows, carried unchanged apart from their status. RT13 onwards are this round's. No member raised a BLOCK. The lead checked each claim against the worktree:

- Several of the zero-context member's runbook citations (RUNBOOK.md:83, :96, :98) point beyond the file's 83 lines. The rows below cite the lines those claims are about (17, 30, 32).
- `DELETE /me` versus `/v1/me` was checked against `services/api/cotraining/http/me.py:20`, which has the prefix `/v1/me`.
- Dismissed: RT28. Its cited line is the credential-key list, not the pattern, and its example does not hold: `extends` names a profile, not a file. The broad match is also the rule DECISIONS W10 decision 1 states.
- Lowered: RT14 and RT27 go from SUGGEST to NOTE. Each is real but below the report threshold. RT14's path is already marked VERIFY, and RT27's risk is covered by the key-name list.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | apps/mobile/eas.json:28 | Production profile increments only the iOS build number; Android versionCode is never raised, yet RELEASE-ANDROID names only the application id as missing and the runbook relies on a newer build
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/eas-submit.test.ts:16 | The credential deny-list is closed: it guards known Expo key names, not every future store-id key the DECISIONS rule describes
- RT3 | SUGGEST | dismissed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:39 | Danish recap says indsats where English says forfeits; dismissed: the da catalogue translates forfeits as Indsats, so the listing reuses the catalogue word
- RT4 | NOTE | fixed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:172 | Wording slip: steps 11, Configuration should read step 11 and the Configuration section
- RT5 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/eas-submit.test.ts:61 | The whole-file key-file test has no control of its own outside submit; it only failed together with the submit credential test
- RT6 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | docs/RUNBOOK.md:5 | Stack overview says Android reaches the API through the Play internal track, but an Android build fails until the application id follow-up lands
- RT7 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/eas-submit.test.ts:67 | The no-iOS rule checks only submit.production; another submit profile with an ios block would pass that test
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/RELEASE-ANDROID.md:39 | EAS using the expo.dev key when no key path is set is unproven here; the doc already marks it as Expo documentation checked 2026-12-28
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/eas-submit.test.ts:8 | The key-file rule scans string values only; a path under an unlisted key name with another suffix would pass
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/RUNBOOK.md:35 | necessity: the Android rollback line is mostly VERIFY text and could point at RELEASE-ANDROID in one line; keeping it is also fine
- RT11 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/RELEASE-ANDROID.md:14 | Android application id deferred to David and a follow-up slice; documented in DECISIONS W10 and the VERIFY table
- RT12 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-28/wp10-runbook-release-config-changes.md:74 | check.mjs passed on the second run; the first failed on an unrelated PactBand jest timeout, recorded as a load flake
- RT13 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:131 | Privacy label says fitness data is not collected, unmarked, while sessions record training and Play has no Fitness info row; the classification is unsettled and needs VERIFY
- RT14 | NOTE | confirmed | - | af-reviewer | zero-context | docs/RUNBOOK.md:32 | Android rollback offers re-releasing an earlier build first; Play may not let a track go back to a lower version code; already VERIFY, lowered from SUGGEST
- RT15 | NOTE | confirmed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:167 | The source column cites Research E5, an RPI artefact id a reader of this repository cannot resolve
- RT16 | NOTE | confirmed | - | af-reviewer | zero-context | docs/RUNBOOK.md:30 | The restore step and the store doc sources cite platform files outside this repository; the runbook states the binding rule inline
- RT17 | NOTE | confirmed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:151 | Account deletion written as DELETE /me while the router prefix and RUNBOOK use /v1/me
- RT18 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/eas-submit.test.ts:24 | companyName on the credential deny-list is an Apple account field, not a credential; harmless but unexplained in the header
- RT19 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/eas-submit.test.ts:66 | The no-iOS check reads only submit.production; iterating every submit profile would make it as wide as its rule
- RT20 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/eas-submit.test.ts:27 | The key-file pattern matches any string ending in .json anywhere in eas.json, so a later non-secret google-services path would fail it
- RT21 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/eas-submit.test.ts:56 | The credential-key test fails in the controls only together with the key-file test; no control isolates it
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/eas-submit.test.ts:56 | The credential deny-list matches key names only; an unlisted credential key holding a non-file value would pass
- RT23 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DEPLOY.md:11 | check.mjs went green only on a fourth run with keep-going after three DB-test failures on a shared postgres; recorded in the changes log
- RT24 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/RELEASE-ANDROID.md:26 | The Android version code gap is documented as a follow-up with the application id; the Android half of AC-10.1 stays open by design
- RT25 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/RELEASE-ANDROID.md:20 | The Android build gaps are documented as VERIFY and deferred, consistent with eas.json and app.config.ts
- RT26 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/RUNBOOK.md:27 | Rollback by deploy with the previous image tag matches the deploy.yml inputs; no separate rollback mode is assumed
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/eas-submit.test.ts:62 | The key-file pattern is anchored at the end, so a path with trailing text passes; the key-name list covers the usual routes; lowered from SUGGEST
- RT28 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/eas-submit.test.ts:23 | Broad .json match would fail a future extends path; dismissed: extends names a profile, not a file, and the broad match is the rule DECISIONS W10 states
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/eas.json:42 | An Android build fails today, so the submit profile cannot be exercised end to end; documented and deferred
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/eas-submit.test.ts:67 | necessity: the no-iOS-submit-profile test is a policy guard, not a task requirement; cheap and documented, keep or drop at David's choice

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Android rollback order — `docs/RUNBOOK.md:32` — Confidence: 60/100 — Re-rolling an earlier bundle may not be possible, or may not downgrade testers. This is unchecked against the Play Console, and the line is already VERIFY (RT14).
- The store character limits and Play's first-upload rule come from the implementer's own knowledge — `docs/STORE-METADATA.md:16`, `docs/RELEASE-ANDROID.md:44` — Confidence: 55/100 — both are already marked VERIFY (David).

## Documented Deviations (not findings)

- Negative control (d), `releaseStatus: completed`, was added — Rationale: test 2 had no control in the plan.
- The Danish copy uses the catalogue's "pagt" in place of the plan's "aftale" — Rationale: "pagt" is the catalogue word (`da.ts`).
- The listing leaves out snaps and the camera entirely — Rationale: describe only what the build does. Whether to list the build at all is a VERIFY row.
- RELEASE-IOS step 7 names the guard test, and DECISIONS decision 3's wording matches `app.config.ts`'s error text — Rationale: accuracy.
- Rework 2 was docs only, and `eas.json` is unchanged since round 1 — Rationale: the plan keeps the build profiles out of scope (changes log, Rework 2).

## Outstanding (not findings)

- Manual criteria, pending human verification (changes log, Manual verification): listing voice and limits; privacy-label and data-safety answers against platform `DATA-MAP.md` (F-M2 touches this one); completeness of the VERIFY table; runbook facts against `DEPLOY.md`, `deploy.yml` and `infra/main.bicep`.
- The Android application id, the version code increment and the Play service account key placement belong to David and a follow-up slice (DECISIONS W10 decision 2, RELEASE-ANDROID Prerequisites).

## Validation Re-run (if performed)

- `npx jest --ci eas-submit app.config` in `apps/mobile` — pass (2 suites, 132 tests)
- `node scripts/secret-scan.mjs` — pass (962 files, 0 findings)
- `git diff --cached 313dd99 -- apps/mobile/eas.json` — the submit block only, unchanged since round 1
- `node scripts/check.mjs` was not re-run by the lead. Its DB steps share the compose postgres that other runs were using (the changes log, Rework 2), and round 2 changed docs only. The changes log records the `--keep-going` run green on every step (pytest 1863, mobile 1365).

Five checks, round 2. (1) Plan coverage: steps 1.1 to 4.3 and the added Rework 2 row are all `[x]` in the log, each with its file. (2) Research fidelity: HEAD equals the research commit 313dd99, so no citation has drifted. (3) Conventions: the docs ship with the change, and no secret or key is present. (4) Validation: green, with negative controls (a) to (d). The plain `check.mjs` failures were DB contention under `services/`, which this slice does not touch. (5) Scope: docs, config and one test. Nothing changed under `services/`, `scripts/spikes/` or `infra/`.

## Re-review 2

Every round-1 finding (RT1, RT4, RT6) is fixed and verified against the cited lines. The second team found one new major (RT13, F-M2) in `docs/STORE-METADATA.md`, a file round 1 did not flag, and one minor (RT19, F-m3).

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

- Round 1 cause: `docs/RELEASE-ANDROID.md` named only the application id as missing for an Android build. It left out the version code increment that Play needs for a second upload. Fixed in round 2.
- Round 2 cause: `docs/STORE-METADATA.md:131` states as settled a store data classification the record does not settle: workout sessions as fitness data. The task requires a VERIFY mark on exactly such facts.
- Same cause? No. They are different defects in different files, and round 1's is fixed. They share a class: a doc presents as complete or settled something that is not. Round 2's finding was reachable in round 1 but was not raised then. Both fixes are a few doc lines, with no config or code change.

## Follow-Up Work

### Deferred from scope (planned)

- The `android.package` wiring from `COTRAINING_ANDROID_PACKAGE`, and the Android `autoIncrement` — Source: plan Out of Scope, RELEASE-ANDROID Prerequisites
- Alerting rules, a PITR drill, the crash provider, a store character-limit test — Source: plan Out of Scope, runbook Open items

### Discovered during review (new)

- The PactBand StreakChip jest timeout under load (round 1), and DB-test contention on the shared compose postgres when several trees run `check.mjs` — Reason: changes log, Severity: Minor

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp10-runbook-release-config` (it reads this review log as its work list).
