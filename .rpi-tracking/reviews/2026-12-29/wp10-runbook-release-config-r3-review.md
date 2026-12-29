<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: review:wp10-runbook-release-config-r3 -->
# Review: wp10-runbook-release-config rework round 3 (union review F-M1, F-m1)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp10-runbook-release-config-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp10-runbook-release-config-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp10-runbook-release-config-r3-research.md`
**Reviewed at commit:** 94c463362d05d55a3d019372e365e1318696575c (the slice is staged on top, branch run/wp10-runbook-release-config-r3)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Round 3 does what the task asks: the union review's F-M1 and F-m1 are fixed, docs only, and every statement about the sibling slice wp9-report-block-admin that I checked matches its staged tree in C:/dev/af-wt/wp9-report-block-admin-r3 (read only). `node scripts/check.mjs` exits 0 on my own run. Two Minor wording gaps remain in `docs/STORE-METADATA.md`; neither contradicts the sibling slice.

Repository rules are the worktree's `CLAUDE.md` and `AGENTS.md` (an external repository); the rpi skills and `SKILLS.lock.json` were read in the platform checkout. Loaded: rpi-review 1.0.8 | 1e94c1dec59a and rpi-conventions 1.1.13 | 67c025802547 (the preloaded personal copy and the project copy carry the same header), both equal to the lock.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- **F-m1 (RT2):** The VERIFY row on the stores' user-generated content rules describes the 24-hour admin queue without saying it cannot be opened in the hosted environment yet — `docs/STORE-METADATA.md:184` — Confidence: 85/100
  - Why: check #3 and the zero-context reviewer. `docs/RUNBOOK.md:74` and `:86` say every hosted admin sign-in answers 404 until `COTRAINING_ADMIN_SUBJECTS` is wired through `infra/`; the sibling's `services/api/cotraining/adapters/auth/config.py:117` confirms the 404, and `infra/` in the sibling tree has no such setting. The row is the one David decides store compliance from "Before listing", so it should name that the moderation path does not run hosted today. The member raised it as REQUEST_CHANGES; I rescored it Minor because the gap is already an open item in the runbook and the row decides nothing before listing.
  - Recommended action: add "the hosted admin allow-list is not wired yet (`docs/RUNBOOK.md`, Open items)" to the row's "What the record says" cell, in a later docs round or the next touch of this file.
- **F-m2 (RT3):** The Status bullet lists what the build contains and leaves out reporting and blocking, which line 161 says are in this build — `docs/STORE-METADATA.md:7` — Confidence: 80/100
  - Why: check #3, the zero-context reviewer. Line 7 reads as an enumeration of the built app ("sign-in, the pact, Plan week, ... the weekly recap"), so the two statements of scope disagree in one document.
  - Recommended action: add "reporting and blocking" to the list at line 7.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer tier opus (assumed); the check ran on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test score 0, pinned always, ran (team.lensFiles was empty: the diff has no test, fixture or code file, so it returned no findings); security score 0 dropped, no critical path
Findings log: written

No member raised a BLOCK. Every second-opinion claim was fact-checked against the sibling tree: the decision numbers cited in `docs/STORE-METADATA.md:161` (1, 2, 3, 4, 5, 7, 10, 11, 13, 17, 18) and `docs/RUNBOOK.md:74` (4, 8, 10, 11) resolve to the matching items of `docs/DECISIONS.md:783` in C:/dev/af-wt/wp9-report-block-admin-r3; `report_review_hours` is 24 (`services/api/cotraining/settings.py:167`, `domain/trust.py:57`); the 404 on an unset allow-list is at `adapters/auth/config.py:117`. All hold.

