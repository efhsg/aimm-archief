# Herstel marktgegevens — R3-F1 uit review #4691

Uitsluitend de tweede AI-beoordeling is verwijderd. De zoekbeurt kiest de toepasselijke
sector, maatstaf en tariefschijf; na de bestaande mechanische broncontrole volgt direct
de gewone waarnemingsopslag. Geen nieuwe opslagroute, provider of HTTP-contract.

De geaccepteerde spec is niet gewijzigd: SHA-256
`df46c7b5703706722acd424dc8b0e09cf1bd9aedd4093d82418c624f68cfae2f`.
Dit verslag vervangt het eerdere R2-verslag, waarvan de extra beoordelingsstap juist
strijdig was met de geaccepteerde resultaten 2 en 3.

## Vereisten en bewijs

| Vereiste | Herstel en bewijs |
|---|---|
| Resultaat 2: de zoekbeurt kiest de toepasselijke marktwaarden | De zoekinstructie noemt expliciet de toepasselijke sector, maatstaf, tariefschijf en de reden met jaarkolom. De bestaande definities voor ongeleverde bèta zonder kascorrectie en het hoogste algemene wettelijke tarief blijven staan. |
| Resultaat 3: geen tweede AI-beurt na broncontrole | `MarktBeoordeling`, `beoordeel()`, `MarktBronnen.beoordelaar`, de bootstrapbedrading en het uitsluitend daarvoor gebruikte `Evidence.market_source_text()` zijn verwijderd. Testdubbels en tests die een tweede inhoudelijk oordeel eisten zijn verwijderd. `test_alleen_ontbrekende_begrippen_en_analyse_met_herselectie` slaagt met één zoekaanroep voor belasting en bèta, twee documenten, twee nieuwe waarnemingen, een nieuw snapshot en één analysebeurt. |
| Resultaat 3: passagepositie, zoekreden en bewijsvelden opslaan | Direct na `market_source_passage` volgt `record_observation`. De zoekreden blijft vooraan staan; Brongetal, Broncontext, Kolom en Omzetting blijven de laatste vier regels, zoals de ketenproef leest. De normale eenheidsproef toetst de reden en velden; de PostgreSQL-proef toetst opgeslagen bronpassages, waarden en herkomst vanuit het nieuwe snapshot. |
| Resultaat 3: brongetal op vindplaats, omzetting en publicatiedag controleren | De mechanische Evidence-controle en datumcontrole zijn ongewijzigd. `test_weigering_per_begrip_geen_waarneming_of_analyse` slaagt voor ontbrekend brongetal, datum na P, bronfout, extractiefout en 19% als brongetal voor 0,258. Geen nieuwe waarneming of analyse bij die weigeringen. `test_sectorbeta_bindt_aan_rij_en_ongeleverde_kolom` blijft slagen. |
| Resultaat 4 en bestaande eerste analyse | De vijf PostgreSQL-marktaanvulgevallen slagen, inclusief alle vijf ontbrekende waarden, gedeelde lokale valutawaarden, historische notering en ontbrekend brongetal. De 15 bestaande eerste-analyse-integratiegevallen slagen eveneens. De normale keten toetst één zoekbeurt, echte document-, extractie-, waarneming-, snapshot- en runopslag, actuele bedrijfswaarden en herhaalbaarheid. |
| Live Ahold-acceptatie behouden | `scripts/marktaanvulling-proef.py` is ongewijzigd. De proef eist nog steeds Retail (Grocery and Food), Unlevered beta zonder kascorrectie, exact 0,258 en de passage met tabel 26, 2026 en de tweede schijf boven € 200.000. De live-proef is deze herstelbeurt niet uitgevoerd; zij blijft onderdeel van de vaste serverroute. |

## Gewijzigde bestanden

- `backend/src/aimm/application/marktgegevens.py`: tweede beoordeling verwijderd; directe opslag na broncontrole; zoekinstructie verduidelijkt.
- `backend/src/aimm/application/bootstrap.py`: beoordelaarsbedrading verwijderd.
- `backend/src/aimm/evidence/api.py`: uitsluitend voor de tweede beoordeling gebruikte bronleesfunctie verwijderd.
- `backend/tests/test_marktgegevens.py`: beoordelaarsdubbels en oordeeltests verwijderd; normale proef toetst één zoekaanroep en behoud van zoekreden en bewijsvelden.
- `backend/tests/test_marktgegevens_integration.py`: beoordelaarsdubbel en oordeelgevallen verwijderd; bestaande opslagketen toetst één zoekbeurt en behoud van de zoekreden.
- Dit verslag. Geen wijziging aan spec, frontend, live-proef of todo buiten de gevraagde herstelscope.

## Uitgevoerde controles

Alle onderstaande commando's eindigden met exit 0. Logs staan onder `artifacts/r3-f1/`.

| Commando | Resultaat | Log |
|---|---|---|
| `cd backend && uv run --locked pytest -q tests/test_marktgegevens.py tests/test_eerste_analyse.py` | 34 geslaagd | `unit.log` |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py tests/test_eerste_analyse_integration.py` | 20 geslaagd; twee bestaande SQLAlchemy-deprecatiewaarschuwingen | `integratie.log` |
| `uv run --locked ruff format --check` en `uv run --locked ruff check` op de vijf gewijzigde Pythonbestanden, vanuit backend | Geslaagd | `statisch.log` |
| `cd backend && uv run --locked mypy` | 207 bronbestanden zonder fouten | `mypy.log` |
| `cd backend && uv run --locked lint-imports` | 15 contracten behouden | `importgrenzen.log` |
| `sh scripts/verify-select.sh` | Volledige controles voor de server geselecteerd | `selectie.log` |
| `git diff --check`, spec-hashcontrole en zoeken naar resterende beoordelaarsverwijzingen in productcode en geraakte tests | Geen whitespacefouten; spec-hash klopt; geen resterende verwijzingen | Directe tooluitvoer |

Volledige laag 1, brede integratiesuite, geselecteerde verify-scripts en live Ahold-keten
zijn volgens de Build-opdracht voor de server gelaten. Hun uitkomst en de onafhankelijke
herreview zijn nog onbekend. Geen push, merge of deploy uitgevoerd.
