<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: review:wp9-report-block-admin-r3 -->
# Review: wp9-report-block-admin round 3 (integration onto main 94c4633)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-report-block-admin-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-report-block-admin-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-block-admin-r3-research.md`
**Reviewed at commit:** 94c463362d05d55a3d019372e365e1318696575c (branch run/wp9-report-block-admin-r3, slice staged, nothing committed)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Round 3 is documentation only: one paragraph in the slice's W10 DECISIONS section. All four integration checks the task names hold on the staged tree, and the repository check exits 0. The one Minor is a sentence from round 2 (decision 20) that overclaims what the code guarantees; it is not an integration defect, and the task forbids other changes this round, so it is carried forward for David.

The review commit equals the research commit (94c4633), so there is no stale-citation drift. Citations spot-checked: PactProfileScreen.tsx:32, :181, :254-255; PactProfileScreen.test.tsx:90, :301, :370-371; docs/DECISIONS.md:762, :768, :772, :783, :815, :817. All resolve as research claims.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** Decision 20 says a duplicate report "never answers 404", but the code answers 404 after losing twice — docs/DECISIONS.md:809 against services/api/cotraining/app/trust/commands.py:205-208 — Confidence: 90/100
  - Why: zero-context reviewer's SUGGEST, verified by the lead. After two passes that each meet an open duplicate that closes before it is read back, `report()` raises `ReportTargetNotFound`. The code comment at :207 says it is bounded on purpose, so the code is deliberate and the doc sentence overclaims. The sentence is round-2 content (Complete in round 2), not a round-3 integration defect.
  - Recommended action: in a later slice or round, reword decision 20 to say a third concurrent loss answers 404. Not this round: the task says change nothing else.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, which ran on opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran and found nothing, its file list holding no test file; security dropped (no critical path)
Findings log: written

The lead fact-checked every second-opinion claim against the tree: PactProfileScreen.tsx:181 and :254-255, the BLOCKABLE gate at :41 and :255, no Indsats in the staged added lines or in apps/mobile copy, the W9 then W10 then David's decisions order at docs/DECISIONS.md:751-817, and checkEachTest in all five screen tests (2, 4, 2, 2, 5). All hold; none is dismissed. The fidelity member cited the round-3 line as docs/DECISIONS.md:814; it is line 815 (814 is the blank separator), corrected in RT5.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:809 | Decision 20 says a duplicate never answers 404, but the report command answers 404 after two lost passes by design; the sentence overclaims. Round-2 text, carried for David.
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:815 | The round-3 line ends with no code changed; it means this round changed no code, and could read as the slice having none.
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:798 | Migration 0010 ordering after 0009 lives only in prose; the lander should check the alembic heads when the sibling erasure slice lands.
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:794 | An admin token cannot be revoked by allow-list removal before its 15 minutes run out; recorded as a follow-up, acceptable before real users.
- RT5 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:815 | Round-3 line is one paragraph inside the W10 section after the follow-ups; its claims hold on grep.
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:815 | Round-3 line is one line and its claims match the tree; the round-2 text and follow-up names are untouched.
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:815 | Round-3 line agrees with the code: streak view plus Report and Block on the profile, Konsekvens copy, W9 before W10.
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/features/pact/PactProfileScreen.tsx:254 | Report and Block sit beside the streak view; Block shows only for pending, active and paused pacts, as decision 13 says.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- None new this round. Round 2's note on an unproven Start-versus-block race (no two-connection DB test) still stands; see .rpi-tracking/reviews/2026-12-28/wp9-report-block-admin-r2-review.md.

## Documented Deviations (not findings)

- The implementer's check ran with the compose Postgres down (Docker Desktop not running), so pytest skipped 227 DB tests — Rationale: research's run the same day on identical code, with the DB up, passed all 1969; only docs/DECISIONS.md changed since (from changes log §Additional or Deviating Changes).

## Outstanding (not findings)

- One `node scripts/check.mjs` run with Docker up before landing, so the 227 DB tests run against this exact tree. Docker was down for this review too.
- Manual: the round-3 line reads in the slice's DECISIONS voice inside W10 — pending human verification (from changes log §Manual verification). The lead read it: it is one paragraph, inside W10, before David's decisions.
- Round 2's minors (profile report of a blocked person, hold release guard, test title) and the open decisions for David (more than one running pact, a hold on a closed report) stay open as round 2 left them.

## Validation Re-run (if performed)

- Integration greps (useStreakView, ReportPanel, BlockPanel in PactProfileScreen.tsx and its test; Indsats in staged added lines and apps/mobile copy; conflict markers and section order in docs/DECISIONS.md; checkEachTest counts) — pass
- `git diff --cached --numstat -- docs/DECISIONS.md apps/mobile/features/pact/` — pass: DECISIONS 34 added, 0 deleted; PactProfileScreen.tsx 13 added, 0 deleted (no streak line removed)
- `node scripts/check.mjs` (= --fast) in the worktree, slice staged — pass, exit 0, all 18 steps ok; ruff clean; pytest 1742 passed, 227 skipped (Docker down, DB tests skipped); mobile jest 91 suites, 1427 tests passed; web build ok. No SQLSTATE XX000. Tree unchanged afterwards apart from the round-3 tracking files.

## Follow-Up Work

### Deferred from scope (planned)

- Round 2's minors F-m1 to F-m3 — Source: research §Alternatives Evaluated A
- A two-connection DB test of Start racing a block — Source: research §Potential Next Research

### Discovered during review (new)

- Reword W10 decision 20 to match the bounded two-pass report code (RT1) — Reason: doc overclaims the code, Severity: minor
- Check alembic heads when wp9-erasure-export-retention lands migration 0010 (RT3) — Reason: ordering lives in prose only, Severity: note

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
