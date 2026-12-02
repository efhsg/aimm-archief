# Bouwverslag — P1-F1: ontbrekend Indexrendement in de ketenproef

Deze stap onderzoekt en herstelt uitsluitend P1-F1. Het oorspronkelijke log
`artifacts/acceptatie/verify-ahold-keten-live.log` stopt bij marktimport met
`deels mislukt`, reden `Indexrendement: Geen waarde met bron geleverd`.

## Oorzaak en wijziging

Dezelfde zoekvraag voor het ontbrekende Indexrendement levert met de echte
Claude-adapter opnieuw `{"waarden": []}` op. Een diagnostisch zoekspoor laat
algemene zoekvragen naar Kroll, Damodaran en ECB zien, zonder de bestaande
ValueTrust-studie te onderzoeken. Het bestaande bronvoorbeeld staat al in
`backend/tests/fixtures/market-observations.json`; de publieke PDF is bereikbaar.
`web-fetch` weigert dit binaire antwoord (`application/pdf`, HTTP 200); de
PDF-lezer van de webtool kan de studie wel lezen.

| Gewijzigde eis | Herstel | Bewijs |
| --- | --- | --- |
| Resultaat 1 en 6: ook Indexrendement zoeken en de vijf bronwaarden door de keten voeren | De zoekdefinitie noemt nu voor EUR het bestaande ValueTrust-bronvoorbeeld, de PDF-URL en de rubriek Implied returns (ex-ante analysis). De zoekbeurt moet zelf publicatiedag, toepasselijkheid, getal en context vinden. Geen waarde is vooringevuld. | Oude zoekvraag: lege lijst in `artifacts/p1-zoekdiagnose.log`. Uitvoeringsbewijs voor de gewijzigde keten wordt hieronder aangevuld. |
| Bestaande bronroute en bewijscontrole behouden | De instructie noemt de reeds toegestane zoek- en pagina-leestool. Als die een PDF niet kan lezen, vraagt zij gericht zoeken op URL, titel en rubriek. De gewone documentophaling, extractie, getalcontrole en waarnemingsopslag zijn ongewijzigd. | De bestaande normale en mislukte brongevallen in `tests/test_marktgegevens.py` slagen. |

## Bestanden

- `backend/src/aimm/application/marktgegevens.py`: uitsluitend de zoekinstructie.
- Dit verslag vervangt de historische herstelverslagen en beschrijft alleen deze stap.

De bestaande todo-regel verwijst al naar dit verslag. De spec, API-contracten,
frontendtypen, ketenasserties en financiële definities zijn niet aangepast.

## Uitvoering

| Commando | Resultaat | Log |
| --- | --- | --- |
| `docker compose exec -T api python -` met de oorspronkelijke zoekvraag voor alleen het ontbrekende begrip | Exit 0; echte provider geeft een lege waardenlijst | `artifacts/p1-zoekdiagnose.log` |
| Dezelfde zoekdiagnose met uitsluitend diagnostische `stream-json`-uitvoer | Exit 0; algemene zoekvragen, geen ValueTrust, lege waardenlijst | `artifacts/p1-zoekspoor.log` |
| `cd backend && uv run --locked pytest -q -m 'not integration' tests/test_marktgegevens.py` | Exit 0; 19 geslaagd | `artifacts/p1-unit.log` |
| `cd backend && uv run --locked mypy src/aimm/application/marktgegevens.py` | Exit 0; geen typefouten | `artifacts/p1-types.log` |
| `uv run --locked ruff check` en `ruff format --check` op `marktgegevens.py`, vanuit backend | Exit 0; lint en formattering geldig | Tooluitvoer |

De eerste start van `sh scripts/verify-ahold-keten-live.sh --acceptatie` stopte
vóór uitvoering omdat de werkboom nog niet gecommit was
(`artifacts/verify-ahold-keten-live-20261202T035716Z.log`). De vereiste
bronversiecontrole is behouden. De gerichte live-ketenuitvoering volgt op de
vastgelegde wijziging; haar resultaat is op dit moment nog onbekend.
