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

## Herstelronde 1 (R1-F1 tot en met R1-F4)

Commit `80ac877`; herstelbasis `9b8514b`.

| Bevinding | Geschonden regel | Herstel |
|---|---|---|
| R1-F1 | Beschermde invariant: de back-upvoorwaarde had een onderscheidende controle | `verify-release.sh` toetst weer direct `deploy.sh --require-backup` zonder volume: exit 2, geen volume, geen `artifacts/`. De releaseweigering gebruikt nu een echte branch (`feature/zonder-volume`) in plaats van `main`. Zonder de voorwaarde zou die release mergen en de toestand wijzigen. |
| R1-F2 | Beschermde invariant: host-only sessiecookie via de proxy | `http-check.mjs --token-out` geeft per cookieattribuut een regel `COOKIE-ATTR`. `verify-1b.sh` weigert `Domain` en `Secure` en eist `HttpOnly`, `SameSite=Strict` en `Path=/api/v1`. |
| R1-F3 | Beschermde invariant: alleen eigen document- en databasevolumes | `verify-1b.sh` vergelijkt de mounts van api (`<project>_documents`, rw), db (`<project>_db-data`) en web (geen) met `docker inspect`. |
| R1-F4 | Resultaat: geen letterlijke vergelijking van uitvoertekst | `deployed_at` leest de toestand: precies één nieuwe geslaagde handmatige back-up in `backup.jobs`, het bestand bestaat in `/backups`, en de draaiende api bevat de code van de commit (`cksum` tegen `git show`). De persistentiestap leest het JSON-veld `name` (`http-check.mjs --field`). |

Selectie: `sh scripts/verify-select.sh 9b8514b` gaf `check.sh`, `verify-1b`, `verify-release`,
`verify-backup` en `verify-f2.6`. Ze draaiden tegelijk op `80ac877`, met een schone werkboom:

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261116T113604Z.log` |
| `sh scripts/verify-release.sh` | 0 | `artifacts/verify-release-20261116T113604Z.log` |
| `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261116T113604Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261116T113604Z.log` |

Beslissende uitvoer:

- verify-release stap 4: `committed_deploy --check --require-backup` gaf exit 2 en de release weigerde daarop.
- verify-1b: mounts api `…_documents:/data/documents:rw=true`, db `…_db-data:/var/lib/postgresql:rw=true` en web leeg.
  Cookieattributen: `httponly`, `max-age=2592000`, `path=/api/v1`, `samesite=strict`; geen `domain`.

`check.sh` heb ik niet gedraaid; die draait de server.

- Zelfcontrole: geen nieuwe punten. `R1-F2` en `R1-F3` herstellen ook het open punt hierboven
  over de geschrapte mountcontroles, voor zover het de volumes betreft. De UID-controles blijven geschrapt.

## Herstelronde 2 (R2-F1 en R2-F2)

Commit `34ad40a`; herstelbasis `f2698e1`.

| Bevinding | Geschonden regel | Herstel |
|---|---|---|
| R2-F1 | Resultaat: structurele controles, geen afhankelijkheid van opmaak | `verify-f2.6.sh` en `verify-backup.sh` vragen het ID op met `http-check.mjs --field id` (`JSON.parse`) en eisen een UUID-vorm op de `FIELD`-regel. De verwante requestteller in beide scripts leest `requests` nu met `r.json()` in plaats van een `sed` op `"requests":`. |
| R2-F2 | Resultaat: geen toolversiestap | De stap "Omgeving vastleggen" (`docker version`, `docker compose version`) is uit `verify-deploy.sh` verwijderd. |

Nagelopen op hetzelfde probleem: alle overgebleven verify-scripts en hulpscripts. Overige
JSON-lezers gebruiken al een parser (`json.load` in de live-scripts, `response.json()` in
`company-data-read.mjs` en de Node-hulpcode in `verify-backup.sh`, `--field` in
`verify-1b.sh`). `verify-f2.6.sh` vergelijkt `parameters::text` uit PostgreSQL: dat is
databasetoestand in de vaste `jsonb`-weergave, geen API-antwoord; ongewijzigd.

Reproductie uit review #2042, eenmalige proef `artifacts/r2-json-parsers.sh`, exit 0, log
`artifacts/r2-json-parsers-20261116T114652Z.log`. Een lokale server geeft hetzelfde object
compact, met extra witruimte en regeleinde, en met `name` vóór `id`. De parserregel wordt
letterlijk uit elk script gelezen:

- `verify-f2.6.sh` en `verify-backup.sh`: alle drie varianten geven
  `id=0f8d2c3e-1b4a-4c5d-9e6f-7a8b9c0d1e2f`; de teller geeft compact en met witruimte `7`.
- De oude parser gaf voor de witruimte- en volgordevariant een leeg ID.

Selectie: `sh scripts/verify-select.sh f2698e1` gaf `check.sh`, `verify-deploy`,
`verify-backup` en `verify-f2.6`. Ze draaiden tegelijk op `34ad40a`, met schone werkboom
(`Bronversie 34ad40a…, werkboom schoon`):

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/verify-deploy.sh` | 0 | `artifacts/verify-deploy-20261116T114703Z.log` |
| `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261116T114703Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261116T114703Z.log` |

