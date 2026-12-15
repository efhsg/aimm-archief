<!-- promptmanager-loop-run-trace run=572 -->
## Runspoor looprun #572

Dit runspoor vat het opgeslagen bewijs van looprun #572 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 572
- Keten: `Implementation`
- Branch: `delivery/run-572-58-selectie-bij-normalisatie` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `7f544ebdb6de`, spec `760b5f76e93b`

### Release

- Releasecommit: `ae04d2dbcd0c`
- Mergecommit: `9fdc5ab638aa`
- Gedeployde commit: `9fdc5ab638aa`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #9718 (basis `e735092cd213`): `tests/test_herstel.py`, `tests/test_migrations.py`, `tests/test_overzicht_integration.py`
- Opdracht `sh scripts/check.sh e735092cd213d0261efa0923360a0dab6eb1fa8c`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `7f544ebdb6de`, spec `760b5f76e93b`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `7f544ebdb6de`, spec `760b5f76e93b`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `2276eb54cbbe`, spec `760b5f76e93b`, bevindingen: 2
  - hoog: Application kiest met '\_report\_ends' nog steeds het laatste periode-einde per document, waardoor bij een document dat voor meerdere verslagperioden is gevonden de rangorde van concurrerende documentwaarden mede buiten normalization wordt bepaald en een wijziging van deze bewijsselectie ook applicat…
  - middel: De beslisregels voor de laatste koers op of vóór het boekjaareinde en de unieke vindplaats van een verplaatst citaat staan nog in evidence, waardoor de gevraagde herleidbaarheid van beide keuzes op één plek in normalization ontbreekt en een wijziging van deze gedeelde regels ook historische leespad…
  - Tegelijk met de controles (item #9718): controles green in 120 s, review in 45 s

### Acceptatieproeven

- Versie `ae04d2dbcd0c`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-15 19:04:09: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
