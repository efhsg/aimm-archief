<!-- promptmanager-loop-run-trace run=570 -->
## Runspoor looprun #570

Dit runspoor vat het opgeslagen bewijs van looprun #570 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 570
- Keten: `Implementation`
- Branch: `delivery/run-570-14-application-dun` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `b2b34f0e40d8`, spec `a8c52e82405a`

### Release

- Releasecommit: `0bc08b99e49f`
- Mergecommit: `a1df7b0c36d9`
- Gedeployde commit: `a1df7b0c36d9`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_evidence_integration.py`, `tests/test_market_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`
- Testdienst hergebruikt van item #9696 (basis `90f0593e197f`): `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_migrations.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_overzicht_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 90f0593e197f9bd613adf8ba5a0c37685d4b9424`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b2b34f0e40d8`, spec `a8c52e82405a`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_document_delete_integration.py tests/test_document_volledig_verwijderen_integration.py tests/test_eerste_analyse_integration.py tests/test_evidence_integr…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b2b34f0e40d8`, spec `a8c52e82405a`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 6, gecontroleerde versie inhoud `c5598a272fbb`, spec `a8c52e82405a`, bevindingen: 2
  - hoog: Bij een eerste mislukte adviesopdracht stuurt het scherm aanbeveling\_id=geen, waardoor \_lees de opdrachtstatus overslaat en de pdf ten onrechte meldt dat de aanbeveling niet is opgesteld, terwijl de gereproduceerde aanvraag zonder parameter wel de opgeslagen foutreden toont.
  - hoog: Voor oudere runs zonder opgeslagen notering gebruikt Rapportbron de actuele effectgegevens, waardoor bij dezelfde analyse en adviesversie na een naamswijziging de rapportnaam reproduceerbaar verandert van Proef NV naar Andere naam en de historische lacune verborgen blijft.
  - Tegelijk met de controles (item #9696): controles green in 94 s, review in 63 s

### Acceptatieproeven

- Versie `0bc08b99e49f`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-12-15 13:52:46: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
