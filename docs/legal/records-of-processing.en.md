# CoTraining records of processing activities (Art. 30, controller; draft)

**Status: DRAFT. Not reviewed by counsel. Not published. Not legal advice.** First draft for legal review (SPEC AC-9.4; TM 5A C3). Nothing here states that CoTraining is GDPR compliant [Source: DM header; DPIA header]. The processing described is intended processing: under D6 the camera loop is locked until conditions C1 to C4 close [Source: D6; D8].

Source tags, boxes and status words are explained in `README.md`. This record is built from the data map (DM section 1), the retention schedule (RET) and the sub-processor register (SP). The data map feeds the Article 30 record, which must exist before the closed beta [Source: DM header; DPIA C-7].

> **OPEN QUESTION FOR COUNSEL (Q13)**
> The fields used below (controller, purposes, data subjects, data categories, recipients, transfers, retention, security) follow general knowledge of Art. 30(1); the article was not read in this run. Counsel confirms the field list. No Art. 28 processor agreement is signed yet. [Source: SP header; DPIA C-7]

## Part A. Controller

| Field | Entry | Source |
| --- | --- | --- |
| Controller | DSG-IT (David), presumed, to be confirmed | [Source: DM header; DM Q-P1] |
| Address and contact | [to be supplied] | [Source: DM header] |
| Data protection officer | [OPEN: none appointed; DSG-IT decides whether one is required] | [Source: DPIA section 7; DM Q-P9] |
| Joint controller | [OPEN] | [Source: DM Q-P1; DM Q-P10] |
| Processors | See Part B "Recipients" and the sub-processor register | [Source: SP] |

> **OPEN QUESTION FOR COUNSEL (Q1)**
> Sole controller, or joint controllership with the partner who receives and saves snaps (Art. 26)? [Source: DM Q-P1; DM Q-P10]

> **OPEN QUESTION FOR COUNSEL (Q6)**
> Whether a DPO is required, and the Danish specifics, are for Danish counsel. [Source: DM Q-P9; DPIA section 7; DPIA C-3]

## Part B. Processing activities

Legal bases are proposals for counsel to confirm, not decisions; retention statuses are copied from RET as written [Source: DM section 1; RET header].

Data subjects throughout: users (both partners of a pact), and where stated, bystanders [Source: DM section 1; DM section 2].

### 1. Account and identity

