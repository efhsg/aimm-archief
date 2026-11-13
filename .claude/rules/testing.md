# Testen

## Lagen

- **Laag 1** (formatting, lint, typen, importgrenzen, pytest zonder database,
  API-typedrift): `sh scripts/check.sh`, lokaal en in CI.
- **Laag 2** (images, starten, migraties, PostgreSQL-integratietests, Playwright):
  de Compose-commando's uit de [README](../../README.md) en `scripts/verify-*.sh`.
  Lagen en wie ze draait: [implementatieplan §3](../../project/aimm_implementation_plan.md#3-uitvoeringscontract).
- Breid `verify-1b.sh` niet uit buiten fase 1. Nieuwe controles krijgen een eigen,
  klein `scripts/verify-<stap>.sh`; deel alleen de wegwerpprojectlogica.
- Alleen documentatie of agentinstructies gewijzigd: geen testruns.

## Welke controles bij welke wijziging

`sh scripts/verify-select.sh [<base>]` leidt uit `git diff --name-only <base>...HEAD`
(standaard `main`) en de ongecommitte en nieuwe bestanden af welke controles nodig zijn
en drukt ze af als commando's, te beginnen met `sh scripts/check.sh`. Dat script is de enige koppeling tussen paden en
controles; draai niet standaard alle verify-scripts.

- Een feature-verify draait niet de hele integratiesuite; die staat als eigen regel in
  de uitvoer.
- Draai de geselecteerde verify-scripts tegelijk: elk script reserveert een eigen
  wegwerpproject en poortpaar (`verify-lib.sh`).
- In de lus van PromptManager draait de server na elke bouwstap zelf de `check_commands`
  uit [`.ai/loop.json`](../../.ai/loop.json): altijd `check.sh`. Nieuwe lussen gebruiken
  `verify-select.sh` vanaf de bevroren broncommit voor de integratiesuite; oudere
  snapshots behouden alle controles. Een expliciete integratieopdracht in de spec
  blijft verplicht. Bij een gewijzigde of onbruikbare selector
  draait de server alle controles. Sla als
  bouwer de regels `sh scripts/check.sh` en `test` uit `verify-select.sh` daar over; draai
  alleen gerichte tests van wat je wijzigt en de geselecteerde verify-scripts.
- Draai de geselecteerde verify-scripts eenmaal per bouw- of herstelronde, na de laatste
  commit van die ronde. In een herstelronde noteer je bij de start `git rev-parse HEAD` en
  selecteer je op de herstel-diff met `sh scripts/verify-select.sh <die commit>`. Na herstel
  draaien het gefaalde script plus die selectie; eerder geslaagd bewijs blijft geldig voor
  ongewijzigde delen. De broncontrole van elk verify-script (`source_commit`) bewaakt een
  schone, stabiele bron; laag 1 per commit en de servercontroles blijven gelden.
- Draai geen verify-script buiten de selectie, behalve een script dat in deze ronde faalde.
  Een opsomming in een spec of een eigen inschatting van geraakte schermen breidt de
  selectie niet uit. Hoort een pad bij een script dat niet wordt geselecteerd, voeg dan een
  regel toe aan `verify-select.sh`.
- Een `verify-*-live.sh` spreekt een echte bron aan en draait alleen als de opdracht
  erom vraagt; `verify-select.sh` selecteert zo'n script nooit.
- In de lus voert de acceptatiefase de Acceptatietest eigenaar zelfstandig uit.
  De bouwer start geen acceptatieomgeving en draait geen live-script uit die test.
  Geselecteerde niet-live verify-scripts draait hij wel, ook als de acceptatietest ze noemt.
- Een nieuw verify-script krijgt in dezelfde commit een regel in `verify-select.sh`;
  `check.sh` faalt anders (`verify-select.sh --check`). Uitgezonderd, naast de
  live-proeven: `verify-lib.sh` (een wijziging selecteert alle niet-live
  verify-scripts), `verify-select.sh` (draait als `--check` in `check.sh`) en
  `verify-cleanup.sh` (beheer; een wijziging aan dit script of `verify-lib.sh`
  selecteert de tonende run zonder `--apply`).
- Na een hard gestopte run: `sh scripts/verify-cleanup.sh` toont verlaten
  wegwerpprojecten, `--apply` ruimt ze op.
- Een eenmalig proefscript hoort in `artifacts/`, een herhaalbare controle in een
  verify-script. Zo bevat een feature-map alleen Markdown en kan die na acceptatie
  worden gearchiveerd.

## Proportioneel testen

Erwin is de enige gebruiker en ontwikkelaar; er is geen apart QA- of acceptatieteam.
KISS is leidend: ruff, mypy, TypeScript en ESLint geven snelle feedback; pytest en
Playwright worden gericht ingezet. Een wijziging vereist niet automatisch een nieuwe
test. Geen dekkingspercentage, test per functie, browsermatrix of apart testproces.

- Automatiseer vooral bescherming tegen stille rekenfouten, dataverlies, gedeeltelijke
  writes, dubbele effecten en fouten in de toegangsgrens.
- Voor zichtbare, eenvoudig herstelbare UI-wijzigingen volstaan statische controles
  en een korte browsercontrole; geen snapshots of componenttests per scherm.
- Eén Playwright-smoketest in Chromium voor de belangrijkste browserketen; uitbreiden
  alleen bij een concrete fout of aantoonbaar risico.
- Tests met PostgreSQL krijgen de marker `integration` en draaien tegen de aparte
  testdatabase.
- Tests blijven kort en begrijpelijk; geen tests die de implementatie naschrijven of
  frameworkgedrag herhalen, geen omvangrijke mockinfrastructuur.

Een korte toelichting bij de wijziging volstaat voor testkeuze en resultaat.
