<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: research:wp9-policy-drafts -->
# Research: wp9-policy-drafts (first drafts of the privacy policy, terms of use and Art. 30 records, da and en)

**Commit:** 2064fd1348042c1a2cae59488b99a10dad612adf
**Branch:** run/wp9-policy-drafts
**Repo:** cotraining (worktree C:/dev/af-wt/wp9-policy-drafts of C:/dev/cotraining)
**Date:** 2026-12-22

SPEC AC-9.4 requires a privacy policy, terms and records of processing that cover automatic camera capture, and a human review of them. This slice writes the first drafts for counsel, under `docs/legal/`, plus a `QUESTIONS-FOR-COUNSEL.md`. Docs only. The legal questions that decide the texts (bystanders, minors, consent wording) are open, so the drafts state facts the record supports and mark each open point in a box. Research read the repository rules and the delivery record (paths below are under `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`, the platform, read-only). Source keys used in this file and proposed for the drafts: SPEC = SPEC.md, DPIA = DPIA.md, DM = DATA-MAP.md, RET = RETENTION.md, SP = SUB-PROCESSORS.md, TM = THREAT-MODEL.md, AIR = AI-RISK-ASSESSMENT.md, AIU = AI-USE-POLICY.md, D6 = decisions/2026-12-17-2.md, D8 = decisions/2026-12-21-1.md.

## Scope and Success Criteria

- Scope in: `docs/legal/` with six drafts (privacy policy, terms of use, records of processing, each in `da` and `en`), `docs/legal/QUESTIONS-FOR-COUNSEL.md`, an index `docs/legal/README.md`, and a new `Policy drafts (slice wp9-policy-drafts, 2026-12-22)` section in `docs/DECISIONS.md`.
- Scope out: any code; the store checklists and camera/permission usage strings of AC-9.4 (they are code and store work, not these texts); publishing; any contact with counsel; stakes, escrow and KYC (WP11, outside the MVP records, DM section 3A); editing the platform.
- Assumptions (nobody could be asked):
  1. One file per document per language (`<doc>.en.md`, `<doc>.da.md`) so counsel can hand either language to a reader on its own. The task asks for "Danish and English" and fixes no layout.
  2. `QUESTIONS-FOR-COUNSEL.md` is in English with Danish headings for each question group left out; the record it cites is English, and the lawyer is Danish-speaking only by assumption (O4 names no lawyer). Counsel can request a Danish copy.
  3. The controller is written as "DSG-IT (David), to be confirmed", because DM names DSG-IT the presumed controller and Q-P1 asks counsel to confirm. No postal address, CVR number or contact address exists in the record: placeholders in a marked box, not invented.
  4. Statements of law (GDPR article numbers: Art. 6, 8, 9, 13, 14, 26, 28, 30, 35, 36) are used only as the record uses them. The structure of Art. 30(1) is general knowledge, not read from a source today: the draft marks the Art. 30 field list "counsel to confirm" and no web check ran.
  5. The Danish text is a draft translation by the drafting agent; counsel or a translator reviews it. It is marked as such.
  6. Dates "Retention" and counts (for example "2 to 3 moments") are quoted from the record where the record gives them, with the source, and never rounded or restated.
- Success criteria for this research:
  - The planner can write six drafts and the questions file without re-reading the delivery record: every statement the drafts need is listed below with its source.
  - Every open legal point has a source and a box wording; the numbering clash between the three condition lists is resolved in one table.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --repo C:/dev/af-wt/wp9-policy-drafts` exited 2 (it ran `git grep` in the stale, prunable worktree `C:/dev/af-wt/dom-game-projections`: "not a git repository"), so the search was repeated by hand per the skill's fallback in the cotraining repo: `git log --all -i -F --grep` and `git log --all -S` for `docs/legal`, `QUESTIONS-FOR-COUNSEL`, `wp9-policy-drafts`, `privacy policy` (all empty); `git branch -a --list "*wp9*" "*policy*"` lists only the current branch `run/wp9-policy-drafts`; `git worktree list` (11 entries) and per worktree `git grep -i -F -l --untracked` for `QUESTIONS-FOR-COUNSEL` and `docs/legal` (empty in every worktree except the prunable one, which cannot be read); `docs/legal` does not exist at 2064fd1. The unreadable worktree is a gap, recorded here: its branch `run/dom-game-projections` is a domain-logic slice (DECISIONS.md:193) and unrelated.
- Task kind: change - STAGE-INPUT `taskKind` is `change`; the slice adds docs and one DECISIONS.md section to an existing repository, against an existing acceptance criterion (AC-9.4).
- Premise: CONFIRMED - (1) no `docs/legal` today: `ls docs docs/legal` at 2064fd1 shows `DECISIONS.md DEPLOY.md RELEASE-IOS.md adr` and "cannot access 'docs/legal'"; (2) `docs/DECISIONS.md` holds per-slice sections in the form `## W3 decisions (slice <name>, <date>)` (lines 17 to 213) followed by `## David's decisions` (line 228) and `## Spec inconsistencies and their resolution` (line 234); (3) AC-9.4 requires the three texts to exist, cover automatic capture and be human-reviewed (SPEC:223); (4) `node scripts/check.mjs` begins with the secret scan of the tracked tree and the staged diff (scripts/check.mjs:3, CLAUDE.md Commands); (5) the camera loop is locked until C1 to C4 close and the manual check-in path exists as a pre-gate mode (D8, CLAUDE.md "D6 bounds").

