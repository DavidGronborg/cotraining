<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: union-review:wp9-report-block-admin-r4 -->
# Review: wf-wave-wp9-report-block-admin-r4 union review (two slices: wp9-report-block-admin-r4, wp10-runbook-release-config-r4)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-report-block-admin-r4-plan.md` and `.rpi-tracking/plans/2026-12-29/wp10-runbook-release-config-r4-plan.md` (each in its slice worktree)
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-report-block-admin-r4-changes.md` and `.rpi-tracking/changes/2026-12-29/wp10-runbook-release-config-r4-changes.md` (each in its slice worktree)
**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-block-admin-r4-research.md` and `.rpi-tracking/research/2026-12-29/wp10-runbook-release-config-r4-research.md` (each in its slice worktree)
**Reviewed at commit:** 15ae3bd6383f59107d149eea39f456f2dcec6299 for both slices (the commit each research records, both slice HEADs and cotraining main today; every round sits on top, uncommitted)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

Union review of wave run wf-wave-wp9-report-block-admin-r4 in the registered external repository C:/dev/cotraining. Each slice is diffed with `git -C <slice worktree> diff 15ae3bd` (staged and unstaged, tracking directory left out). The integration worktree C:/dev/af-wt/w10d-union holds neither slice and receives only this log and the findings log. Both slice reviews read Complete, and both slice seals hold.

This wave is the pair that round 3's union review called clean, cut again from main 15ae3bd without the erasure slice. Main moved since round 3 only by `docs/spikes/S-2.md`, which neither slice touches. The two slices meet in two files, `apps/mobile/AGENTS.md` (merges clean) and `docs/DECISIONS.md` (one insertion conflict, resolved by keeping both blocks). wp10's store and runbook text still matches the report slice's tree. No integration defect stands. The two NOTEs are landing instructions.

Rules come from the slice worktrees' `CLAUDE.md` and `AGENTS.md` files (cotraining). I read the rpi skills and `SKILLS.lock.json` in the platform checkout: rpi-review 1.0.8 | 1e94c1dec59a and rpi-conventions 1.1.13 | 67c025802547. The project copy and the preloaded copy carry the same header, and both equal the lock. There was no Agent tool, so I ran the checks in this context.

## Findings

Reported findings carry confidence 80 or above. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- None.

## Integration checks

- **Base.** Both slice worktrees sit at 15ae3bd on branches `run/wp9-report-block-admin-r4` and `run/wp10-runbook-release-config-r4`. cotraining `main` is 15ae3bd. No slice needs a rebase over a moved main before the first lands.
- **Files both slices change.** Only `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`.
  - `apps/mobile/AGENTS.md`: wp9 adds rows at lines 24 to 28 and one line at 111; wp10 rewrites lines 34 and 54. `git merge-file` merges it clean.
  - `docs/DECISIONS.md`: each slice inserts its own `## W10 decisions` section after line 782, before `## David's decisions`. One insertion conflict. The headings name different slices, so no heading or item number collides (RT1).
- **wp10 text against the report slice.** `docs/STORE-METADATA.md:122, 134, 145, 155, 161, 184-185` and `docs/RUNBOOK.md:43, 74-75, 86-87` (wp10 tree) match wp9's tree: `report_review_hours` 24 and `admin_token_minutes` 15 (`services/api/cotraining/settings.py:167-168`), `COTRAINING_ADMIN_SUBJECTS` (`adapters/auth/config.py:26`), the `/v1/reports` and `/v1/admin/reports` routes (`packages/contracts/openapi.json:1999, 4017`), the hidden `/admin/reports` screen (`apps/mobile/app/admin/reports.tsx:1`), and the decision numbers wp10 cites (wp9 `docs/DECISIONS.md` W10 items 1 to 5, 7, 8, 10, 11, 13, 17 and 18). Neither slice's round 4 changed code, so round 3's union check of this pair still applies.
- **Tests that cross slices.** No test of either slice reads a file the other changes, except wp10's `apps/mobile/eas-submit.test.ts`, which reads `eas.json`; wp9 does not touch `eas.json`. wp9's `scripts/secret-scan.mjs` change is one additive allowlist entry for its own research log, so the merged scan can only find less than each slice's own scan.
- **Migrations.** main has 0001 to 0008, wp9 adds 0009 (down 0008), and wp10 adds none. One head after both land.
- **Landing order.** wp9's DECISIONS round 4 paragraph says it lands first. wp10 then rebases onto it and resolves the DECISIONS conflict by keeping both blocks byte for byte (RT1).
- **Declared sets.** STAGE-INPUT `declared` lists `docs/decisions.md` in lower case; the trees hold `docs/DECISIONS.md`. A record of the run, not a defect (RT2).
- **Slice seals.** From the platform checkout, `review-seal.mjs verify` prints `HOLDS review ee49f7cc5e72` (wp9-report-block-admin-r4) and `HOLDS review a41b7cb8df1b` (wp10-runbook-release-config-r4).
- **Secrets and A10.** No shared file adds a credential. Neither slice touches `infra/`, deploys, submits a build or calls a client endpoint. Landing either into cotraining main is an A10 action that David accepts.

