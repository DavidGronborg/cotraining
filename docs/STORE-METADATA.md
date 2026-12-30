# Store metadata: listing text, privacy label and data safety

The App Store and Google Play listings for CoTraining in Danish and English, the App Store privacy-label answers, the Google Play data-safety answers and the content-rating notes. David enters them by hand in App Store Connect and the Play Console (`docs/RELEASE-IOS.md`, `docs/RELEASE-ANDROID.md`); no agent signs in to either.

## Status

- **Draft, for the manual-loop build.** The text describes the app as it is built now: sign-in, the pact, Plan week, the manual check-in with the partner's approve or dispute, the rescue, the streak and the weekly recap. Under D6 the build has no camera, microphone, photo or push permission (`apps/mobile/app.config.test.ts`, the D6 guard), so the listing says nothing about snaps. The camera loop is a later release and gets its own listing text and its own answers then.
- **Two columns for every data answer:** "In this build" is the answer to give for the build that is submitted; "Planned" is what changes when the camera loop, push, chat, analytics and crash reporting land. The answers are given again at each submission.
- **Legal drafts are unreviewed and unpublished** (`docs/legal/README.md`). Nothing here says the app is compliant, and no privacy policy URL exists yet.
- **Every fact the record does not settle is marked VERIFY (David)** and collected in the table at the end. Character limits are from knowledge, not checked against the stores today: they are VERIFY too, and every field below is written within them.
- **Voice:** the copy catalogue's (`apps/mobile/lib/i18n/da.ts`, `en.ts`): direct, warm, a little cheeky, never shaming. Its words are reused: pagt, partner, makker, træning, godkend, bestrid, redning, båndet; pact, partner, approve, dispute, rescue, streak. Never "capture".
- Sources: the data inventory is the platform record's `delivery/cotraining/DATA-MAP.md` section 1, `SUB-PROCESSORS.md` and `RETENTION.md` (read only).

## App Store listing

Limits (VERIFY): name 30, subtitle 30, promotional text 170, keywords 100 (comma-separated, no spaces needed), description 4000, what's new 4000.

### Dansk

- **Name** (10): CoTraining
- **Subtitle** (25): Træn sammen. Hold båndet.
- **Promotional text** (139): Lav en pagt med én person, du stoler på. Planlæg ugen, tjek ind, når du træner, og lad din partner godkende. Holder I begge, holder båndet.
- **Keywords** (85): træning,træningsmakker,partner,pagt,streak,motivation,ugeplan,fitness,vane,løb,styrke

**Description**

```text
Det er lettere at holde fast, når nogen venter på dig.

CoTraining er til to. Du og din træningspartner laver en pagt: hvor mange træninger I hver især tager om ugen. Så planlægger I ugen, tjekker ind, når I træner, og holder øje med hinanden. Ingen gruppe, intet feed, ingen fremmede. Bare jer to.

Sådan virker det
- Lav en pagt. Opret den, send linket til din partner, og skriv begge under.
- Planlæg ugen. Vælg dage og tidspunkter op til jeres ugentlige mål. Når ugen er låst, kan du bede om at flytte en træning, før den starter.
- Tjek ind. Start din træning, når du går i gang, og afslut den, når du er færdig.
- Din partner bestemmer. Din partner godkender træningen eller bestrider den med en begrundelse.
- Red hinanden. Misser din partner en træning, kan du redde den inden for fristen.
- Hold båndet. Når I begge når målet, holder båndet en uge mere. Ryger det, er det ingens skyld: I starter forfra sammen.
- Se ugen. Når ugen er lukket, får I en opsummering: træninger, reddede træninger, XP og jeres konsekvenser.

CoTraining findes på dansk og engelsk. Du skal være 16 år eller ældre.
```

**What's new in 0.1.0**

```text
Den første version: pagt, ugeplan, manuel check-in, godkendelse, redning, bånd og ugens opsummering.
```

### English

- **Name** (10): CoTraining
- **Subtitle** (30): Train as two. Keep the streak.
- **Promotional text** (150): Make a pact with one person you trust. Plan the week, check in when you train, and let your partner approve it. If you both show up, the streak holds.
- **Keywords** (94): workout,training buddy,accountability,partner,pact,streak,motivation,weekly plan,fitness,habit

**Description**

