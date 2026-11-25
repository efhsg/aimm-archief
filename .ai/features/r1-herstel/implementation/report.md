# Bouwverslag R1-herstel — Leesbare beslisuitkomsten

Rekenversie 5 bewaart het netto uitkeringsrendement, een percentielband die op
niet-overlappende vensters toetst en twee hernoemde velden van de modelverdeling.
Analyse toont het uitkeringsrendement met jaarperiode en grondslag en de modelzone per
opgeslagen gevoeligheid.

Gebouwd vanuit `785cad52f5498451b8a46b56c2bfcdfd83cd9275`. Het bevroren
[specbestand](../spec.md) had SHA-256
`305c84147e8be648dbd27bf86ed29eccd71765481dd7d68884f949f71acb8cea`.

## Resultaten en bewijs

| Resultaat | Uitvoering en waargenomen bewijs |
|---|---|
| 1 · Netto uitkeringsrendement | `decision.uitkeringsrendement` berekent dividend/P0 + (bruto inkoop − uitgifte)/beurswaarde. `uitgifte` heeft dezelfde velden als `inkoop`. In plaats van `bedrag` kan de analist `transacties` opgeven: emissie en aandelenbeloning tellen aantal × prijs, een kasbeloning telt nul. Een bedrag én transacties samen worden geweigerd, zodat elke transactie eenmaal telt. Bronnen moeten uiterlijk op de koersdatum van P0 beschikbaar zijn (eerder: de snapshotpeildatum). Beurswaarde vereist een bron en een peildatum gelijk aan die koersdatum. De run bewaart `dividend`, `inkoop`, `uitgifte`, `beurswaarde`, `netto_inkoop`, `netto_inkooprendement` en `totaal`. Bij een bruikbaar totaal staan ook `periode` en `grondslag` erbij. Ongelijke jaarperiode of gemengde grondslag maakt alleen de getroffen uitkomsten onbruikbaar, elk met status en reden. `test_netto_uitkeringsrendement` geeft bij P0 €100, dividend €3, inkoop €500 en beurswaarde €10.000 de volgende totalen: exact 0,07 bij twee geleverde aandelen à €50, exact 0,02 met netto −€100 bij een emissie van 12 à €50, en exact 0,08 bij een onderbouwde nul of een kasbeloning. `test_onbruikbare_uitkering_behoudt_deeluitkomsten` toetst per faalgeval welke uitkomsten bruikbaar blijven: ontbrekende uitgifte, afwijkende dividend- of uitgifteperiode, gemengde grondslagen, beurswaarde zonder bron of één dag te laat, en bedrag naast transacties. `test_inkoop_na_koersdatum_maakt_totaal_onbruikbaar` gebruikt P0 op 2 november en een snapshot op 4 november. Een inkoop die pas op 3 november is gepubliceerd, maakt inkoop, netto inkoop en totaal onbruikbaar. Dividend en uitgifte blijven bruikbaar. |
| 2 · Percentielband | `historical_distribution` bewaart `niet_overlappende_vensters` = ⌊jaren/H⌋ en berekent p10/p90 pas vanaf 30 vensters, over alle rollende vensters. Daaronder blijven beide leeg en noemt `limitation` het aantal. `test_percentielband_vereist_dertig_losse_vensters`: bij H = 3 geven 40 jaren 38 rollende en 13 losse vensters, lege percentielen en een reden met 13. Bij 90 jaren (negen keer +33,1%, verder 0%) geven 88 rollende vensters p10 = 0 en p90 = 0,03 (binnen 1e−12). Bij H = 1 openen 30 jaren de band en blijft die bij 29 jaren dicht. |
| 3 · Namen | `gewicht_verliesscenarios` vervangt `modelverlieskans` en `modelverdeling.gewogen_irr` vervangt `modelverdeling.mean`. `test_hernoemde_modelverdeling` toetst dat de oude sleutels ontbreken en de waarden gelijk blijven. |
| 4 · Analyse | De leesprojectie levert `uitkeringsrendement` en `gevoeligheden`. Bij v3 krijgen beide de status ‘niet in deze versie’. Analyse toont ‘Netto uitkeringsrendement’ (v5) met jaarperiode en grondslag, en ‘Bruto uitkeringsrendement’ (v4), telkens als percentage of als status met reden. Onder Modelzone staat de tabel ‘Modelzone per gevoeligheid’ met naam, gewogen IRR en modelzone. De markering ‘andere zone’ verschijnt alleen als beide zonelabels ingevuld zijn en verschillen. De OpenAPI-typen zijn opnieuw gegenereerd. In een browser is dit niet bekeken. Wel gaf de kernproef `proef_acceptatie.py` centraal KOPEN, ‘Hogere koopnorm’ HOUDEN en een gevoeligheid met status ‘geblokkeerd’ en de opgeslagen reden. |
| 5 · Versie | `CALCULATION_VERSION = 5`. `test_v4_run_blijft_leesbaar_en_herhaal_weigert` maakt een v4-run met de oude sleutels. GET leest die run, de rij blijft bytegelijk en `herhaal` geeft de versieweigering. `test_snapshotkeuze_en_ontbrekende_verwijzingen` herhaalt een v5-run met nul verschillen. |
| 6 · Bijlage A | [A.13](../../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles) bevat een tabel voor rekenversie 5. Daarin staan de drie regels met ‘Geldig · afwijking van skill’, reden, toepassingsgrens en tolerantie. |

