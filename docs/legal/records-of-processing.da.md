# CoTraining fortegnelse over behandlingsaktiviteter (art. 30, dataansvarlig; udkast)

**Status: UDKAST (DRAFT). Ikke gennemgået af rådgiver. Ikke offentliggjort. Ikke juridisk rådgivning.** Første udkast til juridisk gennemgang (SPEC AC-9.4; TM 5A C3). Intet her siger, at CoTraining overholder GDPR [Source: DM header; DPIA header]. Den beskrevne behandling er tilsigtet behandling: efter D6 er kameraflowet låst, indtil betingelserne C1 til C4 er lukket [Source: D6; D8].

Maskinudkast til oversættelse; skal kontrolleres af rådgiver eller oversætter. Den engelske fil `records-of-processing.en.md` er grundlaget.

Kildehenvisninger, bokse og statusord er forklaret i `README.md`. Fortegnelsen bygger på datakortet (DM section 1), opbevaringsplanen (RET) og underdatabehandlerregistret (SP). Datakortet er grundlaget for fortegnelsen efter art. 30, som skal findes før den lukkede beta [Source: DM header; DPIA C-7].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q13)**
> Felterne nedenfor (dataansvarlig, formål, registrerede, kategorier af oplysninger, modtagere, overførsler, opbevaring, sikkerhed) følger almindelig viden om art. 30, stk. 1; artiklen er ikke læst i denne kørsel. Rådgiver bekræfter feltlisten. Ingen databehandleraftale efter art. 28 er underskrevet endnu. [Source: SP header; DPIA C-7]

## Del A. Dataansvarlig

| Felt | Indhold | Kilde |
| --- | --- | --- |
| Dataansvarlig | DSG-IT (David), formodet, skal bekræftes | [Source: DM header; DM Q-P1] |
| Adresse og kontakt | [indsættes] | [Source: DM header] |
| Databeskyttelsesrådgiver (DPO) | [OPEN: ingen udpeget; DSG-IT afgør, om der kræves en] | [Source: DPIA section 7; DM Q-P9] |
| Fælles dataansvarlig | [OPEN] | [Source: DM Q-P1; DM Q-P10] |
| Databehandlere | Se del B "Modtagere" og underdatabehandlerregistret | [Source: SP] |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q1)**
> Eneste dataansvarlige, eller fælles dataansvar med den partner, der modtager og gemmer snaps (art. 26)? [Source: DM Q-P1; DM Q-P10]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q6)**
> Om der kræves en DPO, og de danske særregler, afgøres af dansk rådgiver. [Source: DM Q-P9; DPIA section 7; DPIA C-3]

## Del B. Behandlingsaktiviteter

Retsgrundlagene er forslag, som rådgiver skal bekræfte, ikke beslutninger; opbevaringsstatus er kopieret fra RET, som de står [Source: DM section 1; RET header].

Registrerede overalt: brugere (begge partnere i en pagt) og, hvor det er angivet, tilstedeværende [Source: DM section 1; DM section 2].

### 1. Konto og identitet

