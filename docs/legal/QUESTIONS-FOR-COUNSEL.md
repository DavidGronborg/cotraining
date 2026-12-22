# CoTraining: questions for counsel

**Status: DRAFT. Not reviewed by counsel. Not published. Not legal advice.** First draft for legal review (SPEC AC-9.4; TM 5A C3). Nothing here states that CoTraining is GDPR compliant [Source: DM header; DPIA header]. The processing described is intended processing: under D6 the camera loop is locked until conditions C1 to C4 close [Source: D6; D8].

Reviewed by counsel: ____ Date: ____

## How to use this list

David hands this file, together with the six drafts in this folder (privacy policy, terms of use and records of processing, each in English and Danish), to the lawyer he engages; a named lawyer and a date close condition C3 [Source: TM 5A C3; SPEC O4]. Each question below names its sources in the delivery record (key in `README.md`), the drafts that hold a box for it, and who decides. No agent has answered any of them: the record says none of these is answered by an agent [Source: AIR section 8; DPIA section 9]. The source files themselves (DPIA, DATA-MAP, RETENTION, SUB-PROCESSORS, THREAT-MODEL, AI-RISK-ASSESSMENT) are the material counsel is asked to read [Source: DPIA C-3; AIR C3].

## Condition mapping

Three files of the record number their conditions differently. The task that produced these drafts uses the THREAT-MODEL numbering (C1 to C6). This table lists each condition under every name it carries, so a reference in any file can be matched.

| Task label | Subject | THREAT-MODEL 5A | DPIA section 9 | AI-RISK section 8 | Other ids | Questions here |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | Bystanders: no legal basis found | C1 | C-1 | C1 | Q-P3, SPEC Q3, DPIA R-2, TM T1 | Q3 |
| C2 | Minors 16 and 17 | C2 | C-2 | C2 | Q-P5, SPEC Q6, DPIA R-3, TM T2 | Q4 |
| C3 | No counsel engaged, no lawyer's reading | C3 | C-3 | C3 | Q-P1, Q-P9, SPEC O4 | Q6 (and every question) |
| C4 | Consent at Start and the partner's receive-consent | C4 | C-5 | C4 (legal basis and consent design) | Q-P2, Q-P10, SPEC Q2, TM T8 | Q2, Q5 |
| C5 | Erasure against the append-only log; admin queue | C5 (architect, met on paper) | not listed | not listed (AIR C5 is a different item, see Q16) | TM T9, T13, ADR 0005 | Q7 |
| C6 | Attestation; no auto-approval with missed snaps before WP11 | C6 | not listed | not listed | TM T4, T20, SPEC Q9 | Q8 |
| (DPIA only) | Intimate places (M5, M6, O-P1) | not listed | C-4 | not listed | DPIA R-1 | Q9 |
| (DPIA only) | Art. 36 prior consultation | not listed | C-6 | not listed | Q-P9 | Q12 |
| (DPIA only) | Art. 28 DPAs recorded and the Art. 30 record exists | not listed | C-7 | not listed | SP header | Q13 |
| (DPIA only) | Camera between moments | not listed | C-8 | not listed | SPEC Q5, TM T16, Q-P11 | Q11 |
| (AI-RISK only) | Moderation of intimate imagery | not listed | not listed | C5 (watch item W1) | AIU rule 5 | Q16 |

[Source: TM 5A; DPIA section 9; AIR section 8]

## Questions

### Q1 Controller identity and joint controllership

- Question: Is DSG-IT the sole controller? Is the partner's receiving of another user's snaps a private act of the partner, or joint controllership under Art. 26, in particular when the partner saves or shares? [Source: DM Q-P1; DM Q-P10]
- Why it matters: it decides who the policy names as controller and whether an Art. 26 arrangement is needed [Source: DM Q-P1 "Decides: Roles"].
- Record so far: DSG-IT (David) is the presumed controller, to be confirmed by counsel [Source: DM header; DPIA section 2].
- Boxed in: privacy policy section 1; terms of use section 1; records of processing Part A.
- Decided by: counsel.

### Q2 Legal basis for the user's own capture, and withdrawal

