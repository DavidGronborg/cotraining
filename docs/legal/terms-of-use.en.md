# CoTraining terms of use (draft)

**Status: DRAFT. Not reviewed by counsel. Not published. Not legal advice.** First draft for legal review (SPEC AC-9.4; TM 5A C3). Nothing here states that CoTraining is GDPR compliant [Source: DM header; DPIA header]. The processing described is intended processing: under D6 the camera loop is locked until conditions C1 to C4 close [Source: D6; D8].

Source tags, boxes and status words are explained in `README.md`. Open questions are numbered as in `QUESTIONS-FOR-COUNSEL.md`. These terms contain only what the delivery record states; where the record holds no position, the section holds a box and no clause.

## 1. Status and the parties

CoTraining is provided by DSG-IT (David), the presumed controller, to be confirmed [Source: DM header; DPIA section 2].

Provider details: [name, address and contact address to be supplied] [Source: DM header].

How personal data is processed is described in the privacy policy (`privacy-policy.en.md`) [Source: SPEC AC-9.4].

> **OPEN QUESTION FOR COUNSEL (Q1)**
> Whether DSG-IT is the sole controller, or the partner is a joint controller when saving or sharing snaps, affects how the parties are named here. [Source: DM Q-P1; DM Q-P10]

## 2. Eligibility

A user must confirm being 16 or older to finish sign-up, and the confirmation is stored [Source: SPEC AC-1.5].

Money stakes, which require both users to be 18 or older, are not offered in the product these terms cover [Source: SPEC AC-11.3; DM section 3A].

> **OPEN QUESTION FOR COUNSEL (Q4)**
> The age rule for automatic capture is not decided: keep 16+, raise to 18 for this feature, or same-age-band pairs only, with a stronger gate than a checkbox. This section states only the 16+ confirmation as specified. [Source: TM 5A C2; TM T2; DPIA C-2; AIR C2; DM Q-P5; SPEC Q6]

## 3. The pact and sessions

Two users sign a training pact together; the pact becomes active only after both have signed [Source: SPEC AC-2.3; DPIA section 2].

Pausing a pact needs the partner's consent and has no reason field; leaving a pact needs no consent and no reason [Source: SPEC AC-2.4; TM T3].

A user starts a session with Start; at the end the partner approves or disputes it [Source: DPIA section 2].

If the partner has not decided within a configured time (`verify_timeout_hours`) after the session ends, a submitted session is approved automatically and marked as such [Source: SPEC AC-5.3].

> **OPEN QUESTION FOR COUNSEL (Q8)**
> Auto-approval affects a game score only, so the record does not treat it as an automated decision with legal or similarly significant effect: counsel to confirm. Whether a session with missed snaps is auto-approved is open for David (SPEC Q9). [Source: DPIA section 1; DPIA section 6; SPEC AC-5.3; SPEC Q9; TM T20]

## 4. Automatic snaps

By signing a pact, a user accepts that the partner will receive automatic camera snaps from the user's sessions, and the signing screen says so in plain words [Source: SPEC AC-2.3].

By pressing Start, a user acknowledges the sheet shown before every Start: snaps will be taken with both cameras at random moments until the session ends, only while the app is open or when the user answers a prompt, the partner sees them, and they are kept 90 days [Source: SPEC AC-9.5].

A user cannot choose, delay, skip, re-roll or preview a moment [Source: SPEC non-goal 12].

A user can end a session at any time [Source: DPIA section 6 "Withdrawal of consent"].

> **OPEN QUESTION FOR COUNSEL (Q5)**
> Whether this acknowledgement and the signing text are enough in law, for the user and the receiving partner, is for counsel (C4). [Source: TM 5A C4; TM T8; DPIA C-5; DM Q-P2; DM Q-P10; SPEC Q2]

## 5. Other people

> **OPEN QUESTION FOR COUNSEL (Q3)**
> The automatic cameras can catch people who are not users. The record found no legal basis for that, and if none is found the automatic path cannot launch in its current form. The record proposes a bystander notice in the terms, but its wording depends on the answer. No clause is written here. [Source: TM 5A C1; DPIA C-1; DPIA R-2; DPIA M8; AIR C1; DM Q-P3]

