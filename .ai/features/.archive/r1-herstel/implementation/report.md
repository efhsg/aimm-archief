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
| 6 · Bijlage A | [A.13](../../../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles) bevat een tabel voor rekenversie 5. Daarin staan de drie regels met ‘Geldig · afwijking van skill’, reden, toepassingsgrens en tolerantie. |

**Meetbare acceptatie 3.** `vergelijk_v4_v5.py` rekent dezelfde v4-proefinvoer (H = 3) door met
de broncommit en met deze werkboom. Daarna vergelijkt het alle gedeelde paden binnen A.13. De
hernoemde waarden vergelijkt het onder hun nieuwe naam. Verschillen zitten alleen in
`calculation_version`, `uitkeringsrendement` en p10/p90/limitation van de historische reeks.

## Herstel na review (R1-F1, R1-F2, R1-F5)

- **R1-F1 · jaarperiode.** `_brongebonden` weigert nu elke component waarvan `periode` geen
  jaarperiode `jjjj` is, met de reden ‘de periode moet een jaarperiode (jjjj) zijn’ (na R2-F1:
  `jjjj` of `FYjjjj`). Bij drie
  bedragen voor 2026-Q3 krijgen dividend, inkoop, uitgifte, netto inkoop, netto-inkooprendement
  en totaal elk een status en reden; de beurswaarde blijft bruikbaar. Is alleen het dividend
  een kwartaal, dan blijven inkoop, uitgifte, netto inkoop en netto-inkooprendement bruikbaar.
  Een onbruikbaar totaal draagt geen periode, dus Analyse toont geen kwartaal als jaarperiode.
  Bewijs: twee nieuwe gevallen in `test_onbruikbare_uitkering_behoudt_deeluitkomsten`.
- **R1-F2 · één transactie eenmaal.** Transacties mogen een `id` hebben. Regels met dezelfde
  `id` en dezelfde gegevens zijn één gedocumenteerde transactie en tellen eenmaal; dezelfde
  `id` met andere gegevens maakt de uitgifte onbruikbaar met reden. Regels zonder of met
  verschillende `id` blijven afzonderlijke transacties. Bewijs in `test_netto_uitkeringsrendement`:
  de dubbele proefregel (twee keer `L1`, 2 aandelen à €50) geeft uitgifte €100, netto inkoop
  €400 en exact 0,07; twee leveringen `L1` en `L2` van 1 aandeel à €50 geven ook €100 en 0,07.
  Het tegenstrijdige geval staat in `test_onbruikbare_uitkering_behoudt_deeluitkomsten`.
- **R1-F5 · HTTP-proef.** De controle in `verify-ahold-keten-live.sh` toetst per gevoeligheid
  de naam, een ingevulde IRR met status ‘bruikbaar’ zonder redenen, en de volledige modelzone
  (waarde, status en redenen): ‘Hogere koopnorm’ HOUDEN/bruikbaar, ‘Financiering
  Tesco-overname’ leeg/geblokkeerd met de financieringsreden. De bestaande eisen aan versie,
  centrale zone, uitgifte, netto totaal, periode, grondslag en schermuitvoer blijven staan.
  Bewijs (`controle-proef.log`): het controlefragment geeft exit 0 op de eerder opgeslagen
  run, exit 1 bij een HOUDEN-zone met status ‘geblokkeerd’ en exit 1 bij een ontbrekende IRR
  van de financieringsblokkade.

Op het oude checkpoint falen de vier nieuwe testgevallen (dubbele `L1`, kwartaal overal,
kwartaal bij dividend, tegenstrijdige `id`); met het herstel slagen ze.

## Herstel na review (R2-F1, R2-F2)

Beide fouten zijn vóór de wijziging vastgelegd met proefinvoer via `lees_document`
(`artifacts/r1-herstel/proef_r2.py`): P0 €100, dividend €3, bruto inkoop €500, beurswaarde
€10.000 en twee geleverde aandelen à €50.

| Geval | Vóór herstel (`proef-r2-voor.log`) | Na herstel (`proef-r2-na.log`) |
|---|---|---|
| Alle drie componenten `FY2025` | uitgifte leeg, totaal leeg, reden ‘Dividend: de periode moet een jaarperiode (jjjj) zijn.’ | uitgifte 100, netto inkoop 400, totaal 0.07, bruikbaar |
| Dezelfde levering met `id` 42 en 42.0 | uitgifte 200, netto inkoop 300, totaal 0.06 | uitgifte 100, netto inkoop 400, totaal 0.07, bruikbaar |
| `id` 42 en 42.0 met ander aantal (2 en 3) | uitgifte 250, totaal 0.055, bruikbaar | uitgifte leeg met reden ‘transactie 42.0 staat er met verschillende gegevens’, totaal leeg |
| Alle drie componenten `2026-Q3` | totaal leeg met reden | totaal leeg met reden ‘… (jjjj of FYjjjj) zijn.’ |

