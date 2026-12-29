<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: review:wp9-report-block-admin-r4 -->
# Review: wp9-report-block-admin round 4 (confirm on main 15ae3bd, record the round)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-report-block-admin-r4-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-report-block-admin-r4-changes.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-block-admin-r4-research.md`
**Reviewed at commit:** 15ae3bd6383f59107d149eea39f456f2dcec6299 (worktree C:/dev/af-wt/wp9-report-block-admin-r4, branch run/wp9-report-block-admin-r4, rounds 1 to 4 staged and uncommitted)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 2

Round 4 does what the task asks. The staged slice holds on main 15ae3bd with no code change. The round 3 seal still verifies on this tree (`HOLDS review ee49f7cc5e72`), so every fingerprinted path is byte for byte what round 3 reviewed. Main moved only by `docs/spikes/S-2.md`, which the slice does not touch. There is one alembic head (0009, down 0008). The only source edit this round is the round 4 paragraph at `docs/DECISIONS.md:817`. It names the `ct_erasure` and `ct_jobs` grants on the 0009 tables and the erasure handling of `reports.reporter_id`, `reports.target_id`, `blocks.blocker_id`, `blocks.blocked_id` and the `legal_holds` columns (`subject_id`, `placed_by`, `released_by`) as the work of erasure's integration round. It adds none of them. I re-ran `COTRAINING_REQUIRE_DB=1 node scripts/check.mjs` and it exited 0.

The zero-context reviewer found a real gap in rounds 1 and 2's report rule: a blocked person cannot report the profile of the person who blocked them (RT1). The code confirms it. It is not an integration defect and not part of this round's change, and the task allows no code change for anything else this round. So I record it as a NOTE for David's landing decision and do not route the work back. The two Minors are wording points in the DECISIONS section, and they are carried forward.

Rules come from the worktree's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `apps/mobile/AGENTS.md`. I read the rpi skills and `SKILLS.lock.json` in the platform checkout: rpi-review 1.0.8 | 1e94c1dec59a and rpi-conventions 1.1.13 | 67c025802547. The project copy and the preloaded copy carry the same header, and both equal the lock. There was no Agent tool, so I ran the five checks in this context.

## Findings

Reported findings carry confidence 80 or above. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

- None.

### Major

- None.

### Minor

- **F-m1 (RT3):** The round 3 and round 4 paragraphs sit under the heading `### Rework round 2`, so they read as part of round 2. Evidence: `docs/DECISIONS.md:804` (the heading), `:815` and `:817`. Confidence: 85/100
  - Why: check 3 (convention). The W9 section numbered its round notes as items. Round 4 follows round 3's placement, which the research cites as the pattern, so it is consistent but carries the same ambiguity.
  - Recommended action: carry forward. Give the round notes their own heading at the next edit of this section. That is not an integration defect, so it is not fixed this round.
- **F-m2 (RT4):** Decision 12 says `ct_jobs` and `ct_erasure` get nothing, and it reads as final. The round 4 paragraph says erasure's integration round settles those grants. Evidence: `docs/DECISIONS.md:798` and `:817`. Confidence: 80/100
  - Why: check 3. The two statements agree (0009 grants nothing, and a later revision may add grants), but decision 12 gives no pointer to the round 4 paragraph.
  - Recommended action: carry forward. Erasure's integration round amends decision 12's grant sentence when it adds the grants.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 0, pinned always) and ran, with no findings because no test or source file changed; security dropped (no critical path)
Findings log: written

There were no BLOCK findings to re-verify. I checked every member's claim against the tree. The column names that second opinions A and B list exist in 0009 (`0009_reports_blocks.py:54, 56, 85, 86, 99, 100, 103`). 0009's `down_revision` is `"0008"` (`:44`), and 0009 is the last file in `versions/`. The docstring's "ct_jobs and ct_erasure get nothing" is at `:24-25`. The headings run W10 (`:783`), Rework round 2 (`:804`), then David's decisions (`:819`). Fidelity cited `:816` for the round 4 line. The line is at 817, and 816 is the blank separator, so I cite 817 in RT8.

