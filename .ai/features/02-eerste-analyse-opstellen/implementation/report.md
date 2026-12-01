# Bouwverslag — Eerste analyse opstellen

Uitgevoerd op 1 december 2026 in de gebonden runworktree, vanaf
`14945ad8c900bf093cfc85a06ba3d71afd91be0c`.
De [spec](../spec.md) bleef ongewijzigd: SHA-256
`f767bd06cff520aec62d3516f7a9cce1ae8c45a1d6fb7cdf02b939db8d67ecd3`.

## Resultaat en bewijs per eis

| Eis | Waarom zij nu geldt | Uitgevoerd bewijs |
|---|---|---|
| Starten vanuit het nieuwste snapshot | De nieuwe POST bewaart een opdracht met snapshot-ID en starttijd en antwoordt 202. De statuslezing levert het nieuwste snapshot, ook zonder eerder opgeslagen run. De knop verschijnt zodra dat snapshot er is. Zonder toegang geeft alleen deze POST de gevraagde 403; de bestaande routes behouden hun toegangsgedrag. | `test_nieuwste_snapshot_en_geen_actualiteitspoort`, `test_api_toegang_opslag_en_herstel`, de bestaande algemene HTTP-toegangstest en de browserproef. |
| Generiek opstellen | De bestaande headless JSON-provider uit `AIMM_AI_PROVIDER` ontvangt snapshot, beslisprofiel, rekencontract als aannamevorm, documentnamen en beschikbare aanbevelingspassages. Het JSON-aannamebestand komt als string in `aannames_json` terug. De prompt vraagt vier gewogen scenario’s, methode- en scenarioredenen en bronvermelding uitsluitend bij de maximaal drie dragende aannames en de gewichten. P0 en openingsaandelen moeten snapshotverwijzingen zijn; markt en normen komen via het bestaande analysepad uit snapshot en profiel. Er is geen bedrijfsspecifieke productinvoer of voorbeeldbestand. | De eenheidstests gebruiken de echte rekenkern voor vier scenario’s, H=N=5. `test_uitvoer_behoudt_snapshot_en_gemotiveerde_scenarios` weigert afwijkende koers/aandelen, ongemotiveerde methode/scenario/gewicht en eigen marktinvoer. De contexttest controleert aannamevorm, profiel en passages; ook zonder passages werkt de opdracht. |
| Valideren en maximaal twee keer herstellen | Iedere levering gaat door `use_cases.analyse_run`. Alle teruggegeven weigeringen en de vorige uitvoer staan in de volgende vraag. Er zijn maximaal drie leveringen. Drie weigeringen bewaren de laatste reden, zonder run. Een providerfout beëindigt de opdracht. | `test_een_run_of_laatste_weigering_zonder_run[0/2/3]` en de overeenkomstige API-tests. |
| Status, opnieuw opstellen en run tonen | Analyse leest de bewaarde status terug, pollt tijdens bezig en toont starttijd. Na mislukken volgen reden en Opnieuw opstellen; na slagen opent de run. Het leescontract en het scherm ontsluiten de opgeslagen redenen met hun bestaande aannamepaden. | De echte browserketen: klik → bezig → herladen → drie weigeringen → mislukt met beide redenen → Opnieuw opstellen → twee weigeringen → één run met vier scenario’s, gewichten en redenen. Geen paginafouten. |
| Transactiegrens en bestaande paden | De AI draait na het sluiten van de leestransactie. Run en geslaagde opdrachtstatus worden samen opgeslagen, met hergebruik van `analyse_run` binnen die opslagtransactie. Een mislukte opslag draait de run terug. Het snapshot wordt niet aangepast. | De testprovider controleert dat er geen open transactie is; `test_opslagfout_rolt_run_terug` gebruikt PostgreSQL en applicatierechten. De bestaande marktinvoer-, aanbevelingsopdracht- en nieuwe-analysetests slagen mee, inclusief herhaling. |

## Gewijzigde bestanden

Paden hieronder zijn relatief aan de worktreeroot.

- Nieuwe uitvoering en contracten: `backend/src/aimm/application/eerste_analyse.py`,
  `eerste_analyse_contracts.py`, `eerste_analyse_prompt.py` en
  `adapters/eerste_analyses.py`.
