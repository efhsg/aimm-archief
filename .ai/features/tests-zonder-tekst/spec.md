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
**Status:** opgesteld op 16 november 2026; Erwin koos dezelfde dag voor deze aanpak (de zeven
dubbele tests en de vier CLI-bestanden; de overige tekstvergelijkingen bij aanraken).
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
- In `test_waarneming_integration.py`, `test_kalender_integration.py`,
  `test_keuze_snapshot_integration.py` en `test_note_search_integration.py` vergelijkt geen
  test meer een regel of blok van de CLI-uitvoer met tekst. Ze lezen het gestructureerde
  resultaat (de use-cases van Application, of de JSON van de API) en toetsen status, waarde,
  herkomst, keuze-ID en vervalvlag. Exitstatus, aantallen rijen, `calls == []` en de
  requesttellers blijven. Een foutmelding wordt hoogstens getoetst op haar type of op één
  kenmerkend woord dat aangeeft welke regel gold.
- Dubbele weigergevallen binnen één test (dezelfde regel met een andere waarde) worden één geval
  per regel.
- De vijf zoektests in `test_passage_search_integration.py` blijven ongewijzigd.
- Het verslag noemt per gewijzigd bestand het aantal tests vóór en na, en de duur van de
  integratiesuite vóór en na.

## Meetbare acceptatie

1. `grep -nE '"(Totaal|Vastgelegd|Herbouwd|gekozen|vervallen)[: ]' backend/tests/test_waarneming_integration.py backend/tests/test_kalender_integration.py backend/tests/test_keuze_snapshot_integration.py backend/tests/test_note_search_integration.py`
   geeft geen uitvoer.
2. De zeven tests uit Resultaat bestaan niet meer (`grep -n` op hun naam in `backend/tests/` geeft
   geen uitvoer), en de rechtencontrole op `storage_ref` staat in de migratietest.
3. `sh scripts/check.sh` geeft exit 0 en de integratiesuite slaagt.

## Beoordeelbare acceptatie

- Een toekomstige nieuwe status of andere formulering in de CLI-uitvoer laat geen van de vier
  bestanden falen, zolang de kernregel gelijk blijft.

## Beschermde invarianten

- Elke kerneigenschap die vóór deze opdracht een geslaagde automatische controle had, heeft die
  daarna nog. Uitgangen: dezelfde test met een structurele in plaats van tekstuele controle, of
  een test die het verslag als dekking noemt.
- Productiecode onder `backend/src/` en `frontend/src/` verandert niet.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai het `grep`-commando van Meetbare acceptatie 1 in de worktree. Verwacht: geen uitvoer.
2. Draai `git diff --stat main...HEAD -- backend/src frontend/src`. Verwacht: geen uitvoer.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Tekstvergelijkingen in andere testbestanden; die past een bouwer aan zodra hij de test raakt.
- De zoektests in `test_passage_search_integration.py`.
