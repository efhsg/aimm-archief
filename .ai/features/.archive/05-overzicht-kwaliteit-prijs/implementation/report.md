<!-- promptmanager-loop-run-trace run=491 -->
## Runspoor looprun #491

Dit runspoor vat het opgeslagen bewijs van looprun #491 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 491
- Keten: `Implementation`
- Branch: `delivery/run-491-05-overzicht-kwaliteit-prijs` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `93c7f7dd5bae`, spec `af1d540b466a`

### Release

- Releasecommit: `4f405a152130`
- Mergecommit: `8d27d64f8192`
- Gedeployde commit: `8d27d64f8192`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #8755 (basis `d625679c05fc`): `docker compose run --build --rm test`, `sh scripts/verify-1b.sh`, `sh scripts/verify-test-databases.sh`, `sh scripts/verify-deploy.sh`, `sh scripts/verify-release.sh`, `sh scripts/verify-backup.sh`, `sh scripts/verify-compose-setup.sh`, `sh scripts/verify-acceptance-start.sh`, `sh scripts/verify-f2.6.sh`, `sh scripts/verify-invoerbehoud.sh`, `sh scripts/verify-cleanup.sh`
- Opdracht `sh scripts/check.sh d625679c05fcd4b931b4624f2b111d8c3553232a`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `93c7f7dd5bae`, spec `af1d540b466a`
- Eerdere controlerondes: 6

### Hoofdbranch

- Hoofdbranch `a66baf6df8b1` samengevoegd vóór de review: merge `8b8116d9b70f`
- Controles op het samengevoegde resultaat (item #8722): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 4, gecontroleerde versie inhoud `d6dff0c2afe2`, spec `af1d540b466a`, bevindingen: 12
  - hoog: Na het vastleggen van een beslissing of het maken van een nieuwe analyse wordt alleen Analyse vernieuwd, waardoor de belegger bij terugkeer naar Overzicht volgens resultaat 1 de oude keuze of een eerdere analyse blijft zien.
  - hoog: Sinds de vorige analyse vergelijkt ongecorrigeerde koersen en koopgrenzen in de valuta van de nieuwste run, waardoor een splitsing van één naar twee aandelen een onveranderde koers van € 100 naar € 50 ten onrechte als halvering toont en resultaat 3 geen vergelijking op dezelfde basis levert.
  - hoog: Bij een snapshot met bewezen aansluitende kwartaalcijfers gebruikt de actuele waardering uitsluitend het laatste afgesloten boekjaar, waardoor EV/EBIT en EV/EBITDA ondanks beschikbare recentere resultaten achterlopen op de voorgeschreven TTM-grondslag uit Rekenbasis.
  - hoog: Wanneer minderheidsbelangen ontbreken vult EV/EBIT daarvoor nul in terwijl de gedeelde EV/EBITDA-berekening dezelfde ondernemingswaarde terecht onbeschikbaar verklaart, waardoor de belegger een onbewezen multiple krijgt in strijd met de vereiste kwaliteit en Rekenbasis.
  - hoog: Bij dividend in 2024 en ontbrekende dividendgegevens voor 2025 gebruikt de waardering in 2026 het bedrag uit 2024 als dividend van het laatste volledige kalenderjaar, waardoor het actuele dividendrendement een verkeerde periode krijgt.
  - hoog: Na een koersimport met een zichtbare splitsingssprong en een ontbrekende splitsingslevering geldt de lege lijst als bewezen factor één, waardoor € 100 naar € 50 bij een koopgrens van € 90 een vals passagesignaal en een ononderbroken koerslijn oplevert ondanks de voorgeschreven onderbreking bij onbe…
  - hoog: De acceptatieproef geeft het tweede dossier alleen synthetische koersen, kiest de echte Claude-provider en accepteert een mislukte opdracht met een melding, waardoor de verplichte overgang van bezig naar opgeslagen analyse met testprovider onbewezen kan blijven terwijl de proef slaagt.
  - hoog: Bij een geslaagde eerste analyse bewaart de proef deze in hetzelfde tweede dossier dat Erwin volgens de acceptatietest vóór de eerste analyse moet kunnen openen, waardoor die eigenaarstoestand na afloop verdwenen is.
  - middel: De uitklapbare waarderingsregels en jaargegevens tonen grotendeels algemene bronlabels en afgeronde bedragen zonder de concrete tellers, noemers en brondatums, waardoor de belegger de getoonde multiples en kwaliteitscijfers onvoldoende kan herleiden zoals de vereiste kwaliteit voorschrijft.
  - middel: Koopgrenzen en gevoeligheden toont alleen koopgrenzen en laat de beschikbare rendementsvarianten uit run.gevoeligheden weg, waardoor de belegger de voorgeschreven gevoeligheden niet van laag naar hoog kan vergelijken.
  - middel: De jaarstaven hebben uitsluitend een titel en toegankelijkheidslabel zonder selectiebediening of gegevenstabel voor de kwaliteitsreeksen, waardoor een telefoongebruiker de afzonderlijke historische waarden van bijvoorbeeld kasconversie niet kan opvragen.
  - middel: Bij een analyse die na de laatste geïmporteerde handelsdag is opgesteld begint het grenssegment na zijn einddatum en meldt de uitlezing op de zichtbare analysekoers dat er geen analyse is, waardoor selectie van het analysepunt de voorgeschreven P0 en grenzen niet toont.
  - Tegelijk met de controles (item #8722): controles green in 351 s, review in 114 s

### Acceptatieproeven

- Versie `81aa651f1303`: AFKEUREN
- Versie `7d08153fe3cd`: AFKEUREN
- Versie `d625679c05fc`: AFKEUREN
- Versie `4f405a152130`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-12 11:00:48: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