- Samenstelling en API: `backend/src/aimm/application/bootstrap.py`, `use_cases.py`,
  `http.py` en `analysis_read.py`.
- Opslag: `backend/migrations/versions/0035_eerste_analyse.py`; nagelezen,
  met cascade bij het verwijderen van aandeel, snapshot of bijbehorende run.
- Scherm en transport: `frontend/src/components/security-analyses.tsx`,
  `frontend/src/lib/api-client.ts`; `frontend/src/generated/api.ts` en `openapi.json`
  zijn opnieuw gegenereerd uit OpenAPI.
- Tests: `backend/tests/test_eerste_analyse.py`, `test_eerste_analyse_integration.py`
  en `test_http.py`. De bestaande algemene toegangstest verwacht uitsluitend voor
  de nieuwe POST 403; alle bestaande verwachtingen blijven staan.
- `scripts/verify-ahold-keten-live.sh` kent nu `eersteanalyse`, afhankelijk van
  `marktbegrippen`, en controleert dat een snapshot bestaat en de analyselijst leeg is.
- Dit verslag en de ene voortgangsregel in `project/aimm_todo.md`.

## Uitvoering

Alle onderstaande eindresultaten hebben exitstatus 0, behalve de expliciet genoemde
weigering van het verify-script. Logs staan onder
[`artifacts/eerste-analyse/`](../../../../artifacts/eerste-analyse/).

