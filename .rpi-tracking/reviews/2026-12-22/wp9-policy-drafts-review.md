<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp1-identity-api-r2 | agent: review:wp9-policy-drafts -->
# Review: wp9-policy-drafts (privacy policy, terms of use, Art. 30 records, da and en, for counsel)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp9-policy-drafts-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-22/wp9-policy-drafts-changes.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp9-policy-drafts-research.md`
**Reviewed at commit:** 2064fd1348042c1a2cae59488b99a10dad612adf (slice staged, uncommitted, in worktree C:/dev/af-wt/wp9-policy-drafts, branch run/wp9-policy-drafts)
**Review date:** 2026-12-22

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 1

Docs-only slice in the external repository cotraining. Rules taken from the worktree's CLAUDE.md and AGENTS.md; verification command `node scripts/check.mjs` from them and the task. The one minor finding (F-m1) and the notes below are wording fixes a counsel-review round or a short follow-up can take; none makes a draft promise something the record leaves open in a way that reaches a user, because nothing is published (D6).

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1):** The terms state a reported snap is hidden from the partner as a firm commitment — `docs/legal/terms-of-use.en.md:77`, same in `docs/legal/terms-of-use.da.md:79` — Confidence: 85/100
  - Why: check 3 (the slice's own convention, `docs/legal/README.md:50` "An open point is never written as a promise" and line 46 "keeps that wording"). The record gives this as DPIA M7 "In spec, extended" (DPIA.md:71) but says M7 on the snap itself is not drawn yet (DPIA.md:89), and RETENTION.md:12 marks the reported-snap row PROPOSED, new. The privacy policy words the same point "is designed to be hidden" (`docs/legal/privacy-policy.en.md:73`), so the two drafts disagree.
  - Recommended action: use the privacy policy's "designed to" wording in both terms files, or add the RET status. Can ride with counsel's first round.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer, implementer opus assumed)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always; team.lensFiles empty, the slice has no code, test or fixture, so the lens had nothing to read and returned no findings); security dropped (no critical path). The secret-scan part of security was covered by the re-run below.
Findings log: written

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/legal/terms-of-use.en.md:77 | Terms state a reported snap is hidden as a firm promise while DPIA says M7 is not drawn and RET marks it PROPOSED; the privacy policy says designed to
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | docs/legal/privacy-policy.en.md:202 | Retention row name copies RET verbatim but drops its parenthetical front, back, renditions, so it reads as if chat text is kept 90 days, decided; lowered to NOTE
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | docs/legal/QUESTIONS-FOR-COUNSEL.md:121 | Q13 says it is boxed in records Part B, but the records files hold the Q13 box only in the header
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | docs/legal/README.md:57 | Status-word table lacks Decided in spec and Decided brief, which the drafts copy from RET
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | docs/legal/README.md:26 | Source key points at a local absolute path in another repository; counsel needs the named record files handed over
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | docs/legal/records-of-processing.en.md:256 | Part D states security measures as current fact where the policy says designed to; ADR 0005 is still Proposed
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | docs/legal/privacy-policy.en.md:76 | Policy box Q9 lists four alternatives, the questions file five, so the policy list reads as complete when it is not
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | docs/legal/privacy-policy.da.md:41 | Danish renders loud prompt as tydelig paamindelse, weaker than SPEC AC-4.10 and the same word as the undecided reminder in Q9
- RT9 | NOTE | dismissed | - | af-reviewer | zero-context | docs/legal/records-of-processing.en.md:16 | DPO row copies DPIA section 7 line 105 verbatim; Q6 asks counsel for a reading, David still decides, so no contradiction
- RT10 | NOTE | dismissed | - | af-crosscheck | fidelity | docs/legal/records-of-processing.en.md:1 | Checked: Part A and the Part B field rows cover Art. 30(1) a to g, with open boxes where the record is silent
- RT11 | NOTE | dismissed | - | af-crosscheck | fidelity | docs/legal/records-of-processing.da.md:1 | A word count difference is not a parity defect; headings and Q boxes match between the languages
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/legal/privacy-policy.en.md:76 | TM T1 calls blur and retract a recommended design instruction, David decides; box Q9 could name that status. Per-snap report is in spec, not boxed, so that part fails
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/legal/QUESTIONS-FOR-COUNSEL.md:95 | DPIA section 5A is Variant B The Lens, easy to confuse with THREAT-MODEL 5A conditions; the README key could say so
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/legal/README.md:77 | Root CLAUDE.md and AGENTS.md do not list docs/legal; the main session adds the row at landing, DECISIONS decision 9
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/DECISIONS.md:238 | Retention and sub-processor statuses are copied verbatim, so the drafts need a re-read when a period is decided or a provider chosen
- RT16 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | docs/legal/QUESTIONS-FOR-COUNSEL.md:1 | necessity: claim of no source-of-truth marker fails; each Danish file line 5 names its English file as the basis