On RT1 and RT2, the code bears out what the reviewer observed. The profile path (`services/api/cotraining/app/trust/commands.py:81-87`) takes a partner only through a current membership (`adapters/db/pacts.py:86`, `left_at IS NULL`) or through the reporter's own block row. A block sets the blocker's `left_at`. So when the blocked person files a profile report on the blocker, the answer is 404. The text of decision 19 (`docs/DECISIONS.md:808`, "reports through the ordinary path") holds for the blocked person's own pact membership but not for this profile report. This dates from rounds 1 and 2, and three earlier reviews passed it. It is not an integration defect, and the task allows no other change this round. I demote both rows to NOTE (by the confidence rule, an issue that predates this change scores 0 for this round) and confirm them. They go to David with the landing decision. Before landing, he can send the slice back with them as a rework item. Otherwise they become a follow-up slice, which is my recommendation because D6 has no real users.

- RT1 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/trust/commands.py:81 | A blocked person cannot report the blocker profile: the profile path needs current membership or the reporter's own block row, and a block ends the blocker membership. Rounds 1-2 code.
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:808 | Decision 19 says the blocked person reports through the ordinary path; that holds for sessions of their own pacts, not for the blocker profile. Round-2 text, carried for David with RT1.
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:804 | The round 3 and round 4 notes sit under the Rework round 2 heading and read as part of round 2; give the round notes their own heading at the next edit.
- RT4 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:798 | Decision 12 says ct_jobs and ct_erasure get nothing as if final while the round 4 note defers those grants to erasure integration; amend decision 12 then.
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:817 | Landing first leaves reports, blocks and legal_holds user keys with no erasure path until the erasure integration round lands; named as a follow-up.
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/DECISIONS.md:809 | Decision 20 overclaims never answers 404 after a second pass; same as round 3 RT1, round-2 text carried for David.
- RT7 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:817 | Round 4 line matches decision 12 and the 0009 column names; no cross-layer defect.
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:817 | Fidelity aligned on all five requirements; its citation 816 is the blank line before the round 4 paragraph at 817.

## Lower-confidence notes (below report threshold)

- None beyond the NOTE rows above.

## Documented Deviations (not findings)

- None. The changes log lists no deviation, and the paragraph is the plan's Step 1.1 text with single backticks.

## Outstanding (not findings)

- Landing into cotraining main is an A10 action. David accepts the merge after the seal verify and the rebase (from the changes log, §Manual verification (pending human)).
- RT1 and RT2 (the blocked person's profile report) go to David with the landing decision: rework before landing, or a follow-up slice.
- Carried from round 3: decision 20's wording (round 3 RT1, here RT6), the device checks of screens 23 and 25, the copy that waits for David's and counsel's read, and admin-token revocation (round 3 RT4).

## Validation Re-run (if performed)

- `git -C C:/dev/af-wt/wp9-report-block-admin-r4 diff --stat 94c4633 15ae3bd`: only `docs/spikes/S-2.md` (1 insertion, 1 deletion). The slice stages no path under `infra/`, `scripts/spikes/` or `docs/spikes/`.
- `node central/tools/review-seal.mjs verify --worktree C:/dev/af-wt/wp9-report-block-admin-r4 --slug wp9-report-block-admin-r3` (platform): `HOLDS review ee49f7cc5e72`. Round 3's fingerprinted code is unchanged.
- `ls services/api/alembic/versions`: the last file is `0009_reports_blocks.py`, with `down_revision` `"0008"` (`:44`). One head.
- `COTRAINING_REQUIRE_DB=1 node scripts/check.mjs`: pass, exit 0 on the first run. It printed "check: all 18 steps ok (--fast)", pytest "1969 passed in 258.98s", and mobile "Tests: 1427 passed, 1427 total" (91 suites). There was no SQLSTATE XX000 and no timeout. Afterwards `git diff --name-only` was empty: the check left the tree unchanged.

## Follow-Up Work

### Deferred from scope (planned)

- The `ct_erasure` and `ct_jobs` grants on `reports`, `blocks` and `legal_holds`, and the erasure handling of their user keys. Source: plan §Out of Scope, and union review F-C1 and F-M1. Erasure's integration round re-points 0010 to 0009 and settles them.
- Rewording decision 20 (RT6). Source: research Alternative B.

### Discovered during review (new)

- Let a blocked person report the profile of the person who blocked them, or record that they cannot, and make decision 19 match (RT1, RT2). Reason: the zero-context reviewer raised it and the code confirms it. Severity: note in this round. As a safety rule it deserves a slice of its own.
- Give the round notes their own heading, and amend decision 12 when erasure adds the grants (RT3, RT4). Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
