<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: plan:wp9-policy-drafts -->
# Implementation Plan: wp9-policy-drafts (privacy policy, terms of use, Art. 30 records, da and en, for counsel)

**Research:** `.rpi-tracking/research/2026-12-22/wp9-policy-drafts-research.md`
**Date:** 2026-12-22
**Task kind:** change - docs-only slice against existing acceptance criterion SPEC AC-9.4 (STAGE-INPUT `taskKind`, research Start Gates)
Recurrence verdict: DOWN - the class "legal text asserting a position the record never decided" goes down because every statement carries an inline source tag and every undecided point sits in an OPEN QUESTION FOR COUNSEL box listed in one questions file

Start gates (research `### Start Gates`): Already shipped NO, Task kind change, Premise CONFIRMED. None blocks. Repo: cotraining worktree `C:/dev/af-wt/wp9-policy-drafts`, branch `run/wp9-policy-drafts`, HEAD 2064fd1 (same as research). Repeat threshold: 3 (worktree CLAUDE.md:85); not used, the task is not a bug.

Delivery record (read-only, platform): `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`. Source keys as research: SPEC, DPIA, DM (DATA-MAP), RET (RETENTION), SP (SUB-PROCESSORS), TM (THREAT-MODEL), AIR (AI-RISK-ASSESSMENT), AIU (AI-USE-POLICY), D6 (`decisions/2026-12-17-2.md`), D8 (`decisions/2026-12-21-1.md`), DEC (this repo's `docs/DECISIONS.md`).

Unattended: the planner ran with nobody present; the research's open decisions are taken on its recommendations (listed under Open Decisions, each marked "taken"). The Agent tool is not available to this role; all work was done in this context.

## Overview

Write seven Markdown files under `docs/legal/` (privacy policy, terms of use and Art. 30 records in English and Danish, plus a questions-for-counsel list) and an index, all marked DRAFT, every statement source-tagged to the delivery record, every undecided legal point boxed, and record the choices in a new `docs/DECISIONS.md` section.

## Objectives

### User Requirements

- "first drafts, for counsel to review, of the privacy policy, the terms of use and the records of processing (GDPR Article 30), in Danish and English, under docs/legal/" — Source: task (STAGE-INPUT)
- "They must cover automatic camera capture (the snap moments, both cameras, bystanders, blur by default, retract, report), the 16+ floor, consent at Start and the partner's receive-consent, retention per RETENTION.md, sub-processors per SUB-PROCESSORS.md, and the manual check-in path (D8, no photo)." — Source: task
- "Every statement must trace to the delivery record; where the record is undecided (C1 to C4: bystanders, minors, consent wording), write the open question for counsel in a clearly marked box rather than inventing a legal position." — Source: task
- "Add a docs/legal/QUESTIONS-FOR-COUNSEL.md listing every open legal question with its source (THREAT-MODEL C1 to C6, DPIA), so David can hand it to a lawyer (C3)." — Source: task
- "Mark every file as a DRAFT, not reviewed by counsel, not published. Docs only: no code." — Source: task
- "File ownership: docs/legal/ only and a new `Policy drafts (slice wp9-policy-drafts, 2026-12-22)` section in docs/DECISIONS.md." — Source: task
- "Bounds (D6): no real personal data; no secrets; no cloud; no git remote; nothing is published or sent." — Source: task
- "Verification: `node scripts/check.mjs` exits 0 with this slice's files staged (the secret scan reads them); every claim in the drafts cites its source in the delivery record." — Source: task

### Derived Objectives

- One file per document per language (`<doc>.en.md`, `<doc>.da.md`) with identical section numbering, so parity is checkable by heading — Derived from: research Assumption 1, Alternative A.
- One box form for every open point: a blockquote whose first line is `> **OPEN QUESTION FOR COUNSEL (Qn)**` (Danish files: `> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Qn)**`), naming the Q-number in QUESTIONS-FOR-COUNSEL.md and its source — Derived from: research §Selected Approach, §Conventions Observed.
- One condition mapping table (TM C1-C6 / DPIA C-1..C-8 / AIR C1-C5 / Q-P ids) in the questions file — Derived from: research §Numbering clash.
- Retention and sub-processor statuses carried verbatim (Decided / In spec / PROPOSED / OPEN / NOT SET / NOT CHOSEN / pending) — Derived from: research §Facts "Retention", "Recipients".
- No line of the form `token: <value>` / `secret = <value>` that trips `generic-assignment`; no address, CVR or e-mail, only bracket placeholders — Derived from: research §Evidence scripts/secret-scan.mjs:20-39, Assumption 3.

## Root Cause and Fix

N/A - change task (new docs), no defect.

## Context

### Files this plan touches

- `docs/legal/README.md` — add (index, status banner, source key, box legend)
- `docs/legal/privacy-policy.en.md` — add
- `docs/legal/privacy-policy.da.md` — add
- `docs/legal/terms-of-use.en.md` — add
- `docs/legal/terms-of-use.da.md` — add
- `docs/legal/records-of-processing.en.md` — add
- `docs/legal/records-of-processing.da.md` — add
- `docs/legal/QUESTIONS-FOR-COUNSEL.md` — add
- `docs/DECISIONS.md` — modify: insert one section before `## David's decisions` (line 228 at 2064fd1)
- `.rpi-tracking/changes/2026-12-22/wp9-policy-drafts-changes.md` — add (implement's log, incl. the traceability table)
- Read-only: `CLAUDE.md`, `AGENTS.md`, `scripts/check.mjs`, `scripts/secret-scan.mjs` (worktree); `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/{SPEC.md,DPIA.md,DATA-MAP.md,RETENTION.md,SUB-PROCESSORS.md,THREAT-MODEL.md,AI-RISK-ASSESSMENT.md,AI-USE-POLICY.md,decisions/2026-12-17-2.md,decisions/2026-12-21-1.md}`

### Standards to follow

- Worktree `CLAUDE.md` "Rules" and `AGENTS.md` "Boundaries", "Conventions" — no secrets, synthetic data only (AC-X10), D6 bounds, AC-X12 (no change to when or how the camera is used without David), LF line endings, docs ship with the code.
- `docs/DECISIONS.md` slice-section form — heading, intro line "Taken unattended on the plan's recommendation; David may override any of them.", numbered list with bold lead sentences (DEC:178-180).
- Status banner form of the delivery record — "Status: DRAFT ... Not legal advice" (DPIA:5, DM:5, SP:5, RET:5), extended with "not reviewed by counsel, not published".
- The policy drafts are repository docs, not skill artefacts: no skill provenance line in `docs/legal/*` (research §Conventions Observed); the implementer's line goes in the changes log.

### External dependencies

- None. No library, service or network call. `node scripts/check.mjs --fast` needs `uv`, `npm ci` in apps and a Bicep CLI for its later steps (worktree CLAUDE.md Commands); these are environment, unchanged by this slice.

## Adjacent Code

- `scripts/secret-scan.mjs:20-39` — reads the tracked tree and the staged diff; the new files are prose and must not match `generic-assignment` or `url-credentials`. Does not change (outside ownership).
- `docs/DECISIONS.md:213-226` (wp0-web-static) — the static web site; a published policy page would be a later web slice. Does not change.
- `docs/DECISIONS.md:228-232` ("David's decisions") — hosting region Sweden Central; cited as a source for the hosting statement, not edited.
- Root `CLAUDE.md` Structure table and `AGENTS.md` — would gain a `docs/legal/` row; outside this slice's ownership, flagged for the main session at landing (research §Implementation impact).

## Simplest Version Considered

The smallest version meeting the task: three bilingual files plus a questions file. This plan instead uses one file per language (research Alternative A rejected the bilingual form: hard to review and diff) and adds `docs/legal/README.md` as the single place for the banner legend, source key and box convention, so the six drafts do not each repeat a long key. Nothing else is added: no script, no web page, no store text.

## Implementation Checklist

### [ ] Phase 1: Shared conventions and the questions file

<!-- parallelizable: false -->

- [ ] Step 1.1: Write `docs/legal/README.md`
  - Content: (a) banner block (below, "Banner"); (b) list of the eight files with one line each; (c) source key table: key → platform path under `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/` (SPEC, DPIA, DM, RET, SP, TM, AIR, AIU, D6, D8) plus DEC → `docs/DECISIONS.md`; (d) tag form `[Source: KEY ref; KEY ref]`, where ref is a stable id (AC-n.n, section number, row name, Q-P id, M/R/T/C id) and a line number may be added; (e) box legend: `> **OPEN QUESTION FOR COUNSEL (Qn)**` / `> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Qn)**` and the status words PROPOSED, OPEN, NOT SET, NOT CHOSEN, pending, Decided, In spec, carried verbatim from RET and SP; (f) reviewer line `Reviewed by counsel: ____ Date: ____` left blank (research Open points 6); (g) note that the Danish files are a machine-drafted translation to be checked (research Assumption 5); (h) note that the root CLAUDE.md/AGENTS.md rows are flagged for landing.
  - Banner (first lines of every file in `docs/legal/`, after the H1): `**Status: DRAFT. Not reviewed by counsel. Not published. Not legal advice.** First draft for legal review (SPEC AC-9.4; TM 5A C3). Nothing here states that CoTraining is GDPR compliant [Source: DM header; DPIA header]. The processing described is intended processing: under D6 the camera loop is locked until conditions C1 to C4 close [Source: D6; D8].` Danish files carry the same in Danish, beginning `**Status: UDKAST.**`.
  - Why: user requirement "Mark every file as a DRAFT"; research §Conventions Observed; research Assumption 1, 3, 5.
  - Success: file exists; banner present; source key lists all 11 keys.
  - Validation: `grep -c "DRAFT" docs/legal/README.md` ≥ 1 (manual read for content).

- [ ] Step 1.2: Write `docs/legal/QUESTIONS-FOR-COUNSEL.md` (English, research Assumption 2)
  - Sections: banner; "How to use" (one paragraph: David hands this file and the six drafts to counsel, C3); **Condition mapping table** copied from research §Numbering clash (columns Task label | Subject | THREAT-MODEL 5A | DPIA §9 | AI-RISK §8 | Q-ids) including the DPIA-only rows C-4, C-6, C-7, C-8; then numbered questions **Q1..Q18**, each with: the question, why it matters (one sentence), the source tags, which drafts box it (file + section number), and "Decided by: counsel" or "Decided by: David" (business decisions).
  - Fixed numbering (the drafts reference these ids):
    - Q1 Controller identity and joint controllership with the partner [Q-P1, Q-P10; DM §1 notes]
    - Q2 Legal basis for the user's own capture: consent per Start vs contract; withdrawal; what a decliner can do [Q-P2; DPIA R-13, §6 Withdrawal]
    - Q3 Bystanders: no basis identified; household exemption claim; fallbacks named by AIR (prompt path only, user-taken snaps, no back camera) [TM C1; DPIA C-1, R-2; AIR C1; Q-P3; SPEC Q3; DM bystander row]
    - Q4 Minors 16 and 17: floor, Art. 8 and Danish digital age of consent, 18+ or same-age-band pairing, stronger age gate, illegal-content procedure [TM C2, T2; DPIA C-2, R-3; AIR C2; Q-P5; SPEC Q6]
    - Q5 Consent wording at Start, the stored record (text version and locale), partner's receive-consent at signing [TM C4, T8; DPIA C-5; AIR C4; Q-P2, Q-P10; SPEC Q2, AC-9.5, AC-2.3]
    - Q6 Counsel not yet engaged; who reviews; Danish specifics and DPO; the terms' liability, governing law and venue, on which the record holds no position [TM C3; DPIA C-3; AIR C3; Q-P9; SPEC O4]
    - Q7 Erasure against the append-only event log and the admin queue (met on paper by ADR 0005) [TM C5, T9, T13; DEC ADR 0005]
    - Q8 Attestation and no auto-approve with missed moments before WP11; auto-approval at timeout as automated decision [TM C6, T4, T20; SPEC Q9, AC-5.3; DPIA §1 row 6, §6]
    - Q9 Intimate places and images; blur by default, retract, pre-session reminder (M4, M5, M6) [DPIA C-4, R-1, M4-M6, O-P1; TM T1] — Decided by: David (O-P1), then counsel
    - Q10 Incidental Art. 9 data in snaps [Q-P4; DM Art. 9 row]
    - Q11 Camera and live preview between moments (variant B) [DPIA C-8, R-14; TM T16; Q-P11]
    - Q12 Art. 36 prior consultation [DPIA C-6]
    - Q13 DPAs (Art. 28) pending; Art. 30 record field list to confirm [DPIA C-7; SP header, Register actions]
    - Q14 Retention not set or proposed: chat (Q-P6), partner's copy on deletion (Q-P7), every PROPOSED/OPEN RET row, crash reports [RET; Q-P6, Q-P7]
    - Q15 Analytics basis and consent screen; transfers to Expo, Apple, Google; email and crash providers not chosen [Q-P8; SP rows Expo, Apple, Google, email, crash; SP O-P2]
    - Q16 Model moderation of intimate imagery (not built) [AIR C5, W1; AIU rule 5] — Decided by: David before WP9
    - Q17 Manual check-in path: stays for real users after the gate, or test-only [D8] — Decided by: David
    - Q18 Controller contact details, complaint route to the supervisory authority (general GDPR knowledge, not in the record) [research Open points 12]
  - Closing section "For David before publication" (not for counsel): engage counsel (C3), supply controller details, choose email and crash providers (SP O-P2), sign DPAs (DPIA C-7), decide Q9, Q16, Q17 (research Open Decisions last bullet).
  - Why: user requirement "Add a docs/legal/QUESTIONS-FOR-COUNSEL.md listing every open legal question with its source (THREAT-MODEL C1 to C6, DPIA)"; research §Numbering clash, §Open legal points 1-12.
  - Success: Q1..Q18 present, each with at least one `[Source: …]`; mapping table has rows C1-C6 and C-4, C-6, C-7, C-8.
  - Validation: `grep -c "^### Q" docs/legal/QUESTIONS-FOR-COUNSEL.md` = 18; `grep -c "Source:" docs/legal/QUESTIONS-FOR-COUNSEL.md` ≥ 18.

### [ ] Phase 2: English drafts

<!-- parallelizable: false -->

Rules for every statement in Phase 2 and 3: one claim per sentence or table row, each ending with a `[Source: …]` tag drawn from research §Facts; a fact the research lists as not decided is never written as a promise, only inside a box naming its Q-id; retention and sub-processor statuses are copied verbatim; no number is rounded or restated (research Assumption 6); every "will" is phrased as the intended design ("CoTraining is designed to …") because nothing runs yet (D6).

- [ ] Step 2.1: Write `docs/legal/privacy-policy.en.md`
  - Numbered sections (H2, same numbers in Danish):
    1. Status and who we are — banner; controller "DSG-IT (David), to be confirmed" [DM §1; Q-P1]; contact `[contact address to be supplied]`; box Q1, Q18.
    2. What CoTraining does — pact, Start, live session [DPIA §2; SPEC AC-2.3].
    3. Automatic camera capture — 2 to 3 random moments; app open: automatic with camera-live indicator and shutter cue; background: loud prompt, window about 2 minutes; no choosing, skipping or previewing moments; never in background silently, never outside a live session [DPIA §2; SPEC non-goal 12, AC-4.8, AC-4.10; TM T17]. Both cameras, dual or sequential within `dual_capture_max_gap_ms`, `capture_mode` recorded [AC-4.9]. Photos only; no video or audio; no face recognition or content analysis; EXIF and location stripped; no gallery upload [DPIA §3; AC-4.2, AC-4.14]. OS and in-app camera indicators never suppressed [AC-4.11]. Live preview never stored or sent [DM row Live camera preview; RET row]; box Q11 (camera on between moments). Partner cannot trigger the camera [TM T3].
    4. People in the background (bystanders) — box Q3 only, stating the record found no basis and the automatic path cannot launch in its current form without one [DPIA R-2, DPIA §… "If no basis can be found"; TM C1].
    5. Blur, retract and report — report and block on every snap, chat message and profile, 24-hour review target, blocking ends pact and live session [AC-9.1]; a reported snap hidden pending review [DPIA M7, "In spec, extended"]. Blur by default, retract (time-boxed, counted as missed, `user_retracted`), pre-session reminder: bracketed alternatives inside box Q9 [TM T1; DPIA M4-M6, §5A].
    6. Consent at Start and the partner's receive-consent — consent sheet content and storage in `session_started` with text version and locale; Start button is the acknowledgement; camera permission with purpose string before first Start [AC-9.5; TM T8]; signing the pact states each partner receives automatic snaps [AC-2.3]; box Q5 and Q2 (basis, withdrawal).
    7. Age — 16+ confirmation stored as an event [AC-1.5]; stakes 18+ and not in the MVP [SPEC stakes; DM §3A]; box Q4.
    8. Manual check-in (no photo) — planned session started and ended by hand, submitted with no photo, partner approves or disputes, verdict/week close/streak run on it; data is the session row only (`started_at`, `ended_at`, `planned_minutes`, status), proposed basis 6(1)(b) [D8; DM row Session; DEC W3 D8 note]; the camera questions do not arise for it [research §Manual check-in]; box Q17.
    9. What we process and why — table built from DM §1 rows used by the MVP (category | purpose | proposed basis | retention ref), headed "Legal bases are proposals for counsel to confirm, not decisions" [DM:11]; box Q2, Q10.
    10. Who receives data — partner; sub-processor table from SP verbatim (Azure Sweden Central; Expo push relay US-based, to confirm; Apple and Google, also own controllers; PostHog Cloud EU; email NOT CHOSEN; crash NOT CHOSEN; realtime inside API container, no separate processor; payment WP11 only, not MVP), DPAs "pending" [SP rows, header; DEC David's decisions hosting]; box Q13, Q15.
    11. No AI processing of your content — no AI provider; no face detection, content scoring, training use, AI replies or automated action from a model output [SP "AI processing"; AIU rules 1-5; AGENTS.md Boundaries]; box Q16.
    12. How long we keep it — retention table from RET rows with status words verbatim (snaps 90 days Decided; owner/leaver delete at once; account deletion at once; chat NOT SET; account data within 30 days of `DELETE /me`; inactive PROPOSED 12/13 months; invites, outbox, reports, reported snap, analytics PROPOSED; logs and IP 30 days Decided; backups 7 days Decided; crash OPEN; device cache PROPOSED; preview never kept PROPOSED) [RET rows]; no snap expires sooner than 90 days, viewing never deletes, no disappearing snaps [SPEC non-goals 11, 15; DPIA M12, M14]; box Q14.
    13. Your rights — export `POST /me/export` and deletion `DELETE /me` within 30 days, blobs removed at once, events anonymised, backups age out in 7 days [AC-9.2; DEC ADR 0005; RET "Erasure and backups"]; partner's copy box Q14 (Q-P7); erasure vs log box Q7; complaint route box Q18.
    14. Security — private container, signed 5-minute URLs, encryption at rest, member-only 404, managed identity, no storage key [DPIA M15; AC-4.1 to AC-4.4; AC-X7].
    15. Changes and review — draft status, reviewer line blank.
  - Why: user requirements (camera capture, bystanders, blur, retract, report, 16+, consent, retention, sub-processors, manual path); research §Facts, §Open legal points.
  - Success: 15 numbered H2 sections; every non-heading, non-box paragraph and table row carries a `[Source:` tag; boxes for Q1-Q5, Q7, Q9-Q11, Q13-Q18 present.
  - Validation: `grep -c "^## " docs/legal/privacy-policy.en.md` = 15 (plus manual traceability pass, Step 4.3).

- [ ] Step 2.2: Write `docs/legal/terms-of-use.en.md`
  - Numbered sections:
    1. Status and the parties — banner; provider "DSG-IT (David), to be confirmed"; box Q1.
    2. Eligibility — 16+ confirmation [AC-1.5]; stakes 18+ not offered in the MVP [DM §3A]; box Q4.
    3. The pact and sessions — pact, Start, partner approves or disputes, auto-approval at timeout [DPIA §2; AC-5.3]; box Q8.
    4. Automatic snaps — what you agree to when you sign a pact and press Start (short form of policy §3 and §6, same sources) [AC-2.3, AC-9.5]; you cannot choose, skip or preview moments [SPEC non-goal 12]; box Q5.
    5. Other people — draft clause, boxed: do not use the app in changing rooms or toilets or photograph others (DPIA M4, "New, add to AC-9.5", a proposal) inside box Q9; bystander point box Q3.
    6. Sharing and screenshots — screenshots cannot be prevented; the terms forbid sharing another member's snaps [SPEC non-goal 15; DPIA M14; RET:34].
    7. Reporting, blocking and moderation — AC-9.1 statements; reported snap hidden pending review [DPIA M7]; blur/retract alternatives box Q9; model moderation box Q16.
    8. Manual check-in — D8 description; box Q17.
    9. Deleting content and your account — AC-9.3, AC-9.2 [ADR 0005]; box Q7, Q14.
    10. Prohibited use — only what the record forbids: sharing snaps [DPIA M14], photographing others / intimate places as a boxed draft clause [DPIA M4; Q9]; no invented rules.
    11. Liability, governing law, disputes — one box only: `OPEN QUESTION FOR COUNSEL (Q6)` stating the record contains no position on liability, law or venue; no clause written.
    12. Changes and review — draft status, reviewer line blank.
  - Why: user requirements; research §Facts; research Alternative B (no invented positions).
  - Success: 12 numbered H2 sections; section 11 holds only a box; every statement tagged.
  - Validation: `grep -c "^## " docs/legal/terms-of-use.en.md` = 12.

- [ ] Step 2.3: Write `docs/legal/records-of-processing.en.md` (Art. 30 controller record)
  - Header box Q13: the Art. 30(1) field list below is general knowledge, counsel to confirm (research Assumption 4).
  - Part A, controller: name "DSG-IT (David), to be confirmed", contact `[to be supplied]`, DPO `[OPEN: Q6, Q-P9]`, joint controller box Q1.
  - Part B, one table per processing activity, columns: Activity | Purpose | Data subjects | Data categories | Recipients | Transfers | Retention (status verbatim) | Proposed legal basis | Security ref | Sources. Activities: (1) account and identity; (2) pacts and invites; (3) live session and consent record; (4) automatic snaps (both cameras); (5) manual check-in (no photo, D8); (6) verdicts, week close, streak; (7) chat, reactions, nudges; (8) reports, blocks, moderation queue; (9) push notifications; (10) analytics; (11) logs and IP; (12) backups; (13) device cache and live preview. Each row's cells come from DM §1 rows, RET rows and SP rows; bystanders appear as a data-subject category in (4) with "basis: none identified, see Q3" [DM bystander row; DPIA R-2].
  - Part C, out of the MVP record: stakes, escrow, KYC, payment provider (WP11) [DM §3A; SP payment row].
  - Part D, general security description: DPIA M15 list [same sources as policy §14].
  - Part E, data flow: one paragraph pointing to DM §3 with the flow in prose [DM §3].
  - Why: user requirement "records of processing (GDPR Article 30)"; research §Facts "Records of processing", DPIA C-7.
  - Success: 13 activities in Part B; every cell either sourced or OPEN/PROPOSED with a Q-id.
  - Validation: `grep -c "^### " docs/legal/records-of-processing.en.md` ≥ 13.

### [ ] Phase 3: Danish drafts

<!-- parallelizable: false -->

- [ ] Step 3.1: Write `docs/legal/privacy-policy.da.md` — Danish translation of Step 2.1, same section numbers and order, same `[Source: …]` tags unchanged (keys and ids are not translated), boxes as `ÅBENT SPØRGSMÅL TIL RÅDGIVER (Qn)`, status words kept in English in capitals (PROPOSED, OPEN …) with a Danish gloss in README; a line under the banner: "Maskinudkast til oversættelse; skal kontrolleres af rådgiver eller oversætter."
  - Why: user requirement "in Danish and English"; research Assumption 5.
  - Success: same H2 count as the English file (15); same Q-ids in the same sections.
  - Validation: `grep -c "^## " docs/legal/privacy-policy.da.md` = 15; `grep -o "(Q[0-9]*)" docs/legal/privacy-policy.en.md | sort -u` equals the same for `.da.md`.
- [ ] Step 3.2: Write `docs/legal/terms-of-use.da.md` — as 3.1 for Step 2.2 (12 sections).
  - Why / Success / Validation: as 3.1, H2 count 12, Q-id sets equal.
- [ ] Step 3.3: Write `docs/legal/records-of-processing.da.md` — as 3.1 for Step 2.3 (13 activities).
  - Why / Success / Validation: as 3.1, H3 count equal to the English file.

### [ ] Phase 4: DECISIONS.md section and traceability log

<!-- parallelizable: false -->

- [ ] Step 4.1: Insert `## Policy drafts (slice wp9-policy-drafts, 2026-12-22)` in `docs/DECISIONS.md` directly before `## David's decisions` (line 228 at 2064fd1), one blank line either side, LF.
  - Intro: "Taken unattended on the plan's recommendation; David may override any of them. Docs only: no code, nothing published or sent (D6)."
  - Numbered decisions, bold lead sentences: (1) one file per document per language; (2) source-tag form and README key; (3) box form and Q-numbering owned by QUESTIONS-FOR-COUNSEL.md; (4) undecided camera mitigations (blur, retract, reminder) appear only as boxed alternatives, never as features (AC-X12); (5) manual check-in described as a mode with box Q17; (6) statuses from RET and SP copied verbatim, so the drafts go stale when a period or provider is decided (re-read trigger, SP Register actions 4); (7) controller details are placeholders; (8) QUESTIONS-FOR-COUNSEL.md in English; Danish files marked machine-drafted; (9) root CLAUDE.md/AGENTS.md `docs/legal/` row left for the main session (ownership).
  - Why: user requirement "a new `Policy drafts (slice wp9-policy-drafts, 2026-12-22)` section"; research §Selected Approach pattern reference.
  - Success: `git diff docs/DECISIONS.md` shows only added lines, all inside the new section.
  - Validation: `git -C C:/dev/af-wt/wp9-policy-drafts diff --stat docs/DECISIONS.md` shows insertions only, 0 deletions.
- [ ] Step 4.2: Self-check for secret-scan shapes before staging: `grep -n -i -E "(password|secret|token|api ?key)[^|]*[:=]" docs/legal/*.md` and rewrite any hit as a table cell or a sentence without `:`/`=` followed by a value.
  - Why: research §Evidence scripts/secret-scan.mjs:20-39.
  - Success: no hit, or each hit reviewed and rewritten.
  - Validation: the grep command above.
- [ ] Step 4.3: Traceability pass in the changes log: a table per draft (section → source tags used → checked against the record file yes/no), opening each cited record file and confirming the id exists; any statement without a source is removed or boxed.
  - Why: user requirement "every claim in the drafts cites its source in the delivery record"; research Alternative D (manual pass instead of a script).
  - Success: table covers every section of the six drafts; no "no" left.
  - Validation: (manual verification)

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Stage the slice's files (staging only, never commit): `git -C C:/dev/af-wt/wp9-policy-drafts add docs/legal docs/DECISIONS.md`
- [ ] Step 5.2: Run `node scripts/secret-scan.mjs` (from the worktree) and expect exit 0.
- [ ] Step 5.3: Run `node scripts/check.mjs` (from the worktree) and expect exit 0. If a later step fails for an environment reason unrelated to docs (missing `uv`, `npm ci`, Bicep), record the step name and output in the changes log, rerun on `main`'s tree to show the same failure, and rely on 5.2 as the file-specific evidence (research §Evidence scripts/check.mjs).
- [ ] Step 5.4: Confirm nothing outside ownership changed: `git -C C:/dev/af-wt/wp9-policy-drafts status --short` lists only `docs/legal/*`, `docs/DECISIONS.md` and `.rpi-tracking/*`.
- [ ] Step 5.5: Fix minor issues inline (a missing tag, a heading-count mismatch between languages).
- [ ] Step 5.6: For anything beyond minor (a fact the record contradicts, a check failing on docs): stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement "Verification"
- The secret scan passes on the staged files — Command: `node scripts/secret-scan.mjs` — Traces to: user requirement "no secrets"; research §Evidence secret-scan
- Every file under `docs/legal/` carries the DRAFT banner — Command: `grep -L -E "DRAFT|UDKAST" docs/legal/*.md` prints nothing — Traces to: user requirement "Mark every file as a DRAFT"
- Eight files exist — Command: `ls docs/legal` lists README.md, QUESTIONS-FOR-COUNSEL.md and the six `<doc>.<en|da>.md` — Traces to: user requirement "under docs/legal/"
- Language parity by heading count and Q-ids — Command: the Step 3.x `grep -c "^## "` and `grep -o "(Q[0-9]*)" | sort -u` comparisons — Traces to: derived objective "identical section numbering"
- 18 questions in the questions file — Command: `grep -c "^### Q" docs/legal/QUESTIONS-FOR-COUNSEL.md` = 18 — Traces to: user requirement "listing every open legal question"
- Only owned paths changed — Command: `git -C C:/dev/af-wt/wp9-policy-drafts status --short` — Traces to: user requirement "File ownership"

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Every claim cites a delivery-record source that says it — How to verify: sample at least two statements per section against the cited record file; the changes-log traceability table is the index — Traces to: user requirement "every claim ... cites its source"
- No legal position is invented: bystanders, minors, consent wording, basis, liability appear only in boxes — How to verify: read sections policy 4, 6, 7, 9; terms 2, 5, 11 — Traces to: user requirement "rather than inventing a legal position"; research Alternative B
- The Danish text says the same as the English — How to verify: a Danish reader compares section by section (counsel or translator, after this slice) — Traces to: research Assumption 5
- Counsel review itself (AC-9.4 "a human reviews") — How to verify: outside this slice; David hands QUESTIONS-FOR-COUNSEL.md to counsel (C3) — Traces to: SPEC AC-9.4

## Testing

Docs-only slice: no behaviour exists to characterise and no code changes, so there is no characterisation test. The suites are `node scripts/check.mjs` (secret scan of the tracked tree and staged diff first, then the unchanged code steps) and `node scripts/secret-scan.mjs` alone. Negative control for the secret scan (Implement, in memory only, never written to the tree): confirm from `scripts/secret-scan.mjs:20-39` that a line shaped like a name containing "token" followed by a colon and an 8+ character value with a digit or hyphen would be flagged, which is why Step 4.2 searches for that shape; do not stage such a line. The traceability pass (Step 4.3) is the test of the "every claim cites" requirement.

Why it was not caught: N/A - change task, no defect to have been missed.

## Falsifiable Verification

- Every file in `docs/legal/` is marked DRAFT, not reviewed, not published. Fails when: `grep -L -E "DRAFT|UDKAST" docs/legal/*.md` prints a file name, or a file lacks "Not published"/"Ikke offentliggjort".
- The secret scan accepts the staged slice. Fails when: `node scripts/secret-scan.mjs` exits non-zero or prints a finding naming a `docs/legal/` path.
- The repository check passes. Fails when: `node scripts/check.mjs` exits non-zero at a step that reads docs (secret scan); an environment step failing identically on `main` is recorded, not hidden.
- The English and Danish drafts cover the same points. Fails when: H2 counts differ, or the sorted set of `(Qn)` ids in a `.en.md` file differs from its `.da.md` file.
- Every open question in a draft is listed in the questions file. Fails when: a `(Qn)` id in any draft has no `### Qn` heading in QUESTIONS-FOR-COUNSEL.md.
- The slice touched only its owned paths. Fails when: `git status --short` lists any path outside `docs/legal/`, `docs/DECISIONS.md` and `.rpi-tracking/`.
- DECISIONS.md gained one section and lost nothing. Fails when: `git diff --stat docs/DECISIONS.md` shows a deletion.

## Bug Class and Guard

N/A - change task, not a bug; no class count or guard applies.

## Risks

- A draft reads as a settled legal position (e.g. "the age floor is 16") — Mitigation: the Phase 2 rule (intended design wording; undecided points only in boxes); manual success criterion reads the named sections.
- Source tags cite an id that does not exist or does not say the statement — Mitigation: Step 4.3 opens each cited record file; reviewer samples.
- Prose trips `generic-assignment` (e.g. "push token: …") — Mitigation: Step 4.2 grep before staging; table cells with pipes.
- `node scripts/check.mjs` fails on environment steps unrelated to docs — Mitigation: Step 5.3 fallback (record, compare with `main`, secret scan alone as evidence).
- The record's PROPOSED/NOT CHOSEN states change and the drafts go stale — Mitigation: statuses verbatim plus DECISIONS decision 6 naming the re-read trigger.
- Danish translation inaccuracy — Mitigation: marked machine-drafted; counsel or translator checks.
- Real personal data or a real address creeps in — Mitigation: bracket placeholders only; no names beyond "DSG-IT (David)", which the record itself uses as presumed controller (DM §1).
- The worktree's stale `dom-game-projections` sibling affects nothing here (only the research gate script) — Mitigation: none needed for this slice.

## Open Decisions (resolve before implementing)

- Manual check-in path in the texts — Recommended: describe it as a mode of the product in all three texts with box Q17 asking David whether it stays for real users. Taken (unattended). Impact if deferred: the drafts would omit a required topic.
- Blur by default, retract, pre-session reminder — Recommended: bracketed alternatives inside box Q9, never written as features (AC-X12). Taken. Impact if deferred: none; David decides O-P1 later.
- Language of QUESTIONS-FOR-COUNSEL.md — Recommended: English only (record is English; counsel not yet named). Taken. Impact if deferred: a Danish copy can be added once counsel asks.
- Danish files marked machine-drafted translation — Recommended: yes. Taken.
- Terms §11 (liability, law, venue) — Recommended: a box only, no clause, because the record holds no position. Taken (planner's addition, follows research Alternative B). Impact if deferred: none.
- Root CLAUDE.md/AGENTS.md `docs/legal/` row — Recommended: left to the main session at landing (outside ownership). Impact if deferred: the structure table omits the folder until then.

## Out of Scope

- Any code, script or tag verifier — Reason: "Docs only: no code"; research Alternative D.
- Store UGC and account-deletion checklists, camera and permission usage strings — Reason: code and store work (WP9/WP10), research Potential Next Research.
- A published web page for the policy — Reason: nothing is published (D6); a later web slice.
- Contacting counsel, publishing, sending anything — Reason: D6 bounds; David does this (C3).
- Stakes, escrow, KYC, payment provider texts — Reason: WP11, outside the MVP records (DM §3A).
- Editing the platform delivery record or root CLAUDE.md/AGENTS.md — Reason: task "Do not edit anything in the platform repository"; file ownership.
- Fixing `scripts/already-shipped.mjs` on a prunable worktree — Reason: platform maintenance, research Potential Next Research.
