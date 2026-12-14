<!-- promptmanager-loop-run-trace run=556 -->
## Runspoor looprun #556

Dit runspoor vat het opgeslagen bewijs van looprun #556 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 556
- Keten: `Implementation`
- Branch: `delivery/run-556-koers-periode-alles` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e2769bcd5b2a`, spec `389586ab7fcf`

### Release

- Releasecommit: `5895bc9f0efe`
- Mergecommit: `ee3eec83c8b7`
- Gedeployde commit: `ee3eec83c8b7`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 53f9515cc0a8f9a4fe6517db0141bd322778ecaf`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e2769bcd5b2a`, spec `389586ab7fcf`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e2769bcd5b2a`, spec `389586ab7fcf`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 10, gecontroleerde versie inhoud `e2769bcd5b2a`, spec `389586ab7fcf`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #9485): controles green in 155 s, review in 36 s

### Acceptatieproeven

- Versie `5895bc9f0efe`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-14 20:41:44: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
