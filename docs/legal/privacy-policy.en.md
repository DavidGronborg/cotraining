# CoTraining privacy policy (draft)

**Status: DRAFT. Not reviewed by counsel. Not published. Not legal advice.** First draft for legal review (SPEC AC-9.4; TM 5A C3). Nothing here states that CoTraining is GDPR compliant [Source: DM header; DPIA header]. The processing described is intended processing: under D6 the camera loop is locked until conditions C1 to C4 close [Source: D6; D8].

Source tags, boxes and status words are explained in `README.md`. Open questions are numbered as in `QUESTIONS-FOR-COUNSEL.md`.

## 1. Status and who we are

CoTraining is DSG-IT's own product, and DSG-IT (David) is the presumed controller of the personal data described here, to be confirmed [Source: DM header; DPIA section 2; DM Q-P1].

Contact: [controller name, address and contact address to be supplied] [Source: DM header].

Nothing is built for real users yet: all tests and demos use synthetic data, and no real person's snap exists [Source: DM header; SPEC AC-X10; DPIA section 9].

> **OPEN QUESTION FOR COUNSEL (Q1)**
> Is DSG-IT the sole controller, or is the partner who receives and saves snaps a joint controller (Art. 26)? This draft names DSG-IT as presumed controller only. [Source: DM Q-P1; DM Q-P10]

> **OPEN QUESTION FOR COUNSEL (Q18)**
> The record holds no controller address, contact address or DPO contact. These are placeholders until David supplies them. [Source: DM header; DPIA section 7]

## 2. What CoTraining does

Two people who know each other sign a training pact; a pact becomes active only after both have signed [Source: DPIA section 2; SPEC AC-2.3].

When a user taps Start, a live session begins, during which the app takes snaps at random moments; at the end the snaps go to the partner as a set with a missed count, and the partner approves or disputes the session [Source: DPIA section 2].

The purpose is to let the partner see that the training happened (accountability), not to monitor, profile or test anyone [Source: DPIA section 2].

A private chat between the two partners holds messages, chat snaps the user takes, reactions and nudges [Source: DPIA section 2; SPEC AC-4.14].

Hosting is Microsoft Azure in Sweden Central [Source: DPIA section 2; SP row "Microsoft Azure"].

## 3. Automatic camera capture

At 2 to 3 random moments during a live session, both cameras take a snap [Source: DPIA section 2].

With the app open, the snap is taken automatically, with an always-visible camera-live indicator and a shutter cue, so a capture is never silent [Source: DPIA section 2; SPEC AC-4.8; SPEC AC-4.11].

With the app in the background, the app sends a loud prompt; the snap is taken only after the user taps it, inside a window of about 2 minutes, and a window that expires with no capture marks the moment missed [Source: DPIA section 2; SPEC AC-4.10].

The user cannot choose, delay, skip, re-roll or preview a moment [Source: SPEC non-goal 12; DPIA section 2].

CoTraining is designed never to take a snap while the app is closed or in the background, never silently, and never outside a live session [Source: SPEC non-goal 12; SPEC section 4 "Camera use (D4)"; TM T17].

The partner cannot trigger the camera: there is no remote start, no remote trigger and no partner-initiated capture [Source: TM T3].

Front and back images are captured at the same instant on a device that supports it, otherwise one after the other within a short configured gap (`dual_capture_max_gap_ms`); each snap records which of the two modes was used (`capture_mode`) [Source: SPEC AC-4.9].

Snaps are photos only: no video, no audio, no face recognition and no analysis of their content [Source: DPIA section 3; SPEC non-goal 13; SPEC non-goal 14].

Location data (EXIF) and device identifiers are stripped from stored images, and there is no upload from the photo gallery [Source: SPEC AC-4.2; SPEC AC-4.14; DPIA section 3].

The camera-live indicator in the app is not hideable, and the operating system's own camera indicator is never suppressed [Source: SPEC AC-4.11; DPIA M3].

In variant B the screen shows a live camera preview between moments; the preview frames are never stored or sent [Source: DM row "Live camera preview"; RET row "Live camera preview frames"; DPIA section 5A].

> **OPEN QUESTION FOR COUNSEL (Q11)**
> Whether the camera stays on between moments is not decided (C-8). Does a visibly live camera whose frames are not kept change the necessity and consent analysis? [Source: DPIA C-8; DPIA R-14; TM T16; DM Q-P11]

## 4. People in the background (bystanders)

Either camera can catch people who are not users: people at the gym, family, children. They are data subjects who agreed to nothing [Source: DM row "Snap images"; DPIA R-2; TM T1].

