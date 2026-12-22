<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: implement:wp9-policy-drafts -->
# Changes: wp9-policy-drafts (privacy policy, terms of use, Art. 30 records, da and en, for counsel)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp9-policy-drafts-plan.md`
**Implementation date:** 2026-12-22
**Cadence:** run-to-handoff (unattended, wf-wave; nobody present to ask for pause-per-phase)
**Repo:** cotraining worktree `C:/dev/af-wt/wp9-policy-drafts`, branch `run/wp9-policy-drafts`, HEAD 2064fd1 (unchanged; nothing committed). Rules taken from the worktree's `CLAUDE.md` and `AGENTS.md`; verification command `node scripts/check.mjs` from both and from the task.

## Summary

Wrote the first drafts, for counsel, of the CoTraining privacy policy, terms of use and Art. 30 records of processing, each in English and Danish, under `docs/legal/`, plus `docs/legal/README.md` (status banner, source key, tag and box legend, status words) and `docs/legal/QUESTIONS-FOR-COUNSEL.md` (Q1 to Q18, each with sources, the drafts that box it and who decides; a condition mapping table for THREAT-MODEL C1 to C6, DPIA C-1 to C-8 and AI-RISK C1 to C5; and David's pre-publication actions). Every file opens with the DRAFT banner (not reviewed by counsel, not published, not legal advice). Every statement carries a `[Source: ...]` tag into the platform delivery record (or this repo's DECISIONS/ADR 0005); every undecided point (bystanders, minors, consent wording and basis, blur/retract/reminder, manual path after the gate, retention not set, transfers, DPO, liability and law) sits in an `OPEN QUESTION FOR COUNSEL (Qn)` box and is never written as a promise. Docs only: no code. A `Policy drafts (slice wp9-policy-drafts, 2026-12-22)` section was added to `docs/DECISIONS.md` (insertions only). `node scripts/check.mjs` exits 0 with the slice staged (all 18 steps), after `npm ci` in the worktree.

## Changes

### Added

- `docs/legal/README.md` - index, DRAFT banner, reviewer line (blank), source key (SPEC, DPIA, DM, RET, SP, TM, AIR, AIU, D6, D8, DEC), tag form, box form in both languages, status-word table with Danish gloss, notes (machine-drafted Danish, placeholders, root CLAUDE.md/AGENTS.md row left for landing).
- `docs/legal/QUESTIONS-FOR-COUNSEL.md` - English only; how to use; condition mapping table; Q1 to Q18 (`### Qn` headings); "For David before publication".
- `docs/legal/privacy-policy.en.md` - 15 numbered H2 sections per plan Step 2.1.
- `docs/legal/privacy-policy.da.md` - Danish translation, same 15 sections and boxes, machine-drafted note under the banner.
- `docs/legal/terms-of-use.en.md` - 12 numbered H2 sections per plan Step 2.2; section 11 holds only box Q6.
- `docs/legal/terms-of-use.da.md` - Danish translation, same 12 sections and boxes.
- `docs/legal/records-of-processing.en.md` - Art. 30 controller record: header box Q13, Part A controller, Part B 13 activities (`### n.`), Part C out of scope, Part D security, Part E data flow.
- `docs/legal/records-of-processing.da.md` - Danish translation, same parts and 13 activities.
- `.rpi-tracking/changes/2026-12-22/wp9-policy-drafts-changes.md` - this log.

### Modified

- `docs/DECISIONS.md` - new section `## Policy drafts (slice wp9-policy-drafts, 2026-12-22)` with nine numbered decisions, inserted directly before `## David's decisions`; 14 insertions, 0 deletions.

### Removed

- None.

### Not tracked, environment only

- `node_modules/` (root workspaces) created by `npm ci` in the worktree, from the committed `package-lock.json`, so the check's contracts and mobile/web steps could run; gitignored, not part of the slice. The `web build` step's output under `apps/web` is ignored by `apps/web/.gitignore`. `git status --short` after the check lists only the slice's files and the predecessors' tracking dirs.

## Validation

### Phase 1: Shared conventions and the questions file

- `grep -c "DRAFT" docs/legal/README.md` - pass (banner present).
- `grep -c "^### Q" docs/legal/QUESTIONS-FOR-COUNSEL.md` - pass (18).
- `grep -c "Source:" docs/legal/QUESTIONS-FOR-COUNSEL.md` - pass (55, at least 18).
- Mapping table rows C1 to C6 plus DPIA-only C-4, C-6, C-7, C-8 (and the AI-RISK-only C5 row) - pass (read).