| Felt | Indhold |
| --- | --- |
| Formål | Konto; vise partneren hvem brugeren er; login; frister og sprog; berettigelse [Source: DM rows "Email, display name, avatar", "Auth identity", "Timezone, locale", "Age confirmation 16+"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | E-mail, visningsnavn, avatar; login-identitet (udbyder, id) og refresh tokens; tidszone, sprog; hændelse med 16+-bekræftelse [Source: DM rows as above] |
| Modtagere | Partner (navn, avatar); Apple og Google ved login; Azure (hosting); e-mailafsender til login-links (NOT CHOSEN) [Source: DM row "Email, display name, avatar"; SP rows "Apple", "Google", "Microsoft Azure", "Email sender"] |
| Overførsler | Apple og Google: globalt, grundlag bekræftes; e-mailafsender afhænger af leverandøren [Source: SP rows "Apple", "Google", "Email sender"] |
| Opbevaring | Konto indtil sletning, slettet inden for 30 dage efter `DELETE /me`, refresh tokens ved udløb eller logud (Decided); inaktive konti advares efter 12 måneder, slettes efter 13 (PROPOSED); 16+-hændelsen anonymiseres ved sletning [Source: RET rows "Account", "Inactive accounts"; DM row "Age confirmation 16+"] |
| Foreslået retsgrundlag | 6(1)(b); 16+-bekræftelse OPEN [Source: DM rows as above] |
| Sikkerhed | Del D |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q4)**
> Aldersreglen og grundlaget for registreringen af aldersbekræftelsen er åbne. [Source: DM row "Age confirmation 16+"; DM Q-P5; TM 5A C2]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q7)**
> Sletning anonymiserer brugerens hændelser i loggen, der kun kan tilføjes (ADR 0005, Proposed); rådgiver bekræfter, at det er tilstrækkeligt. [Source: TM 5A C5; DEC ADR 0005; RET row "domain_events"]

### 2. Pagter og invitationer

| Felt | Indhold |
| --- | --- |
| Formål | Kernetjenesten; invitation [Source: DM rows "Pact, terms, plan", "Invite codes and preview"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | Pagt, vilkår, plan, ugemål, omlægninger; invitationskoder og forhåndsvisning; bodsregnskab (beløbskolonner ubrugte) [Source: DM rows "Pact, terms, plan", "Invite codes and preview", "Forfeit ledger"] |
| Modtagere | Partner; enhver med et invitationslink ser inviterendes navn, pålidelighed og vilkår; Azure (hosting) [Source: DM rows as above; SP row "Microsoft Azure"] |
| Overførsler | Ingen: Sweden Central [Source: DM section 3; SP row "Microsoft Azure"] |
| Opbevaring | Pagtdata kontoens levetid (partnerens kopi Q14); invitationer indtil udløb, derefter slettet efter 30 dage (PROPOSED) [Source: DM row "Pact, terms, plan"; RET row "Invites"] |
| Foreslået retsgrundlag | 6(1)(b) [Source: DM rows as above] |
| Sikkerhed | Del D |

### 3. Live-session og samtykkeregistrering

| Felt | Indhold |
| --- | --- |
| Formål | Bevis, streak; bevis for oplysning og accept ved Start [Source: DM rows "Session", "Consent acknowledgement at Start"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | Sessionens start, slut, planlagte minutter, status; samtykkebekræftelse i hændelsen `session_started` med tekstversion og sprog; partnerens bekræftelse ved underskrift [Source: DM rows "Session", "Consent acknowledgement at Start"; TM T8; SPEC AC-9.5] |
| Modtagere | Partner (session); ingen for samtykkeregistreringen; Azure (hosting) [Source: DM rows as above] |
| Overførsler | Ingen: Sweden Central [Source: DM section 3] |
| Opbevaring | Sessions- og planregistreringer kontoens levetid, anonymiseres ved sletning (Decided); samtykkebekræftelse bevares som bevis, så længe hændelsesloggen bevares, anonymiseres ved sletning (PROPOSED) [Source: RET rows "Session and plan records", "Consent acknowledgement"] |
| Foreslået retsgrundlag | 6(1)(b); 6(1)(a) for kameraoptagelse OPEN [Source: DM row "Consent acknowledgement at Start"] |
| Sikkerhed | Del D |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q2)**
> Samtykke ved hver Start eller nødvendighed for kontrakten for brugerens egen optagelse; hvad en bruger, der siger nej, kan gøre. [Source: DM Q-P2; DPIA R-13]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q5)**
> Om samtykkeordlyden og den gemte registrering samt partnerens samtykke til at modtage ved underskrift er nok. [Source: TM 5A C4; DPIA C-5; DM Q-P10]

### 4. Automatiske snaps (begge kameraer)

