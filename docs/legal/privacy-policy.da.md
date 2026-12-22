# CoTraining privatlivspolitik (udkast)

**Status: UDKAST (DRAFT). Ikke gennemgået af rådgiver. Ikke offentliggjort. Ikke juridisk rådgivning.** Første udkast til juridisk gennemgang (SPEC AC-9.4; TM 5A C3). Intet her siger, at CoTraining overholder GDPR [Source: DM header; DPIA header]. Den beskrevne behandling er tilsigtet behandling: efter D6 er kameraflowet låst, indtil betingelserne C1 til C4 er lukket [Source: D6; D8].

Maskinudkast til oversættelse; skal kontrolleres af rådgiver eller oversætter. Den engelske fil `privacy-policy.en.md` er grundlaget.

Kildehenvisninger, bokse og statusord er forklaret i `README.md`. Åbne spørgsmål har samme numre som i `QUESTIONS-FOR-COUNSEL.md`.

## 1. Status og hvem vi er

CoTraining er DSG-IT's eget produkt, og DSG-IT (David) er den formodede dataansvarlige for de personoplysninger, der beskrives her; det skal bekræftes [Source: DM header; DPIA section 2; DM Q-P1].

Kontakt: [den dataansvarliges navn, adresse og kontaktadresse indsættes] [Source: DM header].

Intet er bygget til rigtige brugere endnu: alle test og demoer bruger syntetiske data, og der findes intet snap af en rigtig person [Source: DM header; SPEC AC-X10; DPIA section 9].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q1)**
> Er DSG-IT eneste dataansvarlige, eller er den partner, der modtager og gemmer snaps, fælles dataansvarlig (art. 26)? Udkastet nævner kun DSG-IT som formodet dataansvarlig. [Source: DM Q-P1; DM Q-P10]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q18)**
> Grundlaget indeholder hverken adresse, kontaktadresse eller kontakt til en databeskyttelsesrådgiver (DPO). Det er pladsholdere, indtil David oplyser dem. [Source: DM header; DPIA section 7]

## 2. Hvad CoTraining gør

To personer, der kender hinanden, indgår en træningspagt; pagten bliver aktiv, først når begge har underskrevet [Source: DPIA section 2; SPEC AC-2.3].

Når en bruger trykker Start, begynder en live-session, hvor appen tager snaps på tilfældige tidspunkter; ved afslutningen går snapsene til partneren som et sæt med antal missede, og partneren godkender eller bestrider sessionen [Source: DPIA section 2].

Formålet er at lade partneren se, at træningen fandt sted (ansvarlighed), ikke at overvåge, profilere eller teste nogen [Source: DPIA section 2].

En privat chat mellem de to partnere rummer beskeder, chat-snaps som brugeren selv tager, reaktioner og nudges [Source: DPIA section 2; SPEC AC-4.14].

Hosting sker hos Microsoft Azure i Sweden Central [Source: DPIA section 2; SP row "Microsoft Azure"].

## 3. Automatisk kameraoptagelse

På 2 til 3 tilfældige tidspunkter under en live-session tager begge kameraer et snap [Source: DPIA section 2].

Når appen er åben, tages snappet automatisk, med en altid synlig kamera-live-indikator og et lukkersignal, så en optagelse aldrig er lydløs [Source: DPIA section 2; SPEC AC-4.8; SPEC AC-4.11].

Når appen er i baggrunden, sender appen en tydelig påmindelse; snappet tages først, når brugeren trykker på den, inden for et vindue på omkring 2 minutter, og et vindue, der udløber uden optagelse, markerer tidspunktet som misset [Source: DPIA section 2; SPEC AC-4.10].

Brugeren kan ikke vælge, udskyde, springe over, trække om eller se et tidspunkt på forhånd [Source: SPEC non-goal 12; DPIA section 2].

CoTraining er designet til aldrig at tage et snap, mens appen er lukket eller i baggrunden, aldrig lydløst og aldrig uden for en live-session [Source: SPEC non-goal 12; SPEC section 4 "Camera use (D4)"; TM T17].

