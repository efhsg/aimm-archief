# Testen

## Hoofdregel

Maak alleen essentiële tests aan. Alle andere tests zijn uitdrukkelijk verboden. Essentieel
is een test die een kerneigenschap uit [Alleen de kern testen](#alleen-de-kern-testen)
bewaakt.

## Wanneer testen

- Draai alleen tests als het echt nodig is: bij gewijzigd runtimegedrag van het product
  waarvoor nog geen geldig bewijs is. Een wijziging aan het harnas (agentinstructies en
  skills) of aan documentatie krijgt geen testrun, alleen syntax- en
  linkcontroles.
- Draai altijd de kleinste set die de wijziging dekt. Nooit meer.

## Lagen

- **Laag 1** (formatting, lint, typen, importgrenzen, pytest zonder database,
  API-typedrift): `sh scripts/check.sh`, lokaal en in CI.
- **Laag 2** (images, starten, migraties, PostgreSQL-integratietests): de
  Compose-commando's uit de [README](../../README.md) en `scripts/verify-*.sh`.

## Welke controles

- `sh scripts/verify-select.sh [<base>]` noemt de controles die bij de wijziging horen. Draai
  alleen die, eenmaal na de laatste codewijziging van een ronde, tegelijk en na de commit
  (de scripts weigeren een werkboom met wijzigingen). Na herstel: selecteer op de herstel-diff
  en draai ook het gefaalde script.
- Bestaand bewijs blijft geldig zolang de bron gelijk is of alleen `*.md` veranderde.
- In de lus draait de server `check.sh` en de integratiesuite; de bouwer draait zijn eigen
  nieuwe of gewijzigde tests, de geselecteerde verify-scripts en vóór elke commit de formatters.
- Een `verify-*-live.sh` draait alleen als de opdracht erom vraagt. EODHD-aanvragen vallen
  onder een abonnement; een live-proef mag ze zo vaak herhalen als nodig.
- Een nieuw verify-script krijgt een regel in `verify-select.sh`; een geselecteerd script
  duurt hooguit 5 minuten in de runner. Een eenmalig proefscript hoort in `artifacts/`.
- Na een hard gestopte run ruimt `sh scripts/verify-cleanup.sh --apply` wegwerpprojecten op.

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