## Research Questions

1. What do the repository rules (CLAUDE.md, AGENTS.md, DECISIONS.md) allow and require for a docs-only slice?
2. Which facts about the processing can each draft state, with which source?
3. Which points are legally open, with what source, and in which box wording?
4. How do the three condition numberings (TM C1-C6, DPIA C-1..C-8, AIR C1-C5, and the Q-P list) map, so the questions file has one list?
5. What does the manual check-in path (D8) change in each text?
6. What could make `node scripts/check.mjs` fail on prose?

## Selected Approach

Six single-language drafts plus one questions file and one index, each statement carrying an inline source tag, each open point in a boxed blockquote that begins `OPEN QUESTION FOR COUNSEL`, and one DECISIONS.md section recording the choices.

**Rationale:** The record is explicit that no agent states a legal position: DM header ("Nothing here states that the product is GDPR compliant"), DPIA header ("Not legal advice"), AIR section 8 ("None of these is answered by an agent"). A draft that quotes decided facts with their source and boxes the undecided ones is the only form that satisfies the task's "every statement traces" rule and AC-9.4's "a human reviews". Separate files per language keep each short enough to review and keep the Danish and English claims comparable line by line.

**Pattern reference:** DATA-MAP.md's own style ("Legal bases are proposals for counsel to confirm, not decisions", DM:11, OPEN marked in the table) and the per-slice section form of DECISIONS.md (for example the section opened at DECISIONS.md:178, closing "Taken unattended on the plan's recommendation; David may override any of them", DECISIONS.md:180).

**Implementation impact (preview, not a plan):**

- `docs/legal/README.md`: index, status banner, source key, how to read a box.
- `docs/legal/privacy-policy.en.md`, `privacy-policy.da.md`.
- `docs/legal/terms-of-use.en.md`, `terms-of-use.da.md`.
- `docs/legal/records-of-processing.en.md`, `records-of-processing.da.md` (Art. 30 controller record, table form after DM section 1).
- `docs/legal/QUESTIONS-FOR-COUNSEL.md`.
- `docs/DECISIONS.md`: one new section before `## David's decisions` (line 228).
- Root `CLAUDE.md` Structure table row `docs/` and `AGENTS.md` are outside this slice's ownership: flag for the main session at landing (same note as DECISIONS.md W3 decision 10, line 227).

## Evidence

### Codebase