Partneren kan ikke udløse kameraet: der er ingen fjernstart, ingen fjernudløsning og ingen optagelse startet af partneren [Source: TM T3].

For- og bagbillede optages i samme øjeblik på en enhed, der understøtter det, ellers lige efter hinanden inden for et kort konfigureret interval (`dual_capture_max_gap_ms`); hvert snap registrerer, hvilken af de to måder der blev brugt (`capture_mode`) [Source: SPEC AC-4.9].

Snaps er kun fotos: ingen video, ingen lyd, ingen ansigtsgenkendelse og ingen analyse af indholdet [Source: DPIA section 3; SPEC non-goal 13; SPEC non-goal 14].

Placeringsdata (EXIF) og enheds-id'er fjernes fra gemte billeder, og der er ingen upload fra fotogalleriet [Source: SPEC AC-4.2; SPEC AC-4.14; DPIA section 3].

Kamera-live-indikatoren i appen kan ikke skjules, og styresystemets egen kameraindikator undertrykkes aldrig [Source: SPEC AC-4.11; DPIA M3].

I variant B viser skærmen en live-kameravisning mellem tidspunkterne; billederne fra visningen gemmes eller sendes aldrig [Source: DM row "Live camera preview"; RET row "Live camera preview frames"; DPIA section 5A].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q11)**
> Om kameraet er tændt mellem tidspunkterne, er ikke besluttet (C-8). Ændrer et synligt aktivt kamera, hvis billeder ikke gemmes, vurderingen af nødvendighed og samtykke? [Source: DPIA C-8; DPIA R-14; TM T16; DM Q-P11]

## 4. Personer i baggrunden (tilstedeværende)

Begge kameraer kan fange personer, der ikke er brugere: folk i fitnesscentret, familie, børn. De er registrerede, som ikke har sagt ja til noget [Source: DM row "Snap images"; DPIA R-2; TM T1].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q3)**
> Grundlaget har ikke fundet noget retsgrundlag for at fotografere tilstedeværende ("Bystanders: no basis identified"). Findes der intet, kan den automatiske vej ikke lanceres i sin nuværende form, og de alternativer, grundlaget nævner, er kun påmindelsesvejen, snaps taget af brugeren selv eller intet bagkamera: en afgrænsningsbeslutning for David. Udkastet angiver derfor hverken et retsgrundlag eller et løfte til tilstedeværende. Grundlaget foreslår også en vej til fjernelse for en afbildet ikke-bruger (en kontaktadresse og en beskrevet procedure), som endnu ikke er besluttet. [Source: TM 5A C1; DPIA C-1; DPIA R-2; DPIA M8; DPIA section 8 item 3; AIR C1; DM Q-P3]

## 5. Sløring, tilbagetrækning og indberetning

Indberetning og blokering er designet til at findes på hvert snap, hver chatbesked og hver profil; indberetninger går til en administratorkø med et mål om behandling inden for 24 timer [Source: SPEC AC-9.1].

Blokering af partneren afslutter pagten og afslutter en live-session [Source: SPEC AC-9.1].

Et indberettet snap er designet til at blive skjult for partneren, mens indberetningen behandles [Source: DPIA M7; RET row "Reported snap"].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q9)**
> Intet af dette er besluttet eller tegnet, og udkastet lover intet af det: [bagbilledet vises sløret for partneren, indtil det åbnes] [en kort, tidsbegrænset tilbagetrækning af ens eget snap, før partneren ser det, talt som misset med årsagen `user_retracted`] [en "pause for privat sted" med ét tryk, der afslutter sessionen] [en påmindelse ved hver Start om ikke at bruge appen i omklædningsrum eller på toiletter eller at fotografere andre]. David beslutter (O-P1); rådgiver siger, hvad loven kræver. [Source: TM T1; DPIA M4, M5, M6; DPIA section 5A; DPIA C-4]

## 6. Samtykke ved Start og partnerens samtykke til at modtage

