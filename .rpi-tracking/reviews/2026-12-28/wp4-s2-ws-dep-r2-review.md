<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-s2-ws-dep-r2 | agent: review:wp4-s2-ws-dep-r2 -->
# Review: wp4-s2-ws-dep re-review round 2 (integration after the rebase onto main)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-s2-ws-dep-r2-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-s2-ws-dep-r2-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp4-s2-ws-dep-r2-research.md`
**Reviewed at commit:** 503c803242a39af836b0e9efe4a5c1ca58daeedf (HEAD, main), with the slice staged
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

The rebase integration holds. Precondition 4 of `docs/spikes/S-2.md` is main's 600ee3f text (`git diff 600ee3f HEAD -- docs/spikes/S-2.md` is empty and the staged diff has no hunk at line 38), precondition 5 (line 39) and open question 5 (line 31) are this slice's and agree, and `docs/DECISIONS.md` gains one pure 11-line addition at 768-777, after main's two W9 sections (751 wp4-spike-s2-minors, 762 wp6-pact-profile-streak, both whole) and before `## David's decisions` (779). No conflict markers remain. The round 2 record is item 6 (line 777), one line. Nothing outside `docs/DECISIONS.md` and the tracking files changed this round. The one Minor is round 1 text, not an integration defect.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** decision 1 cites W8 decision 16 for "stays deferred" wording it does not contain — `docs/DECISIONS.md:772` — Confidence: 100/100
  - Why: zero-context finding, verified. In the W8 wp4-spike-s2-hosted section (699-750), the websockets deferral appears only in decision 3 (705) and decision 14's sub-bullet (725, "stays deferred as in decision 3"). Decision 16 (734-743, rework round 3) mentions neither. The sentence is round 1 text that this round did not touch, so it is not an integration defect.
  - Recommended action: drop "and 16" (or name the right entry) the next time the slice's DECISIONS section is edited. Not worth a third round on its own: a fix now is a new edit the seal would send back for review.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran with an empty lensFiles list and returned no findings; security dropped (no critical path). Small diff, budget 2.
Findings log: written

Fact-check of the second opinions: every claim holds against the staged tree. Second opinion A's citations S-2.md:32 and S-2.md:40 are one line off (open question 5 is line 31, precondition 4 is line 38); the claims themselves are confirmed. No member raised a BLOCK.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:772 | Decision 1 names W8 decision 16 as carrying stays-deferred wording; only decision 3 and a sub-bullet of decision 14 do. Round 1 text, not an integration defect.
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:775 | The lock's cp312 websockets wheels run 173 to 183 KB, not 175 to 183; the 0.18 MB manylinux figure is right. Round 1 text.
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:775 | Image growth is given as the compressed wheel size; the installed package is larger. Unmeasured; wheel size would be the exact wording.
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:777 | Item 6 records review history rather than a decision, consistent with earlier W8 rework entries; the task asked for it.
- RT5 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/DECISIONS.md:768 | The slice section follows the wp6-pact-profile-streak section; the W9 sections before it are whole and nothing was lost.
- RT6 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:32 | Open question 5 reads settled by wp4-s2-ws-dep and agrees with precondition 5; the dependency still needs David's acceptance.
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:40 | Precondition 4 is unchanged context equal to main's 600ee3f text; numbering runs 4, 5, 6.
- RT8 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:39 | Precondition 5 requires an image containing the locking commit, matching decision 1 and the uvicorn test.
- RT9 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:768 | The new W9 section follows the minors and wp6 sections whole, with no duplicated or lost heading; item 6 records round 2 in one line.

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- check.mjs ran four times in Implement, the last with `--keep-going`; runs 1 to 3 failed on a cold-cache jest timeout in apps/mobile and on shared-Postgres role collisions in `tests/db/`. Rationale: environmental, outside the slice (from changes log §Additional or Deviating Changes). This review's own run was green on the first try (below).
- `node_modules/` (gitignored) was installed in the worktree by `npm ci --offline`; no tracked file changed.

## Outstanding (not findings)

- The changes log's one manual item (the main session's usual check before landing) stays pending human verification.
- The round 2 tracking files (research, plan, changes and this log) are untracked; the main session adds them with the slice commit.

## Validation Re-run (if performed)

- `uv run --offline pytest tests/http/test_spike_s2_uvicorn.py -q` (from `services/api`) — pass, 3 passed
- `node scripts/check.mjs --keep-going` with the slice staged — pass, exit 0, `check: all 18 steps ok (--fast)` (pytest, mobile test, contracts, web build all ok); `git status` unchanged afterwards
- `git diff 600ee3f HEAD --stat -- docs/spikes/S-2.md` — empty (precondition 4 is main's text)
- `git diff --cached -- docs/spikes/S-2.md docs/DECISIONS.md` — two S-2.md hunks (31, 39), one 11-line DECISIONS addition; no conflict markers in docs/ or services/api/AGENTS.md

Five checks: plan coverage, every step `[x]` in the changes log with evidence; research fidelity, the selected approach (confirm, add only the round 2 line) was followed, and the research commit equals HEAD, so no citation drift; conventions, the section follows the one-heading-per-slice pattern; validation, re-run green here; scope, no file under apps/, packages/, infra/ or scripts/spikes/ is staged, and no network, remote, deploy, az, gh or eas call was made.

## Follow-Up Work

### Deferred from scope (planned)

- None.

### Discovered during review (new)

- Fix the W8 decision 16 pointer (RT1) and the wheel-size range (RT2) in the slice's DECISIONS section at the next edit — Reason: round 1 text found by the zero-context reviewer, Severity: Minor

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