| Field | Entry |
| --- | --- |
| Purpose | Account; show the partner who the user is; sign-in; deadlines and language; eligibility [Source: DM rows "Email, display name, avatar", "Auth identity", "Timezone, locale", "Age confirmation 16+"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Email, display name, avatar; sign-in identity (provider, subject) and refresh tokens; timezone, locale; 16+ confirmation event [Source: DM rows as above] |
| Recipients | Partner (name, avatar); Apple and Google for sign-in; Azure (hosting); email sender for sign-in links (NOT CHOSEN) [Source: DM row "Email, display name, avatar"; SP rows "Apple", "Google", "Microsoft Azure", "Email sender"] |
| Transfers | Apple and Google: global, mechanism to confirm; email sender depends on the provider [Source: SP rows "Apple", "Google", "Email sender"] |
| Retention | Account until deletion, deleted within 30 days of `DELETE /me`, refresh tokens at expiry or logout (Decided); inactive accounts warn at 12 months, delete at 13 (PROPOSED); 16+ event anonymised at deletion [Source: RET rows "Account", "Inactive accounts"; DM row "Age confirmation 16+"] |
| Proposed legal basis | 6(1)(b); 16+ confirmation OPEN [Source: DM rows as above] |
| Security | Part D |

> **OPEN QUESTION FOR COUNSEL (Q4)**
> The age rule and the basis for the age-confirmation record are open. [Source: DM row "Age confirmation 16+"; DM Q-P5; TM 5A C2]

> **OPEN QUESTION FOR COUNSEL (Q7)**
> Deletion anonymises the user's events in the append-only log (ADR 0005, Proposed); counsel confirms adequacy. [Source: TM 5A C5; DEC ADR 0005; RET row "domain_events"]

### 2. Pacts and invites

| Field | Entry |
| --- | --- |
| Purpose | Core service; invitation [Source: DM rows "Pact, terms, plan", "Invite codes and preview"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Pact, terms, plan, weekly targets, reschedules; invite codes and preview; forfeit ledger (amount columns unused) [Source: DM rows "Pact, terms, plan", "Invite codes and preview", "Forfeit ledger"] |
| Recipients | Partner; anyone holding an invite link sees inviter name, reliability, terms; Azure (hosting) [Source: DM rows as above; SP row "Microsoft Azure"] |
| Transfers | None: Sweden Central [Source: DM section 3; SP row "Microsoft Azure"] |
| Retention | Pact data account life (partner's copy Q14); invites until expiry, then deleted after 30 days (PROPOSED) [Source: DM row "Pact, terms, plan"; RET row "Invites"] |
| Proposed legal basis | 6(1)(b) [Source: DM rows as above] |
| Security | Part D |

### 3. Live session and consent record

| Field | Entry |
| --- | --- |
| Purpose | Proof, streak; evidence of notice and agreement at Start [Source: DM rows "Session", "Consent acknowledgement at Start"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Session start, end, planned minutes, status; consent acknowledgement in the `session_started` event with text version and locale; partner's signing acknowledgement [Source: DM rows "Session", "Consent acknowledgement at Start"; TM T8; SPEC AC-9.5] |
| Recipients | Partner (session); none for the consent record; Azure (hosting) [Source: DM rows as above] |
| Transfers | None: Sweden Central [Source: DM section 3] |
| Retention | Session and plan records account life, anonymised at deletion (Decided); consent acknowledgement kept as evidence while the event log is kept, anonymised at deletion (PROPOSED) [Source: RET rows "Session and plan records", "Consent acknowledgement"] |
| Proposed legal basis | 6(1)(b); 6(1)(a) for camera capture OPEN [Source: DM row "Consent acknowledgement at Start"] |
| Security | Part D |

> **OPEN QUESTION FOR COUNSEL (Q2)**
> Consent per Start or contract necessity for the user's own capture; what a decliner can do. [Source: DM Q-P2; DPIA R-13]

> **OPEN QUESTION FOR COUNSEL (Q5)**
> Whether the consent wording and stored record, and the partner's receive-consent at signing, are enough. [Source: TM 5A C4; DPIA C-5; DM Q-P10]

### 4. Automatic snaps (both cameras)

| Field | Entry |
| --- | --- |
| Purpose | Proof of training seen by the partner [Source: DM row "Snap images"] |
| Data subjects | Users; **bystanders** (people caught by either camera, who agreed to nothing) [Source: DM row "Snap images"; DPIA R-2] |
| Data categories | Front and back images (the user, the room, third parties); snap moments (drawn times, trigger times, missed reason); snap metadata (thumbnail, capture mode, app state, capture time); EXIF location and device ids stripped [Source: DM rows "Snap images", "Snap moments", "Snap metadata"; SPEC AC-4.2] |
| Recipients | Partner; Azure Blob (processor); push payloads carry no image [Source: DM row "Snap images"; SP row "Microsoft Azure"] |
| Transfers | None for storage: Sweden Central; support access from outside the EU to confirm [Source: SP row "Microsoft Azure"] |
| Retention | 90 days from capture, then expired and the image deleted, metadata kept (Decided); own delete and leaving member at once (In spec); on account deletion at once (In spec); reported snap held until the report closes plus 30 days (PROPOSED) [Source: RET rows "Snap images", "Snap deleted by its owner", "Snaps on account deletion", "Reported snap"] |
| Proposed legal basis | User: 6(1)(a) per Start plus 6(1)(b). Bystanders: no basis identified [Source: DM row "Snap images"] |
| Security | Part D |

> **OPEN QUESTION FOR COUNSEL (Q3)**
> No basis has been identified for bystanders; without one the automatic path cannot launch in its current form. [Source: TM 5A C1; DPIA C-1; DPIA section 8 item 3; DM Q-P3]

> **OPEN QUESTION FOR COUNSEL (Q10)**
> Incidental special-category content in snaps; confirm no Art. 9 processing while no face recognition or content analysis runs. [Source: DM Q-P4]

> **OPEN QUESTION FOR COUNSEL (Q2)**
> The user's own basis, as activity 3. [Source: DM Q-P2]

### 5. Manual check-in (no photo, D8)

| Field | Entry |
| --- | --- |
| Purpose | Proof by the partner's approval of a session started and ended by hand, with no photo [Source: D8] |
| Data subjects | Users [Source: DM row "Session"] |
| Data categories | The session record only: start, end, planned minutes, status; no image, no camera, media, push or realtime data [Source: DM row "Session"; D8] |
| Recipients | Partner; Azure (hosting) [Source: DM row "Session"; SP row "Microsoft Azure"] |
| Transfers | None: Sweden Central [Source: DM section 3] |
| Retention | Account life; anonymised at deletion (Decided) [Source: RET row "Session and plan records"] |
| Proposed legal basis | 6(1)(b) [Source: DM row "Session"] |
| Security | Part D |

> **OPEN QUESTION FOR COUNSEL (Q17)**
> Decided as a pre-gate mode for David and his synthetic test accounts; whether it stays for real users after the gate is David's decision. [Source: D8]

### 6. Verdicts, week close, streak and game

| Field | Entry |
| --- | --- |
| Purpose | Partner verification; game (reliability, XP, streak, badges) [Source: DPIA section 2; DM row "Reliability, XP, streak, badges"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Approval or dispute, automatic approval mark; reliability, XP, streak, badges (a behavioural profile; reliability shown on invites) [Source: SPEC AC-5.3; DM row "Reliability, XP, streak, badges"] |
| Recipients | Partner; invite viewers see reliability only [Source: DM row "Reliability, XP, streak, badges"] |
| Transfers | None: Sweden Central [Source: DM section 3] |
| Retention | Rebuilt from events; gone at deletion [Source: DM row "Reliability, XP, streak, badges"] |
| Proposed legal basis | 6(1)(b) [Source: DM row "Reliability, XP, streak, badges"] |
| Security | Part D |

> **OPEN QUESTION FOR COUNSEL (Q8)**
> Auto-approval after `verify_timeout_hours` is treated as a game outcome, not an automated decision with legal or similarly significant effect: counsel to confirm. [Source: DPIA section 1; DPIA section 6; SPEC AC-5.3]

### 7. Chat, reactions and nudges

| Field | Entry |
| --- | --- |
| Purpose | Pact communication [Source: DM row "Chat messages"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Chat messages (free text, can carry health or injury detail), reactions, nudges, chat snaps [Source: DM rows "Chat messages", "Chat snaps"] |
| Recipients | Partner only; Azure (hosting) [Source: DM rows as above] |
| Transfers | None: Sweden Central [Source: DM section 3] |
| Retention | Messages, reactions, nudges: not set, proposal pact life (OPEN); chat snaps 90 days (Decided) [Source: RET rows "Chat messages", "Snap images"] |
| Proposed legal basis | 6(1)(b) [Source: DM rows as above] |
| Security | Part D |

> **OPEN QUESTION FOR COUNSEL (Q14)**
> Chat retention (Q-P6) and the partner's copy on deletion (Q-P7) are not decided. [Source: DM Q-P6; DM Q-P7; RET "Open items"]

### 8. Reports, blocks and the moderation queue

| Field | Entry |
| --- | --- |
| Purpose | Safety; app-store rules on user-generated content [Source: DM row "Reports and blocks"] |
| Data subjects | Users; third parties shown in a reported image [Source: DM row "Reports and blocks"] |
| Data categories | Reporter, target, reason, reported snap [Source: DM row "Reports and blocks"] |
| Recipients | DSG-IT admin (David is the only admin) [Source: DM row "Reports and blocks"; TM T13] |
| Transfers | None: Sweden Central [Source: DM section 3] |
| Retention | 12 months after closing, less if the reporter's account is deleted (PROPOSED); reported snap until closing plus 30 days (PROPOSED) [Source: RET rows "Reports and blocks", "Reported snap"] |
| Proposed legal basis | 6(1)(f) [Source: DM row "Reports and blocks"] |
| Security | Part D; each view of a reported snap is logged, no list or export of media [Source: TM T13] |

### 9. Push notifications

| Field | Entry |
| --- | --- |
| Purpose | Push [Source: DM row "Notification outbox"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Device row (push token, dual-capture support, OS and app version); outbox rows and push text naming the partner and the event type, no snap [Source: DM rows "Device row", "Notification outbox"; DPIA M19] |
| Recipients | Expo push service, Apple (APNs), Google (FCM) [Source: SP rows "Expo", "Apple", "Google"] |
| Transfers | US-based or global providers; DPF or SCCs to confirm [Source: SP rows "Expo", "Apple", "Google"; DM section 3] |
| Retention | Outbox 30 days (PROPOSED); push transient at the providers, tokens deleted from our side on logout or deletion (In spec) [Source: RET rows "Notification outbox", "Third-party push providers"] |
| Proposed legal basis | 6(1)(b) [Source: DM rows "Device row", "Notification outbox"] |
| Security | Part D |

> **OPEN QUESTION FOR COUNSEL (Q15)**
> Transfer mechanism for Expo, Apple and Google. [Source: SP "Register actions" 3]

### 10. Product analytics and crash reports

| Field | Entry |
| --- | --- |
| Purpose | Funnels; stability [Source: DM rows "Product analytics", "Crash reports"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Pseudonymised user id and screen events, no media; crash stack traces, device, user id [Source: DM rows as above; SP row "Crash reporting provider"] |
| Recipients | PostHog Cloud EU; crash provider NOT CHOSEN [Source: SP rows "PostHog Cloud EU", "Crash reporting provider"] |
| Transfers | PostHog: EU (Frankfurt), none to confirm; crash: depends on the provider [Source: SP rows as above] |
| Retention | Analytics 12 months (PROPOSED); crash reports 90 days proposed (OPEN, provider not chosen) [Source: RET rows "Product analytics", "Crash reports"] |
| Proposed legal basis | OPEN: consent likely for analytics (ePrivacy); crash OPEN [Source: DM rows as above] |
| Security | Part D; no snap or chat text in a crash report or analytics [Source: SP row "Crash reporting provider"; TM T6] |

> **OPEN QUESTION FOR COUNSEL (Q15)**
> Basis and consent screen for analytics; crash provider choice. [Source: DM Q-P8; DPIA M21]

### 11. Application logs and IP addresses

| Field | Entry |
| --- | --- |
| Purpose | Operation, security, rate limits [Source: DM row "Application logs and IP addresses"] |
| Data subjects | Users [Source: DM section 1] |
| Data categories | Application logs, IP addresses [Source: DM row "Application logs and IP addresses"] |
| Recipients | Azure Log Analytics [Source: DM row as above; SP row "Microsoft Azure"] |
| Transfers | None: Sweden Central [Source: DM row as above] |
| Retention | 30 days, 0.2 GB cap (Decided, brief) [Source: RET row "Application logs, IP addresses"] |
| Proposed legal basis | 6(1)(f) [Source: DM row as above] |
| Security | Part D; signed links are never logged [Source: TM T5; TM T6] |

### 12. Backups

| Field | Entry |
| --- | --- |
| Purpose | Recovery [Source: DM row "Backups"] |
| Data subjects | As the source data [Source: DM row "Backups"] |
| Data categories | As the source data [Source: DM row "Backups"] |
| Recipients | Azure [Source: DM row "Backups"] |
| Transfers | None: Sweden Central [Source: DM row "Backups"] |
| Retention | PostgreSQL backups 7 days (Decided, brief); erasure reaches backups by expiry, not at once; a restore re-applies deletions made since [Source: RET row "PostgreSQL backups"; RET "Erasure and backups"] |
| Proposed legal basis | 6(1)(f) [Source: DM row "Backups"] |
| Security | Part D; Blob soft delete or versions only if 7 days or less (Architect to confirm) [Source: RET row "Blob soft delete or versions"] |

### 13. Device cache and live camera preview

| Field | Entry |
| --- | --- |
| Purpose | Fast viewing; lets the user and people nearby see that the lens is live [Source: DM rows "Device cache of snaps", "Live camera preview"] |
| Data subjects | Users; people in view of the lens [Source: DM row "Live camera preview"] |
| Data categories | Cached snap images in the app sandbox; preview frames on the user's own screen only [Source: DM rows as above] |
| Recipients | None: stays on the device [Source: DM rows as above] |
| Transfers | None [Source: DM rows as above] |
| Retention | Cache deleted after view or upload, on logout and on account deletion, excluded from OS backup (PROPOSED); preview frames never written or sent (PROPOSED) [Source: RET rows "Device snap cache", "Live camera preview frames"] |
| Proposed legal basis | Cache 6(1)(b); preview as snap capture [Source: DM rows as above] |
| Security | Part D [Source: TM T6] |

> **OPEN QUESTION FOR COUNSEL (Q11)**
> Whether the camera stays on between moments is not decided (C-8). [Source: DPIA C-8; DM Q-P11]

> **OPEN QUESTION FOR COUNSEL (Q14)**
> Every PROPOSED or OPEN period in Part B is for David and counsel before WP9. [Source: RET "Open items"]

## Part C. Outside this record

Money stakes (WP11): escrow, identity documents (KYC), payments and 18+ for stakes are outside the MVP records and need their own map, a DPIA addendum and legal advice first [Source: DM section 3A; SP row "Payment provider"].

GitHub and the app stores hold no user data, or developer and tester data only [Source: SP rows "GitHub", "Apple App Store, Google Play, TestFlight"].

## Part D. General description of security measures

- Snaps in a private storage container, encrypted at rest, no anonymous access [Source: DPIA M15; SPEC AC-4.4].
- Read links signed per request, expiring in 5 minutes, after a membership check [Source: SPEC AC-4.4; TM T5].
- Upload by a short-lived delegated link; media bytes never pass through the API; no storage account key in configuration; managed identity [Source: SPEC AC-4.1; SP row "Microsoft Azure"].
- A non-member gets "not found" on every pact, session, snap, chat and media route [Source: SPEC AC-X7].
- Uploads size-capped and type-checked; stored images carry no EXIF location or device identifiers [Source: SPEC AC-4.2].
- The event log refuses update and delete for the application roles; erasure runs under a separate narrow role [Source: RET row "domain_events"; TM T9; DEC ADR 0005].
- Admin routes separate from member sign-in, with logged views of reported snaps and no list or export of media [Source: TM T13].
- Push carries text only; no snap in push, analytics, crash reports or logs [Source: TM T6; DPIA M19].

> **OPEN QUESTION FOR COUNSEL (Q12)**
> If high residual risks remain after mitigation (R-1, R-2, R-3), is prior consultation under Art. 36 required? [Source: DPIA C-6; DPIA section 1]

## Part E. Data flow

At Start the consent sheet, the planned length and the camera permission reach the API in the EU; the server draws the moments and keeps them secret until each triggers; the trigger reaches the open app over the realtime channel, or the background app as a text-only push; the device captures front and back and uploads directly to storage, where a job strips EXIF and makes the rendition and thumbnail; the partner gets a text-only push and reads the snap through a 5-minute signed link; at the end the snap set goes to the partner with its missed count; on day 91 the media expires, and on account deletion the images are removed at once, events anonymised and backups age out in 7 days [Source: DM section 3].

Snaps, chat and events stay in the EU/EEA by design; push tokens and push text reach US-headquartered providers, and possibly the email and crash providers once chosen [Source: DM section 3].

Reviewed by counsel: ____ Date: ____
