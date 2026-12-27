<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp6-streak-recap-mobile-r2 | agent: review:wp6-streak-recap-mobile-r2 -->
# Review: wp6-streak-recap-mobile, rework round 2 (integrated tree)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-streak-recap-mobile-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-27/wp6-streak-recap-mobile-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp6-streak-recap-mobile-r2-research.md`
**Reviewed at commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 with the slice staged, uncommitted, in worktree C:/dev/af-wt/wp6-streak-recap-mobile-r2
**Review date:** 2026-12-27

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

The hand merge onto main (wp5-rescue-mobile, bc9880e) keeps both sides once. Union F-m1 (one mirror of the rescue window) and F-m2 (the recap counts verified plus rescued against the target) are done as planned and recorded as item 13 of the W8 wp6-streak-recap-mobile decisions. `node scripts/check.mjs` exits 0 in this review's own run, and the NC3 control I re-ran fails and then passes again once restored. The three minor findings are left for a later slice. None of them blocks landing.

Repository rules read: the worktree's `CLAUDE.md` (the verification command), `apps/mobile/AGENTS.md`, and `docs/DECISIONS.md` (the W8 sections). Skill texts read in the platform: rpi-review `v1.0.8 | 1e94c1dec59a` and rpi-conventions `v1.1.13 | 67c025802547`. Both equal SKILLS.lock.json, and the preloaded rpi-conventions copy carries the same header.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** A failed week reads "The streak ended this week" even when no streak existed before it, for example a pact's first week or a week after an earlier failure — `apps/mobile/features/recap/view.ts:40` — Confidence: 80/100
  - Why: zero-context reviewer (its citation `view.ts:567` was a diff offset; the code is `streakChange`, view.ts:38-40). `streakChange` maps every status other than succeeded to ended, and the recap carries only the streak after the week. This is round 1 code that round 1's review did not raise. The task this round names only F-m1 and F-m2.
  - Recommended action: a later slice gives a neutral line when nothing shows that a streak existed, or the API carries the streak before the week.
- **F-m2 (RT4):** No screen test renders the target-null branch (`recap.counted_one` / `counted_other`, renamed this round), the partner's forfeit line, or the not-closed state in English — `apps/mobile/features/recap/RecapScreen.test.tsx:141` — Confidence: 85/100
  - Why: zero-context reviewer, checked by grep. No recap test has a member with `target: null`, and `forfeitPartner` is covered only in `view.test.ts`. The catalogue test still proves that both keys exist in both languages.
  - Recommended action: add one screen case with a member whose target is null and a forfeit owed by the partner.
- **F-m3 (RT15):** Decision 13 says mobile jest was green before any edit, but the changes log records 1269/1271 on that run, with two failures that passed when rerun alone — `docs/DECISIONS.md:659` — Confidence: 90/100
  - Why: lead, check 3 (docs ship with the code and must say what happened). Changes log §Validation Phase 1 records the two failures (`components/PactBand.test.tsx`, `features/rescue/RescueScreen.test.tsx`). The record should say that they were load failures that passed when rerun alone. The same sentence's "nothing needed fixing" is scoped to the merge only by context (RT9).
  - Recommended action: in a later edit of that section, reword the sentence to "green, with two load failures that passed when rerun alone".

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed), so the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 145.5, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Several zero-context citations were diff offsets (view.ts:567, RecapScreen.tsx:361, en.ts:796, DECISIONS.md:910) and are corrected below to the file lines they meant. No member raised a BLOCK. The fidelity check raised no findings and met all 8 requirements, which I re-checked at their cited lines.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/view.ts:40 | A failed week reads as the streak ended even when no streak existed before it, such as a first week or a week after an earlier failure
- RT2 | SUGGEST | dismissed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.tsx:105 | Endless loading when there is no pact; dismissed, the hasPact guard reads the same pacts query and removes the route whenever the pact is null
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/view.ts:39 | A succeeded recap with a null streak reads reached 0 weeks, untested; the same as round 1 RT5 and RT18
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.test.tsx:141 | No screen test renders the target-null counted keys, the partner forfeit line or the not-closed state in English
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.tsx:119 | The not-closed state offers no action besides the header back, a dead end on a cold deep link with no back stack
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/view.ts:66 | With me not yet loaded every line is the partner, so both members render as partner; transient under the signed-in guard
- RT7 | NOTE | dismissed | - | af-reviewer | zero-context | apps/mobile/lib/i18n/en.ts:47 | Bare weeks number in the chip label; dismissed, TodayStreak passes weeks already formatted through the pact.weeks plural key
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/features/recap/RecapScreen.test.tsx:138 | The no-amount check matches whole text nodes only, a coarse guard rather than proof of E6-4
- RT9 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:659 | Decision 13 says nothing needed fixing and then lists two code changes; the clause is scoped to the merge only by context
- RT10 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/features/recap/RecapScreen.test.tsx:121 | The failed-week screen case never checks the counted line of a member below target with no rescue
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/api/stats.ts:94 | An absent rescued field reads as 0 because the generated client types it optional; a safe fallback
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/recap/view.ts:69 | Counted equals verified plus rescued, the same sum as weekProgress and week close in tick.py, with no double count
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/streak/rules.test.ts:19 | The streak drift test now covers only the risk hours; the rescue window row lives once in the rescue rules test
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/i18n/en.ts:58 | The counted copy no longer says verified; the catalogue test covering the rename ran green in this review's check
- RT15 | SUGGEST | confirmed | - | af-reviewer | lead | docs/DECISIONS.md:659 | Decision 13 says jest was green before any edit, while the changes log records two load failures on that run that passed when rerun alone

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The changes log reports no removed test lines against main for the four merged test files. My own grep of removed `it(` or `describe(` lines in the staged diff also found none. That contradicts the log's "two, each replaced in place", which may count renamed titles that the grep does not show as a removal — `apps/mobile/features/today/TodayScreen.test.tsx:137` — Confidence: 55/100 — no test is missing either way, since the 1271 count matches the orchestrator's.

