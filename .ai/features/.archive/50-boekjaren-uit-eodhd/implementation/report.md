<!-- promptmanager-loop-run-trace run=347 -->
## Runspoor looprun #347

Dit runspoor vat het opgeslagen bewijs van looprun #347 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 347
- Keten: `Implementation loop`
- Branch: `delivery/run-347-50-boekjaren-uit-eodhd` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `8225f31052a3`, spec `835a787c93e5`

### Release

- Releasecommit: `5452fa769ecc`
- Mergecommit: `87b169d711ac`
- Gedeployde commit: `87b169d711ac`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #6424 (basis `ad005b1f05de`): `tests/test_sensitivity_integration.py`, `sh scripts/verify-f2.6.sh`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh ad005b1f05de5415be8ac1eb372d6068ab39ebba`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8225f31052a3`, spec `835a787c93e5`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_bevestiging_http_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py test…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8225f31052a3`, spec `835a787c93e5`
- Eerdere controlerondes: 2

### Hoofdbranch

- Hoofdbranch `589b0c3dcc74` samengevoegd vóór de review: merge `5452fa769ecc`
- Controles op het samengevoegde resultaat (item #6434): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `d8243fff3682`, spec `2cc079905a9e`, bevindingen: 3
  - hoog: Als Erwin bij een documentconflict de EODHD-omzet voor Air Liquide 2025 kiest en later een ESEF-filing met dezelfde periode en valuta importeert, blijft de EODHD-keuze actief en neemt het nieuwe snapshot die omzet op terwijl de ESEF-omzet wegvalt, in strijd met de beschermde ESEF-voorrang.
  - middel: Bevestiging leest een bestaande Diageo-levering nog onder versie 5 en toont de omzet van 30 juni 2022 daardoor als USD tot een herimport of nieuw snapshot, terwijl resultaat 1 voor die rij GBP voorschrijft.
  - middel: Bij een nieuw Nestlé-dossier verwijst de lege dekkingskaart uitsluitend naar ESEF, terwijl het volledigheidsbesluit en het SEC-XBRL-plan boekjaren zonder ESEF nog als ontbrekend beschrijven, waardoor de gebruiker de EODHD-route uit resultaat 4 mist.
  - Tegelijk met de controles (item #6424): controles green in 153 s, review in 255 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `8225f31052a3`, spec `835a787c93e5`, bevindingen: 1
  - laag: Bij een ouder ESEF-boekjaar met omzet in EUR, een EODHD-rekenvaluta in GBP en een documentwaarneming in GBP meldt Bevestiging dat de EODHD-omzet van 1.000 GBP afvalt wegens valuta, terwijl die rij de rekenvaluta deelt en afvalt door de beschermde ESEF-voorrang.
  - Tegelijk met de controles (item #6434): controles green in 121 s, review in 205 s

### Acceptatieproeven

- Versie `5452fa769ecc`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-07 22:38:51: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