| Controle | Commando vanuit de root, tenzij anders vermeld | Resultaat en log |
|---|---|---|
| Eenheid en bestaande toegang | In `backend`: `uv run --locked pytest tests/test_eerste_analyse.py tests/test_marktinvoer.py tests/test_aanbevelingsopdracht.py tests/test_auth.py tests/test_http.py -q` | 87 geslaagd; `unit-final.log`. |
| PostgreSQL eindversie | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_eerste_analyse_integration.py` | 4 geslaagd; `integration-final.log`. |
| PostgreSQL bestaande opdrachten | Zelfde gerichte Docker-aanroep met `tests/test_eerste_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py tests/test_nieuwe_analyse_integration.py` | 15 geslaagd; `integration-regressie.log`. |
| PostgreSQL marktinvoer | Zelfde gerichte Docker-aanroep met `tests/test_eerste_analyse_integration.py tests/test_marktinvoer_integration.py` | 5 geslaagd; `integration.log`. |
| Nieuwe browserketen met echte API en PostgreSQL | `docker compose --profile tools run --rm -T --no-deps e2e node --input-type=module - < artifacts/eerste-analyse/browser.mjs` | Vier geslaagde ketenstappen; `browser.log`. De tijdelijke API gebruikt de testprovider, wacht buiten de transactie en logt zes leveringen in `browser-api.log`. Daarna gestopt. |
| Bestaande browserketens | Zelfde e2e-aanroep met `< scripts/invoerbehoud.mjs` | Acht bestaande proeven geslaagd; `invoerbehoud-browser.log`. |
| Python-formattering en lint | In `backend`: `uv run --locked ruff format --check` en `uv run --locked ruff check` op de twaalf gewijzigde Python-bestanden | `format.log`, `lint.log`. |
| Python-typen | In `backend`: `uv run --locked mypy src tests/test_eerste_analyse.py tests/test_eerste_analyse_integration.py tests/test_http.py migrations/versions/0035_eerste_analyse.py` | 96 bestanden zonder typefouten; `types.log`. |
| Modulegrenzen | In `backend`: `uv run --locked lint-imports` | 15 contracten intact; `imports.log`. |
| Frontend | In `frontend`: `pnpm exec tsc --noEmit`; `pnpm exec eslint src/components/security-analyses.tsx src/lib/api-client.ts` | `tsc.log`, `eslint.log`. |
| Frontendbuild | `docker compose --profile tools build web e2e`, daarna gerichte herbouw van `web` voor de toegevoegde redenen | Build geslaagd; `web-build.log`. |
| API-generatie en drift | `sh scripts/api-types.sh`; `sh scripts/api-types.sh --check` | Gegenereerd en actueel; `api-types.log`, `api-types-check.log`. |
| Selectie en shell | `sh scripts/verify-select.sh`; `sh scripts/verify-select.sh --check`; `sh -n scripts/verify-ahold-keten-live.sh`; `git diff --check` | Selectie in `selection.log`; koppeling, shellsyntax en witruimte zonder fouten. |

## Grenzen van dit bewijs

`sh scripts/check.sh` en de volledige integratiesuite zijn in deze bouwstap niet
gedraaid, conform de opdracht om de volledige runs over te laten en zelf gericht te toetsen.

`sh scripts/verify-invoerbehoud.sh` eindigde met exit 1 vóór de proeven: het script
eist een gecommitte werkboom. Zie `invoerbehoud.log`. Daarom is zijn ongewijzigde
browserprogramma rechtstreeks uitgevoerd tegen de gebouwde worktreeversie; dat
programma slaagde met exit 0.

Een echte AI-provider en de live leveranciersketen zijn hier niet aangeroepen.
De financiële inhoudelijke kwaliteit van echte AI-aannames is met de testprovider
niet vastgesteld. De stap `eersteanalyse` in het live-script is alleen syntactisch
gecontroleerd; de browserketen hierboven gebruikt synthetische snapshotwaarden.

Het in de rol genoemde `project/aimm_development_standards.md` bestaat niet in deze
worktree. De geldige coderegels uit `CLAUDE.md` en `.claude/rules/` zijn gevolgd.

## Herstel R1-F1, R1-F2 en R1-F3 — 1 december 2026

Deze gerichte Build herstelt de drie reviewbevindingen samen. De geaccepteerde spec
is opnieuw gehasht en bleef ongewijzigd. Het onderstaande bewijs is in deze Build
uitgevoerd; de eerdere uitvoeringsregels hierboven zijn historisch.

| Bevinding / eis | Herstel en waarom het werkt | Bewijs | Gewijzigde bestanden |
|---|---|---|---|
| R1-F1 / acceptatietest eigenaar | Alleen bij `--acceptatie` zet `eersteanalyse`, na de bestaande controles met afgesloten leverancierstoegang, dezelfde Claude-provider en bestaande login terug en maakt zij de API opnieuw aan. De bestaande controle op snapshot zonder analyse blijft het eindpunt. EODHD blijft afwezig. Het script start geen analyse voor Erwin. | Het configuratieharnas voert de echte functies `sluit_toegang` en `stap_eersteanalyse` uit. Het toetst volgorde, provider, login, recreatieargumenten en klaarzetten. De Python-controle draait met de echte Compose-configuratie in een eenmalige API-container: Claude-login aanwezig, EODHD afwezig. Buiten acceptatie blijft alle toegang afgesloten. | `scripts/verify-ahold-keten-live.sh` |
| R1-F2 / resultaat 4 | Het API-opstartpatroon van figure-runs is gevolgd: een processtartgrens, herstel in een korte transactie, en herhaling bij statuslezing/start als de opstartcontrole mislukte. Alleen `bezig` van vóór de processtart wordt `mislukt`, met een begrijpelijke herstartreden en verwijzing naar Opnieuw opstellen. Nieuwe opdrachten en afgeronde runs blijven behouden. De grens vervalt pas na commit. | `test_onderbroken_opdracht_na_herstart_opnieuw_een_run[False/True]`: POST committe zonder achtergrondtaak; een nieuwe Runtime/API sluit de opdracht af zonder modelbeurt of run. Opnieuw starten geeft 202, een nieuw opdracht-ID en precies één run op hetzelfde snapshot, die ook herhaalbaar is. Tweede start geeft 422; volgende API-herstart behoudt de geslaagde opdracht. De True-variant bewijst rollback van een mislukte hersteltransactie en herstel bij het volgende verzoek. Een opdracht van het nieuwe proces blijft bezig. | `backend/src/aimm/application/eerste_analyse.py`, `eerste_analyse_contracts.py`, `adapters/eerste_analyses.py`, `bootstrap.py`, `http.py`; `backend/tests/test_eerste_analyse_integration.py` |
| R1-F3 / resultaat 2 en beoordeelbare acceptatie | De bestaande testprovider motiveert nu één herkenbare dragende aanname: stabiele EBIT-marge door kostenbeheersing, met Proefrapport en passage 1. De API-proef zoekt de volledige reden bij het precieze aannamepad basis / ebitmarge / 2026. Daardoor volstaan alleen een scenario- of gewichtsreden niet meer als bewijs. | `test_api_toegang_opslag_en_herstel[0/2]` leest de reden terug uit `aannameredenen` op de opgeslagen run. De uitgebreide bestaande browserproef controleert hetzelfde API-pad, precies één run en zichtbaarheid van de volledige dragende reden met document en vindplaats. | `backend/tests/test_eerste_analyse.py`, `backend/tests/test_eerste_analyse_integration.py`; proefprogramma's onder `artifacts/eerste-analyse-r1/` |

Ook dit verslag en de bestaande voortgangsregel in `project/aimm_todo.md` zijn
bijgewerkt. Geen migratie, frontendwijziging of contractwijziging van de publieke
HTTP-API was nodig; de gegenereerde frontendtypen zijn actueel.

### Uitgevoerde controles

Alle eindcontroles hieronder hebben exitstatus 0. Logs en proefprogramma's staan
onder [`artifacts/eerste-analyse-r1/`](../../../../artifacts/eerste-analyse-r1/).

| Controle | Commando | Waargenomen resultaat / log |
|---|---|---|
| Eenheid en bestaande toegang | Vanuit `backend`: `uv run --locked pytest tests/test_eerste_analyse.py tests/test_marktinvoer.py tests/test_aanbevelingsopdracht.py tests/test_auth.py tests/test_http.py -q` | 87 geslaagd; `unit.log`. |
| API, herstart en bestaande echte opslagpaden | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_eerste_analyse_integration.py tests/test_aanbevelingsopdracht_integration.py tests/test_nieuwe_analyse_integration.py tests/test_marktinvoer_integration.py tests/test_documentcijfers_integration.py::test_lease_definitie_na_een_herstart_blokkeren_open_runs_niet` | 19 geslaagd; `integration.log`. Inclusief bestaand figure-runherstel, aanbevelingsopdracht, nieuwe analyse, marktinvoer en rollback zonder run bij opslagfout. |
| Acceptatieconfiguratie | `python3 artifacts/eerste-analyse-r1/acceptatie-config.py` | Twee geslaagde paden; `acceptatie-config.log`. Harnas onderschept `dc up` en `call_api`; de omgevingscontrole gebruikt echt `docker compose run` met dezelfde gefilterde env als de live-proef. Geen leverancier- of modelaanroep. |
| Browser met echte API en PostgreSQL, testprovider | `docker compose --profile tools run --rm -T --no-deps e2e node --input-type=module - < artifacts/eerste-analyse-r1/browser.mjs` | Vijf geslaagde ketenstappen, geen paginafouten; `browser.log`. Knop → bezig → herladen → drie weigeringen → mislukt → opnieuw → twee weigeringen → één run, inclusief dragende aanname. |
| Tijdelijke browser-API | `docker compose run -d --rm --name eerste-analyse-r1-api -e FIRST_WEB_ORIGIN test python -c "$(cat artifacts/eerste-analyse-r1/browser-api.py)"` | API op de aparte testdatabase; zes modelleveringen in `browser-api.log`. Browserrequests zijn naar deze container geleid; de acceptatie-API en haar gegevens zijn niet gewijzigd. Container na afloop gestopt met `docker stop eerste-analyse-r1-api`; `browser-stop.log`. |
| Python-formaat en lint | Vanuit `backend`: `uv run --locked ruff format --check` en `uv run --locked ruff check`, met de zeven gewijzigde Python-paden hierboven als argumenten | Geslaagd; `format.log`, `lint.log`. |
| Python-typen en modulegrenzen | Vanuit `backend`: `uv run --locked mypy src tests/test_eerste_analyse.py tests/test_eerste_analyse_integration.py`; `uv run --locked lint-imports` | 94 bestanden zonder typefouten; 15 contracten intact; `types.log`, `imports.log`. |
| API-typen | `sh scripts/api-types.sh --check` | Actueel; `api-types.log`. |
| Shell, selectie, witruimte en spec | `sh -n scripts/verify-ahold-keten-live.sh`; `sh scripts/verify-select.sh`; `sh scripts/verify-select.sh --check`; `git diff --check`; `sha256sum .ai/features/02-eerste-analyse-opstellen/spec.md` | Geslaagd; `shell.log`, `selection.log`, `selection-check.log`, `diff-check.log`, `spec-sha256.log`. Spec-SHA blijft `f767bd06cff520aec62d3516f7a9cce1ae8c45a1d6fb7cdf02b939db8d67ecd3`. |