- Question: Is a per-Start acknowledgement valid consent for automatic capture (freely given, specific, withdrawable)? Is contract necessity a better basis for the user's own images? What can a user who declines do? Is "end the session or leave the pact" enough as withdrawal? [Source: DM Q-P2; DPIA R-13; DPIA section 6 "Withdrawal of consent"]
- Why it matters: the proposed basis for snap images is 6(1)(a) per Start plus 6(1)(b), and the camera-capture basis is marked OPEN [Source: DM rows "Snap images" and "Consent acknowledgement at Start"].
- Boxed in: privacy policy sections 6 and 9; records of processing activities 3 and 4.
- Decided by: counsel (with design for the wording) [Source: DPIA C-5].

### Q3 Bystanders

- Question: Which legal basis, if any, exists for photographing bystanders with the back camera, and with the front camera in shared spaces, given that the user cannot choose the moments (non-goal 12)? Which mitigation is then required? [Source: TM 5A C1; DPIA C-1; AIR C1; DM Q-P3; SPEC Q3]
- Why it matters: the record found no basis ("Bystanders: no basis identified"); if none can be found, the automatic path in its current form cannot launch [Source: DM row "Snap images"; DPIA R-2; DPIA section 8 item 3].
- Fallbacks named in the record, for David as a scope decision: the prompt path only, user-taken snaps, or no back camera [Source: AIR C1; DPIA C-1].
- Also to confirm: the record's position that the household exemption does not cover the controller's own processing [Source: DM section 2 "Third parties"].
- The record also proposes a bystander notice in the terms, the store listing and the first-use explanation, and a removal route for a depicted non-user (a contact address and a documented procedure), marked "New" [Source: DPIA M8].
- Boxed in: privacy policy section 4; terms of use section 5; records of processing activity 4.
- Decided by: counsel opinion and David's decision [Source: DPIA C-1; TM 5A C1].

### Q4 Minors, 16 and 17

- Question: Is automatic front-camera capture of 16 and 17 year olds, delivered to a partner who may be an adult, lawful, and on what conditions: the 16+ floor or a raised age for this feature (18+), same-age-band pairs only, a stronger age gate than a checkbox, parental involvement? What do GDPR Art. 8 and the Danish digital age of consent require? What written procedure must the admin queue follow for illegal content? [Source: TM 5A C2; TM T2; DPIA C-2; DPIA R-3; AIR C2; DM Q-P5; SPEC Q6]
- Why it matters: the record calls it the central safeguarding risk and the most severe consequence in the threat model; the rule can change the age threshold of the whole product [Source: DM section 2 "Children"; TM T2; DPIA section 8 item 2].
- Record so far: sign-up requires a stored 16+ confirmation; stakes need 18+ and are not in the MVP [Source: SPEC AC-1.5; SPEC section 4 "GDPR"; DM section 3A]. The basis for the age-confirmation record is OPEN [Source: DM row "Age confirmation 16+"].
- Boxed in: privacy policy section 7; terms of use section 2; records of processing activity 1.
- Decided by: counsel and David [Source: DPIA C-2; TM 5A C2].

### Q5 Consent wording at Start and the partner's receive-consent

- Question: Are the consent sheet at every Start (AC-9.5), the record stored with it, and the signing text that tells each partner they will receive automatic snaps (AC-2.3) enough in law? Does the record need the text version and locale? Is the partner's side a matter for the partner's own notice or consent, including a possible later hide-incoming control (SPEC Q10, AC-9.6)? [Source: TM 5A C4; TM T8; TM section 5 Q2; DPIA C-5; AIR C4; DM Q-P2; DM Q-P10; SPEC Q2]
- Why it matters: counsel's confirmation of the wording and the stored record closes C4 [Source: TM 5A C4].
- Boxed in: privacy policy section 6; terms of use section 4; records of processing activity 3.
- Decided by: counsel and design; David [Source: DPIA C-5; TM 5A C4].

### Q6 Counsel, Danish specifics, DPO, and the terms' legal clauses

- Question: Who is engaged, and by when (O4)? What do Databeskyttelsesloven and Datatilsynet's guidance on camera capture add? Is a DPO required? And for the terms: liability, governing law, venue and dispute resolution, on which the record holds no position at all. [Source: TM 5A C3; DPIA C-3; AIR C3; DM Q-P9; DPIA section 7; SPEC O4]
- Why it matters: until a lawyer has read the DPIA, the data map and the consent wording, WP4 does not start and no real user is invited [Source: DPIA C-3; DPIA section 9].
- Boxed in: terms of use section 11; records of processing Part A (DPO).
- Decided by: David engages; counsel's written reading [Source: DPIA C-3].

