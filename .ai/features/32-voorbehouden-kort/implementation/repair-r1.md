# Herstelverslag R1 — Voorbehouden kort en één keer

Herstel van review #5253 (R1-F1 t/m R1-F4) en de twee rode controles uit servercontrole #5251. Ronde 2 rondt R1-F3 af; het overige herstel uit #5257 staat ongewijzigd.

## Bevindingen

| Bevinding | Herstel | Bewijs |
|---|---|---|
| R1-F1 Voorbehoud in `omgekeerde_toets.vaste_invoer` | `analytics/api.py`: `_zonder_voorbehouden(invoer)` als `vaste_invoer`, bij geen oplossing en bij een oplossing. De opgeloste invoer houdt de voorbehouden. | `test_analytics.py::test_voorbehoud_staat_niet_in_redenen_van_uitkomsten`: de tekst staat nergens in het uitvoerdocument, voor een invoer zonder en een met oplossing. |
| R1-F2 Opgeslagen v9-run toont voorbehoud dubbel | `application/analysis_read.py`: `zonder_oude_voorbehouden(run)` geeft voor runs vóór rekenversie 12 een weergave zonder kopieën. Uit elke `redenen`-lijst valt een reden weg die gelijk is aan een voorbehoud, ook met rolvoorvoegsel. `beslissende_lacunes` in de uitvoer wordt leeg. Overige redenen blijven staan. Een status die alleen op voorbehouden rustte, krijgt als reden ‘Op grond van de voorbehouden; zie Voorbehouden.’. Analyse (`analyse_in_dossier`, `analyses`) en rapport (`rapport_schema._context`) lezen via die weergave. De opgeslagen run verandert niet. | `test_runopslag.py::test_oude_run_toont_voorbehoud_alleen_onder_voorbehouden`: de v9-fixture heeft de tekst niet meer in de weergave. De modelzone blijft geblokkeerd met de verwijzing, de run is ongewijzigd en het rapportschema noemt de tekst één keer, in `reservations`. |
| R1-F3 P. 5 loopt over bij tien alternatieven | Ronde 2, `report/audit.py` en `report/__init__.py`: past p. 5 niet, dan houdt p. 5 de alternatieven, alle voorbehouden en de bronnen. De oordelen O, het volgmoment M en de begrippen staan dan onverkort op een vervolgpagina na het kasbuffervervolg (p. 4 verwijst vast naar p. 6), met kop ‘· vervolg van p. 5’ en een verwijsregel op p. 5. Uit ronde 1 blijven: de compacte alternatieventabel vanaf zeven rijen (top + 52, rijafstand 21, naam en basis 7,5 pt, status op één regel), volledige bronnen in twee kolommen en 1 pt tussen voorbehouden. Het inkorten van begrippen uit ronde 1 is teruggedraaid, want de vervolgpagina geeft ze ruimte. | `test_rapport.py::test_p5_houdt_ruimte_voor_acht_voorbehouden_bij_tien_alternatieven`: via het rapportschema tien geldige alternatieven (`cashflow_expected`), elk met een eigen vindplaats van 79–81 tekens, en acht voorbehouden op beide limieten. Rapport rendert met precies één extra pagina; met pdftotext ook: alle acht regels en tien vindplaatsen op p. 5, ‘Begrippen’ op de vervolgpagina. Op de versie van #5257 faalt de test met `ReportError` (409). |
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

Niet gedraaid: de integratiesuite en `verify-invoerbehoud.sh`; die draaien in de servercontroles.

## Aandachtspunten

- De vervolgpagina verschijnt alleen als p. 5 met oordelen en begrippen niet past. Wordt de lijst bronnen zelf groter dan p. 5 met alternatieven en voorbehouden, dan faalt het rapport nog steeds met ‘inhoud past niet op pagina’. Met tien eigen vindplaatsen van ~80 tekens blijft ruim 30 pt over (gemeten: bronnen eindigen op 764 pt, de voetregel begint op 827 pt).
- De compacte tabel is gecontroleerd op geometrie (geen overlap van naam, basis, waarden en labels), niet visueel: hier is geen PDF-renderer of pdftotext beschikbaar. De pdftotext-controles in de proef draaien alleen waar pdftotext staat.