Før hver Start får virkning, er appen designet til at vise et kort ark på brugerens sprog om, at der tages snaps med begge kameraer på tilfældige tidspunkter, indtil sessionen slutter, kun mens appen er åben, eller når brugeren svarer på en påmindelse, at partneren ser dem, og at de gemmes i 90 dage [Source: SPEC AC-9.5].

Start-knappen er bekræftelsen, og serveren gemmer den som en del af hændelsen `session_started` med samtykketekstens version og sprog [Source: SPEC AC-9.5; TM T8].

Kameratilladelsen anmodes om med en formålstekst før første Start, og uden den kan ingen session starte [Source: SPEC AC-9.5; DPIA M2].

Skærmen, hvor pagten underskrives, siger med klare ord, at hver partner vil modtage automatiske kamerasnaps fra den andens sessioner [Source: SPEC AC-2.3].

En bruger kan til enhver tid afslutte en session og kan sætte en pagt på pause eller forlade den; at forlade kræver hverken samtykke eller begrundelse [Source: DPIA section 6 "Withdrawal of consent"; DPIA M13; TM T3].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q5)**
> Er arket ved hver Start, den gemte bekræftelse og underskriftsteksten nok efter loven, for brugeren og for den partner, der modtager snapsene? Er partnerens side et spørgsmål om partnerens egen oplysning eller samtykke? Rådgiver bekræfter ordlyden og registreringen (C4). [Source: TM 5A C4; TM T8; DPIA C-5; DM Q-P2; DM Q-P10; SPEC Q2]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q2)**
> Retsgrundlaget for brugerens egen optagelse er ikke besluttet: samtykke ved hver Start (6(1)(a)) eller nødvendighed for kontrakten (6(1)(b)). Er det nok som tilbagetrækning at afslutte sessionen eller forlade pagten, og hvad kan en bruger, der siger nej, gøre? [Source: DM Q-P2; DM row "Consent acknowledgement at Start"; DPIA R-13; DPIA section 6]

## 7. Alder

Oprettelsen kan ikke afsluttes uden en bekræftelse af, at brugeren er 16 år eller ældre, og bekræftelsen gemmes som en hændelse [Source: SPEC AC-1.5].

Pengeindsatser, som ville kræve 18+, er ikke en del af det produkt, der beskrives her [Source: SPEC section 4 "GDPR"; SPEC AC-11.3; DM section 3A].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q4)**
> Aldersreglen er ikke besluttet. Grundlaget nævner mulighederne: behold 16+, hæv grænsen til 18 for denne funktion, eller tillad kun par inden for samme aldersgruppe, med en stærkere alderskontrol end et afkrydsningsfelt og en skriftlig procedure for ulovligt indhold i administratorkøen. GDPR art. 8 og den danske aldersgrænse for digitalt samtykke er rådgivers. Udkastet angiver kun 16+-bekræftelsen som specificeret. [Source: TM 5A C2; TM T2; DPIA C-2; DPIA R-3; AIR C2; DM Q-P5; SPEC Q6]

## 8. Manuel check-in (uden foto)

En manuel check-in er en planlagt session, som brugeren starter og afslutter manuelt og indsender uden foto; partneren godkender eller bestrider den, og afgørelsen, ugeafslutningen og streaken virker på den som på enhver session [Source: D8; DEC "W3 decisions (slice dom-week-close-streak-verdict)" 8].

En manuel check-in bruger hverken kamera, medier, push eller realtidsforbindelse [Source: D8].

Data fra en manuel check-in er kun sessionsregistreringen (start, slut, planlagte minutter, status) med det foreslåede grundlag 6(1)(b) [Source: DM row "Session"; D8].

Da der ikke findes noget billede, opstår spørgsmålene om tilstedeværende, optagelse af mindreårige og kamerasamtykke i afsnit 3 til 7 ikke for en manuel check-in [Source: D8; DM row "Session"; DM row "Snap images"].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q17)**
> Grundlaget beslutter manuel check-in som en tilstand før porten, hvor testerne er David og hans egne syntetiske konti. Om den forbliver tilgængelig for rigtige brugere efter porten, er Davids beslutning; indtil da beskriver udkastet den som en del af produktet. [Source: D8]

