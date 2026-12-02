# Bouwverslag — Analyse altijd bruikbaar

## Eindtoestand na herstel R1

R1-F1 t/m R1-F7 zijn hersteld. De code staat in `8be3649`; `1cd77bb` verhelpt
uitsluitend een race in de bestaande browserfixture. De browserproef draaide op de
schone commit `1cd77bbb2218db0417d9f3365d29088a8bf9abce`. Dit verslag voegt bewijs toe;
het verandert geen productcode.

De eerdere bouw blijft gelden: nieuwe runs gebruiken rekenversie 10, waarin lacunes
redenen blijven bij bruikbare grenzen en afgeleide maten. MVP A.10/A.13 zijn daarmee
bijgewerkt. Onbruikbare modelzones bereiken de bestaande gerichte herstelbeurt,
met hoogstens drie providerbeurten en behoud van de laatst opgeslagen run. De eerste
analyse blijft alleen het snapshot lezen. De berekeningen van buffer en tekort zijn
ongewijzigd. De gedeelde PDF-tekstweergave kort overlopende tekst in.

## Bewijs per bevinding

| Bevinding | Concrete wijziging en waarom de eis nu houdt | Uitgevoerd bewijs |
|---|---|---|
| **R1-F1** | `security-analyses.tsx` leest de opdrachtstatus ook bij opgeslagen runs. Zolang de opdracht bezig is, blijft het voortgangsblok verversen. Status, lijst en selectie worden samen bijgewerkt; bij een mislukte lijstlezing blijft het paneel verversen. Na afloop opent de gekoppelde run automatisch, ook na herladen tijdens herstel. `Rapport maken` gebruikt het ID van die getoonde run. Bij mislukt herstel opent de laatste opgeslagen run. | De uitgebreide proef in `scripts/invoerbehoud.mjs` doorloopt geslaagd en mislukt herstel, een opgeslagen tussenrun, herladen, automatische selectie en controleert het daadwerkelijke rapportrequest op hetzelfde run-ID. `sh scripts/verify-invoerbehoud.sh`: **exit 0**. Ook de bestaande proeven voor 401, invoerbehoud, herlezing na opslag, verwijderen en marktimport slagen. |
| **R1-F2** | `Runs.herhaal` accepteert versie 9 en geeft die versie expliciet door aan de berekening, gevoeligheden, het raster en de broncontrole. Alleen voor versie 9 gelden de oorspronkelijke lacuneblokkade en bijbehorende aansluitcontrole. Een herhaling schrijft niets en blijft rekenafwijkingen melden. | `test_herhaal_echte_v9_run_behoudt_lacuneblokkade_en_meldt_afwijking` vergelijkt een vaste v9-uitvoer, controleert dat v10 bij dezelfde invoer een andere uitkomst geeft en laat een gewijzigde opgeslagen koopgrens als verschil terugkomen. `test_opgeslagen_v9_run_herhaalt_zonder_wijziging` slaat die volledige fixture daadwerkelijk in PostgreSQL op en herhaalt via de CLI met **0 verschillen**, met dezelfde rij vóór en na. |
| **R1-F3** | `_price_tile` verdeelt bij onvermijdelijke labeloverlap twee begrensde tekstvakken. De gedeelde tekstweergave kort elk label afzonderlijk in; de prijsweergave weigert daar niet meer. | PDF-geval `jpy` rekent met P0 **JPY 70.000** en V0 **JPY 1.070.000**, rendert een PDF en leest die met `pdftotext`. De voorpagina bevat de volledige P0 en een herkenbaar, ingekort V0-label. Dezelfde proef op de vorige productcode faalt met `Voorpagina: tekst te lang voor vast handoff-vak: prijs`. |
| **R1-F4** | `_pagina5` geeft elke lacune een eigen genummerde regel. `_risks` verdeelt de bestaande ruimte over die afzonderlijke regels, zodat een lange eerste lacune de overige lacunes niet opslokt. Het gewone risico-oordeel blijft daarnaast bestaan. | PDF-geval `voorbehouden` leest alle **acht volledige gewone voorbehouden** en de acht nummers uit pagina 5, inclusief ‘Herfinancieringsvoorwaarden voor bankleningen zijn onbekend’. De aanvullende Ahold-replay bevat acht afzonderlijk herkenbare voorbehouden in de daadwerkelijke PDF. De vorige productcode faalt op deze PDF-controle. |
| **R1-F5** | De voorpagina gebruikt ook voor `Volgmoment` de korte maatweergave. Bij geblokkeerde grenzen staat daar alleen de status; de verdieping houdt de redenen. | PDF-geval `blokkade` met buffer **1000** vindt op de voorpagina `K(q) geblokkeerd; K(houdgrens) geblokkeerd`, zonder `geblokkeerd:` of tekortreden in Volgmoment. De bufferredenen zijn nog in de verdieping aanwezig. De vorige productcode faalt op deze PDF-controle. Conditionele maten houden hun bestaande toelichting. |
| **R1-F6** | De volgtabel benut de beschikbare ruimte tot boven de voettekst. Daardoor krijgen twee koersdrempels en drie zonewijzigende gevoeligheden elk minstens één leesbare regel. Een eventuele volgmelding blijft binnen haar resterende vak. | PDF-geval `volgtabel` rekent de drie gevoeligheden door, controleert vijf tabelrijen en leest op pagina 2 `slotkoers tegen K(q) (M)`, `op of onder €100,00` en alle drie gevoeligheidsnamen. De vorige productcode laat de eerste rij weg en faalt op deze controle. |
| **R1-F7** | De bestaande HTTP-integratieproef verwacht bij een nieuwe analyse versie **10**. De controles daarna op idempotentie, opgeslagen invoer, herhaling, toegang en weigeringen blijven staan. | `test_nieuwe_analyse_via_http`: **geslaagd**, inclusief dezelfde run bij een herhaald POST, precies één extra opgeslagen rij en **0 verschillen** bij herhaling. De bestaande `test_herhaal_en_rechten` slaagt daarnaast met de controles op schrijfrechten, toleranties, afwijkingen en onbekende rekenversies. |

