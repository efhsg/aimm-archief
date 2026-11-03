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
