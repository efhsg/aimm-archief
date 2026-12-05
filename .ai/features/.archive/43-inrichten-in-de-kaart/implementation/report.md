<!-- promptmanager-loop-run-trace run=328 -->
## Runspoor looprun #328

Dit runspoor vat het opgeslagen bewijs van looprun #328 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 328
- Keten: `Implementation loop`
- Branch: `delivery/run-328-43-inrichten-in-de-kaart` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `0b7b9a764548`, spec `41ee76513ac0`

### Release

- Releasecommit: `bec5d0087dbc`
- Mergecommit: `ff4c54f24726`
- Gedeployde commit: `ff4c54f24726`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #6101 (basis `295d8a0cc261`): `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 295d8a0cc261010b1b107c9b379de151a52b8c6d`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `0b7b9a764548`, spec `41ee76513ac0`
- Eerdere controlerondes: 7

### Hoofdbranch

- Hoofdbranch `ae98ff0015f5` samengevoegd vóór de review: merge `fb9293f238a8`
- Controles op het samengevoegde resultaat (item #6082): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `2f098f9090ea`, spec `12d8eb10386f`, bevindingen: 7
  - hoog: Geeft het register alleen een kandidaat met 'has\_reports: false', dan kan de belegger die alsnog bevestigen en de automatische import starten, terwijl de beschermde invariant eist dat een aandeel zonder kandidaat met ESEF op stap 1 blijft.
  - hoog: Na vier geslaagde datasetpogingen en een ESEF-import die HTTP 503 geeft, wist een daaropvolgende HTTP 503 bij het herlezen van de importstand de uitkomst uit Inrichten, waardoor de badge 'onvolledig', de API-fout en de ESEF-herknop uit resultaat 5 ontbreken.
  - hoog: Geeft de eerste ESEF-import na vier geslaagde datasetpogingen HTTP 503 omdat het rapportageregister onbereikbaar is, dan zet herladen het afgeronde dossier terug op stap 2 zonder fout of ESEF-herknop, hoewel de mislukte poging volgens resultaat 5 meetelt.
  - hoog: Bij een dossier met geldige EODHD- en ESEF-identifiers, ontbrekende importpogingen en een API zonder EODHD-sleutel vervangt de sleutelmelding de verplichte importknop uit resultaat 5, waardoor de belegger de beschikbare ESEF-import alleen via Bedrijfsdata kan starten.
  - hoog: Bij een geldige bedrijfsnaam van 107 tekens geeft elke klik op Zoeken bij het register dezelfde lengtemelding zonder zoekrequest of aanpasbaar zoekveld, waardoor de belegger stap 1 alleen via Gegevens kan voortzetten en het doel van inrichten op Overzicht mist.
  - middel: Na een import waarin alle vijf onderdelen mislukken en Bevestiging geen waarden teruggeeft, maakt de kaart Snapshot maken de huidige stap, terwijl resultaat 5 Waarden bevestigen aanwijst.
  - middel: Als Bevestiging sneller herlaadt dan Bedrijfsdata na een geslaagde importpoging, kan Te doen tijdelijk nog een inmiddels opgehaalde dataset als ontbrekend tonen, terwijl die kaart voorheen op de actuele importstand wachtte en volgens de spec gelijk moet blijven.
  - Tegelijk met de controles (item #6070): controles green in 70 s, review in 230 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `a954cd908249`, spec `dbd5f7b0cfb7`, bevindingen: 3
  - hoog: Geeft het register uitsluitend een kandidaat met 'has\_reports: false', dan kan de belegger die via Gegevens bevestigen en toont Overzicht stap 2, terwijl de beschermde invariant eist dat dit dossier op stap 1 blijft.
  - middel: Na vier geslaagde datasetpogingen en een eerste ESEF-import met HTTP 503 gaat een dossier in een browser met geblokkeerde lokale opslag bij herladen terug naar stap 2 zonder ESEF-fout of herknop, hoewel de mislukte poging volgens resultaat 5 meetelt.
  - middel: Als de eerste import Koersen wegens een ontbrekende EODHD-sleutel blokkeert en de sleutel daarna wordt ingesteld terwijl Overzicht openblijft, verstuurt Koersen opnieuw proberen door de eerder gelezen beschikbaarheid geen importrequest, hoewel resultaat 5 vereist dat de knop dat onderdeel opnieuw i…
  - Tegelijk met de controles (item #6082): controles green in 70 s, review in 160 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `01b52da8deaf`, spec `41ee76513ac0`, bevindingen: 2
  - hoog: Geeft het register één kandidaat met 'has\_reports: false' en een geldige doelnotering terug, dan kan de belegger die in zowel Inrichten als Gegevens niet bevestigen, terwijl de beschermde invariant en eigenaarsbesluit #8 die bestaande mogelijkheid expliciet behouden.
  - hoog: Na vier geslaagde datasetimports en een ESEF-import met HTTP 503 zonder opgeslagen API-poging leest Inrichten de fout na herladen terug uit 'localStorage' en toont het stap 2 als 'onvolledig' met alleen een ESEF-herknop, terwijl resultaat 5 en eigenaarsbesluit #8 vereisen dat de ontbrekende poging …

### Acceptatieproeven

- Versie `295d8a0cc261`: AFKEUREN
- Versie `bec5d0087dbc`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-05 19:01:02: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
