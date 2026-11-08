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
(standaard `main`) af welke controles nodig zijn en drukt ze af als commando's, te
beginnen met `sh scripts/check.sh`. Dat script is de enige koppeling tussen paden en
controles; draai niet standaard alle verify-scripts.

- Een feature-verify draait niet de hele integratiesuite; die staat als eigen regel in
  de uitvoer.
- `verify-f2.6-live.sh` kost EODHD-calls en draait alleen als de opdracht erom vraagt;
  `--dry-run` draait alleen de gratis droge run tegen de nepleverancier.
- `verify-esef-live.sh` haalt een echte filing uit het openbare ESEF-register en draait
  alleen als de opdracht erom vraagt (acceptatietest eigenaar van de ESEF-import).
- Een nieuw verify-script krijgt in dezelfde commit een regel in `verify-select.sh`;
  `check.sh` faalt anders (`verify-select.sh --check`). Uitgezonderd, omdat ze geen
  productcode controleren: `verify-lib.sh` (een wijziging selecteert alle
  verify-scripts), `verify-f2.6-live.sh` (betaald), `verify-esef-live.sh` (echt
  register, op aanvraag), `verify-select.sh` (draait als
  `--check` in `check.sh`) en `verify-cleanup.sh` (beheer; een wijziging aan dit script
  of `verify-lib.sh` selecteert de tonende run zonder `--apply`).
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
