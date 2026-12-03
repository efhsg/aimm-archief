# Bouwverslag — Advies aanscherpen op Ahold-proef #5083

## Eerst gecontroleerd: opgeslagen run en adviesinvoer

Deze stap las uitsluitend de bestaande proefdata van de gebonden worktree, Compose-project
`pm36-wt311-d7eade`. Er is geen nieuwe analyse, adviesbeurt of rapportopdracht gestart.
De gevonden run is `c194da5c-e436-48c0-a4a2-70f696814f32`, opgeslagen op
3 december 2026 om 04:48:33 UTC.

De bestaande adviesvraag geeft de waarden correct door:

| Onderdeel | Opgeslagen run en JSON-invoer van de adviesvraag |
|---|---|
| `M.kasrendement_j1` | `0.0651840583539569416274352914906682`, fractie, bruikbaar: afgerond **6,52%** |
| `M.uitkeringsrendement` | ontbreekt; bron dividend is volgens de run niet tijdig beschikbaar |
| `M.omslaggewicht` | `26.03594346416077577252567998300492` procentpunten, richting positief |
| `F.vrije_kasstroom_onderneming` | **EUR 2.600.000.000**, boekjaar **2025** |

De kasstroom komt uit de opgeslagen bron
`ahold-delhaize-q4-2025-summary-report.pdf p. 29`. De bestaande passage-invoer bevat de
cyberkosten van EUR 75–100 miljoen. Het opgeslagen advies noemt kasrendement J1 niet en
zet de cyberkosten af tegen EUR 2,1 miljard guidance. Daarmee zit dit probleem in de
opdracht aan de schrijver, niet in de doorgifte van deze twee rungegevens.

Uitvoering: twee leesopdrachten met `docker compose exec -T api python -`, exitstatus 0;
logs `artifacts/29-advies-als-beoordeling/advies-herstel/opgeslagen-run.jsonl` en
`adviesinvoer-voor-herstel.json`. Ze gebruiken de bestaande Runtime/dossier-ingangen en
`vraag` uit de reeds draaiende proefimage; het zijn geen nieuwe LLM-uitvoeringen.

## Wijzigingen per vereiste

- **Resultaat 1 en 4, zichtbaar rendement:** de adviesvraag vraagt in de these minstens één
  beschikbaar kas- of uitkeringsrendement uit M, bij naam en als percentage (fractie maal
  100). Als beide ontbreken, moet de schrijver dat melden en doorgaan.
- **Resultaat 3, gewichten:** de vergelijking met redenen en omslaggewicht blijft staan.
  De vraag verduidelijkt dat omslaggewicht een benodigde verschuiving in procentpunten
  is; een bestaand absoluut scenariogewicht mag er niet rechtstreeks mee worden vergeleken.
- **Resultaat 1, 3 en 4, omvang gebeurtenis:** de vraag laat het passagebedrag vergelijken
  met `F.vrije_kasstroom_onderneming`, anders de oude Ahold-naam, met boekjaar en valuta.
  Zij noemt expliciet dat guidance, modelkasstroom en kasbrugrealisatie andere definities
  kunnen hebben. Ontbrekende cijfers blijven een gemelde beperking.
- **Resultaat 4, leesbare onderbouwingen:** kwaliteit, kans en risico krijgen elk één korte,
  zelfstandige zin met passende passagebron; direct na de kop staat de kernvergelijking.
  De schrijver krijgt een streeflengte van 180 tekens inclusief kop. Het bestaande maximum
  van 300 tekens in schema en validatie is niet gewijzigd.

De bestaande test `test_adviesbeurt_toetst_opgeslagen_run_met_model_en_jaarfeiten` gebruikt
nu het aangetroffen kasrendement en EUR 2,6 miljard in F, naast EUR 2,22 miljard kasbrug.
Zij controleert tevens de doorgifte van een passage met EUR 75–100 miljoen cyberkosten.
Dat houdt deze verschillende kasbedragen en de gebeurtenis zichtbaar in dezelfde
adviesopdracht. De bestaande valuta-, naamvariant- en ontbreekgevallen zijn behouden.
De testschrijver bewijst de inhoud van een echt LLM-advies niet; daarvoor is een volgende
Ahold-proef nodig. Er zijn geen tests voor letterlijke instructiezinnen toegevoegd.

## Uitvoering van controles

Vanuit `backend/`, alle exitstatus **0**; logs onder
`artifacts/29-advies-als-beoordeling/advies-herstel/`:

| Commando | Log |
|---|---|
| `uv run --locked ruff check src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `ruff-check.log` |
| `uv run --locked ruff format --check src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `ruff-format.log` |
| `uv run --locked mypy src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `mypy.log` |

Volgens de bouwopdracht zijn tests en `sh scripts/check.sh` niet gestart. Resultaten op
het gewijzigde gedrag zijn in deze stap dus onbekend.

## Vast te leggen bij de volgende Ahold-proef

- **Analyse, advies en These en tegenbewijs:** benoem het dan beschikbare kasrendement J1
  of uitkeringsrendement als percentage; voor de gelezen run is kasrendement J1 6,52%.
  Beoordeel de gewichtsredenen tegen de benodigde omslagverschuiving (hier circa 26,04 pp).
- **Pagina 3:** kans en risico hebben ieder een korte, zelfstandige onderbouwing met passende
  bron. Bij de genoemde cyberkosten moet de vergelijking EUR 75–100 miljoen tegenover
  EUR 2,6 miljard gerealiseerde vrije kasstroom over 2025 herkenbaar zijn, ongeveer 2,9–3,8%.
  Deze voorbeeldwaarden komen uit de gelezen proefdata en zijn niet in de productprompt gezet.
- **Pagina 5:** alle drie onderbouwingen zijn inhoudelijk zichtbaar, elk met haar eigen
  kernvergelijking vooraan en passende bron. Alleen een kop of een plaatsgebrekmelding
  bewijst dit resultaat niet. De nieuwe prompt beoogt dit; de rendering is hier niet uitgevoerd.
- **Veldpadfout:** noteer expliciet teruggekomen ja/nee en bij terugkeer het exacte veldpad
  en de fase. Het aparte [veldpadverslag](veldpadbevinding.md) bevat de beschikbare feiten.

## Bestanden en grenzen

Gewijzigd: `backend/src/aimm/application/aanbeveling_prompt.py`,
`backend/tests/test_aanbevelingsopdracht.py`, `project/aimm_todo.md`, dit verslag en
`implementation/veldpadbevinding.md` in deze featuremap.

De gemelde **R2-F1** betreft de valutaweergave van de bestaande rapportkasbrug. Deze stap
wijzigt die rapportcode niet: de geldende opdracht en spec behouden het rapport. R2-F1 is
hier dus niet hersteld; er is geen concrete herstelactie voor dat ID om te claimen.
De eerdere valutaherkomst in de adviesvraag blijft behouden.

Schema, validatie, rapportindeling, UI, eerste-analysebeurt en de spec zijn niet gewijzigd.
De SHA-256 van de spec blijft
`de37e19236c40e9b3d6c312d010a41a0295a66a7687cd57911d3f2f5921e0bd2`.