Fact-checks: RT2 holds only in part (RETENTION.md:9 names the row "Snap images, session and chat (front, back, renditions, thumbnails)"; the draft is faithful but dropped the clarifying parenthetical), so it is a NOTE, not SUGGEST. RT12 is partly false (report on every snap is AC-9.1 and the drafts state it as in spec), so it is lowered to NOTE. RT16 fails against `docs/legal/privacy-policy.da.md:5` and the same line in the other two Danish files. No member raised a BLOCK.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79, surfaced for the record, not filed as findings. They are RT2 to RT8 and RT12 to RT15 above; the ones worth a fix before counsel reads the drafts:

- Retention row name drops RET's parenthetical — `docs/legal/privacy-policy.en.md:202`, `docs/legal/privacy-policy.da.md:204` — Confidence: 70/100 — faithful to the record, but reads against the OPEN chat row four lines down.
- Q13 "Part B" placement — `docs/legal/QUESTIONS-FOR-COUNSEL.md:121` — Confidence: 75/100 — cross-reference mismatch, harmless to content.
- Status words missing from the README table — `docs/legal/README.md:57` — Confidence: 70/100.
- Danish "tydelig påmindelse" for "loud prompt" — `docs/legal/privacy-policy.da.md:41` — Confidence: 65/100 — for the translator check the README already asks for.

## Documented Deviations (not findings)

- Records activities written as two-column Field and Entry tables instead of one ten-column row — Rationale: readability for counsel, same fields and sources (changes log, Additional or Deviating Changes).
- Records also box Q6, Q8 and Q12 — Rationale: Part A DPO, activity 6 auto-approval and Part D Art. 36 need homes; all three are in the questions file.
- `npm ci` run in the worktree before the second `check.mjs` run — Rationale: the first run failed only on the missing install; writes only gitignored files.
- No STATUS.json written — Rationale: the external repository has no delivery directory and the platform may not be edited; telemetry went through the event tool.

## Outstanding (not findings)

- Every claim cites a source that says it: sampled by the implementer and by second opinion A (ids resolve); a full human sample is pending — from changes log, Manual verification (pending human).
- No legal position invented (bystanders, minors, consent, basis, liability only in boxes) — pending human verification.
- Danish text says the same as the English — pending counsel or a translator.
- Counsel review itself (AC-9.4, C3) — David hands QUESTIONS-FOR-COUNSEL.md and the six drafts to counsel.
- At landing: the root CLAUDE.md Structure table and AGENTS.md gain a docs/legal row (DECISIONS decision 9).

## Validation Re-run (if performed)

Five checks, all on this review's own runs unless named:

- Plan coverage: all 17 plan steps (1.1 to 5.6) are `[x]` in the changes log's Plan step status, each with its file or evidence. Pass.
- Research fidelity: the research commit equals HEAD (2064fd1), so no citation drift. The selected approach (one file per document per language, source tags, Q boxes, an English-only questions file) is what landed. Spot-checked against the delivery record: RETENTION.md rows 9, 12, 13; DPIA.md M7 (line 71), section 5A (line 89), section 7 (line 105); THREAT-MODEL.md T1 (lines 44, 78) and section 5A (line 110); SPEC.md AC-9.1 (line 220), AC-4.10 (line 164). All resolve and say what the drafts cite them for, apart from F-m1.
- Conventions: every docs/legal file carries DRAFT or UDKAST and Not published or Ikke offentliggjort; DECISIONS.md is insertions only (14 lines) in its own section.
- `node scripts/secret-scan.mjs` (this review, worktree, slice staged) — pass: 344 files, 0 findings, exit 0.
- `grep -L -E "DRAFT|UDKAST" docs/legal/*.md` — pass, prints nothing.
- `git diff --cached --name-only 2064fd1` filtered to paths outside docs/legal and docs/DECISIONS.md — pass, prints nothing: scope held (untracked are only the three tracking logs).
- `node scripts/check.mjs` — not re-run by this review; the implementer's second run reports all 18 steps ok, and second opinions A and B each report it passing (--fast) with the files staged.

## Follow-Up Work

### Deferred from scope (planned)

- Store UGC and account-deletion checklists, camera permission strings — Source: plan Out of Scope.
- A published web page for the policy — Source: plan Out of Scope (D6).

### Discovered during review (new)

- Align the terms' reported-snap sentence with the policy (F-m1), and the notes RT2 to RT8 — Reason: drafts' own no-promise rule, Severity: minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