```text
It's easier to keep going when someone is counting on you.

CoTraining takes two. You and your training partner make a pact: how many sessions each of you does a week. Then you plan the week, check in when you train and keep an eye on each other. No group, no feed, no strangers. Just the two of you.

How it works
- Make a pact. Create it, send the link to your partner and both sign.
- Plan the week. Pick days and times up to your weekly target. Once the week is locked you can ask to move a session before it starts.
- Check in. Start your session when you begin and end it when you're done.
- Your partner decides. Your partner approves the session or disputes it with a reason.
- Rescue each other. If your partner misses a session, you can rescue it within the window.
- Keep the streak. When you both reach the target, the streak holds another week. If it breaks, it's nobody's fault: you start again together.
- See the week. Once the week is closed you get a recap: sessions, rescues, XP and your forfeits.

CoTraining is in Danish and English. You must be 16 or older.
```

**What's new in 0.1.0**

```text
The first version: pact, weekly plan, manual check-in, approval, rescue, streak and the weekly recap.
```

### Both languages

- **Primary language:** Danish (`docs/RELEASE-IOS.md` step 3).
- **Category:** Health & Fitness, secondary Lifestyle. VERIFY (David).
- **Support URL, marketing URL, privacy policy URL:** `<support URL>`, `<marketing URL>`, `<privacy policy URL>`. None exists: the policy drafts are unpublished. VERIFY (David).
- **Copyright:** `<year> DSG-IT`. VERIFY (David): the legal name on the listing.
- **App Review notes** (for a build beyond TestFlight internal testing, which needs no review): "CoTraining is a two-person app. To review it you need two accounts that share a pact. `<how the reviewer signs in>`." VERIFY (David): the D8 test sign-in must be off before any release beyond internal testing (`docs/RELEASE-IOS.md` step 11), so a review needs Sign in with Apple or a review account David decides. No passphrase or account is ever written here.

## Google Play listing

Limits (VERIFY): title 30, short description 80, full description 4000, release notes 500.

### Dansk

- **Title** (10): CoTraining
- **Short description** (65): Træn sammen med én makker. Planlæg ugen, tjek ind og hold båndet.
- **Full description:** the App Store description above (Dansk), unchanged.
- **Release notes (0.1.0):** the App Store "What's new" above (Dansk).

### English

- **Title** (10): CoTraining
- **Short description** (68): Train with one partner. Plan the week, check in and keep the streak.
- **Full description:** the App Store description above (English), unchanged.
- **Release notes (0.1.0):** the App Store "What's new" above (English).

### Both languages

- **Default language:** Danish (`da-DK`). **Category:** Health & Fitness. VERIFY (David): whether that category asks for Play's health-app declaration.
- **Contact email and website:** `<support email>`, `<website>`. VERIFY (David).

## App Store privacy label

Apple's question is what the app and its server collect. "Linked to the user" is yes for everything collected, since it sits on the account. Tracking (in Apple's sense: linking with other companies' data for ads or sharing with data brokers): **No** for every row; the analytics basis is open (Q-P8), so that answer is VERIFY (David) once analytics lands.

| Data type (Apple) | What it is (DATA-MAP) | In this build | Planned | Linked to the user | Used for tracking | Purpose |
| --- | --- | --- | --- | --- | --- | --- |
| Contact info: email address | Account email (Apple relay, Google or magic link) | Yes, when a sign-in provider is on. VERIFY (David): which sign-in the submitted build has | Yes | Yes | No | App functionality |
| Contact info: name | Display name | Yes | Yes | Yes | No | App functionality |
| Identifiers: user id | Account id; Apple or Google subject | Yes | Yes | Yes | No | App functionality |
| User content: other user content | Pact and terms, weekly plan, reschedules, approvals and dispute reasons, rescues; reports (reason code, target, status, outcome, timestamps), blocks and legal holds (wp9-report-block-admin) | Yes | Yes | Yes | No | App functionality |
| Health and fitness: fitness | Sessions: when and how long someone trained, against the weekly plan (a manual log; no HealthKit, no sensor) | Yes | Yes | Yes | No | App functionality. VERIFY (David): Fitness, or other user content |
| User content: photos | Snap images, front and back; chat snaps | No | Yes (camera loop) | Yes | No | App functionality |
| User content: other user content (messages) | Chat messages, reactions, nudges | No | Yes | Yes | No | App functionality |
| Identifiers: device id | Push token | No | Yes (push) | Yes | No | App functionality |
| Usage data: product interaction | Screen events, pseudonymised id (PostHog EU) | No | Yes, basis OPEN (Q-P8) | VERIFY (David) | No | Analytics |
| Diagnostics: crash data, performance data | Crash reports | No | Yes, provider not chosen | VERIFY (David) | No | App functionality |
| Other data | Timezone, locale, the 16+ confirmation | Yes | Yes | Yes | No | App functionality. VERIFY (David): whether Apple counts these |
| (server logs) | IP addresses in the hosting logs, 30 days | Yes | Yes | VERIFY (David) | No | Security, operation. VERIFY (David): whether Apple's label covers operational logs |

