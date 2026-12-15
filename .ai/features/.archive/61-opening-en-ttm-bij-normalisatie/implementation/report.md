<!-- promptmanager-loop-run-trace run=578 -->
## Runspoor looprun #578

Dit runspoor vat het opgeslagen bewijs van looprun #578 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 578
- Keten: `Implementation`
- Branch: `delivery/run-578-61-opening-en-ttm-bij-normalisatie` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `1fcc4f90ab68`, spec `8941846bf30e`

### Release

- Releasecommit: `12265f1b5193`
- Mergecommit: `2647be1f2627`
- Gedeployde commit: `2647be1f2627`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_migrations.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_overzicht_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #9783 (basis `7eceb61415e4`): geen
- Opdracht `sh scripts/check.sh 7eceb61415e4932775cfb9b7cc9fd2ec8c2e37b0`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `1fcc4f90ab68`, spec `8941846bf30e`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_bevestiging_http_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `1fcc4f90ab68`, spec `8941846bf30e`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `c6ab478c4fed`, spec `8941846bf30e`, bevindingen: 3
  - hoog: Bij een kwartaalopening zonder kortlopende beleggingen legt normalisatie deze post vast als ontbrekend, terwijl analyse zelfstandig de jaarbalans kiest, zoals gereproduceerd met het bestaande geval ‘beleggingen’ waarin de selectie geen datum bevat en de berekening toch 170 miljard per 31 december 2…
  - middel: De eigen brondatum van een documentpost bereikt de herkomst van de berekening niet, zoals gereproduceerd met de documentkas van 27 september 2026 die de selectie correct bewaart maar waarvan analyse 30 september vermeldt, waardoor Erwin de werkelijke balansdatum niet uit de gebruikte bronvermelding…
  - middel: Wanneer een 10-Q- of documentomzet voorrang krijgt op de EODHD-kwartalen en de eerdere EODHD-omzet wel aanwezig is, bewaart normalisatie geen reden voor het ontbreken van een vergelijkbaar paar en meldt analyse ten onrechte dat de eerdere omzet in het snapshot ontbreekt.
  - Tegelijk met de controles (item #9783): controles green in 123 s, review in 98 s

### Acceptatieproeven

- Versie `12265f1b5193`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-12-15 22:17:20: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
