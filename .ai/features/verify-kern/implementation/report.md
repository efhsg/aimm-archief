# Verify-scripts terug naar de kern — Uitvoering

Bouw van [spec.md](../spec.md) op branch `delivery/run-161-verify-kern`, 16 november 2026.
Verify-scripts draaiden in eigen wegwerpprojecten, nooit tegen `aimm-dev`.

## Commits

- `27ebfe5` CHG: Verify-scripts toetsen alleen de kern.
- `a9dc699` FIX: Telling van pre-restore-back-ups vangt geen loguitvoer meer. In
  `verify-backup.sh` ving `pre_count=$(pre_restores)` ook de loguitvoer van `backups` op;
  de rekensom daarna liet de shell met exit 2 stoppen.

## Wat er veranderde

- Verwijderd: `verify-f2.6-live.sh`, `verify-f2.8-live.sh`, `verify-f2.9-acceptance-live.sh`,
  `browser-state.mjs`, `import-dossier.mjs`, `import-fixture-api.py` en `backup-menu.mjs`.
  `eodhd-fake.mjs` verloor zoeken, `/api/user` en de modi `invalid` en `browser`.
- `verify-select.sh`: de regels zijn aangepast zoals Resultaat vraagt.
- `verify-1b.sh`: weg zijn toolversies, de lockcheck, de seed-integratietest, de HTML-pagina,
  veldcontroles, de 422- en 404-lussen, cookie-attributen, de request-ID, sleutelrotatie,
  readiness, de onbereikbare API en de lockfilestap. `source_commit end` dekt die laatste al.
  Ook UID's en mounts zijn weg: dat is hardening, geen kerneigenschap uit de lijst.
  Het script bouwt alleen `db`, `api` en `web`. HTTP loopt nu via een wegwerpcontainer van
  de web-image, niet meer via tooling-images.
- Gebleven kern in `verify-1b.sh`:
  - migratie tot de head, vergeleken met `alembic heads`, en een tweede migratie zonder
    wijziging;
  - rollen, met SQLSTATE `42501` en verbindingsweigering, steeds met een normaal geval;
  - hostpoorten alleen op 127.0.0.1 en `web` zonder sleutel of database-URL;
  - de seed: één identiteit, en een gewijzigde naam blijft staan;
  - toegang via de proxy: 401, 403 bij een vreemde Origin, 200 met cookie en met sleutel,
    en een mutatie met en zonder juiste Origin;
  - persistentie na `down` en `up`;
  - geen geheimen in logs.
- `verify-backup.sh`: herstel en back-up lopen via de API-routes in plaats van het beheermenu
  in Chromium. Lezen gaat via de API (`company-data-read.mjs` zonder browser) met de
  requestteller. De web-image is de Node-runtime; de e2e-image wordt niet meer gebouwd.
  Weg zijn de 413-grens, de dubbele upload, het onleesbare bestand, de 401-stap,
  UID/CapEff en de vergelijking van meldingteksten. Jobs worden getoetst op soort, status en
  bestand, de pre-restore-back-up op het aantal bestanden.
- `verify-f2.6.sh`: geen browser en geen dossiertekst meer; lezen via de API met de
  requestteller. Het script bouwt geen e2e-image meer.
- `verify-release.sh`: de directe aanroep van `deploy.sh` is weg, net als de herhaalde
  deploy-weigeringen. Die toetst `verify-deploy.sh` al. Van de deploylogs blijft één
  ongeldig geval over: het mislukte log. Tekstcontroles zijn vervangen door exitstatus,
  Git-SHA's, het aantal deploylogs en het deploybewijs dat `release.sh` zelf leest.
- `verify-deploy.sh`: geen meldingteksten meer. Een nieuwe back-up wordt herkend als het
  verschil in bestanden. De weigeringen zijn teruggebracht tot één geval per regel.
- `verify-compose-setup.sh`: ongeldige aanroepen, de herhaling met sleutel en tekstcontroles
  zijn weg.
- `verify-invoerbehoud.sh`: de controle op de tekstmarkeringen is weg; de exitstatus volstaat.
- `verify-f2.9-live.sh`: het script is ingekort en leest alle uitkomsten als JSON van de API:
  bronregel, controles, snapshots, keuze, intrekken en weigering. De SHA-256 van het
  snapshot met de keuze bewijst dat het ongewijzigd blijft. Weg zijn de AC10-telling, de
  CLI-vergelijkingen, de 422 voor een peildatum in de toekomst en de 404.
- `verify-esef-live.sh`: de importtekst is weg. De rapportage-identiteit wordt via de
  API-JSON (`preselected`) getoetst.
- `http-check.mjs`: alleen nog body, status en de cookie voor `--token-out`.
  `verify-lib.sh` kreeg `expect_status`.
- `README.md`: de verwijderde scripts zijn eruit, en de beschrijving van `verify-1b`
  en de lockcheck is bijgewerkt.

## Controles

| Commando | Commit | Exit | Log |
|---|---|---|---|
| `sh scripts/verify-1b.sh` | `27ebfe5` | 0 (1 min 29 s, 14 stappen) | `artifacts/verify-1b-20261116T111238Z.log` |
| `sh scripts/verify-compose-setup.sh` | `27ebfe5` | 0 | `artifacts/verify-compose-setup-20261116T111242Z.log` |
| `sh scripts/verify-f2.6.sh` | `27ebfe5` | 0 | `artifacts/verify-f2.6-20261116T111243Z.log` |
| `sh scripts/verify-invoerbehoud.sh` | `27ebfe5` | 0 | `artifacts/verify-invoerbehoud-20261116T111244Z.log` |
| `sh scripts/verify-cleanup.sh` | `27ebfe5` | 0 | `artifacts/verify-cleanup-20261116T111245Z.log` |
| `sh scripts/verify-backup.sh` | `a9dc699` | 0 | `artifacts/verify-backup-20261116T111729Z.log` |
| `sh scripts/verify-deploy.sh` | `a9dc699` | 0 | `artifacts/verify-deploy-20261116T111730Z.log` |
| `sh scripts/verify-release.sh` | `a9dc699` | 0 | `artifacts/verify-release-20261116T111731Z.log` |

- Op `27ebfe5` gaf `verify-backup` exit 2 door de fout die `a9dc699` herstelt.
- `verify-deploy` en `verify-release` doorliepen daar al hun controles. Ze faalden alleen op
  de broncontrole aan het eind, omdat ik de herstelling ongecommit liet staan terwijl ze
  liepen. Na de commit zijn alle drie opnieuw groen.
- De selectie op de herstel-diff (`verify-select.sh 27ebfe5`) is alleen `verify-backup`.
- Meetbare acceptatie 1: de `git grep` geeft geen uitvoer (exit 1).
- `check.sh` en de integratiesuite heb ik niet gedraaid; die draait de server.

## Open punten

- `verify-f2.9-live.sh` en `verify-esef-live.sh` zijn niet gedraaid. Live-scripts draaien
  alleen op aanvraag. De acceptatietest draait `verify-f2.9-live.sh` met één betaalde
  request. `verify-esef-live.sh` blijft onbeproefd tot een volgende aanvraag. De JSON-velden
  zijn gecontroleerd tegen de responsemodellen in `application/http.py`, en de Python-code
  compileert.
- In `verify-1b.sh` en `verify-backup.sh` zijn de controles op UID's en mounts geschrapt.
  Dat is hardening die niet in de kernlijst van de spec staat. Alleen de alleen-lezen mount
  van het documentvolume in `backup` bleef, omdat die dataverlies voorkomt.
- Zelfcontrole: 1 punt hersteld (Correct: de telling van `pre_restores`).
