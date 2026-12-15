<!-- promptmanager-loop-run-trace run=565 -->
## Runspoor looprun #565

Dit runspoor vat het opgeslagen bewijs van looprun #565 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 565
- Keten: `Implementation`
- Branch: `delivery/run-565-07-evidence-opslag-interfaces` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `01fc30c56052`, spec `b403de5abe3c`

### Release

- Releasecommit: `34119381f016`
- Mergecommit: `576f9554eee5`
- Gedeployde commit: `576f9554eee5`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #9641 (basis `97fffafd10d8`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_migrations.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_overzicht_integration.py`, `tests/test_sensitivity_integration.py`, `sh scripts/verify-f2.6.sh`
- Opdracht `sh scripts/check.sh 97fffafd10d83d9ed8bb889b10c4df3249b2dc4b`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `01fc30c56052`, spec `b403de5abe3c`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `01fc30c56052`, spec `b403de5abe3c`
- Eerdere controlerondes: 2

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 6, gecontroleerde versie inhoud `bd8a518e336e`, spec `b403de5abe3c`, bevindingen: 3
  - hoog: Bij opnieuw vastleggen van een al bevroren selectie uit migratie 0054 met een gevuld boekjaaroverzicht verandert de fingerprint doordat de kalender nu meetelt, terwijl Selection.freeze dezelfde ID behoudt, waardoor de INSERT op pk\_snapshots faalt omdat ON CONFLICT uitsluitend de inhoudssleutel afha…
  - hoog: Na herlezing van een jaarverslag krijgt de adviesbeurt de bevroren snapshotpassage maar haalt cite de actuele extractierevisie op, waardoor een aanbeveling met die historische bron zelfs bij ongewijzigde tekst blijvend wordt geweigerd en opnieuw opstellen met hetzelfde snapshot geen herstel biedt.
  - middel: De publieke Evidence-API ontsluit de vastgelegde koersreeks en snapshotpassages niet zelfstandig doordat alleen de application-subklasse deze leesoperaties aanbiedt en rechtstreeks de opslagpoort aanspreekt, zodat analyse en rapportage voor historische gegevens afhankelijk blijven van de gecombinee…
  - Tegelijk met de controles (item #9632): controles green in 97 s, review in 79 s

### Acceptatieproeven

- Versie `34119381f016`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-15 11:56:58: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