## 9. Hvad vi behandler og hvorfor

Retsgrundlagene er forslag, som rådgiver skal bekræfte, ikke beslutninger [Source: DM section 1].

| Data | Formål | Foreslået retsgrundlag | Opbevaring (afsnit 12) | Kilde |
| --- | --- | --- | --- | --- |
| E-mail, visningsnavn, avatar | Konto; vise partneren hvem du er | 6(1)(b) kontrakt | Kontorækken | [Source: DM row "Email, display name, avatar"] |
| Login-identitet (Apple- eller Google-id), refresh tokens | Login | 6(1)(b) | Kontorækken | [Source: DM row "Auth identity"] |
| Tidszone, sprog | Frister, sprog | 6(1)(b) | Kontorækken | [Source: DM row "Timezone, locale"] |
| 16+-bekræftelse (hændelse) | Berettigelse | OPEN (Q4) | Anonymiseres ved sletning | [Source: DM row "Age confirmation 16+"] |
| Enhedsrække (push token, understøttelse af dobbeltoptagelse, OS- og appversion) | Push; valg af optagemåde | 6(1)(b) | Indtil fjernet eller kontoen slettet | [Source: DM row "Device row"] |
| Pagt, plan, ugemål, omlægninger | Kernetjenesten | 6(1)(b) | Kontoens levetid | [Source: DM row "Pact, terms, plan"] |
| Session (start, slut, planlagte minutter, status) | Bevis, streak | 6(1)(b) | Rækken for sessions- og planregistreringer | [Source: DM row "Session"; RET row "Session and plan records"] |
| Samtykkebekræftelse ved Start | Bevis for oplysning og accept | 6(1)(b); 6(1)(a) for kameraoptagelse OPEN (Q2) | Rækken for samtykkebekræftelse | [Source: DM row "Consent acknowledgement at Start"] |
| Snap-tidspunkter (trukne tider, årsag til misset) | Uforudsigeligt bevis | 6(1)(b) | Som pagtens historik | [Source: DM row "Snap moments"] |
| Snap-billeder, for og bag | Bevis for træning, som partneren ser | Bruger: 6(1)(a) ved hver Start plus 6(1)(b); tilstedeværende: intet grundlag fundet (Q3) | Snap-rækkerne | [Source: DM row "Snap images"] |
| Snap-metadata (miniature, optagemåde, apptilstand, optagetidspunkt) | Visning | 6(1)(b) | Som snaps | [Source: DM row "Snap metadata"] |
| Chatbeskeder, reaktioner, nudges | Kommunikation i pagten | 6(1)(b) | NOT SET (Q14) | [Source: DM row "Chat messages"; RET row "Chat messages"] |
| Chat-snaps | Chat | 6(1)(b) | Snap-rækkerne | [Source: DM row "Chat snaps"] |
| Indberetninger og blokeringer | Sikkerhed; butikkernes regler for brugerindhold | 6(1)(f) | Rækken for indberetninger | [Source: DM row "Reports and blocks"] |
| Pålidelighed, XP, streak, badges | Spil | 6(1)(b) | Genopbygges fra hændelser; væk ved sletning | [Source: DM row "Reliability, XP, streak, badges"] |
| Hændelseslog (`domain_events`) | Genafspilning, revision | 6(1)(b), (f) | Bevares; anonymiseres ved sletning | [Source: DM row "domain_events"; RET row "domain_events"] |
| Notifikationsudbakke og push-tekst | Push | 6(1)(b) | Udbakkerækken | [Source: DM row "Notification outbox"] |
| Produktanalyse (pseudonymiseret id, skærmhændelser) | Tragte | OPEN: samtykke sandsynligt (Q15) | Analyserækken | [Source: DM row "Product analytics"] |
| Nedbrudsrapporter | Stabilitet | OPEN; leverandør ikke valgt (Q15) | Nedbrudsrækken | [Source: DM row "Crash reports"] |
| Applikationslogs og IP-adresser | Drift, sikkerhed, hastighedsbegrænsning | 6(1)(f) | Logrækken | [Source: DM row "Application logs and IP addresses"] |
| Invitationskoder og forhåndsvisning | Invitation | 6(1)(b) | Invitationsrækken | [Source: DM row "Invite codes and preview"] |

