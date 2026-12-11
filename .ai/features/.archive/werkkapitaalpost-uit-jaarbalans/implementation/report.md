<!-- promptmanager-loop-run-trace run=452 -->
## Runspoor looprun #452

Dit runspoor vat het opgeslagen bewijs van looprun #452 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 452
- Keten: `Implementation`
- Branch: `delivery/run-452-werkkapitaalpost-uit-jaarbalans` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `90a8fe0d8227`, spec `22257f2c9140`

### Release

- Releasecommit: `6134fe30782d`
- Mergecommit: `fe136e46038c`
- Gedeployde commit: `fe136e46038c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh 61be179715e9f1e39c800a7797198b492d408ba7`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `65f1c42b9565`, spec `96dc18a4471b`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `65f1c42b9565`, spec `96dc18a4471b`
- Eerdere controlerondes: 4

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `6e815d4c5db2`, spec `26a05058c45b`, bevindingen: 2
  - hoog: Met de ASML-jaarbalans van 2025 (€16.006,3 mln aan kortlopende contractverplichtingen en €3.521,8 mln aan leveranciersschulden) vervangt de analyse het werkkapitaal van de kwartaalopening door de jaarverhouding maal de openingsomzet, waardoor de gebruikte jaarpost en haar datum ontbreken in Opening…
  - hoog: De liveproef vult de vier verplichte marktbegrippen niet vóór het snapshot in, waardoor Eerste analyse op het verse ASML-dossier eindigt met ‘Marktgegevens ontbreken’ en de eigenaar geen analyselink krijgt voor de acceptatietest.
  - Tegelijk met de controles (item #8222): controles green in 91 s, review in 182 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `65f1c42b9565`, spec `96dc18a4471b`, bevindingen: 2
  - hoog: Als voorraden of handelsvorderingen alleen op jaarbasis beschikbaar zijn, leveranciersschulden wel per kwartaal beschikbaar zijn en de kortlopende contractverplichtingen hoger zijn dan de leveranciersschulden op het boekjaareinde, gebruikt de analyse nog steeds de jaarverhouding maal de TTM-omzet, …
  - middel: De liveproef legt voor ASML de ongeleverde sectorbèta van supermarkten uit de Ahold-fixture vast, waardoor de analyse uit de acceptatielink haar eigenvermogenskosten met een sectorwaarde voor een andere bedrijfstak berekent.
  - Tegelijk met de controles (item #8231): controles green in 95 s, review in 193 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `a66326db7ce4`, spec `d763ec6ce7d0`, bevindingen: 2
  - hoog: Bij ontbrekende kwartaalvoorraden, beschikbare kwartaalleveranciersschulden en jaarcontractverplichtingen boven de jaarleveranciersschulden valt de analyse terug op de jaarverhouding maal de TTM-omzet, waardoor de gereproduceerde kwartaalopening € 1.551 mln te weinig werkkapitaal toont en de datum …
  - middel: De liveproef legt voor ASML nog steeds de ongeleverde sectorbèta van 0,70 uit de supermarktfixture van Ahold vast, waardoor de analyse uit de acceptatielink de eigenvermogenskosten en waardering met een bèta voor de verkeerde bedrijfstak berekent.
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `90a8fe0d8227`, spec `22257f2c9140`, bevindingen: 4
  - hoog: De ASML-proef importeert de jaarbron met € 16.006,3 mln aan kortlopende contractverplichtingen niet, waardoor de gelogde analyse € 19.214,9 mln aan openingswerkkapitaal toont waar resultaat 1 met de jaarcorrectie € 6.730,4 mln vraagt.
  - hoog: Bij een analyse met operationele leases, leveranciersschulden uit de jaarbalans en hogere contractverplichtingen slaat de berekening de contractaftrek uit resultaat 1 over, waardoor het gereproduceerde openingswerkkapitaal € 991 mln te hoog is.
  - hoog: Wanneer Erwin een nieuwe analyse maakt vanuit een jaaropening met operationele leases en een schuldverwijzing, laat de terugval voor leveranciersschulden de opening verspringen naar 30 september 2026 terwijl de bruto schuld in de gereproduceerde analyse op 28 december 2025 blijft, in strijd met de …
  - middel: Het ASML-acceptatielog bevestigt dat de proef de ongeleverde sectorbèta van 0,70 uit Aholds supermarktfixture vastlegt, waarna de analyse haar eigenvermogenskosten en waardering met een bèta voor de verkeerde bedrijfstak berekent.

### Acceptatieproeven

- Versie `6134fe30782d`: AFKEUREN

### Eigenaarsbesluiten

- 2026-12-11 03:56:07: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