- RT1 | REQUEST_CHANGES | dismissed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:161 | The W10 decisions reference is unqualified; dismissed: the same parenthesis names slice wp9-report-block-admin, and that slice's section heading carries its name
- RT2 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:184 | The UGC VERIFY row names a 24-hour admin queue but not that hosted admin sign-in answers 404 until the allow-list is wired; rescored from REQUEST_CHANGES
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:7 | The Status bullet lists the built features and omits reporting and blocking, which line 161 says are in this build
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:145 | Whether reports, blocks and holds are Required on the Play row is unchecked against the form; the new VERIFY row at line 185 already asks it
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/RUNBOOK.md:29 | The restore step names the api only, not the jobs that read the database URL; round-1 text outside this round
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:794 | Round 3 is correct only if wp9-report-block-admin lands in this wave; decision 8 says so and names the revert
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:786 | Decision 1 chains its test clauses with a doubled and; round-1 wording, outside this round
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | docs/STORE-METADATA.md:16 | Every stated listing character count is correct and within the stated limits
- RT9 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:793 | The round-3 text depends on wp9-report-block-admin landing in this wave; the entry says so
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/STORE-METADATA.md:8 | The Planned column lists chat and push, not reporting, so it agrees with line 161
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/STORE-METADATA.md:154 | Every cited sibling decision number, the 24h due_at, the three reason codes and the Block window match the sibling tree
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/RUNBOOK.md:75 | The 15-minute admin token, the 404 on an unset allow-list, the close outcomes and the hold controls match the sibling code
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/STORE-METADATA.md:41 | The Danish listing says konsekvenser, in line with main 557197c
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:793 | The landing order of the two slices cannot be enforced by a docs slice; the lander checks it; rescored from SUGGEST, no doc change
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:792 | The docs state the sibling behaviour as built and hold only if wp9-report-block-admin-r3 lands in this wave
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/RUNBOOK.md:73 | The cited wp9 decision numbers match today; a later renumbering there would silently break them

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- Play Required or Optional for reports, blocks and holds — `docs/STORE-METADATA.md:145` — Confidence: 55/100 — not checked against Play's form; the VERIFY row at line 185 leaves it to David.
- Decision numbers as cross-slice references — `docs/RUNBOOK.md:74` — Confidence: 50/100 — stable today; the next union review matches them line by line, as the plan's recurrence verdict intends.

## Documented Deviations (not findings)

- The plan's line numbers for the Apple and Play rows (124, 145) were 122 and 143; the edits went to the named rows — Rationale: line drift (changes log §Additional or Deviating Changes).
- "a tester's report." became "a tester's report;" in the Signals list — Rationale: the list's punctuation after a new item.

## Outstanding (not findings)

- The two manual checks in the changes log (every wp9 claim against wp9's W10 decisions; no other DECISIONS block changed) are pending human verification. The review team and I checked both against the trees: the claims match, and `git diff --cached 94c4633 -- docs/DECISIONS.md` adds lines inside this slice's own W10 section only.
- The round holds only if wp9-report-block-admin-r3 lands in this same wave (DECISIONS item 8); otherwise these lines revert to round 2's.

Research fidelity: the research commit is 94c4633, equal to the review-time HEAD, so no citation drifted. Plan coverage: every plan step (1.1 to 4.4) is `[x]` in the changes log, each with a matching file. Scope: the round changed only `docs/STORE-METADATA.md`, `docs/RUNBOOK.md`, `docs/DECISIONS.md` and its tracking files; no `services/`, `apps/` or `scripts/spikes/` path.

## Validation Re-run (if performed)

- `node scripts/check.mjs` in C:/dev/af-wt/wp10-runbook-release-config-r3 with the slice staged — pass, exit 0, `check: all 18 steps ok (--fast)`, 4 min 26 s; the tree had no new unstaged change afterwards.

## Follow-Up Work

### Deferred from scope (planned)

- Hosted `COTRAINING_ADMIN_SUBJECTS` wiring through `infra/` and a signal for a waiting report — Source: plan §Out of Scope.

### Discovered during review (new)

- Both slices add a `## W10 decisions` section after the same line 782 of `docs/DECISIONS.md`; the union review resolves it by keeping both blocks, so the sections' order on main is the lander's choice — Reason: shared insertion point, Severity: none (integration note).

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
