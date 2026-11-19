# Testen

## Hoofdregel

Maak alleen essentiële tests aan. Alle andere tests zijn uitdrukkelijk verboden. Essentieel
is een test die een kerneigenschap uit [Alleen de kern testen](#alleen-de-kern-testen)
bewaakt.

## Lagen

- **Laag 1** (formatting, lint, typen, importgrenzen, pytest zonder database,
  API-typedrift): `sh scripts/check.sh`, lokaal en in CI.
- **Laag 2** (images, starten, migraties, PostgreSQL-integratietests): de
  Compose-commando's uit de [README](../../README.md) en `scripts/verify-*.sh`.
- Alleen documentatie of agentinstructies gewijzigd: geen testruns.

## Welke controles

- `sh scripts/verify-select.sh [<base>]` drukt af welke controles bij de wijziging horen.
  Draai alleen die, eenmaal na de laatste codewijziging van een bouw- of herstelronde,
  tegelijk. Commit eerst: de scripts weigeren een werkboom met wijzigingen. Houd HEAD
  gelijk tot ze klaar zijn. Na herstel selecteer je op de herstel-diff (`verify-select.sh <commit vóór
  herstel>`) en draai je ook het gefaalde script.
- Een wijziging van alleen lege regels of commentaarregels in shell, Python, Dockerfile of
  YAML selecteert niets extra.
- Bestaand bewijs blijft geldig zolang de bron gelijk is of alleen `*.md` veranderde.
  Een nieuwe commit, review of afronding is geen reden om opnieuw te testen.
- In de lus draait de server `check.sh` en de integratiesuite. De bouwer draait daar alleen
  zijn eigen nieuwe of gewijzigde tests en de geselecteerde verify-scripts, plus vóór elke
  commit de formatters (`ruff format`, `ruff check --fix`, `eslint --fix`).
- Een `verify-*-live.sh` spreekt een echte bron aan en draait alleen als de opdracht erom vraagt.
- EODHD-aanvragen vallen onder een abonnement. Een live-proef mag ze herhalen zo vaak als
  nodig; een spec vraagt er geen toestemming voor.
- Een nieuw verify-script krijgt in dezelfde commit een regel in `verify-select.sh`
  (`check.sh` controleert dat).
- Een nieuwe stap in een bestaand verify-script start geen extra build of deploy. Is dat
  nodig, dan krijgt de stap een eigen script dat alleen bij het eigen pad wordt geselecteerd.
- Een geselecteerd verify-script duurt hooguit 5 minuten in de runner. Duurt het langer, maak
  het dan eerst korter voordat je er iets aan toevoegt; de tijdstempels in het log tonen de duur.
  Een `verify-*-live.sh` die de opdracht uitdrukkelijk vraagt, volgt de duur uit die opdracht.
- Na een hard gestopte run toont `sh scripts/verify-cleanup.sh` verlaten wegwerpprojecten;
  `--apply` ruimt ze op.
- Een eenmalig proefscript hoort in `artifacts/`, een herhaalbare controle in een verify-script.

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
  een mislukte herlezing; de enige browserproef (`scripts/verify-invoerbehoud.sh`).

**Niet automatisch testen:**

- De presentatie: schermen, layout, tabbladen, teksten, foutmeldingen,
  telefoonbreedte. Geen nieuwe Playwright-tests, browserproeven of componenttests.
- Letterlijke uitvoertekst: toets de waarde of status, niet een hele regel of melding.
- Wat triviaal is en snel opvalt: een veld dat doorkomt, de vertaling van een fout naar
  404 of 422, een configuratiewaarde, frameworkgedrag.

Daarbij gelden deze afspraken:

- Per kernregel één kenmerkend normaal geval en één faalgeval; meer alleen als dat een
  andere relevante fout vangt.
- Een bugfix in kernfunctionaliteit krijgt een regressietest als bestaande dekking de fout
  niet vangt.
- Pas dit beleid op bestaande tests toe wanneer de bijbehorende code of tests veranderen.
  Tot dan blijven geselecteerde bestaande verify-scripts verplicht.
- Tests met PostgreSQL krijgen de marker `integration` en alleen als de eigenschap de
  database nodig heeft.
- Tests blijven kort; geen tests die de implementatie naschrijven, geen dekkingspercentage
  en geen omvangrijke mockinfrastructuur.