- **R2-F1 · boekjaarlabel.** `_brongebonden` accepteert als jaarperiode `jjjj` en `FYjjjj`.
  Kwartalen en andere labels blijven geweigerd met status en reden. Gelijkheid van de periode
  tussen componenten blijft een exacte labelvergelijking: `FY2025` naast `2025` geeft
  ‘Ongelijke jaarperiode’, omdat een boekjaar niet zonder bron gelijk is aan een kalenderjaar.
- **R2-F2 · numerieke ID.** Een eindige numerieke `id` (int of eindig Decimal uit
  `lees_document`) krijgt als sleutel haar getalswaarde (sinds R3-F1 als `Decimal`), zodat 42 en
  42.0 één transactie zijn. Tekst-ID's blijven als tekst vergeleken. Dezelfde ID met andere
  gegevens maakt de uitgifte onbruikbaar met reden; verschillende ID's (`L1`, `L2`) blijven
  afzonderlijke leveringen.
- **Bewijs.** `test_jaarlabel_en_numerieke_id_uit_json` leest drie gevallen via
  `lees_document`: FY2025 geeft exact 0,07 met periode `FY2025`; 42/42.0 geeft uitgifte 100,
  netto 400 en exact 0,07; 42/42.0 met ander aantal geeft status en reden. Op checkpoint
  `eb249bc` falen alle drie (`pytest-r2-voor.log`); na herstel slagen ze. Het kwartaalgeval en
  de leveringen `L1`/`L2` in de bestaande tests slagen ongewijzigd.

De HTTP-controle in `verify-ahold-keten-live.sh` en de spec zijn niet gewijzigd.

## Herstel na review (R3-F1)

De R2-reparatie zette een numerieke `id` om naar haar getalstekst. Daardoor kregen het
JSON-getal 42.0 en de tekst-ID "42" dezelfde sleutel. Nu bewaart de sleutel het type: een
numerieke ID wordt een `Decimal` (42 en 42.0 zijn gelijk), een tekst-ID blijft `str`. Een
`Decimal` en een `str` zijn nooit gelijk.

Proef via `lees_document` (`test_jaarlabel_en_numerieke_id_uit_json`), invoer als hierboven:

| Geval | Vóór herstel, checkpoint `547841b` (`pytest-r3-voor.log`) | Na herstel (`pytest-r3-na.log`) |
|---|---|---|
| `id` 42 en 42.0, beide 2 aandelen à €50 | uitgifte 100, netto inkoop 400, totaal 0.07 (geslaagd) | idem (geslaagd) |
| `id` 42 en 42.0 met aantal 2 en 3 | uitgifte leeg met reden ‘transactie 42.0 staat er met verschillende gegevens’ (geslaagd) | idem (geslaagd) |
| `id` 42.0 en "42", elk 1 aandeel à €50 | uitgifte leeg als tegenstrijdig, totaal leeg (gefaald, `KeyError: 'bedrag'`) | uitgifte 100, netto inkoop 400, totaal exact 0.07, bruikbaar (geslaagd) |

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
| `cd backend && uv run --locked pytest -o addopts= -q tests/test_rekenregels_v5.py tests/test_rekenregels_v4.py tests/test_analytics.py` (na herstel) | Exit 0, 118 geslaagd. `pytest-kern.log` |
| `python3 artifacts/r1-herstel/controle.py <run>` op de opgeslagen run en twee gewijzigde kopieën (na herstel) | Exit 0, 1 en 1. `controle-proef.log` |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration` met vijf tests uit `test_runopslag_integration.py` (v4-run, vorige versies, analyses per effect, snapshotkeuze, dossierverwijdering) | Exit 0, 5 geslaagd. `pytest-postgres.log` |
| `cd backend && uv run --locked python ../artifacts/r1-herstel/vergelijk_v4_v5.py <broncommit-src>` | Exit 0, `GESLAAGD`. `vergelijk-v4-v5.log` |
| `proef_acceptatie.py` en `controle.py` (fragmenten uit het acceptatiescript) | Exit 0, netto 6,71%. |
| `sh scripts/check.sh` (na herstel) | Exit 0, `LAAG 1 GESLAAGD` (567 geslaagd, API-typen actueel). `check.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | Exit 0 |
| `cd backend && uv run --locked python ../artifacts/r1-herstel/proef_r2.py` vóór en na R2-herstel | Exit 0 beide; zie tabel hierboven. `proef-r2-voor.log`, `proef-r2-na.log` |
| `cd backend && uv run --locked pytest -o addopts= -q tests/test_rekenregels_v5.py tests/test_rekenregels_v4.py tests/test_analytics.py` (na R2-herstel) | Exit 0, 121 geslaagd. `pytest-kern-r2.log` |
| Dezelfde nieuwe test (`-k json`) met `decision.py` van `eb249bc` | 3 gefaald. `pytest-r2-voor.log` |
| `sh scripts/check.sh` (na R2-herstel) | Exit 0, `LAAG 1 GESLAAGD` (570 geslaagd). `check-r2.log` |
| `cd backend && uv run --locked pytest -o addopts= -q tests/test_rekenregels_v5.py -k json` vóór R3-herstel (op `547841b` plus nieuwe proef) | 1 gefaald, 3 geslaagd. `pytest-r3-voor.log` |
| Dezelfde opdracht na R3-herstel | Exit 0, 4 geslaagd. `pytest-r3-na.log` |
| `cd backend && uv run --locked pytest -o addopts= -q tests/test_rekenregels_v5.py tests/test_rekenregels_v4.py tests/test_analytics.py` (na R3-herstel) | Exit 0, 122 geslaagd. `pytest-kern-r3.log` |
| `sh scripts/check.sh` (na R3-herstel) | Exit 0, `LAAG 1 GESLAAGD` (571 geslaagd). `check-r3.log` |

