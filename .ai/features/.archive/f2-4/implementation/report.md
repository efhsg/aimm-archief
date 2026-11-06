# F2.4 — Uitvoering en overdracht

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), run #96, 6 november 2026,
in worktree `aimm-delivery-run-96-f2-4` (eigen Compose-project `pm36-wt137-e96187`; niet
tegen `aimm-dev`). Alle bestanden synthetisch.

**Uitkomst.** De documentketen werkt van dossier tot Evidence-opslag en back-up; beide
verplichte bouwcontroles zijn groen. De eerdere blokkade (twee beschermde verify-scripts
kenden het documentvolume niet) is opgelost in de reparatieronde hieronder, met
toestemming van de eigenaar; beide officiële scripts zijn nu groen.

## Gewijzigde bestanden

- `backend/migrations/versions/0006_documents.py`: tabel `evidence.documents`, uniek op
  (`security_id`, `sha256`), checks op type, grootte (1 B–50 MB), SHA-256 en naamlengte;
  `aimm_app` alleen `SELECT, INSERT`. Geen bestaande tabel gewijzigd.
- `backend/src/aimm/evidence/contracts.py`: `Document`, `DocumentUpload`,
  `DocumentAdded`, `DocumentDownload`, grenzen en fouten.
- `backend/src/aimm/evidence/api.py`: regels voor type/grootte/naam, `add_document`,
  `documents`, `open_document`; opslagpoort `_DocumentFiles`.
- `backend/src/aimm/evidence/adapters/postgres.py`: metadata; `ON CONFLICT DO NOTHING`
  plus herlezen voor gelijktijdige toevoegingen.
- `backend/src/aimm/evidence/adapters/files.py` (nieuw): opslag op inhoudshash,
  tijdelijk bestand + fsync + atomaire hernoeming, 0644/0755, pad-oplossing binnen de map.
- `backend/src/aimm/application/{config,bootstrap,use_cases,http}.py`: documentmap,
  samenstelling, use-cases (aandeel via Securities) en routes
  `GET/POST /api/v1/securities/{id}/documents`, `GET …/documents/{document_id}`.
- `backend/tests/test_document_rules.py`, `test_document_files.py`,
  `test_documents_integration.py` (nieuw) en één toegangstest in `test_http.py`.
- `compose.yaml`, `docker/backend.Dockerfile`, `docker/backup.sh`: volume `documents`
  (api lezen/schrijven, backup alleen lezen), map van UID 1000, kopie na elke dump.
- `frontend/next.config.ts`: `experimental.proxyClientMaxBodySize: "51mb"` op de
  bestaande rewrite (zie 50 MB hieronder).
- `frontend/src/components/security-documents.tsx` (nieuw), `security-dossier.tsx`,
  `lib/api-client.ts`, `app/globals.css`, `generated/` (via `sh scripts/api-types.sh`).