## Uitvoering en logs

Alle relatieve logpaden hieronder staan onder `artifacts/24-herstel/`.

| Controle | Commando | Waargenomen resultaat |
|---|---|---|
| Betrokken gedrag | `docker compose run --build --rm test pytest -m 'not integration' -n 0 -p no:cacheprovider tests/test_rapport.py tests/test_runopslag.py tests/test_eerste_analyse.py tests/test_analytics.py tests/test_sensitivity.py tests/test_broncontrole.py` | De **69 proeven buiten het rapportbestand slagen**. De eerste rapportuitvoering had drie fouten in de nieuwe proef: tweemaal een nog ongefilterd profielveld en eenmaal een te brede controle die ook conditionele maten raakte. Die proefinvoer en afbakening zijn gecorrigeerd. Log `gedrag-docker.log`, initiële exit 1. |
| Definitieve PDF-proeven | `docker compose run --name aimm-r284-pdf-proof test pytest -m 'not integration' -n 0 -p no:cacheprovider tests/test_rapport.py --basetemp=/app/pdf-proof` | **12 geslaagd**, exit 0; `pdf.log`. Samen met de overige gedragstests: **81 verschillende geslaagde proeven**. De PDF's en uitgelezen teksten zijn uit de proefcontainer bewaard in `pdf-final/`; de container is daarna verwijderd. |
| PostgreSQL | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_runopslag_integration.py::test_opgeslagen_v9_run_herhaalt_zonder_wijziging tests/test_runopslag_integration.py::test_herhaal_en_rechten tests/test_nieuwe_analyse_integration.py::test_nieuwe_analyse_via_http` | **3 geslaagd**, exit 0; `integratie.log`. Alleen de testdatabase van deze worktree is gebruikt. |
| Browser | `sh scripts/verify-invoerbehoud.sh` | **Geslaagd**, exit 0; `browser.log` en `artifacts/verify-invoerbehoud-20261202T163120Z.log`. Inclusief nieuwe herstelproef en bestaande echte schermpaden met nagebootste API. |
| Regressiebewijs | De vier nieuwe PDF-gevallen en `test_runopslag.py`, met productcode uit `4bc545b` in een aparte proefcontainer | **5 verwacht gefaalde proeven**, exit 1; `voor-herstel.log`. De container bevatte de nieuwe tests en de oude productcode. Daarna verwijderd. |
| Ruff | `uv run --locked --project backend ruff check <gewijzigde Pythonpaden>` | Geslaagd, exit 0; `ruff.log`. |
| Formatteringscontrole | `uv run --locked --project backend ruff format --check <gewijzigde Pythonpaden>` | **15 bestanden**, exit 0; `format.log`. |
| Python-typen | Vanuit `backend`: `uv run --locked mypy` | **214 bestanden zonder fouten**, exit 0; `mypy.log`. |
| Importgrenzen | Vanuit `backend`: `uv run --locked lint-imports` | **15 behouden, 0 gebroken**, exit 0; `imports.log`. |
| Frontend | Vanuit `frontend`: `pnpm exec tsc --noEmit` en `pnpm exec eslint src/components/security-analyses.tsx` | Beide exit 0; `tsc.log`, `eslint.log`. Ook de productiebuild van de browserproef slaagt. |
| Verify-koppeling | `sh scripts/verify-select.sh --check` | Volledige koppeling van **9 scripts**, exit 0. De selectie voor deze wijziging is laag 1, de integratiesuite en invoerbehoud; de twee volledige suites blijven bij de server. |
| Diff en spec | `git diff --check`; `sha256sum .ai/features/.archive/24-analyse-altijd-bruikbaar/spec.md` | Geen witruimtefouten; spec ongewijzigd: `6b73fc77745a649400b4ce987d574aeab98599318679a612920d187357a769dd`. |

De eerste browseruitvoering stopte vóór de nieuwe herstelproef op een bestaande
fixture-race: de lokale importteller was al bijgewerkt, maar de proef bewaarde nog
de vorige voltooide servertaak. De proef wacht nu op de bestaande verwachting
`status === bezig` voordat zij taak A bewaart. Geen verwachting is versoepeld.
De volledige heruitvoering slaagt. Het eerdere log staat in
`artifacts/verify-invoerbehoud-20261202T162935Z.log`.

De vaste fixture `analyserun-v9.json` is opgebouwd met de oorspronkelijke rekenkern
uit broncommit `f09311cc7275679613d70adb75dcc8441cd380c1`, via `Runs.maak` en opgeslagen
als volledige run met invoer en uitvoer. Het is geen v10-uitvoer met een gewijzigd
versienummer. De fixture draagt haar broncommit en blijft in de herstelcommit staan.

## Zwaarste ketenproef

De bestaande `test_replay_4635_met_dividend_en_bufferherstel_tot_rapport` is daarnaast
uitgevoerd met de vier opgeslagen Ahold-voorbehouden plus vier extra gewone
voorbehouden. Dezelfde opgeslagen snapshotwaarden en providerherstelstappen gelden:
beurt 1 onjuiste dividendinvoer, beurt 2 dividendcorrectie, beurt 3 bufferherstel.
Twee runs worden opgeslagen; de laatste geeft **VERKOPEN**, bruikbare
**K(q) 27,79945136545033153384452338146739**, acht redenen en **0 verschillen** bij
herhaling. Daarna rendert dezelfde run een PDF.

Uitvoering: `PYTHONPATH=backend/tests backend/.venv/bin/python`, met de bestaande
replayfunctie en de acht redenen; exit 0, `ahold-acht.log`.
De PDF is vervolgens gelezen met
`docker compose run --rm -T --no-deps --entrypoint pdftotext test -layout - -`.
De tekstcontrole vindt **27,80**, Verkopen en elk van de acht genummerde,
afzonderlijk herkenbare voorbehouden; exit 0. Bestanden:
`ahold-acht/ahold-rapport.pdf`, `.txt` en `voorbehouden.json`.

Dit is een replay met gesimuleerde provider en opslag, geen nieuwe live-providerclaim.
De dividendvloer is €1,20 en de gemotiveerde buffer loopt van €3,5 miljard naar
€0,6 miljard. Dat verklaart €27,80; €24,84 uit de spec is geen nieuwe testverwachting.
De browserproef controleert apart dat de definitieve run automatisch verschijnt en
haar eigen rapport wordt aangevraagd.

## Gewijzigde bestanden in deze herstelronde

- Analytics: `backend/src/aimm/analytics/api.py`, `returns.py`, `runs.py`,
  `run_output.py`, `sensitivity.py`, `broncontrole.py`.
- Rapport: `backend/src/aimm/application/rapport_schema.py` en
  `backend/src/aimm/report/cover.py`, `audit.py`, `price_quality.py`.
- Frontend: `frontend/src/components/security-analyses.tsx`.
- Bewijs: `backend/tests/test_rapport.py`, `test_runopslag.py`,
  `test_runopslag_integration.py`, `test_nieuwe_analyse_integration.py`,
  `legacy_run_fixture.py`, `fixtures/analyserun-v9.json`, `scripts/invoerbehoud.mjs`.
- Dossier: `design.md` en dit verslag. De todo is in de lus niet gewijzigd.

## Open controles en grenzen

De volledige `sh scripts/check.sh`, volledige integratiesuite en live-acceptatie
zijn conform de herstelopdracht aan server en eigenaar gelaten. De geselecteerde
browserproef is wel volledig uitgevoerd. Er is niet gepusht, gereleaset of gedeployd.
Het genoemde `project/aimm_development_standards.md` bestaat niet; de door
`CLAUDE.md` aangewezen codestandaard en modulegrenzen zijn gevolgd.

<!-- promptmanager-loop-run-trace run=284 -->
## Runspoor looprun #284

Dit runspoor vat het opgeslagen bewijs van looprun #284 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 284
- Keten: `Implementation loop`
- Branch: `delivery/run-284-24-analyse-altijd-bruikbaar` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e7894cab950e`, spec `6b73fc77745a`

