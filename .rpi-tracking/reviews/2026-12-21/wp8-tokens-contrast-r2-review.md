<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: review:wp8-tokens-contrast-r2 -->
# Review: wp8-tokens-contrast round 2 (re-verification on the rebased tree)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp8-tokens-contrast-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp8-tokens-contrast-r2-research.md`
**Reviewed at commit:** 72a7a558eab5c85d6494f49e8ddbb0c4b6ddda17 (branch run/wp8-tokens-contrast-r2, repo cotraining, worktree C:/dev/af-wt/wp8-tokens-contrast-r2)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Round 2 changed no source, test or doc file: the diff from base 72a7a55 holds only the three r2 tracking artefacts, which is what the task asked for. The task's premise that the branch was already rebased did not hold (the branch sits on merge-base 017fc39; main is now bc6af4e, four hosting and docs commits on). The changes log records that as a deviation, and the implementer was right not to rebase: history belongs to the main session (rpi-conventions, Merging a reviewed slice, step 3). To close the gap the fidelity check and both second opinions raised, I checked the rebased tree myself in a throwaway clone (Validation Re-run, below). It passes, and it differs from the tested tree only in main's four files, none of which is a slice file.

The external repository has its own CLAUDE.md, so the verification command came from it and from the task (`node scripts/check.mjs`), not from the platform's chain.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT5):** The changes log names main's tip as 7cc5d2b. Main is now bc6af4e, because 7cc5d2b was amended in place (`git reflog show main`: main@{0} is "commit (amend)" of the same DEPLOY.md subject). The changed-file set (DEPLOY.md, infra/main.bicep, hosting-setup.ps1, secret-scan.mjs) is unchanged and still disjoint from the slice. — `.rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:31` — Confidence: 95/100
  - Why: check #2 (premise drift); the log is a record and its hash is stale, though no conclusion rests on the hash.
  - Recommended action: none needed for the merge; the integrator should rebase onto bc6af4e (or main's tip at merge time), not 7cc5d2b.

## Review team

Posture: team
Zero-context reviewer: ran (team.files carried no source path, so it had nothing to review and returned no findings)
Fidelity: partial (af-crosscheck, implementer opus (assumed); requirement 1 unmet only because the tree was not rebased, re-verified by the lead below)
Second opinion A: ran
Second opinion B: ran
Lenses: test score 0 pinned always (ran, no findings: no source or test file changed); security dropped (no critical path)
Findings log: written

Fact-check notes. RT1, RT4 and RT8 are one claim: the green check.mjs ran on base 017fc39, not on main's tip. The fact holds, but as a rework finding it does not: rebasing is the integrator's merge step 3, which the plan put out of scope and which the implementer is forbidden to do, and the rerun the three members asked for is now done. In a scratch clone I rebased 72a7a55 onto bc6af4e: the slice files are byte-identical to the tested tree, the tree differs from it only in main's four files, and the four check steps that read those files pass on it (Validation Re-run). The rest of check.mjs (uv, pytest, contracts, mobile lint, typecheck, test) reads only files main did not touch, and passes on the tested tree in my own rerun. So these rows are dismissed. RT4 also says 5 commits behind; the count is 4 (be468b5, e699fb8, 567aebb, bc6af4e). RT6 is confirmed and resolved: main's secret-scan.mjs (one allowlist value changed) reports 153 files, 0 findings on the rebased tree.

- RT1 | REQUEST_CHANGES | dismissed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:12 | The tree is not rebased, so the green check.mjs run was on base 017fc39 and not on main's tip. Rebase, then rerun node scripts/check.mjs before the fast-forward.
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:29 | The log cites main as 7cc5d2b and the DEPLOY.md commit hash differs. In the worktree main is bc6af4e. The four-commit count and the disjoint file sets still hold.
- RT3 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:80 | The on-device look at the Duo palette stays open. Round 2 cannot clear it without a device.
- RT4 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-a | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:95 | The check.mjs pass is on the unrebased base 017fc39. The task asked for a rebased tree, and the branch still sits 5 commits behind main. A rebase plus a rerun of check.mjs is still owed before the fast-forward.
- RT5 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:31 | The log records main at 7cc5d2bc with four later commits. Main is now bc6af4e, so the recorded tip is stale. The changed-file set is the same four paths and is still disjoint from the slice.
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:41 | Main edited scripts/secret-scan.mjs (an allowlist value). The recorded 153 files with 0 findings came from the older scan script. Rerun the scan after the rebase.
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:47 | The transcription comparison (110 entries, 0 mismatches) rests on a scratchpad script that is not kept in either repository, so a reader cannot re-run it (see carried-forward RT17).
- RT8 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:30 | check.mjs passed on base 017fc39 plus the slice, not on main tip 7cc5d2b. The slice files do not overlap main, so the risk is low, but the check must be rerun after the rebase before the fast-forward.
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:48 | The transcription cross-check comes from a scratchpad script that is not kept in the repo. The result cannot be reproduced, and the round-1 follow-up RT17 (a CI diff against the platform CSS) stays open.
- RT10 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | .rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md:12 | The task text says main moved by two commits. The log records four, all disjoint from the slice files, and documents this as a deviation.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: surfaced for the record, not filed as findings.

- The transcription result (110 compared, 0 mismatches) rests on a script nobody kept. I spot-checked ink, partner and danger-solid in both themes against tokens.take.css and tokens.base.css and all six match, which supports the claim but does not reproduce it. — `apps/mobile/lib/tokens/source.ts:96` — Confidence: 70/100 — the full comparison is the implementer's word plus a partial spot-check.

## Documented Deviations (not findings)

- Main moved after research (four commits, now bc6af4e), so the plan's Step 1.1 success criterion (merge-base equals main's tip) failed. Its stop condition (main touches a slice file) did not apply, and the implementer continued without rebasing. — Rationale: the main session owns history (changes log, Additional or Deviating Changes).
- The transcription script was written fresh in the implementer's scratchpad, with a block-boundary bug fixed before the counted run, and a negative control that went red. — Rationale: plan Step 3.1 keeps it out of both repositories.