CoTraining indsamler ingen helbredsdata, som det er designet [Source: DM section 2 "Article 9"; SPEC non-goal 3].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q10)**
> Snaps kan tilfældigt vise en krop i et omklædningsrum, en skade, et medicinsk hjælpemiddel eller religiøs sammenhæng, og chattekst kan indeholde helbredsoplysninger. Grundlagets holdning, at dette ikke er behandling efter art. 9, så længe der ikke køres ansigtsgenkendelse eller indholdsanalyse, skal bekræftes af rådgiver. [Source: DM Q-P4; DM section 2 "Article 9"]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q2)**
> Hvert grundlag i tabellen er et forslag. Grundlaget for brugerens egen optagelse er det åbne punkt i afsnit 6. [Source: DM section 1; DM Q-P2]

## 10. Hvem modtager data

Partneren i pagten ser den anden partners navn, avatar, pagt, sessioner, snaps og chat [Source: DM section 1 "Recipients" column].

Enhver med et invitationslink ser inviterendes navn, pålidelighed og pagtens vilkår [Source: DM row "Invite codes and preview"].

Databehandlere og andre modtagere, som de står i underdatabehandlerregistret; ingen databehandleraftale (art. 28) er underskrevet endnu, alle afventer [Source: SP header].

| Modtager | Rolle | Data | Region | Status | Kilde |
| --- | --- | --- | --- | --- | --- |
| Microsoft Azure (Container Apps, PostgreSQL, Blob og Queue, Log Analytics) | Hosting af alle applikationsdata, også snaps | Alt i datakortet | Sweden Central (EU) | DPA bekræftes i Davids tenant | [Source: SP row "Microsoft Azure"; DEC "David's decisions"] |
| Expo (push-tjeneste) | Push-videresendelse | Push token, push-tekst (partnerens navn, hændelsestype); ingen snaps | Amerikansk virksomhed; relæets placering bekræftes | Pending; overførselsgrundlag bekræftes | [Source: SP row "Expo"] |
| Apple (APNs, Log ind med Apple) | Push-levering; identitet | Push token og tekst; Apple-id og relæ-e-mail | Global | Apples udviklervilkår; også selvstændigt dataansvarlig for Apple-id'et | [Source: SP row "Apple"] |
| Google (FCM, Google-login) | Push-levering; identitet | Push token og tekst; Google-id og e-mail | Global | Googles vilkår; også selvstændigt dataansvarlig for Google-kontoen | [Source: SP row "Google"] |
| PostHog Cloud EU | Produktanalyse | Pseudonymiseret bruger-id, skærmhændelser; ingen medier | EU (Frankfurt) | Pending; kræver en samtykkeskærm | [Source: SP row "PostHog Cloud EU"; DPIA M21] |
| Realtidsforbindelse | Levering af tidspunkter og live-snaps til den åbne app | Hændelses-id'er og udløsninger, ingen medier | I API'et i Sweden Central; ingen særskilt databehandler | Dækket af Azure-rækken | [Source: SP row "Realtime transport"] |
| E-mailafsender til login-links | Transaktionsmail | E-mailadresse, link | NOT CHOSEN | Pending | [Source: SP row "Email sender"] |
| Leverandør af nedbrudsrapporter | Stabilitet | Stakspor, enhed, bruger-id | NOT CHOSEN | Pending | [Source: SP row "Crash reporting provider"] |

Push-beskeder indeholder kun tekst: partnerens navn og hændelsestypen, aldrig et snap [Source: SP row "Expo"; DPIA M19; TM T6].

Snaps, chat og hændelser forbliver i EU/EØS som designet; push tokens og push-tekst når udbydere med hovedsæde i USA (Expo, Apple, Google) [Source: DM section 3].

