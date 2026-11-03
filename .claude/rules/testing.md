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

Draai niet standaard alle verify-scripts. Kies per gewijzigd pad op de eindcommit;
een pad kan meer rijen raken.

| Gewijzigd | Draai naast `sh scripts/check.sh` |
|---|---|
| `backend/**` | De integratietests één keer, in de stack van de worktree, met een verse image: `docker compose run --build --rm test` |
| `compose.yaml`, `docker/**`, toegang (`application/auth.py`, `application/http.py`), `frontend/src/lib/api-client.ts`, `scripts/verify-lib.sh` | `verify-1b.sh` |
| `scripts/deploy.sh`, `compose.yaml`, `docker/*.Dockerfile` | `verify-deploy.sh` |
| `backend/src/aimm/backups/**`, `docker/backup.sh`, `docker/db.Dockerfile` | `verify-backup.sh` |
| `.promptmanager/**`, `docker/setup-env.sh` | `verify-compose-setup.sh` |
| `backend/src/aimm/securities/**`, de dossierpagina | `verify-f2.1.sh` |
| `backend/src/aimm/evidence/**`, de EODHD-import | `verify-f2.6.sh` |
| Een nieuwe feature met een eigen script | dat script |
| Alleen `*.md` | niets |

- Een feature-verify draait niet de hele integratiesuite; die draait één keer volgens
  de eerste rij.
- `verify-f2.6-live.sh` kost EODHD-calls en draait alleen als de opdracht erom vraagt.
- Een nieuw verify-script krijgt hier een rij in dezelfde commit.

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
