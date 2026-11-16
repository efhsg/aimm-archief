# Tests zonder letterlijke uitvoertekst

**Doel:** tests toetsen de waarde of status van een kernregel, niet de tekst waarin die wordt
getoond, zodat een nieuwe status of formulering geen herstelronde meer kost. Daarbij verdwijnen
zeven dubbele tests. **Aanleiding:** in run 158 (nulkwartalen) faalden drie integratietests op
de slotregel "Totaal: …" van `aimm bevestiging`, terwijl de review PASS gaf; het herstel kostte
een extra ronde. Een inventarisatie op 16 november 2026 vond ongeveer 53 tests die hele CLI-regels,
meldingen of `reason`-zinnen vergelijken, vooral in vier bestanden die de CLI regel voor regel
uitlezen. Testing.md verbiedt dat sinds 16 november
([Alleen de kern testen](../../../.claude/rules/testing.md#alleen-de-kern-testen)).
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 16 november 2026. Erwin besliste dezelfde dag dat alle tests in
`backend/tests/` die niet aan de kernregel voldoen weg moeten, niet alleen die in de vier
CLI-bestanden.
**Start:** pas na de release van run 158 (nulkwartalen), die dezelfde testbestanden wijzigt.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

- Verwijderd, omdat een andere test dezelfde regel al toetst:
  - `test_document_delete_integration.py::test_the_api_role_may_delete_a_document_but_not_change_its_file`;
    de controle dat `aimm_app` `storage_ref` niet mag wijzigen, gaat naar de rechtenquery in
    `test_documents_integration.py::test_forward_migration_marks_existing_documents…`;
  - `test_notes_integration.py::test_toegang_zoals_de_documentroutes_en_een_weigering_schrijft_niets`;
  - `test_keuze_snapshot_integration.py::test_herimport_gelijk_aan_het_document_toont_een_conflict_naast_de_keuze`;
  - `test_http.py::test_create_requires_browser_origin_and_json_before_identity_validation`;
  - `test_reporting_identity.py::test_search_and_confirm_need_access_origin_and_json`;
  - `test_security_search.py::test_search_needs_a_session`;
  - `test_security_search.py::test_route_gives_one_request_per_search_and_stores_nothing`.
- In heel `backend/tests/` geldt daarna:
  - Geen test vergelijkt letterlijke tekst: geen regel of blok van de CLI-uitvoer, geen
    `reason`, `notice`, foutmelding, `detail` of `message`. De CLI-tests lezen het
    gestructureerde resultaat (de use-cases van Application, of de JSON van de API) en toetsen
    status, waarde, herkomst, keuze-ID en vervalvlag. Exitstatus, aantallen rijen,
    `calls == []` en de requesttellers blijven. Een melding wordt hoogstens getoetst op
    aanwezigheid, op haar type of op één kenmerkend woord dat aangeeft welke regel gold, en op
    het ontbreken van een geheim of pad.
  - Toegang (401, 403, 415) toetst alleen `test_http.py`, voor alle routes samen; andere
    bestanden herhalen dat niet.
  - Geen triviale gevallen: een 404 voor een onbekende ID, een 422-validatielus die een
    regeltest herhaalt, een configuratiestandaard. Een 404 over een dossiergrens heen blijft:
    dat is de toegangsgrens tussen dossiers.
  - Geen dubbele gevallen: dezelfde regel met een andere waarde wordt één geval per regel.
  - Een test die na het weghalen niets anders meer toetst, verdwijnt.
- De vijf zoektests in `test_passage_search_integration.py` blijven ongewijzigd.
- Het verslag noemt per gewijzigd bestand het aantal tests vóór en na, en de duur van de
  integratiesuite vóór en na.

## Meetbare acceptatie

1. Deze twee commando's geven geen uitvoer:
   `grep -rnE '"(Totaal|Vastgelegd|Herbouwd|gekozen|vervallen)[: ]|\.(reason|notice|reasons|notices) == [(]?f?"|\["detail"\] == f?"|"message": "|lines\[-?[0-9]+\] == f?"' backend/tests`
   en `grep -rln 'status_code == 401' backend/tests | grep -v test_http.py`.
2. De zeven tests uit Resultaat bestaan niet meer (`grep -n` op hun naam in `backend/tests/` geeft
   geen uitvoer), en de rechtencontrole op `storage_ref` staat in de migratietest.
3. `sh scripts/check.sh` geeft exit 0 en de integratiesuite slaagt.

## Beoordeelbare acceptatie

- Een nieuwe status of andere formulering in uitvoer of meldingen laat geen test falen, zolang
  de kernregel gelijk blijft. De `grep` van Meetbare acceptatie 1 is een steekproef; de review
  toetst de eigenschap in heel `backend/tests/`.

## Beschermde invarianten

- Elke kerneigenschap die vóór deze opdracht een geslaagde automatische controle had, heeft die
  daarna nog. Uitgangen: dezelfde test met een structurele in plaats van tekstuele controle, of
  een test die het verslag als dekking noemt.
- Productiecode onder `backend/src/` en `frontend/src/` verandert niet.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai de twee commando's van Meetbare acceptatie 1 in de worktree. Verwacht: geen uitvoer.
2. Draai `git diff --stat main...HEAD -- backend/src frontend/src`. Verwacht: geen uitvoer.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- De verify-scripts en hun hulpscripts; die zijn niet geïnventariseerd.
- De zoektests in `test_passage_search_integration.py`.