### Q7 Erasure against the append-only event log and the admin queue

- Question: Is anonymising a deleted user's events (ids replaced by an irreversible token, payloads carrying ids rather than names or text) an adequate erasure for an append-only audit log? Is the admin-queue design (no media export, logged views) adequate? [Source: TM 5A C5; TM T9; TM T13; RET row "domain_events"; DEC ADR 0005]
- Why it matters: the record says both "refuse UPDATE and DELETE" and "anonymise at deletion" must hold; C5 is met on paper by the architecture and stays open as a build test [Source: TM T9; TM 5A C5]. ADR 0005 is Proposed [Source: DEC ADR 0005].
- Boxed in: privacy policy section 13; terms of use section 9; records of processing activity 1.
- Decided by: architect (design), counsel (adequacy).

### Q8 Auto-approval and attestation

- Question: Auto-approval of a submitted session after `verify_timeout_hours` affects a game score only, so the DPIA does not treat it as an automated decision with legal or similarly significant effect: counsel to confirm. Before any money stake (WP11), the rules on attestation and on auto-approval with missed snaps are decided. [Source: DPIA section 1 "Automated decisions"; DPIA section 6 last row; SPEC AC-5.3; SPEC Q9; TM T4; TM T20; TM 5A C6]
- Boxed in: terms of use section 3; records of processing activity 6.
- Decided by: counsel (Art. 22 reading); David (Q9 and C6).

### Q9 Intimate places: blur, retract, pre-session reminder