En betalingsudbyder findes kun for pengeindsatser, som ikke er en del af det produkt, der beskrives her [Source: SP row "Payment provider"; DM section 3A].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q13)**
> Ingen aftale efter art. 28 er underskrevet; David registrerer dem før en beta (C-7). [Source: SP header; DPIA C-7]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q15)**
> Overførselsgrundlaget (DPF eller SCC) for Expo, Apple og Google samt grundlag og samtykkeskærm for analyse er rådgivers; e-mail- og nedbrudsleverandør er ikke valgt (O-P2). [Source: SP rows "Expo", "Apple", "Google", "Email sender", "Crash reporting provider"; SP "Register actions" 2, 3; DM Q-P8]

## 11. Ingen AI-behandling af dit indhold

Der er ingen AI-udbyder i produktet: snaps sendes aldrig til en model, klassificeres aldrig og bruges aldrig til træning [Source: SP "AI processing"; AIU rule 1; AIU rule 4].

CoTraining har ingen ansigtsdetektion eller -genkendelse, ingen vurdering af et snaps indhold, ingen AI-genererede svar i chatten og ingen automatisk handling over for en bruger styret af et modeloutput [Source: AIU rules 1 to 3; AIR section 3].

Partneren, ikke en maskine, bedømmer en session [Source: SPEC non-goal 14; AIU rule 3].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q16)**
> Automatisk moderation af snaps bygges ikke, før David beslutter det; en modelbaseret løsning kræver først en opdateret DPIA, et valg af udbyder og Davids registrerede godkendelse og vil ændre dette afsnit. [Source: AIU rule 5; AIR C5; SP "AI processing"]

## 12. Hvor længe vi opbevarer data

Hver periode nedenfor er kopieret fra opbevaringsplanen med sit statusord; en periode markeret PROPOSED eller OPEN er ikke besluttet [Source: RET header].

| Data | Periode | Status | Kilde |
| --- | --- | --- | --- |
| Snap-billeder, session og chat | 90 dage fra optagelse, derefter udløbet og billedet slettet; metadata bevares | Decided | [Source: RET row "Snap images"] |
| Snap slettet af ejeren eller af et medlem, der forlader pagten | Straks | In spec | [Source: RET row "Snap deleted by its owner"; SPEC AC-9.3] |
| Snaps ved sletning af kontoen | Straks; metadata anonymiseres | In spec | [Source: RET row "Snaps on account deletion"] |
| Indberettet snap | Skjult under behandling; bevares til indberetningen lukkes plus 30 dage, derefter 90-dagesreglen | PROPOSED | [Source: RET row "Reported snap"] |
| Chatbeskeder, reaktioner, nudges | Ikke fastsat; forslag: pagtens levetid | OPEN | [Source: RET row "Chat messages"] |
| Sessions- og planregistreringer | Kontoens levetid; anonymiseres ved sletning | Decided | [Source: RET row "Session and plan records"] |
| Hændelseslog | Bevares; bruger-id'er erstattes ved sletning | Decided in spec | [Source: RET row "domain_events"] |
| Samtykkebekræftelse | Bevares som bevis, så længe hændelsesloggen bevares; anonymiseres ved sletning | PROPOSED | [Source: RET row "Consent acknowledgement"] |
| Konto (e-mail, navn, avatar, login-identiteter, enheder) | Indtil sletning; slettes inden for 30 dage efter en anmodning om sletning; refresh tokens ved udløb eller logud | Decided | [Source: RET row "Account"] |
| Inaktive konti | Advarsel efter 12 måneder uden login, sletning efter 13 | PROPOSED | [Source: RET row "Inactive accounts"] |
| Invitationer | Indtil udløb, derefter slettet efter 30 dage | PROPOSED | [Source: RET row "Invites"] |
| Notifikationsudbakke | 30 dage | PROPOSED | [Source: RET row "Notification outbox"] |
| Indberetninger og blokeringer | 12 måneder efter lukning | PROPOSED | [Source: RET row "Reports and blocks"] |
| Applikationslogs, IP-adresser | 30 dage | Decided (brief) | [Source: RET row "Application logs, IP addresses"] |
| Databasebackup | 7 dage | Decided (brief) | [Source: RET row "PostgreSQL backups"] |
| Produktanalyse | 12 måneder | PROPOSED | [Source: RET row "Product analytics"] |
| Nedbrudsrapporter | 90 dage foreslået; leverandør ikke valgt | OPEN | [Source: RET row "Crash reports"] |
| Billeder fra live-kameravisning | Skrives eller sendes aldrig | PROPOSED | [Source: RET row "Live camera preview frames"] |
| Snap-cache på enheden | Slettes efter visning eller upload, ved logud og ved sletning af kontoen; udelades af telefonens backup | PROPOSED | [Source: RET row "Device snap cache"] |

