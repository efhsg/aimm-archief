# Testen

## Hoofdregel

Maak alleen essentiële tests aan. Alle andere tests zijn uitdrukkelijk verboden. Essentieel
is een test die een kerneigenschap uit [Alleen de kern testen](#alleen-de-kern-testen)
bewaakt.

## Lagen

- **Laag 1** (formatting, lint, typen, importgrenzen, pytest zonder database,
  API-typedrift): `sh scripts/check.sh`, lokaal en in CI.
- **Laag 2** (images, starten, migraties, PostgreSQL-integratietests):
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

### Bestaand bewijs eerst

- Controleer vóór uitvoering de bestaande logs en de wijzigingen sinds de geteste
  versie. Selectie is geen uitvoeropdracht: `check.sh` staat altijd in de uitvoer,
  ook als alleen Markdown is gewijzigd. Dan draaien geen tests.
- Een geslaagde controle blijft geldig bij gelijke bron, of als sindsdien alleen
  documentatie of agentinstructies (`*.md`) zijn gewijzigd. Een nieuwe commit,
  hervatting, review of afronding is op zichzelf geen reden om opnieuw te testen.
- Bij codewijzigingen bepaalt `sh scripts/verify-select.sh <testcommit>` welke
  eerdere resultaten vervallen. Gebruik een testcommit die voorouder is van HEAD;
  bij uiteenlopende historie vergelijk je de bronversies rechtstreeks. Neem ook
  ongecommitte en nieuwe bestanden mee. Bewijs vereist commando, geteste versie,
  exitstatus en logpad; zonder dat bewijs blijft de controle open.
- Buiten de lus: draai ontbrekende of vervallen controles eenmaal na de laatste
  codewijziging van de bouw- of herstelronde. Tussencommits vragen geen testrun.
  Bij een fout herhaal je na herstel alleen de gefaalde controle en controles die
  door het herstel geraakt zijn. Een geslaagde controle wordt niet opnieuw gedraaid
  om een verslag, todo of commitnummer bij te werken.
- De servercontroles van de lus, CI en de controle van het mergeresultaat blijven
  gelden. Start als agent geen extra kopie van een controle die de server uitvoert.

### Selectie en uitvoering

- Een feature-verify draait niet de hele integratiesuite; die staat als eigen regel in
  de uitvoer.
- Draai de geselecteerde verify-scripts tegelijk: elk script reserveert een eigen
  wegwerpproject en poortpaar (`verify-lib.sh`).
- In de lus van PromptManager draait de server na elke bouwstap zelf de `check_commands`
  uit [`.ai/loop.json`](../../.ai/loop.json): altijd `check.sh`. Nieuwe lussen gebruiken
  `verify-select.sh` vanaf de bevroren broncommit voor de integratiesuite; oudere
  snapshots behouden alle controles. Een expliciete integratieopdracht in de spec
  blijft verplicht. Bij een gewijzigde of onbruikbare selector
  draait de server alle controles. De bouwer
  draait in de lus alleen de tests die hij zelf schrijft of wijzigt, en de geselecteerde
  verify-scripts behalve `check.sh` en `test`. Geen laag-1-controles (ook niet los: ruff,
  mypy, de hele pytest-suite, `tsc`, ESLint) en geen volledige integratiesuite: die draait
  de server, en een rode servercontrole gaat naar herstel. Wel draait hij vóór elke commit de
  formatters op zijn eigen wijzigingen (`ruff format`, `ruff check --fix`, en `eslint --fix`
  bij frontendcode): die repareren en controleren niets.
- Draai de geselecteerde verify-scripts eenmaal per bouw- of herstelronde, na de laatste
  commit van die ronde. In een herstelronde noteer je bij de start `git rev-parse HEAD` en
  selecteer je op de herstel-diff met `sh scripts/verify-select.sh <die commit>`. Na herstel
  draaien het gefaalde script plus die selectie; eerder geslaagd bewijs blijft geldig voor
  ongewijzigde delen, volgens Bestaand bewijs eerst. De broncontrole van elk verify-script (`source_commit`) bewaakt een
  schone, stabiele bron; de servercontroles blijven gelden.
- Draai geen verify-script buiten de selectie, behalve een script dat in deze ronde faalde.
  Een opsomming in een spec of een eigen inschatting van geraakte schermen breidt de
  selectie niet uit. Hoort een pad bij een script dat niet wordt geselecteerd, voeg dan een
  regel toe aan `verify-select.sh`.
- Een `verify-*-live.sh` spreekt een echte bron aan en draait alleen als de opdracht
  erom vraagt; `verify-select.sh` selecteert zo'n script nooit.
- In de lus voert de acceptatiefase het agentdeel van de
  [Acceptatietest eigenaar](workflow.md#ontwikkelcyclus) uit.
  De bouwer start geen acceptatieomgeving en draait geen live-script uit die test.
  Geselecteerde niet-live verify-scripts draait hij wel, ook als de acceptatietest ze noemt.
- Een nieuw verify-script krijgt in dezelfde commit een regel in `verify-select.sh`;
  `check.sh` faalt anders (`verify-select.sh --check`). Uitgezonderd, naast de
  live-proeven: `verify-lib.sh` (een wijziging selecteert alle niet-live
  verify-scripts), `verify-live-lib.sh` (een wijziging selecteert alleen de tonende
  opruimrun), `verify-select.sh` (draait als `--check` in `check.sh`) en
  `verify-cleanup.sh` (beheer; een wijziging aan dit script, `verify-lib.sh` of
  `verify-live-lib.sh` selecteert de tonende run zonder `--apply`).
- Na een hard gestopte run: `sh scripts/verify-cleanup.sh` toont verlaten
  wegwerpprojecten, `--apply` ruimt ze op.
- Een eenmalig proefscript hoort in `artifacts/`, een herhaalbare controle in een
  verify-script. Zo bevat een feature-map alleen Markdown en kan die na acceptatie
  worden gearchiveerd.

## Alleen de kern testen

Erwin is de enige gebruiker en ontwikkelaar en wil snel bouwen. Automatische tests
beperken zich tot de kern (besluit 16 november 2026). ruff, mypy, TypeScript, ESLint en
de typedriftcontrole geven de rest van de snelle feedback.

**Wel automatisch testen:** de onderstaande kernregels, ook als hun uitkomst in de UI
zichtbaar is.

- Rekenregels en bronregels: normalisatie, volledigheid, afleidingen, toleranties.
- Dataverlies, gedeeltelijke writes en dubbele effecten; een snapshot dat verandert;
  migraties.
- De toegangsgrens: sleutel, cookie en Origin.
- Geheimen en netwerk: geen sleutel in logs, database of bundel; geen
  netwerkfallback naar een leverancier.
- Back-up, herstel, release en deploy.
- Behoud van onopgeslagen invoer (notitie, open documentblok) bij vergrendelen en bij
  een mislukte herlezing. Dit verlies zie je pas als het gebeurt; het is de enige
  browserproef (`scripts/verify-invoerbehoud.sh`, besluit 16 november 2026).

**Niet automatisch testen:**

- De presentatie: schermen, layout, tabbladen, teksten, foutmeldingen,
  telefoonbreedte. Geen nieuwe Playwright-tests, browserproeven of componenttests,
  behalve de proef op invoerbehoud hierboven.
- Letterlijke uitvoertekst: vergelijk geen hele CLI-regels, meldingen of samenvattingen;
  toets de waarde of status die de kernregel oplevert. Een nieuwe status of formulering
  mag geen test laten vallen.
- Wat triviaal is en snel opvalt: een veld dat doorkomt, de vertaling van een fout naar
  404 of 422, een configuratiewaarde, frameworkgedrag.

Daarbij gelden deze afspraken:

- Gebruik per kernregel de kleinste set testgevallen met een kenmerkend normaal geval
  en faalgeval. Voeg alleen een geval of testlaag toe als die een andere relevante fout
  vangt; geen test per voorbeeld of per Meetbare acceptatie.
- Borg een bugfix in kernfunctionaliteit met een regressietest; voeg alleen een test
  toe als bestaande dekking de fout niet vangt. Voor andere bugs gelden de uitsluitingen
  hierboven.
- Pas dit beleid op bestaande tests toe wanneer de bijbehorende code of tests
  veranderen; beperk het opruimen tot die tests.
- Tot zo'n aanpassing blijven geselecteerde bestaande verify-scripts volledig
  verplicht, ook met presentatiecontroles. Sla een gemengd script niet over; behoud
  bij aanpassing de kerncontroles.
- Een ontbrekende test is in een review alleen een bevinding bij kernfunctionaliteit.
- Tests met PostgreSQL krijgen de marker `integration` en draaien tegen de aparte
  testdatabase. Gebruik ze alleen als de eigenschap de database nodig heeft
  (transacties, constraints, SQL); anders een test zonder database.
- Tests blijven kort; geen tests die de implementatie naschrijven, geen dekkingspercentage
  en geen omvangrijke mockinfrastructuur.

Een korte toelichting bij de wijziging volstaat voor testkeuze en resultaat.