| Felt | Indhold |
| --- | --- |
| Formål | Bevis for træning, som partneren ser [Source: DM row "Snap images"] |
| Registrerede | Brugere; **tilstedeværende** (personer fanget af et af kameraerne, som ikke har sagt ja til noget) [Source: DM row "Snap images"; DPIA R-2] |
| Kategorier af oplysninger | For- og bagbilleder (brugeren, rummet, tredjemand); snap-tidspunkter (trukne tider, udløsningstider, årsag til misset); snap-metadata (miniature, optagemåde, apptilstand, optagetidspunkt); EXIF-placering og enheds-id'er fjernet [Source: DM rows "Snap images", "Snap moments", "Snap metadata"; SPEC AC-4.2] |
| Modtagere | Partner; Azure Blob (databehandler); push-beskeder indeholder intet billede [Source: DM row "Snap images"; SP row "Microsoft Azure"] |
| Overførsler | Ingen for lagring: Sweden Central; supportadgang uden for EU bekræftes [Source: SP row "Microsoft Azure"] |
| Opbevaring | 90 dage fra optagelse, derefter udløbet og billedet slettet, metadata bevares (Decided); egen sletning og medlem, der forlader pagten, straks (In spec); ved sletning af kontoen straks (In spec); indberettet snap bevares til indberetningen lukkes plus 30 dage (PROPOSED) [Source: RET rows "Snap images", "Snap deleted by its owner", "Snaps on account deletion", "Reported snap"] |
| Foreslået retsgrundlag | Bruger: 6(1)(a) ved hver Start plus 6(1)(b). Tilstedeværende: intet grundlag fundet [Source: DM row "Snap images"] |
| Sikkerhed | Del D |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q3)**
> Der er ikke fundet noget grundlag for tilstedeværende; uden et grundlag kan den automatiske vej ikke lanceres i sin nuværende form. [Source: TM 5A C1; DPIA C-1; DPIA section 8 item 3; DM Q-P3]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q10)**
> Tilfældigt følsomt indhold i snaps; bekræft at der ikke sker behandling efter art. 9, så længe der ikke køres ansigtsgenkendelse eller indholdsanalyse. [Source: DM Q-P4]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q2)**
> Brugerens eget grundlag, som aktivitet 3. [Source: DM Q-P2]

### 5. Manuel check-in (uden foto, D8)

| Felt | Indhold |
| --- | --- |
| Formål | Bevis ved partnerens godkendelse af en session, der er startet og afsluttet manuelt, uden foto [Source: D8] |
| Registrerede | Brugere [Source: DM row "Session"] |
| Kategorier af oplysninger | Kun sessionsregistreringen: start, slut, planlagte minutter, status; intet billede, ingen kamera-, medie-, push- eller realtidsdata [Source: DM row "Session"; D8] |
| Modtagere | Partner; Azure (hosting) [Source: DM row "Session"; SP row "Microsoft Azure"] |
| Overførsler | Ingen: Sweden Central [Source: DM section 3] |
| Opbevaring | Kontoens levetid; anonymiseres ved sletning (Decided) [Source: RET row "Session and plan records"] |
| Foreslået retsgrundlag | 6(1)(b) [Source: DM row "Session"] |
| Sikkerhed | Del D |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q17)**
> Besluttet som en tilstand før porten for David og hans syntetiske testkonti; om den forbliver for rigtige brugere efter porten, er Davids beslutning. [Source: D8]

### 6. Afgørelser, ugeafslutning, streak og spil

| Felt | Indhold |
| --- | --- |
| Formål | Partnerens verificering; spil (pålidelighed, XP, streak, badges) [Source: DPIA section 2; DM row "Reliability, XP, streak, badges"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | Godkendelse eller bestridelse, markering af automatisk godkendelse; pålidelighed, XP, streak, badges (en adfærdsprofil; pålidelighed vises på invitationer) [Source: SPEC AC-5.3; DM row "Reliability, XP, streak, badges"] |
| Modtagere | Partner; modtagere af en invitation ser kun pålidelighed [Source: DM row "Reliability, XP, streak, badges"] |
| Overførsler | Ingen: Sweden Central [Source: DM section 3] |
| Opbevaring | Genopbygges fra hændelser; væk ved sletning [Source: DM row "Reliability, XP, streak, badges"] |
| Foreslået retsgrundlag | 6(1)(b) [Source: DM row "Reliability, XP, streak, badges"] |
| Sikkerhed | Del D |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q8)**
> Automatisk godkendelse efter `verify_timeout_hours` behandles som et spilresultat, ikke som en automatisk afgørelse med retsvirkning eller tilsvarende betydelig virkning: rådgiver bekræfter. [Source: DPIA section 1; DPIA section 6; SPEC AC-5.3]