## Documented Deviations (not findings)

- NC1 was edited in `components/PactBand.tsx`, where `STREAK_STATES` is declared, and not in `lib/api/stats.ts`. Rationale: the constant lives there (changes log §Additional or Deviating Changes).
- NC4c appended an import of `Modal` and did not render it. Rationale: the modal guard is a source scan of imports.
- `features/streak/rules.test.ts` keeps `it.each` with a single row. Rationale: the shape of the existing drift-test pattern.
- `features/streak/view.ts` names the rescue mirror in an added header sentence. Rationale: line width.

## Outstanding (not findings)

- The English "N of M approved" beside "1 rescued" and "0 missed" on screen 20 — from changes log §Manual verification (pending human).
- The Danish native read of the recap block (UX-SPEC 11) — from changes log §Manual verification (pending human).
- Landing on the cotraining main is David's A10 action. The union-review seal for this round comes from its own stage.

## Validation Re-run (if performed)

- `node scripts/check.mjs` in the worktree with the slice staged — pass: all 18 steps ok, pytest 1627 passed and 208 skipped with no SQLSTATE XX000, mobile jest 80 suites and 1271/1271, lint, typecheck and contracts ok.
- NC3, a temporary edit of `counted` to verified only in `features/recap/view.ts`, then `npx jest features/recap` — 3 failed of 35. Restored with `git checkout --`; `git diff --stat` empty; rerun 35/35 pass.
- Merge scans by reading: one `hasPact` guard holds `rescue/[session]`, `streak` and `recap/[week]` once each (`apps/mobile/app/_layout.tsx:44-52`). The camera-live route list has `/rescue/synthetic-1`, `/recap/synthetic-1` and `/streak` (`components/CameraLivePill.routes.test.tsx:210-213`). Both Plan week blocks are present (`PlanScreen.test.tsx:686`, `:800`). `RecapLink` sits above `WeekProgress` with rescues (`TodayScreen.tsx:109-110`). No conflict marker in `apps/mobile` or `docs/DECISIONS.md`.
- F-m1: `RESCUE_WINDOW_HOURS =` is declared only in `features/rescue/rules.ts:11`. F-m2: there is no `recap.verified` key left. Nothing changed in `services`, `packages`, `infra` or `apps/web`.

Five checks: plan coverage — every step `[x]` with a matching file. Research fidelity — I spot-checked the `verdict.ts:142-153`, `rescue/rules.ts:11`, `tick.py` week close and `stats.ts:93-96` citations, which resolve at the reviewed commit (it equals the research commit). Conventions — one mirror per setting with a drift test, copy by interpolation, AGENTS rows updated. Validation — green. Scope — `apps/mobile` and the wp6 DECISIONS section only.

## Follow-Up Work

### Deferred from scope (planned)

- Round 1's other minor findings, the pact profile's placeholder band and an API deadline field for exact at-risk hours — Source: plan §Out of Scope.

### Discovered during review (new)

- A neutral streak-change line when no streak existed before a failed week (F-m1) — Reason: misleading copy, Severity: minor.
- A recap screen case for a target-null member and a partner-owed forfeit (F-m2) — Reason: test gap on renamed keys, Severity: minor.
- Reword decision 13 on the pre-edit jest run (F-m3) — Reason: record accuracy, Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