## Outstanding (not findings)

Round-1 review Outstanding items, after this round:

- Value-for-value transcription against tokens.base.css and tokens.take.css: cleared (110 compared, 0 mismatches, negative control red; my spot-check of six values agrees).
- Secret scan rerun after commit: cleared. It passed on the committed tree (153 files, 0 findings), and again with main's scanner on the rebased tree.
- David looks at the home screen in the Duo palette on a dev build: still open, needs a device, owner David. From the changes log, Manual verification (pending human).

## Validation Re-run (if performed)

- `node scripts/check.mjs` in the worktree at 72a7a55: pass, exit 0, "all 14 steps ok (--fast)"; pytest 133 passed; contracts current; mobile lint, typecheck ok; mobile test 10 suites, 170 tests passed, including the contrast and theme suites. The worktree status afterwards showed only the three untracked r2 tracking files.
- Rebased tree: a throwaway clone of C:/dev/cotraining in the reviewer's session scratchpad, with 72a7a55 rebased onto bc6af4e (local to the clone; nothing pushed, nothing written to the cotraining repository or this worktree). `git diff --name-only 72a7a558 HEAD` there lists only docs/DEPLOY.md, infra/main.bicep, scripts/hosting-setup.ps1, scripts/secret-scan.mjs. On that tree: `node scripts/secret-scan.mjs` exit 0 (153 files, 0 findings); `node --test scripts/*.test.mjs` exit 0 (19 tests passed); `node infra/verify.mjs --self-test` exit 0; `node infra/verify.mjs` exit 0. These are the steps that read main's changed files; every other step reads only files identical to the tested tree.

## Follow-Up Work

### Deferred from scope (planned)

- RT1, RT6, RT7, RT8 of round 1 (minor test hardening), RT5/RT13 (dark danger-solid and success-solid on the dark page, which must be fixed before dark mode ships), RT14/RT16 (trim unused token exports, an option), RT17 (a CI diff of the tokens against the platform CSS). — Source: plan, Out of Scope; carried forward from the round-1 review.

### Discovered during review (new)

- At merge: rebase onto main's tip at that time (bc6af4e today), then run `merge-slice.mjs`; the seal should report the slice files as holding, since main touches none of them. — Reason: the task said the tree was rebased and it is not, Severity: note.

## Iteration Path

- ✅ Complete → review done. The user may proceed with commit and merge, but first clears the one item under "Outstanding": David's look at the dev build on a device. Rebase onto main is the integrator's merge step 3.
