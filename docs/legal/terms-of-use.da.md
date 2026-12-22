# CoTraining brugsvilkår (udkast)

**Status: UDKAST (DRAFT). Ikke gennemgået af rådgiver. Ikke offentliggjort. Ikke juridisk rådgivning.** Første udkast til juridisk gennemgang (SPEC AC-9.4; TM 5A C3). Intet her siger, at CoTraining overholder GDPR [Source: DM header; DPIA header]. Den beskrevne behandling er tilsigtet behandling: efter D6 er kameraflowet låst, indtil betingelserne C1 til C4 er lukket [Source: D6; D8].

Maskinudkast til oversættelse; skal kontrolleres af rådgiver eller oversætter. Den engelske fil `terms-of-use.en.md` er grundlaget.

Kildehenvisninger, bokse og statusord er forklaret i `README.md`. Åbne spørgsmål har samme numre som i `QUESTIONS-FOR-COUNSEL.md`. Vilkårene indeholder kun det, leveranceregistret siger; hvor registret ikke har en holdning, indeholder afsnittet en boks og ingen klausul.

## 1. Status og parterne

CoTraining leveres af DSG-IT (David), den formodede dataansvarlige; det skal bekræftes [Source: DM header; DPIA section 2].

Leverandørens oplysninger: [navn, adresse og kontaktadresse indsættes] [Source: DM header].

Hvordan personoplysninger behandles, er beskrevet i privatlivspolitikken (`privacy-policy.da.md`) [Source: SPEC AC-9.4].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q1)**
> Om DSG-IT er eneste dataansvarlige, eller partneren er fælles dataansvarlig, når snaps gemmes eller deles, påvirker, hvordan parterne nævnes her. [Source: DM Q-P1; DM Q-P10]

## 2. Hvem kan bruge CoTraining

En bruger skal bekræfte at være 16 år eller ældre for at afslutte oprettelsen, og bekræftelsen gemmes [Source: SPEC AC-1.5].

Pengeindsatser, der kræver, at begge brugere er 18 år eller ældre, tilbydes ikke i det produkt, vilkårene dækker [Source: SPEC AC-11.3; DM section 3A].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q4)**
> Aldersreglen for automatisk optagelse er ikke besluttet: behold 16+, hæv til 18 for denne funktion, eller kun par i samme aldersgruppe, med en stærkere kontrol end et afkrydsningsfelt. Afsnittet angiver kun 16+-bekræftelsen som specificeret. [Source: TM 5A C2; TM T2; DPIA C-2; AIR C2; DM Q-P5; SPEC Q6]

## 3. Pagten og sessionerne

To brugere underskriver en træningspagt sammen; pagten bliver aktiv, først når begge har underskrevet [Source: SPEC AC-2.3; DPIA section 2].

En pause i pagten kræver partnerens samtykke og har intet felt til begrundelse; at forlade en pagt kræver hverken samtykke eller begrundelse [Source: SPEC AC-2.4; TM T3].

En bruger starter en session med Start; ved afslutningen godkender eller bestrider partneren den [Source: DPIA section 2].

Har partneren ikke besluttet sig inden for en konfigureret tid (`verify_timeout_hours`) efter sessionens afslutning, godkendes en indsendt session automatisk og markeres som sådan [Source: SPEC AC-5.3].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q8)**
> Automatisk godkendelse påvirker kun en spilscore, så registret behandler den ikke som en automatisk afgørelse med retsvirkning eller tilsvarende betydelig virkning: rådgiver bekræfter. Om en session med missede snaps godkendes automatisk, er åbent for David (SPEC Q9). [Source: DPIA section 1; DPIA section 6; SPEC AC-5.3; SPEC Q9; TM T20]

## 4. Automatiske snaps

Ved at underskrive en pagt accepterer en bruger, at partneren modtager automatiske kamerasnaps fra brugerens sessioner, og underskriftsskærmen siger det med klare ord [Source: SPEC AC-2.3].

Ved at trykke Start bekræfter en bruger det ark, der vises før hver Start: der tages snaps med begge kameraer på tilfældige tidspunkter, indtil sessionen slutter, kun mens appen er åben, eller når brugeren svarer på en påmindelse; partneren ser dem, og de gemmes i 90 dage [Source: SPEC AC-9.5].

En bruger kan ikke vælge, udskyde, springe over, trække om eller se et tidspunkt på forhånd [Source: SPEC non-goal 12].

En bruger kan til enhver tid afslutte en session [Source: DPIA section 6 "Withdrawal of consent"].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q5)**
> Om denne bekræftelse og underskriftsteksten er nok efter loven, for brugeren og den modtagende partner, er rådgivers (C4). [Source: TM 5A C4; TM T8; DPIA C-5; DM Q-P2; DM Q-P10; SPEC Q2]

