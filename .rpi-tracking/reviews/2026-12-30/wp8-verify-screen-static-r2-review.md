<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp8-verify-screen-static-r2 | agent: review:wp8-verify-screen-static-r2 -->
# Review: wp8-verify-screen-static, re-review round 2 on main a961e6a

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp8-verify-screen-static-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp8-verify-screen-static-r2-research.md`
**Reviewed at commit:** a961e6a2d227784ce57d51bc89fb1ddd9f11a6b7 (slice staged and uncommitted, round 2 edits unstaged)
**Review date:** 2026-12-30

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The slice holds on the new main. The one blocking item of round 1's last review (F-M5, RT26: `node scripts/check.mjs` red on DB tests at the shared `ct_owner` role) is closed: my own re-run of `node scripts/check.mjs` in this worktree with the slice staged exited 0 (`check: all 18 steps ok (--fast)`, pytest 2197 passed, mobile jest 94/94 suites and 1489 tests). No integration defect with main's three new slices was found in the catalogues, fixtures, Settings or navigation. This round changed only `docs/DECISIONS.md` (one line, item 9) and tracking files; the copy Minors RT27 and RT28 are marked for David's read, not rewritten, as the task asked.

External repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp8-verify-screen-static-r2`, branch `run/wp8-verify-screen-static-r2`. Build and test commands from the worktree's `CLAUDE.md`. The rpi skills, `SKILLS.lock.json` and the platform scripts were read and run from the platform checkout. Ran unattended as the review lead; no Agent tool is available to this role, so the five checks were done in this context.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- None. Both team SUGGESTs were dismissed after a check against the file (Review team, RT1 and RT2).

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) picked; security dropped (score 0, no critical path)
Findings log: written

No member raised a BLOCK. The test lens ran and returned no findings, since team.lensFiles was empty: this round changed no test or source file. The lead covered the test angle by re-running the full chain (Validation Re-run). Every second-opinion claim was fact-checked against the tree. SO-A's claims hold: the diff from a961e6a touches no services, scripts, infra or packages path (`git diff a961e6a --stat -- services scripts infra packages` is empty), and the slice's W12b heading at `docs/DECISIONS.md:944` is distinct from main's at :899, :921 and :933. SO-B's two notes hold. The fidelity row cites `docs/DECISIONS.md:957` for the mark, which sits at :956 (item 9); the requirement is met either way. Both members' "not re-run" notes are now settled by the lead's own run of `check.mjs`.

- RT1 | SUGGEST | dismissed | - | af-reviewer | zero-context | docs/DECISIONS.md:950 | Decision 3 quotes the empty-state copy with a literal 2 or 3 but says the range is interpolated from SNAPS_PER_SESSION_MIN and MAX; show it as a template so the doc does not drift when the constants change
- RT2 | SUGGEST | dismissed | - | af-reviewer | zero-context | docs/DECISIONS.md:957 | necessity: Decision 10 mixes the decision with how its test controls were run in rework round 2; the run history belongs in the changes log, not the decision record
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:956 | necessity: Decision 9 names review-team ids RT27 and RT28, which mean nothing outside the run tracking directory; the text after them already says what each copy concern is
- RT4 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:957 | The round-2 mark for RT27 and RT28 is in the same item 9 line as the Danish-copy VERIFY; easy to miss, but accurate, and the copy is unchanged
- RT5 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-r2-changes.md:47 | The check and mobile pass results came from the implementer log; the lead re-ran check.mjs on this tree and it exited 0
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:956 | RT27 and RT28 are marked VERIFY for David and the copy is not rewritten, as asked; the text names the review ids, which a reader without the review log cannot resolve
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | .rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md:96 | The round-2 line records check.mjs passing on attempt 1 of 8 and the mobile steps passing; implementer claims, since confirmed by the lead re-run