De eerste integratieronde vond vier fouten in de nieuwe proefopzet: twee
verwachtingen gebruikten jaarindex 1 in plaats van kalenderjaar 2026, en twee
herstartgevallen probeerden hetzelfde proef-ISIN tweemaal aan te maken. Het
aannamepad is naar het bestaande API-contract gecorrigeerd en het tweede proefgeval
gebruikt ASML. Die eerste ronde staat in `integration-initial.log`; de eindronde
hierboven slaagt zonder bestaande verwachtingen te versoepelen.

### Overdracht en grenzen

`sh scripts/check.sh`, de volledige integratiesuite en de volledige live-acceptatie
zijn conform de Build-opdracht aan de server overgelaten. De selector noemt ook
`verify-invoerbehoud.sh` door eerdere wijzigingen op deze branch; die bestanden
zijn in dit herstel niet gewijzigd. De relevante bestaande opslagketens en de
eerste-analysebrowserketen zijn hierboven gericht opnieuw uitgevoerd.

De configuratieproef bewijst de beschikbaarheid van de bestaande login, niet een
nieuwe live-modelbeurt of de financiële kwaliteit van Ahold-aannames. De bronreden
in de testprovider is synthetisch. Erwin start en beoordeelt de echte Ahold-analyse
zelf na de serveracceptatievoorbereiding. Onafhankelijke herreview gebeurt door
de reviewer met `/review-changes`. Er is niet gemerged, gepusht of gedeployd.

