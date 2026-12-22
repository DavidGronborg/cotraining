# CoTraining legal drafts (for counsel)

**Status: DRAFT. Not reviewed by counsel. Not published. Not legal advice.** First draft for legal review (SPEC AC-9.4; TM 5A C3). Nothing here states that CoTraining is GDPR compliant [Source: DM header; DPIA header]. The processing described is intended processing: under D6 the camera loop is locked until conditions C1 to C4 close [Source: D6; D8].

Reviewed by counsel: ____ Date: ____

This folder holds the first drafts of the privacy policy, the terms of use and the records of processing (GDPR Article 30) that SPEC AC-9.4 asks for, in English and Danish, and the list of open legal questions David hands to counsel (THREAT-MODEL 5A condition C3). None of it is shown to a user, published or sent anywhere. Every statement carries a source tag that points into the delivery record; every point the record has not decided sits in a marked box and is listed in `QUESTIONS-FOR-COUNSEL.md`.

## Files

| File | What it is |
| --- | --- |
| `README.md` | This index: status, source key, how to read a tag and a box |
| `QUESTIONS-FOR-COUNSEL.md` | Every open legal question (Q1 to Q18) with its source, the condition mapping table and what David supplies before publication. English only |
| `privacy-policy.en.md` | Privacy policy, English draft |
| `privacy-policy.da.md` | Privatlivspolitik, Danish draft (machine-drafted translation of the English draft) |
| `terms-of-use.en.md` | Terms of use, English draft |
| `terms-of-use.da.md` | Brugsvilkår, Danish draft (machine-drafted translation) |
| `records-of-processing.en.md` | Records of processing activities (Art. 30, controller), English draft |
| `records-of-processing.da.md` | Fortegnelse over behandlingsaktiviteter, Danish draft (machine-drafted translation) |

The English and Danish files of one document carry the same section numbers in the same order and the same boxes, so they can be compared section by section.

## Source key

Every source lives in the AgentFabrikken platform under `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/`, except DEC, which is in this repository.

| Key | File | Typical reference |
| --- | --- | --- |
| SPEC | `SPEC.md` | AC-n.n, non-goal n, SPEC Qn, O4, section number |
| DPIA | `DPIA.md` | section number, R-n, M-n, C-n |
| DM | `DATA-MAP.md` | section number, table row name, Q-Pn |
| RET | `RETENTION.md` | table row name, "Erasure and backups" |
| SP | `SUB-PROCESSORS.md` | table row name, "AI processing", "Register actions" |
| TM | `THREAT-MODEL.md` | Tn, section 5 Qn, section 5A Cn |
| AIR | `AI-RISK-ASSESSMENT.md` | section 3, section 8 Cn, watch item W1 |
| AIU | `AI-USE-POLICY.md` | "Product rules" rule n |
| D6 | `decisions/2026-12-17-2.md` | decision cotraining-D6 |
| D8 | `decisions/2026-12-21-1.md` | decision cotraining-D8 |
| DEC | `docs/DECISIONS.md` and `docs/adr/` in this repository | section name, ADR number |

## How to read a source tag

A tag has the form `[Source: KEY ref; KEY ref]`. It closes the sentence, table row or list item it supports. The ref is a stable id from the table above (an acceptance criterion, a section, a row name, a Q-P id, an R, M, T or C id); a line number may be added. Keys and ids are never translated, so the Danish files carry the same tags as the English ones.

A statement with a tag says what the record says, nothing more. Where the record describes a design ("CoTraining is designed to ..."), the draft keeps that wording, because nothing runs for a real user yet [Source: D6; D8; DPIA section 9].

## How to read a box

An open point is never written as a promise. It sits in a blockquote that begins:

- English files: `> **OPEN QUESTION FOR COUNSEL (Qn)**`
- Danish files: `> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Qn)**`

`Qn` is the question's number in `QUESTIONS-FOR-COUNSEL.md`, which gives the full question, its sources and who decides it. Where the record lists alternatives that are not decided (for example blur by default, retract, a pre-session reminder), the box shows them in square brackets as alternatives, never as features.

## Status words

Retention and sub-processor statuses are copied from RET and SP exactly as written, in English, in both languages:

| Word | Meaning in the record | Dansk forklaring |
| --- | --- | --- |
| Decided | The period or choice is decided in the record | Besluttet |
| In spec | Required by an acceptance criterion in SPEC | Krævet i specifikationen |
| PROPOSED | The analyst's proposal, not decided (RET header) | Forslag, ikke besluttet |
| OPEN | Not decided; a gate, not a detail (DM section 1) | Åbent, ikke besluttet |
| NOT SET | No period exists (RET chat row) | Ingen periode fastsat |
| NOT CHOSEN | No provider chosen (SP rows) | Ingen leverandør valgt |
| pending | Art. 28 agreement not signed (SP header) | Afventer |

When a period is decided or a provider is chosen, these drafts are stale at once and must be re-read against RET and SP [Source: SP "Register actions" 4].

## Notes

- The Danish files are a machine-drafted translation of the English drafts by the drafting agent and must be checked by counsel or a translator.
- Controller details (name, address, contact, any DPO) are placeholders in square brackets: the record holds none [Source: DM header; SP row "Legal and counsel"].
- The root `CLAUDE.md` Structure table and `AGENTS.md` do not yet list `docs/legal/`; that row is left for the main session when it lands this slice (DEC, "Policy drafts" decision 9).
