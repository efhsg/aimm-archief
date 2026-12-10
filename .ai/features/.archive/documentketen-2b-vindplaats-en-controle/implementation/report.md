<!-- promptmanager-loop-run-trace run=439 -->
## Runspoor looprun #439

Dit runspoor vat het opgeslagen bewijs van looprun #439 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 439
- Keten: `Implementation`
- Branch: `delivery/run-439-documentketen-2b-vindplaats-en-controle` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `fa7e21e64957`, spec `8a69830544ba`

### Release

- Releasecommit: `43a51ea5a15c`
- Mergecommit: `d0028a451c6c`
- Gedeployde commit: `d0028a451c6c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #7989 (basis `81b27c5b6c86`): `docker compose run --build --rm test`
- Opdracht `sh scripts/check.sh 81b27c5b6c869865d48304063f11a2d0beef5190`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `fa7e21e64957`, spec `8a69830544ba`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `fa7e21e64957`, spec `8a69830544ba`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `fa7e21e64957`, spec `8a69830544ba`
- Eerdere controlerondes: 5

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `ba0bd52a8d03`, spec `5ddba8b89176`, bevindingen: 6
  - hoog: Bij het openen van het nieuwe Ahold-snapshot toont Herkomst alleen het bronpad en de toelichting, waardoor Erwin voor de bewaarde omzetregel alsnog het document moet openen en de beoordeelbare acceptatie niet haalt.
  - hoog: Wie een document met alleen een notitiebron via Documenten definitief verwijdert, wist ook het bewaarde citaat uit de nog bestaande notitie, in strijd met de beschermde invariant tegen het verwijderen van citaten.
  - hoog: Als Erwin tijdens het cijferlezen op ‘Opnieuw uitlezen’ klikt en de tekstextractie als eerste klaar is, markeert de automatisch gestarte volgende cijferrun de vorige als ‘ingehaald door een nieuwere start’ en toont Documenten alleen de nieuwe run, waardoor de vereiste melding ‘document intussen opn…
  - hoog: Voor de bestaande 2a-omzetproef met 600 en 634 op twee passages krijgt een nieuw snapshot alleen de regel met 600 als citaat, waardoor de vastgelegde tekst de opgenomen som van 1.234 slechts gedeeltelijk onderbouwt.
  - hoog: Een nieuwe handmatige waarneming op een gescande PDF zonder uitgelezen tekst krijgt in Bevestiging toch een paginalink via de uitzondering voor bestaande waarnemingen, waardoor Erwin geen ‘citaat ontbreekt’ ziet.
  - laag: Een uitleesronde kan tussen de rondecontrole en de commit van de cijferrun afronden doordat beide transacties verschillende rijen vergrendelen, waardoor de cijferrun in dat tijdvenster alsnog waarden uit de oude tekst kan vastleggen.
  - Tegelijk met de controles (item #7971): controles green in 106 s, review in 183 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `52f994fd0348`, spec `141d46c0b1d7`, bevindingen: 4
  - hoog: Na het weghalen van een bronverwijzing uit Notities wist definitief verwijderen van het document ook het eerder opgeslagen citaat, zoals de integratietest bevestigt, terwijl de spec DELETE op citaten verbiedt.
  - hoog: Bij een snapshot van leaseaflossingen die het rapport als (600) en (634) miljoen toont, bewaart de herkomst −600 en −634 miljoen terwijl de cijferrun volgens de tekenregel +1.234 miljoen heeft vastgelegd, waardoor de getoonde Bronwaarden de snapshotwaarde tegenspreken.
  - hoog: Na het opslaan van een notitiebron op een pagina zonder uitgelezen tekst in een deels leesbare PDF houdt de editor de link naar die lege pagina totdat Erwin de notitie heropent, terwijl resultaat 2 direct ‘citaat ontbreekt’ zonder link vereist.
  - laag: Als Erwin tijdens het cijferlezen op ‘Opnieuw uitlezen’ klikt en de oude cijferrun na de tekstcommit maar vóór de automatische start afrondt, verdringt de nieuwe run in Documenten de zojuist opgeslagen melding ‘document intussen opnieuw uitgelezen’.
  - Tegelijk met de controles (item #7980): controles green in 99 s, review in 225 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `cca065ba881b`, spec `8a69830544ba`, bevindingen: 3
  - hoog: Een notitiebron op een lege pagina van een deels leesbare PDF krijgt door de documentbrede teksttoets een leeg citaat dat definitief verwijderen blokkeert, terwijl Notities ‘citaat ontbreekt’ toont en de spec een ontbrekend citaat als melding behandelt.
  - laag: Na het opslaan van een notitiebron op een lege PDF-pagina verschijnt ‘Opgeslagen’ terwijl de paginalink nog actief is, en bij een mislukte vervolgopvraag blijft die link staan tot heropening in plaats van de in resultaat 2 vereiste melding ‘citaat ontbreekt’.
  - laag: Als de cijferrun zijn eindtijd neemt vóór de uitleesronde maar pas na de tekstcommit de rondecontrole uitvoert, laat de tijdvergelijking alsnog een automatische run starten die de vereiste melding ‘document intussen opnieuw uitgelezen’ in Documenten verdringt.
  - Tegelijk met de controles (item #7989): controles green in 104 s, review in 152 s

### Acceptatieproeven

- Versie `43a51ea5a15c`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-10 18:34:37: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