- `README.md`, `ARCHITECTURE.md`, `project/aimm_techstack.md`, `project/aimm_todo.md`.
- `scripts/verify-1b.sh`, `scripts/verify-backup.sh`: alleen de mountcontroles (zie
  [Reparatieronde](#reparatieronde-mountcontroles)).

## Keuzes binnen het plan

- Upload als ruwe body (geen `python-multipart`; `pyproject.toml` ongewijzigd). De route
  leest ASGI-berichten tot 50 MB; `Content-Length` > 50 MB of meer bytes geeft 413, een
  afgebroken upload 400 (eerst gaf `ClientDisconnect` een 500 met traceback).
  `starlette` wordt niet direct geïmporteerd: het is geen gedeclareerde dependency.
- De bestaande guard bleef ongewijzigd: een POST buiten `/securities` eist al alleen de
  Origin; de uploadroute controleert haar eigen typen.
- Bestandsnaam: alleen de laatste component, zonder Unicode-categorie C (besturing,
  opmaak zoals U+202E), hoogstens 255 tekens; nooit in het pad. Download met
  `attachment`, ASCII-terugvalnaam plus `filename*=UTF-8''…`, `nosniff`.
- Ontbrekend bestand of verwijzing buiten de map: 500 met de melding "Het bestand van
  dit document ontbreekt in de documentopslag." en request-ID, foutregel in het log;
  geen traceback, geen 200.
- Back-up: kopie ná de dump, naar een tijdelijke naam, SHA-256 tegen de bestandsnaam
  gecontroleerd, dan hernoemd; buiten rotatie en `backup.files`. Een mislukte kopie
  laat de databaseback-up slagen en staat in het log.

## Bewijs per acceptatiecriterium

| Criterium | Bewijs |
|---|---|
| `sh scripts/check.sh` exit 0 | Eindstand: exit 0, `LAAG 1 GESLAAGD`; `artifacts/f2-4-check-final.log` |
| `docker compose run --build --rm test` exit 0 | Eindstand: exit 0, 13 passed (5 nieuw); `artifacts/f2-4-test-final.log` |
| Twee aandelen, elk alleen eigen document | `test_each_dossier_shows_and_returns_only_its_own_unchanged_document`; via web: `artifacts/f2-4-web-proof.log` ("dossier A/B toont alleen eigen document") |
| Bytes en SHA-256 gelijk | Zelfde test (PDF met NUL/0xFF/CRLF); via web 50 MB byte-voor-byte gelijk |
| Onbekend document 404; ander aandeel 404 zonder inhoud | Zelfde test (`Document niet gevonden`, geen inhoud); via web HTTP 404 |
| Verwijzing buiten de map (`..`, absoluut, symlink) geeft fout, ook als het pad bestaat | `test_missing_file_or_reference_outside_the_map_gives_an_explained_error` (verwijzing in de database gezet, bestand buiten de map bestaat: 500, inhoud niet terug); `test_document_files.py` ook voor symlink, `""` en `.` |
| Ontbrekend bestand: verklaarbare melding, geen 200 | Zelfde integratietest (500, melding, geen `Traceback`) |
| Leeg, > 50 MB, ander type, nep-PDF, ongeldige UTF-8 geweigerd zonder metadata | `test_refusals_leave_no_metadata_and_no_file` (0 rijen, geen bestand); regels in `test_document_rules.py`; browser: "Het bestand is leeg.", "Geen geldige PDF…" |
| Onveilige bestandsnaam beïnvloedt het pad niet en is veilig in lijst/download | `test_unsafe_filename_never_reaches_the_storage_path` (CR/LF, BEL, `../`, `"`, `;`, é: enig bestand op hashpad, geen extra header, exacte `Content-Disposition`); React toont de naam als tekst |
| Onbekend aandeel 404, niets opgeslagen | `test_refusals_leave_no_metadata_and_no_file` (404 `Effect niet gevonden`, 0 rijen, geen bestand) |
| Zonder sessie of met verkeerde Origin niet mogelijk | `test_documents_need_access_and_the_web_origin_like_other_routes` (401/403, met sessie en Origin door de guard); via web: verkeerde Origin 403, zonder sessie 401 |
| Tweemaal, ook gelijktijdig, één document | `test_same_file_twice_also_concurrently_gives_one_document_per_dossier` (4 threads achter een barrière: één ID; daarna 200 met zelfde ID; ander aandeel eigen document; 2 rijen) |
| Back-up: elk bestand in de bestemming met dezelfde SHA-256 | `artifacts/f2-4-backup-proof.log`: lijsten met SHA-256 van documentmap en `/backups/documents` gelijk; naam = SHA-256 gecontroleerd |
| Mislukte kopie zichtbaar in het log; volgende back-up kopieert alsnog | Zelfde log: bestand tijdelijk 0600 → `Documentkopie mislukt …`, `Documentkopie onvolledig: 1 mislukt …`, back-up zelf `succeeded`; volgende back-up `Documenten gekopieerd: 1` |
| Oudere databaseback-up hersteld: documenten te openen | Zelfde log: document toegevoegd na de back-up, herstel via de API (3 → 2 documenten), beide documenten uit de back-up HTTP 200 met gelijke SHA-256 |
| 50 MB via de web-ingang heel heen en terug | `artifacts/f2-4-web-proof.log`: via `web:3000` (Next.js-rewrite) met sessiecookie en Origin, 52 428 800 bytes: upload 201, SHA-256 gelijk, download byte-voor-byte gelijk; 50 MB + 1 byte: 413 met melding |
| Rustig en bruikbaar, ook op telefoonbreedte | Chromium 390 px (`artifacts/f2-4-browser.out`, `…-telefoon.png`): lege melding, toevoegen, "stond al in dit dossier", foutmeldingen, download. Het documentblok past; de bestaande tabel Bedrijfsdata (F2.6) is breder dan 390 px (461 px), buiten deze opdracht |

**50 MB via de web-ingang.** De eerste proef faalde: de Next.js-rewrite buffert een
requestbody standaard tot 10 MB (`Request body exceeded 10MB …`, daarna `socket hang
up`). Hersteld met `experimental.proxyClientMaxBodySize` op dezelfde rewrite; geen
tweede ingang. Daarna slaagde de proef zoals hierboven.

## Commando's en exitstatussen

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/check.sh` (eindstand) | 0 | `artifacts/f2-4-check-final.log` |
| `docker compose run --build --rm test` (eindstand) | 0 | `artifacts/f2-4-test-final.log` |
| Web-proef `artifacts/f2-4-proof/web-proof.mjs` in `e2e` | 0 | `artifacts/f2-4-web-proof.log` |
| Back-upproef `sh artifacts/f2-4-proof/backup-proof.sh` | 0 | `artifacts/f2-4-backup-proof.log` |
| Browsercontrole `artifacts/f2-4-proof/browser.mjs` in `e2e` | 0 | `artifacts/f2-4-browser.out` |
| `sh scripts/verify-backup.sh` (vóór de reparatie) | **1** (stap 7) | `artifacts/verify-backup-20261106T104154Z.log` |
| idem, alleen de mountregel aangepast (kopie via `sh -c`, `scripts/` ongewijzigd) | 0 | `artifacts/verify-backup-20261106T104244Z.log` |
| `sh scripts/verify-1b.sh` (vóór de reparatie) | **1** (stap 16) | `artifacts/verify-1b-20261106T104418Z.log` |
| idem, alleen de mountregel van `api` aangepast | 0 | `artifacts/verify-1b-20261106T104922Z.log` |
| `sh scripts/verify-deploy.sh` | 0 | `artifacts/verify-deploy-20261106T104533Z.log` |
| `sh scripts/verify-f2.1.sh` | 0 | `artifacts/verify-f2.1-20261106T104703Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | `artifacts/verify-f2.6-20261106T104731Z.log` |
| `sh scripts/verify-cleanup.sh` | 0, geen resten | `artifacts/verify-cleanup-20261106T105354Z.log` |

De verify-scripts testen alleen een gecommitte HEAD. Ze draaiden op een tijdelijke
lokale commit (`f962d7c`, code gelijk aan de eindstand op één niet-gebruikte
configuratiemapping na, die daarna is verwijderd); die commit is met
`git reset --soft` teruggedraaid. Niets is gecommit, gepusht of gemerged.
`verify-select.sh main` selecteert: check, test, verify-1b, verify-deploy,
verify-backup, verify-f2.1 en verify-f2.6; alle zijn gedraaid.

## Open punten

1. ~~Beschermde verify-scripts~~: opgelost, zie
   [Reparatieronde](#reparatieronde-mountcontroles).
2. Acceptatietest door Erwin op `aimm-dev` na de release (spec); F2.4 en F2.1 niet
   afgevinkt in de todo.
3. `aimm-dev` krijgt bij deploy een nieuw leeg volume `documents`; de map
   `/srv/aimm-backups/documents` maakt de back-updienst zelf aan.
4. Buiten scope gezien: de tabel Bedrijfsdata (F2.6) is op 390 px breder dan het scherm.

## Zelfcontrole

Op `git diff main` en de nieuwe bestanden: 1 punt hersteld (YAGNI: ongebruikte
omgevingsvariabele `AIMM_DOCUMENTS_DIR` verwijderd). Daarvoor tijdens het bouwen
gevonden en hersteld: 10 MB-grens van de rewrite en de 500 bij een afgebroken upload.

- Correct: normaal pad (upload, lijst, download) en faalpaden (weigering, ontbrekend
  bestand, verwijzing buiten de map, afgebroken upload, mislukte back-upkopie met herstel)
  doorgelopen en bewezen; tijdelijke bestanden worden bij een fout verwijderd.
- Consistent: README, ARCHITECTURE, techstack en todo volgen de nieuwe back-upomvang.
- Compleet: `grep` op "alleen de database" en `AIMM_DOCUMENTS_DIR`: geen verouderde
  vermelding.
- DRY/KISS: geen nieuwe dependency en geen generiek opslagframework; één poort voor
  bestanden naast de bestaande opslagadapter.

## Reparatieronde: mountcontroles

**Toestemming.** De eigenaar antwoordde "ja" op het aanpassen van de beschermde scripts;
de regisseur beperkte dat tot uitsluitend de mountcontroles in `scripts/verify-1b.sh`
en `scripts/verify-backup.sh`. Geen productcode, spec of andere controle gewijzigd.

**Wijziging.**
- `verify-1b.sh`: `web` houdt de controle `0 mounts`. `api` moet precies
  `1 mounts: volume:<project>_documents:/data/documents:rw=true` hebben.
- `verify-backup.sh`: de mounts van `backup` worden per regel gesorteerd (de volgorde van
  `docker inspect` ligt niet vast) en exact vergeleken met
  `volume:<project>_backups:/backups:rw=true` en
  `volume:<project>_documents:/documents:rw=false`. Elke extra, ontbrekende of
  schrijfbare documentmount faalt.
- De `db`-controle en alle overige stappen zijn ongewijzigd.

**Bewijs.** Officiële scripts, ongewijzigd aangeroepen, op een tijdelijke lokale commit
`7388c14` (eindstand van de werkboom inclusief de scriptwijziging). Elk draaide in een
eigen wegwerpproject `aimm-verify-*`, niet tegen `aimm-dev` of de worktree-stack, en
ruimde dat zelf op. Daarna `git reset --soft HEAD~1` en `git reset`: HEAD weer `2b0d549`,
de werkboom gelijk aan daarvoor. Niets gecommit, gepusht of gemerged.

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/verify-1b.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-1b-20261106T105809Z.log` |
| `sh scripts/verify-backup.sh` | 0, `ALLE CONTROLES GESLAAGD` | `artifacts/verify-backup-20261106T110057Z.log` |
| `sh scripts/check.sh` (na het terugdraaien) | 0, `LAAG 1 GESLAAGD` | `artifacts/f2-4-repair-check.log` |

**Zelfcontrole** (op de scriptdiff): geen nieuwe punten.
- Correct: in de logs staan voor `api` de regel `1 mounts: …_documents:/data/documents:rw=true`
  en voor `backup` `…_backups:/backups:rw=true` en `…_documents:/documents:rw=false`.
  Een extra mount of `rw=true` op documenten maakt de exacte vergelijking onwaar.
- Consistent/Compleet: `verify-select.sh --check` in `check.sh` groen; er is geen
  verwijzing naar de oude verwachting `0 mounts` voor `api` of `1 mounts` voor `backup`.
- KISS/YAGNI: alleen de twee mountcontroles aangepast; geen nieuw script of helper.

## Afhandeling review R1-F1

De todo (`project/aimm_todo.md`, regel Tiptap-notities, documentopslag en zoeken) noemde
de mountcontroles nog als open blokkade. Bijgewerkt: de mountcontroles zijn groen (zie
[Reparatieronde](#reparatieronde-mountcontroles)); open blijven de acceptatie door Erwin
op `aimm-dev`, notities (F2.2) en zoeken (F2.3). F2.4 en F2.1 zijn niet afgevinkt.
Alleen documentatie gewijzigd; geen testruns.