## Review team

Posture: union
Lenses: none run; the union lead reviewed alone
Findings log: written

- RT1 | NOTE | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:782 | Both slices insert a W10 section at the same line; keep both blocks byte for byte on the second rebase, wp9 first, and run merge-slice; an integration-edit refusal there needs a no-code re-review
- RT2 | NOTE | confirmed | - | af-reviewer | lead | - | The wave declared docs/decisions.md in lower case; the trees hold DECISIONS.md, so the declared sets are a record of the run only

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings.

- The store metadata says a legal hold freezes a report's target. Evidence: `docs/STORE-METADATA.md:161` (wp10 tree) against wp9 `docs/DECISIONS.md:813`. Confidence: 60/100. wp9 says the erasure slice's integration round makes "On hold" freeze something, so today the hold freezes nothing. But nothing erases or expires yet either, and the line is unsubmitted store copy. The erasure integration round, which already edits these STORE-METADATA lines for round 3's union F-m1, can settle the wording.
- After keep-both, the wp10 heading follows wp9's last paragraph with no blank line between. Evidence: `docs/DECISIONS.md:818-819` of the scratch merge. Confidence: 55/100. CommonMark lets an ATX heading interrupt a paragraph, so it still renders as a heading. Adding a blank line is an edit that the seal may read as `integration-edit`, so leave it unless a re-review follows anyway.

## Documented Deviations (not findings)

- None at the union level. Each slice's round 4 changed one DECISIONS paragraph or item and no code, as its task asked.

## Outstanding (not findings)

- The slice reviews' open items. wp9-report-block-admin-r4: RT1 (a blocked person cannot report the blocker, a NOTE for David's landing decision) and two DECISIONS wording Minors. wp10-runbook-release-config-r4: F-m1 (RUNBOOK says S-2 "has not run").
- The erasure integration round (round 3's union F-C1, F-M1, F-m1 and F-m2) is cut from main after these two land. It is not part of this wave.
- Manual criteria pending David: wp10's VERIFY (David) table; wp9's device checks of screens 23 and 25 and the copy that awaits his and counsel's read.
- Landing is an A10 action on the client pipeline: each merge into cotraining main is David's to accept.

## Validation Re-run (if performed)

- `git merge-file` of `docs/DECISIONS.md` (base 15ae3bd, wp9 tree, wp10 tree; scratchpad copies only): one insertion conflict at line 783, wp9 lines 784 to 818 against wp10 lines 820 to 832. Keep both resolves it.
- `git merge-file` of `apps/mobile/AGENTS.md`: clean.
- `git rev-parse HEAD` in both slice worktrees and `main` in C:/dev/cotraining: 15ae3bd for all three.
- `node central/tools/review-seal.mjs verify` for both slices (platform checkout): HOLDS for each.
- Greps of the settings keys, the admin allow-list variable, the report and admin routes, the admin screen and the secret-scan diff: pass (the evidence cited above).
- `node scripts/check.mjs` was not rerun on a merged tree: the slices meet only in two docs files, and both slice reviews ran it green on their own trees (wp9 with `COTRAINING_REQUIRE_DB=1`).

## Follow-Up Work

### Deferred from scope (planned)

- The erasure integration round (round 3's union review), and wp9's follow-ups: the hosted `COTRAINING_ADMIN_SUBJECTS` wiring, admin queue paging, a rate limit on reports and the admin sign-in.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf). Land wp9-report-block-admin-r4 first, then wp10-runbook-release-config-r4 with the DECISIONS blocks kept byte for byte.