## 5. Andre personer

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q3)**
> De automatiske kameraer kan fange personer, der ikke er brugere. Registret har ikke fundet noget retsgrundlag for det, og findes der intet, kan den automatiske vej ikke lanceres i sin nuværende form. Registret foreslår en oplysning om tilstedeværende i vilkårene, men ordlyden afhænger af svaret. Her er ingen klausul skrevet. [Source: TM 5A C1; DPIA C-1; DPIA R-2; DPIA M8; AIR C1; DM Q-P3]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q9)**
> Foreslået udkast til klausul, ikke besluttet: [Brug ikke CoTraining i omklædningsrum, på toiletter eller andre steder, hvor folk med rette forventer privatliv, og fotografér ikke andre personer.] Registret markerer denne påmindelse "New, add to AC-9.5", et forslag; om den bliver et vilkår og en påmindelse ved Start, er Davids (O-P1) og rådgivers. [Source: DPIA M4; DPIA C-4; TM T1]

## 6. Deling og skærmbilleder

CoTraining har ingen funktion til at dele et snap uden for pagten [Source: SPEC non-goal 15; DPIA M14].

En bruger må ikke dele eller tage skærmbilleder af en partners snaps [Source: DPIA M14; RET "Erasure and backups"].

Appen kan ikke forhindre, at en partner tager et skærmbillede eller fotograferer skærmen, og intet snap forsvinder [Source: TM section 6 item 1; SPEC non-goal 11].

## 7. Indberetning, blokering og moderation

Hvert snap, hver chatbesked og hver profil kan indberettes og blokeres [Source: SPEC AC-9.1].

Indberetninger går til en administratorkø med et mål om behandling inden for 24 timer [Source: SPEC AC-9.1].

Blokering af partneren afslutter pagten uden besked og afslutter en live-session [Source: SPEC AC-9.1].

Et indberettet snap skjules for partneren, mens indberetningen behandles [Source: DPIA M7].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q9)**
> Ikke besluttet og ikke lovet: [bagbilledet sløret for partneren som standard] [en kort tilbagetrækning af ens eget snap, talt som misset] [en "pause for privat sted", der afslutter sessionen]. [Source: TM T1; DPIA M5, M6; DPIA section 5A]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q16)**
> Indberetninger behandles af et menneske i administratorkøen. Automatisk moderation med en model bygges ikke, før David beslutter det. [Source: SPEC AC-9.1; TM T13; AIU rule 5; AIR C5; SP "AI processing"]

## 8. Manuel check-in

En bruger kan starte og afslutte en planlagt session manuelt og indsende den uden foto; partneren godkender eller bestrider den, og den tæller med i ugen og streaken som enhver session [Source: D8; DEC "W3 decisions (slice dom-week-close-streak-verdict)" 8].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q17)**
> Registret beslutter manuel check-in som en tilstand før porten for David og hans syntetiske testkonti. Om rigtige brugere beholder den efter porten, er Davids beslutning. [Source: D8]

## 9. Sletning af indhold og konto

En bruger kan slette sine egne snaps straks, også når brugeren forlader en pagt [Source: SPEC AC-9.3; RET row "Snap deleted by its owner"].

En bruger kan slette sin konto fra appen; sletningen er gennemført inden for 30 dage, brugerens billeder fjernes straks, og brugerens hændelser anonymiseres [Source: SPEC AC-9.2; DEC ADR 0005].

Snaps udløber 90 dage efter optagelse [Source: SPEC AC-9.3; RET row "Snap images"].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q7)**
> Sletning anonymiserer hændelser i en log, der kun kan tilføjes, i stedet for at slette dem; rådgiver bekræfter fremgangsmåden. [Source: TM 5A C5; TM T9; DEC ADR 0005]

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q14)**
> Hvad der sker med partnerens kopi af den fælles historik, når det ene medlem sletter, og hvor længe chat gemmes, er ikke besluttet. [Source: DM Q-P7; DM Q-P6; RET row "Chat messages"]

## 10. Forbudt brug

En bruger må ikke dele eller tage skærmbilleder af en partners snaps (afsnit 6) [Source: DPIA M14].

Registret angiver ingen andre adfærdsregler; udkastet opfinder ingen [Source: DPIA section 5].

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q9)**
> Den foreslåede regel om omklædningsrum, toiletter og fotografering af andre (afsnit 5) hører hjemme her, hvis David og rådgiver vedtager den. [Source: DPIA M4; TM T1]

## 11. Ansvar, lovvalg og tvister

> **ÅBENT SPØRGSMÅL TIL RÅDGIVER (Q6)**
> Leveranceregistret indeholder ingen holdning til ansvar, garantier, lovvalg, værneting eller tvistløsning. Ingen klausul er skrevet; rådgiver udarbejder afsnittet. [Source: TM 5A C3; DPIA C-3; SPEC O4]

## 12. Ændringer og gennemgang

Dette er et første udkast til rådgiver. Det er ikke gældende, vises ikke for nogen bruger og er ikke offentliggjort [Source: SPEC AC-9.4; D6].

Gennemgået af rådgiver: ____ Dato: ____