### Release

- Releasecommit: `3f01e32dcf7e`
- Mergecommit: `039ec9f16a53`
- Gedeployde commit: `039ec9f16a53`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e7894cab950e`, spec `6b73fc77745a`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_url_integration.py tests/te…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e7894cab950e`, spec `6b73fc77745a`
- Eerdere controlerondes: 1

### Hoofdbranch

- Hoofdbranch `0b4fe101a21b` samengevoegd vóór de review: merge `4bc545bbdb8c`
- Controles op het samengevoegde resultaat (item #4865): uitkomst red

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 4, gecontroleerde versie inhoud `a221eb3d99e1`, spec `6b73fc77745a`, bevindingen: 7
  - hoog: Bij een eerste analyse met buffertekort ziet Analyse de tussentijds opgeslagen run als voltooid en stopt het met verversen, waardoor een geslaagde herstelbeurt pas na handmatig herladen zichtbaar wordt en Rapport maken intussen de geblokkeerde run gebruikt, in strijd met de beoordeelbare acceptatie.
  - hoog: Na de verhoging naar rekenversie 10 geeft Herhaal voor een opgeslagen versie-9-run de fout ‘Opgeslagen rekenversie 9’ en stopt het vóór de herberekening, terwijl de beschermde invariant vereist dat opgeslagen runs herhaalbaar blijven.
  - hoog: Een doorgerekende analyse met P0 JPY 70.000 en V0 JPY 1.070.000 levert nog steeds ‘Voorpagina: tekst te lang voor vast handoff-vak: prijs’ op, waardoor Rapport maken geen PDF geeft waar resultaat 3 inkorting voorschrijft.
  - hoog: Bij acht gewone voorbehouden verdwijnt onder meer ‘Herfinancieringsvoorwaarden voor bankleningen zijn onbekend’ volledig uit de PDF doordat het rapport de lijst als één alinea afkapt, terwijl resultaat 1 vereist dat de lacunes zichtbaar blijven.
  - hoog: Een analyse met een buffertekort van 1000 toont op de PDF-voorpagina in Volgmoment nog steeds de tekortreden bij de geblokkeerde koop- en houdgrens, terwijl resultaat 3 daar alleen de status voorschrijft.
  - middel: Met twee koersdrempels en drie gevoeligheden die de modelzone wijzigen krijgt de eerste tabelrij minder dan één regel hoogte, waardoor de PDF de korte regel ‘slotkoers tegen K(q)’ met koopdrempel €100,00 volledig weglaat.
  - middel: De bestaande integratieproef voor een geldige nieuwe analyse verwacht nog rekenversie 9, waardoor zij bij het nieuwe antwoord met versie 10 stopt vóór de controles op idempotentie, opslag en herhaling.
  - Tegelijk met de controles (item #4865): controles red in 100 s, review in 432 s

### Acceptatieproeven

- Versie `3f01e32dcf7e`: AFKEUREN

### Eigenaarsbesluiten

- 2026-12-02 17:43:39: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