Beslissende uitvoer:

- verify-f2.6: `FIELD 8e10f505-…`, daarna leveranciersrequests 0, 4, 4, 4 en `F2.6 VERIFICATIE GESLAAGD`.
- verify-backup: `FIELD 213789de-…`, `EODHD-herstel: dezelfde data en geen extra leveranciersrequests (2)`, `ALLE CONTROLES GESLAAGD`.
- verify-deploy: geen `docker version` of `compose version` meer in het log; `ALLE CONTROLES GESLAAGD`.

`check.sh` en de integratiesuite heb ik niet gedraaid; die draait de server. De betaalde
live-proef `verify-f2.9-live.sh` blijft voor de acceptatiefase.

- Zelfcontrole: geen nieuwe punten.

<!-- promptmanager-loop-run-trace run=161 -->
## Runspoor looprun #161

Dit runspoor vat het opgeslagen bewijs van looprun #161 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 161
- Keten: `Implementation loop`
- Branch: `delivery/run-161-verify-kern` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `5346cba9f7e2`, spec `2e6d1d00daa6`

### Release

- Releasecommit: `061aab84a95e`
- Mergecommit: `76a228924b8e`
- Gedeployde commit: `76a228924b8e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5346cba9f7e2`, spec `2e6d1d00daa6`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5346cba9f7e2`, spec `2e6d1d00daa6`
- Eerdere controlerondes: 2

### Hoofdbranch

- Hoofdbranch `a5487efe132d` samengevoegd vóór de review: merge `9b8514b765d7`
- Controles op het samengevoegde resultaat (item #2035): uitkomst green

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `963489a01e04`, spec `2e6d1d00daa6`, bevindingen: 4
  - hoog: De back-upvoorwaarde wordt niet meer onderscheidend getest: 'release main' geeft ook zonder deze voorwaarde exit 2 omdat main niet in zichzelf mag worden gemerged ('scripts/release.sh:222'), terwijl de oorspronkelijke directe controle op 'deploy.sh --require-backup' eveneens is verwijderd.
  - hoog: De verwijderde controle op een host-only sessiecookie heeft geen vervangende dekking: deze stappen controleren alleen status en cookiewaarde, 'http-check.mjs:38-40' verwijdert alle attributen en 'backend/tests/test\_http.py:165-169' controleert geen afwezigheid van Domain, waardoor een eerder bewaak…
  - hoog: De oorspronkelijke controles op uitsluitend eigen document- en databasevolumes zijn verdwenen zonder vervanging: 'verify-backup.sh:178-187' controleert alleen bind-mounts en regels 218-221 alleen de back-upcontainer, waardoor koppeling van api of db aan een vreemd named volume niet meer wordt gedet…
  - hoog: De vereiste verwijdering van uitvoertekstvergelijkingen is onvolledig: 'deployed\_at' blijft de letterlijke deploymelding vergelijken en de persistentiecontrole zoekt een exacte JSON-serialisatie, zodat gewijzigde formulering of JSON-witruimte bij dezelfde toestand nog steeds de verificatie laat fal…
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `93890deee174`, spec `2e6d1d00daa6`, bevindingen: 2
  - hoog: De verwijdering van opmaakafhankelijke controles blijft onvolledig: beide sed-parsers eisen dat het API-antwoord letterlijk begint met {"id":"; een uitgevoerde proef met dezelfde JSON-velden maar extra witruimte of een andere veldvolgorde levert een leeg ID op en laat de verificatie falen, terwijl …
  - middel: De afzonderlijke stap met verplichte Docker- en Compose-versiecommando's is blijven staan, hoewel Resultaat toolversiestappen expliciet uitsluit van alle overgebleven verify-scripts.
  - Tegelijk met de controles (item #2040): controles green in 110 s, review in 233 s
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `5346cba9f7e2`, spec `2e6d1d00daa6`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2045): controles green in 80 s, review in 138 s

### Acceptatieproeven

- Versie `061aab84a95e`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-16 12:54:05: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
