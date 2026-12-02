# Marktgegevens halen bij importeren

**Doel** — **Alle bedrijfsdata importeren** haalt ontbrekende marktbegrippen. Eerste analyse leest alleen het snapshot.
Het zoekwerk verhuist uit [Eerste analyse (05)](../05-marktgegevens-aanvullen/spec.md).

**Vereiste kwaliteit** — Volg de [principes](../../../../CLAUDE.md#principes), de importtabel in Bedrijfsdata en
[ui.md](../../../../.claude/rules/ui.md#schermen-en-huisstijl), ook voor begripsnamen. Verplaats de zoek-, ophaal- en
bewijslogica uit `application/marktgegevens.py` zonder nieuwe bron, bewijscontrole of tweede route. Deze spec en
`ui.md` zijn leidend voor het [canvas](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c).

## Resultaat

1. **Rij Marktgegevens.** Zesde importrij met **Importeren** / **Opnieuw proberen**. Haal alleen marktbegrippen
   zonder geldige waarneming op vandaag. Volg 05 voor zoeken, bewijzen en vastleggen. Staat het brongetal in meerdere
   passages, kies dan de eerste passage die ook de opgegeven broncontext bevat. Als die ontbreekt, kies de eerste
   passage met het brongetal. Zonder unieke vandaag geldige EODHD-notering zoals bij `make_snapshot` is de rij
   geblokkeerd (“Geen geldige EODHD-identifier”, API `422`). De rij werkt ook zonder EODHD-sleutel of fundamentals.
2. **Achtergrondtaak (`202`).** Zoals Rapporten zoeken. Een tweede start geeft de lopende taak terug. De rij toont
   ook na herladen de serverstatus “bezig”, “actueel” (niets te halen), “geslaagd”, “deels mislukt” of “mislukt”
   met korte begripsnamen en reden. Na API-herstart wordt een onderbroken taak “mislukt” met herstartreden.
   **Alle bedrijfsdata importeren** start Marktgegevens als laatste, wacht op de eindstatus en telt haar dan mee
   (“Afgehandeld: n van 6”). In rust toont de rij bereik “x van 5 begrippen”, x feiten, laatste taaktijdstip en
   badge “ontbreekt” bij x < 5. De statusregel van Bedrijfsdata telt Marktgegevens mee. Inrichten en Te doen blijven gelijk.
3. **Eerste analyse leest alleen het startsnapshot** via de publieke API van Evidence. Ontbreken marktbegrippen,
   dan wordt de opdracht vóór elke AI-beurt ‘mislukt’ met “Marktgegevens ontbreken: {korte begripsnamen}.
   Importeer ze in Bedrijfsdata en maak een nieuw snapshot.”
4. **Snapshotdetail.** Toon marktbegrippen uitsluitend in **Marktgegevens** met “Geldt voor” (valuta van de waarde
   of “onderneming”), publicatiedag, percentage of verhouding, bronlink naar de passage en reden. Een gemeld
   ontbrekend begrip toont de badge “ontbrekend”, reden en link naar Bedrijfsdata.
5. **Kaart Eerste analyse.** De lege kaart toont **Eerste analyse opstellen** zodra een snapshot bestaat, anders
   “Maak eerst een snapshot in Snapshots.” Bezig toont zonder knop “Eerste analyse wordt opgesteld”, grijze laadregels
   en de statusregel “Wordt opgesteld · poging gestart {tijdstip}. Je kunt deze pagina verlaten; de analyse verschijnt hier vanzelf.”
   Mislukt toont “Eerste analyse mislukt” en de foutreden. Begint die met “Marktgegevens ontbreken: ”, dan is
   de link **Naar Bedrijfsdata** primair en **Opnieuw opstellen** secundair. Anders is **Opnieuw opstellen** primair.
6. **Ketenproef.** Koppel `21-marktgegevens-bij-importeren` aan `marktaanvulling`. Importeer Marktgegevens, maak
   een snapshot op vandaag en start Eerste analyse. Behoud de toetsen uit 05 op vijf waarden met bronbewijs,
   publicatiedag ≤ peildatum en belastingtarief 0,258. Hergebruik voor deze stap alleen een basis met een
   bruikbare slotkoers voor vandaag. Gebruik anders de bestaande koude opbouw.

## Buiten deze opdracht

Actualiseren van bestaande marktwaarden, een stappenlijst in Analyse, een markttelling in de snapshotlijst en
[een URL zonder document](../../12-marktwaarde-met-url/spec.md).

## Meetbare acceptatie

- **Eenheidstests.** Met drie lokale valutawaarden vraagt import alleen belastingtarief en sectorbèta. Het bestaande
  testprovidergeval levert een run op het startsnapshot-ID zonder extra snapshot, marktzoekbeurt of bronophaling.
  Bij ontbrekende marktbegrippen wordt de opdracht ‘mislukt’ met begripsnamen, zonder AI-beurt.
- **Taakproef.** Tweede start geeft hetzelfde taak-ID. Na API-herstart meldt die onderbroken taak “mislukt” met herstartreden.
- `scripts/invoerbehoud.mjs` verplaatst de fasecontrole naar de importrij. Via de verzamelknop start Marktgegevens
  als laatste en telt pas mee bij eindstatus. Na herladen staat de lopende taak nog op “bezig”. Het snapshotblok
  toont de reden en de bronlink opent de passage met bron-URL. Bij gemeld ontbreken staan er badge, reden en link naar Bedrijfsdata.
- `sh scripts/check.sh` slaagt. Frontendtypen uit OpenAPI.

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker, volgen de importrij, het snapshotblok en de drie kaarttoestanden het ontwerp.

## Beschermde invarianten

- Geen webrequest of zoekbeurt bij Eerste analyse, Nieuwe analyse of lezen.
- Starten en status lezen volgen de [bestaande Bedrijfsdata-toegang](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b).
  Een geweigerde start doet geen zoekbeurt of bronophaling.
- Bestaande marktwaarnemingen, snapshots en runs blijven gelijk; de vijf andere importonderdelen werken zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `marktaanvulling` met zijn afhankelijkheden.
Erwin ziet in de acceptatieomgeving van Ahold de rij Marktgegevens, het blok Marktgegevens van het nieuwe snapshot
en de eerste analyse.
