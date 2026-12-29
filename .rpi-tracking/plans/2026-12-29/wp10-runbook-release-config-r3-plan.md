<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: plan:wp10-runbook-release-config-r3 -->
# Implementation Plan: wp10-runbook-release-config rework round 3 (union review F-M1, F-m1)

**Research:** `.rpi-tracking/research/2026-12-29/wp10-runbook-release-config-r3-research.md`
**Date:** 2026-12-29
**Task kind:** change - STAGE-INPUT `taskKind`; a docs correction after the wave's union review, no behaviour changes
Recurrence verdict: DOWN - the class "a slice's docs contradict a sibling slice landing in the same wave" goes down for this pair because every new claim cites the sibling's numbered W10 decisions, so a later round of wp9 that changes a decision changes a cited number the union review can match line by line

Worktree `C:/dev/af-wt/wp10-runbook-release-config-r3` (repository `C:/dev/cotraining`, branch `run/wp10-runbook-release-config-r3`, base 94c4633). Rules: the worktree's `CLAUDE.md` (verification `node scripts/check.mjs`, Repeat threshold 3), `AGENTS.md`, `apps/mobile/AGENTS.md`. The sibling's staged tree `C:/dev/af-wt/wp9-report-block-admin-r3` is read only. The planner re-read wp9's `docs/DECISIONS.md` W10 section (lines 783-813) and `services/api/cotraining/app/trust/commands.py:10-11`: wp9's decision numbers below are its own numbered items (1-20), which differ from some numbers the research gives in passing (research said "decisions 5 and 7" for non-disclosure; the record is decision 5's "the partner is never pushed or told why", decisions 7 and 18 "the block is not disclosed", and `trust/commands.py:10-11` "No outbox row: nobody is pushed" for a report). The plan uses the re-read numbers; no research finding is contradicted.

## Overview

Correct `docs/STORE-METADATA.md` and `docs/RUNBOOK.md` so they describe the reporting, blocking, admin queue and legal hold that sibling slice wp9-report-block-admin builds, change the Danish forfeit word to "konsekvenser", and record the round as item 8 of the slice's W10 decisions section in `docs/DECISIONS.md`.

## Objectives

### User Requirements

- "F-M1: docs/STORE-METADATA.md (the line saying there is no reporting or blocking yet, and the VERIFY row 'Reporting and blocking required for user-generated content | Not built (WP9)') says what this build has: Report and Block on the partner's profile and submitted sessions, an admin review queue with a 24-hour target, legal_hold; reports on snaps and chat after the WP4 gate; and what stays open for David (VERIFY)." — Source: STAGE-INPUT `task`; union review RT1
- "F-m1: the runbook's on-call checks include the admin report queue and its 24-hour target." — Source: STAGE-INPUT `task`; union review RT2
- "Use 'Konsekvens' for the Danish forfeit word if the metadata names it (main 557197c)." — Source: STAGE-INPUT `task`
- "Record the round in the slice's DECISIONS section as rework round 3. Docs only." — Source: STAGE-INPUT `task`
- "node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT `task` (Verification)

### Derived Objectives

- The privacy-label and data-safety tables name the new records (report, block, legal hold) without asserting a new data type; the question is a VERIFY (David) row — Derived from: research §Selected Approach, Alternative C rejected
- The deletion bullet says reports, blocks and holds are not yet erased by `DELETE /me` — Derived from: research §Implementation impact (line 153); wp9 follow-ups (`DECISIONS.md:813`)
- The runbook's open items gain the hosted `COTRAINING_ADMIN_SUBJECTS` wiring and a signal for a waiting report — Derived from: research §Implementation impact (RUNBOOK 77-82); wp9 decision 8 and follow-ups
- Every other DECISIONS block stays byte for byte — Derived from: union review RT4

## Root Cause and Fix

N/A - change: the docs were written before the sibling slice's feature existed; this is a content update, not a defect fix.

## Context

### Files this plan touches

- `docs/STORE-METADATA.md` — modify (lines 39, 121-133 Apple table, 142-151 Play table, 153 deletion bullet, 159 UGC bullet, 182 VERIFY row, one new VERIFY row)
- `docs/RUNBOOK.md` — modify (On-call basics 68-75, Open items 77-82, Signals near line 42)
- `docs/DECISIONS.md` — modify (add item 8 after item 7 at line 792, inside `## W10 decisions (slice wp10-runbook-release-config, 2026-12-28)`)
- `.rpi-tracking/plans/2026-12-29/wp10-runbook-release-config-r3-plan.md` — add (this plan)
- `C:/dev/af-wt/wp9-report-block-admin-r3/docs/DECISIONS.md` (783-813) — read-only reference
- `C:/dev/af-wt/wp9-report-block-admin-r3/services/api/cotraining/settings.py:167` — read-only reference (`report_review_hours: int = 24`)
- `C:/dev/af-wt/wp9-report-block-admin-r3/services/api/cotraining/app/trust/commands.py:10-11` — read-only reference (no outbox row for a report)
- `C:/dev/af-wt/wp9-report-block-admin-r3/apps/mobile/lib/i18n/da.ts:68` — read-only reference (`forfeits: 'Konsekvenser'`)
- `C:/dev/af-wt/w10b-union/.rpi-tracking/reviews/2026-12-28/wf-wave-wp9-report-block-admin-r2-union-review.md` — read-only reference
- `scripts/check.mjs` — read-only (verification)

### Standards to follow

- Worktree `CLAUDE.md` — no secrets; synthetic data only; verification `node scripts/check.mjs`
- `docs/STORE-METADATA.md:7-9` — "In this build" / "Planned" columns and the VERIFY (David) table for every unsettled fact
- `docs/DECISIONS.md:792` — a rework round is one numbered item naming the review and what changed
- `docs/RUNBOOK.md:70-72` — state what is not built plainly ("none yet", "an open item")
- Union review RT4 — touch no DECISIONS block other than this slice's section

### External dependencies

- None. No store policy page is fetched; store UGC requirements stay VERIFY (David).

## Adjacent Code

- `docs/RELEASE-IOS.md`, `docs/RELEASE-ANDROID.md` — name no reporting or forfeit word (research §Evidence); unchanged.
- `apps/mobile/eas.json`, `apps/mobile/eas-submit.test.ts` — round 1-2 config; unchanged (docs only).
- `docs/DECISIONS.md` `## David's decisions` (795) and wp9's own W10 section (in the merged tree) — unchanged, RT4.
- `docs/STORE-METADATA.md:71` English "forfeits" — stays; English keeps "forfeit" (wp8-forfeit-word decision 1, `DECISIONS.md:770`).

## Simplest Version Considered

The smallest change: rewrite line 159 and the VERIFY row 182, and add one runbook bullet. This plan adds the privacy and data-safety notes, the deletion clause, the new VERIFY row, the runbook open items and the Danish word because a store submission reads those sections next to the UGC answer, and a report or block record unnamed there would be the next contradiction the union review finds (research §Implementation impact).

## Implementation Checklist

### [ ] Phase 1: STORE-METADATA

<!-- parallelizable: true -->

- [ ] Step 1.1: In `docs/STORE-METADATA.md:39`, replace "XP og jeres indsats." with "XP og jeres konsekvenser."
  - Why: user requirement (Konsekvens); `DECISIONS.md:770`; wp9 `da.ts:68` `Konsekvenser`
  - Success: `grep -n "indsats" docs/STORE-METADATA.md` prints nothing; line 39 reads "konsekvenser"
  - Validation: `grep -n "indsats\|konsekvens" docs/STORE-METADATA.md`
- [ ] Step 1.2: In `docs/STORE-METADATA.md:159` (User-generated content bullet), replace the sentence "There is no reporting or blocking yet (WP9): VERIFY (David) whether the stores require it before the build is listed beyond internal testing." with text stating: a member can Report the pact partner's profile and a partner's checked-in session, and Block the partner on the pact profile while the pact can still end (pending, active, paused) (wp9 decisions 3, 13); a report carries a closed reason code (harassment, unsafe, other), never free text (decisions 1, 2); a block ends the pair's running pacts and any live session silently, the partner is never pushed or told, and a blocked pair cannot form or renew a pact (decisions 5, 7, 17, 18); a report pushes nobody (`trust/commands.py`); reports land in a hidden admin review queue with a 24-hour review target, overdue computed when read, nothing pushes David (decisions 4, 10); an admin can place a legal hold (`legal_holds`) that freezes a report's target (decision 11); reports on snaps and chat messages arrive after the WP4 gate with those features; the reason and block copy awaits David's and counsel's read (decision 2). End with: VERIFY (David) whether this satisfies Apple's and Play's user-generated content rules before the build is listed beyond internal testing. Source line: "slice wp9-report-block-admin, `docs/DECISIONS.md` W10 decisions".
  - Why: user requirement F-M1; research §Implementation impact row 159
  - Success: `grep -n "no reporting or blocking" docs/STORE-METADATA.md` prints nothing; the bullet names Report, Block, the 24-hour queue, the legal hold, snaps and chat after the WP4 gate, and one VERIFY (David)
  - Validation: `grep -n "reporting or blocking\|24-hour\|legal hold\|WP4 gate" docs/STORE-METADATA.md`
- [ ] Step 1.3: In `docs/STORE-METADATA.md:182`, change the VERIFY row to `| Whether the built reporting and blocking satisfies the stores' user-generated content rules | Built for the partner's profile and checked-in sessions, with a 24-hour admin queue and legal holds; snap and chat reports follow the WP4 gate | AC-9.1, AC-9.4; wp9-report-block-admin W10 decisions | Before listing |`
  - Why: user requirement F-M1; research row 182
  - Success: `grep -n "Not built (WP9)" docs/STORE-METADATA.md` prints nothing; the row keeps "Before listing"
  - Validation: `grep -n "Not built\|user-generated content rules" docs/STORE-METADATA.md`
- [ ] Step 1.4: In the same VERIFY table, add the row `| Whether reports, blocks and legal holds change a privacy-label or data-safety answer | Covered by the existing user-content rows on the record; not settled | This doc | Each submission |` directly after the row from Step 1.3.
  - Why: research §Open Decisions 1; Alternative C
  - Success: the row exists once
  - Validation: `grep -c "reports, blocks and legal holds change" docs/STORE-METADATA.md` prints 1
- [ ] Step 1.5: In the Apple table, extend the "What it is" cell of `User content: other user content` (line 124) with "; reports (reason code, target, status, outcome, timestamps), blocks and legal holds (wp9-report-block-admin)", and add one sentence after the table's "Not collected" paragraph: "Reports, blocks and legal holds are kept under the existing user-content row (linked, no tracking, app functionality); whether Apple wants them as their own type is VERIFY (David). A reported or blocked person is not told." Do not change any Yes/No cell.
  - Why: research row "Apple table 121-133"; wp9 decisions 1, 5, 11; `trust/commands.py:10-11`
  - Success: the row names reports, blocks and legal holds; its other cells are byte for byte as before
  - Validation: `grep -n "User content: other user content |" docs/STORE-METADATA.md`
- [ ] Step 1.6: In the Play table, extend the type cell of `App activity: other user-generated content (pact, plan, dispute reasons)` (line 145) to "(pact, plan, dispute reasons, reports, blocks, legal holds)"; leave the other cells unchanged.
  - Why: research row "Play table 142-151"
  - Success: the row names reports, blocks and legal holds; Collected / Collected / Required / App functionality unchanged
  - Validation: `grep -n "App activity: other user-generated content" docs/STORE-METADATA.md`
- [ ] Step 1.7: In the Deletion request bullet (line 153), append: "Reports, blocks and legal holds are not erased by `DELETE /me` yet; their retention and erasure belong to `wp9-erasure-export-retention` (VERIFY, David)."
  - Why: research row 153; wp9 follow-ups (`DECISIONS.md:813`)
  - Success: the bullet names the three records and the owning slice
  - Validation: `grep -n "Deletion request" docs/STORE-METADATA.md`

### [ ] Phase 2: RUNBOOK

<!-- parallelizable: true -->

- [ ] Step 2.1: In `docs/RUNBOOK.md` On-call basics (after the "Crash reporting" bullet, line 72), add a bullet **Report queue:** the hidden admin review queue at `/admin/reports` (screen 25, linked from nowhere) has a 24-hour review target: `due_at` is filing time plus 24 hours (`report_review_hours`) and "overdue" is computed when the queue is read; nothing pushes David, so the target holds only if he opens the queue, daily once any real user exists. It needs the admin sign-in (an Apple or Google ID token whose subject is in `COTRAINING_ADMIN_SUBJECTS`; the admin token lives 15 minutes, no refresh); until that setting is wired in the hosted environment every admin sign-in answers 404. Closing a report needs an outcome (no action, action taken); a legal hold on a report's target is placed and released from the queue. Under D6 only synthetic accounts exist, so nothing is filed. Source: wp9-report-block-admin W10 decisions 4, 8, 10, 11.
  - Why: user requirement F-m1; research row RUNBOOK 68-75; research §Open Decisions 3
  - Success: the On-call section contains "Report queue" and "24-hour"
  - Validation: `grep -n "Report queue\|24-hour\|COTRAINING_ADMIN_SUBJECTS" docs/RUNBOOK.md`
- [ ] Step 2.2: In the same section's "Weekly" bullet (line 73), append: "Daily once any real user exists: the report queue (above)."
  - Why: user requirement F-m1 (on-call checks include the queue)
  - Success: the Weekly bullet names the report queue
  - Validation: `grep -n "Weekly" docs/RUNBOOK.md`
- [ ] Step 2.3: In the Signals list (around line 42, after "a tester's report."), add "- a user report, which arrives only in the admin report queue (On-call basics)."
  - Why: research row RUNBOOK 77-82 (Signals note)
  - Success: the signal line exists once
  - Validation: `grep -n "admin report queue" docs/RUNBOOK.md`
- [ ] Step 2.4: In Open items (77-82), add two bullets: "The hosted `COTRAINING_ADMIN_SUBJECTS` wiring (a Key Vault value through `infra/`; wp9-report-block-admin left `infra/` untouched, its decision 8)." and "A signal when a report waits or nears its due time; paging the admin queue and a rate limit on `POST /v1/reports` and the admin sign-in (wp9-report-block-admin follow-ups)."
  - Why: research row RUNBOOK 77-82; wp9 `DECISIONS.md:813`
  - Success: both bullets exist under Open items
  - Validation: `grep -n "COTRAINING_ADMIN_SUBJECTS\|POST /v1/reports" docs/RUNBOOK.md`

### [ ] Phase 3: DECISIONS

<!-- parallelizable: false -->

- [ ] Step 3.1: In `docs/DECISIONS.md`, after item 7 (line 792) and before the blank line preceding `## David's decisions`, add item 8: "8. **Rework round 3 (union review of wave W10b, F-M1 and F-m1; branch `run/wp10-runbook-release-config-r3`).** `docs/STORE-METADATA.md` describes the reporting and blocking that slice wp9-report-block-admin builds in the same wave: Report and Block on the partner's profile and checked-in sessions, the hidden admin queue with its 24-hour target, legal holds; snap and chat reports after the WP4 gate. Its VERIFY rows ask whether this meets the stores' user-generated content rules (before listing) and whether reports, blocks and holds change a privacy or data-safety answer (each submission); the existing user-content rows name the records and keep their answers. The Danish listing says \"konsekvenser\" (wp8-forfeit-word decision 1). `docs/RUNBOOK.md` adds the report queue to on-call (daily once real users exist; nothing pushes David) and the hosted admin allow-list wiring to the open items. Assumes wp9-report-block-admin lands in this wave; if it does not, these lines are wrong and revert to round 2's. Docs only."
  - Why: user requirement (record the round); research §Implementation impact DECISIONS row; RT4
  - Success: item 8 exists once inside the slice's section; `git -C C:/dev/af-wt/wp10-runbook-release-config-r3 diff -- docs/DECISIONS.md` shows only added lines in that section
  - Validation: `git -C C:/dev/af-wt/wp10-runbook-release-config-r3 diff --stat -- docs/DECISIONS.md`; `grep -n "Rework round 3" docs/DECISIONS.md`

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Stage the slice and run project-wide validation
  - Commands: `git -C C:/dev/af-wt/wp10-runbook-release-config-r3 add -A docs .rpi-tracking`, then `node scripts/check.mjs` in the worktree (exit 0)
- [ ] Step 4.2: Confirm scope: `git -C C:/dev/af-wt/wp10-runbook-release-config-r3 diff --cached --name-only 94c4633` lists no new path under `services/`, `apps/` (beyond rounds 1-2's `apps/mobile/eas.json`, `eas-submit.test.ts`, `AGENTS.md`) or `scripts/spikes/`
- [ ] Step 4.3: Run the stale-claim greps: `grep -rn "no reporting or blocking\|Not built (WP9)\|indsats" docs/STORE-METADATA.md docs/RUNBOOK.md` prints nothing
- [ ] Step 4.4: Fix minor issues inline (wording, table pipes); for anything beyond minor, stop, document, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The verification passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification
- No stale claim remains — Command: `grep -rn "no reporting or blocking\|Not built (WP9)\|indsats" docs/STORE-METADATA.md docs/RUNBOOK.md` (no output) — Traces to: F-M1, Konsekvens requirement
- The runbook names the queue and target — Command: `grep -n "Report queue" docs/RUNBOOK.md` and `grep -n "24-hour" docs/RUNBOOK.md` (each one or more lines) — Traces to: F-m1
- Docs only — Command: `git -C C:/dev/af-wt/wp10-runbook-release-config-r3 diff --name-only` lists only `docs/` and `.rpi-tracking/` paths for this round — Traces to: task Bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Every claim about wp9 matches wp9's staged W10 decisions (numbers 2-5, 7, 8, 10, 11, 13, 17, 18) — How to verify: read the new STORE-METADATA and RUNBOOK lines beside `C:/dev/af-wt/wp9-report-block-admin-r3/docs/DECISIONS.md:783-813` — Traces to: union review RT1, RT2
- No other DECISIONS block changed — How to verify: read the `docs/DECISIONS.md` diff; only item 8 is added — Traces to: RT4

## Testing

Docs only: no behaviour changes, so there is no characterisation test to write. The suite is `node scripts/check.mjs` (secret scan, scripts tests, API and mobile checks), which must stay green with the docs staged; the secret scan covers the new text. The negative control is the stale-claim grep (Step 4.3): run it before Phase 1 and it prints the three stale lines (39, 159, 182); after Phase 1 it prints nothing.

Why it was not caught: N/A - change, not a bug; the contradiction arose because both slices were written in parallel and only the union review reads them together.

## Falsifiable Verification

- The store metadata no longer says reporting or blocking is missing. Fails when: `grep -n "no reporting or blocking\|Not built (WP9)" docs/STORE-METADATA.md` prints a line.
- The runbook's on-call checks include the report queue and its 24-hour target. Fails when: `grep -n "Report queue" docs/RUNBOOK.md` prints nothing, or the line it prints lacks "24-hour".
- The Danish listing uses the current forfeit word. Fails when: `grep -n "indsats" docs/STORE-METADATA.md` prints a line.
- The round is recorded once in the slice's own section. Fails when: `grep -c "Rework round 3 (union review" docs/DECISIONS.md` prints anything but 1, or the diff of `docs/DECISIONS.md` shows a removed or changed line.
- The slice still verifies. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - change: no defect class is fixed; the docs are updated to a sibling's new feature.

## Risks

- wp9-report-block-admin-r3 does not land in this wave, or changes a decision in its own round — Mitigation: every claim cites wp9's decision numbers; DECISIONS item 8 states the assumption and the revert; the union review re-reads both.
- A table edit breaks a Markdown table (a stray pipe) — Mitigation: Steps 1.5 and 1.6 extend one cell each and change no Yes/No cell; Step 4.4 checks.
- Overstating store compliance — Mitigation: the text states what exists and keeps compliance VERIFY (David); no store policy is cited.
- `node scripts/check.mjs` fails on the Bicep CLI or another environment cause unrelated to docs — Mitigation: record the failing step and its output in the changes log; compare with the same command on round 2's tree.

## Open Decisions (resolve before implementing)

- Do reports, blocks and legal holds change a privacy-label or data-safety answer? — Recommended: keep the existing user-content answers, name the records, mark VERIFY (David) at each submission (assumed, Step 1.4). Impact if deferred: none for this round; David answers at submission.
- Does the built reporting satisfy Apple's and Play's UGC rules? — Recommended: state what exists and keep VERIFY (David), decide by "Before listing" (assumed, Step 1.3). Impact if deferred: listing beyond internal testing waits on it.
- How often David opens the report queue — Recommended: daily once any real user exists (assumed, Step 2.1-2.2). Impact if deferred: none under D6 (synthetic accounts only).

## Out of Scope

- Any code: `services/`, `apps/` code, `apps/mobile/eas.json`, tests, `scripts/spikes/` — Reason: task Bounds, docs only.
- wp9's own files and its DECISIONS section — Reason: read only; RT4.
- `docs/RELEASE-IOS.md`, `docs/RELEASE-ANDROID.md` — Reason: they make no reporting or forfeit-word claim (research §Evidence).
- Wiring `COTRAINING_ADMIN_SUBJECTS` in `infra/` or Key Vault, an alert on waiting reports — Reason: named as open items only; a later slice.
- Fetching Apple or Google UGC policy — Reason: no store call; VERIFY (David).
- Any deploy, `az`, `gh`, `eas`, store or git remote call — Reason: task Bounds; A10.