- CLAUDE.md "Rules" and AGENTS.md "Boundaries" - no secrets; synthetic data only (AC-X10); D6 bounds (no camera, upload, queue, push or realtime I/O and no real users until C1 to C4 close and S-1 to S-3 pass); AC-X12 stop for David on a new category of personal data or a change to when or how the camera is used; no git remote, nothing pushed or published. Consequence: the drafts describe the intended processing and never state that it is happening; every draft is headed DRAFT, not published.
- AGENTS.md "Boundaries", AI-RISK section 3 prohibitions - no face detection or recognition, no content scoring, no training use of snaps or chat, no AI replies, no automated action on a user from a model output. The privacy policy can state "no AI processing" with source AIU rows 1 to 5 and SP "AI processing".
- docs/DECISIONS.md:17-213 - slice sections are numbered lists, each decision a bold lead sentence; line 180 "Taken unattended on the plan's recommendation; David may override any of them" closes the intro of each. The new section follows this form.
- docs/DECISIONS.md:228-232 - "David's decisions" holds O1 (bundle id `dk.dsgit.cotraining`), hosting in Azure subscription `AgentFabrikken-Central`, resource group `rg-cotraining`, region swedencentral; `decommissionDate` 2027-03-21. Usable as the hosting fact (Sweden Central) with a DM/SP cross-source; the subscription and group names are not needed in a public text and are left out.
- docs/DECISIONS.md:213-226 (W3 `wp0-web-static`) - the static web site exists; any published policy page is a later web slice, outside this one.
- scripts/secret-scan.mjs:20-39 - the rule `generic-assignment` flags a name containing `password|secret|token|api key` followed by `:` or `=` and a bare, whitespace-free value of 8 or more characters with a character outside letters, `_` and `.` that ends the line, or a quoted one. Prose such as "push token: Expo" (5 letters) passes; "refresh token: 30-day-expiry" would not. The drafts avoid `token: <word>` lines; they use table cells with a pipe, not a colon. `url-credentials` flags `scheme://user:pass@`; no URLs with credentials appear. Placeholders for the controller's e-mail use a bracket form `[contact address to be supplied]`, never an address (no real personal data, and an address is not needed).
- scripts/check.mjs:1-12 - `node scripts/check.mjs` (= `--fast`) runs the secret scan first, then the scripts, infra, Python, contracts, mobile and web steps. A docs-only slice should leave every later step unchanged; the main steps need `uv`, `npm ci` and a Bicep CLI (CLAUDE.md Commands). If an environment step fails for a reason unrelated to docs, the plan records which step and runs `node scripts/secret-scan.mjs` alone as the file-specific evidence.

### Facts each draft may state (all from the platform delivery record)

Processing and consent:

- Two partners sign a pact; a Start begins a live session; at 2 to 3 random moments both cameras take a snap, automatically with the app open (camera-live indicator and a shutter cue always visible), or after a tap on a loud prompt with a window of about 2 minutes when the app is in the background; the user cannot choose, skip or preview the moments (DPIA section 2; SPEC non-goal 12, SPEC:93; AC-4.8, AC-4.10 at SPEC:162-164). Nothing is captured in the background, never silently, never outside a live session (SPEC:93, TM T17).
- Both cameras, dual capture simultaneously where the device allows, otherwise one after the other within `dual_capture_max_gap_ms`; each snap records `capture_mode` (AC-4.9, SPEC:163). Photos only, no video, no audio; no face recognition or content analysis; EXIF and location stripped (DPIA section 3, AC-4.2 at SPEC:156); no gallery upload (AC-4.14, SPEC:171).
- The partner receives the snaps as they happen and then as a set with a missed count, and approves or disputes (DPIA section 2; AC-5.3 for auto-approval at SPEC:178). The partner cannot trigger the camera: no remote start, no partner-initiated capture (TM T3, TM:46).
- Camera-live indicator and OS indicator never suppressed (AC-4.11, SPEC:165). Variant B keeps a live preview between moments, never stored or sent (DM row "Live camera preview"; RET row "Live camera preview frames"); whether the camera stays on between moments is not decided (TM T16 at TM:67, DPIA C-8).
- Consent at Start: a sheet in the user's language saying snaps are taken with both cameras at random moments until the session ends, only while the app is open or when you answer a prompt, the partner sees them, and they are kept 90 days; the Start button is the acknowledgement and is stored in `session_started` with the text version and locale (AC-9.5 at SPEC:224; TM T8 at TM:56). The camera permission is requested with a purpose string before the first Start (AC-9.5). Signing the pact states that each partner receives automatic snaps (AC-2.3, SPEC:137).
- Pre-session reminder not to use the app in changing rooms or toilets or to photograph others: DPIA M4 is labelled "New, add to AC-9.5" and so is a proposal, not in the spec (DPIA:68). The drafts may state it in the terms as a draft clause in a box, not as a feature.
- Age: 16+ confirmation, stored as an event (AC-1.5, SPEC:131); 18+ for stakes (SPEC:252); stakes not in the MVP (DM section 3A). The floor itself is open (C2).
- Blur by default for the back image, retract (time-boxed, counted as missed, reason `user_retracted`), per-snap report: TM T1 "Recommended, David decides" (TM:44) and DPIA M5/M6 "for David (O-P1)" (DPIA:69-70). Not decided and not drawn (DPIA section 5A). Therefore each appears as a bracketed alternative in a box, never as a promise. Report and block on every snap, chat message and profile, 24-hour review target, blocking ends the pact and a live session: in spec (AC-9.1, SPEC:220). A reported snap hidden pending review is "In spec, extended" (DPIA M7:71).
- Own delete at once for a sender and for a leaving member (AC-9.3, SPEC:222); no snap expires sooner than 90 days, viewing never deletes one, no disappearing snaps, screenshots cannot be prevented, and the terms forbid sharing (SPEC:92 non-goal 11, SPEC:96 non-goal 15, DPIA M12 and M14, RET:34).
- Export (`POST /me/export`) and deletion (`DELETE /me`) within 30 days; blobs removed at once; events anonymised (AC-9.2, SPEC:221; ADR 0005 mechanism, DECISIONS.md:5-13). Backups age out in 7 days and the policy says so (RET "Erasure and backups, stated honestly", RET:34).

