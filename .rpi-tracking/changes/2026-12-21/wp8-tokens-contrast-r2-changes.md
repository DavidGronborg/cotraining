<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: implement:wp8-tokens-contrast-r2 -->
# Changes: wp8-tokens-contrast round 2 (re-verification on the rebased tree)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp8-tokens-contrast-r2-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended wf-wave stage; no pause requested)

## Summary

Round 2 changed nothing outside this log. No source, test, AGENTS.md or DECISIONS edit was needed: the round-1 work (commit 72a7a55) passes `node scripts/check.mjs` (exit 0, all 14 steps ok, 10 mobile suites including `lib/theme.test.ts`, 170 tests, 0 failures). The OKLCH transcription in `apps/mobile/lib/tokens/source.ts` matches the platform CSS value for value (110 entries, 0 mismatches), and the secret scan reads the committed slice files. That clears two of the three items in the round-1 review's Outstanding section. The third, David's look at a dev build, needs a device and stays open. One premise drifted after research: main has moved on by four more commits (be468b5..7cc5d2b) since the branch's base 017fc39, so the branch is no longer on main's tip. None of the four touches a slice file (see Additional or Deviating Changes). The main session owns the rebase, so I did not rebase.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md`: this log, the only file round 2 writes.

### Modified

- None. Nothing changed in `apps/mobile/lib/tokens/`, `apps/mobile/lib/theme.ts`, `apps/mobile/lib/theme.test.ts`, `apps/mobile/AGENTS.md` or `docs/DECISIONS.md`.

### Removed

- None.

## Validation

### Phase 1: Re-verify the premise

- `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 rev-parse HEAD main`: HEAD 72a7a558, main 7cc5d2bc.
- `git merge-base main HEAD`: 017fc399. **Differs from main's tip**: main moved after research (see Additional or Deviating Changes).
- `git log --oneline 017fc39..main`: be468b5 (infra: Key Vault Secrets User role id), e699fb8 and 567aebb (hosting-setup.ps1), 7cc5d2b (DEPLOY.md OIDC subject forms).
- `git diff --name-only 017fc39 main`: `docs/DEPLOY.md`, `infra/main.bicep`, `scripts/hosting-setup.ps1`, `scripts/secret-scan.mjs`. No slice file.
- `git diff --name-only main...HEAD` outside `.rpi-tracking/`: exactly the slice paths (`apps/mobile/AGENTS.md`, `apps/mobile/lib/theme.ts`, `apps/mobile/lib/theme.test.ts`, `apps/mobile/lib/tokens/{contrast,index,oklch,oklch.test,source,tokens.contrast.test,tokens.test}.ts`, `docs/DECISIONS.md`). Disjoint from main's four files. Pass.
- `git status --short`: only the untracked r2 research and plan under `.rpi-tracking/`. No tracked file modified. Pass.

### Phase 2: Run the binding check

- `npm ci`: skipped. `node_modules` was already installed by the research run in this worktree and the lockfiles are unchanged (`git diff HEAD` empty).
- `node scripts/check.mjs` (worktree, log at `C:/dev/af-wt/check-wp8r2-impl.log`): **pass, exit 0**. "check: all 14 steps ok (--fast)". Secret scan 153 files, 0 findings; ruff, ruff format, mypy ok; pytest 133 passed; scan clean; contracts current; mobile lint, typecheck ok; mobile test: 10 suites passed of 10, 170 tests passed of 170.
- `npx jest --listTests` (apps/mobile, read-only): the 10 suites include `lib/theme.test.ts`, `lib/tokens/tokens.contrast.test.ts`, `lib/tokens/tokens.test.ts` and `lib/tokens/oklch.test.ts`, so the contrast test is part of the green run.
- `git ls-files apps/mobile/lib/tokens`: all 7 token files are tracked, so the secret scan (tracked and staged files) read them in the run above. Pass.

### Phase 3: Clear the transcription item

- `node <scratchpad>/xcheck.mjs <worktree>/apps/mobile/lib/tokens/source.ts <platform>/delivery/cotraining/prototypes/duo/tokens.base.css <platform>/.../tokens.take.css`: **pass**. "tokens light=55 dark=55; compared=110 mismatches=0 missing=0". Tolerance 1e-9 on L, C, h and alpha (alpha 1 when omitted; hue ignored only when both chromas are 0). The script folds `\r\n`, resolves `var(--neutral-N)`, `var(--brand-N)`, `var(--hue-brand)` and `light-dark()`, and lives in the session scratchpad, never in the worktree or the platform repository.
- Negative control: the same script run against a scratchpad copy of `source.ts` with light `ink` chroma changed from 0.02 to 0.021 printed `MISMATCH light ink` and exited 1, so the comparison would catch a mistranscribed value.

### Phase 5: Project-wide validation

- `node scripts/check.mjs`: pass (Phase 2 run; nothing outside `.rpi-tracking/` changed since).
- `git diff --name-only HEAD -- . ':!.rpi-tracking'`: empty. Pass.
- `git status --short`: only `.rpi-tracking/` paths (the r2 research, plan and this log).

### Manual verification (pending human)

- David looks at the home screen in the Duo palette on a dev build. How to verify: open the app on a device (the pending TestFlight build) and compare it with the Duo prototype. Status: **pending human verification**. Owner: David. A device is needed, so round 2 cannot clear it.

### Round-1 review Outstanding: dispositions

| Item | Disposition | Evidence |
|---|---|---|
| 1. Value-for-value transcription against tokens.base.css and tokens.take.css | **Cleared** | Phase 3: 110 entries compared, 0 mismatches, 0 missing; the negative control goes red |
| 2. David's look at a dev build | **Open**: needs a device, owner David | Manual verification above |
| 3. Secret-scan rerun after commit | **Cleared** | Phase 2: the slice is committed (72a7a55), the token files are tracked, and the secret-scan step passed (153 files, 0 findings) |

### Carried forward unchanged (Follow-Up Work, not this round)

- RT1, RT6, RT7, RT8 (minor test hardening: pin `clippedTokens`, widen the contrast.md cross-check, a red control on a ui row and a dark row).
- RT5/RT13 dark status pairs (dark danger-solid 2.77:1, success-solid 3.20:1 on the dark page), which must be fixed before dark mode ships.
- RT14, RT16 (trim unused token exports), an option rather than a defect.
- RT17 (a CI diff of the tokens against the platform CSS; today's comparison is a one-off script).

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | No slice file in main's newer commits. The merge-base is 017fc39 and main's tip is 7cc5d2b, so main moved; see Additional or Deviating Changes |
| Step 1.2 | `[x]` | Worktree clean apart from the untracked r2 tracking files |
| Step 2.1 | `[x]` | check.mjs exit 0, 14 steps, 10 suites and 170 tests incl. `lib/theme.test.ts`; `npm ci` skipped (node_modules present, lockfile unchanged) |
| Step 2.2 | `[x]` | Secret scan ok on the committed tree; token files tracked |
| Step 3.1 | `[x]` | 110 compared, 0 mismatches; negative control red |
| Step 4.1 | `[x]` | This log |
| Step 5.1 | `[x]` | Diff outside `.rpi-tracking/` empty |
| Step 5.2 | `[x]` | No minor issues to fix |
| Step 5.3 | `[x]` | Nothing beyond minor: check green, no main commit touches a slice file, no transcription mismatch |

## Additional or Deviating Changes

- Main moved after research. Research recorded main at 017fc39 with the merge-base equal to main's tip. At implement time main is at 7cc5d2b, four commits further on: be468b5, e699fb8, 567aebb, 7cc5d2b. They touch `docs/DEPLOY.md`, `infra/main.bicep`, `scripts/hosting-setup.ps1` and `scripts/secret-scan.mjs` (one allowlist value: the corrected Key Vault Secrets User role id, matching the bicep fix). None is a slice file.
  - Reason: the plan's Step 1.1 success criterion ("the merge-base equals `git rev-parse main`") no longer holds. Its stop condition ("main moved and touches a slice file") does not apply, because the file sets are disjoint. So I continued and did not rebase: the main session owns history.
  - Consequence: the green check.mjs run is on the branch's own base 017fc39 plus the slice, not yet on 7cc5d2b. The two file sets are disjoint and the slice touches neither `infra/` nor `scripts/`, so rebasing should leave every slice file byte for byte as it is (the seal would read "holds"). Recommendation for the main session: rebase onto main (merge step 3) and rerun `node scripts/check.mjs` on the rebased tree before the fast-forward.
  - Trace: Step 1.1.
- Comparison script written fresh. The plan names `<scratchpad>/xcheck.mjs`. I wrote it in this session's scratchpad and fixed a block-boundary bug in it (it first read past `colorSource` into the motion exports) before the counted run. Read-only; nothing in the worktree or the platform repository.
  - Trace: Step 3.1.

## Blockers

None.

## Release Summary

Round 2 wrote one file, this changes log, and changed no source. The round-1 slice (OKLCH tokens, sRGB derivation, WCAG AA contrast test) still passes the fast check. Its transcription matches the platform CSS exactly, and the secret scan covers its committed files. Before the fast-forward, the operator should note that main is now 7cc5d2b, four disjoint hosting and docs commits past this branch's base: rebase, then rerun `node scripts/check.mjs`. Still open: David's on-device look at the Duo palette, and the carried-forward minor findings (RT1, RT6, RT7, RT8) plus dark status pairs (RT5/RT13), which must be fixed before dark mode ships. No deployment, migration or schema change.
