<!-- promptmanager-loop-run-trace run=576 -->
## Runspoor looprun #576

Dit runspoor vat het opgeslagen bewijs van looprun #576 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 576
- Keten: `Implementation`
- Branch: `delivery/run-576-60-zelfstandig-snapshot` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `821ebbc6e27b`, spec `ae1866316952`

### Release

- Releasecommit: `3504d39cb947`
- Mergecommit: `03f851ab7dd9`
- Gedeployde commit: `03f851ab7dd9`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #9763 (basis `9d133abb7d29`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_migrations.py`, `tests/test_notes_integration.py`, `tests/test_overzicht_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 9d133abb7d29f7f4b3abcf2a2ed222bb4552fe29`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `821ebbc6e27b`, spec `ae1866316952`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `821ebbc6e27b`, spec `ae1866316952`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 5, gecontroleerde versie inhoud `0ab9953df5a7`, spec `ae1866316952`, bevindingen: 4
  - hoog: De schaalcontrole wordt overgeslagen bij schaal 1, waardoor de uitgevoerde bewijsproef met ‘2025 — in duizend EUR’ en ‘Minderheidsbelangen 12’ een analyse met oordeel opleverde voor € 12 in plaats van € 12.000.
  - hoog: De controle koppelt het getal niet aan de gevraagde kolom, waardoor de uitgevoerde proef met kolommen 2025 en 2024 en bedragen 12 en 18 het bedrag van 2024 ten onrechte accepteerde als bewijs voor € 18.000 in 2025.
  - hoog: De leesroute voor oudere snapshots herstelt de ontbrekende oorzaakcodes niet, waardoor een uitgevoerde proef met opgeslagen redenen voor een splitsing, ontbrekende TTM-omzet en contractverplichtingen alle drie de verklaringen verloor bij heranalyse en Erwin eerdere voorbehouden niet terugziet.
  - hoog: De adviesbasis behandelt alle ontbrekende verplichte snapshotposten als doorslaggevend ongeacht de gekozen methode, waardoor een uitgevoerde analyse met uitsluitend P/FCFE-scenario’s ten onrechte ‘Geen oordeel. minderheidsbelangen ontbreekt’ opleverde terwijl die post uitsluitend voor de EV/EBITDA-…
  - Tegelijk met de controles (item #9763): controles green in 122 s, review in 134 s

### Acceptatieproeven

- Versie `3504d39cb947`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-12-15 21:29:29: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