Retention (RET rows, each status carried over as written):

- Snaps and chat snaps 90 days then `expired` and the blob deleted, metadata kept (RET row 1, "Decided"); deleted by owner or leaving member at once (RET row 2); on account deletion at once (RET row 3).
- Chat messages, reactions, nudges: NOT SET (RET row 4, Q-P6); proposal "pact life".
- Account data: until deletion, within 30 days of `DELETE /me` (RET row 8); inactive accounts: PROPOSED 12 months warn, 13 delete (RET row 9); invites 30 days after expiry PROPOSED; outbox 30 days PROPOSED; reports and blocks 12 months after closing PROPOSED; reported snap held until closing plus 30 days PROPOSED; logs and IP 30 days (Decided, brief); PostgreSQL backups 7 days (Decided, brief); analytics 12 months PROPOSED; crash reports OPEN; device snap cache deleted after view or upload, on logout and on account deletion, excluded from OS backup (PROPOSED); preview frames never kept (PROPOSED).
- The drafts show a retention figure as decided only where RET says "Decided" or "In spec"; every PROPOSED or OPEN row is shown with that word and a box.

Recipients and sub-processors (SP rows, all Art. 28 DPAs "pending"):

- Microsoft Azure (Container Apps, PostgreSQL, Blob and Queue, Log Analytics), Sweden Central, holds snaps; Expo (push relay, US-based, relay location and transfer mechanism to confirm); Apple (APNs, Sign in with Apple) and Google (FCM, Google Sign-In), each also a controller for its own account; PostHog Cloud EU (analytics, consent screen needed, Q-P8); email sender for magic links, NOT CHOSEN; crash reporting, NOT CHOSEN; GitHub and the stores hold no user data or developer and tester data only; payment provider WP11 only, not in the MVP records; realtime in the API container, no separate processor (SP:14).
- No AI provider in the product (SP "AI processing"; AIU rule 1).

Records of processing (the Art. 30 controller record): DM section 1 is the source of the categories, purposes, bases, recipients, location and retention for 30 data elements; DM section 3 gives the flow; DM section 3A the scope notes. DPIA C-7 states "Art. 28 DPAs recorded and the Art. 30 record exists (AC-9.4)" is closed by David before any beta. The record cannot name security measures from a source other than DPIA M-list, SPEC AC-4.1 to AC-4.4, AC-X7 and TM mitigations (private container, signed 5-minute URLs, encryption at rest, member-only 404, managed identity, no storage key: DPIA M15 at DPIA:79).

Manual check-in path (D8):

- A planned session is started and ended by hand and submitted with no photo; the partner approves or disputes; `auto_verdict`, week close and the streak run on it; no camera, media, push or realtime I/O; testers are David and his own synthetic accounts, never real users (D8 decision line).
- The path is "a pre-gate mode of WP5"; SPEC does not describe it yet ("SPEC gets the manual path ... when that wave is cut", D8 effect). A manual check-in with zero snaps is a session like any other (DECISIONS.md:189 "cotraining-D8: a manual check-in with zero snaps is a session like any other").
- Data of a manual check-in is the session row only: `started_at`, `ended_at`, `planned_minutes`, status (DM row "Session", DM:21), proposed basis 6(1)(b). No image, so the bystander, minor-capture and camera-consent questions do not arise for it; the questions about training pattern, retention and the partner's view still do (DM:21, DPIA R-6).
- Whether the manual path stays for real users after the gate, or is a test-only mode, is not stated anywhere (D8 names testers only). The drafts therefore describe the manual path as a described mode and box the question to David (see Open Decisions).

### Numbering clash: one list for the questions file

Three sources number "conditions" differently; the questions file lists each with all its aliases so a lawyer can match them:

