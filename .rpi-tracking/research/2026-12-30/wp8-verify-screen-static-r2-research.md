<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp8-verify-screen-static-r2 | agent: research:wp8-verify-screen-static-r2 -->
# Research: wp8-verify-screen-static, re-review round 2 on the new main

**Commit:** a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7
**Branch:** run/wp8-verify-screen-static-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp8-verify-screen-static-r2)
**Date:** 2026-12-30

Round 1 of the partner's verify screen (screen 17, static form) was staged unchanged onto a main that gained `wp10-admin-metrics-crash` (1384c11), `wp10-metrics-analytics` (5147567) and `wp6-mobile-recap` (1b4e19d). The previous review was Blocked on one Major: `node scripts/check.mjs` exited 1 on DB tests at the shared `ct_owner` role while parallel slices ran theirs. This research confirms the slice on the new main, looks for integration defects, and decides what to change. The build commands come from the worktree's CLAUDE.md (`node scripts/check.mjs`, the apps/mobile eslint, tsc and jest).

## Scope and Success Criteria

- Scope: in is the 16 staged paths (4 new and 3 modified source files under `apps/mobile/features/verify`, the two catalogues, `lib/testing/fixtures.ts`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`, and the tracking files). Out is any change to the code, `services/`, `scripts/spikes/` and `infra/`; copy is not rewritten.
- Assumptions: the staged tree is exactly round 1 plus its rework (`git status` shows only staged `A`/`M` entries, no unstaged edit); main's new slices touch no verify file (`git log main -- apps/mobile/features/verify` ends at c1e5998 and a11y pass 1, both before this slice's base).
- Success criteria for this research:
  - `node scripts/check.mjs` exits 0 with the slice staged, and the mobile steps pass on their own.
  - No integration defect in a shared file: catalogues, fixtures, Settings or navigation.
  - The open copy Minors are routed to David's read without a rewrite.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-verify-screen-static --repo <worktree> --term SnapSet --term verify-screen-static --term snapAreaOf` returned 5 hits, all dispositioned: the pickaxe hit 1384c11 and the head-file and worktree-file hits are `wp10-admin-metrics-crash` research text that names this slice only as a sibling (related, not the same change); the branch hit `run/wp8-verify-screen-static` is this slice's own round-1 branch, tip ea24027, and `git ls-tree -r main` finds no `SnapSet` file (0), so the change is not on main. `git worktree list` shows only this round's worktree for the slice.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - the task rests on three claims, each confirmed today. (1) The slice is staged on a961e6a with main's three new slices: `git rev-parse HEAD` gives a961e6a and `git log -3` shows 1b4e19d, 5147567 and a961e6a. (2) The previous block was the environment: this round `node scripts/check.mjs` exited 0 in the same worktree with pytest ok (see Evidence). (3) The slice changes no services path: `git diff --cached --stat` lists none under `services/`, `scripts/`, `infra/` or `packages/`.

## Research Questions

- Does the staged slice integrate with main's new slices (recap, admin metrics, analytics) in shared files?
- Does `node scripts/check.mjs` exit 0 now, and do the mobile steps pass on their own?
- Is any of the open copy Minors (RT27, RT28) a defect to change, or a mark for David's read?
- Does anything in the slice need a change this round?

## Selected Approach

Confirm the slice as it stands: change no code, no copy and no test. Record round 2 in one line in the changes log and add one DECISIONS line marking the English empty and missed copy for David's read, both by the implement stage (this role has no write path to either file).

**Rationale:** The one blocking Major (RT26) was a concurrent-DB-run collision, not a defect: it did not recur, and `check.mjs` exited 0 on the first attempt this round with the slice staged. The code Majors RT1 to RT4 were fixed and verified in the previous round. No integration defect exists in a shared file (below). Copy is not to be rewritten, and DECISIONS item 9 already routes the Danish copy to David, so the two English copy Minors need only a mark beside it.

**Pattern reference:** `docs/DECISIONS.md:944-956` (the slice's W12b section, item 9 is the "VERIFY (David)" copy mark); main's own sections at `docs/DECISIONS.md:899`, `:921`, `:933` show the keep-both layout.

**Implementation impact (preview, not a plan):**

- `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md`: one line for round 2 (text under Open Decisions).
- `docs/DECISIONS.md`: extend item 9 of the slice's section with the English copy of `verify.snaps.empty` and `verify.snaps.missed` (RT27, RT28). No code change.

## Evidence

### Codebase

- `git status --short` in the worktree — 16 staged entries (`A` or `M`), none unstaged or untracked; no path under `services/`, `scripts/`, `infra/`, `packages/`.
- `apps/mobile/lib/i18n/en.ts:414-436` and the matching `da.ts` block — the slice's `verify.snaps` keys sit inside the existing `verify` object; `en` is typed `typeof da` (`en.ts:415` area), so a missing or extra key fails `tsc`, which exits 0. Main's recap keys (`recap.share*`) live under `recap`, a different object: no key collision. `catalogues.test.ts` passes in the 94-suite jest run.
- `apps/mobile/lib/testing/fixtures.ts:148-159` — `SyntheticSnapSlot` and `snapSlot()` are appended after `session()` and before `memberPlan()`; main's three new slices changed no fixture function here (the staging applied with no conflict), and the fixtures file imports no feature module.
- `docs/DECISIONS.md:899`, `:921`, `:933`, `:944` — the four W12b sections in order, this slice's last (keep-both, no merge markers); `grep` for conflict markers in staged files finds none.
- `apps/mobile/features/verify/VerifyScreen.tsx` — the screen route and navigation are unchanged by the slice; main's recap slice added `/recap/[week]` and `RecapLink` (DECISIONS:935), which share no file with verify. The slice touches no Settings or navigation file: the staged list has none.
- `git log main -3 -- apps/mobile/features/verify` — c1e5998, 6eba251, bc9880e, all before the slice base: main did not change the verify directory, so the 7 staged verify files cannot clash.
- Review log `.rpi-tracking/reviews/2026-12-30/wp8-verify-screen-static-review.md` ("Overall Status", F-M5 and the Failure analysis) — Blocked on the environment only; RT27 (`en.ts:416`) and RT28 (`en.ts:418`) are SUGGEST copy questions for David; RT29, RT33 and RT10 are code SUGGESTs the implementer may leave, as the review's option status allows.

Commands run today (verbatim result):

- `npm ci` and `uv sync` in the worktree — completed, no lockfile change.
- `npx eslint . --max-warnings 0` (apps/mobile) — exit 0.
- `npx tsc --noEmit -p tsconfig.json` (apps/mobile) — exit 0.
- `npx jest --ci` (apps/mobile), attempt 1 — 93 suites passed, 1 failed (`components/PactBand.test.tsx:44`), 1488 of 1489 tests. This file is not in the slice and main's recap work did not touch it. Run alone, the file passes (42/42); a second full run: `Test Suites: 94 passed, 94 total`, `Tests: 1489 passed, 1489 total`. Recorded as a one-off timing flake under load, first case; not fixed, since the slice does not own it.
- `node scripts/check.mjs`, attempt 1 of the up-to-8 allowed — exit 0, `check: pytest ok (375213 ms)`, `check: mobile lint ok`, `check: mobile typecheck ok`, `check: mobile test ok`, `check: all 18 steps ok (--fast)`. No XX000 and no `ct_owner` line in the output. No further attempt was needed.

### External

- None.

### Conventions Observed

- Keep-both DECISIONS sections per slice, newest last before "David's decisions" — `docs/DECISIONS.md:899-956`.
- A VERIFY (David) mark for drafted copy, not a rewrite — `docs/DECISIONS.md` item 9 of the slice's section.
- Catalogue parity enforced by type (`en: typeof da`) and `catalogues.test.ts` — `apps/mobile/lib/i18n/en.ts:415`.

## Alternatives Evaluated

### Alternative A: Rewrite the English empty and missed copy now

- Summary: soften "ended with 0" (RT27) and "The session still counts: you decide" (RT28).
- Pros: removes two possible misreadings.
- Cons: the task forbids rewriting copy; it touches both catalogues and tests that assert the strings.
- Rejected because: the task says to mark open copy Minors for David's read only, and copy is David's call (DECISIONS item 9).

### Alternative B: Take the necessity and scanner Minors (RT29, RT33, RT10)

- Summary: harden the source-guard scanner, drop the test-only `slots` argument of `snapAreaOf`.
- Pros: tidier code.
- Cons: re-opens a reviewed and sealed-pending tree; RT29 fails closed and no scanned file has the quote today (`SnapSet.test.tsx:203`).
- Rejected because: the task says change nothing unless it is a defect, and none of these is.

## Open Decisions for the User

- None blocking. Recommendation for David's read (a mark, no change now): the English `verify.snaps.empty` ("A session gets {{min}} or {{max}} at random; {{name}} ended with {{count}}", `en.ts:420`; RT27) and `verify.snaps.missed` / `missedOwn` ("The session still counts: you decide", RT28), beside item 9's Danish read.
- Text for the implement stage, DECISIONS item 9 append: ` **VERIFY (David), round 2 (RT27, RT28):** the English empty-state copy names the pact's random range and "ended with 0", which a manual owner may read as a failure; and "The session still counts: you decide" may read as a contradiction. Both are marked for your read; neither was rewritten.`
- The round-2 line for the changes log: `Round 2 (re-review on main a961e6a, which gained wp10-admin-metrics-crash, wp10-metrics-analytics and wp6-mobile-recap): no defect and no code change; node scripts/check.mjs exit 0 on attempt 1 of 8 (pytest ok, no XX000); apps/mobile eslint, tsc and jest 94/94 suites, 1489 tests pass; RT27 and RT28 marked for David's read in DECISIONS item 9.`

## Potential Next Research

- A cotraining slice giving each test run its own DB role name, or a lock on DB-test runs — Reason: the `ct_owner` collision blocked this slice's previous round and a parallel wave can recur. Reference: review "Discovered during review (new)".
- `components/PactBand.test.tsx:44` flake under full-suite load — Reason: failed once in a full jest run, passes alone and on rerun (first case). Reference: this file, jest attempt 1 above.
- The plate look and VoiceOver reading on a device (E8-6) — Reason: jest has no layout engine. Reference: review "Lower-confidence notes".