## Herstel P1-F1 — dividendschaal in eerste analyse

Deze bouwronde betreft alleen P1-F1. De geaccepteerde spec is ongewijzigd
(SHA-256 `f767bd06cff520aec62d3516f7a9cce1ae8c45a1d6fb7cdf02b939db8d67ecd3`).
De onderstaande proeven zijn in deze ronde uitgevoerd; eerder bewijs hierboven
blijft historisch.

### Herleiding uit de opgeslagen Ahold-run

Alleen gelezen uit de acceptatiedatabase van deze gebonden worktree:
run `ef769831-6b0d-4f0e-b389-6c69668f26d5`, snapshot
`5fcd5bda-098e-4acb-a0fc-0bf5846580a8`. Er is niets aan die run of dat snapshot
gewijzigd. De run en snapshotinvoer zijn voor het leesbewijs geëxporteerd naar
`artifacts/eerste-analyse-p1/opgeslagen-run.json` en `snapshotinvoer.json`.

De veroorzakende post is `scenarios[basis].jaren[1].dividendvloer`:
**1.000.000.000**, zonder reden of eenheid. Datzelfde getal staat in alle twintig
scenariojaarcombinaties. `projection.py` rekent overeenkomstig het bestaande model:

```text
gewoon_dividend = max(dividendvloer × aandelen op jaarultimo,
                     payout × max(cash_fcfe, 0))
```

De gegenereerde aanname blijft na oplossing exact 1.000.000.000. De
snapshotverwijzingen lossen correct op: omzet EUR 92.352.000.000, cash
EUR 3.547.000.000, bruto schuld EUR 18.403.000.000 en 881.000.000 aandelen.
Er zijn in Basis jaar 1 geen aandelenmutaties. De exacte brug is:

```text
Dividendvloer × aandelen = 1.000.000.000 × 881.000.000
                         = EUR 881.000.000.000.000.000
Cash FCFE                = 3.347.127.988 + 500.000.000 − 2.100.000.000
                         = EUR 1.747.127.988
Beschikbaar vóór dividend = 3.547.000.000 + 1.747.127.988
                          = EUR 5.294.127.988
Eindcash                  = 5.294.127.988 − 881.000.000.000.000.000
                          = EUR −880.999.994.705.872.012
```

Dit is exact het door de server gemelde financieringstekort. Het snapshot bevat
`betaald_dividend` voor FY2025 van EUR 1.070.000.000 met eenheid `bedrag`.
De AI-vloer van EUR 1 miljard ligt op die totaalschaal, terwijl de kern een bedrag
per gewoon aandeel verwacht. Dit ondersteunt de conclusie dat de AI een
totaaldividend bedoelde. De precieze ontlening aan die snapshotpost is niet bewezen:
de AI gaf bij de dividendvloer geen reden. De EBIT-bronreden op p. 6 verklaart
niet deze vermenigvuldigingsfout. Er was geen conversiefout in de snapshotoplossing.