Not collected, now or planned: location, contacts, financial info, browsing and search history, sensitive info, audio. Stakes and payments (WP11) are outside this answer. Health data (HealthKit, Health Connect, body measurements) is not collected; session records are declared above as fitness data.

Reports, blocks and legal holds are kept under the existing user-content row (linked, no tracking, app functionality); whether Apple wants them as their own type is VERIFY (David). A reported or blocked person is not told.

## Google Play data safety

Play's questions: what is collected, what is shared, how it is protected, and how a user deletes it.

| Play category: type | In this build | Planned | Required or optional | Purpose |
| --- | --- | --- | --- | --- |
| Personal info: name | Collected | Collected | Required | Account management, app functionality |
| Personal info: email address | Collected when a sign-in provider is on (VERIFY, as above) | Collected | Required | Account management |
| Personal info: user ids | Collected | Collected | Required | Account management |
| App activity: other user-generated content (pact, plan, dispute reasons, reports, blocks, legal holds) | Collected | Collected | Required | App functionality |
| Health and fitness: fitness info (sessions: when and how long someone trained) | Collected | Collected | Required | App functionality. VERIFY (David): Fitness info, or other user-generated content, as on Apple |
| Messages: other in-app messages (chat) | Not collected | Collected | Optional | App functionality |
| Photos and videos: photos (snaps) | Not collected | Collected | Required for the camera loop | App functionality |
| Device or other ids (push token) | Not collected | Collected | Optional | App functionality |
| App activity: app interactions (analytics) | Not collected | Collected, basis OPEN (Q-P8) | VERIFY (David) | Analytics |
| App info and performance: crash logs, diagnostics | Not collected | Collected, provider not chosen | VERIFY (David) | App functionality |

