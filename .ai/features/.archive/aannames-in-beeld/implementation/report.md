<!-- promptmanager-loop-run-trace run=456 -->
## Runspoor looprun #456

Dit runspoor vat het opgeslagen bewijs van looprun #456 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 456
- Keten: `Implementation`
- Branch: `delivery/run-456-aannames-in-beeld` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `2f86f2bc1dd3`, spec `94ecd8f8a237`

### Release

- Releasecommit: `f6dbb59f2e17`
- Mergecommit: `dcd1c78c6e3c`
- Gedeployde commit: `287c62eb9b5d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_market_integration.py`
- Testdienst hergebruikt van item #8287 (basis `ba59ef2fe7c1`): `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh ba59ef2fe7c18dd7ec46fb0602a05bf19fa41400`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2f86f2bc1dd3`, spec `94ecd8f8a237`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_document_delete_integration.py tests/test_document_volledig_verwijderen_integration.py tests/test_eerste_analyse_integration.py tests/test_market_integrat…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2f86f2bc1dd3`, spec `94ecd8f8a237`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `d4717abf922d`, spec `94ecd8f8a237`, bevindingen: 10
  - hoog: Op 375 en 1280 px toont de ASML-verkoopstrook bij de gezamenlijke multiple alleen 2,0% groei in jaar 5, waardoor de drie andere scenariowaarden van 3,0%, 5,0% en 7,0% uit de API wegvallen.
  - hoog: De omzet- en investeringsstroken leveren altijd een lege historie, zodat Erwin in de ASML-proef de voorspelde omzet en investeringsratio’s niet kan vergelijken met de beschikbare omzet- en capexcijfers uit de boekjaren 2021–2025.
  - hoog: Een analyse met een gekozen horizon van één jaar en vijf opgeslagen modeljaren toont omzet en groei alleen voor jaar 1, waardoor de gevraagde omzet in jaar 5, verkoopgroei in jaar 5 en groeilijnen voor jaar 1–5 ontbreken.
  - hoog: Bij het heropenen van een opgeslagen analyse met rekenversie 3 krijgt Erwin alleen ‘niet in deze versie’ en verdwijnt ook de oude rendementsbalk, waardoor hij de rendementsverdeling niet meer op een schaal ziet.
  - hoog: Bij gelijk rendement liggen de uitkomststippen volledig op elkaar en toont Chromium op 375 en 1280 px alleen Basis wanneer Negatief, Bescheiden tegenvaller en Basis elk 10% rendement hebben.
  - hoog: De ASML-proef toont ‘kansen zonder bron’ bij vier gewichten waarvan de opgeslagen redenen de snapshot- of boekjaarhistorie citeren, doordat de waarschuwing de bronvermeldingen in die redenen negeert.
  - hoog: Bij een analyse met opgeslagen tegenbewijs voor een dragende aanname toont een klik op de bijbehorende stip altijd ‘ontbreekt in deze analyse’, waardoor Erwin het gevraagde tegenargument daar niet kan lezen.
  - middel: Bij een berekende run met P/FCFE voor het stresspad en EV/EBITDA voor de overige scenario’s zet de verkoopstrook 95× en 6× op dezelfde onbenoemde as, waardoor Erwin de verschillende maatstaven als vergelijkbare multiples leest.
  - middel: De ASML-proef meldt bruto-inkoop op basis van de EODHD-nettopost 'salePurchaseOfStock', waardoor de waarschuwing ook verschijnt zonder afzonderlijke waarneming van bruto-inkoop.
  - middel: Bij de inkoopwaarschuwing staat ‘Overige aannames’ in de ASML-proef op beide breedtes meteen open, waardoor de tabel al in het gevraagde kernoverzicht verschijnt.
  - Tegelijk met de controles (item #8287): controles green in 58 s, review in 393 s

### Acceptatieproeven

- Versie `f6dbb59f2e17`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-11 11:49:57: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
