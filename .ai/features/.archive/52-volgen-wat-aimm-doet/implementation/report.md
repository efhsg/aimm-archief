<!-- promptmanager-loop-run-trace run=361 -->
## Runspoor looprun #361

Dit runspoor vat het opgeslagen bewijs van looprun #361 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 361
- Keten: `Implementation loop`
- Branch: `delivery/run-361-52-volgen-wat-aimm-doet` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `5c47a052bd8c`, spec `62818d0a76b0`

### Release

- Releasecommit: `238d8dbaeed1`
- Mergecommit: `00f61a1ea647`
- Gedeployde commit: `00f61a1ea647`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #6775 (basis `2a2eded5fca6`): `tests/test_sensitivity_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 2a2eded5fca669b106f5a99ff78027122ab343a5`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5c47a052bd8c`, spec `62818d0a76b0`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_bevestiging_http_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5c47a052bd8c`, spec `62818d0a76b0`
- Eerdere controlerondes: 4

### Hoofdbranch

- Hoofdbranch `7c8ade7ca7ba` samengevoegd vóór de review: merge `3002f6d27d5e`
- Controles op het samengevoegde resultaat (item #6760): uitkomst red

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `42aef1e810c9`, spec `c539ee22f1bc`, bevindingen: 5
  - hoog: Wanneer een belegger tijdens een lange cijferrun een tweede document laat uitlezen en die extractie eerder klaar is, toont Activiteit alleen de voltooide extractie, verdwijnt bij een verder actueel dossier de statusregel én de AIMM-melding in Aandelen, en stopt de gevraagde drie­secondenverversing …
  - hoog: Na een mislukte ESEF-deponering en een geslaagde import van haar vervanger voor hetzelfde boekjaar blijft Bedrijfsdata in Activiteit en Aandelen op 'mislukt' staan, omdat de oude fout per bron-ID blijft meetellen terwijl Opnieuw proberen alleen de vervangende deponering kan importeren (resultaten 1…
  - hoog: Als de belegger na het maken van een snapshot een document opnieuw laat lezen en de cijferrun 'gereed' eindigt met nul geaccepteerde cijfers, krijgen Te doen en Aandelen toch een verouderingsmelding, omdat de query alleen de afronding controleert terwijl resultaat 2 nieuwe waarden vereist.
  - hoog: Wanneer de eerste analyse is opgeslagen maar de aansluitende aanbevelingsopdracht mislukt, vermeldt Activiteit ten onrechte «Nog geen analyse» doordat het gevolg afhangt van een opgeslagen aanbeveling, zodat de belegger volgens resultaat 1 een verkeerd beeld krijgt van wat beschikbaar is.
  - hoog: Na een geslaagde cijferlezing en een mislukte herlezing eist de tabel in design.md de tekst «De cijfers uit dit document tellen niet mee», terwijl de eerdere waarnemingen actief blijven en de vereiste alleen-lezenroute het werkelijke gevolg voor de analyse moet tonen.
  - Tegelijk met de controles (item #6760): controles red in 108 s, review in 240 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `60243248171a`, spec `33100cd6ef25`, bevindingen: 6
  - hoog: Als de API herstart terwijl een eerste analyse na het opslaan van een tussenrun nog wordt bijgesteld, geeft Opnieuw proberen HTTP 422 met «Dit aandeel heeft al een analyse», omdat de startroute elke opgeslagen run weigert terwijl de beschermde invarianten juist voor deze onderbreking een herpoging …
  - hoog: Als de belegger tijdens een lange cijferrun de tekst van een ander document laat uitlezen, verdringt de nieuwere, afgeronde extractie de lopende cijferrun, waardoor bij een verder actueel dossier de statusregel en de melding in Aandelen verdwijnen en de drie­secondenverversing stopt (resultaten 3 e…
  - hoog: Als de import van een ESEF-deponering mislukt en de nieuwe deponering voor hetzelfde boekjaar daarna slaagt, blijft de oude fout per bron-ID meetellen, waardoor Activiteit en Aandelen 'mislukt' blijven tonen terwijl Opnieuw proberen alleen de huidige deponering kan importeren (resultaten 1 en 5).
  - hoog: Als de belegger na het maken van een snapshot opnieuw cijfers laat lezen en de run 'gereed' eindigt met nul geaccepteerde cijfers, markeert de query het snapshot toch als verouderd en verschijnt die melding in Te doen en Aandelen, hoewel resultaat 2 nieuwe waarden vereist.
  - hoog: Als de eerste analyse is opgeslagen maar de aansluitende aanbevelingsopdracht mislukt, toont Activiteit «Nog geen analyse» doordat het gevolg afhangt van een opgeslagen aanbeveling, zodat de belegger een verkeerd beeld krijgt van de beschikbare analyse (resultaat 1).
  - hoog: Na een geslaagde cijferlezing en een mislukte herlezing blijven de eerdere waarnemingen actief, waardoor de in design.md voorgeschreven melding «De cijfers uit dit document tellen niet mee» botst met de eis uit resultaat 1 om het werkelijke gevolg uit de opgeslagen gegevens te tonen.
  - Tegelijk met de controles (item #6768): controles red in 61 s, review in 100 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `3b621778d000`, spec `df91ff8262e6`, bevindingen: 2
  - hoog: Als de release een eerste analyse onderbreekt nadat de vorige API-versie twee tussenruns van die opdracht heeft opgeslagen, geeft Opnieuw proberen HTTP 422 met «Dit aandeel heeft al een analyse», omdat de herkomstcontrole alleen de laatst gekoppelde tussenrun herkent, terwijl de beschermde invarian…
  - hoog: Wanneer een nieuwe ESEF-jaargang een eerder mislukt boekjaar uit de selectie van vijf boekjaren verdringt, houdt Activiteit die oude fout vast en meldt Aandelen nog steeds «mislukt» na een geslaagde import, omdat de groepering alle historische boekjaren meetelt terwijl Opnieuw proberen alleen de hu…
  - Tegelijk met de controles (item #6775): controles green in 78 s, review in 134 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `ec27c583bd1e`, spec `62818d0a76b0`, bevindingen: 2
  - hoog: Wanneer ESEF-boekjaar 2025 het mislukte boekjaar 2020 uit de vijfjaarsselectie verdringt, blijft na een geslaagde herimport zowel Activiteit als de kolom AIMM op «mislukt» staan, doordat de statusberekening de oude fout blijft meetellen terwijl Opnieuw proberen alleen de huidige selectie importeert…
  - hoog: De acceptatieproef stuurt bij het aanmaken van Novo Nordisk B de aandelenklasse 'B', waarop de API HTTP 422 geeft omdat zij 'Klasse B' verwacht, zodat de proef vóór de imports stopt en Erwin het vereiste dossier niet kan openen.

### Acceptatieproeven

- Versie `238d8dbaeed1`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-12-08 13:46:22: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
