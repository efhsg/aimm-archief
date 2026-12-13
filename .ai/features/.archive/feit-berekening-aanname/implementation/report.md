<!-- promptmanager-loop-run-trace run=540 -->
## Runspoor looprun #540

Dit runspoor vat het opgeslagen bewijs van looprun #540 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 540
- Keten: `Implementation`
- Branch: `delivery/run-540-feit-berekening-aanname` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `8bb44d6733a4`, spec `da0cfa9c57ef`

### Release

- Releasecommit: `79094a4eb5e7`
- Mergecommit: `bd1e1c9c2839`
- Gedeployde commit: `bd1e1c9c2839`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #9289 (basis `c3eff23dbd94`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_migrations.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_overzicht_integration.py`, `sh scripts/verify-f2.6.sh`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh c3eff23dbd94680190f276327372c6a9227557c9`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8bb44d6733a4`, spec `da0cfa9c57ef`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8bb44d6733a4`, spec `da0cfa9c57ef`
- Eerdere controlerondes: 4

### Hoofdbranch

- Hoofdbranch `7ebc3c15e0c0` samengevoegd na de acceptatie: merge `79094a4eb5e7`
- Controles op het samengevoegde resultaat (item #9323): overgenomen van item #9304, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 5, gecontroleerde versie inhoud `5438023b327c`, spec `7216d15a3fa5`, bevindingen: 4
  - hoog: Bij een geldige P0 en ontbrekende ERP zonder onderbouwde aanname breekt markt\_uit\_snapshot de hele analyse af, zoals test\_eerste\_analyse\_vraagt\_ontbrekende\_erp met met\_bron=False bevestigt, waardoor de eigenaar geen run of rapport krijgt terwijl de spec vereist dat de overige analyse doorloopt met …
  - hoog: Een eigen werkkapitaal van -123 met alleen de reden 'Seizoenscorrectie' wordt geaccepteerd en krijgt automatisch 'aannamebestand' als bron, waardoor een advies zonder opgegeven onderliggende bron mogelijk blijft ondanks de vereiste reden en bron voor iedere aanname.
  - hoog: De documentimport uit test\_documentketen\_2a\_verschoven\_regel\_houdt\_waarneming\_en\_een\_documentbron telt 600 en 634 miljoen omzet op tot 1.234 miljoen, maar het snapshot behoudt bevestigd en de nieuwe gereedheidscontrole noemt deze som een feit zonder formule, in strijd met de eis dat alleen ongewijz…
  - hoog: Bij de valutaconversie uit test\_market\_integration.py van EUR 12,34 maal 1,10 naar USD 13,574 toont het rapport de omgerekende P0 als 'KOERS P0 · F' met uitsluitend de oorspronkelijke koersbron, zodat de eigenaar deze berekening ten onrechte als rechtstreeks bronfeit leest.
  - Tegelijk met de controles (item #9276): controles red in 98 s, review in 95 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `cf0b21ff0ce7`, spec `da0cfa9c57ef`, bevindingen: 1
  - hoog: Bij een geldige P0 en een aandelenstand van vóór een splitsing sluit de analyse aandelen\_uitstaand uit van de agentvraag en stopt zij zonder run of rapport, zoals test\_eerste\_analyse\_noemt\_splitsing\_bij\_ontbrekende\_peildatumstand bevestigt, terwijl de spec bij resterende tekorten een doorlopende an…

### Acceptatieproeven

- Versie `c3eff23dbd94`: AFKEUREN
- Versie `f1571374233c`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-13 23:35:16: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