### 7. Chat, reaktioner og nudges

| Felt | Indhold |
| --- | --- |
| Formål | Kommunikation i pagten [Source: DM row "Chat messages"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | Chatbeskeder (fritekst, kan indeholde oplysninger om helbred eller skader), reaktioner, nudges, chat-snaps [Source: DM rows "Chat messages", "Chat snaps"] |
| Modtagere | Kun partneren; Azure (hosting) [Source: DM rows as above] |
| Overførsler | Ingen: Sweden Central [Source: DM section 3] |
| Opbevaring | Beskeder, reaktioner, nudges: ikke fastsat, forslag pagtens levetid (OPEN); chat-snaps 90 dage (Decided) [Source: RET rows "Chat messages", "Snap images"] |
| Foreslået retsgrundlag | 6(1)(b) [Source: DM rows as above] |
| Sikkerhed | Del D |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q14)**
> Opbevaring af chat (Q-P6) og partnerens kopi ved sletning (Q-P7) er ikke besluttet. [Source: DM Q-P6; DM Q-P7; RET "Open items"]

### 8. Indberetninger, blokeringer og moderationskøen

| Felt | Indhold |
| --- | --- |
| Formål | Sikkerhed; appbutikkernes regler for brugergenereret indhold [Source: DM row "Reports and blocks"] |
| Registrerede | Brugere; tredjemand vist i et indberettet billede [Source: DM row "Reports and blocks"] |
| Kategorier af oplysninger | Indberetter, mål, årsag, indberettet snap [Source: DM row "Reports and blocks"] |
| Modtagere | DSG-IT's administrator (David er eneste administrator) [Source: DM row "Reports and blocks"; TM T13] |
| Overførsler | Ingen: Sweden Central [Source: DM section 3] |
| Opbevaring | 12 måneder efter lukning, kortere hvis indberetterens konto slettes (PROPOSED); indberettet snap til lukning plus 30 dage (PROPOSED) [Source: RET rows "Reports and blocks", "Reported snap"] |
| Foreslået retsgrundlag | 6(1)(f) [Source: DM row "Reports and blocks"] |
| Sikkerhed | Del D; hver visning af et indberettet snap logges, ingen liste eller eksport af medier [Source: TM T13] |

### 9. Push-notifikationer

| Felt | Indhold |
| --- | --- |
| Formål | Push [Source: DM row "Notification outbox"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | Enhedsrække (push token, understøttelse af dobbeltoptagelse, OS- og appversion); udbakkerækker og push-tekst med partnerens navn og hændelsestypen, intet snap [Source: DM rows "Device row", "Notification outbox"; DPIA M19] |
| Modtagere | Expos push-tjeneste, Apple (APNs), Google (FCM) [Source: SP rows "Expo", "Apple", "Google"] |
| Overførsler | Amerikanske eller globale udbydere; DPF eller SCC bekræftes [Source: SP rows "Expo", "Apple", "Google"; DM section 3] |
| Opbevaring | Udbakke 30 dage (PROPOSED); push er flygtig hos udbyderne, tokens slettes hos os ved logud eller sletning (In spec) [Source: RET rows "Notification outbox", "Third-party push providers"] |
| Foreslået retsgrundlag | 6(1)(b) [Source: DM rows "Device row", "Notification outbox"] |
| Sikkerhed | Del D |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q15)**
> Overførselsgrundlag for Expo, Apple og Google. [Source: SP "Register actions" 3]