- Question: Which of these measures does the product take, and does the law or a store require any of them: [blur the back image by default until opened] [a short, time-boxed retract of one's own snap before the partner sees it, counted as missed with reason `user_retracted`] [a one-tap "pause for private place" that ends the session] [a short review step before the partner sees a snap] [a reminder at every Start not to use the app in changing rooms or toilets or to photograph others]? None is decided or drawn. [Source: DPIA C-4; DPIA R-1; DPIA M4, M5, M6; DPIA section 5A; TM T1; TM section 5 Q3; SPEC Q3]
- Why it matters: R-1 stays High until this is settled, and AC-X12 makes any change to how the camera is used David's decision [Source: DPIA R-1; SPEC AC-X12].
- Boxed in: privacy policy section 5; terms of use sections 5, 7 and 10.
- Decided by: David (O-P1), then counsel on what is required [Source: DPIA section 8 item 1; DPIA C-4].

### Q10 Incidental special-category data

- Question: Confirm that no Art. 9 processing takes place while no face recognition or content analysis runs, although snaps can incidentally show a body in a changing room, an injury, a medical device or religious context, and chat text can carry health detail. [Source: DM Q-P4; DM section 2 "Article 9"; DPIA section 1 "Large-scale special-category data"]
- Boxed in: privacy policy section 9; records of processing activity 4.
- Decided by: counsel.

### Q11 Camera and live preview between moments

- Question: Variant B keeps a live preview on between moments; its frames are never stored or sent. Does a visibly live camera change the necessity and consent analysis, in either direction? Whether the camera stays on between moments is not decided. [Source: DM Q-P11; DPIA R-14; DPIA C-8; TM T16; SPEC Q5]
- Boxed in: privacy policy section 3; records of processing activity 13.
- Decided by: David (C-8), counsel on the analysis [Source: DPIA C-8].

### Q12 Prior consultation

- Question: Is prior consultation of Datatilsynet under Art. 36 required, given the high residual risks R-1, R-2 and R-3 if they remain after mitigation? [Source: DPIA C-6; DPIA section 1 "Build gate"; DPIA section 4]
- Boxed in: records of processing Part D.
- Decided by: counsel [Source: DPIA C-6].

### Q13 Processor agreements and the Art. 30 record

- Question: No Art. 28 processor agreement is signed; all are pending. Which agreements are needed before any beta, and is the field list used in `records-of-processing` (drafted from general knowledge of Art. 30(1), not from a reading of the article in this run) complete? [Source: SP header; SP "Register actions" 1; DPIA C-7; DM header]
- Boxed in: privacy policy section 10; records of processing header and Part B.
- Decided by: David records the DPAs before any beta; counsel confirms the record [Source: DPIA C-7].

### Q14 Retention periods not yet set

- Question: Which period applies where the record has none or only a proposal: chat messages, reactions and nudges (NOT SET, Q-P6); the partner's copy of shared history and of reported or kept snaps when one member deletes (Q-P7); and every row marked PROPOSED or OPEN in RET (reported snap, consent acknowledgement, inactive accounts, invites, outbox, reports and blocks, analytics, crash reports, preview frames, device cache, realtime messages)? [Source: RET rows; RET "Open items"; DM Q-P6; DM Q-P7; DPIA R-7]
- Why it matters: a period nothing enforces is a liability, and David and counsel decide these before WP9 [Source: RET header; RET "Open items"].
- Boxed in: privacy policy sections 12 and 13; terms of use section 9; records of processing Part B.
- Decided by: David and counsel [Source: RET "Open items"].

### Q15 Analytics, crash reporting and transfers outside the EU/EEA

- Question: What basis and consent screen does product analytics (PostHog Cloud EU) need, given ePrivacy? Which transfer mechanism (DPF or SCCs) applies to Expo, Apple and Google? The email and crash providers are not chosen. [Source: DM Q-P8; DM rows "Product analytics", "Crash reports"; SP rows "Expo", "Apple", "Google", "PostHog Cloud EU", "Email sender", "Crash reporting provider"; SP "Register actions" 2, 3; DPIA M21]
- Boxed in: privacy policy section 10; records of processing activities 9 and 10.
- Decided by: counsel (basis, transfers); David (provider choice, O-P2) [Source: SP rows "Email sender", "Crash reporting provider"].

### Q16 Moderation of intimate imagery by a model

- Question: Automated content moderation is not built until David decides it. A model-based answer would send the most sensitive images to a model provider and needs a DPIA update, a provider decision and David's recorded approval first. [Source: AIR C5; AIR watch item W1; AIU rule 5; SP "AI processing"; TM section 4]
- Boxed in: privacy policy section 11; terms of use section 7.
- Decided by: David before WP9; then counsel if a model is chosen [Source: AIR C5].

### Q17 The manual check-in path after the gate

- Question: The manual check-in (a planned session started and ended by hand, submitted with no photo) is decided as a pre-gate mode whose testers are David and his own synthetic accounts. Does it stay available to real users after the gate, or is it a test-only mode? If it stays, the texts describe it as an ordinary mode. [Source: D8]
- Why it matters: SPEC does not yet describe the manual path; it gets it as a pre-gate mode of WP5 when that wave is cut [Source: D8 "effect"].
- Boxed in: privacy policy section 8; terms of use section 8; records of processing activity 5.
- Decided by: David.

### Q18 Controller contact details and the complaint route

- Question: Which controller name, address and contact (and any DPO contact) does the policy give? The record holds none. The policy is expected to tell a person they may complain to the supervisory authority (Datatilsynet); that is general GDPR knowledge, not read from the record in this run, and counsel confirms the wording. [Source: DM header; DPIA section 7; DM Q-P9]
- Boxed in: privacy policy sections 1 and 13.
- Decided by: David supplies the details; counsel confirms.

## For David before publication (not for counsel)

These are David's actions; no agent performs them, and nothing is published or sent until they are done [Source: D6; DPIA section 9].

1. Engage counsel, with a name and a date, and hand over this file and the six drafts (C3) [Source: TM 5A C3; SPEC O4].
2. Supply the controller's details for Q1 and Q18 [Source: DM header].
3. Choose the email and crash providers (O-P2) and add them to SUB-PROCESSORS [Source: SP "Register actions" 2].
4. Sign or record every pending DPA (C-7) [Source: SP "Register actions" 1; DPIA C-7].
5. Decide Q9 (O-P1: blur, retract, reminder), Q16 (model moderation, watch item W1) and Q17 (the manual path after the gate) [Source: DPIA section 8 item 1; AIR C5; D8].
6. Re-read these drafts when a retention period is decided or a provider is chosen [Source: SP "Register actions" 4].
