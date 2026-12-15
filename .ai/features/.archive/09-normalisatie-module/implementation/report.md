<!-- promptmanager-loop-run-trace run=563 -->
## Runspoor looprun #563

Dit runspoor vat het opgeslagen bewijs van looprun #563 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 563
- Keten: `Implementation`
- Branch: `delivery/run-563-09-normalisatie-module` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `cd7a4207503d`, spec `622dfed7675f`

### Release

- Releasecommit: `298aab603ed0`
- Mergecommit: `17f045b11c0f`
- Gedeployde commit: `17f045b11c0f`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #9610 (basis `c4717580e971`): `docker compose run --build --rm test`, `sh scripts/verify-f2.6.sh`
- Opdracht `sh scripts/check.sh c4717580e97195775772ca8c87e4aec790c69948`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cd7a4207503d`, spec `622dfed7675f`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cd7a4207503d`, spec `622dfed7675f`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `b21db44ae3c6`, spec `622dfed7675f`, bevindingen: 4
  - hoog: De selectie gebruikt voor slotkoers en wisselkoers nu de op de peildatum geldige notering waar de bestaande snapshotroute de actuele notering gebruikte, waardoor bijvoorbeeld een in 2026 toegevoegde AD.AS-code met opgeslagen koersen uit 2025 bij een peildatum in 2025 ineens een ontbrekende slotkoer…
  - middel: De opgeslagen delivery\_ids missen oudere fundamentalsleveringen waarvan de kwartaalstanden de toegestane ouderdom van de gekozen aandelenstand bepalen, waardoor bij een actuele levering met één stand en twee eerdere standen uit andere leveringen de selectie niet alle gebruikte invoer vermeldt.
  - middel: Application beslist nog welke documentwaarnemingen meetellen, welke SEC-levering geldig is en welke ESEF-rapportages binnen het jaarbereik vallen, waardoor de publieke normalisatie-API deze bronkeuze niet zelfstandig kan uitvoeren en vervanging van de normalisatiemodule ook wijzigingen in applicati…
  - middel: De nieuwe jaarultimokoersen worden ook als lege lijst in de vingerafdruk opgenomen, waardoor het opnieuw maken van een inhoudelijk gelijk snapshot van vóór migratie 0054 een tweede snapshot oplevert en de bestaande herkenning van gelijke inhoud over de versieovergang verloren gaat.
  - Tegelijk met de controles (item #9610): controles green in 74 s, review in 117 s

### Acceptatieproeven

- Versie `298aab603ed0`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-15 03:43:06: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