Het leesbewijs herberekent de volledige oorspronkelijke run en controleert dat
**alle opgeloste rekenwaarden én de volledige uitvoer exact gelijk** zijn aan de
opgeslagen versie. Daarna weigert de nieuwe AI-ingang de oorspronkelijke uitvoer
op alle twintig dividendvloeren. Een gecontroleerde tegenproef verandert uitsluitend
de vloeren naar `totaal / aandelen op jaarultimo`, circa EUR 1,135074 per aandeel.
De enorme financieringstekorten verdwijnen, het negatieve scenario behoudt zijn
buffertekort en de gewogen IRR wordt circa 2,19% (`conditioneel`). Dit is een
narekening om de oorzaak te isoleren, geen nieuwe AI-analyse of nieuwe broneis.

### Herstel, eisen en regressiebewijs

| Eis binnen P1-F1 | Waarom zij nu geldt | Gerichte regressie |
|---|---|---|
| Eenheden expliciet bij de AI-invoer | De prompt benoemt bedragen op schaal 1, aandelen in stuks, prijzen per aandeel en ratio's als fracties. De aangeleverde aannamevorm vraagt elke dividendvloer als `{"waarde": getal, "eenheid": "bedrag_per_aandeel"}`, eventueel met reden, en noemt de vermenigvuldiging met jaarultimo-aandelen. | De geldige testprovider levert deze vorm voor vier scenario's, vijf jaren en zes buffermomenten. De bestaande geslaagde eerste-analysetests doorlopen de nieuwe ingang. |
| De vastgestelde verkeerde schaal wordt geen geslaagde eerste run | Alleen binnen het bestaande eerste-analysepad toetst `_aannames` de eenheid en vertaalt daarna naar het bestaande runcontract. Een onbenoemd getal of eenheid `bedrag` geeft alle betreffende jaarpaden terug via de bestaande herstelbeurten. Drie weigeringen geven mislukt zonder run; twee weigeringen gevolgd door correcte invoer geven precies één run. Er is geen drempel op de grootte van dividend of tekort toegevoegd. | `test_totaaldividend_wordt_geen_geslaagde_eerste_analyse[False/True-None/bedrag]`; `test_dividendschaal_via_api_en_opslag[fout/herstel]`. De twee regressies met de oorspronkelijke onbenoemde vorm falen op de oude invoercontrole, zelfs met de nieuwe prompt: zij krijgt maar één beurt en laat de invoer door. |
| Correcte bedragen en een werkelijk financieringstekort blijven zichtbaar | De kern en liquiditeitsregels zijn ongewijzigd. Met EUR 1,20 per aandeel is het gewone dividend EUR 1.057.200.000; FCFE EUR 1.747.127.988, extra dividend EUR 736.927.988 en eindcash EUR 3,5 miljard. Met expliciet EUR 7 per aandeel is het gewone dividend EUR 6.167.000.000 en het echte tekort EUR 872.872.012. Die run slaagt als opdracht en houdt zijn financiële blokkade en tekortreden. | `test_geldig_financieringstekort_blijft_zichtbaar`; `test_dividendschaal_via_api_en_opslag[tekort]` bewijst het bedrag in opslag én in de gelezen API-respons. Bronredenen blijven behouden. |
| Bestaande paden en snapshots behouden | De eenheidsvertaling raakt uitsluitend AI-invoer voor de eerste analyse. Geen wijziging aan `projection.py`, publieke rekencontracten, CLI, opslagformaat of HTTP-contract. De AI-beurt blijft buiten de transactie; opslag blijft via `analyse_run`. | De bestaande eerste-analyse-, marktinvoer- en aanbevelingsopdrachttests slagen. De API-proeven controleren ongewijzigd snapshot en herhaalbaarheid. De echte opgeslagen Ahold-run rekent exact hetzelfde. |

### Gewijzigde bestanden

- `backend/src/aimm/application/eerste_analyse_prompt.py`: expliciete eenheden,
  formule en de bijbehorende dividendvorm in het AI-schema.
