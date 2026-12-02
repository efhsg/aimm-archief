# Herstel marktgegevens — R2-F1 en R2-F2

De beide blokkades zijn hersteld binnen [de geaccepteerde spec](../spec.md).
De spec blijft ongewijzigd: SHA-256
`30d7673ee4e92c9cd1a04b9309d0bc9aa4876fc1b90c431772c25d275fe95149`.

## Reproductie vóór herstel

Beide verkeerde voorstellen zijn eerst via `eerste_analyse.uitvoer` en de gewone
marktaanvulroute aangeboden. De opgehaalde tekst bevatte het echte brongetal:

- R2-F1: `0.65`, rij `Diversified`, kolom `Unlevered beta corrected for cash`.
- R2-F2: `0.19`, citaat `Vpb-tarief 1e schijf 19% 19%`, omzetting naar fractie.

Beide voorstellen bereikten `record_observation`. De nieuwe regressieassertie dat
zo'n voorstel niet wordt opgeslagen faalde voor beide begrippen. Commando:
`cd backend && uv run --locked pytest -q tests/test_marktgegevens.py -k ahold_verkeerde`.
Exit 1, twee verwachte fouten; log: `artifacts/herstel-r2-reproductie.log`.

## Vereisten, herstel en bewijs

| Vereiste | Waarom het nu geldt | Uitgevoerd bewijs |
|---|---|---|
| Resultaat 3, R2-F1: toepasselijke sector en ongeleverde bèta zonder kascorrectie vóór opslag | De bestaande exacte controle van brongetal, rij, kolom en omzetting blijft eerst lopen. Daarna beoordeelt de bestaande headless JSON-lezer zonder tools de aangewezen passage tegen de volledige lokaal uitgelezen bron, catalogusdefinitie, ondernemingsnaam, sector, industrie en P. De zoekbeurt levert een vindplaats, geen oordeel over toepasselijkheid. Alleen een positief inhoudelijk oordeel leidt tot `record_observation`. Productiecode bevat geen Ahold-, sectorrij- of bron-URL-tabel. | `test_ahold_verkeerde_sectormaatstaf_of_schijf_wordt_niet_opgeslagen`: verkeerde sector en kascorrectie samen, verkeerde sector afzonderlijk en kascorrectie afzonderlijk worden geweigerd. Zowel uitputting na drie voorstellen als herstel naar Retail (Grocery and Food) / Unlevered beta wordt getest. De echte provider weigert Diversified / corrected for cash en accepteert supermarktsectorbèta 0,65 in passage 87. |
| Resultaat 3, R2-F2: toepasselijk wettelijk tarief voor vestigingsland, jaar en schijf vóór opslag | Dezelfde bronbeoordeling toetst het hoogste algemene wettelijke vennootschapsbelastingtarief voor het vestigingsland op P, inclusief jaarkolom en schijf. Een rekenkundig correct 19% → 0,19 is onvoldoende. Het positieve oordeel wordt naast het brongetal en de vindplaats in de bestaande waarnemingsreden bewaard. | Dezelfde regressie weigert 19% uit de eerste schijf vóór opslag. Een volgend voorstel van 25,8% → 0,258 uit de tweede schijf wordt met zijn eigen passage vastgelegd. De echte provider bevestigt beide uitkomsten op pagina 22 van de volledige ministeriële brontekst. |
| Resultaat 3–5: weigering per begrip, begrensd herstel, gewone snapshot- en analyseketen | Een negatief, ontbrekend of mislukt oordeel gaat via de bestaande weigering terug naar de zoekbeurt. Alleen het nog ontbrekende begrip wordt opnieuw gevraagd. Bij uitputting blijft de analysebeurt uit. Na herstel doorloopt de opdracht de bestaande waarnemings-, snapshot- en runopslag. AI-beoordeling gebeurt na het sluiten van de leestransactie en vóór de opslagtransactie. | De eenheidsproeven controleren ontbrekend/ongeldig oordeel, geen opslag, geen analyse en maximaal drie zoekbeurten. Twee aanvullende PostgreSQL-ketengevallen bieden eerst het verkeerde bèta- of belastingvoorstel aan, herstellen dit en toetsen precies vijf waarnemingen, hun eigen bronpassages, het snapshot van de run en herhaalbaarheid. De 15 bestaande eerste-analyse-integratiegevallen slagen eveneens. |
| Meetbare acceptatie: opgeslagen bètapassage in Ahold-keten toetsen | `marktaanvulling-proef.py` toetst nu expliciet rij `Retail (Grocery and Food)` en kolom `Unlevered beta`, naast de bestaande herhaling van de getal-, passage- en omzettingscontrole. | Syntax en lint slagen. De bronselectie voor diezelfde rij en kolom is uitgevoerd in de gerichte integratieproeven en de echte providerproef. De volledige live-keten wordt door de vaste serverroute uitgevoerd. |