Intet snap udløber før 90 dage, visning sletter aldrig et snap, og der findes ingen forsvindende snaps [Source: SPEC non-goal 11; SPEC AC-9.3; DPIA M12].

Appen kan ikke forhindre, at en partner tager et skærmbillede eller fotograferer skærmen; vilkårene forbyder at dele en partners snaps [Source: TM section 6 item 1; RET "Erasure and backups"; DPIA M14].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q14)**
> Hver periode ovenfor, der er PROPOSED, OPEN eller ikke fastsat, besluttes af David og rådgiver før WP9, først opbevaring af chat (Q-P6). [Source: RET "Open items"; DM Q-P6]

## 13. Dine rettigheder

En bruger kan eksportere sine data fra appen (`POST /me/export`) og slette sin konto (`DELETE /me`); sletningen er gennemført inden for 30 dage [Source: SPEC AC-9.2].

Ved sletning fjernes brugerens billeder straks, og brugerens hændelser anonymiseres [Source: SPEC AC-9.2; RET "Erasure and backups"; DEC ADR 0005].

Kopien i databasebackup forsvinder efter 7 dage, og en backup tages aldrig i brug igen uden at de sletninger, der er sket siden, genanvendes [Source: RET "Erasure and backups"].

Kopier, som en partner har valgt at gemme uden for appen, fx skærmbilleder, kan ikke nås [Source: RET "Erasure and backups"].

En bruger kan rette sin profil [Source: DPIA section 6 "Rectification"].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q14)**
> Hvad der sker med partnerens kopi af den fælles historik og af snaps, som partneren har indberettet eller gemt, når det ene medlem sletter (Q-P7), er ikke besluttet. [Source: DM Q-P7; DPIA section 6 "Erasure"]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q7)**
> Hændelsesloggen kan kun tilføjes; sletning anonymiserer en brugers hændelser i stedet for at slette dem (ADR 0005, Proposed). Rådgiver bekræfter, at det er tilstrækkeligt. Begrænsning og indsigelse har endnu ingen procedure. [Source: TM 5A C5; TM T9; DEC ADR 0005; DPIA section 6 "Restriction, objection"]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q18)**
> Politikken forventes at angive, hvordan man kontakter den dataansvarlige, og at man kan klage til tilsynsmyndigheden (Datatilsynet). Det er almindelig viden om GDPR, ikke læst i grundlaget; ordlyden og kontaktoplysningerne er rådgivers og Davids. [Source: DM header; DPIA section 7]

## 14. Sikkerhed

Snaps er designet til at ligge i en privat lagercontainer, krypteret i hvile, og kun at kunne læses gennem signerede links, der udløber efter 5 minutter, uden noget offentligt link til et snap [Source: DPIA M15; SPEC AC-4.4; DM row "Snap images"].

En person, der ikke er medlem af en pagt, får "ikke fundet" på hver pagt-, sessions-, snap-, chat- og medierute [Source: SPEC AC-X7; DPIA M15].

Billeder uploades direkte til lageret via et kortlivet delegeret link, der findes ingen lagerkontonøgle i konfigurationen, og adgang sker med en administreret identitet [Source: SPEC AC-4.1; SP row "Microsoft Azure"; DPIA M15].

## 15. Ændringer og gennemgang

Dette er et første udkast til rådgiver. Det er ikke gældende, vises ikke for nogen bruger og er ikke offentliggjort [Source: SPEC AC-9.4; D6].

Gennemgået af rådgiver: ____ Dato: ____