**Meetbare acceptatie 3.** `vergelijk_v4_v5.py` rekent dezelfde v4-proefinvoer (H = 3) door met
de broncommit en met deze werkboom. Daarna vergelijkt het alle gedeelde paden binnen A.13. De
hernoemde waarden vergelijkt het onder hun nieuwe naam. Verschillen zitten alleen in
`calculation_version`, `uitkeringsrendement` en p10/p90/limitation van de historische reeks.

## Acceptatiescript

`scripts/verify-ahold-keten-live.sh --acceptatie` maakt na de profielrun een Ahold-run met
proefinvoer. Die run zet q op 0,1 procentpunt onder de centrale IRR en de houdgrens op q/2.
Hij heeft dividend, inkoop en uitgifte (aandelenbeloning en kasbeloning) en een beurswaarde
van P0 × 900. Er zijn twee gevoeligheden: ‘Hogere koopnorm’ (q boven de IRR) en
‘Financiering Tesco-overname’ (beslissende lacune). Het script toetst via HTTP het volgende:
versie 5, centrale zone KOPEN, het netto totaal tegen de proefinvoer binnen A.13, HOUDEN en
de blokkade met haar reden. Het meldt de run-URL en het percentage op schermprecisie.

`run` uit `verify-lib.sh` leest stdin uit `/dev/null`. Daardoor voerde de bestaande
profielcontrole (`must python3 - <<PY`) geen code uit. Beide controles staan nu in een
scratchbestand en worden met `expect` bevestigd.

Het script is live niet gedraaid. De bouwer- en controlefragmenten zijn wel lokaal gedraaid
op een kernrun (`proef_acceptatie.py`). Die proef gaf netto 6,71% en exit 0.

## Bestanden en controles

Gewijzigd: `backend/src/aimm/analytics/{api,decision,run_output}.py`,
`backend/src/aimm/application/analysis_read.py`,
`frontend/src/components/security-analyses.tsx`, `frontend/src/generated/`,
`project/aimm_mvp.md`, `scripts/verify-ahold-keten-live.sh` en `project/aimm_todo.md`. Tests
staan in `backend/tests/test_rekenregels_v5.py` (nieuw), `test_rekenregels_v4.py` (de
v4-uitkeringstest is vervangen), `test_analytics.py` en `test_runopslag_integration.py`.

| Opdracht | Uitkomst en log in `artifacts/r1-herstel/` |
|---|---|
| `cd backend && uv run --locked pytest -o addopts= -q tests/test_rekenregels_v5.py tests/test_rekenregels_v4.py tests/test_analytics.py` | Exit 0, 113 geslaagd. `pytest-kern.log` |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration` met vijf tests uit `test_runopslag_integration.py` (v4-run, vorige versies, analyses per effect, snapshotkeuze, dossierverwijdering) | Exit 0, 5 geslaagd. `pytest-postgres.log` |
| `cd backend && uv run --locked python ../artifacts/r1-herstel/vergelijk_v4_v5.py <broncommit-src>` | Exit 0, `GESLAAGD`. `vergelijk-v4-v5.log` |
| `proef_acceptatie.py` en `controle.py` (fragmenten uit het acceptatiescript) | Exit 0, netto 6,71%. |
| `sh scripts/check.sh` | Exit 0, `LAAG 1 GESLAAGD` (562 geslaagd, API-typen actueel). `check.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | Exit 0 |

Nog open: de volledige integratiesuite, de live acceptatie en een browsercontrole van
Analyse op 375 en 1280 px.