| Task label | Subject | THREAT-MODEL 5A | DPIA section 9 | AI-RISK section 8 | Q-ids |
|---|---|---|---|---|---|
| C1 | Bystanders: no legal basis found | C1 (TM:116) | C-1 (DPIA:124) | C1 (AIR:82) | Q-P3, SPEC Q3, DPIA R-2, TM T1 |
| C2 | Minors 16 and 17 | C2 (TM:117) | C-2 (DPIA:125) | C2 | Q-P5, SPEC Q6, DPIA R-3, TM T2 |
| C3 | No counsel engaged / no reading | C3 (TM:118) | C-3 (DPIA:126) | C3 | Q-P1, Q-P9, SPEC O4 |
| C4 | Consent at Start and partner's receive-consent | C4 (TM:119) | C-5 (DPIA:128) | C4 (legal basis, consent design) | Q-P2, Q-P10, SPEC Q2, TM T8 |
| C5 | Erasure against the append-only log, admin queue | C5 (TM:120, architect, met on paper) | not listed | C5 is moderation of intimate imagery (AIR:86), a different item | TM T9, T13, ADR 0005 |
| C6 | Attestation, no auto-approve with missed (before WP11) | C6 (TM:121) | not listed | not listed | TM T4, T20, SPEC Q9 |

Also DPIA-only: C-4 (intimate places, M5 and M6, O-P1), C-6 (Art. 36 prior consultation), C-7 (DPAs and Art. 30 record), C-8 (camera between moments). The task's "C1 to C4" uses the THREAT-MODEL and AI-RISK numbering; the DPIA uses C-5 for consent. The questions file needs a mapping table; this is the only place the numbering differs, and it is a documented ambiguity, not a record error.

### Open legal points that need a box (all with source)

1. Controller, joint controllership with the partner (Q-P1, Q-P10; DM:69, DM:77).
2. Legal basis for the user's own capture: consent per Start versus contract; what a decliner can do (Q-P2; DM:70; DPIA R-13, section 6 "Withdrawal").
3. Bystanders: no basis identified (C1; Q-P3; DM:24, DM:71; DPIA R-2 "High (no basis identified)"). Fallbacks named by AIR: prompt path only, user-taken snaps, or no back camera (AIR:82). Household exemption does not cover the controller's processing (DM:46, a claim for counsel to confirm).
4. Minors 16 to 17 (C2; Q-P5; DM:45; TM T2: 18+ or same-age-band pairs, a stronger gate than a checkbox, a written illegal-content procedure for the admin queue); GDPR Art. 8 and the Danish digital age of consent named in TM:45 and SPEC:402, not asserted.
5. Consent wording at Start, the stored record, the partner's receive-consent (C4; TM:102, TM:119, SPEC Q2 at SPEC:398).
6. Counsel not engaged (C3; TM:118; SPEC O4). The drafts carry a line for the reviewer's name and date, blank.
7. Art. 9 incidental data (Q-P4; DM:44), intimate images (DPIA R-1; O-P1), preview between moments (Q-P11; DPIA R-14; TM T16).
8. Chat retention (Q-P6), partner's copy on deletion (Q-P7), analytics basis and consent (Q-P8), Danish specifics and DPO (Q-P9), Art. 36 (DPIA C-6).
9. Auto-approval at the timeout as an automated decision (DPIA section 1 row 6, section 6 last row; SPEC Q9). Not a legal-effect decision per the DPIA, "counsel to confirm".
10. Transfers: Expo, Apple, Google mechanisms to confirm (SP rows 10 to 12; SP "Register actions" 3); email and crash providers not chosen (SP rows 15, 16; O-P2); DPAs pending (SP header).
11. Moderation of intimate imagery by a model: AIR C5 / W1; not built; David decides before WP9 (AIR:86, AIU rule 5).
12. Contact address, controller identity details, complaint route to Datatilsynet: not in the record; placeholders (assumption 3). The mention that a person may complain to the supervisory authority is general GDPR knowledge, not read from the record; the drafts include it only in a box marked "counsel to confirm".

### Conventions Observed

- Marking an undecided point: OPEN in tables (DM:11, DM:18, DM:31), PROPOSED (RET header, "Periods marked PROPOSED are the analyst's, not decided") - the drafts reuse these two words and add the box.
- Status banner: "Status: DRAFT, flagged for DPO and legal review; not signed ... Not legal advice" (DPIA:5; DM:5; SP:5; RET:5). The drafts begin with the same banner plus "not reviewed by counsel, not published".
- Provenance line: markdown artefacts carry a skill line in the delivery record (DPIA:2). The drafts in `docs/legal/` are repository docs, not skill artefacts; the implementer's skill line goes in the changes log (rpi-conventions "Provenance line"), not in the policy drafts.
- Docs ship with the code and are LF (AGENTS.md "Conventions").
- Synthetic names only: `user-synthetic-a`, `pact-demo-1` (CLAUDE.md); the drafts need no sample names.