### 10. Produktanalyse og nedbrudsrapporter

| Felt | Indhold |
| --- | --- |
| Formål | Tragte; stabilitet [Source: DM rows "Product analytics", "Crash reports"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | Pseudonymiseret bruger-id og skærmhændelser, ingen medier; stakspor, enhed og bruger-id i nedbrudsrapporter [Source: DM rows as above; SP row "Crash reporting provider"] |
| Modtagere | PostHog Cloud EU; nedbrudsleverandør NOT CHOSEN [Source: SP rows "PostHog Cloud EU", "Crash reporting provider"] |
| Overførsler | PostHog: EU (Frankfurt), ingen, bekræftes; nedbrud: afhænger af leverandøren [Source: SP rows as above] |
| Opbevaring | Analyse 12 måneder (PROPOSED); nedbrudsrapporter 90 dage foreslået (OPEN, leverandør ikke valgt) [Source: RET rows "Product analytics", "Crash reports"] |
| Foreslået retsgrundlag | OPEN: samtykke sandsynligt for analyse (ePrivacy); nedbrud OPEN [Source: DM rows as above] |
| Sikkerhed | Del D; ingen snap- eller chattekst i en nedbrudsrapport eller i analyse [Source: SP row "Crash reporting provider"; TM T6] |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q15)**
> Grundlag og samtykkeskærm for analyse; valg af nedbrudsleverandør. [Source: DM Q-P8; DPIA M21]

### 11. Applikationslogs og IP-adresser

| Felt | Indhold |
| --- | --- |
| Formål | Drift, sikkerhed, hastighedsbegrænsning [Source: DM row "Application logs and IP addresses"] |
| Registrerede | Brugere [Source: DM section 1] |
| Kategorier af oplysninger | Applikationslogs, IP-adresser [Source: DM row "Application logs and IP addresses"] |
| Modtagere | Azure Log Analytics [Source: DM row as above; SP row "Microsoft Azure"] |
| Overførsler | Ingen: Sweden Central [Source: DM row as above] |
| Opbevaring | 30 dage, loft på 0,2 GB (Decided, brief) [Source: RET row "Application logs, IP addresses"] |
| Foreslået retsgrundlag | 6(1)(f) [Source: DM row as above] |
| Sikkerhed | Del D; signerede links logges aldrig [Source: TM T5; TM T6] |

### 12. Backup

| Felt | Indhold |
| --- | --- |
| Formål | Genetablering [Source: DM row "Backups"] |
| Registrerede | Som kildedataene [Source: DM row "Backups"] |
| Kategorier af oplysninger | Som kildedataene [Source: DM row "Backups"] |
| Modtagere | Azure [Source: DM row "Backups"] |
| Overførsler | Ingen: Sweden Central [Source: DM row "Backups"] |
| Opbevaring | PostgreSQL-backup 7 dage (Decided, brief); sletning når backup ved udløb, ikke straks; en genetablering genanvender de sletninger, der er sket siden [Source: RET row "PostgreSQL backups"; RET "Erasure and backups"] |
| Foreslået retsgrundlag | 6(1)(f) [Source: DM row "Backups"] |
| Sikkerhed | Del D; soft delete eller versioner i Blob kun hvis 7 dage eller kortere (Architect to confirm) [Source: RET row "Blob soft delete or versions"] |

### 13. Cache på enheden og live-kameravisning