### Phase 2: English drafts

- `grep -c "^## " docs/legal/privacy-policy.en.md` - pass (15).
- `grep -c "^## " docs/legal/terms-of-use.en.md` - pass (12).
- `grep -c "^### " docs/legal/records-of-processing.en.md` - pass (13).
- Privacy policy boxes: Q1, Q2, Q3, Q4, Q5, Q7, Q9, Q10, Q11, Q13, Q14, Q15, Q16, Q17, Q18 - pass (the plan's list Q1-Q5, Q7, Q9-Q11, Q13-Q18).

### Phase 3: Danish drafts

- H2 counts equal to English: privacy 15/15, terms 12/12; records H3 13/13 - pass.
- `diff` of `grep -o "(Q[0-9]*)" | sort | uniq -c` between each `.en.md` and `.da.md` - pass (identical for all three documents, counts included).

### Phase 4: DECISIONS.md and traceability

- `git diff --cached --stat docs/DECISIONS.md` - pass (14 insertions, 0 deletions).
- Step 4.2 grep `(password|secret|token|api ?key)[^|]*[:=]` over `docs/legal/*.md` - reviewed: every hit is a later colon in a long prose line ("push tokens ... [Source: DM section 3]", "refresh tokens ... (Decided)"), not a key assigned a value; the real scanner reports 0 findings (Phase 5).
- Every `(Qn)` used in any draft has a `### Qn ` heading in QUESTIONS-FOR-COUNSEL.md - pass (loop over the sorted id set; no "missing").
- Traceability pass - see `## Traceability` below.

### Phase 5: Project-wide validation

- `git -C C:/dev/af-wt/wp9-policy-drafts add docs/legal docs/DECISIONS.md` - done (staging only, no commit).
- `node scripts/secret-scan.mjs` - pass: "344 files, 0 findings", exit 0 (five PNGs over 2 MB skipped, as on main).
- `node scripts/check.mjs` (first run) - fail at step `contracts`: "openapi-typescript is not installed: run `npm ci` at the repository root". Environment, not docs: the worktree had no `node_modules` (the main checkout at the same commit 2064fd1 has one). Steps before it passed: secret scan, scripts test, infra verify self-test, infra verify (Bicep 0.43.8), uv sync, ruff check, ruff format, mypy, pytest (986 passed, 59 skipped), scan.
- `npm ci --no-audit --no-fund` in the worktree - exit 0 (1423 packages, from the committed lockfile).
- `node scripts/check.mjs` (second run) - pass: "check: all 18 steps ok (--fast)", exit 0. Secret scan 0 findings; pytest 986 passed, 59 skipped; mobile tests 206 passed; contracts, mobile lint/typecheck/test and web lint/typecheck/test/build ok.
- `grep -L -E "DRAFT|UDKAST" docs/legal/*.md` - pass (prints nothing); `grep -L -E "Not published|Ikke offentliggjort" docs/legal/*.md` - pass (prints nothing).
- `ls docs/legal` - pass (eight files: README.md, QUESTIONS-FOR-COUNSEL.md and the six `<doc>.<en|da>.md`).
- `git -C C:/dev/af-wt/wp9-policy-drafts status --short` - pass: `M docs/DECISIONS.md`, `A docs/legal/*` (8), and the untracked `.rpi-tracking/plans/2026-12-22/`, `.rpi-tracking/research/2026-12-22/` (predecessors); plus this log.

### Manual verification (pending human)

- Every claim cites a delivery-record source that says it - How to verify: sample at least two statements per section against the cited record file; the traceability table below is the index - Status: **pending human verification**.
- No legal position is invented: bystanders, minors, consent wording, basis, liability appear only in boxes - How to verify: read privacy policy sections 4, 6, 7, 9; terms sections 2, 5, 11 - Status: **pending human verification**.
- The Danish text says the same as the English - How to verify: a Danish reader compares section by section (counsel or translator) - Status: **pending human verification**.
- Counsel review itself (AC-9.4 "a human reviews") - How to verify: outside this slice; David hands QUESTIONS-FOR-COUNSEL.md and the six drafts to counsel (C3) - Status: **pending human verification**.

## Traceability

Each cited record file was opened in this stage (DPIA.md, DATA-MAP.md, RETENTION.md, SUB-PROCESSORS.md, THREAT-MODEL.md, AI-RISK-ASSESSMENT.md sections 3 and 8, AI-USE-POLICY.md, SPEC.md acceptance criteria, non-goals, section 4 and open questions, decisions D6 and D8, this repo's DECISIONS.md and ADR 0005), and every tag in the drafts was extracted (`grep -oh "\[Source: [^]]*\]"`: 241 distinct refs) and checked to name an id, row or section that exists in that file. The Danish files carry the same tags as the English ones section by section, so one row covers both languages.

### Privacy policy (en, da)

| Section | Source tags used | Checked against the record |
| --- | --- | --- |
| 1 Status and who we are | DM header; DPIA section 2; DM Q-P1; SPEC AC-X10; DPIA section 9; box Q1 (DM Q-P1, Q-P10), Q18 (DM header, DPIA section 7) | yes |
| 2 What CoTraining does | DPIA section 2; SPEC AC-2.3; SPEC AC-4.14; SP row "Microsoft Azure" | yes |
| 3 Automatic camera capture | DPIA section 2, 3, 5A, M3; SPEC AC-4.8, 4.9, 4.10, 4.11, 4.2, 4.14; SPEC non-goals 12, 13, 14; SPEC section 4 "Camera use (D4)"; TM T3, T17; DM row "Live camera preview"; RET row "Live camera preview frames"; box Q11 (DPIA C-8, R-14, TM T16, DM Q-P11) | yes |
| 4 Bystanders | DM row "Snap images"; DPIA R-2; TM T1; box Q3 (TM 5A C1, DPIA C-1, R-2, M8, section 8 item 3, AIR C1, DM Q-P3) | yes |
| 5 Blur, retract, report | SPEC AC-9.1; DPIA M7; RET row "Reported snap"; box Q9 (TM T1, DPIA M4-M6, 5A, C-4) | yes |
| 6 Consent at Start, receive-consent | SPEC AC-9.5, AC-2.3; TM T8, T3; DPIA M2, M13, section 6; boxes Q5, Q2 | yes |
| 7 Age | SPEC AC-1.5, AC-11.3, section 4 "GDPR"; DM section 3A; box Q4 (TM 5A C2, T2, DPIA C-2, R-3, AIR C2, DM Q-P5, SPEC Q6) | yes |
| 8 Manual check-in | D8; DEC W3 dom-week-close-streak-verdict decision 8; DM rows "Session", "Snap images"; box Q17 (D8) | yes |
| 9 What we process | DM section 1 and 21 named rows; RET rows "Session and plan records", "Chat messages", "domain_events"; DM section 2 "Article 9"; SPEC non-goal 3; boxes Q10, Q2 | yes |
| 10 Who receives data | DM section 1 "Recipients", row "Invite codes and preview", section 3, 3A; SP header and rows Azure, Expo, Apple, Google, PostHog, Realtime transport, Email sender, Crash reporting provider, Payment provider; DPIA M19, M21; TM T6; DEC "David's decisions"; boxes Q13, Q15 | yes |
| 11 No AI processing | SP "AI processing"; AIU rules 1 to 5; AIR section 3; SPEC non-goal 14; box Q16 (AIR C5) | yes |
| 12 How long we keep it | RET header and 19 named rows, statuses verbatim; SPEC non-goal 11, AC-9.3; DPIA M12, M14; TM section 6 item 1; RET "Erasure and backups"; box Q14 (RET "Open items", DM Q-P6) | yes |
| 13 Your rights | SPEC AC-9.2; RET "Erasure and backups"; DEC ADR 0005; DPIA section 6 rows; boxes Q14 (DM Q-P7), Q7 (TM 5A C5, T9), Q18 | yes |
| 14 Security | DPIA M15; SPEC AC-4.1, AC-4.4, AC-X7; DM row "Snap images"; SP row "Microsoft Azure" | yes |
| 15 Changes and review | SPEC AC-9.4; D6 | yes |

### Terms of use (en, da)

| Section | Source tags used | Checked against the record |
| --- | --- | --- |
| 1 Status and the parties | DM header; DPIA section 2; SPEC AC-9.4; box Q1 | yes |
| 2 Eligibility | SPEC AC-1.5, AC-11.3; DM section 3A; box Q4 | yes |
| 3 The pact and sessions | SPEC AC-2.3, AC-2.4, AC-5.3; DPIA section 2; TM T3; box Q8 (DPIA section 1, 6, SPEC Q9, TM T20) | yes |
| 4 Automatic snaps | SPEC AC-2.3, AC-9.5, non-goal 12; DPIA section 6; box Q5 | yes |
| 5 Other people | boxes only: Q3 (TM 5A C1, DPIA C-1, R-2, M8, AIR C1, DM Q-P3), Q9 (DPIA M4, C-4, TM T1) | yes |
| 6 Sharing and screenshots | SPEC non-goals 11, 15; DPIA M14; RET "Erasure and backups"; TM section 6 item 1 | yes |
| 7 Reporting, blocking, moderation | SPEC AC-9.1; DPIA M7; boxes Q9 (TM T1, DPIA M5, M6, 5A), Q16 (SPEC AC-9.1, TM T13, AIU rule 5, AIR C5, SP "AI processing") | yes |
| 8 Manual check-in | D8; DEC W3 decision 8; box Q17 | yes |
| 9 Deleting content and account | SPEC AC-9.2, AC-9.3; RET rows "Snap deleted by its owner", "Snap images"; DEC ADR 0005; boxes Q7, Q14 | yes |
| 10 Prohibited use | DPIA M14; DPIA section 5 (no other rule listed); box Q9 | yes |
| 11 Liability, law, disputes | box Q6 only (TM 5A C3, DPIA C-3, SPEC O4) | yes |
| 12 Changes and review | SPEC AC-9.4; D6 | yes |

### Records of processing (en, da)

| Part or activity | Source tags used | Checked against the record |
| --- | --- | --- |
| Header | DM header; DPIA C-7; box Q13 (SP header) | yes |
| Part A Controller | DM header, Q-P1, Q-P9, Q-P10; DPIA section 7, C-3; SP; boxes Q1, Q6 | yes |
| B1 Account and identity | DM rows email/auth/timezone/age; SP rows Apple, Google, Azure, Email sender; RET rows Account, Inactive accounts; boxes Q4, Q7 | yes |
| B2 Pacts and invites | DM rows Pact, Invite codes, Forfeit ledger, section 3; RET row Invites; SP row Azure | yes |
| B3 Live session and consent record | DM rows Session, Consent acknowledgement; TM T8; SPEC AC-9.5; RET rows Session and plan records, Consent acknowledgement; boxes Q2, Q5 | yes |
| B4 Automatic snaps | DM rows Snap images, Snap moments, Snap metadata; DPIA R-2; SPEC AC-4.2; SP row Azure; RET four snap rows; boxes Q3, Q10, Q2 | yes |
| B5 Manual check-in | D8; DM row Session, section 3; SP row Azure; RET row Session and plan records; box Q17 | yes |
| B6 Verdicts, week close, streak | DPIA section 2; SPEC AC-5.3; DM row Reliability, XP, streak, badges; box Q8 | yes |
| B7 Chat | DM rows Chat messages, Chat snaps; RET rows Chat messages, Snap images; box Q14 | yes |
| B8 Reports and moderation | DM row Reports and blocks; TM T13; RET rows Reports and blocks, Reported snap | yes |
| B9 Push | DM rows Device row, Notification outbox, section 3; DPIA M19; SP rows Expo, Apple, Google; RET rows Notification outbox, Third-party push providers; box Q15 | yes |
| B10 Analytics and crash | DM rows Product analytics, Crash reports; SP rows PostHog, Crash reporting provider; RET rows; TM T6; box Q15 (DM Q-P8, DPIA M21) | yes |
| B11 Logs and IP | DM row Application logs; SP row Azure; RET row Application logs; TM T5, T6 | yes |
| B12 Backups | DM row Backups; RET rows PostgreSQL backups, Blob soft delete or versions, "Erasure and backups" | yes |
| B13 Device cache and preview | DM rows Device cache of snaps, Live camera preview; RET rows Device snap cache, Live camera preview frames; TM T6; boxes Q11, Q14 | yes |
| Part C Outside the record | DM section 3A; SP rows Payment provider, GitHub, App stores | yes |
| Part D Security | DPIA M15, M19; SPEC AC-4.1, AC-4.2, AC-4.4, AC-X7; TM T5, T6, T9, T13; RET row domain_events; DEC ADR 0005; SP row Azure; box Q12 (DPIA C-6, section 1) | yes |
| Part E Data flow | DM section 3 | yes |

### Questions for counsel and README

| Item | Source tags used | Checked against the record |
| --- | --- | --- |
| Mapping table | TM 5A; DPIA section 9; AIR section 8 | yes |
| Q1 to Q18 | each question's own tags (see the file); every Q has at least one | yes |
| For David before publication | TM 5A C3; SPEC O4; DM header; SP "Register actions" 1, 2, 4; DPIA C-7, section 8 item 1; AIR C5; D8; D6; DPIA section 9 | yes |
| README | DM header; DPIA header; D6; D8; DPIA section 9; SP "Register actions" 4; SP row "Legal and counsel" | yes |

No "no" rows: no statement was found without a source, and none was removed.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
| --- | --- | --- |
| Step 1.1 | `[x]` | `docs/legal/README.md` |
| Step 1.2 | `[x]` | `docs/legal/QUESTIONS-FOR-COUNSEL.md`, Q1 to Q18 |
| Step 2.1 | `[x]` | `docs/legal/privacy-policy.en.md`, 15 sections |
| Step 2.2 | `[x]` | `docs/legal/terms-of-use.en.md`, 12 sections |
| Step 2.3 | `[x]` | `docs/legal/records-of-processing.en.md`, 13 activities (vertical tables, see deviations) |
| Step 3.1 | `[x]` | `docs/legal/privacy-policy.da.md` |
| Step 3.2 | `[x]` | `docs/legal/terms-of-use.da.md` |
| Step 3.3 | `[x]` | `docs/legal/records-of-processing.da.md` |
| Step 4.1 | `[x]` | `docs/DECISIONS.md`, 14 insertions, 0 deletions |
| Step 4.2 | `[x]` | grep reviewed; no assignment shape |
| Step 4.3 | `[x]` | `## Traceability` above |
| Step 5.1 | `[x]` | staged `docs/legal`, `docs/DECISIONS.md`; no commit |
| Step 5.2 | `[x]` | secret scan 0 findings, exit 0 |
| Step 5.3 | `[x]` | check.mjs exit 0 after `npm ci` (first run failed on the missing install) |
| Step 5.4 | `[x]` | only owned paths changed |
| Step 5.5 | `[x]` | minor fixes inline (see deviations) |
| Step 5.6 | `[x]` | nothing beyond minor; no blocker |

## Additional or Deviating Changes

- Records of processing activities are written as a two-column `Field | Entry` table per activity (rows Purpose, Data subjects, Data categories, Recipients, Transfers, Retention, Proposed legal basis, Security), not one ten-column row.
  - Reason: a single-row table with ten columns is unreadable for counsel; the fields and their sources are the plan's, unchanged.
  - Trace: Step 2.3, Step 3.3.
- The records draft also carries boxes Q6 (DPO, Part A), Q8 (activity 6) and Q12 (Part D, Art. 36), which the plan did not list for that file.
  - Reason: Part A's DPO cell is OPEN (Q6), activity 6 holds auto-approval (Q8), and the QUESTIONS-FOR-COUNSEL "Boxed in" line for Q12 needs a home; all three are already in the questions file.
  - Trace: Step 1.2, Step 2.3.
- Step 5.3: ran `npm ci` in the worktree instead of comparing a failing check with `main`.
  - Reason: the first run failed only because the worktree had no `node_modules` (contracts step); `npm ci` is the repository's documented install command (CLAUDE.md Commands), works from the committed lockfile, writes only gitignored files, and gives a full green run as stronger evidence than a matched failure.
  - Trace: Step 5.3.
- Minor inline fixes before staging: a stray tag fragment in privacy policy section 11 replaced by `AIR section 3`; README source key AIR gained "section 3"; terms section 7 box Q16 gained its own sources (SPEC AC-9.1, TM T13) for "reviewed by a person".
  - Trace: Step 5.5.
- STATUS.json not written: STAGE-INPUT `writes` is `**`, but this worktree is the external cotraining repository, which has no `delivery/<slug>/STATUS.json`, and the task forbids editing the platform. Telemetry went through `fabrikken_emit_event` instead.
  - Trace: out-of-band (agent procedure step 6).

## Blockers

None. Every plan step is `[x]`; nothing stopped progress. (Heading added on the conformance rerun, which required it; the skill template lets an empty section be omitted.)

## Release Summary

Nine files affected: eight added under `docs/legal/` (1,558 lines) and `docs/DECISIONS.md` modified (14 lines added). No code, config, schema, test or dependency file changed; no migration; nothing deployed, published or sent; no git remote touched. For the main session at landing: add a `docs/legal/` row to the root `CLAUDE.md` Structure table and to `AGENTS.md` (outside this slice's ownership, DECISIONS "Policy drafts" decision 9). For David: the drafts are not usable as published texts until counsel has read them; hand `docs/legal/QUESTIONS-FOR-COUNSEL.md` and the six drafts to counsel (C3), and decide Q9, Q16 and Q17. The drafts copy RET and SP statuses verbatim and go stale when a period is decided or a provider chosen.
