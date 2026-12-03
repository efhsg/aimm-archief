# Herstelverslag R1 — Voorbehouden kort en één keer

Herstel van review #5253 (R1-F1 t/m R1-F4) en de twee rode controles uit servercontrole #5251. Ronde 2 t/m 4 ronden R1-F3 af; het overige herstel uit #5257 staat ongewijzigd.

## Bevindingen

| Bevinding | Herstel | Bewijs |
|---|---|---|
| R1-F1 Voorbehoud in `omgekeerde_toets.vaste_invoer` | `analytics/api.py`: `_zonder_voorbehouden(invoer)` als `vaste_invoer`, bij geen oplossing en bij een oplossing. De opgeloste invoer houdt de voorbehouden. | `test_analytics.py::test_voorbehoud_staat_niet_in_redenen_van_uitkomsten`: de tekst staat nergens in het uitvoerdocument, voor een invoer zonder en een met oplossing. |
| R1-F2 Opgeslagen v9-run toont voorbehoud dubbel | `application/analysis_read.py`: `zonder_oude_voorbehouden(run)` geeft voor runs vóór rekenversie 12 een weergave zonder kopieën. Uit elke `redenen`-lijst valt een reden weg die gelijk is aan een voorbehoud, ook met rolvoorvoegsel. `beslissende_lacunes` in de uitvoer wordt leeg. Overige redenen blijven staan. Een status die alleen op voorbehouden rustte, krijgt als reden ‘Op grond van de voorbehouden; zie Voorbehouden.’. Analyse (`analyse_in_dossier`, `analyses`) en rapport (`rapport_schema._context`) lezen via die weergave. De opgeslagen run verandert niet. | `test_runopslag.py::test_oude_run_toont_voorbehoud_alleen_onder_voorbehouden`: de v9-fixture heeft de tekst niet meer in de weergave. De modelzone blijft geblokkeerd met de verwijzing, de run is ongewijzigd en het rapportschema noemt de tekst één keer, in `reservations`. |
| R1-F3 P. 5 loopt over bij tien alternatieven | Ronde 4, `report/audit.py` en `report/__init__.py`. Past p. 5 niet, dan houdt p. 5 de alternatieven, alle voorbehouden en de bronnen die passen (per rij van twee). De overige bronnen lopen met hun eigen bronnummer door op zoveel vervolgpagina’s als nodig, naar het voorbeeld van het kasbuffervervolg (`draw_vervolg`). Die pagina’s staan na het kasbuffervervolg. Elke pagina heeft de kop ‘· vervolg van p. {n}’, het paginanummer en zo nodig ‘Vervolg op p. {n}.’. Na de laatste bron volgen de volledige oordelen O, het volgmoment M en de begrippen; passen die niet meer, dan op een nieuwe pagina. P. 5 verwijst kort: ‘Bronnen [a]–[b], … lopen door na p. 5, gevolgd door de oordelen O, het volgmoment M en de begrippen.’. Het bronblok krijgt een eigen ondergrens (`limit`; p. 5 680 pt, vervolg 800 pt). Uit eerdere rondes blijven de compacte alternatieventabel vanaf zeven rijen en de volledige bronnen in twee kolommen. | `test_rapport.py::test_p5_houdt_ruimte_voor_acht_voorbehouden_bij_tien_alternatieven[2,8]` loopt via `bereken_run` en `schema8`: tien geldige alternatieven met samen 20 en 80 eigen vindplaatsen van 84 tekens, en acht voorbehouden op beide limieten. Een opname van de echt getekende tekst legt vast: het rapport rendert (Rapport maken slaagt), alle acht regels ‘{n}. tekst — bron’ staan volledig op p. 5 binnen de pagina, en ‘past niet op deze pagina’ komt er niet op voor. Elke vindplaats staat precies één keer als ‘F [n] …’ met haar bronnummer, op p. 5 of een vervolgpagina; elke doorlopende bron valt binnen de verwijzing op p. 5. Oordelen, volgmoment en begrippen staan volledig op de laatste vervolgpagina. Op de versie van #5269 faalt het geval met 80 vindplaatsen met ‘Verantwoording vervolg: inhoud past niet op pagina’ (409). |
| R1-F4 Lange bron loopt op 375 px buiten de kaart | `globals.css`: `.analysis-values li { overflow-wrap: anywhere; }`. | `invoerbehoud.mjs`: een bron met een PDF-bestandsnaam van 97 ononderbroken tekens blijft op 375 px binnen `#analyse`, met de volledige tekst. |