| Felt | Indhold |
| --- | --- |
| Formål | Hurtig visning; lader brugeren og personer i nærheden se, at kameraet er aktivt [Source: DM rows "Device cache of snaps", "Live camera preview"] |
| Registrerede | Brugere; personer inden for kameraets synsfelt [Source: DM row "Live camera preview"] |
| Kategorier af oplysninger | Cachede snap-billeder i appens sandkasse; visningsbilleder kun på brugerens egen skærm [Source: DM rows as above] |
| Modtagere | Ingen: bliver på enheden [Source: DM rows as above] |
| Overførsler | Ingen [Source: DM rows as above] |
| Opbevaring | Cache slettes efter visning eller upload, ved logud og ved sletning af kontoen, udelades af OS-backup (PROPOSED); visningsbilleder skrives eller sendes aldrig (PROPOSED) [Source: RET rows "Device snap cache", "Live camera preview frames"] |
| Foreslået retsgrundlag | Cache 6(1)(b); visning som snap-optagelse [Source: DM rows as above] |
| Sikkerhed | Del D [Source: TM T6] |

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q11)**
> Om kameraet er tændt mellem tidspunkterne, er ikke besluttet (C-8). [Source: DPIA C-8; DM Q-P11]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q14)**
> Hver periode i del B, der er PROPOSED eller OPEN, besluttes af David og rådgiver før WP9. [Source: RET "Open items"]

## Del C. Uden for denne fortegnelse

Pengeindsatser (WP11): escrow, identitetsdokumenter (KYC), betalinger og 18+ for indsatser er uden for MVP-fortegnelsen og kræver først deres eget datakort, et tillæg til DPIA og juridisk rådgivning [Source: DM section 3A; SP row "Payment provider"].

GitHub og appbutikkerne har ingen brugerdata, eller kun udvikler- og testerdata [Source: SP rows "GitHub", "Apple App Store, Google Play, TestFlight"].

## Del D. Generel beskrivelse af sikkerhedsforanstaltninger

- Snaps i en privat lagercontainer, krypteret i hvile, ingen anonym adgang [Source: DPIA M15; SPEC AC-4.4].
- Læselinks signeres pr. anmodning og udløber efter 5 minutter, efter kontrol af medlemskab [Source: SPEC AC-4.4; TM T5].
- Upload via et kortlivet delegeret link; mediebytes passerer aldrig API'et; ingen lagerkontonøgle i konfigurationen; administreret identitet [Source: SPEC AC-4.1; SP row "Microsoft Azure"].
- En ikke-medlem får "ikke fundet" på hver pagt-, sessions-, snap-, chat- og medierute [Source: SPEC AC-X7].
- Uploads har størrelsesloft og typekontrol; gemte billeder har ingen EXIF-placering eller enheds-id'er [Source: SPEC AC-4.2].
- Hændelsesloggen afviser opdatering og sletning for applikationsrollerne; sletning kører under en særskilt, snæver rolle [Source: RET row "domain_events"; TM T9; DEC ADR 0005].
- Administratorruter er adskilt fra medlemmernes login, med logning af visninger af indberettede snaps og ingen liste eller eksport af medier [Source: TM T13].
- Push indeholder kun tekst; intet snap i push, analyse, nedbrudsrapporter eller logs [Source: TM T6; DPIA M19].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q12)**
> Hvis høje restrisici består efter afhjælpning (R-1, R-2, R-3), kræves der da forudgående høring efter art. 36? [Source: DPIA C-6; DPIA section 1]

## Del E. Dataflow

Ved Start når samtykkearket, den planlagte længde og kameratilladelsen API'et i EU; serveren trækker tidspunkterne og holder dem hemmelige, til hvert udløses; udløsningen når den åbne app via realtidskanalen eller appen i baggrunden som en push med kun tekst; enheden optager for og bag og uploader direkte til lageret, hvor et job fjerner EXIF og laver visningsversion og miniature; partneren får en push med kun tekst og læser snappet via et signeret link, der gælder i 5 minutter; ved afslutningen går snap-sættet til partneren med antal missede; på dag 91 udløber mediet, og ved sletning af kontoen fjernes billederne straks, hændelser anonymiseres, og backup forsvinder efter 7 dage [Source: DM section 3].

Snaps, chat og hændelser forbliver i EU/EØS som designet; push tokens og push-tekst når udbydere med hovedsæde i USA og muligvis e-mail- og nedbrudsleverandøren, når de er valgt [Source: DM section 3].

Gennemgået af rådgiver: ____ Dato: ____