> **OPEN QUESTION FOR COUNSEL (Q9)**
> Proposed draft clause, not decided: [Do not use CoTraining in changing rooms, toilets or other places where people have a reasonable expectation of privacy, and do not photograph other people.] The record marks this reminder "New, add to AC-9.5", a proposal; whether it becomes a term and a reminder at Start is for David (O-P1) and counsel. [Source: DPIA M4; DPIA C-4; TM T1]

## 6. Sharing and screenshots

CoTraining offers no function to share a snap outside the pact [Source: SPEC non-goal 15; DPIA M14].

A user must not share, or screenshot, a partner's snaps [Source: DPIA M14; RET "Erasure and backups"].

The app cannot prevent a partner from taking a screenshot or photographing the screen, and no snap disappears [Source: TM section 6 item 1; SPEC non-goal 11].

## 7. Reporting, blocking and moderation

Every snap, chat message and profile can be reported and blocked [Source: SPEC AC-9.1].

Reports go to an admin queue with a 24-hour review target [Source: SPEC AC-9.1].

Blocking the partner ends the pact silently, and ends a live session [Source: SPEC AC-9.1].

A reported snap is hidden from the partner while the report is reviewed [Source: DPIA M7].

> **OPEN QUESTION FOR COUNSEL (Q9)**
> Not decided and not promised: [the back image blurred for the partner by default] [a short retract of one's own snap, counted as missed] [a "pause for private place" that ends the session]. [Source: TM T1; DPIA M5, M6; DPIA section 5A]

> **OPEN QUESTION FOR COUNSEL (Q16)**
> Reports are reviewed by a person in the admin queue. Automated moderation by a model is not built until David decides it. [Source: SPEC AC-9.1; TM T13; AIU rule 5; AIR C5; SP "AI processing"]

## 8. Manual check-in

A user can start and end a planned session by hand and submit it with no photo; the partner approves or disputes it, and it counts toward the week and the streak like any session [Source: D8; DEC "W3 decisions (slice dom-week-close-streak-verdict)" 8].

> **OPEN QUESTION FOR COUNSEL (Q17)**
> The record decides the manual check-in as a pre-gate mode for David and his synthetic test accounts. Whether real users keep it after the gate is David's decision. [Source: D8]

## 9. Deleting content and your account

A user can delete their own snaps at once, also when leaving a pact [Source: SPEC AC-9.3; RET row "Snap deleted by its owner"].

A user can delete their account from the app; deletion completes within 30 days, the user's images are removed at once and the user's events are anonymised [Source: SPEC AC-9.2; DEC ADR 0005].

Snaps expire 90 days after capture [Source: SPEC AC-9.3; RET row "Snap images"].

> **OPEN QUESTION FOR COUNSEL (Q7)**
> Erasure anonymises events in an append-only log rather than deleting them; counsel confirms the approach. [Source: TM 5A C5; TM T9; DEC ADR 0005]

> **OPEN QUESTION FOR COUNSEL (Q14)**
> What happens to the partner's copy of shared history when one member deletes, and how long chat is kept, are not decided. [Source: DM Q-P7; DM Q-P6; RET row "Chat messages"]

## 10. Prohibited use

A user must not share or screenshot a partner's snaps (section 6) [Source: DPIA M14].

The record states no other rule of conduct; this draft invents none [Source: DPIA section 5].

> **OPEN QUESTION FOR COUNSEL (Q9)**
> The proposed rule on changing rooms, toilets and photographing others (section 5) would belong here if David and counsel adopt it. [Source: DPIA M4; TM T1]

## 11. Liability, governing law and disputes

> **OPEN QUESTION FOR COUNSEL (Q6)**
> The delivery record contains no position on liability, warranties, governing law, venue or dispute resolution. No clause is written; counsel drafts this section. [Source: TM 5A C3; DPIA C-3; SPEC O4]

## 12. Changes and review

This is a first draft for counsel. It is not in force, not shown to any user and not published [Source: SPEC AC-9.4; D6].

Reviewed by counsel: ____ Date: ____
