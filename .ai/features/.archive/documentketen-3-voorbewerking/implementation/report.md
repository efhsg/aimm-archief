<!-- promptmanager-loop-run-trace run=442 -->
## Runspoor looprun #442

Dit runspoor vat het opgeslagen bewijs van looprun #442 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 442
- Keten: `Implementation`
- Branch: `delivery/run-442-documentketen-3-voorbewerking` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `c346a7648d25`, spec `faaf96a373ac`

### Release

- Releasecommit: `28354a4835d1`
- Mergecommit: `e8a5d4dd22e8`
- Gedeployde commit: `e8a5d4dd22e8`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #8025 (basis `322d34af6598`): `tests/test_onderbouwing_integration.py`, `sh scripts/verify-f2.6.sh`
- Opdracht `sh scripts/check.sh 322d34af65982885d404dd30ad03be92c7c9619a`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c346a7648d25`, spec `faaf96a373ac`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c346a7648d25`, spec `faaf96a373ac`
- Eerdere controlerondes: 3

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `6d81358f1ab1`, spec `2d6653e943c5`, bevindingen: 3
  - hoog: Bij een omzetrij van 1.234 met het tabelbijschrift 'EUR thousands' en proza erboven met 'million' accepteert de cijferrun € 1.234.000.000, terwijl de vorige versie het miljoenenvoorstel afwees zoals de spec vereist.
  - hoog: Een HTML-jaarverslag met een alinea van 3.239 tekens levert voor die alinea één passage van 3.239 tekens op en overschrijdt daarmee de acceptatiegrens van 3.000 tekens.
  - laag: Bij een HTTP 404 voor passage 1 doorstaat 'PASSAGE1 404' beide controles, waardoor de live-proef kan slagen zonder de tekst van passage 1 te hebben gelezen.
  - Tegelijk met de controles (item #8016): controles green in 74 s, review in 274 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `febedcccef0b`, spec `faaf96a373ac`, bevindingen: 2
  - hoog: Bij een jaarverslag waarin een tabel met kop ‘EUR thousands’ direct volgt op een opmaaktabel met proza over ‘million’ en daaronder een titel, haalt de cijferrun ‘million’ uit die eerdere tabel en accepteert hij voor ‘Net sales | 1,234’ € 1.234.000.000, terwijl de oude uitlezing het voorstel afwees …
  - middel: Een losse alinea van 3.239 tekens bleef bij de uitgevoerde proef één passage, maar de gevraagde pure test ontbreekt en de bestaande grenstest met blokken van 1.000 tekens zou slagen als lange alinea’s later alsnog worden gesplitst.
  - Tegelijk met de controles (item #8025): controles green in 76 s, review in 97 s

### Acceptatieproeven

- Versie `28354a4835d1`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-10 19:52:11: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