De integratietests en `vergelijk_v4_v5.py` zijn na het herstel niet opnieuw gedraaid; het
herstel raakt alleen de uitgifte- en periodecontrole van rekenversie 5.

Nog open: de volledige integratiesuite, de live acceptatie en een browsercontrole van
Analyse op 375 en 1280 px.

<!-- promptmanager-loop-run-trace run=202 -->
## Runspoor looprun #202

Dit runspoor vat het opgeslagen bewijs van looprun #202 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 202
- Keten: `Implementation loop`
- Branch: `delivery/run-202-r1-herstel` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `a411330db659`, spec `305c84147e8b`

### Release

- Releasecommit: `a8aab89137e3`
- Mergecommit: `2a0491bba33b`
- Gedeployde commit: `2a0491bba33b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `a411330db659`, spec `305c84147e8b`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `a411330db659`, spec `305c84147e8b`
- Eerdere controlerondes: 3

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `827706d5a105`, spec `305c84147e8b`, bevindingen: 5
  - hoog: Resultaat 1 vereist een jaarperiode, maar met drie gerealiseerde bedragen voor 2026-Q3 slaat de berekening 0,07 als bruikbaar totaal op en toont Analyse het kwartaal als jaarperiode.
  - hoog: Dezelfde gedocumenteerde levering van twee aandelen à €50 wordt bij twee regels met dezelfde transactie-ID dubbel geteld, waardoor het totaal van acceptatie 1 op 0,06 uitkomt waar de specificatie exact 0,07 vereist.
  - hoog: Voor een EUR-aandeel met een handmatig vastgelegde P0 van €100 levert de geldige proefinvoer van acceptatie 1 een leeg totaal op, doordat de ondersteunde handmatige koersinvoer nooit een valuta doorgeeft.
  - hoog: De vervangende v5-tests laten bestaande controles voor een ontbrekende grondslag, een negatief dividend, USD-inkoop bij een EUR-koers en een beurswaarde van nul vervallen, terwijl Resultaat 1 voor onbruikbare invoer een status en reden blijft vereisen.
  - hoog: De HTTP-acceptatiecontrole slaagt ook als de HOUDEN-gevoeligheid de status ‘geblokkeerd’ met een financieringsreden heeft en de IRR van de tweede gevoeligheid ontbreekt, terwijl de acceptatietest beide gevoeligheden met hun status en reden moet toetsen.
  - Tegelijk met de controles (item #2981): controles green in 208 s, review in 193 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `0674a1d5995f`, spec `305c84147e8b`, bevindingen: 2
  - hoog: Resultaat 1 (specregels 18–21) vereist dezelfde jaarperiode, maar de nieuwe formaatcontrole weigert het in R1 gebruikte boekjaarlabel FY2025 en geeft bij de proefinvoer met alle drie de componenten op FY2025 een leeg totaal waar acceptatie 1 exact 0,07 vereist.
  - hoog: Dezelfde levering van twee aandelen à €50 telt met de numeriek gelijke JSON-ID’s 42 en 42.0 dubbel, waardoor het totaal 0,06 wordt terwijl Resultaat 1 en acceptatie 1 vereisen dat de levering eenmaal telt en exact 0,07 oplevert.
  - Tegelijk met de controles (item #2988): controles green in 208 s, review in 97 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `3924f3be56b1`, spec `305c84147e8b`, bevindingen: 1
  - hoog: De reparatie geeft het JSON-getal 42.0 en de tekst-ID "42" dezelfde sleutel, waardoor twee afzonderlijke leveringen van elk één aandeel à €50 als tegenstrijdig worden afgewezen en het totaal leeg blijft, terwijl Resultaat 1 (specregels 13–15) beide transacties eenmaal telt en acceptatie 1 (regels 4…
  - Tegelijk met de controles (item #2995): controles green in 197 s, review in 65 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `a411330db659`, spec `305c84147e8b`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3002): controles green in 193 s, review in 32 s

### Acceptatieproeven

- Versie `a8aab89137e3`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-26 00:50:37: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
