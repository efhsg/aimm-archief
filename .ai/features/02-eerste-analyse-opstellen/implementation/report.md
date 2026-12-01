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