- **Shared with third parties:** No, in this build. Hosting is Microsoft Azure in Sweden Central, a processor acting for DSG-IT (`SUB-PROCESSORS.md`), and a partner sees what the user puts into the pact, which the user starts. Planned: push text through Expo, Apple and Google (US-based processors). VERIFY (David): whether Play counts either as sharing.
- **Encrypted in transit:** Yes. The app calls the API over HTTPS only; a preview or production build refuses a plain `http` or local address (`apps/mobile/app.config.test.ts`, the https rule).
- **Deletion request:** VERIFY (David). The API's account deletion has landed: `DELETE /v1/me` (AC-9.2, slice `wp9-erasure-export-retention`) cuts sign-in and every route at once and anonymises the account within 30 days (the tick's completion step). The in-app controls for deletion and export have landed in Settings (slice `wp9-retract-and-retention-mobile`); opening the export file inside the app (it needs a file-system and share module, David's decision) and the web link Play asks for, where a user can request deletion, are still open. Reports, blocks and legal holds are kept after an erasure with the user's id as a pseudonym of the anonymised account (no name, address or text stays), and an active legal hold defers the completion until it is released (`docs/DECISIONS.md`, wp9-erasure-export-retention item 17, VERIFY David).
- **Data stays in the EU:** account, pact and session data in PostgreSQL, Sweden Central (`DATA-MAP.md` section 3). Backups age out in 7 days.

## Content rating and audience

- **Age:** 16 or older (the brief's rule; screen 2 asks for the confirmation). Users of 16 and 17 are children in law, and whether they may use the app, and on what conditions, is open (Q-P5). VERIFY (David): Apple's age rating and Play's target-audience groups.
- **User-generated content:** in this build two partners see each other's display names, plans, sessions and dispute reasons (free text), and an invite link shows the inviter's name to whoever holds it. Chat and snaps are planned, not in this build. Reporting and blocking are in this build (slice wp9-report-block-admin, `docs/DECISIONS.md` W10 decisions): a member can Report the pact partner's profile and a partner's checked-in session, and Block the partner on the pact profile while the pact can still end (pending, active, paused) (decisions 3, 13). A report carries a closed reason code (harassment, unsafe, other), never free text (decisions 1, 2). A block ends the pair's running pacts and any live session silently; the partner is never pushed or told, and a blocked pair cannot form or renew a pact (decisions 5, 7, 17, 18). A report pushes nobody. Reports land in a hidden admin review queue with a 24-hour review target; "overdue" is computed when the queue is read, and nothing pushes David (decisions 4, 10). An admin can place a legal hold (`legal_holds`) that freezes a report's target (decision 11). Reports on snaps and chat messages arrive after the WP4 gate, with those features. The reason and block copy awaits David's and counsel's read (decision 2). VERIFY (David): whether this satisfies Apple's and Play's user-generated content rules before the build is listed beyond internal testing.
- **Questionnaire answers** (Apple's age-rating questions, Play's IARC questionnaire): no violence, sexual content, profanity, gambling, drugs or alcohol in the app's own content; users interact with one other user. VERIFY (David): each answer, given in the console.
- **Stakes** (WP11) are not in the app; forfeits are text between two partners, with no money.

## VERIFY (David)

Every fact the record does not settle. Decide by: the first submission beyond internal testing, unless the row says otherwise.

| Fact | What the record says | Source | Decide by |
| --- | --- | --- | --- |
| Character limits per field | From knowledge; every field is written within them | Research E5 | Before entering the text |
| Category (Health & Fitness) and Play's health-app declaration | Not decided | This doc | App record creation |
| Whether session records are Fitness (Apple) and Fitness info (Play), or other user content | Declared as fitness on both stores, the cautious answer; a manual log with no HealthKit | This doc; platform `DATA-MAP.md` | App record creation |
| Data controller's name and contact on the listing | DSG-IT presumed controller, counsel confirms | `DATA-MAP.md` (Q-P1) | Before listing |
| Support URL, support email, marketing URL | None exists | This doc | App record creation |
| Privacy policy URL | Drafts unreviewed and unpublished | `docs/legal/README.md` | Before listing |
| Which sign-in the submitted build has (email collected or not) | Apple and Google off by default; D8 test sign-in synthetic | `docs/RELEASE-IOS.md` step 11 and the Configuration section | Each submission |
| Analytics declaration (linked, tracking) | Basis OPEN | `DATA-MAP.md` (Q-P8) | When analytics lands (W16) |
| Crash reporting declaration | Provider not chosen | `SUB-PROCESSORS.md` | When crash reporting lands (W17) |
| Whether timezone, locale, the 16+ confirmation and server logs belong on the privacy label | Not settled | This doc | Each submission |
| Whether partner visibility or push processors count as sharing on Play | Not settled | This doc | Each submission |
| Account deletion: in-app and on the web | API landed (`DELETE /v1/me`); in-app screens and web link open | AC-9.2, `wp9-erasure-export-retention` | Before listing |
| Age rating and target audience; minors 16 to 17 | 16+ is the rule; minors OPEN | `DATA-MAP.md` (Q-P5) | Before listing |
| Whether the built reporting and blocking satisfies the stores' user-generated content rules | Built for the partner's profile and checked-in sessions, with a 24-hour admin queue and legal holds; snap and chat reports follow the WP4 gate | AC-9.1, AC-9.4; wp9-report-block-admin W10 decisions | Before listing |
| Whether reports, blocks and legal holds change a privacy-label or data-safety answer | Covered by the existing user-content rows on the record; not settled | This doc | Each submission |
| Export compliance (`ITSAppUsesNonExemptEncryption = false`) | Declared in the config, David confirms | `docs/RELEASE-IOS.md` step 6 | First iOS build |
| Android application id | Not chosen; recommended `dk.dsgit.cotraining` | `docs/RELEASE-ANDROID.md` | Before the first Android build |
| App Review sign-in | The D8 test sign-in must be off beyond internal testing | `docs/RELEASE-IOS.md` step 11 | First review submission |
| Copyright and legal name | Not settled | This doc | App record creation |
| Whether to list the manual-loop build at all before the camera loop exists | Not settled | This doc | Before listing beyond internal testing |