## Alternatives Evaluated

### Alternative A: one bilingual file per document (da and en side by side)

- Summary: three files, each with both languages in two columns or two halves.
- Pros: one place per document; parity visible.
- Cons: long lines; Markdown tables with two languages are hard to diff; counsel reading one language still scrolls past the other; a review comment on one language shifts the other.
- Rejected because: the task says "in Danish and English" without a layout, and the delivery record's own files are single-language English; one file per language keeps each reviewable by a lawyer in the language they read, and the planner can still check parity by headings (the plan gives identical heading numbers in each language).

### Alternative B: write a decided legal position where the record leans one way

- Summary: for example write "bystanders are protected by the legitimate-interest basis" or "the age floor is 16" as a settled clause.
- Pros: reads like a finished policy.
- Cons: invents a legal position; the DPIA says no basis was found (R-2) and the age rule is open (R-3); the task forbids it.
- Rejected because: DPIA:115 ("If no basis can be found for bystanders, the automatic path in its current form cannot launch"), DM:46, TM:127 and the task text itself.

### Alternative C: draft only the open-question list and leave the texts as templates

- Summary: headings and placeholders only.
- Pros: nothing to get wrong.
- Cons: AC-9.4 asks for texts that "cover automatic camera capture" and counsel needs prose to review, not an outline; most of the content is decided and sourceable (consent sheet, retention, sub-processors).
- Rejected because: SPEC:223 and the task's "first drafts".

### Alternative D: add a test or script that checks every statement for a source tag

- Summary: a small verifier for the tags.
- Pros: mechanical traceability.
- Cons: the task says "Docs only: no code" and file ownership excludes `scripts/`.
- Rejected because: the task's file-ownership line; the plan instead includes a manual traceability pass (a table of statement groups to source) in the changes log, and the reviewer samples it.

## Open Decisions for the User

- Manual check-in path in the legal texts - the record does not say whether it stays available to real users after the gate or is test-only (D8 names David and synthetic accounts only; SPEC has no text for it). Options: (a) describe it as an ordinary mode of using the product in all three texts, with a box asking David; (b) leave it out of the public-facing texts and mention it only in the questions file. Recommendation: (a): the task requires covering it, it carries no camera data, and the box lets David decide. Taken as (a) unless overridden.
- Pre-session reminder (DPIA M4) and the retract, blur and per-snap report options (TM T1, DPIA M5/M6) - not decided. Options: present as bracketed alternatives in a box (recommended); or leave them out of the texts. Recommendation: the box, because AC-X12 makes any change to how the camera is used David's decision and the drafts must not pre-empt it.
- Language of `QUESTIONS-FOR-COUNSEL.md` - English only (recommended; the record is English) or bilingual. Cost of bilingual: a second copy to keep in step; counsel is not yet named (C3).
- Whether the Danish files are marked "machine-drafted translation, to be checked" - recommended, and taken as such.
- For David before publication, not for this slice: engage counsel (C3), supply the controller's details, choose the email and crash providers (SP O-P2), sign the DPAs (DPIA C-7). Listed in the questions file.

## Potential Next Research

- A published web page for the policy and terms - Reason: `apps/web` is a static export (DECISIONS.md:213-226) and AC-9.4 later needs the texts reachable; out of scope here as no code and nothing published. Reference: SPEC AC-9.4, AC-10.x store listing.
- App-store UGC and account-deletion checklists and the camera and permission usage strings - Reason: AC-9.4 names them; they are code and store work (WP9 and WP10), not these texts. Reference: SPEC:223, SPEC Q4 (store policy on camera use that the user does not trigger, SP:18).
- Re-read of SP and RET when a provider is chosen or a PROPOSED period is decided - Reason: the drafts carry those states verbatim and go stale at once. Reference: SP "Register actions" item 4.
- Platform `scripts/already-shipped.mjs` aborts on a prunable worktree of the same repository (exit 2, `dom-game-projections`) - Reason: a stale worktree turns a gate into UNKNOWN for every slice of the wave. Reference: the output recorded under Start Gates; for the platform maintainers, not this slice.