Dismissals. RT1: item 3 was written and reviewed in round 1 and is unchanged this round; it names `features/pact/rules.ts` `SNAPS_PER_SESSION_MIN`/`MAX` as the source and quotes the text as rendered today (`rules.ts:7` and `:9` give 2 and 3), so the record is accurate and the task allows a change only for a defect. RT2: also round-1 text, unchanged this round; the file's own convention puts the round that settled a decision inside the decision (item 6 cites "rework round 2, F-M1", item 3 "reworded in rework round 2"), so this is house style, not a defect. RT3 and RT6 stand as notes: the item 9 sentence states both concerns in words after the ids, so the ids are a cross-reference, not the only content.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. (Confidence under 50 is omitted.)

- Round 1's review rows RT27 and RT28 cite `en.ts:416` and `:418`; on this tree the copy is at `apps/mobile/lib/i18n/en.ts:420` (`empty`) and `:422` (`missed_one`), and :416 to :418 are `title`, `lead` and `snaps`. The r2 plan already reads the right range (418 to 426), and the DECISIONS mark cites no line — Confidence: 60/100 — a stale citation in a closed log, not in the slice.
- The striped plate's look and VoiceOver phrasing at the largest text size — `apps/mobile/features/verify/SnapSet.tsx:60` — Confidence: 60/100 — carried from round 1; jest has no layout engine, so it is the device check (E8-6).

## Documented Deviations (not findings)

- The round-2 line omits research's parenthetical "(pytest ok, no XX000)" and follows the plan's Step 2.2 template — Rationale: the plan's step text is binding (changes log, Additional or Deviating Changes).
- RT29, RT33 and RT10 (code SUGGESTs from round 1) left as they are — Rationale: none is a defect and the task says change nothing unless it is one (plan Open Decisions).

## Outstanding (not findings)

- David reads the English and Danish verify copy, `verify.lead` and `verify.snaps.*` in `apps/mobile/lib/i18n/en.ts` and `da.ts`, including the round-2 mark for RT27 and RT28 (DECISIONS W12b item 9) — pending human verification; does not block a merge.
- Plate look and VoiceOver reading on a device (E8-6) — pending human verification.

## Validation Re-run (if performed)

- Five checks. Plan coverage: every step 1.1 to 3.4 is `[x]` in the changes log's Plan step status, each with its file or command. Research fidelity: research commit a961e6a equals HEAD, so no citation drift; spot-checked `docs/DECISIONS.md:899`, `:921`, `:933`, `:944` (the four W12b headings), `apps/mobile/lib/testing/fixtures.ts:148-159` (`snapSlot`), and `features/pact/rules.ts:7`, `:9`. Conventions: the mark uses the file's "VERIFY (David)" form on the slice's own item, keep-both layout intact. Scope: the unstaged diff against the staged slice is `docs/DECISIONS.md` (item 9 only) and the slice's changes log (one subsection); `git diff -- apps/` is empty.
- Integration: `git log a961e6a -- apps/mobile/features/verify apps/mobile/lib/i18n apps/mobile/lib/testing/fixtures.ts` shows main's 1b4e19d (recap) touched the catalogues but not the `verify` object; the slice's keys sit inside `verify` and `en: typeof da` would fail tsc on a mismatch. No Settings or navigation file is in the slice's staged list. No conflict marker in any staged file (grep exit 123, no match).
- `node scripts/check.mjs` (lead run, 09:21 to 09:31 UTC, slice staged) — pass, exit 0: `check: pytest ok` (2197 passed), `check: mobile lint ok`, `check: mobile typecheck ok`, `check: mobile test ok` (Test Suites 94 passed, Tests 1489 passed), web lint, typecheck, test, build ok, `check: all 18 steps ok (--fast)`. No XX000 and no `ct_owner` line. The mobile lint, typecheck and jest are the same commands the task asks to run alone; the implementer's standalone runs (eslint, tsc, jest exit 0, 94/94, 1489) agree with these.

## Follow-Up Work

### Deferred from scope (planned)

- A cotraining slice giving each DB-test run its own role name, or a lock on DB-test runs — Source: research Potential Next Research; it touches `services/` and `scripts/`, forbidden here.
- `components/PactBand.test.tsx:44` flake under full-suite load (first case, research) — Source: plan Out of Scope.
- The snap viewer, the 5-minute media URL, the proof read contract, re-proof and the live screen 17 — Source: DECISIONS W12b item 11.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