> **OPEN QUESTION FOR COUNSEL (Q3)**
> The record has found no legal basis for photographing bystanders ("Bystanders: no basis identified"). If none can be found, the automatic path in its current form cannot launch, and the fallbacks named in the record are the prompt path only, user-taken snaps, or no back camera: a scope decision for David. This draft therefore states no basis and no promise to bystanders. The record also proposes a removal route for a depicted non-user (a contact address and a documented procedure), not yet decided. [Source: TM 5A C1; DPIA C-1; DPIA R-2; DPIA M8; DPIA section 8 item 3; AIR C1; DM Q-P3]

## 5. Blur, retract and report

Report and block are designed to exist on every snap, every chat message and every profile; reports go to an admin queue with a 24-hour review target [Source: SPEC AC-9.1].

Blocking the partner ends the pact and ends a live session [Source: SPEC AC-9.1].

A reported snap is designed to be hidden from the partner while the report is reviewed [Source: DPIA M7; RET row "Reported snap"].

> **OPEN QUESTION FOR COUNSEL (Q9)**
> None of these is decided or drawn, and this draft promises none of them: [the back image shown to the partner blurred by default until opened] [a short, time-boxed retract of one's own snap before the partner sees it, counted as missed with reason `user_retracted`] [a one-tap "pause for private place" that ends the session] [a reminder at every Start not to use the app in changing rooms or toilets or to photograph others]. David decides (O-P1); counsel says which the law requires. [Source: TM T1; DPIA M4, M5, M6; DPIA section 5A; DPIA C-4]

## 6. Consent at Start and the partner's receive-consent

Before every Start takes effect, the app is designed to show a short sheet in the user's language saying that snaps will be taken with both cameras at random moments until the session ends, only while the app is open or when the user answers a prompt, that the partner sees them, and that they are kept 90 days [Source: SPEC AC-9.5].

The Start button is the acknowledgement, and the server stores it as part of the `session_started` event, with the consent text version and locale [Source: SPEC AC-9.5; TM T8].

The camera permission is requested with a purpose string before the first Start, and without it no session can start [Source: SPEC AC-9.5; DPIA M2].

The screen where a pact is signed states in plain words that each partner will receive automatic camera snaps from the other's sessions [Source: SPEC AC-2.3].

A user can end a session at any time, and can pause or leave a pact; leaving needs no consent and no reason [Source: DPIA section 6 "Withdrawal of consent"; DPIA M13; TM T3].

> **OPEN QUESTION FOR COUNSEL (Q5)**
> Are the sheet at every Start, the stored acknowledgement and the signing text enough in law, for the user and for the partner who receives the snaps? Is the partner's side a matter for the partner's own notice or consent? Counsel confirms the wording and the record (C4). [Source: TM 5A C4; TM T8; DPIA C-5; DM Q-P2; DM Q-P10; SPEC Q2]

> **OPEN QUESTION FOR COUNSEL (Q2)**
> The basis for the user's own capture is not decided: consent per Start (6(1)(a)) or contract necessity (6(1)(b)). Is ending the session or leaving the pact enough as withdrawal, and what can a user who declines do? [Source: DM Q-P2; DM row "Consent acknowledgement at Start"; DPIA R-13; DPIA section 6]

## 7. Age

Sign-up cannot finish without a confirmation that the user is 16 or older, and the confirmation is stored as an event [Source: SPEC AC-1.5].

Money stakes, which would require 18+, are not part of the product described here [Source: SPEC section 4 "GDPR"; SPEC AC-11.3; DM section 3A].

> **OPEN QUESTION FOR COUNSEL (Q4)**
> The age rule is not decided. The record names the options: keep 16+, raise the floor to 18 for this feature, or allow pairs only within the same age band, with a stronger age gate than a checkbox and a written illegal-content procedure for the admin queue. GDPR Art. 8 and the Danish digital age of consent are for counsel. This draft states only the 16+ confirmation as specified. [Source: TM 5A C2; TM T2; DPIA C-2; DPIA R-3; AIR C2; DM Q-P5; SPEC Q6]

## 8. Manual check-in (no photo)

A manual check-in is a planned session that the user starts and ends by hand and submits with no photo; the partner approves or disputes it, and the verdict, the week close and the streak work on it as on any session [Source: D8; DEC "W3 decisions (slice dom-week-close-streak-verdict)" 8].

A manual check-in uses no camera, no media, no push and no realtime transport [Source: D8].

The data of a manual check-in is the session record only (start, end, planned minutes, status), with the proposed basis 6(1)(b) [Source: DM row "Session"; D8].

Because no image exists, the bystander, minor-capture and camera-consent points of sections 3 to 7 do not arise for a manual check-in [Source: D8; DM row "Session"; DM row "Snap images"].

> **OPEN QUESTION FOR COUNSEL (Q17)**
> The record decides the manual check-in as a pre-gate mode whose testers are David and his own synthetic accounts. Whether it stays available to real users after the gate is for David to decide; this draft describes it as a mode of the product meanwhile. [Source: D8]

## 9. What we process and why

Legal bases are proposals for counsel to confirm, not decisions [Source: DM section 1].

| Data | Purpose | Proposed legal basis | Retention (section 12) | Source |
| --- | --- | --- | --- | --- |
| Email, display name, avatar | Account; show the partner who you are | 6(1)(b) contract | Account row | [Source: DM row "Email, display name, avatar"] |
| Sign-in identity (Apple or Google subject), refresh tokens | Sign-in | 6(1)(b) | Account row | [Source: DM row "Auth identity"] |
| Timezone, locale | Deadlines, language | 6(1)(b) | Account row | [Source: DM row "Timezone, locale"] |
| 16+ confirmation (event) | Eligibility | OPEN (Q4) | Anonymised at deletion | [Source: DM row "Age confirmation 16+"] |
| Device row (push token, dual-capture support, OS and app version) | Push; choose capture mode | 6(1)(b) | Until removed or account deleted | [Source: DM row "Device row"] |
| Pact, plan, weekly targets, reschedules | Core service | 6(1)(b) | Account life | [Source: DM row "Pact, terms, plan"] |
| Session (start, end, planned minutes, status) | Proof, streak | 6(1)(b) | Session and plan records row | [Source: DM row "Session"; RET row "Session and plan records"] |
| Consent acknowledgement at Start | Evidence of notice and agreement | 6(1)(b); 6(1)(a) for camera capture OPEN (Q2) | Consent acknowledgement row | [Source: DM row "Consent acknowledgement at Start"] |
| Snap moments (drawn times, missed reason) | Unpredictable proof | 6(1)(b) | As pact history | [Source: DM row "Snap moments"] |
| Snap images, front and back | Proof of training seen by the partner | User: 6(1)(a) per Start plus 6(1)(b); bystanders: no basis identified (Q3) | Snap rows | [Source: DM row "Snap images"] |
| Snap metadata (thumbnail, capture mode, app state, capture time) | Display | 6(1)(b) | As snaps | [Source: DM row "Snap metadata"] |
| Chat messages, reactions, nudges | Pact communication | 6(1)(b) | NOT SET (Q14) | [Source: DM row "Chat messages"; RET row "Chat messages"] |
| Chat snaps | Chat | 6(1)(b) | Snap rows | [Source: DM row "Chat snaps"] |
| Reports and blocks | Safety; store rules on user content | 6(1)(f) | Reports row | [Source: DM row "Reports and blocks"] |
| Reliability, XP, streak, badges | Game | 6(1)(b) | Rebuilt from events; gone at deletion | [Source: DM row "Reliability, XP, streak, badges"] |
| Event log (`domain_events`) | Replay, audit | 6(1)(b), (f) | Kept; anonymised at deletion | [Source: DM row "domain_events"; RET row "domain_events"] |
| Notification outbox and push text | Push | 6(1)(b) | Outbox row | [Source: DM row "Notification outbox"] |
| Product analytics (pseudonymised id, screen events) | Funnels | OPEN: consent likely (Q15) | Analytics row | [Source: DM row "Product analytics"] |
| Crash reports | Stability | OPEN; provider not chosen (Q15) | Crash row | [Source: DM row "Crash reports"] |
| Application logs and IP addresses | Operation, security, rate limits | 6(1)(f) | Logs row | [Source: DM row "Application logs and IP addresses"] |
| Invite codes and preview | Invitation | 6(1)(b) | Invites row | [Source: DM row "Invite codes and preview"] |

CoTraining collects no health data by design [Source: DM section 2 "Article 9"; SPEC non-goal 3].

> **OPEN QUESTION FOR COUNSEL (Q10)**
> Snaps can incidentally show a body in a changing room, an injury, a medical device or religious context, and chat text can carry health detail. The record's position, that this is not Art. 9 processing while no face recognition or content analysis runs, is for counsel to confirm. [Source: DM Q-P4; DM section 2 "Article 9"]

> **OPEN QUESTION FOR COUNSEL (Q2)**
> Every basis in the table is a proposal. The basis for the user's own capture is the open point of section 6. [Source: DM section 1; DM Q-P2]

## 10. Who receives data

The partner in the pact sees the other partner's name, avatar, pact, sessions, snaps and chat [Source: DM section 1 "Recipients" column].

Anyone holding an invite link sees the inviter's name, reliability and the pact terms [Source: DM row "Invite codes and preview"].

Processors and other recipients, as listed in the sub-processor register; no processor agreement (Art. 28) is signed yet, all are pending [Source: SP header].

| Recipient | Role | Data | Region | Status | Source |
| --- | --- | --- | --- | --- | --- |
| Microsoft Azure (Container Apps, PostgreSQL, Blob and Queue, Log Analytics) | Hosting of all application data, snaps included | Everything in the data map | Sweden Central (EU) | DPA to confirm in David's tenant | [Source: SP row "Microsoft Azure"; DEC "David's decisions"] |
| Expo (push service) | Push relay | Push token, push text (partner name, event type); no snaps | US-based company; relay location to confirm | Pending; transfer mechanism to confirm | [Source: SP row "Expo"] |
| Apple (APNs, Sign in with Apple) | Push delivery; identity | Push token and text; Apple subject and relay email | Global | Apple developer terms; also a controller for the Apple ID | [Source: SP row "Apple"] |
| Google (FCM, Google Sign-In) | Push delivery; identity | Push token and text; Google subject and email | Global | Google terms; also a controller for the Google account | [Source: SP row "Google"] |
| PostHog Cloud EU | Product analytics | Pseudonymised user id, screen events; no media | EU (Frankfurt) | Pending; needs a consent screen | [Source: SP row "PostHog Cloud EU"; DPIA M21] |
| Realtime transport | Delivery of moments and live snaps to the open app | Event ids and moment triggers, no media | Inside the API in Sweden Central; no separate processor | Covered by the Azure row | [Source: SP row "Realtime transport"] |
| Email sender for sign-in links | Transactional email | Email address, link | NOT CHOSEN | Pending | [Source: SP row "Email sender"] |
| Crash reporting provider | Stability | Stack traces, device, user id | NOT CHOSEN | Pending | [Source: SP row "Crash reporting provider"] |

Push messages carry text only: the partner's name and the event type, never a snap [Source: SP row "Expo"; DPIA M19; TM T6].

Snaps, chat and events stay in the EU/EEA by design; push tokens and push text reach US-headquartered providers (Expo, Apple, Google) [Source: DM section 3].

A payment provider exists only for money stakes, which are not part of the product described here [Source: SP row "Payment provider"; DM section 3A].

> **OPEN QUESTION FOR COUNSEL (Q13)**
> No Art. 28 agreement is signed; David records them before any beta (C-7). [Source: SP header; DPIA C-7]

> **OPEN QUESTION FOR COUNSEL (Q15)**
> The transfer mechanism (DPF or SCCs) for Expo, Apple and Google, and the basis and consent screen for analytics, are for counsel; the email and crash providers are not chosen (O-P2). [Source: SP rows "Expo", "Apple", "Google", "Email sender", "Crash reporting provider"; SP "Register actions" 2, 3; DM Q-P8]

## 11. No AI processing of your content

No AI provider is in the product: snaps are never sent to a model, never classified and never used for training [Source: SP "AI processing"; AIU rule 1; AIU rule 4].

CoTraining has no face detection or recognition, no scoring of a snap's content, no AI-generated replies in the chat, and no automated action on a user driven by a model output [Source: AIU rules 1 to 3; AIR section 3].

The partner, not a machine, judges a session [Source: SPEC non-goal 14; AIU rule 3].

> **OPEN QUESTION FOR COUNSEL (Q16)**
> Automated moderation of snaps is not built until David decides it; a model-based answer would need a DPIA update, a provider decision and David's recorded approval first, and would change this section. [Source: AIU rule 5; AIR C5; SP "AI processing"]

## 12. How long we keep it

Each period below is copied from the retention schedule with its status word; a period marked PROPOSED or OPEN is not decided [Source: RET header].

| Data | Period | Status | Source |
| --- | --- | --- | --- |
| Snap images, session and chat | 90 days from capture, then expired and the image deleted; metadata kept | Decided | [Source: RET row "Snap images"] |
| Snap deleted by its owner or by a leaving member | At once | In spec | [Source: RET row "Snap deleted by its owner"; SPEC AC-9.3] |
| Snaps on account deletion | At once; metadata anonymised | In spec | [Source: RET row "Snaps on account deletion"] |
| Reported snap | Hidden pending review; kept until the report closes plus 30 days, then the 90-day rule | PROPOSED | [Source: RET row "Reported snap"] |
| Chat messages, reactions, nudges | Not set; proposal: pact life | OPEN | [Source: RET row "Chat messages"] |
| Session and plan records | Account life; anonymised at deletion | Decided | [Source: RET row "Session and plan records"] |
| Event log | Kept; user ids replaced at deletion | Decided in spec | [Source: RET row "domain_events"] |
| Consent acknowledgement | Kept as evidence while the event log is kept; anonymised at deletion | PROPOSED | [Source: RET row "Consent acknowledgement"] |
| Account (email, name, avatar, sign-in identities, devices) | Until deletion; deleted within 30 days of an account deletion request; refresh tokens at expiry or logout | Decided | [Source: RET row "Account"] |
| Inactive accounts | Warn at 12 months without sign-in, delete at 13 | PROPOSED | [Source: RET row "Inactive accounts"] |
| Invites | Until expiry, then deleted after 30 days | PROPOSED | [Source: RET row "Invites"] |
| Notification outbox | 30 days | PROPOSED | [Source: RET row "Notification outbox"] |
| Reports and blocks | 12 months after closing | PROPOSED | [Source: RET row "Reports and blocks"] |
| Application logs, IP addresses | 30 days | Decided (brief) | [Source: RET row "Application logs, IP addresses"] |
| Database backups | 7 days | Decided (brief) | [Source: RET row "PostgreSQL backups"] |
| Product analytics | 12 months | PROPOSED | [Source: RET row "Product analytics"] |
| Crash reports | 90 days proposed; provider not chosen | OPEN | [Source: RET row "Crash reports"] |
| Live camera preview frames | Never written or sent | PROPOSED | [Source: RET row "Live camera preview frames"] |
| Snap cache on the device | Deleted after view or upload, on logout and on account deletion; excluded from the phone's backup | PROPOSED | [Source: RET row "Device snap cache"] |

No snap expires sooner than 90 days, viewing never deletes a snap, and there are no disappearing snaps [Source: SPEC non-goal 11; SPEC AC-9.3; DPIA M12].

Screenshots or photos of the screen taken by a partner cannot be prevented by the app; the terms forbid sharing a partner's snaps [Source: TM section 6 item 1; RET "Erasure and backups"; DPIA M14].

> **OPEN QUESTION FOR COUNSEL (Q14)**
> Every PROPOSED, OPEN or not-set period above is for David and counsel to decide before WP9, chat retention (Q-P6) first. [Source: RET "Open items"; DM Q-P6]

## 13. Your rights

A user can export their data from the app (`POST /me/export`) and delete their account (`DELETE /me`); deletion completes within 30 days [Source: SPEC AC-9.2].

On deletion the user's images are removed at once and the user's events are anonymised [Source: SPEC AC-9.2; RET "Erasure and backups"; DEC ADR 0005].

The copy in database backups ages out in 7 days, and a backup is never restored into use without re-applying the deletions made since [Source: RET "Erasure and backups"].

Copies a partner chose to keep outside the app, such as screenshots, cannot be reached [Source: RET "Erasure and backups"].

A user can edit their profile [Source: DPIA section 6 "Rectification"].

> **OPEN QUESTION FOR COUNSEL (Q14)**
> What happens to the partner's copy of shared history, and of snaps the partner reported or kept, when one member deletes (Q-P7), is not decided. [Source: DM Q-P7; DPIA section 6 "Erasure"]

> **OPEN QUESTION FOR COUNSEL (Q7)**
> The event log is append-only; erasure anonymises a user's events rather than deleting them (ADR 0005, Proposed). Counsel confirms that this is adequate. Restriction and objection have no procedure yet. [Source: TM 5A C5; TM T9; DEC ADR 0005; DPIA section 6 "Restriction, objection"]

> **OPEN QUESTION FOR COUNSEL (Q18)**
> The policy is expected to name how to contact the controller and that a person may complain to the supervisory authority (Datatilsynet). That is general GDPR knowledge, not read from the record; the wording and contact details are for counsel and David. [Source: DM header; DPIA section 7]

## 14. Security

Snaps are designed to be kept in a private storage container, encrypted at rest, read only through signed links that expire in 5 minutes, with no public link to any snap [Source: DPIA M15; SPEC AC-4.4; DM row "Snap images"].

A person who is not a member of a pact gets "not found" on every pact, session, snap, chat and media route [Source: SPEC AC-X7; DPIA M15].

Images are uploaded directly to storage under a short-lived delegated link, no storage account key exists in configuration, and access uses a managed identity [Source: SPEC AC-4.1; SP row "Microsoft Azure"; DPIA M15].

## 15. Changes and review

This is a first draft for counsel. It is not in force, not shown to any user and not published [Source: SPEC AC-9.4; D6].

Reviewed by counsel: ____ Date: ____