- `backend/src/aimm/application/eerste_analyse.py`: toetsing en vertaling van die
  vorm, met behoud van een eventuele reden en de bestaande herstelroute.
- `backend/tests/test_eerste_analyse.py`: geldige testprovider en gerichte
  regressies op bedrijfsschaal, zonder bedrijfsspecifieke productinvoer.
- `backend/tests/test_eerste_analyse_integration.py`: drie API-/PostgreSQL-ketens
  voor weigering, herstel en behoud van een werkelijk tekort.
- Dit verslag en de bestaande voortgangsregel in `project/aimm_todo.md`.

### Uitgevoerde controles

Logs en het leesproefprogramma staan onder
[`artifacts/eerste-analyse-p1/`](../../../../artifacts/eerste-analyse-p1/).
Alle eindcontroles slagen; de opzettelijke tegenproef vóór herstel faalt zoals bedoeld.

| Controle | Commando vanuit de root, tenzij anders vermeld | Resultaat / log |
|---|---|---|
| Oude invoercontrole | De HEAD-versie van alleen `eerste_analyse.py` tijdelijk teruggezet, met gegarandeerd herstel in `finally`; in `backend`: `uv run --locked pytest tests/test_eerste_analyse.py -q -k 'totaaldividend and None'` | Exit 1: beide nieuwe regressies falen; `regressie-voor-herstel.log`. |
| Eenheid en bestaande paden | In `backend`: `uv run --locked pytest tests/test_eerste_analyse.py tests/test_marktinvoer.py tests/test_aanbevelingsopdracht.py -q` | Exit 0: 82 geslaagd; `unit.log`. |
| API en echte opslag | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_eerste_analyse_integration.py` | Exit 0: 9 geslaagd; `integration.log`. Inclusief drie nieuwe proeven en de bestaande toegang, herstart en rollback. |
| Volledige opgeslagen Ahold-invoer | `uv run --locked --project backend python artifacts/eerste-analyse-p1/herleiding.py` | Exit 0: exacte herhaling, twintig weigeringen en geïsoleerde schaaltegenproef; `herleiding.log`. De opslag van deze leesproef is een testdouble; er is geen echte run toegevoegd. |
| Formaat, lint en typen | In `backend`: `uv run --locked ruff format --check`, `uv run --locked ruff check` en `uv run --locked mypy`, ieder met de vier gewijzigde Python-paden hierboven | Geslaagd: vier bestanden; `format.log`, `lint.log`, `types.log`. |
| Importgrenzen | In `backend`: `uv run --locked lint-imports` | Geslaagd: 15 contracten intact; `imports.log`. |
| API-typen | `sh scripts/api-types.sh --check` | Exit 0: actueel; `api-types.log`. |
| Selectie, koppeling, witruimte en spec | `sh scripts/verify-select.sh`; `sh scripts/verify-select.sh --check`; `git diff --check`; `sha256sum .ai/features/02-eerste-analyse-opstellen/spec.md` | Geslaagd; `selection.log`, `selection-check.log`, `diff-check.log`, `spec-sha256.log`. |

### Grenzen en overdracht

De eenheidstoets voorkomt de vastgestelde onbenoemde totaalinvoer en expliciet
als totaal aangeduide invoer. Zij kan niet vaststellen of de AI een getal ten
onrechte als bedrag per aandeel labelt. De prompt geeft daarvoor nu de betekenis,
eenheden en formule; de inhoudelijke kwaliteit blijft onderdeel van de live-proef.
Er is geen automatische omrekening of economische bovengrens in productcode.

`sh scripts/check.sh`, de volledige integratiesuite en de nieuwe live Ahold-proef
zijn aan de server overgelaten, volgens de Build-opdracht. De selector noemt ook
`verify-invoerbehoud.sh` door eerdere branchwijzigingen; deze bouwronde wijzigt geen
frontend. Er is geen nieuwe browserproef of live modelbeurt uitgevoerd.
De volgende stap is groene serverchecks en een onafhankelijke Review PASS in een
andere sessie met `/review-changes`; daarna volgt opnieuw de live Ahold-proef voor
Erwins oordeel. Er is niet gepusht, gereleased, gedeployd of gemerged.
