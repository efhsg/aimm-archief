<!-- promptmanager-loop-run-trace run=380 -->
## Runspoor looprun #380

Dit runspoor vat het opgeslagen bewijs van looprun #380 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 380
- Keten: `Implementation loop`
- Branch: `delivery/run-380-53-normen-per-analyse` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `79360230e8a8`, spec `087c0493f344`

### Release

- Releasecommit: `6dcfc4c5b2bf`
- Mergecommit: `2dc3fc764c0b`
- Gedeployde commit: `2dc3fc764c0b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #7093 (basis `bc2b71069424`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh bc2b71069424bf3439d92bf8e2b6178f851201ec`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `79360230e8a8`, spec `087c0493f344`
- Eerdere controlerondes: 2

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `fb0624297e5b`, spec `087c0493f344`, bevindingen: 3
  - hoog: Wie na de update dezelfde variant opnieuw aanvraagt bij een ouder met ongewijzigde profielnormen, krijgt door de nieuwe invoerhash HTTP 201 en een dubbele analyse met een nieuwe adviesopdracht, terwijl de bestaande variant met dezelfde invoer en rekenversie via HTTP 200 hoort terug te komen.
  - hoog: Wanneer de belegger via Standaard overnemen de koopnorm van 10% naar 12% wijzigt en de houdgrens uitschakelt, ontbreekt bij een bruikbaar rendement de vereiste vermelding ‘de koopnorm van deze analyse’ in de uitkomstzin, doordat de backend zonder houdgrens geen modelzone teruggeeft.
  - middel: Na Standaard overnemen met de houdgrens uit toont Nieuwe analyse onder de koopnorm nog de zone HOUDEN, terwijl de opgeslagen variant met die normen geen modelzone heeft.
  - Tegelijk met de controles (item #7084): controles green in 114 s, review in 257 s

### Acceptatieproeven

- Versie `bc2b71069424`: AFKEUREN
- Versie `6dcfc4c5b2bf`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-08 23:47:30: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