## Gewijzigde bestanden

- `backend/src/aimm/application/marktgegevens.py`: bronbeoordeling vóór opslag, ondernemingscontext inclusief noteringsvaluta, weigering en vastgelegde beoordelingsreden.
- `backend/src/aimm/application/bootstrap.py`: hergebruik van de bestaande JSON-lezer zonder tools voor de bronbeoordeling; de zoekprovider blijft afzonderlijk.
- `backend/src/aimm/evidence/api.py`: publiek lokaal leescontract voor de volledige uitgelezen broninhoud met passageposities en tabelkoppen.
- `backend/tests/test_marktgegevens.py`: regressies voor sector, maatstaf, schijf, ontbrekend oordeel en herstel via de aanvulroute.
- `backend/tests/test_marktgegevens_integration.py`: echte bron-, extractie-, waarneming-, snapshot- en runopslag met testprovider, inclusief twee verkeerde eerste voorstellen.
- `scripts/marktaanvulling-proef.py`: verwachte sectorrij en bètamaatstaf toetsen.
- Dit verslag. De bestaande todo is niet gewijzigd in deze gerichte herstelstap.

## Uitgevoerde controles

Logs zijn relatief aan de worktreeroot en staan buiten Git onder `artifacts/`.

| Commando | Resultaat | Log |
|---|---|---|
| `cd backend && uv run --locked pytest -q tests/test_marktgegevens.py tests/test_eerste_analyse.py tests/test_market.py` | Exit 0; 49 geslaagd | `herstel-r2-unit.log` |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py tests/test_eerste_analyse_integration.py` | Exit 0; 22 geslaagd, twee bestaande SQLAlchemy-deprecatiewaarschuwingen | `herstel-r2-integratie.log` |
| `docker compose exec -T api python - < artifacts/herstel-r2-provider.py` | Exit 0; vier echte providerbeoordelingen: twee weigeringen en twee positieve oordelen | `herstel-r2-provider.log` |
| `cd backend && uv run --locked mypy` | Exit 0; 207 bestanden | `herstel-r2-mypy.log` |
| `cd backend && uv run --locked lint-imports` | Exit 0; 15 contracten behouden | `herstel-r2-importgrenzen.log` |
| Ruff `format --check` en `check` op de zes gewijzigde Pythonbestanden | Exit 0 | `herstel-r2-statisch.log` |
| `python3 -m py_compile scripts/marktaanvulling-proef.py`, `git diff --check`, spec-hashcontrole | Exit 0 | Geen foutuitvoer; spec-hash hierboven |
| `sh scripts/verify-select.sh` | Exit 0; geselecteerde volledige controles voor de server vastgesteld | `herstel-r2-selectie.log` |

De echte providerproef voert de nieuwe productiebeoordeling uit op de reeds aanwezige
volledige Damodaran- en ministeriële bronteksten onder `artifacts/`; zij haalt geen nieuwe
bronnen op en schrijft geen waarnemingen. De opslagketen is apart end-to-end uitgevoerd
met de testprovider. Deze twee bewijzen worden niet als een volledige live-AI-keten geclaimd.

De aanvullende beoordeling kost één beurt zonder tools per kandidaat die de numerieke
broncontrole doorstaat. Er blijft één zoekbeurt per poging met maximaal twee herstelpogingen.
Onvoldoende bewijs blokkeert opslag en komt terug als weigering per begrip.
Geen nieuwe route, tabel of HTTP-contract; geen gewijzigde frontendtypen.

Volgens de Build-opdracht zijn de volledige laag 1, volledige integratiesuite en live
acceptatieketen voor de server gelaten. Serverchecks en onafhankelijke herreview volgen
via de vaste route. Er is niet gepusht, samengevoegd of gedeployd.
