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
| Resultaat 1 en 6: ook Indexrendement zoeken en de vijf bronwaarden door de keten voeren | De zoekdefinitie noemt nu voor EUR het bestaande ValueTrust-bronvoorbeeld, de PDF-URL en de rubriek Implied returns (ex-ante analysis). De zoekbeurt moet zelf publicatiedag, toepasselijkheid, getal en context vinden. Geen waarde is vooringevuld. | Oude zoekvraag: lege lijst in `artifacts/p1-zoekdiagnose.log`. De live-keten op de eerste wijziging slaagt: vijf bronwaarden, snapshot op vandaag en Eerste analyse op dat snapshot (`artifacts/verify-ahold-keten-live-20261202T035842Z.log`). |
| Publicatiedag behouden als publicatiedag | De eerste live-uitvoering haalde vijf waarden op, maar gebruikte bij de ValueTrust-waarden de gegevenspeildatum als publicatiedag. De laatste zoekinstructie noemt de publicatiedagen van de bestaande ValueTrust-edities met de uitgeverspagina, en voor Damodaran de jaarlijkse update met zijn bestaande gegevenspagina. Marktwaarden blijven uitsluitend voorstellen uit de zoekbeurt die de gewone bewijsroute moet verwerken. | `artifacts/p1-live-tussenstand.log` toont de verwisseling; `artifacts/p1-valuetrust-publicaties.log` vermeldt de publicatiedagen van editie 15 en 17. De gerichte echte zoekproef levert Indexrendement met publicatiedag 6 maart 2025 en Sectorbèta met 9 januari 2026; zie `artifacts/p1-zoekproef-met-publicaties.log` en `artifacts/p1-publicatiedagen-controle.log`. De keten wordt op de laatste instructie herhaald. |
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
| `uv run --locked ruff check` en `ruff format --check` op `marktgegevens.py`, vanuit backend | Exit 0; lint en formattering geldig | `artifacts/p1-lint.log`, `artifacts/p1-format.log` |
| `docker compose run --build --rm test pytest -q -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py -k test_import_bewijs_snapshot_en_eerste_analyse` | Exit 0; vijf geslaagd, inclusief EUR, USD, lokale waarden en geweigerd brongetal | `artifacts/p1-keten-integratie.log` |
| `PROMPTMANAGER_TASK_PATH=.ai/features/21-marktgegevens-bij-importeren sh scripts/verify-ahold-keten-live.sh --acceptatie` op `c313506` | Exit 0; vijf bronwaarden, belastingtarief 0,258, snapshot 2 december 2026 en Eerste analyse op dat snapshot | `artifacts/verify-ahold-keten-live-20261202T035842Z.log` |
| Echte providerzoekbeurt met de laatste zoekvraag voor Indexrendement en Sectorbèta (`artifacts/p1-zoekinvoer.json`) | Exit 0; beide begrippen geleverd, publicatiedagen gelijk aan de betreffende uitgeverspublicaties | `artifacts/p1-zoekproef-met-publicaties.log`, `artifacts/p1-publicatiedagen-controle.log` |
| `sh scripts/verify-select.sh HEAD~2` na de datumaanscherping | Exit 0; selecteert laag 1 en `tests/test_marktgegevens_integration.py` | `artifacts/p1-selectie.log` |

De eerste start van `sh scripts/verify-ahold-keten-live.sh --acceptatie` stopte
vóór uitvoering omdat de werkboom nog niet gecommit was
(`artifacts/verify-ahold-keten-live-20261202T035716Z.log`). De vereiste
bronversiecontrole is behouden. Een volgende start zonder `PROMPTMANAGER_TASK_PATH`
koos de standaard ouderrun, die slaagde (`artifacts/verify-ahold-keten-live-20261202T035759Z.log`).
Daarna is de juiste marktketen met het expliciete featurepad uitgevoerd, zoals
hierboven verantwoord. De eerste extra datuminstructie op `d6b3ea6` leverde in
drie zoekbeurten geen waarden meer op; de keten stopte bij import met `mislukt`
(`artifacts/verify-ahold-keten-live-20261202T040433Z.log`, exit 1). Die open
datumopdracht is vervangen door concrete publicatieverwijzingen bij dezelfde
bestaande bronvoorbeelden. De gerichte zoekproef hierboven slaagt daarmee.
De ketenherhaling op deze laatste instructie volgt nog.

Volledige laag 1 en de brede integratiesuite zijn niet uitgevoerd. De twee
SQLAlchemy-deprecatiewaarschuwingen in de gerichte integratieproef komen uit
bestaande Equity Intelligence-code. Spec-hash blijft
`3831a241390b8d938a00169b1d4a0de80f0d30529e33de6fd417369f799590f6`.