## Rode servercontroles

| Controle | Oorzaak | Herstel |
|---|---|---|
| `check.sh`: `test_analyse_levert_kasdocumenten_en_voorbehouden_alleen_vanaf_hun_versie` | De proef had geen voorbehoud, dus de lijst was leeg. | De proef geeft expliciet `{tekst, bron}` mee. Het opgeslagen item en het item in de API worden nog steeds vergeleken. |
| Integratie: `test_sensitivity_integration.py::test_ongewijzigde_ahold_voorpagina_v6` | De test verwachtte vast ‘huidige rekenversie 11’. | De test verwacht `CALCULATION_VERSION`. De controles op de geweigerde herhaling, de rapportdownload (200) en de ongewijzigde opslag blijven. |

Daarnaast verwacht `test_rapport.py` (de pdftotext-proef van ‘kasstroom zonder kasbasis’) de rekenversie van de run in plaats van een vaste 11.

## Uitgevoerd bewijs

| Commando | Exit |
|---|---|
| `uv run ruff format --check .`, `uv run ruff check .`, `uv run mypy` (backend) | 0 |
| `pnpm exec eslint src/components/security-analyses.tsx`, `node --check scripts/invoerbehoud.mjs` | 0 |
| `uv run pytest -n 4 tests/test_rapport.py tests/test_runopslag.py tests/test_analytics.py tests/test_eerste_analyse.py tests/test_rekenregels_v4.py tests/test_sensitivity.py` | 0 (111 geslaagd, 13 overgeslagen: pdftotext ontbreekt lokaal) |
| `test_p5_houdt_ruimte…` op de vorige `audit.py` | 1 (`ReportError`), zoals verwacht |
| Ronde 2: ruff, mypy; `uv run pytest -n 4 tests/test_rapport.py tests/test_runopslag.py tests/test_eerste_analyse.py tests/test_analytics.py` | 0 (102 geslaagd, 13 overgeslagen) |
| Ronde 2: `test_p5_houdt_ruimte…` op `audit.py` en `__init__.py` van #5257 | 1 (`ReportError`), zoals verwacht |
| Ronde 3: `uv run ruff check .`, `ruff format --check .`, `uv run mypy`; `uv run pytest -n 4 tests/test_rapport.py tests/test_runopslag.py tests/test_eerste_analyse.py tests/test_analytics.py` | 0 (102 geslaagd, 13 overgeslagen) |
| Ronde 3: uitgebreide `test_p5_houdt_ruimte…` op `audit.py` en `__init__.py` van #5262 | 1 (`ReportError`), zoals verwacht |
| Ronde 4: `uv run ruff check .`, `uv run mypy`; `uv run pytest -n 4 tests/test_rapport.py tests/test_runopslag.py tests/test_eerste_analyse.py tests/test_analytics.py` | 0 (103 geslaagd, 13 overgeslagen) |
| Ronde 4: `test_p5_houdt_ruimte…[8]` (80 vindplaatsen) op de versie van #5269 | 1 (`ReportError: Verantwoording vervolg: inhoud past niet op pagina`), zoals verwacht |

Niet gedraaid: de integratiesuite en `verify-invoerbehoud.sh`; die draaien in de servercontroles.

## Aandachtspunten

- Gemeten: 200 vindplaatsen bij tien alternatieven renderen. Alleen één bron die in haar eentje langer is dan een hele pagina, faalt nog (‘Verantwoording vervolg: bron past niet op een pagina’).
- De compacte tabel is gecontroleerd op geometrie (geen overlap van naam, basis, waarden en labels), niet visueel: hier is geen PDF-renderer of pdftotext beschikbaar. De pdftotext-controles in de proef draaien alleen waar pdftotext staat.
