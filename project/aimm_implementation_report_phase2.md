# AIMM — Implementatieverslag fase 2 (archief)

Voorgaande uitvoering en auditherstel: [archief fase 1](aimm_implementation_report_phase1.md).

## Deploy van aimm-dev (Claude, 2 november)

Branch `feature/deploy-script` (`65c2ad0`), worktree via de PromptManager-tool. Niet
gemerged; aimm-dev is niet gebruikt of gewijzigd.

`scripts/deploy.sh` weigert (exit 2, geen log) buiten de hoofdmap, buiten `main`, met
niet-gecommitte of niet-gevolgde bestanden, of bij afwijking van `origin/main` (na
`git fetch origin main`). Daarna: back-up als `manual`-aanvraag in `backup.jobs`, die
de back-updienst uitvoert; bouwen, `db` starten, `run --rm migrate`, `up -d --wait
--remove-orphans`, readiness, oude images van het project weg en een controle dat
alleen de draaiende diensten over zijn. Zonder databasevolume of schema: geen back-up.
Bij een fout: exit 1 met reden en back-up, geen herstel.

Keuzes: `BUILDX_NO_DEFAULT_ATTESTATIONS=1`, omdat de standaard provenance-attestatie
(met bouwtijd) bij gelijke inhoud een nieuw image-ID gaf (gelijke config-digest, andere
manifest-list); de eerste proef ving dat. `.claude/settings.local.json` in `.gitignore`,
anders weigert deploy in de hoofdmap op dat niet-gevolgde bestand. `verify-lib.sh` ruimt
ook hulpmappen (`$scratch`, alleen onder `artifacts/.`) en dangling images met het
projectlabel op.

| Controle | Commando | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `check-20261102T165915Z.log` |
| Deploy | `sh scripts/verify-deploy.sh` | 0 | `verify-deploy-20261102T165929Z.log`, deploylogs `…-deploy-1.log` t/m `-4.log` |
| Fase 1 | `sh scripts/verify-1b.sh` | 0 | `verify-1b-20261102T170127Z.log` |
| Back-up (gedeelde `verify-lib.sh`) | `sh scripts/verify-backup.sh` | 0 | `verify-backup-20261102T170553Z.log` |

Verify-deploy: eerste deploy op een leeg project zonder back-up; tweede deploy met
testdata: data intact, precies één nieuwe back-up (met de testdata), schema op head,
containers en images gelijk; vijf weigeringen zonder enige wijziging; deploy na een
nieuwe commit: nieuwe backend-image, oude weg, alleen vier draaiende containers; een
falende migratie: exit 1 in stap 3 met de back-up, schema 0003, `api` en data
ongewijzigd, readiness 200; geen geheimen in de deploylogs.

Een eerdere verify-batch heb ik hard gestopt; de opruimtrap draaide niet. Het
wegwerpproject `aimm-verify-20261102t165822z-67946e` heb ik met de hand opgeruimd
(`down --volumes`, claims, images, hulpmappen); daarbij ook `docker volume prune -f`
(alleen anonieme volumes; `aimm-dev_db-data` bleef). Open: review door Erwins
reviewer; na de merge de eerste deploy van aimm-dev. Die bouwt zonder attestatie en
geeft dus eenmalig andere image-ID's.

### Herstel na de review (Claude, 2 november)

Review van `65c2ad0` door Erwins reviewer: FAIL op één punt. `deploy.sh` toetste niet of
het de juiste Engine bereikt; op de host-Docker ontbreekt `aimm-dev_db-data`, zodat het
"nieuw project" koos en een lege aimm-dev startte. Herstel `13866ff`: zet `.env`
`AIMM_BACKUP_DIR` en ontbreekt het volume op de bereikte Engine, dan weigert het vóór
elke wijziging (exit 2, met `DOCKER_HOST` en de runner in de melding). README noemt
waar de deploy draait.

| Controle | Commando | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `check-20261102T172033Z.log` |
| Deploy, nu met de weigering zonder container, volume, netwerk, image of log | `sh scripts/verify-deploy.sh` | 0 | `verify-deploy-20261102T172047Z.log` |

Open: herbeoordeling van dit punt; daarna merge en de eerste deploy van aimm-dev.

### Merge, eerste deploy en opruimen (Claude, 2 november)

Review PASS op `65c2ad0` en `13866ff`. Merge `ea176fd` (`--no-ff`): `check.sh` op main
exit 0 (`check-main-deploy-20261102T172546Z.log`), CI van main success (run
41491138297).

Eerste deploy van aimm-dev in de runner (`DOCKER_HOST` naar de agent-Engine):
`sh scripts/deploy.sh` exit 0, log `deploy-20261102T172703Z.log` (in `artifacts/` van
main). Back-up `/srv/aimm-backups/aimm-20261102T172708Z-manual.dump`; schema bleef 0003
(geen upgrade), readiness `200 {"status":"ready"}`. Alle vier images kregen een nieuw ID;
`api` en `web` zijn opnieuw gebouwd en vervangen. `db` en `backup` hebben dezelfde
inhoud en draaien in hun oude containers door, nu op een image-ID dat niet meer in de
lijst staat. Daarna alleen de vier draaiende containers, geen dangling images van het
project; `docker images -a` toont alleen getagde images.

Worktree 124 had geen `.env` en geen Compose-project, dus geen `docker compose down`.
`worktree/remove` (exit 0): verwijderd met de branch, logs bewaard in
`/var/www/worktree/promptmanager/yii/runtime/worktree-artifacts/36/feature-deploy-script/20261102T172830Z-124`.

## Eén generator voor env-bestanden (Claude, 2 november)

Branch `verify-setup-env` (`7688471`). Niet gemerged; aimm-dev is niet gebruikt of
gewijzigd. Engine vooraf 13,8 GB vrij, na de runs 8,6 GB (de Playwright-basis staat
weer in de buildcache).

**Oorzaak.** `docker/setup-env.sh` (worktrees) en `create_project` in
`scripts/verify-lib.sh` (verify) schreven elk een env-bestand; verify doorliep
setup-env nooit, waardoor de probe-image uit `compose.yaml` (`ae72e41`) onopgemerkt
bleef. Nu schrijft alleen setup-env een env-bestand. Het kreeg `--env-file`,
`--project` en `--port`; met een optie maakt het alleen een nieuw bestand (bestaat het
al: exit 1), met `--port` leest het geen `.env` van andere worktrees en toetst de probe
alleen dat paar (bezet: exit 3). `create_project` houdt de claim en de
poortreservering via containernamen en roept daarna setup-env aan.

| Controle | Commando | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|
| Laag 1 op `7688471` | `sh scripts/check.sh` | 0 | `check-1-20261102T000632Z.log` |
| Opties: foute invoer (2), bestaand doelbestand (1), bezette poort (3), nieuw bestand (600, project en poorten) | `sh docker/setup-env.sh --env-file … --project … --port …` | zie log | `setup-env-options-20261102T000621Z.log` |
| Faalproef: probe-image weer uit `compose.yaml` (niet gecommit) | `sh scripts/verify-1b.sh` | 1, in stap 1 (wegwerpproject) | `verify-1b-20261102T000719Z.log` |
| Fase 1 | `sh scripts/verify-1b.sh` | 0 | `verify-1b-20261102T000727Z.log` |
| Back-up | `sh scripts/verify-backup.sh` | 0 | `verify-backup-20261102T001354Z.log` |
| Nieuwe worktree zonder `.env`, daarna tweede aanroep; ter vergelijking eerst het script van main | `sh docker/setup-env.sh` | 0, 0 | `setup-env-worktree-20261102T000739Z.log` |

Nieuwe worktree: zowel main als de branch gaven `aimm-aimm-setup-env-proef-7dec`,
8505/18505, rechten 600 en dezelfde sleutels; de tweede aanroep liet `.env` ongewijzigd
(gelijke SHA-256). De faalproef meldt "Geen postgres-image gevonden in
…/db.Dockerfile": alleen de leesregel is teruggezet, niet de foutmelding. Alle drie
verify-runs ruimden hun project volledig op.

CI op `7688471`: run 41366254200, success. Open: review door Erwins reviewer; daarna
merge en het todo-punt afvinken.

### Merge en opruimen (Claude, 2 november)

Review door Erwins reviewer in claude.ai: PASS op `7688471`. Merge `a6f1870` (`--no-ff`,
inclusief verslagcommit `7710048`): `check.sh` op main exit 0
(`check-main-merge-20261102T163836Z.log`), CI van main success (run 41483552318).
aimm-dev niet bijgewerkt: de wijziging raakt alleen scripts.

Worktree `aimm-verify-setup-env` had geen `.env` en geen Compose-project, dus geen
`docker compose down`. Logs gekopieerd naar `artifacts/verify-setup-env/` van main;
daarna `git worktree remove` en `git branch -d` (beide exit 0, eenmalig buiten de
PromptManager-tool omdat de worktree daarvan dateert). Open: de remote branch
`origin/verify-setup-env` bestaat nog uit de tijd vóór "alleen `main` pushen".

## Schijfgebruik van de agent-Engine (Claude, 1 november)

Branch `images-dedup` (`ae72e41`, `20479ef`, `13523cc`). Niet gemerged; aimm-dev is
niet gebruikt of gewijzigd. Engine: Docker 29.9.2 met containerd-snapshotter, 20 GB.

**Oorzaak.** Images van verschillende projecten delen een laag alleen via een treffer
in de buildcache; een stap die opnieuw draait geeft een nieuwe laag, ook bij gelijke
inhoud. Gemeten oorzaken van een misser of extra ruimte:

- De cachesleutel van een `COPY` uit de buildcontext telt de bestandsmodus mee. In main
  staan o.a. `backend/pyproject.toml` en `frontend/src` op 664, in een nieuwe worktree
  op 644: met 664 kreeg de worktree exact de dependencylagen van aimm-dev, met 644
  andere. `COPY --chmod` helpt niet (de bronmodus blijft in de sleutel); een `COPY`
  uit de stage `manifests` wel: modus 644, 664 en 660 en een nieuwe mtime gaven
  dezelfde lagen.
- Na een `--no-cache`-build kiezen latere builds de nieuwe records; de draaiende
  images van aimm-dev delen die pas na hun volgende build (README).
- De e2e-image bevat de Playwright-basis (±2,6 GB uitgepakt) en kostte per project
  3,3 GB echte ruimte (verwijderen gaf 14 155 → 10 847 MB); `--profile tools build`
  en `run --rm e2e` lieten hem staan.
- De afgedwongen lockcheck van pnpm liet per verify-run ±214 MB metadatacache als
  nieuw buildcacherecord achter.
- `backup` erft `VOLUME /var/lib/postgresql` en kreeg per container een anoniem volume.

Daarnaast stopte `setup-env.sh` voor elke nieuwe worktree: het zocht de postgres-image
nog in `compose.yaml` (`ae72e41`).

**Meting** (`df -BM /var/lib/pma-docker` via een container; `docker system df -v` per
stap in de logs):

| Toestand | Vóór (MB) | Na (MB) |
|---|---|---|
| Alleen aimm-dev | 11 222 | 11 449 |
| + worktree: README-doorloop incl. test en e2e, stack draait | 14 856 (+3 634) | A, eerste build met de nieuwe Dockerfiles: 14 096 (+2 647, eenmalig); B, umask 002 (664 zoals main): 14 252 (+156) |
| verify-1b daarbovenop: piek / na afloop | 15 153 (+297) / 15 081 (+225) | 17 636 (+3 384, e2e-image tijdens de run) / 14 256 (+4) |
| verify-backup daarna | — | 14 257 (+1) |

Vóór was de verify-run alleen goedkoop doordat de worktree zijn e2e-image van 3,3 GB
liet staan. Worktree A speelt aimm-dev na de merge: pas als aimm-dev opnieuw gebouwd
is, deelt het de nieuwe dependencylagen.

| Controle | Commando | Exit | Log (in `artifacts/` van main) |
|---|---|---|---|
| Meting vóór / na | zie hierboven | 0 | alleen de steekproef tijdens verify-1b: `images-verify-steekproef.log` |
| Laag 1 op `13523cc` | `sh scripts/check.sh` | 0 | niet bewaard (`LAAG 1 GESLAAGD`) |
| README-doorloop A en B, `run --rm test`, `sh scripts/e2e.sh` | README | 0 | niet bewaard (`1 passed` voor beide) |
| Fase 1 vanuit B | `sh scripts/verify-1b.sh` | 0 | `verify-1b-20261101T213955Z.log` |
| Back-up vanuit B; `backup` heeft alleen zijn volume | `sh scripts/verify-backup.sh` | 0 | `verify-backup-20261101T214429Z.log` |

De logs stonden in `artifacts/` van de worktree en verdwenen met `git worktree remove`.
Teruggezet uit de consoleuitvoer van de runs: beide verify-logs, de vóór-run
`verify-1b-20261101T212654Z.log` en de steekproef; zonder screenshots. De meetlogs met
`docker system df -v` per stap zijn verloren; de cijfers hierboven komen daaruit.
`images.diff` is opnieuw gemaakt (`git diff 8c2b00e...959ca1d^2`).

Open: review; daarna aimm-dev opnieuw bouwen. De Playwright-basis blijft één keer in
de buildcache (±3,6 GB). Bestaande anonieme volumes van aimm-dev (drie losse van 0 B,
plus dat van de huidige `backup`) en oude buildcache zijn niet opgeruimd.

### Review images-dedup (Claude, claude.ai)

Uitgevoerd door Erwins reviewer in claude.ai, op aangeven van Erwin; vastgelegd door de
bouwer.

PASS (t/m `d3f92dd`). Bevinding, als todo-punt: `setup-env.sh` was na de merge van
`feature/db-backup` kapot voor elke nieuwe worktree zonder dat een controle het ving,
omdat verify een eigen env-bestand maakt.

### Merge, aimm-dev en opruimen (Claude, 1 november)

Merge `959ca1d` (`--no-ff`): `check.sh` op main exit 0 (`check-main-images.log`), CI van
main success (run 41355037409). aimm-dev bijgewerkt met `docker compose build`,
`run --rm migrate` (geen upgrade) en `up -d --wait`: readiness `200 {"status":"ready"}`.
`backup` hield daarbij zijn oude anonieme volume (Compose neemt het over bij opnieuw
aanmaken); na `up -d --wait --force-recreate --renew-anon-volumes backup` precies één
mount, `bind:/srv/aimm-backups:/backups` (`aimm-dev-update-images.log`; README).

Opruimen met `docker builder prune -f` (8,0 GB) en `docker volume prune -f` (vier
anonieme volumes van 0 B): `/var/lib/pma-docker` van 13G naar 5,7G gebruikt; alleen
`aimm-dev_db-data` bleef, aimm-dev daarna healthy (`engine-prune-images.log`, logs in
`artifacts/` van main). De Playwright-basis zat in die buildcache; de volgende e2e-run
downloadt hem opnieuw.

## Databaseback-up (Claude, 1 november)

Branch `feature/db-backup`: `2cb73b8` deelt de wegwerpprojectlogica van `verify-1b.sh`
in `scripts/verify-lib.sh`; `0d2a4d7` voegt de back-up toe volgens het
[back-upbeleid](aimm_techstack.md#back-up--vastgesteld). Niet gemerged; aimm-dev is
niet gebruikt of gewijzigd.

**Keuze.** Een aparte Compose-dienst `backup` maakt en herstelt de dumps met de
migratierol, net als `migrate`, en de API legt alleen een aanvraag vast in schema
`backup`. Daarvoor krijgt `aimm_app` alleen leesrecht op dat schema en `INSERT` op de
kolommen `kind` en `file` van `backup.jobs`; dumpen, herstellen en de back-upmap blijven
buiten de API.

| Punt | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 op `0d2a4d7` | `sh scripts/check.sh` | 0 | terminal (`LAAG 1 GESLAAGD`) |
| Back-up automatisch (stap 5) en via het menu (stap 7) | `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261101T151042Z.log`, `…-back-up.png` |
| Rotatie: 30 eigen bestanden + 1, de oudste weg, vier vreemde bestanden blijven (stap 8) | idem | 0 | idem |
| Herstel via het menu; data gelijk aan de back-up; `pre-restore` bevat de stand van vóór herstel (stap 9); mislukt herstel laat de data staan (stap 10) | idem | 0 | idem, `…-herstel.png` |
| Niet-main: volume `backups`; met `AIMM_BACKUP_DIR` weigert de dienst en blijft de testmap leeg (stappen 5 en 6) | idem | 0 | idem |
| Rechten `aimm_app` op schema `backup` (stap 4) | idem | 0 | idem |
| Fase 1 na de refactor | `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261101T151144Z.log` |

Daarnaast handmatig in de eigen worktree-instantie: herstel van de oudste van 30
back-ups slaagt; die wordt pas na het herstel weggeroteerd.

### Geen bind-mounts van projectbestanden (Claude, 1 november)

Besluit van Erwin: de agent-Engine krijgt geen hostpaden van projecten meer. Daarom:
`docker/db-init.sh` zit in de image `<project>-db` (`docker/db.Dockerfile`, stage `db`;
de back-upimage is daar stage `backup`). De lockfilecontrole is de build-stap
`lockcheck` in beide Dockerfiles, zonder `-v`. Main schrijft back-ups naar
`AIMM_BACKUP_DIR=/srv/aimm-backups`; worktrees en verify gebruiken het volume
`backups`. De rotatie blijft in `docker/backup.sh`. De weigertoets van verify-backup
zet `AIMM_BACKUP_DIR` alleen in de omgeving van de container en mount niets.

Uitgevoerd vanaf de host met `DOCKER_HOST` naar de agent-Engine; laag 1 in de
PromptManager-runner (`docker exec -u appuser promptmanager-pma_queue-1`).

| Punt | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `artifacts/check-nobind.log` |
| `docker compose config`: zonder `AIMM_BACKUP_DIR` alleen de volumes `db-data` en `backups`; met `/srv/aimm-backups` precies één bind-mount op `/backups` (stap 2); niet-main weigert, `/backups` ongewijzigd (stap 7); rest van de back-up zoals hierboven | `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261101T170859Z.log` |
| Lockfiles via `lockcheck` (`Resolved 43 packages`, pnpm `Done`); `db` alleen `volume:…_db-data:/var/lib/postgresql`; rollen uit de image; `api`/`web` 0 mounts | `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261101T171015Z.log` |
| `lockcheck` faalt bij een manifest dat niet bij de lock past (kopie met extra dependency) | `docker build --target lockcheck` per Dockerfile | 1 en 1 | terminal |

### Review: containerroot en schemaversie bij herstel (Claude, 1 november)

Naar aanleiding van Erwins review. `backup` draait als containerroot met `cap_drop: ALL`:
op de rootless agent-Engine is dat `pma-docker`, de eigenaar van `/srv/aimm-backups`
(UID 999 was daar een sub-UID). De image maakt `/backups` als root met modus 700. Een
volume van een andere eigenaar weigert de dienst met een melding (schrijfproef bij de
start). Herstel van een back-up met een andere Alembic-versie dan de database weigert
`docker/backup.sh` vóór enige wijziging, en het menu toont de melding. Een bestand zonder
leesbare versie wordt ook geweigerd. Een mislukt herstel test verify-backup nu met een
geldige back-up die een afhankelijke view laat falen. Een leeg bestand kan die test niet
meer dienen, want dat wordt al vooraf geweigerd.

| Punt | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` (runner) | 0 | `artifacts/check-root-version.log` |
| `backup`: UID 0, `CapEff` 0, `/backups` `0 700`, dump `0 644` (stap 6); andere schemaversie (back-up 0002, database 0003) geweigerd in het menu, data, versie en back-ups ongewijzigd (stap 11, `…-weigering.png`); onleesbaar bestand geweigerd (stap 12); mislukt herstel teruggedraaid, view nog aanwezig (stap 13) | `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261101T173515Z.log` |

`verify-1b.sh` is na deze review niet opnieuw gedraaid: het start `backup` niet, en de
rest van compose en de images is ongewijzigd sinds de run van 17:10.

Open punten:

- `/srv/aimm-backups` bestaat nog niet, op de host noch in de agent-Engine (`bind
  source path does not exist`). De map moet van `pma-docker` zijn; schrijven door main
  is daarom niet getoetst.
- Na de merge: `AIMM_BACKUP_DIR=/srv/aimm-backups` in de `.env` van main zetten en
  aimm-dev bijwerken, ook `db` naar de image `aimm-dev-db` (README:
  [Back-up en herstel](../README.md#back-up-en-herstel)).
- Een `backups`-volume van een bestaande worktree-instantie (eigenaar 999) is niet meer
  schrijfbaar; de dienst weigert dan met een melding (README: Probleemdiagnose). Dat
  geldt ook voor de eigen instantie van deze worktree (`aimm-aimm-db-backup-e98d`).
  Main heeft nog geen `backups`-volume.

### Review db-backup (Claude, claude.ai)

Uitgevoerd door Erwins reviewer in claude.ai, op aangeven van Erwin; vastgelegd door de
bouwer.

PASS op de code (t/m `34edd54`). Toegang, rechten van `aimm_app`, rotatie, weigering bij
een andere schemaversie, herstel in één transactie en het ontbreken van bind-mounts van
projectpaden zijn in de bron gecontroleerd. Kanttekeningen: `aimm_app` kan ook `daily`
aanvragen (onschuldig); `backup.sh` niet verder laten groeien; de e2e-image per worktree
blijft groot. Controles door de bouwer vóór de merge.

### Controles na de review en vóór de merge (Claude, 1 november)

Alles op `2334bcc` (reviewcommit 18:18:52Z), vóór de merge `fb707d2` (18:35:46Z). Een
eerste verify-ronde faalde op een volle agent-Engine (`no space left on device`) en
daarna op een handmatige prune halverwege de run; geen codefout.

| Controle | Exit | Log (in `artifacts/` van main) |
|---|---|---|
| `sh scripts/check.sh` (runner, 18:19Z) | 0 | `check-premerge.log` |
| `sh scripts/verify-1b.sh` (18:30–18:34Z) | 0 | `verify-1b-20261101T183046Z.log` |
| `sh scripts/verify-backup.sh` (18:34–18:35Z) | 0 | `verify-backup-20261101T183412Z.log` |
| Branch-CI "Controle" | success | run 41335978957 |

Na de merge: `check.sh` op main exit 0 (`check-main.log`), CI van main success (run
41337486461, `7ea6f69`). aimm-dev bijgewerkt zonder `AIMM_BACKUP_DIR`: migratie
`0002 -> 0003`, readiness 200, seeddata aanwezig, `backup` maakte
`aimm-20261101T183846Z-daily.dump` in het volume `aimm-dev_backups`
(`aimm-dev-update-20261101.log`).

### Main schrijft naar `/srv/aimm-backups` (Claude, 1 november)

`/srv/aimm-backups` bestond al op de host van de agent-Engine: leeg, in een container
eigenaar UID 0 (`pma-docker`). `AIMM_BACKUP_DIR=/srv/aimm-backups` in de `.env` van main
gezet; alleen `backup` opnieuw aangemaakt.

| Stap | Commando | Exit | Uitkomst |
|---|---|---|---|
| Dienst opnieuw | `docker compose up -d --force-recreate --wait backup` | 0 | bind-mount `/srv/aimm-backups:/backups`; `Database bereikbaar` |
| Handmatige back-up via de API (`POST /api/v1/backups`, Bearer, als het menu) | Python in `api` | 0 | 202, aanvraag 2 `succeeded`: `aimm-20261101T195948Z-manual.dump`, 8737 bytes; ook in `GET` |
| Bestand in de map | `docker compose exec backup ls -ln /backups` | 0 | eigenaar UID 0, dienst `uid=0`; ook zichtbaar via een losse bind-mount van de hostmap |
| Oud volume weg | `docker volume rm aimm-dev_backups` | 0 | bevatte alleen `aimm-20261101T183846Z-daily.dump` van vandaag |

Logboek: `docker compose logs backup` (terminal). De dagelijkse back-up van vandaag was
al geslaagd, dus de eerste `daily` in de nieuwe map volgt op 2 november (UTC).

## Identiteit en dossierbasis F2.1 (Codex, 2 november 2026)

**Status:** gebouwd en geverifieerd in de eigen PromptManager-worktree
`/projects/aim/aimm-feature-f2-1-security-identity`, branch
`feature/f2.1-security-identity`. De oorspronkelijke review en het herstel staan
onder [Verwerking review F2.1](#verwerking-review-f21-codex-3-november-2026);
merge en deploy staan open.
Dit is de identiteitbasis van F2.1; notities en documenten blijven buiten deze opdracht.

Implementatiecommits: `774a7d7` (identiteit, API/UI en controles) en `ec295b3`
(directe Playwright-import in de browserproef), plus `0e2bda2`
(lijsttelling in de fase-1-proef). Er is niets gepusht.

### Gedrag en afbakening

Securities bezit nu ISIN en aandelenklasse op het effect, meerdere noteringen met
MIC, ticker, ISO 4217-valuta en decimale koerseenheid, en leveranciersidentifiers per
notering met geldigheid. Elke onderneming, elk effect en elke notering heeft een
eigen UUID. Leverancier plus code is uniek, ook voor een afgelopen geldigheid.
Het pakket `iso4217` is via `uv add` toegevoegd; de lockfilediff bevat alleen deze
nieuwe dependency (gelockt op `1.16.20260101`).

`POST /api/v1/securities` maakt het geheel in één transactie aan. De module valideert
alle invoer en controleert bestaande sleutels vóór de eerste write. Unieke
constraints vangen daarnaast concurrerende invoer af; Application vertaalt bekende
conflicten pas na rollback. Het formulier bewaart invoer bij fouten en biedt meerdere
noteringen en per notering één optionele leveranciersidentifier. De API accepteert
meerdere identifiers. Het dossier op `/aandelen/<UUID>` toont uitsluitend de lokale
identiteit en noteringen. Er zijn geen leveranciersaanroepen, notities of documenten.

De voorwaartse migratie `0004` behoudt bestaande fictieve records en identifiers.
Alleen fictieve effecten mogen via het bestaande seedpad zonder ISIN blijven.
De oude platte noteringsvelden blijven compatibel; `listings` is de volledige
verzameling. De nieuwe [verificatie](../scripts/verify-f2.1.sh) deelt uitsluitend de
wegwerpprojectlogica met andere stappen. `verify-1b.sh` selecteert nu expliciet zijn
bestaande seedtest en telt effecten via de lengte van de JSON-lijst in plaats van
ieder genest `id`-veld te tellen; fase 1 krijgt geen nieuwe controles. `verify-deploy.sh`
gebruikt de actuele schemahead voor zijn foutmigratie in plaats van hardcoded `0003`.

### Bewijs vóór review

Alle onderstaande logs staan in `artifacts/` van de genoemde worktree, buiten Git.
De uitvoeringen gebruiken uitsluitend eigen wegwerpprojecten; aimm-dev is niet als
testdoel gebruikt.

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/check.sh` | 0 | `check-f2.1.log` — 22 tests, lint, typen, importgrenzen, frontend en API-typedrift groen |
| `sh scripts/verify-1b.sh` | 0 | `verify-1b-20261102T221802Z.log` — volledige fase-1-doorloop en browser-smoketest groen; opruiming volledig |
| `sh scripts/verify-f2.1.sh` | 0 | `verify-f2.1-20261102T221343Z.log` — 4 integratietests en API/UI-proef groen; opruiming volledig |
| `sh scripts/verify-backup.sh` | 0 | `verify-backup-20261102T221436Z.log` — back-up/herstel groen; opruiming volledig |
| `sh scripts/verify-deploy.sh` | 0 | `verify-deploy-20261102T221436Z.log` — deploy, weigeringen en falende migratie in wegwerpclone groen; opruiming volledig |

`verify-deploy.sh` gebruikte de gecommitte code op `774a7d7`; de latere wijziging
`ec295b3` raakt alleen de via stdin uitgevoerde F2.1-browserproef. De andere
verificaties bouwden dezelfde applicatiecode rechtstreeks uit de worktree.

De browserproef maakte Ahold aan via de API en ASML via de UI, uit handmatig
samengestelde identiteitsvoorbeelden, zonder leverancierspayloads. De effect-ID's
waren `5e63f841-60a3-441c-a2fa-7b614a788f02` en
`c2ae922e-d5bd-4f04-8fae-851a31c1fc5c`. Het Ahold-effect had twee noteringen
(`XAMS`/`XBRU`). Beide dossiers zijn afzonderlijk heropend en herladen: eigen
onderneming, ISIN, effect-ID en noteringen bleven gelijk; de identiteit van het andere
aandeel ontbrak. Een dubbele ISIN gaf `409`; een fout controlecijfer en onbekende
valuta `422`; een dubbele leverancier/code `409`. Na iedere weigering bleef de
opgeslagen dataset gelijk.

De integratietests toetsten daarnaast twee concurrerende aanmaakpogingen met dezelfde
ISIN, rollback bij een mislukte notering, en migratie van `0003` met reeds bestaande
fictieve gegevens naar `0004`, inclusief opnieuw seeden met behoud van UUID's en naam.
De unitcontroles tonen dat ongeldige identiteit geen opslagmethode aanroept; een
HTTP-controle bewaakt Origin en JSON-mediatype voor de nieuwe browser-POST.

Twee eerste verificatieruns faalden tijdens de testinrichting: eerst op de
voor pytest gereserveerde parameternaam `request`, daarna op het back-upschema dat
de gedeelde testfixture nog niet tussen tests wiste. Beide oorzaken zijn hersteld;
logs: `verify-f2.1-20261102T221132Z.log` en
`verify-f2.1-20261102T221216Z.log` (beide exit 1). De controle op database en gebruiker
`aimm_test` staat vóór iedere wisactie. Ook deze wegwerpprojecten zijn volledig
opgeruimd.

De eerste fase-1-doorloop stopte bij de bestaande telling na opnieuw seeden:
`verify-1b-20261102T221343Z.log` (exit 1). Die telde ook het nieuw toegevoegde
notering-ID. De HTTP-helper rapporteert nu desgevraagd de lengte van de JSON-lijst;
de controle blijft precies één effect eisen. Dit herstelt de telling zonder fase 1
uit te breiden.

### Open vóór en na review

- De oorspronkelijke onafhankelijke review gaf PASS t/m `72e8544`.
  Zie [reviewverwerking en herstel](#verwerking-review-f21-codex-3-november-2026).
  De volledige diff staat in `artifacts/review-f2.1.diff` ten opzichte van `main`.
- Externe CI vóór de merge is niet uitvoerbaar binnen de afgesproken volgorde:
  `.github/workflows/check.yml` draait na push, alleen `main` mag gepusht worden, en
  merge mag pas na PASS. Hetzelfde CI-commando `check.sh` is lokaal groen; er wordt
  geen externe CI-success geclaimd. Na PASS: merge, push, CI controleren en
  `sh scripts/deploy.sh` in de hoofdmap.
- De hoofdmap had bij aanvang een reeds gestagede wijziging in `.env.example`.
  Die is ongemoeid gelaten; destijds moest de hoofdmap schoon zijn voor deploy.
  De huidige regel staat in [workflow → Branches en worktrees](../.claude/rules/workflow.md#branches-en-worktrees): alleen een conflict blokkeert.
- De volledige F2.1-acceptatie met notitie en document volgt in een latere opdracht.

## Verwerking review F2.1 (Codex, 3 november 2026)

### Ontvangen review

De onafhankelijke review van **Claude (claude-opus-5-5), uitgevoerd op de host
op aangeven van Erwin**, staat in `artifacts/review-f2.1-claude.md`. De twee
blokken hieronder zijn ongewijzigd overgenomen: PASS t/m `72e8544` en PASS op
het herstel t/m `b4faa0d`.

De hieronder vastgelegde eerdere triage bevat daarnaast DEL/C1, backslash,
ongeldig dossieradres en de bewering dat geen enkel log een commit-SHA bevat.
Die punten komen **niet** uit deze Claude-review. De oorspronkelijke tekst en
auteur van die andere review zijn in de beschikbare bestanden niet vastgelegd;
de eerdere toeschrijving aan Claude Code/claude-opus-5-5 was daarom onterecht.
De exacte bron blijft open totdat de oorspronkelijke aangeleverde reviewtekst
beschikbaar is; de triagetabel is geen bewijs van het auteurschap.

### Triage en besluit

Uitgevoerd volgens het [triagecontract](../.claude/skills/triage-code-review.md).
De triage zelf wijzigde geen bestanden en startte geen tests. Erwin koos daarna
**Herstel geldige punten**. Telling: 10 afzonderlijke beweringen, waarvan 6 geldig
(middel 1, laag 5), 3 afgewezen en 1 bekende keuze. Status: **HERSTEL NODIG**.
Het bewijspunt is opgesplitst in de onjuiste algemene SHA-bewering en de geldige
ontbrekende koppeling aan de eindcommit.

| Reviewpunt | Classificatie | Onderbouwing / gekozen aanpak |
|---|---|---|
| Constraintnaam in `0004` wijkt af van het model | Geldig, laag, S | Alembic neemt de naamconventie over; de expliciete naam zonder `op.f` krijgt nogmaals het `ck`-voorvoegsel. Corrigeer de bestaande, nog niet uitgerolde migratie met `op.f`; behoud de afgesproken ene migratie. Alleen toepassing in opgeruimde wegwerpproeven was vastgelegd. |
| `list_securities` doet `1 + N + M` queries | Afgewezen: buiten scope of schaal | De telling klopt, maar er is geen aangetoond prestatieprobleem. Ontwikkelstandaard §1 en §4 vragen een kleine uitwerking voor één gebruiker. Geen batching toegevoegd. |
| De eerste notering volgt UUID-volgorde | Informatie / bekende keuze | Beschreven in README en het publieke contract; arbitrair bij aanmaak, daarna stabiel. Een hoofdnotering volgt alleen bij een concrete behoefte. |
| Bootstrap kent constraintnamen en afwijkende meldingen | Geldig, laag, S | De dubbele meldingen verschillen aantoonbaar. De plaatsing in Bootstrap is op zichzelf geen geschonden importgrens. Centraliseer de meldingen in Securities en de constraintkoppeling in de adapter; vertaal na rollback. |
| Extra CHECKs voor echte identiteit en positieve koerseenheid | Afgewezen: al opgevangen / buiten scope | Het huidige schrijfpad valideert deze regels vóór opslag; een bypass is niet aangetoond. Geen aanvullende databaseguards toegevoegd. |
| DEL en C1 passeren `_text` | Geldig, laag, S | `ord(c) < 32` dekt deze stuurtekens niet. Controleer Unicode-categorie `Cc`. |
| Ongeldig dossieradres krijgt formuliermelding | Geldig, laag, S | De API valideert het pad als UUID; `getSecurity` liet de algemene 422-formuliermelding door. Geef een dossiergerichte melding. |
| Backslash voor `$` in de logregel | Geldig, laag, S | Enkele quotes behouden de backslash; het oorspronkelijke log bevestigt dit. Verwijder de backslash. |
| Geen enkel log bevat een commit-SHA | Afgewezen: feitelijk onjuist | Het oorspronkelijke deploylog noemt `774a7d7`; het fase-1-log van 22:18:02Z noemt `ec295b3`. |
| Geen sluitende koppeling van check/F2.1 aan eindcommit | Geldig, ontbrekend bewijs, middel, S | De oorspronkelijke check en F2.1-proef registreerden geen bron-SHA; tijdstempels tonen uitvoering vóór commits. Controleer na herstel een schone, gecommitte versie en registreer SHA en werkboomstatus vóór en na uitvoering. |

Er waren geen geldige punten die bewust onhersteld zijn gelaten. De afgewezen
voorstellen zijn geen nieuwe todo's. De hoofdnotering blijft de reeds beschreven
keuze, geen extra scope voor deze opdracht.

### Uitgevoerd herstel

Commit `ad4fd86` herstelt de geldige punten:

- `0004` gebruikt `op.f("ck_provider_identifiers_validity")`; de bestaande
  migratieproef controleert de naam nu ook via `pg_constraint` na upgrade vanaf
  `0003`, met behoud van de fictieve identiteit. Er is geen tweede migratie en geen
  downgrade uitgevoerd.
- De drie conflictmeldingen staan in `securities/contracts.py`. De adapter koppelt
  constraintnamen via `identity_conflict`; Bootstrap roept die helper aan nadat de
  transactie is teruggedraaid. De bestaande API-controle vergelijkt de volledige
  meldingen. De gelijktijdigheidstest synchroniseert beide aanvragen vóór hun
  eerste write, zodat het ISIN-conflict gegarandeerd uit PostgreSQL komt. De seedtest
  controleert de gedeelde noteringsmelding na een databaseconflict en rollback.
- `_text` weigert na trimmen alle tekens van Unicode-categorie `Cc`. Twee gevallen
  in de bestaande validatietest controleren DEL en een intern C1-teken zonder
  opslagaanroep.
- `getSecurity` vertaalt een 422 naar `Onbekend aandeel.`. De bestaande browserproef
  opent ook `/aandelen/geen-uuid` en controleert de dossiermelding.
- De F2.1-logregel begint met `$` zonder backslash. `verify-f2.1.sh` registreert
  de volledige SHA en werkboomstatus vóór en na de proef en weigert een vuile
  werkboom of een gewijzigde HEAD.

De eerste herstelproef op `ad4fd86` had vier geslaagde integratietests maar stopte
in de nieuwe browsercontrole: de onbegrensde alertselector vond ook de Next.js
route-announcer. Commit `7d539fb` beperkt die selector tot `<main>`. De volledige
F2.1-proef is daarna opnieuw uitgevoerd. Het mislukte wegwerpproject is volledig
opgeruimd; de fout betrof de controle, de pagina toonde de bedoelde melding al.

### Bewijs op gecommitte herstelcode

De definitief gecontroleerde bronversie is
**`7d539fb6ff64471f184054000dbf65d468c046d9`**. Beide eindcontroles begonnen en
eindigden op deze SHA met lege `git status --porcelain=v1`-uitvoer. Tijdens de runs
is geen broncode of documentatie gewijzigd. Deze verslagaanvulling en de
bijbehorende todo-status worden daarna als uitsluitend Markdown gecommit;
zij veranderen de geteste broncode niet. De documentatielinks zijn apart gecontroleerd.

| Commando | Broncommit | Exit | Log in `artifacts/` |
|---|---|---|---|
| `sh scripts/check.sh` vóór de eerste herstelcommit | Werkboom vóór `ad4fd86` | 0 | `check-f2.1-herstel-precommit.log` |
| `sh scripts/check.sh` met SHA en werkboomstatus vóór/na | `ad4fd86` | 0 | `check-f2.1-herstel-ad4fd86.log` |
| `sh scripts/verify-f2.1.sh` — browserselector ambigu | `ad4fd86` | 1 | `verify-f2.1-20261103T023115Z.log`; opruiming volledig |
| `sh scripts/check.sh` vóór de selectorcommit | Werkboom vóór `7d539fb` | 0 | `check-f2.1-herstel-selector-precommit.log` |
| `sh scripts/check.sh` met SHA en werkboomstatus vóór/na | `7d539fb` | 0 | [check-f2.1-herstel-7d539fb.log](../artifacts/check-f2.1-herstel-7d539fb.log) |
| `sh scripts/verify-f2.1.sh` met SHA en werkboomstatus vóór/na | `7d539fb` | 0 | [verify-f2.1-20261103T023406Z.log](../artifacts/verify-f2.1-20261103T023406Z.log); opruiming volledig |

Laag 1: **24 tests**, lint, typen, importgrenzen, frontend en API-typedrift groen.
F2.1: **4 integratietests**, inclusief fysieke constraintnaam, afgedwongen
concurrent databaseconflict en rollback, plus de volledige API/UI-proef groen.
De browser toont bij een ongeldig dossieradres `Onbekend aandeel.` en bevestigt
opnieuw twee verschillende, geïsoleerde dossiers en de gevraagde weigeringen.
Alleen eigen wegwerpprojecten zijn gebruikt; aimm-dev is niet als testdoel gebruikt.

De oorspronkelijke fase-1-, back-up- en deploylogs hierboven blijven historisch
bewijs voor de oorspronkelijke uitvoering. Voor dit gerichte herstel zijn de door
de reviewer gevraagde `check.sh` en `verify-f2.1.sh` opnieuw uitgevoerd.

### Overdracht na herstel

- Hersteldiff vanaf de gereviewde `72e8544`: `artifacts/review-f2.1-herstel.diff`.
  De volledige diff tegenover `main` staat bijgewerkt in `artifacts/review-f2.1.diff`.
- De oorspronkelijke PASS geldt t/m `72e8544`. Het herstel ligt klaar voor een
  onafhankelijke controle; de bouwer geeft daar zelf geen PASS voor.
- Er is niet gemerged of gepusht en aimm-dev is niet bijgewerkt. Na de vereiste
  onafhankelijke beoordeling volgen de controles vóór merge, merge/push, externe CI
  en deploy volgens het bestaande contract.
- De volledige F2.1-acceptatie met notitie en document blijft buiten deze opdracht.

### Letterlijke reviewblokken

### Review feature/f2.1-security-identity (Claude, claude-opus-5-5)

Uitgevoerd door Claude op de host, op aangeven van Erwin; vastgelegd door de bouwer.

PASS (t/m `72e8544`; scope `a937907..72e8544`). Herstel van bevinding 1 vóór de merge
aanbevolen, met een korte herbeoordeling van alleen dat herstel.

**Bevindingen**
- [backend/migrations/versions/0004_security_identity.py:40](backend/migrations/versions/0004_security_identity.py:40) — middel — de check-constraint krijgt een gewone naam terwijl de naamconventie `ck_%(table_name)s_%(constraint_name)s` gebruikt. Alembic past de conventie van `target_metadata` toe, dus in PostgreSQL heet hij `ck_provider_identifiers_ck_provider_identifiers_validity`; het model ([postgres.py:86](backend/src/aimm/securities/adapters/postgres.py:86)) verwacht `ck_provider_identifiers_validity`. Gedrag klopt, maar een latere migratie die hem bij naam raakt faalt, en na de deploy kan 0004 niet meer gewijzigd worden (alleen vooruit). Herstel: `name=op.f("ck_provider_identifiers_validity")`, zoals 0001 doet `[ZEKER]` (bron: `sqlalchemy/sql/naming.py` `_constraint_name_for_table`, `alembic/operations/schemaobj.py`).
- [backend/src/aimm/application/bootstrap.py:53](backend/src/aimm/application/bootstrap.py:53) — middel — Application kent de constraintnamen van Securities, en de meldingen staan dubbel met net andere tekst ("Leverancier en code zijn al gekoppeld" naast "Deze leverancier en code …" in `api.py`). Herstel (mag mee, niet vereist): leg de vertaling constraint → `DuplicateIdentityError` in de Securities-adapter (functie die bootstrap na rollback aanroept), met één bron voor de meldingen `[ZEKER]`.

**Kanttekeningen**
- [backend/src/aimm/securities/adapters/postgres.py:132](backend/src/aimm/securities/adapters/postgres.py:132) — laag — `listings[0]` geeft een 500 bij een effect zonder notering; vroeger viel zo'n effect weg door de inner join. Alleen bereikbaar via handmatige SQL.
- [backend/src/aimm/securities/adapters/postgres.py:101](backend/src/aimm/securities/adapters/postgres.py:101) — laag — `list_securities` doet 1 + N + M queries. Prima voor tientallen aandelen; herzien als de lijst groeit.
- [backend/src/aimm/securities/contracts.py:75](backend/src/aimm/securities/contracts.py:75) — laag — de docstrings zijn verwijderd, ook de uitleg van `seed_key` (idempotent seeden, gebruikerswijzigingen blijven staan). Zet die uitleg terug.
- Geen databaseregel dat een niet-fictief effect een ISIN heeft; alleen het aanmaakpad dwingt dat af. Laag; optioneel `CHECK (is_fictitious OR isin IS NOT NULL)` in een latere migratie.
- [frontend/src/components/security-detail.tsx:84](frontend/src/components/security-detail.tsx:84) — laag — "Dossier openen" verschijnt ook op de dossierpagina zelf en linkt dan naar dezelfde pagina.
- [scripts/verify-f2.1.sh:9](scripts/verify-f2.1.sh:9) — laag — het log legt geen commit en werkboomstand vast, anders dan `verify-1b.sh`, `verify-backup.sh` en `verify-deploy.sh`.

**Open vóór merge**
- `verify-f2.1-20261102T221343Z.log` (22:13–22:15Z) draaide vóór de commits `774a7d7` (22:14Z) en `ec295b3` (22:16Z) en noemt geen commit. Draai na het herstel `check.sh` en `verify-f2.1.sh` op de eindcommit.
- `verify-1b-20261102T221802Z.log` draaide op `ec295b3` met de wijzigingen van `0e2bda2` nog ongecommit in de werkboom; inhoudelijk dezelfde stand. Akkoord.
- `.env.example` in de hoofdmap: de gestagede wijziging (placeholder, geen sleutel) staat nu in `stash@{0}`; de hoofdmap is schoon voor `deploy.sh`. `EODHD_API_KEY=` (leeg) komt in de adapterbranch.

**Gecontroleerd**
Scope F2.1 (ISIN en aandelenklasse, notering met MIC/ticker/valuta/koerseenheid, meerdere noteringen, leveranciersidentifier met geldigheid, aanmaken via API en UI in één transactie, dossier zonder lege secties, geen leveranciersaanroep); validatie in `securities/api.py` vóór de eerste write (ISIN-controlecijfer nagerekend op negen echte ISIN's, ook met letters; ISO 4217 via het gelockte `iso4217`; dubbele ISIN, beurs/ticker en leverancier/code, ook binnen één verzoek), met unieke constraints en vertaling na rollback voor gelijktijdige invoer; één migratie, alleen vooruit, fictieve gegevens en UUID's behouden (integratietest vanaf 0003); HTTP-grens zonder logica, Origin en JSON-mediatype vóór de bodyvalidatie; `verify-1b.sh` is hersteld, niet uitgebreid (zelfde seedtest met `1 passed`, zelfde eis van één effect, nu op lijstlengte); de testfixture controleert `aimm_test` vóór elke `DROP`, ook van `backup`; `verify-deploy.sh` gebruikt de actuele schemahead; geen leverancierspayloads in Git (handmatige voorbeelden, publieke ISIN's); lockfilediff past bij `uv add iso4217`; OpenAPI-export zonder drift (`check-f2.1.log`: "API-typen actueel"); frontend via de gedeelde API-client, één poging, geen retry.

### Review herstel feature/f2.1-security-identity (Claude, claude-opus-5-5)

PASS (t/m `b4faa0d`; scope `72e8544..b4faa0d`; herbeoordeling van het herstel na `72e8544`).

**Kanttekeningen**
- [project/aimm_implementation_report.md](project/aimm_implementation_report.md) — laag — "Ontvangen review" triageert punten die niet in deze review staan (DEL/C1, backslash, ongeldig dossieradres, "geen enkel log bevat een commit-SHA") en schrijft ze toe aan Claude Code/claude-opus-5-5. Deze review stelde het laatste niet: alleen dat het verify-f2.1-log geen commit noemde. Het reviewblok staat niet ongewijzigd in het verslag. Herstel: neem beide blokken uit `artifacts/review-f2.1-claude.md` ongewijzigd op en noem de bron van de andere review.
- [backend/src/aimm/securities/contracts.py](backend/src/aimm/securities/contracts.py) — laag — de uitleg van `seed_key` is niet teruggezet en niet getrieerd.

**Gecontroleerd**
`op.f` in 0004 met een test op de fysieke naam in `pg_constraint`; meldingen op één plek in `contracts.py` en de constraintkoppeling in de adapter (`identity_conflict`), vertaald na rollback; `Cc`-controle dekt C0, DEL en C1; de gelijktijdigheidstest dwingt het databaseconflict af met een barrier; 422 → "Onbekend aandeel." alleen in `getSecurity`; `verify-f2.1.sh` legt SHA en werkboom vóór en na vast. Bewijs: `check-f2.1-herstel-7d539fb.log` (24 passed, API-typen actueel) en `verify-f2.1-20261103T023406Z.log` (4 passed, browserproef geslaagd), beide op `7d539fb` met schone werkboom; `b4faa0d` raakt alleen Markdown. Proefmerge met `main` (`e314f79`) is schoon en laat geen verouderde links naar de ontwikkelstandaard achter.

### Tekstherstel na PASS (Codex, 3 november 2026)

Beide reviewblokken hierboven zijn letterlijk overgenomen uit
`artifacts/review-f2.1-claude.md`; de bestandsverwijzingen daarin behouden hun
repo-relatieve schrijfwijze. De oorspronkelijke docstring van
`FictitiousSecuritySeed` is teruggezet, inclusief de betekenis van `seed_key`.
Alleen tekst is gewijzigd; er is geen nieuw gedrag of nieuwe test toegevoegd.

| Commando | Exit | Logpad / uitkomst |
|---|---|---|
| `sh scripts/check.sh` | 0 | `artifacts/check-f2.1-reviewtekst.log`; 24 tests geslaagd, API-typen actueel |
| `docker compose down --volumes --rmi all` in de worktree | 1 | `artifacts/cleanup-f2.1-reviewtekst.log`; `.env` ontbreekt, verplichte Compose-waarden ontbreken |

`docker compose ls --all --format json` (exit 0) toonde alleen `aimm-dev`.
`docker ps -a` en `docker volume ls` (exit 0) toonden alleen containers en het
datavolume van aimm-dev. Die zijn ongemoeid gelaten. De worktree is niet verwijderd.

De actuele runnerinstructie verbiedt schrijven buiten deze worktree. Daarom zijn
merge in de hoofdmap, check daar, push, CI-controle voor die merge, deploy,
readinesscontrole en controle van migratie 0004 **niet uitgevoerd**. Er zijn geen
merge-, CI- of deploylogs voor deze opdracht. Main stond bij de alleen-lezen
controle nog op `e314f79`, met schone werkboom en de adapterstash op `stash@{0}`.
Het gevraagde DOC-vervolg met verslag en todo op main staat eveneens open.
F2.1 blijft open totdat elk aandeel een notitie en een document heeft.

### Merge, CI en deploy F2.1 (Claude, 3 november 2026)

Merge `b3802ab` (`--no-ff`, ouders `e314f79` en `2a7a5ca`) staat op `origin/main`. De
boom is gelijk aan een zuivere `git merge-tree` van die twee ouders, zonder extra
wijzigingen. `check.sh` op de merge draaide in CI; de host heeft geen uv of pnpm.

| Stap | Commando | Exit | Bewijs |
|---|---|---|---|
| CI op `b3802ab` | GitHub Actions `Controle`, run 41631590345 | 0 | `success` |
| Deploy aimm-dev | `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/deploy.sh` (host, hoofdmap) | 0 | `artifacts/deploy-20261103T120136Z.log` |

Het deploylog toont de back-up `aimm-20261103T120140Z-manual.dump`, `Running
upgrade 0003 -> 0004`, readiness `200 {"status":"ready"}` en `DEPLOY GESLAAGD:
aimm-dev op b3802ab`. Daarna gecontroleerd in de database van aimm-dev: schemaversie
`0004`, check-constraint `ck_provider_identifiers_validity`, het fictieve
demo-aandeel ongewijzigd (één effect zonder ISIN, één notering met koerseenheid 1).
Alle vier containers draaien op het image van hun tag; er zijn geen dangling images
van het project.

Kanttekening voor `deploy.sh`: `db` en `backup` kregen opnieuw een ander image-ID en
werden daarom vervangen, hoewel hun bron sinds 1 november niet is gewijzigd. Vóór deze
deploy draaiden ze nog op images die niet meer bij hun tag hoorden. Een build vanaf
de host levert hier blijkbaar andere ID's op dan een build in de runner. De database
liep daarbij geen risico (data in het volume, back-up vooraf), maar de belofte "een
tweede run zonder nieuwe commits wijzigt niets" geldt dus niet tussen host en runner.

`stash@{0}` met de `.env.example`-placeholder blijft staan voor de adapterbranch. De
worktree `aimm-feature-f2-1-security-identity` kan via PromptManager worden
verwijderd; die heeft geen eigen Compose-project. F2.1 blijft open totdat elk
aandeel een notitie en een document heeft.

## Compose-setup voor PromptManager-worktrees (Claude, 3 november 2026)

Branch `feature/compose-setup` (`cca3530`), worktree 127 via de PromptManager-tool.
Opdracht: [compose-setup](opdrachten/compose-setup.md). Niet gemerged; aimm-dev is niet
gebruikt of gewijzigd.

`.promptmanager/compose-setup.sh <naam>` weigert in de hoofdmap (exit 1) en bij een
ongeldige of ontbrekende naam (exit 2). Zonder `.env` maakt het die via
`setup-env.sh --project <naam>`; met dezelfde naam vult `setup-env.sh` alleen aan; met
een andere naam wordt `.env` eerst `.env.voor-compose-setup`. Bestaat dat bestand al,
dan stopt het zonder wijziging (exit 1): er wordt niets gewist. Het start niets en
toont geen geheimen. `.env.voor-compose-setup` staat in `.gitignore`; `.dockerignore`
sloot `**/.env.*` al uit. Alle gebouwde images in `compose.yaml` heten al
`${COMPOSE_PROJECT_NAME}-…`; geen gedeelde tags, geen wijziging nodig.

| Controle | Commando | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|
| Laag 1 op `cca3530` | `sh scripts/check.sh` | 0 | `check-compose-setup-cca3530.log` |
| Compose-setup in wegwerpclone en tijdelijke worktree | `sh scripts/verify-compose-setup.sh` | 0 | `verify-compose-setup-20261103T133948Z.log` |
| Fase 1 | `sh scripts/verify-1b.sh` | 0 | `verify-1b-20261103T133951Z.log` |
| Deploy (stap 9 is de bedoelde mislukte migratie) | `sh scripts/verify-deploy.sh` | 0 | `verify-deploy-20261103T134401Z.log` |
| Back-up | `sh scripts/verify-backup.sh` | 0 | `verify-backup-20261103T134557Z.log` |
| Retry Setup eigen worktree, twee keer | PromptManager `worktree/setup` (project 36, worktree 127) | `complete`, `complete` | `.env` vóór en na de tweede run gelijk (SHA-256); project `pm36-wt127-e12f89` |

Open: review uit een andere sessie, triage en `/merge-deploy` (na F2.6). Draaide er
vóór een geslaagde setup al een stack onder een andere naam, dan ruimt `worktree/remove`
die niet op; `.env.voor-compose-setup` toont de oude naam.

### Verwerking review compose-setup (Claude, 3 november 2026)

#### Ontvangen review

Bron: externe sessie, door Erwin doorgegeven. Letterlijk:

> Review feature/compose-setup (Claude, claude-opus-5-5)
>
> PASS (t/m cbf7335; scope 625c1f3..cbf7335).
>
> Kanttekeningen
>
> scripts/verify-compose-setup.sh:44 — laag — grep -qx "  \\"name\\": \\"$1\\"," hangt af van de JSON-opmaak van docker compose config, zoals inspringing en de komma erachter. Een andere Compose-versie kan de controle laten falen terwijl de naam klopt. Robuuster is docker compose config | sed -n 's/^name: //p', of de naam uit de JSON halen zonder op opmaak te leunen.
>
> docker/setup-env.sh:24 — laag — de aangevulde commentaarregel is veel langer dan de rest; breek hem af.
>
> check-compose-setup-cca3530.log noemt zijn commit alleen in de bestandsnaam, niet in de inhoud. Dat is genoeg, omdat cbf7335 alleen Markdown wijzigt.
>
> De bouwer was een Claude-sessie in PromptManager, en de reviewer is ook Claude, in een andere sessie. Dat mag volgens de cyclus, maar die geeft de voorkeur aan een andere provider.
>
> Gecontroleerd
>
> Contract van PromptManager: het script start niets, zet de naam via setup-env.sh, en een tweede run geeft dezelfde .env.
>
> Weigeringen: in de hoofdmap, en bij een ongeldige naam (exit 2).
>
> .env met een andere naam: wordt hernoemd, niet gewist; bestaat de reservekopie al, dan stopt het script zonder iets te wijzigen.
>
> Geheimen: staan niet in de uitvoer. .env.voor-compose-setup staat in .gitignore en valt buiten de buildcontext (.dockerignore sluit **/.env.* en alles buiten de allowlist uit).
>
> Image-tags: zijn per project (${COMPOSE_PROJECT_NAME}-…).
>
> De verify: draait in een wegwerpclone onder artifacts/ en ruimt die op. Hij legt de SHA en een schone werkboom vóór en na vast, en laat geen Docker-resten achter.
>
> verify-1b.sh: is niet gewijzigd.
>
> Opruimregels: workflow.md en merge-deploy.md zijn correct aangepast. Er staat een vangnet in voor een mislukte setup, en .env.voor-compose-setup wordt nooit gebruikt om op te ruimen.
>
> Bewijs: check.sh, verify-compose-setup.sh, verify-1b.sh, verify-deploy.sh en verify-backup.sh gaven exit 0 op cca3530, met een schone werkboom. “Retry Setup” gaf twee keer complete met een gelijke .env. De worktree heeft nu COMPOSE_PROJECT_NAME=pm36-wt127-e12f89, met bestandsrechten 600.

#### Triage

Status HERSTEL NODIG: 4 punten, 0 afgewezen, 2 geldig (laag), 2 informatie.

| Punt | Besluit | Herstel |
|---|---|---|
| Naamcontrole leunt op JSON-opmaak | Geldig, laag, S | Naam uit de YAML-uitvoer met `sed -n 's/^name: //p'` (topniveau staat in kolom 0) |
| Lange commentaarregel `setup-env.sh:24` (116 tekens) | Geldig, laag, S | Alinea opnieuw afgebroken; alleen commentaar |
| Commit alleen in de lognaam | Informatie | Geen |
| Bouwer en reviewer beide Claude | Informatie | Geen; voorkeur voor een andere provider ligt bij Erwin |

#### Herstel en bewijs

Commit `610a713`.

| Controle | Commando | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|
| Laag 1 op `610a713` | `sh scripts/check.sh` | 0 | `check-compose-setup-herstel-610a713.log` |
| Compose-setup | `sh scripts/verify-compose-setup.sh` | 0 | `verify-compose-setup-20261103T141621Z.log` |

`verify-1b`, `verify-deploy` en `verify-backup` zijn niet opnieuw gedraaid: in hun
paden wijzigde alleen commentaar in `docker/setup-env.sh`. Hun groene runs op
`cca3530` staan hierboven. Er volgt geen tweede review.

### Merge, CI en deploy compose-setup (Claude, 3 november 2026)

Merge `f2efac4` (`--no-ff`, ouders `7763a20` en `be6a69c`) staat op `origin/main`.
Mergevolgorde vóór F2.6 volgens `7763a20`. Sinds de merge-base wijzigde `main` alleen
`project/opdrachten/compose-setup.md`; `git merge-tree` meldde geen conflict.

| Stap | Commando | Exit | Bewijs |
|---|---|---|---|
| Laag 1 op `f2efac4` | `sh scripts/check.sh` (hoofdmap) | 0 | `artifacts/check-merge-f2efac4.log` |
| CI op `f2efac4` | GitHub Actions `Controle`, run 41653768531 | 0 | `success` |
| Deploy aimm-dev | `sh scripts/deploy.sh` (runner, hoofdmap) | 0 | `artifacts/deploy-20261103T142755Z.log` |

Het deploylog toont de back-up `aimm-20261103T142759Z-manual.dump`, readiness
`200 {"status":"ready"}` en `DEPLOY GESLAAGD: aimm-dev op f2efac4`. De merge bevat geen
migratie; de schemaversie van aimm-dev is `0004`, de nieuwste revisie. Alle vier
containers draaien.

Opruimen van worktree 127 (Compose-project `pm36-wt127-e12f89`) en branch
`feature/compose-setup` volgt na deze commit.

## F2.6 EODHD-import en lokaal leespad (Claude, 3 november 2026)

Branch `feature/f2.6-eodhd-import`, worktree 128 (Compose-project `pm36-wt128-435c86`).
Opdracht: [F2.6 EODHD-import](opdrachten/f2.6-eodhd-import.md). Niet gemerged; aimm-dev
is niet gebruikt of gewijzigd.

Gebouwd in `defe873`: module Evidence (contracten, publieke API, PostgreSQL- en
EODHD-adapter, importgrenzen), migratie `0005` (alleen vooruit), CLI
`aimm import eodhd`, leesroutes en de dossiersectie Bedrijfsdata. Herstel daarna:
`b45efbe` forceert de import bij geblokkeerde leverancier en ruimt de nepleverancier op;
`b567b78` leest de inhoudshash uit `evidence.deliveries` in plaats van uit
`evidence.imports` (de query van stap 5 faalde) en legt de datum van de
EODHD-dagteller vast. `636226f` meldt bij een andere datum vóór en na geen verschil
maar beide standen, en haalt de integratiestap uit `verify-f2.1.sh` en
`verify-f2.6.sh` (testing.md → Welke controles bij welke wijziging); die tests draaien
één keer apart met een verse image.

| Controle | Commando | Commit | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | `636226f` | 0 | `check-f2.6-636226f.log` (38 passed, API-typen actueel) |
| Integratietests, verse image, stack van de worktree | `docker compose run --build --rm test` | `636226f` | 0 | `integration-f2.6-636226f.log` (8 passed) |
| Fixture, herhaling, geblokkeerde leverancier en herstel | `sh scripts/verify-f2.6.sh` | `636226f` | 0 | `verify-f2.6-20261103T162612Z.log` |
| Identiteit en dossier | `sh scripts/verify-f2.1.sh` | `636226f` | 0 | `verify-f2.1-20261103T162837Z.log` |
| Fase 1 (branch raakt `verify-lib.sh` en de sleutel in de env) | `sh scripts/verify-1b.sh` | `636226f` | 0 | `verify-1b-20261103T162916Z.log` |
| Echte levering `AD.AS` | `EODHD_API_KEY=… sh scripts/verify-f2.6-live.sh` | `636226f` | 0 | `verify-f2.6-live-20261103T163239Z.log`; ruwe antwoorden in `verify-f2.6-live-20261103T163239Z/` |

Live-proef op `636226f`: `eod` 1280 koerswaarnemingen (2021-11-03 t/m 2026-11-02),
`div` 20, `splits` 15, `fundamentals` alleen ruw (ISIN `NL0011794037`, `AD.AS`, EUR);
4 data-requests en 13 API-calls (teller 26 → 39 op 2026-11-03). De sleutel staat niet
in het log, de containerlogs of de ruwe antwoorden. Eerdere live-runs: `…161823Z`
(exit 1: query van stap 5, en een negatief verschil doordat de dagteller tussen vóór en
na wisselde) en `…161947Z` (exit 0 op `b567b78`). Samen drie runs, ongeveer 39 calls.

Niet gedraaid: `verify-deploy.sh` en `verify-backup.sh`; de branch wijzigt
`compose.yaml` en `docker/**` niet.

Na het verwijderen van de attributieregel heet `636226f` nu `90f2116`; de boom is gelijk
(tree `56ac5650503b39e8daf8e1fff9779b5372e9255b`), dus het bewijs hierboven geldt ongewijzigd.

Open: `/commit-push` en `/merge-deploy`; de review en triage zijn verwerkt (zie
[Verwerking review F2.6](#verwerking-review-f26-claude-3-november-2026)). Het label op de
nepleverancier blijft; het structurele herstel in `verify-lib.sh` volgt in
[verify-lib](opdrachten/verify-lib.md) (op main).

### Verwerking review F2.6 (Claude, 3 november 2026)

#### Ontvangen review

Bron: review uit een andere sessie (OpenAI/Codex), door Erwin aangeleverd; letterlijk:

> ### Review feature/f2.6-eodhd-import (OpenAI/Codex)
>
> **PASS** (t/m `38f6f9c`; scope `dcb5971..38f6f9c`). Geen kritieke of hoge bevindingen.
>
> **Kanttekeningen**
>
> - [frontend/src/components/company-data.tsx:66](/projects/aim/aimm-feature-f2-6-eodhd-import/frontend/src/components/company-data.tsx:66) — laag — het tabelbijschrift kiest de eerste EODHD-identifier zonder geldigheidscontrole. Bij een verlopen en een actuele identifier kan het dossier daardoor een andere code tonen dan de import gebruikt. Herstel: toon de code uit de importherkomst of selecteer expliciet de geldige identifier. `[ZEKER]`
>
> **Open vóór merge**
>
> - Bewijs voor `verify-backup.sh` en `verify-deploy.sh` ontbreekt voor deze codeversie: het [verslag:789](/projects/aim/aimm-feature-f2-6-eodhd-import/project/aimm_implementation_report.md:789) vermeldt dat ze niet zijn gedraaid, terwijl de [opdracht:85](/projects/aim/aimm-feature-f2-6-eodhd-import/project/opdrachten/f2.6-eodhd-import.md:85) beide vraagt. Leg commando, exitstatus en logpad vast.
>
> **Gecontroleerd**
>
> Alle 34 gewijzigde bestanden volledig gelezen en aanroepers gecontroleerd: **Evidence/migratie** op decimale normalisatie, herkomst, deduplicatie, foutstatus en rechten; **Application** op transacties, importlock, leveranciersisolatie en toegang; **frontend** op API-contracten en dossierweergave; **scripts/documentatie** op isolatie, herstel, requesttellingen en uitvoeringsbewijs.
>
> Het verslag registreert groene controles op `636226f`; de boom is aantoonbaar gelijk aan `90f2116`, waarna alleen Markdown wijzigde. Hoofdmap en branchworktree zijn schoon. Geen bestanden gewijzigd en geen tests of verify-scripts uitgevoerd.

#### Triage

Review PASS t/m `38f6f9c`, gelijk aan HEAD bij de triage. Punten: 2; afgewezen 1, geldig 1 (laag).
Status: HERSTEL NODIG.

- **Geldig — bijschrift kiest de eerste EODHD-identifier** (laag, S). Juist: de import
  kiest de identifier die vandaag geldt (`import_target` in `application/use_cases.py`),
  en Securities staat meer `eodhd`-identifiers per notering toe. Het bijschrift nam de
  eerste uit de lijst.
- **Afgewezen — bewijs voor `verify-backup.sh` en `verify-deploy.sh`.** Strijdig met de
  afspraak: `testing.md` → Welke controles bij welke wijziging (op main) koppelt die
  scripts aan `scripts/deploy.sh`, `compose.yaml`, `docker/**` en
  `backend/src/aimm/backups/**`; deze branch raakt geen van die paden, en Erwin gaf
  voor deze branch expliciet de opdracht ze alleen bij een wijziging van `compose.yaml`
  of een Dockerfile te draaien. Back-up en herstel van de Evidence-gegevens dekt
  `verify-f2.6.sh` stap 4. De regel in de opdracht is ouder dan die afspraak.

#### Herstel

`83e9438` kiest in [company-data.tsx](../frontend/src/components/company-data.tsx) de
identifier met `valid_from ≤ vandaag (UTC) ≤ valid_until`, net als de import; zonder
geldige identifier staat er "geen geldige identifier".

| Controle | Commando | Commit | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | `83e9438` | 0 | `check-f2.6-triage-83e9438.log` |
| Import, dossier (bijschrift `EODHD VRZN.AS`), back-up en herstel | `sh scripts/verify-f2.6.sh` | `83e9438` | 0 | `verify-f2.6-20261103T164356Z.log` |
| Identiteit en dossier | `sh scripts/verify-f2.1.sh` | `83e9438` | 0 | `verify-f2.1-20261103T164619Z.log` |

Niet opnieuw gedraaid: integratietests, `verify-1b.sh` en de live-proef; het herstel
raakt alleen dit frontendcomponent. Volgende stap: `/finalize-changes`.

### Merge, CI en deploy F2.6 (Claude, 3 november 2026)

`feature/f2.6-eodhd-import` (t/m `2b30e6b`) is gemerged in `main` als `142ef07`; `main`
had sinds de merge-base alleen `*.md` gewijzigd en `merge-tree` meldde geen conflict.

| Stap | Resultaat | Bewijs |
|---|---|---|
| Laag 1 op de merge | exit 0 | `artifacts/check-merge-142ef07.log` |
| Push | `main` = `origin/main` = `142ef07` | `git rev-parse main origin/main` |
| CI `Controle` | `success` | run [41678747893](https://github.com/efhsg/aimm/actions/runs/41678747893) |
| Deploy aimm-dev | exit 0; `DEPLOY GESLAAGD: aimm-dev op 142ef07`; readiness `200` | `artifacts/deploy-20261103T165424Z.log` |
| Back-up vóór migratie | gemaakt | `/srv/aimm-backups/aimm-20261103T165427Z-manual.dump` (hostpad Docker Engine) |
| Migratie | `0004 -> 0005`; schemaversie aimm-dev `0005`, de nieuwste revisie | deploylog; `alembic_version` |

Alle vier containers van aimm-dev draaien. Opruimen van worktree 128 (Compose-project
`pm36-wt128-435c86`, setup `complete`) en de branch volgt na deze commit. Volgende
opdracht: [verify-lib](opdrachten/verify-lib.md).

## Verify-scripts structureel gelijktrekken (Claude, 3 november 2026)

Branch `feature/verify-lib`, worktree 129 (Compose-project `pm36-wt129-bfa0ca`).
Opdracht: [verify-lib](opdrachten/verify-lib.md). Niet gemerged; aimm-dev is niet
gebruikt of gewijzigd.

Gebouwd in `7d117c7`:

- `verify-lib.sh`: `remove_project` ruimt een wegwerpproject op label en naam op, zonder
  env-bestand of `down`. Eerst alle containers met het projectlabel (ook `dc run -d`) en
  de claims, dan netwerken, volumes en images, en daarna de restcontrole. `cleanup`
  gebruikt die functie. `verify-f2.6.sh` heeft geen eigen label meer op de
  nepleverancier.
- `source_commit start|end` in `verify-lib.sh` legt de SHA vast, weigert een vuile
  werkboom (ook ongevolgde bestanden) en controleert aan het eind HEAD en werkboom.
  Alle zeven verify-scripts gebruiken die functie; de kopieën en losse
  `git log`/`git status`-regels zijn weg. Gevolg: ook `verify-1b.sh` en
  `verify-backup.sh` weigeren nu een vuile werkboom; die logden hem eerder alleen.
- `verify-select.sh [<base>]` is de enige koppeling tussen paden en controles; `--check`
  draait in `check.sh`. Aanvullingen op de vroegere tabel in `testing.md`:
  `verify-lib.sh` selecteert alle verify-scripts, een gewijzigd verify-script zichzelf,
  een hulpbestand onder `scripts/` elk verify-script dat het noemt, en de dossierpagina
  en Bedrijfsdata zijn concrete paden. `verify-cleanup.sh` en `verify-select.sh` zelf
  staan, net als `verify-lib.sh` en `verify-f2.6-live.sh`, buiten de koppeling: het zijn
  geen controles van productcode.
- `.githooks/commit-msg` weigert `Co-Authored-By:`; `/merge-deploy` stap 1.3 weigert
  zo'n branch; `commits.md` noemt beide.
- `verify-cleanup.sh [--apply]` hergebruikt `remove_project`; verlaten = log zonder
  afsluitende `Log:`-regel of geen log (in de `artifacts/` van alle worktrees) en ouder
  dan twee uur volgens naam én claimcontainer. `/merge-deploy` stap 8.5 draait het
  zonder `--apply`.
- `verify-f2.6-live.sh` draait eerst droog tegen de nepleverancier (VRZN.AS,
  synthetische sleutel), daarna op een lege database de echte run; `--dry-run` alleen
  droog. De nepleverancier kreeg `/api/user` (niet geteld, zoals bij EODHD) en ISIN en
  PrimaryTicker in `fundamentals`.

| Controle | Commando | Commit | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1, met `verify-select.sh --check` | `sh scripts/check.sh` | `7d117c7` | 0 | `check-verify-lib-7d117c7.log` (koppeling volledig: 6 verify-scripts; 38 passed) |
| Fase 1 | `sh scripts/verify-1b.sh` | `7d117c7` | 0 | `verify-1b-20261103T171236Z.log` |
| Deploy | `sh scripts/verify-deploy.sh` | `7d117c7` | 0 | `verify-deploy-20261103T171406Z.log` |
| Back-up | `sh scripts/verify-backup.sh` | `7d117c7` | 0 | `verify-backup-20261103T171211Z.log` |
| Compose-setup | `sh scripts/verify-compose-setup.sh` | `7d117c7` | 0 | `verify-compose-setup-20261103T171020Z.log` |
| Identiteit en dossier | `sh scripts/verify-f2.1.sh` | `7d117c7` | 0 | `verify-f2.1-20261103T171055Z.log` |
| EODHD-import met nepleverancier | `sh scripts/verify-f2.6.sh` | `7d117c7` | 0 | `verify-f2.6-20261103T171409Z.log` |
| Droge live-run (punt 8) | `sh scripts/verify-f2.6-live.sh --dry-run` | `7d117c7` | 0 | `verify-f2.6-live-20261103T171017Z.log` |

Elk log begint en eindigt met `Bronversie 7d117c7…, werkboom schoon` en sluit af met
`Geen containers, volumes, netwerken of images van <project> meer`. De integratiesuite
(`docker compose run --build --rm test`) is niet nodig: de branch wijzigt `backend/**`
niet.

Bewijs per punt:

- **Punt 1, opruimen na een afwijking.** Een kopie van `verify-f2.6.sh` met een bewuste
  `fail` direct na de start van de nepleverancier, in een wegwerpclone op `7d117c7`
  plus die ene proefcommit: `dc ps -a` toont `…-eodhd` als `Up`, het log eindigt met
  `Geen containers, volumes, netwerken of images van aimm-verify-20261103t171233z-3aa2cb
  meer`. Log: `opruimbewijs-verify-f2.6-20261103T171233Z.log`. De droge live-run ruimde
  ook een draaiende `dc run -d`-nepleverancier op.
- **Punt 3, drie voorbeelden** (`verify-select-voorbeelden.log`, echte commits in een
  wegwerpclone met base `7d117c7`):
  alleen `README.md` en `project/aimm_todo.md` → `sh scripts/check.sh`;
  `backend/src/aimm/evidence/api.py` → `sh scripts/check.sh`,
  `docker compose run --build --rm test`, `sh scripts/verify-f2.6.sh`;
  `compose.yaml` en `scripts/deploy.sh` → `sh scripts/check.sh`,
  `sh scripts/verify-1b.sh`, `sh scripts/verify-deploy.sh`.
- **Punt 4, drift.** Met een tijdelijk `scripts/verify-dummy.sh` faalt
  `verify-select.sh --check` met exit 1 en de melding dat het script niet in de
  koppeling staat; zonder dat bestand exit 0.
- **Punt 6, hook** (`proef-commit-msg-hook.log`, wegwerpclone onder `artifacts/`):
  `Co-authored-by:` en `  CO-AUTHORED-BY:` geweigerd (exit 1), dezelfde commit zonder
  die regel slaagt (exit 0); een commit met `--no-verify` en `Co-Authored-By:` wordt door
  de grep van `/merge-deploy` stap 1.3 gevonden. Een eerste poging in `/tmp` liet de
  hooks ongebruikt: `/tmp` is hier `noexec`; in Git staan beide hooks op `100755`.
- **Punt 7, verlaten run.** Om 17:11:52Z `kill -9` op een lopende
  `verify-f2.1.sh` (project `aimm-verify-20261103t171117z-671612`, log zonder
  afsluitende `Log:`-regel; stack en claims bleven staan). Om 17:12 toonde
  `verify-cleanup.sh` dat project en een gelijktijdig lopende run als `BLIJFT` (jonger
  dan twee uur). Om 17:41, met een kopie onder `artifacts/` waarin alleen `max_age`
  600 s is in plaats van 7200 s (de opdracht vraagt geen twee uur wachten):
  zonder `--apply` `VERLATEN` voor het gestopte project en `BLIJFT` voor een
  gelijktijdig gestarte `verify-f2.1.sh`; met `--apply` `Geen containers, volumes,
  netwerken of images van aimm-verify-20261103t171117z-671612 meer`. De gelijktijdige
  run slaagde daarna (`verify-f2.1-20261103T174144Z.log`), aimm-dev bleef draaien. Log:
  `opruimbewijs-verify-cleanup.log`. De grens van twee uur zelf is niet doorlopen.
- **Punt 8, droog vóór betaald.** De droge run telde `/__count 0` vóór en
  `/__count: 4 requests` na de import, gelijk aan de 4 data-requests in
  `evidence.imports` en aan het verschil van `/api/user` (0 → 4). Sleutel synthetisch,
  `EODHD_BASE_URL` naar de nepleverancier; geen request naar EODHD.

`909c0c0` merget `main` (alleen `*.md`: commit-push, finalize-changes, merge-deploy)
in de branch; de conflicten in `finalize-changes.md` en `merge-deploy.md` zijn opgelost
met de tekst van `main` plus de aanvullingen van deze opdracht. Sinds `7d117c7` is alleen
`*.md` gewijzigd, dus het bewijs hierboven geldt ongewijzigd.

Open: de overgang naar de echte run (`dc down --volumes`, daarna de live-doorloop) is
niet gedraaid; de opdracht vraagt geen echte run en die kost EODHD-calls. Review en
triage: zie [Verwerking review verify-lib](#verwerking-review-verify-lib-claude-3-november-2026).

### Verwerking review verify-lib (Claude, 3 november 2026)

Review: OpenAI/Codex, `/review-changes`, **FAIL** t/m `c4feab2` (scope
`0817c45..c4feab2`), letterlijk:

> **Bevindingen**
>
> - scripts/verify-cleanup.sh:90 — **hoog** — Een nog actieve verify-run wordt na twee
>   uur als `VERLATEN` aangemerkt: zijn log is open en beide leeftijden overschrijden de
>   grens. `--apply` verwijdert vervolgens zijn containers, volumes en images. Er is geen
>   controle op een actieve eigenaar en geen maximale looptijd die dit uitsluit. Daarmee
>   schendt het script de eis dat lopende runs blijven staan. Herstel: voeg een
>   betrouwbare activiteit-/eigenaarscontrole toe, bijvoorbeeld een lock die de
>   verify-run vasthoudt, en controleer die opnieuw vóór verwijdering. `[ZEKER]`
>
> **Kanttekeningen**
>
> - scripts/verify-select.sh:45 — **middel** — `verify-select.sh` en `verify-cleanup.sh`
>   zijn extra uitzonderingen op de driftcontrole; opdrachtpunt 4 staat uitsluitend
>   `verify-lib.sh` en `verify-f2.6-live.sh` toe. Als hulpmiddelen hoeven ze niet vanzelf
>   als productverificatie te draaien: de selector draait al via `check.sh`, terwijl
>   cleanup een beheerhandeling is. De uitsluiting is dus inhoudelijk verdedigbaar, maar
>   voldoet niet aan het vastgelegde contract. Herstel: leg deze uitzonderingen expliciet
>   vast bij de eigenaar van de afspraak en borg hoe hun werking wordt gecontroleerd.
>   `[ZEKER]`
>
> **Open vóór merge**
>
> - project/aimm_implementation_report.md:949 — De echte twee-uursgrens is **niet
>   getoetst**. Het gelezen `opruimbewijs-verify-cleanup.log` bevestigt een gewijzigde
>   kopie met `max_age=600`; de beschermde actieve run was slechts enkele seconden oud.
>   Dit bewijst opruimen met die kopie, maar geen bescherming van een actieve run boven
>   de grens. Maak tijd of grens gericht instelbaar, met standaard 7200 seconden, zodat
>   de proef het gecommitte script uitvoert. Leg ook grensgevallen en behoud van een oude
>   actieve run vast. Ontbrekend bewijs staat los van het hierboven bevestigde defect.
>
> **Gecontroleerd** — Alle 20 gewijzigde bestanden volledig gelezen en aanroepers
> gecontroleerd, inclusief projectisolatie, opruimvolgorde, broncommitcontrole,
> selectie, commit-hook en de gedeelde droge/live-doorloop. Mergecommit `909c0c0` behoudt
> inhoudelijk de wijzigingen van `main` […]. Het verslag registreert groene controles op
> `7d117c7`; daarna wijzigde uitsluitend Markdown. […] Geen bestanden gewijzigd en geen
> controles of verify-scripts uitgevoerd.

Triage (getoetst tegen `c4feab2`, gelijk aan HEAD bij de triage): 3 punten, 0
afgewezen, 3 geldig (hoog 1, middel 2). Status **HERSTEL VÓÓR MERGE**.

1. **Lopende run ouder dan de grens als verlaten aangemerkt** — defect, hoog, M. Bevestigd:
   `assess` keek alleen naar de `Log:`-regel en de leeftijd; niets toonde dat de eigenaar
   leefde. Herstel: `verify-lib.sh` neemt na het aanmaken van het log een `flock` op fd 9,
   die het proces (en de kindprocessen die fd 9 erven) vasthoudt zolang het leeft.
   `verify-cleanup.sh` noemt een log met een bezette lock `lopend` en laat het project
   staan, ongeacht de leeftijd; `--apply` beoordeelt elk project vlak vóór het
   verwijderen opnieuw. Grens: een run waarvan het log niet in een worktree van deze
   repository staat (een losse clone), is niet als lopend te herkennen; dat staat in de
   kop van het script.
2. **Extra uitzonderingen op `--check` niet vastgelegd** — afwijking van opdrachtpunt 4,
   middel, S. Herstel: de vier uitzonderingen en hun borging staan nu in
   `.claude/rules/testing.md` → Welke controles bij welke wijziging, met een aanvulling
   in [de opdracht](opdrachten/verify-lib.md). `verify-select.sh` draait als `--check`
   in `check.sh`; een wijziging aan `verify-cleanup.sh` of `verify-lib.sh` selecteert nu
   `sh scripts/verify-cleanup.sh` (alleen tonen).
3. **Grens niet getoetst met het gecommitte script** — ontbrekend bewijs, middel, M.
   Herstel: `verify-cleanup.sh --max-age <s>` (standaard 7200); de proef hieronder draait
   het gecommitte script.

Herstel in `36fe903`. Bewijs op `36fe903`:

| Controle | Commando | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `check-verify-lib-36fe903.log` (koppeling volledig; 38 passed) |
| Fase 1 (ook de lopende run B hieronder) | `sh scripts/verify-1b.sh` | 0 | `verify-1b-20261103T182153Z.log` |
| Deploy | `sh scripts/verify-deploy.sh` | 0 | `verify-deploy-20261103T182347Z.log` |
| Back-up | `sh scripts/verify-backup.sh` | 0 | `verify-backup-20261103T182344Z.log` |
| Compose-setup | `sh scripts/verify-compose-setup.sh` | 0 | `verify-compose-setup-20261103T182341Z.log` |
| Identiteit en dossier | `sh scripts/verify-f2.1.sh` | 0 | `verify-f2.1-20261103T182350Z.log` |
| EODHD-import met nepleverancier | `sh scripts/verify-f2.6.sh` | 0 | `verify-f2.6-20261103T182353Z.log` |
| Droge live-run | `sh scripts/verify-f2.6-live.sh --dry-run` | 0 | `verify-f2.6-live-20261103T182340Z.log` |
| Opruimer (punt 7 en de triage) | `sh scripts/verify-cleanup.sh [--apply] [--max-age 60]` | zie hieronder | `opruimbewijs-verify-cleanup-36fe903.log`, `verify-cleanup-20261103T182313Z.log` |

Elk verify-log begint en eindigt met `Bronversie 36fe903…, werkboom schoon` en sluit af
met `Geen containers, volumes, netwerken of images van <project> meer`.

Opruimproef met het gecommitte script: run A (`verify-f2.1.sh`, project
`aimm-verify-20261103t182038z-b35c8f`) om 18:21:45Z gestopt met `kill -9`. De lock kwam
om 18:21:49Z vrij, toen het laatste kindproces klaar was. Run B (`verify-1b.sh`,
`aimm-verify-20261103t182153z-c51c20`) liep tegelijk. Om 18:23, met B ouder dan 75 s:

- `--max-age twee`: exit 2.
- Standaardgrens 7200 s: A `BLIJFT` (jonger dan 7200 s, log open zonder lock), B
  `BLIJFT` (run loopt nog: lock bezet); niets op te ruimen.
- `--max-age 60`, alleen tonen: A `VERLATEN`, B `BLIJFT` (lock bezet), hoewel B ouder is
  dan de grens.
- `--apply --max-age 60`: alleen A opgeruimd (`Geen containers, volumes, netwerken of
  images van aimm-verify-20261103t182038z-b35c8f meer`); daarna 0 containers van A. B
  draaide door (web, api en db `Up`) en slaagde; aimm-dev bleef draaien.

Een eerste startpoging van de vijf overige verify-scripts gaf mijn aanroep per ongeluk
de scriptnaam als argument; elk weigerde met exit 2 vóór het aanmaken van iets. De
herhaling hierboven is de geldige run.

Open: dezelfde overgang naar de echte live-run als hierboven. Volgende stap:
`/finalize-changes`, daarna `/commit-push` en `/merge-deploy`.

### Merge, CI en deploy verify-lib (Claude, 3 november 2026)

- `/finalize-changes` op de eindcommit `42d9a4b`: uitkomst "No changes" (werkboom schoon,
  niets gestaged). Sinds `36fe903`, waarop laag 1 en alle verify-scripts groen draaiden,
  wijzigde alleen Markdown; dat bewijs geldt dus voor de eindcommit.
- Merge: `b5b0a79` (`git merge --no-ff feature/verify-lib`), na de voorcontroles van
  `/merge-deploy` (geen `Co-Authored-By:`, `main` ongewijzigd sinds de merge-base, geen
  conflict).
- Laag 1 op het mergeresultaat: `sh scripts/check.sh`, exit 0,
  `artifacts/check-merge-b5b0a79.log` (koppeling volledig, 38 passed).
- Push: `0817c45..b5b0a79`; `main` gelijk aan `origin/main`.
- CI: workflow `Controle`, run
  [41695505603](https://github.com/efhsg/aimm/actions/runs/41695505603), `success` op
  `b5b0a79`.
- Deploy: `sh scripts/deploy.sh`, exit 0, `artifacts/deploy-20261103T183807Z.log`:
  `DEPLOY GESLAAGD: aimm-dev op b5b0a79`, readiness `200`; back-up
  `/srv/aimm-backups/aimm-20261103T183811Z-manual.dump`. Geen migratie in de merge;
  schema blijft op `0005`.

## Releasecontract voor de lus van PromptManager (Claude, 4 november 2026)

Branch `feature/release-contract`, worktree 131 (Compose-project `pm36-wt131-4c927b`).
Opdracht: de AIMM-implementatieprompt in PromptManager
(`.ai/features/loop-engineering/prompts/aimm-release.md`; plan §Fase 1 en §Fase 4).
Niet gemerged; aimm-dev is niet gebruikt of gewijzigd.

Gebouwd:

- `.ai/loop.json`: `check_commands` `sh scripts/check.sh` en
  `docker compose run --build --rm test`, `release_command` `sh scripts/release.sh`.
  `protected_paths`: de controles (`check.sh`, `api-types.sh`, `verify-*`), `release.sh`,
  `deploy.sh`, `.github`, `.githooks`, `.ai/loop.json` en de test-, lint- en
  typeconfiguratie (`backend/pyproject.toml`, `backend/tests/conftest.py`,
  `frontend/eslint.config.mjs`, `frontend/tsconfig.json`,
  `frontend/playwright.config.ts`). Gevolg: een dependencywijziging in
  `backend/pyproject.toml` vraagt in de lus een besluit van de eigenaar.
- `scripts/release.sh <branch>` en `--revert <merge-sha>`; exitcodes `0` geslaagd, `1`
  fout tijdens de uitvoering, `2` geweigerd zonder wijziging, `3` verschoven basis
  (ook bij een mergeconflict: de remedie is dezelfde, `main` in de branch mergen). De
  revert-commit ontstaat zonder checkout (`git merge-tree --merge-base` plus
  `git commit-tree`) en gaat met `merge --no-ff` naar `main`, omdat de pre-commit-hook
  een gewone commit met code op `main` weigert. De deploycontrole hergebruikt een
  succesregel met back-up uit `artifacts/deploy-*.log` als die commit de wijziging
  bevat, zoals de hervatting in het PromptManager-plan.
- `scripts/deploy.sh --require-backup`: zonder databasevolume exit 2 (niets gewijzigd),
  zonder schema exit 1 vóór het bouwen; zonder vlag ongewijzigd.
- `scripts/verify-release.sh` met regels in `verify-select.sh` (`scripts/release.sh`,
  `scripts/deploy.sh`, `.githooks/*`); README → Bijwerken na een merge.
- `.ai/features/f2-7/spec.md` voor de eerste proef: catalogus en volledigheidscontrole
  op synthetische snapshots, zonder migratie, zodat `--revert` in de proef bruikbaar
  blijft. Normalisatie van `fundamentals` en opslag van snapshots vallen erbuiten. De
  vijf verplichte koppen zijn gevuld (zelfde koppenparser als `LoopRegistrationService`
  nagebootst).

De verify-scripts eisen een gecommitte HEAD. De runs draaiden daarom op een tijdelijke
commit `336df4d` (tree `34d4a8c`), die daarna met `git reset --soft` is teruggedraaid;
de opdracht vroeg eerst niet te committen. Omdat `/review-changes` alleen commits
beoordeelt, is het werk daarna in één commit op de branch gezet. Die commit verschilt
van `336df4d` alleen in `*.md` (dit verslag en de todo); de overige bestanden zijn
byte-gelijk gecontroleerd.

| Controle | Commando | Commit | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | `336df4d` | 0 | `check-336df4d.log` (koppeling volledig: 7 verify-scripts) |
| Release en `--require-backup` | `sh scripts/verify-release.sh` | `336df4d` | 0 | `verify-release-20261104T180037Z.log`, releaselogs `…-release-1..8.log` |
| Deploy | `sh scripts/verify-deploy.sh` | `336df4d` | 0 | `verify-deploy-20261104T180038Z.log` |

`verify-select.sh` selecteerde precies deze drie. De integratiesuite is niet nodig:
`backend/**` is niet gewijzigd. Elk verify-log begint en eindigt met `Bronversie
336df4d…, werkboom schoon` en sluit af met `Geen containers, volumes, netwerken of
images van <project> meer`.

Bewijs per punt (`verify-release-20261104T180037Z.log`, stappen 4–13):

- `--require-backup` zonder databasevolume: exit 2, `Geweigerd: --require-backup, maar
  het volume …_db-data bestaat niet`; geen volume en geen deploylog.
- Geslaagde release: merge `702879b`, `LAAG 1 GESLAAGD`, push, `DEPLOY GESLAAGD: <project>
  op 702879b; back-up: aimm-20261104T…Z-manual.dump in het volume …`, exit 0.
- Herhaalde aanroep na die release: `Al gemerged`, `Al gedeployd`, dezelfde succesregel;
  HEAD, origin, werkboom en aantal deploylogs ongewijzigd; exit 0.
- Herhaalde aanroep na een merge zonder push: `De merge is nog niet gepusht`, check.sh,
  push en één nieuwe deploy; geen tweede merge; exit 0.
- check.sh rood (opmaakfout): exit 1, `Lokale merge ongedaan; main is gelijk aan
  origin/main`; geen push of deploy.
- Verschoven basis: exit 3, `BASIS VERSCHOVEN` met het gewijzigde pad; toestand
  ongewijzigd.
- Revert van `702879b`: revert-commit `28b1a5c` (`This reverts commit 702879b…`) via
  merge `f8e1099`, met de hooks van `.githooks` actief; de wijziging is weg en een
  latere wijziging blijft staan; deploy met back-up, exit 0.
- Herhaalde revert: `main bevat al revert 28b1a5c`, `Al gedeployd`; toestand
  ongewijzigd; exit 0.
- Revert van een merge met een migratie: exit 2, `bevat een migratie` met het pad;
  toestand ongewijzigd.
- Geen van de vier geheimen in de releaselogs, de deploylogs of het verify-log.

Zelfcontrole: geen nieuwe punten na de verify-runs.

Open:

- `--require-backup` bij een database zonder schema is niet doorlopen; de opdracht
  vraagt alleen het geval zonder volume.
- Een push die geweigerd wordt (exit 1, lokale merge ongedaan) en een conflict bij het
  terugzetten (exit 2) zijn niet doorlopen.
- Voor F2.7 zelf blijft de voorwaarde uit de canonical-validatie (aansluiting op het
  jaarverslag) open; de spec noemt dat bij de acceptatietest van de eigenaar.
- Review door een andere sessie.

### Verwerking review release-contract (Claude, 4 november 2026)

Letterlijke review (OpenAI/Codex, andere sessie, via `/review-changes`):

> **FAIL** (t/m `c70d1ab`; scope `636c7f1ebf0fc867e49fed2d6b5b71bf1c58b0e4..c70d1ab617d0456b67e0eedb35a1ff145ae7f45b`).
>
> **Bevindingen**
>
> - scripts/release.sh:226 — **hoog** — De voorcontroles gebruiken de vastgelegde
>   branch-SHA `$target`, maar de daadwerkelijke merge gebruikt `$arg`. Bij een lokale
>   branch en tag met dezelfde naam kan Git daardoor de tag mergen. De basiscontrole,
>   conflictcontrole en controle van commitberichten gelden dan voor een andere commit
>   dan degene die wordt gepusht en gedeployd. De afsluitende deploycontrole ontdekt dit
>   pas nadat de verkeerde code live kan staan. Herstel: merge de reeds gecontroleerde
>   SHA `$target` en voeg een gericht verificatiegeval met een gelijknamige branch en
>   tag toe. `[ZEKER]`
>
> **Kanttekeningen**
>
> - De worktree is schoon; de wijzigingen zijn inmiddels gecommit in `c70d1ab`. Er zijn
>   geen ongecommitte wijzigingen buiten het oordeel.
> - Revert via een afzonderlijke commit en merge, exit 3 bij mergeconflicten en
>   bescherming van `backend/pyproject.toml` passen bij de beschreven keuzes.
> - Historische deploylogs als hervattingsbewijs volgen het PromptManager-plan. Dit
>   bewijst een eerdere geslaagde deploy, niet de actuele gezondheid van de instantie.
> - De beperkte F2.7-proef houdt de aansluiting op het jaarverslag expliciet open.
>
> **Open vóór merge**
>
> - Herstel de hoge bevinding en leg het bijbehorende verificatiebewijs vast.
> - De genoemde gevallen zonder schema, met geweigerde push en met revertconflict
>   blijven zonder uitvoeringsbewijs.
> - Het bestaande bewijs op `336df4d` is bruikbaar: de logs melden geslaagde controles
>   en volledige opruiming; tegenover `c70d1ab` verschillen uitsluitend verslag en todo.
>
> **Gecontroleerd** Alle negen gewijzigde bestanden volledig gelezen; aanroepers,
> exitcodes, merge/revert, foutafhandeling, back-upvoorwaarden, projectisolatie, invoer
> en bewijs beoordeeld. Voor hergebruik zijn `deploy.sh`, `verify-lib.sh`,
> `verify-deploy.sh` en `merge-deploy.md` vergeleken. Geen bestanden gewijzigd en geen
> tests of verify-scripts uitgevoerd.

Triage (t/m `c70d1ab`, gelijk aan HEAD bij de triage): 1 betwist punt, geldig (hoog);
status HERSTEL VÓÓR MERGE.

- **Geldig, hoog, S — merge op naam in plaats van SHA.** Nagespeeld in een
  wegwerprepository: met een branch en een tag `feat` op verschillende commits merget
  `git merge --no-ff --no-edit feat` de tag (`Merge tag 'feat'`, `HEAD^2` = tagcommit).
  Herstel in `52e92b1`: `release.sh` merget `$target` met het bericht
  `Merge branch '<branch>'`. `verify-release.sh` zet in de stap van de geslaagde release
  een gelijknamige tag op een andere commit en controleert dat `HEAD^2` de branch is en
  dat de tekst van de tagcommit niet in `main` staat.
- Informatie: hervatting op historische deploylogs volgt het PromptManager-plan
  (§Fase 4, hervatting); de actuele gezondheid controleert `deploy.sh` alleen bij een
  nieuwe deploy. De niet doorlopen gevallen (database zonder schema, geweigerde push,
  revertconflict) en de open voorwaarde van F2.7 stonden al onder Open hierboven.

| Controle | Commando | Commit | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | `52e92b1` | 0 | `check-52e92b1.log` |
| Release en `--require-backup` | `sh scripts/verify-release.sh` | `52e92b1` | 0 | `verify-release-20261104T181536Z.log` (merge `b92ab62`, `HEAD^2` = branch, geen tagtekst) |
| Deploy | `sh scripts/verify-deploy.sh` | `52e92b1` | 0 | `verify-deploy-20261104T181538Z.log` |

`verify-select.sh` selecteerde precies deze drie. Beide verify-logs beginnen en eindigen
met `Bronversie 52e92b1…, werkboom schoon` en ruimen hun project volledig op.

Zelfcontrole op de herstel-diff: geen nieuwe punten (`$arg` wordt verder alleen als
`refs/heads/$arg` gebruikt).

### Merge, CI en deploy release-contract (Claude, 4 november 2026)

- `/finalize-changes` op de eindcommit `69ac29e`: uitkomst "No changes" (werkboom schoon,
  niets gestaged). Sinds `52e92b1`, waarop laag 1, `verify-release.sh` en
  `verify-deploy.sh` groen draaiden, wijzigde alleen Markdown; dat bewijs geldt dus voor
  de eindcommit.
- Merge: `af83be0` (`git merge --no-ff feature/release-contract`), na de voorcontroles
  van `/merge-deploy` (geen `Co-Authored-By:`, `main` ongewijzigd sinds de merge-base,
  geen conflict).
- Laag 1 op het mergeresultaat: `sh scripts/check.sh`, exit 0,
  `artifacts/check-merge-af83be0.log` (koppeling volledig: 7 verify-scripts; 38 passed).
- Push: `636c7f1..af83be0`; `main` gelijk aan `origin/main`.
- CI: workflow `Controle`, run
  [41887299774](https://github.com/efhsg/aimm/actions/runs/41887299774), `success` op
  `af83be0`.
- Deploy: `sh scripts/deploy.sh`, exit 0, `artifacts/deploy-20261104T182805Z.log`:
  `DEPLOY GESLAAGD: aimm-dev op af83be0`, readiness `200`; back-up
  `/srv/aimm-backups/aimm-20261104T182812Z-manual.dump`. Geen migratie in de merge;
  schema blijft op `0005`.
- Opmerking voor PromptManager: op aimm-dev is de back-upnotitie in de succesregel een
  hostpad (`/srv/aimm-backups/…dump (hostpad van de Docker Engine)`), geen kale
  bestandsnaam. Ze begint niet met `geen` of `niet gemaakt` en telt dus als bewijs.

## Acceptatieomgeving voor loops van PromptManager (Claude, 8 november 2026)

Opdracht: [acceptance-start](opdrachten/acceptance-start.md). Gebouwd vanuit de PromptManager-feature
`parallelle-loops` (project 12); de branch `feature/acceptatie-start-hook` is daar met `git worktree`
gemaakt, niet met `worktree/create`. Start review en merge daarom vanuit een nieuwe worktree met
`source_branch: feature/acceptatie-start-hook`.

- `6dccb11`: `.promptmanager/acceptance-start.sh` volgens het contract in de opdracht.
- README (bestandentabel, PromptManager-worktree) en `workflow.md` → Lus van PromptManager: acceptatie
  vóór `release_command`, één loop tegelijk naar `main`.
- Proef in de PromptManager-runner, minimale omgeving `PATH HOME DOCKER_HOST`:

| Meting | Uitkomst |
|---|---|
| `aimm-pl-spike-1` (poort 8505) | exit 0, 25 s; laatste regel `ACCEPTANCE_URL=http://aimm-pl-spike-1.localhost:8505` |
| Herhaling | exit 0, 8 s; `Seed gereed` met hetzelfde id |
| `aimm-pl-spike-2` (poort 8506) naast spike-1 en aimm-dev | exit 0, 25 s |
| Schijf agent-Engine | images +57 MB, volumes +147 MB |

- Laag 1 en verify-scripts op deze branch: zie Verwerking review hieronder.
- Open: de acceptatie-URL in de browser van Erwin; opruimen van de spike-stacks en -worktrees
  (`aimm-pl-spike-1/2`) na die controle.

Zelfcontrole: geen punten (Correct: weigering in de hoofdmap en bij een andere `.env`; Compleet: README
en `workflow.md` noemen het script).

### Verwerking review acceptance-start (Claude, 8 november 2026)

Worktree `feature/acceptance-start` (PromptManager-worktree 149, Compose-project `pm36-wt149-f89fa1`),
gemaakt met `worktree/create` vanaf `feature/acceptatie-start-hook`.

Letterlijke review (OpenAI/Codex, andere sessie, via `/review-changes`):

> **PASS** (t/m `3d1d063`; scope `90b2e49b7d8ed7b62979d9918dba43c4f6216faa..3d1d06360e5fc60deaacaacc7a69764b515effdc`). Geen bevindingen.
>
> **Open vóór merge**
>
> - Het verslag:1294 vermeldt dat `sh scripts/check.sh` en de geselecteerde
>   `sh scripts/verify-compose-setup.sh` niet zijn gedraaid. Leg bronversie, commando,
>   exitstatus en logpad vast.
> - `verify-compose-setup.sh` controleert de nieuwe acceptatiehook niet. De beschreven
>   spikeproeven missen een sluitende koppeling aan de gecommitte bronversie en een
>   uitvoeringslog.
> - De browsercontrole en opruiming van de spikeomgevingen staan open. Houd de
>   afgesproken mergevolgorde met PromptManager `feature/parallelle-loops` aan.
>
> **Gecontroleerd** Alle vijf gewijzigde bestanden volledig gelezen en aanroepers
> gecontroleerd; invoervalidatie, weigering in de hoofdmap, projectisolatie, startvolgorde,
> foutafhandeling, herhaalbaarheid, seedtransactie, geheimen en URL-contract beoordeeld,
> inclusief de PromptManager-aanroeper. Voor hergebruik vergeleken met `compose-setup.sh`,
> `setup-env.sh`, `deploy.sh` en `verify-lib.sh`; de bestaande seed wordt gebruikt. Geen
> bestanden gewijzigd en geen tests of controlescripts uitgevoerd.

Triage (t/m `3d1d063`, gelijk aan HEAD bij de triage): 0 betwiste punten, 3 bekende open
punten; status GEEN HERSTEL.

- Laag 1 en `verify-compose-setup.sh`: gedraaid op `3d1d063`, zie de tabel.
- Koppeling van de hook aan de bronversie: de hook draaide zelf op `3d1d063` (schone werkboom),
  met de minimale omgeving van het contract en een log per run. Een eigen verify-script voor
  de hook is niet gemaakt: een fout blokkeert alleen die loop en is zichtbaar aan exit en
  URL (`testing.md` → Proportioneel testen).
- Browsercontrole, opruimen van `aimm-pl-spike-1/2` en de mergevolgorde: blijven open, zie
  Open hierboven en de opdracht.

| Controle | Commando | Commit | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh main` | `3d1d063` | 0 | — (`check.sh`, `verify-compose-setup.sh`) |
| Laag 1 | `sh scripts/check.sh` | `3d1d063` | 0 | `check-acceptance-start.log` |
| Compose-setup | `sh scripts/verify-compose-setup.sh` | `3d1d063` | 0 | `verify-compose-setup-20261108T212128Z.log` |
| Hook | `env -i PATH HOME DOCKER_HOST timeout 1800 sh .promptmanager/acceptance-start.sh pm36-wt149-f89fa1` | `3d1d063` | 0 | `acceptance-start-1.log` (25 s; laatste regel `ACCEPTANCE_URL=http://pm36-wt149-f89fa1.localhost:8507`) |
| Herhaling | hetzelfde commando | `3d1d063` | 0 | `acceptance-start-2.log` (9 s; `Seed gereed` met hetzelfde id `1d3f276c-…`) |

- Een eerdere herhaling zonder `DOCKER_HOST` gaf exit 1 (geen verbinding met de Engine):
  een fout in de aanroep, niet in het script.
- Na de runs: `db`, `api` en `web` draaien, `backup` niet; `web` antwoordt in de container
  met HTTP 200. De hostpoort `127.0.0.1:8507` is vanuit de agentcontainer niet bereikbaar.
- Weigeringen: andere naam exit 1 (`.env hoort bij project …`), ongeldige naam `Fout` exit 2,
  aanroep in de hoofdmap exit 1 (`Geweigerd: … hoofdmap`).

Zelfcontrole: geen herstel-diff, geen punten.

### Bijwerken met main en finalize (Claude, 8 november 2026)

- `/finalize-changes` op `0866ba3`: uitkomst "No changes" (werkboom schoon, niets gestaged; geen
  ontwerp in `.ai/features/` hoort bij deze branch).
- De eerste `/merge-deploy` stopte vóór elke mutatie: `main` had sinds de merge-base `90b2e49`
  code gewijzigd (rapportage-identiteit), en dit verslag noemde de finalize-uitkomst nog niet.
- `49bc9c5` merget `main` (`15ed615`) in de branch, zonder conflict.

| Controle | Commando | Commit | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh main` | `49bc9c5` | 0 | — (`check.sh`, `verify-compose-setup.sh`) |
| Laag 1 | `sh scripts/check.sh` | `49bc9c5` | 0 | `check-49bc9c5.log` |
| Compose-setup | `sh scripts/verify-compose-setup.sh` | `49bc9c5` | 0 | `verify-compose-setup-20261108T214941Z.log` (`Bronversie 49bc9c5…, werkboom schoon`) |
| Hook | `env -i PATH HOME DOCKER_HOST timeout 1800 sh .promptmanager/acceptance-start.sh pm36-wt149-f89fa1` | `49bc9c5` | 0 | `acceptance-start-49bc9c5.log` (23 s; `ACCEPTANCE_URL=http://pm36-wt149-f89fa1.localhost:8507`; seed-id `1d3f276c-…` ongewijzigd; `web` intern HTTP 200) |

Na `49bc9c5` wijzigt alleen dit verslag; het bewijs geldt dus voor de eindcommit. Open blijft de
acceptatie-URL in de browser van Erwin.

### Merge, CI en deploy acceptance-start (Claude, 8 november 2026)

- `/finalize-changes` op `0866ba3`: "No changes". Na de merge van `main` in de branch (`49bc9c5`)
  draaiden laag 1, `verify-compose-setup.sh` en de hook groen; daarna wijzigde alleen Markdown
  (`f19670b`). Zie Bijwerken met main en finalize hierboven.
- Merge: `5ecff37` (`git merge --no-ff feature/acceptance-start`), na de voorcontroles van
  `/merge-deploy` (geen `Co-Authored-By:`, `main` ongewijzigd sinds de merge-base, geen conflict).
- Laag 1 op het mergeresultaat: `sh scripts/check.sh`, exit 0, `artifacts/check-merge-5ecff37.log`
  (150 passed).
- Push: `15ed615..5ecff37`; `main` gelijk aan `origin/main`.
- CI: workflow `Controle`, run
  [42527341567](https://github.com/efhsg/aimm/actions/runs/42527341567), `success` op `5ecff37`.
- Deploy: `sh scripts/deploy.sh`, exit 0, `artifacts/deploy-20261108T215318Z.log`:
  `DEPLOY GESLAAGD: aimm-dev op 5ecff37`, readiness `200`; back-up
  `/srv/aimm-backups/aimm-20261108T215321Z-manual.dump`. Geen migratie in de merge; nieuwste
  revisie blijft `0010`.
- Open: de acceptatie-URL in de browser van Erwin (opdracht, Eindtoestand); opruimen van de
  spike-stacks en -worktrees `aimm-pl-spike-1/2`. Het script wordt pas gebruikt met PromptManager
  `feature/parallelle-loops`.

## ESEF leidend herstel (Claude, 11 november 2026)

Opdracht: [esef-leidend-herstel](../.ai/features/.archive/esef-leidend-herstel/spec.md), B1–B7 uit de
review van loop 117. Worktree `bugfix/esef-leidend-herstel` (PromptManager-worktree 161,
Compose-project `pm36-wt161-11e200`), gemaakt met `worktree/create`.

- `434735c`: rekencontrole vangt onleesbare perioden en rekenfouten af per groep (B1, B2);
  Evidence levert `choosable`, `automatic` en `block_lifted` per regel (B3, B4, B7); een
  keuzesnapshot bewaart alle dragende bronnen (B5); `aimm bevestiging` toont ontbrekende
  regels en kalendertekorten (B6).
- Een periodetekst die geen datum is (`"gisteren"`) blijft genegeerd, zoals de bestaande test
  vastlegt; alleen een leesbare maar niet te berekenen periode geeft `fout`.

Zelfcontrole bij de bouw: 3 punten hersteld (KISS: `choosable` privé; Compleet: README noemde
"geen bronwaarde"; mypy-cache).

### Verwerking review esef-leidend-herstel (Claude, 11 november 2026)

Letterlijke review (OpenAI/Codex, andere sessie, via `/review-changes`):

> **FAIL** (t/m `434735c`; scope `d7cff5e5988d31a72ca88e41525fc520d4fe5366..434735cba2b7d67bb5d432546b5f900632fd2bca`).
>
> **Bevindingen**
>
> - completeness.py:828 — **hoog** — De extra snapshotbronnen verruimen onbedoeld de eisen
>   aan een EODHD-keuze. Voor dezelfde combinatie: ESEF 100, EODHD 100, document 99,
>   controles geslaagd en een keuze voor EODHD 100. Nu krijgt het snapshot ook de ESEF-bron.
>   Daardoor zet `snapshot_observations` `esef=True` en slaat `_unconfirmed` de verplichte
>   documentbevestiging over. De combinatie wordt `beschikbaar` en verliest haar
>   aandachtspunt; vóór deze wijziging bleef zij `ongeldig`. Herstel: bewaar alle dragende
>   bronnen, maar behoud bij validatie de gekozen bronsoort en de documenteis voor EODHD;
>   voeg dit geval als regressietest toe. `[ZEKER]`
> - completeness.py:1064 — **middel** — `_choosable` kopieert de status- en blokkaderegels
>   uit api.py:844. Daarmee blijven weergave en keuzevalidatie afzonderlijke implementaties
>   van dezelfde regel. Herstel: laat beide één gedeelde Evidence-regel gebruiken. `[ZEKER]`
>
> **Open vóór merge**
>
> - Het implementatieverslag bevat geen bewijs voor eindcommit `434735c` met commando,
>   exitstatus en logpad. De aanwezige check- en integratielogs tonen geslaagde uitvoer,
>   maar zonder commitkoppeling.
> - De logs voor `verify-1b`, `verify-f2.1` en `verify-f2.6` stoppen vóór uitvoering wegens
>   een ongecommitte werkboom. Geslaagd bewijs op de branchcode ontbreekt nog.
>
> **Gecontroleerd** Alle 14 gewijzigde bestanden volledig gelezen; aanroepers,
> foutafhandeling, bronregels, snapshotopslag, transport, typen, toegang en tests statisch
> beoordeeld. Bij hergebruik zijn onder meer `_xbrl_period`, `_confirmed_value` en `_chosen`
> vergeleken. Werkmap schoon; geen bestanden gewijzigd en geen controles uitgevoerd.

Triage (t/m `434735c`, gelijk aan HEAD bij de triage): 2 betwiste punten, beide geldig (hoog 1,
middel 1), 2 bekende open punten; status HERSTEL VÓÓR MERGE.

1. **EODHD-keuze verruimd (hoog, defect, S):** bevestigd met een proef
   (`artifacts/proef_eodhd_keuze.py`): op `434735c` `beschikbaar`, na herstel `ongeldig`.
   Herstel: `snapshot_observations` krijgt de actuele keuzes; bij een keuze beslist alleen de
   gekozen bronsoort (`_deciding_sources`), de andere dragende bronnen blijven herkomst.
   Regressietest `test_een_gekozen_eodhd_waarde_gelijk_aan_esef_vraagt_nog_steeds_het_document`.
2. **Dubbele kiesregel (middel, defect, S):** `choosable` in `completeness.py` is nu de enige
   regel; `api._chosen` weigert met `not choosable(...)` en `_refusal` kiest alleen de melding.
3. **Bewijs op de eindcommit en de verify-scripts:** open; `/finalize-changes` draait
   `verify-1b`, `verify-f2.1` en `verify-f2.6` op de eindcommit.

| Controle | Commando | Bron | Exit | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | herstel op `434735c`, werkboom gelijk aan de herstelcommit | 0, `LAAG 1 GESLAAGD` | `esef-herstel-check-r1.log` |
| Integratiesuite | `docker compose --profile tools run --build --rm test` | idem | 0, `102 passed` | `esef-herstel-integratiesuite-r1.log` |
| Selectie herstel-diff | `sh scripts/verify-select.sh 434735c` | idem | 0 | `check.sh`, `test`, `verify-f2.6.sh` |

Zelfcontrole na herstel: geen punten (Correct: een keuze staat altijd bij `current`, anders
`ValueError`; Compleet: `grep _choosable` leeg; DRY: meldingen verplaatst, niet gekopieerd).

### Afronding esef-leidend-herstel (Claude, 11 november 2026)

Codebasis `7925618` (HEAD `792561898189131eda0a0246bdb12c120b2fae9f`, werkboom schoon; scope
`d7cff5e..7925618`, commits `434735c` en `7925618`; deze afronding voegt alleen documentatie toe). Selectie met
`sh scripts/verify-select.sh main`: `check.sh`, de integratiesuite, `verify-1b`, `verify-f2.1`
en `verify-f2.6`.

| Controle | Commando | Exit | Uitkomst | Log (in `artifacts/`) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` | `finalize-check.log` |
| Integratiesuite | `docker compose --profile tools run --build --rm test` | 0 | `102 passed` | `finalize-test.log` |
| Verify 1b | `sh scripts/verify-1b.sh` | 0 | `ALLE CONTROLES GESLAAGD` | `verify-1b-20261111T035502Z.log` |
| Verify F2.1 | `sh scripts/verify-f2.1.sh` | 0 | `F2.1 VERIFICATIE GESLAAGD` | `verify-f2.1-20261111T035502Z.log` |
| Verify F2.6 | `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` | `verify-f2.6-20261111T035007Z.log` (op `792561898`, schone werkboom; hergebruikt) |

Open:
- De regressietest voor de EODHD-keuze (`test_een_gekozen_eodhd_waarde_gelijk_aan_esef_vraagt_nog_steeds_het_document`)
  gebruikt de nieuwe signatuur van `snapshot_observations`. Op `fb2ec32` faalt hij daarom
  met een `TypeError`, niet op het gedrag. Het gedrag zelf is op `434735c` vastgesteld met
  `artifacts/proef_eodhd_keuze.py` (`beschikbaar` vóór het herstel, `ongeldig` erna).
- De spec-status "akkoord van Erwin staat open" blijft staan tot Erwin de acceptatie geeft.
- De Acceptatietest eigenaar draait in de integratiesuite; een aparte uitvoering met het
  commando uit de spec is niet gedaan.

## Triage spec F2.8 zoeken (Codex, 11 november 2026)

### Ontvangen review

Beoordelaar: strategisch feature architect, één onafhankelijke sessie; provider/model
niet vermeld. Bron: door Erwin geplakt rapport en het register in
`artifacts/spec-review/f2-8-zoeken/review_1/reviews.md`. De review geeft geen formeel
PASS/FAIL, maar noemt de spec nog niet bouwrijp. Letterlijke reviewtekst:

```text
De review is klaar en het rapport kan naar triage. De spec is goed opgebouwd en past bij fase 2, maar is nog niet gereed om te bouwen. Vier punten met ernst Midden staan open, geen met ernst Hoog. De spec is niet gewijzigd: de hash `7f5d5180…feaf1` is voor en na de review gelijk, en `git status` is leeg.

## Strategisch oordeel

Zoeken helpt de eigenaar feiten controleren. Een treffer levert de vindplaats voor bevestiging (F2.9) en voor de aansluiting op het jaarverslag (F2.7). Daar zit de blijvende waarde: bewijs met de juiste bronrevisie en pagina. Zoeken zelf is geen moat. Daarom weegt R-01 het zwaarst.

## Open bevindingen

| ID | Ernst | Punt | Voorstel |

|---|---|---|---|

| R-01 | Midden | Bestandsnamen zijn niet uniek. Twee revisies van één jaarverslag zien er in de resultaten gelijk uit, dus de eigenaar kan een verouderde vindplaats kiezen. | Toon per treffer de toevoegdatum. Voeg een test toe: twee documenten met dezelfde zin geven twee treffers, elk met een eigen `document_id` en `sha256`. |

| R-02 | Midden | F2.2 en F2.8 claimen allebei "de volgende migratie (nu 0016)". Bouw je ze tegelijk, dan heeft Alembic na de tweede merge twee heads. `release.sh` draait alleen `check.sh`, dus de fout verschijnt pas bij de deploy, na de push naar main. | **Productbesluit:** leg de bouwvolgorde vast in de todo of de statusregel. |

| R-03 | Midden | Lange passages geven stille misses. Tekst na de tekengrens is onvindbaar. Woordgroepen achter in een lange passage vinden niets, vooral in het Nederlandse deel. De test met 2 MB vangt de limiet niet als de inhoud eenvoudig is. "Ten hoogste 100.000" is bovendien geen vaste, toetsbare waarde. | Leg de grens exact vast. Laat de testpassage uit veel verschillende woorden bestaan. Toets dat een term vóór de grens wel en ná de grens niet vindbaar is. |

| R-04 | Midden | De spec zoekt in beide talen tegelijk. Daardoor klopt "alleen stopwoorden geeft nul treffers" niet: `the` en `de` geven wél treffers via de andere taal. "Geen 500" bij `"` of `-` noemt geen verwachte uitkomst. Een zoekterm met alleen spaties is niet bepaald. | Schrijf: een stopwoord in beide talen (zoals `is`), `"` of `-` alleen geeft nul treffers. Een term die na het weghalen van spaties leeg is, geeft `422`. |

| R-05 | Laag | Het fragment wordt waarschijnlijk met één taalinstelling gemaakt. Een treffer via de andere taal kan dan zonder markering verschijnen. Dit is onzeker. | Toets dat elk fragment minstens één gemarkeerd deel heeft. |

| R-06 | Laag | Een onbekend effect geeft vermoedelijk `404`, maar de spec zegt dat niet. | Voeg één zin toe. |

| R-07 | Laag | Bij "Geen treffers" ziet de eigenaar niet dat documenten die bezig zijn, mislukten of nog niet zijn uitgelezen niet zijn doorzocht. | **Productbesluit:** pas de tekst aan of laat hem zo. |

| R-08 | Laag | De invariant "geen route doet een webrequest" is te ruim. De bestaande URL-route doet dat wel, en de acceptatietest gebruikt haar. Meetbare acceptatie 3 dekt de eis al. | Beperk de invariant tot de zoekroute, of schrap hem. |

| R-09 | Laag | Het antwoord bevat het brontype, maar geen scherm gebruikt het. | Schrap het, of toon het per treffer. |

| R-10 | Laag | HTML-documenten krijgen het label "passage n", maar de spec noemt alleen PDF en tekst. Stap 6 van de acceptatietest noemt geen concrete zoekterm. | Vul beide aan. |

## Kwaliteitscriteria

- **Voldoet:** criterium 2 (doel en scope), 4 (toegangsgrenzen) en 7 (alleen noodzakelijke eisen, geen beschermd pad).

- **Deels:** criterium 1 (contradicties: R-04, R-08), 3 (gebruikerssituaties: R-01, R-06, R-07), 5 (meetbaarheid: R-03, R-04, R-10) en 6 (testdekking: R-01, R-03, R-05).

## Bewijs en beperkingen

- Alle verplichte koppen staan in de spec en het budget is geldig.

- Eén frisse sessie heeft de review uitgevoerd. Die sessie heeft de spec niet geschreven. Er zijn geen extra agents gebruikt.

- Correcties zijn er niet, want de modus is Rapport. De spec telt nog 103 regels en 10 meetbare acceptatiepunten.

- Het PostgreSQL-gedrag achter R-03, R-04 en R-05 komt uit de documentatie. Ik heb het niet met queries geprobeerd, want Rapport staat geen tests of mechanische validatie toe. Om dezelfde reden is `validate-spec` niet gedraaid.

Memory staat in `artifacts/spec-review/f2-8-zoeken/review_1/`:

- `reviews.md` (register en criteria)

- `insights.md`

- `todos.md`
```

### Triage

**Review:** spec-hash `7f5d5180946d3c45926ca78ea303074b402b9350d87e8fd66b3a8f77ce4feaf1`,
reviewcontext op `cc41050`; actuele HEAD bij aanvang
`ced8763ba329477ca67195e03eaf054cab171755`, branch `main`, merge-base gelijk aan HEAD.
Geen branchcommits. De nieuwere commit raakt alleen de UI-spec; de gereviewde
zoekspec heeft nog exact dezelfde hash. Geen formeel PASS/FAIL overgenomen of bedacht.

**Punten:** 10 | **Afgewezen:** 0 | **Geldig:** 8 (kritiek 0, hoog 0, middel 3, laag 5) |
**Informatie en besluiten:** 2 (R-02, R-07).
**Status vóór herstel:** HERSTEL NODIG; daarnaast bouwvolgorde te besluiten.

Classificatie afgerond vóór wijziging van de spec. Alleen Markdown wordt gewijzigd,
dus rechtstreeks op `main` volgens workflow → Branches en worktrees. Dit is
specvoorbereiding buiten een bouwlus; er wordt geen feature gebouwd of afgevinkt.

#### Geldig

| ID | Bestand vóór herstel | Soort / Ernst / Moeite | Toets en herstel |
|---|---|---|---|
| R-01 | [spec:27](../.ai/features/.archive/f2-8-zoeken/spec.md:27), Resultaat 3 | defect / middel / S | Migratie 0006 maakt inhoud per effect uniek, niet bestandsnamen. `Document` heeft al `added_at` en `sha256`; de techstack eist herkenbare revisies. Voeg `added_at` toe aan het antwoord en toon toevoegmoment plus korte hash, zodat dezelfde dag ook onderscheidbaar blijft. Eis twee inhoudelijk verschillende documenten met dezelfde naam en zoekzin, eigen ID en hash. |
| R-03 | [spec:20](../.ai/features/.archive/f2-8-zoeken/spec.md:20), MA 2 | defect / middel / S | De grens is niet vastgelegd en de 2 MB-fixture begrenst haar woordvariatie niet. PostgreSQL beperkt vectoromvang en posities; concatenatie verschuift de tweede vector. Leg exact 100.000 tekens vast, met een grensproef in een gevarieerde passage en documentatie van de beperking voor woordgroepen. Dit maakt de beperking expliciet; het verwijdert haar niet. |
| R-04 | [spec:30](../.ai/features/.archive/f2-8-zoeken/spec.md:30), MA 2 | defect / middel / S | Stopwoorden hangen van de configuratie af. De officiële Engelse en Nederlandse stoplijsten bevatten beide `is`. Eis lege zoekquery in beide configuraties → nul treffers; trimlege invoer → `422`; `"` en `-` afzonderlijk → nul treffers. |
| R-05 | [spec:51](../.ai/features/.archive/f2-8-zoeken/spec.md:51), MA 2 | ontbrekend bewijs / laag / S | Er is nog geen zoekimplementatie: een defect in fragmentgeneratie is niet bewezen. Wel ontbreekt een concrete acceptatie-eis voor de Engelse en Nederlandse voorbeeldtreffers. Eis minstens één gemarkeerd deel per voorbeeldtreffer; een query met uitsluitend uitsluitingen hoeft geen positief woord te markeren. |
| R-06 | [spec:23](../.ai/features/.archive/f2-8-zoeken/spec.md:23), MA 3 | defect / laag / S | De codestandaard en `application/http.py:list_documents` hanteren `404` voor een onbekend effect. Neem dit op in routecontract en acceptatie. |
| R-08 | [spec:75](../.ai/features/.archive/f2-8-zoeken/spec.md:75) | defect / laag / S | Het URL-importpad is expliciet toegestaan in de codestandaard en wordt in de eigenaaracceptatie gebruikt. Beperk de invariant tot zoekroute en zoekscherm. |
| R-09 | [spec:28](../.ai/features/.archive/f2-8-zoeken/spec.md:28) | defect / laag / S | Er is geen gebruik van het brontype in de gespecificeerde zoekweergave; het mediatype bepaalt het positielabel. Schrap brontype uit het zoekantwoord. Documentmetadata en bronfilters wijzigen niet. |
| R-10 | [spec:33](../.ai/features/.archive/f2-8-zoeken/spec.md:33), acceptatiestap 6 | defect / laag / S | `DocumentMediaType` kent HTML en het bestaande positielabel gebruikt `passage` voor niet-PDF. Neem tekst én HTML op; leg de te lange invoer vast als 201 keer `a`. |

#### Informatie en bekende open punten

- **R-02 (review: middel):** beide specs noemen 0016, en `release.sh:check_and_push`
  draait alleen laag 1 vóór de push. Het migratierisico is reëel, maar twee heads zijn
  niet onvermijdelijk: hetzelfde revisienummer kan ook een dubbele revisie opleveren;
  twee unieke opvolgers van 0015 kunnen twee heads geven. De integratiefixture voert
  `upgrade head` uit, maar laag 1 sluit integratietests uit. De todo bepaalt nog geen
  volgorde. **Volgende eigenaar: Erwin**, keuze bouwvolgorde; advies eerst F2.8, daarna
  F2.2 vanaf de bijgewerkte `main`. Tot het besluit start F2.8 niet. Daarna bij beide
  specs het migratienummer aan de actuele voorganger aanpassen. Geen release- of
  migratiecode wijzigen voor deze specopdracht.
- **R-07 (review: laag):** redactionele keuze binnen het bestaande bereik, geen
  uitbreiding van welke documenten worden doorzocht. Neem de voorgestelde tekst
  "Geen treffers in uitgelezen documenten" over en pas ook acceptatiestap 5 aan.
  Geen extra scherm, statusmechanisme of telling toevoegen. Eigenaar uitvoering: Codex.

#### Volgorde van herstel

1. R-01, R-03 en R-04: revisies, grens en invoercontract.
2. R-05, R-06, R-08, R-09 en R-10: acceptatie en consistentie.
3. R-07: tekst en bijbehorende eigenaaracceptatie gelijkzetten.
4. R-02: open besluit zichtbaar maken in spec en todo; na Erwins keuze de volgorde vastleggen.

#### Technische bronnen en beperking

De officiële PostgreSQL 18-documentatie is gelezen met `web-fetch` (HTTP 200,
exit 0): [limieten](https://www.postgresql.org/docs/18/textsearch-limitations.html),
[vectorconcatenatie](https://www.postgresql.org/docs/18/textsearch-features.html#TEXTSEARCH-MANIPULATE-TSVECTOR)
en [query's en fragmenten](https://www.postgresql.org/docs/18/textsearch-controls.html).
Ook de officiële [Nederlandse](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/snowball/stopwords/dutch.stop)
en [Engelse stoplijst](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/snowball/stopwords/english.stop)
zijn gelezen. Geen proefqueries uitgevoerd. Het effect op deze toekomstige implementatie
blijft te toetsen tijdens de bouw; R-05 is geen bewezen runtimefout.

#### Herstel en zelfcontrole

Alle acht geldige punten zijn verwerkt in de spec; R-07 is redactioneel overgenomen.
Er zijn acceptatie-eisen toegevoegd, geen tests geïmplementeerd of uitgevoerd.
De documentstatus en de todo houden R-02 open tot Erwin de volgorde kiest; geen
bestaande taak is afgevinkt en de spec is nog niet vrijgegeven om te bouwen.

Zelfcontrole: 2 verfijningen (Correct: de twee documenten moeten verschillende inhoud
hebben wegens bestaande SHA-256-ontdubbeling; Meetbaarheid: `grensvoor` eindigt exact
op teken 100.000, `grensna` begint op 100.002). De lege-tekstmelding staat gelijk in
Resultaat en eigenaaracceptatie. Fragmentmarkering geldt voor de positieve
voorbeeldqueries, zonder een onmogelijke markering bij uitsluitend uitsluitingen te eisen.
De oude te ruime invariant en de onbepaalde stopwoorduitkomst zijn uit de actuele
spec verwijderd. Geen nieuwe abstracties, productcode of migraties toegevoegd.

Documentcontrole: `git diff --check` eindigde met exit 0. De controle van lokale
links en ankers met `python3` eindigde met exit 0: 18 verwijzingen, nul fouten, in
de spec en de toegevoegde tekst van verslag/todo. Log:
`artifacts/triage-f2-8-zoeken-20261111-checks.log`. Geen `check.sh`, verify-script,
PostgreSQL-proef, browseracceptatie of `validate-spec` gedraaid: uitsluitend documentatie.
De implementatie en al haar uitvoeringsbewijs blijven werk voor de latere bouwlus.

### Besluit bouwvolgorde F2.8 en F2.2 (Erwin, 11 november 2026)

Erwin koos na de triage: "Eerst F2.8". R-02 is daarmee afgehandeld als
planningsbesluit: eerst F2.8 zoeken bouwen en mergen; daarna F2.2 starten vanaf de
bijgewerkte `main`. Beide statusregels en de todo leggen dit vast. F2.2 reserveert
geen migratie 0016 meer, maar gebruikt bij start het volgende nummer met de actuele
Alembic-head als voorganger. De eerdere open status van R-02 hierboven beschrijft
de toestand vóór dit besluit.

Alleen de bouwvolgorde is vastgesteld; de bestaande beoordeling van de specs en
de uitvoering van de features blijven open. Geen bouwtaak afgevinkt.
Zelfcontrole: statusregels, migratiebeschrijving en beide todo-items zijn consistent.
Documentcontrole: `git diff --check` en controle van lokale verwijzingen eindigden
beide met exit 0; vier verwijzingen, nul fouten. Log:
`artifacts/f2-8-bouwvolgorde-20261111-checks.log`. Geen testruns voor
deze wijziging aan uitsluitend Markdown.

## Releasebeveiliging (Claude, 11 november 2026)

Branch `feature/release-beveiliging`, worktree via de PromptManager-tool; opdracht
[.ai/features/.archive/release-beveiliging/spec.md](../.ai/features/.archive/release-beveiliging/spec.md).
Niet gemerged; aimm-dev is niet gebruikt of gewijzigd.

`deploy.sh` staat ongecommitte Markdown buiten de buildcontext toe; de context volgt uit de
`!`-regels van `.dockerignore`. `deploy.sh --check` controleert dezelfde voorwaarden zonder
build, start, migratie, back-up of log, en zonder de eis `main` = `origin/main`; `release.sh`
draait die voorcontrole in stap 1, vóór de merge. `backend/tests/test_migrations.py` eist
één Alembic-head en unieke revisie-ID's. De lusregel voor migratienummers staat in
`.claude/rules/workflow.md`, de hoofdmapregel bij de release in de README.

### Bouw

| Controle | Commando | Exit | Bron | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | werkboom vóór `d94029d` | `check-20261111T190833Z.log` |
| Integratie | `docker compose run --build --rm test` | 0, 125 geslaagd | `d94029d` | `run-integration.out` |
| Deploy | `sh scripts/verify-deploy.sh` | 0 | `d94029d` | `verify-deploy-20261111T190927Z.log` |
| Release | `sh scripts/verify-release.sh` | 0 | `2ffb405` | `verify-release-20261111T191317Z.log` |

De eerste `verify-release` op `d94029d` faalde in de proef zelf: een `must` overschreef de
uitvoer van de release vóór de `expect`-regels. Hersteld in `2ffb405` (amend); de release
zelf slaagde ook in die run. Zelfcontrole: 1 punt hersteld (Correct).

### Ontvangen review

Beoordelaar: OpenAI/Codex, `/review-changes` in een andere sessie, door Erwin geplakt.
Letterlijke bevindingen:

```text
### Review feature/release-beveiliging (OpenAI/Codex)

**FAIL** (t/m `2ffb405`; scope `65617651e155e9e806d9f9c7ef1a59a69043a341..2ffb405186baedd728f5c848cd2e90f4900bef9a`).

**Bevindingen**

- [scripts/deploy.sh:92](/projects/aim/aimm-feature-release-beveiliging/scripts/deploy.sh:92) — **hoog** — Toegestane Markdown met spaties in de bestandsnaam blokkeert de deploy en `--check`. Git geeft bijvoorbeeld `project/losse notities.md` weer als `"project/losse notities.md"`. Na `sed` blijven de aanhalingstekens staan, waardoor `*.md` niet matcht en exit 2 volgt. Dit schendt Resultaat 1 van de opdracht. Het quoteergedrag staat in de [Git-documentatie](https://git-scm.com/docs/git-status#_short_format). Herstel: verwerk NUL-gescheiden status met een geschikte parser; controleer ook de overeenkomstige parser in `release.sh`. `[ZEKER]` **Open vóór merge**
- Het implementatieverslag bevat geen uitvoeringsbewijs voor deze wijziging. Er zijn wel logs: `verify-release-20261111T191317Z.log` toont succes op de eindcommit; `verify-deploy-20261111T190927Z.log` toont succes op `d94029d`, met dezelfde deploycode. Het losse `check-20261111T190833Z.log` eindigt met `LAAG 1 GESLAAGD`, maar noemt geen bron-SHA. Leg commando, exitstatus, versie en logpad vast. **Gecontroleerd** Alle zeven gewijzigde bestanden volledig gelezen, plus opdracht en aanroepers; normale en falende releasepaden, hervatting, rollback, buildcontext, back-upvoorwaarden en migratieketen beoordeeld. Hergebruik gecontroleerd tegenover `release.sh`, `verify-lib.sh` en Alembic. De werkboom is schoon; geen bestanden gewijzigd en geen controles uitgevoerd.
```

### Triage

**Review:** OpenAI/Codex, FAIL t/m `2ffb405`; actuele HEAD bij aanvang `2ffb405`.
**Punten:** 2 | **Afgewezen:** 0 | **Geldig:** 1 (hoog 1) | **Informatie:** 1
**Status:** HERSTEL VÓÓR MERGE

1. **Geldig, hoog, S — Markdown met een spatie blokkeert deploy en release.** Bevestigd in
   een wegwerprepository: `git status --porcelain` geeft `?? "project/losse notities.md"`,
   ook met `core.quotePath=false`. In `release.sh` faalde hetzelfde eerder: de eigen filter
   telde zo'n pad als blokkerend. Het faalde dicht; er kwam nooit iets extra in een image.
2. **Informatie — bewijs in het verslag.** Het verslag volgt in de triage en bij
   `/finalize-changes`; dit hoofdstuk legt het vast, nu met de bron-SHA per log.

### Herstel

`50916be`: `deploy.sh` en `release.sh` lezen `git status --porcelain -z --no-renames`,
met `tr '\n\0' '\001\n'`; `release.sh` leest de mergepaden met `git diff --name-only -z`.
Zo is elk pad letterlijk één regel; een regelovergang in een naam wordt `\001` en houdt
begin en extensie van het pad. Beide verify-proeven met Markdown buiten de buildcontext
hebben er `.ai/features/proef/losse notities.md` bij. Een proef in een wegwerprepository
liet README, `docs/losse notities.md`, `é.md` en een naam met een regelovergang door, en
blokkeerde `backend/notes x.md` en `x y.py`.

`sh scripts/verify-select.sh 2ffb405` selecteerde `check.sh`, `verify-deploy` en
`verify-release`.

| Controle | Commando | Exit | Bron | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | `50916be` | `check-20261111T192755Z.log` |
| Deploy | `sh scripts/verify-deploy.sh` | 0, `ALLE CONTROLES GESLAAGD` | `50916be` | `verify-deploy-20261111T192757Z.log` |
| Release | `sh scripts/verify-release.sh` | 0, `ALLE CONTROLES GESLAAGD` | `50916be` | `verify-release-20261111T192758Z.log` |

Zelfcontrole op de herstel-diff: geen punten. Andere parsers van `git status` in `scripts/`
die Markdown filteren zijn er niet.

### Afronding

`/finalize-changes` volgens `.claude/skills/finalize-changes.md`, op de branch na `67d757f`.

- **Opdracht:** Resultaat 1–6 en Meetbare acceptatie 1–4 zijn gehaald; het bewijs staat in
  de tabellen hierboven. Beoordeelbare acceptatie: de toegestane paden volgen uit
  `.dockerignore`, `--check` loopt door dezelfde voorwaarden als de deploy, de lusregel
  staat alleen in `.claude/rules/workflow.md`. Invariant: `.ai/loop.json` is ongewijzigd
  (`git diff --name-only main...HEAD -- .ai/loop.json` leeg).
- **Acceptatietest eigenaar:** `grep -n "nieuwe migratie" .claude/rules/workflow.md` geeft
  één regel onder Lus van PromptManager; `grep -n -i "markdown" README.md` toont bij de
  release de uitleg over ongecommitte Markdown buiten `backend/` en `frontend/`.
- **Bewijs op de eindcommit:** sinds `50916be` wijzigt alleen Markdown
  (`git diff --name-only 50916be..HEAD`), dus de logs van `50916be` gelden; geen nieuwe runs.
- **Triage:** het geldige punt is hersteld; geen todo-punt nodig.
- **Open:** het oudere verslag "Deploy van aimm-dev" noemt nog vijf weigeringen; dat is
  geschiedenis en blijft staan.

## Merge, CI en deploy releasebeveiliging (Claude, 11 november 2026)

`/merge-deploy` van `feature/release-beveiliging` (t/m `51efa08`), vanuit de hoofdmap.

| Stap | Resultaat | Bewijs |
|---|---|---|
| Merge | `c94054aa732557230e01296c9001b54a1d1175b4` | `git merge --no-ff`; `main` had sinds de merge-base niets gewijzigd |
| Laag 1 | `sh scripts/check.sh`, exit 0, `LAAG 1 GESLAAGD` | `artifacts/check-merge-c94054a.log` |
| Push | `main` = `origin/main` = `c94054a` | `git fetch origin main` |
| CI | workflow `Controle`, run `43090089334`: `success` | <https://github.com/efhsg/aimm/actions/runs/43090089334> |
| Deploy | `sh scripts/deploy.sh`, exit 0; readiness `200`; `DEPLOY GESLAAGD: aimm-dev op c94054a` | `artifacts/deploy-20261111T194600Z.log` |
| Back-up | `/srv/aimm-backups/aimm-20261111T194607Z-manual.dump` | deploylog |
| Schema | `0016`, gelijk aan de nieuwste revisie; de merge bevat geen migratie | `SELECT version_num FROM public.alembic_version` |

Het spec-archief volgt niet uit deze route; op verzoek van Erwin daarna gearchiveerd naar
`.ai/features/.archive/release-beveiliging/`.


## Lichtere verify (Claude, 12 november 2026)

Branch `feature/lichtere-verify`, worktree via de PromptManager-tool; opdracht
[.ai/features/.archive/lichtere-verify/spec.md](../.ai/features/.archive/lichtere-verify/spec.md).
Niet gemerged; aimm-dev en echte leveranciers zijn niet gebruikt.

`scripts/verify-browser.sh` draait de bestaande smoketest en de API-faal-/herstelproef met
`scripts/browser-state.mjs` in een eigen wegwerpproject. `verify-select.sh` koppelt
`application/http.py`, `api-client.ts` en `frontend/tests/*` aan die proef, en
`verify-f2.6` aan vijf Evidence-paden. Zijn `verify-1b` en `verify-browser` beide
geselecteerd, dan vervalt `verify-browser`, behalve bij een wijziging aan dat script of
`verify-lib.sh`. De EODHD-herstelcontrole zit nu in de herstelstap van `verify-backup`,
met dezelfde back-up en hetzelfde herstel via het beheermenu. `verify-f2.6` bouwt en start
de back-updienst niet meer. De herstelregel staat in `.claude/rules/testing.md`.

### Bouw

Eén doorloop per script op broncommit `3b00b3d`, tegelijk gestart.
`sh scripts/verify-select.sh` selecteerde `check.sh`, `verify-backup`, `verify-f2.6` en
`verify-browser`.

| Controle | Commando | Exit | Begin–einde (UTC, incl. opruimen) | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | 23:09 | `check-3b00b3d-20261111T2309Z.log` |
| Selectie (MA 2) | `sh artifacts/lichtere-verify-select/select-proef.sh` | 0, 26 gevallen, 0 fouten | — | `lichtere-verify-select/select-proef.log` |
| Browser | `sh scripts/verify-browser.sh` | 0, `BROWSER VERIFICATIE GESLAAGD` | 23:09:12–23:11:21 (129 s) | `verify-browser-20261111T230912Z.log` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | 23:09:15–23:12:17 (182 s) | `verify-f2.6-20261111T230915Z.log` |
| Back-up | `sh scripts/verify-backup.sh` | 0, `ALLE CONTROLES GESLAAGD` | 23:09:18–23:12:47 (209 s) | `verify-backup-20261111T230918Z.log` |

Beslissende uitvoer, omdat de logs met de worktree verdwijnen:

- Selectie: alle rijen van de tabel in Meetbare acceptatie 2, in exact die volgorde, op een
  tijdelijke kloon met één commit per geval en `verify-select.sh base`.
- Browser: `HERNOEMD: AIMM Demo-aandeel (hernoemd in de browser)`, `1 passed (26.1s)`;
  met gestopte API `GEVONDEN: De API is niet bereikbaar`, de melding "Aandelen laden
  mislukt: De API is niet bereikbaar." met "Opnieuw proberen" en zonder `HTTP 500`; na de
  herstart `GEVONDEN: AIMM Demo-aandeel (hernoemd in de browser)`. Opgeruimd.
- F2.6: het log noemt back-up alleen in de migratienaam `0002 -> 0003`; build
  `db api web e2e`, start `api web`, geen back-upstap of wachten op back-upjobs.
- Back-up, stap 11 (herstel via het beheermenu): `DATASET eod current prijzen 3` vóór de
  back-up; `Import eod VRZN.AS: gepubliceerd, 4 feiten`; `DATASET eod current prijzen 4`;
  `restore|succeeded|aimm-20261111T231102Z-manual.dump|Hersteld; …`; naam
  `Stand van de back-up`; `Leveranciersrequests: 2` vóór en na het lezen;
  `DATASET eod current prijzen 3`; `EODHD-herstel: dezelfde data en geen extra
  leveranciersrequests`. Stap 20: `Geen EODHD-sleutel in back-uplogs`.

### Twee hefbomen

- **Doorlopen per ronde.** Elk geselecteerd script draaide één keer, na de laatste commit
  van de bouwronde. Een route- of clientwijziging selecteert voortaan `verify-browser` in
  plaats van `verify-1b`; een wijziging aan een overig Evidence-bestand selecteert geen
  `verify-f2.6` meer.
- **Duur per proef.** `verify-browser` duurde 129 s. De referentie
  `verify-1b-20261101T213955Z.log` (main) duurde 254 s, 21:39:55–21:44:09. Verschillen: de
  bronversie (1 november tegenover `3b00b3d`), de inhoud (`verify-1b` bouwt ook de
  tooling-images en doet rollen, rotatie, persistentie en readiness), en de omgeving: hier
  draaiden vier controles tegelijk, beide runs met buildcache. Het historische verschil
  bewijst geen totale tijdwinst per bouwlus. Voor `verify-f2.6` is geen volledig
  vergelijkbaar oud log op main; de logs van 11 november in de worktree van run 120 (249 en
  290 s) komen van een andere branch en bronversie. Die besparing blijft onbekend.

### Codelezing

- Herstelregel: slaagt A en faalt B, en raakt het herstel alleen B, dan selecteert
  `verify-select.sh <startcommit>` alleen B; A blijft geldig. Raakt het herstel
  `verify-lib.sh`, dan selecteert die regel alle niet-live scripts (gevalideerd in de
  selectieproef).
- `verify-backup`: de EODHD-controle gebruikt `$chosen` en dezelfde `menu herstel restore`;
  het aantal back-up- en herstelaanvragen is gelijk gebleven (`count_own` blijft 30).
- Faalpaden van `verify-browser`: een falende smoketest (`must`), browsercontrole
  (`browser_state`, rc ≠ 0) of `expect`/`expect_not` roept `fail` uit `verify-lib.sh` aan.
  Dat eindigt met exit 1; de EXIT-trap ruimt het wegwerpproject op.
- Beschermde paden: `git diff --name-only main...HEAD` noemt `check.sh`, `release.sh`,
  `deploy.sh`, `.ai/loop.json` en `verify-1b.sh` niet.

Zelfcontrole: 2 punten hersteld (KISS: één regel voor de browseruitzondering in
`verify-select.sh` in plaats van een aparte tak; Correct: een ongebruikte toewijzing van
`reference` in `verify-f2.6` verwijderd).

### Inkorting `verify-f2.6` (Resultaat 5)

Op 12 november op verzoek van Erwin in dezelfde branch toegevoegd. `verify-f2.6` doet nu
alleen wat de integratiesuite niet dekt. Weg zijn de herhaalde import, de ongeldige
levering, de geblokkeerde import met herhaald lezen en de weigering zonder sleutel; de
dekkende tests staan in Resultaat 5 van de spec. Behouden: de vier imports via de CLI,
nu in één `api`-container, met de controles op endpoint, parameters, ruwe payload, feiten
en herkomst; één leesactie via API en dossier met geblokkeerde leverancier; de slotcontrole
op de sleutel. De dubbele databasecontrole op de sleutel in de importstap is vervallen.

Start van de ronde `a1c599c`; `sh scripts/verify-select.sh a1c599c` selecteerde
`check.sh` en `verify-f2.6`.

| Controle | Commando | Exit | Begin–einde (UTC, incl. opruimen) | Log (in `artifacts/` van de worktree) |
|---|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0, `LAAG 1 GESLAAGD` | — | `check-2d3af6f.log` |
| F2.6 | `sh scripts/verify-f2.6.sh` | 0, `F2.6 VERIFICATIE GESLAAGD` | 23:19:05–23:20:32 (87 s) | `verify-f2.6-20261111T231905Z.log` |

Beslissende uitvoer: één `dc run … api sh -c 'for dataset in …'` met vier regels
`Import <dataset> VRZN.AS: gepubliceerd`; `Leveranciersrequests: 4` na de import en
vóór en na het lezen met geblokkeerde leverancier; `DATASET eod current prijzen 3 …`
en `DATASET div current prijzen 0 handelingen 2 … eerste-bedrag 0.58`. Bronversie `2d3af6f`.

Duur: 87 s tegenover 182 s in de bouwronde, op dezelfde machine en met buildcache. De
bouwronde liep met vier controles tegelijk, deze run alleen. De opbouw is vrijwel gelijk
(53 s tegenover 58 s); het verschil zit in de stappen erna (±30 s tegenover ±120 s).

De mechanische spec-validator van PromptManager (`validate-spec`) toetst het PRD-sjabloon
met andere koppen dan de lusspecs van AIMM; zijn uitkomst zegt niets over deze spec.

Zelfcontrole op de herstel-diff: 1 punt hersteld (DRY: dubbele sleutelcontrole op de
database).

Open: review (`/review-changes` in een andere sessie), daarna `/finalize-changes`.

### Afronding (`/finalize-changes`, 12 november 2026)

Eindcommit `9659c55`; sinds de controles is alleen Markdown gewijzigd. `sh scripts/verify-select.sh` selecteert `check.sh`, `verify-backup`, `verify-f2.6` en `verify-browser`. Bewijs, alle exit 0 met schone werkboom: `check-2d3af6f.log` (laag 1, `2d3af6f`) en `verify-f2.6-20261111T231905Z.log` (`2d3af6f`); daarna wijzigde alleen Markdown. `verify-browser-20261111T233420Z.log` en `verify-backup-20261111T233422Z.log` zijn opnieuw gedraaid op `9659c55`, omdat na hun eerdere run op `3b00b3d` ook `verify-f2.6.sh` wijzigde. Open: review en merge.


### Review feature/lichtere-verify (OpenAI/Codex)

**PASS** t/m `57c8b48`. Geen bevindingen.

Scope: `36761004e7e42e7a2397a7e5a6827bd89da9b63f..57c8b48e577415acb91cb4173ebd25cef13ca71d`.

**Gecontroleerd**

Alle elf gewijzigde bestanden en aanroepers beoordeeld: selectie en browseronderdrukking, faalpaden, projectisolatie, opruimen, EODHD-herstel en geheimen. De verwijderde importcontroles zijn vergeleken met de bestaande pytest-dekking. Hergebruik gecontroleerd tegen `verify-1b.sh`, `verify-f2.1.sh`, `verify-lib.sh` en de bestaande browserhelpers.

**Bewijs**

Het [verslag](/projects/aim/aimm-feature-lichtere-verify/project/aimm_implementation_report.md:1887) registreert exit 0 voor `check.sh`, `verify-f2.6.sh`, `verify-browser.sh` en `verify-backup.sh`. De bijbehorende logs bevestigen geslaagde controles en opruiming. De selectieproef toont 26 gevallen zonder fouten. Sinds de bewezen versies wijzigden alleen verslag en todo; het bewijs blijft geldig voor deze eindcommit.

De worktree is schoon. Geen bestanden gewijzigd en zelf geen tests of verify-scripts uitgevoerd.

### Afronding na review (Codex, 12 november 2026)

`/finalize-changes` op `57c8b48`, branch `feature/lichtere-verify`. De onafhankelijke
review hierboven gaf PASS zonder bevindingen; herstel of triage van bevindingen is niet nodig.
Resultaat 1–5 en Meetbare acceptatie 1–5 van de spec zijn gerealiseerd: de bestaande
browserproef met API-faal-/herstelpad, de gerichte selectie (26 gevallen zonder fouten),
EODHD-herstel binnen dezelfde back-up- en herstelactie, de herstelregel en de ingekorte
CLI-proef. De beperkingen van de tijdvergelijking blijven beschreven onder Twee hefbomen.
De beschermde scripts en `.ai/loop.json` zijn ongewijzigd.

`sh scripts/verify-select.sh` eindigde met exit 0 en selecteerde onderstaande vier
controles. Bestaand bewijs hergebruikt; sinds de genoemde broncommits wijzigden alleen
verslag en todo. Geen nieuwe testruns.

| Commando | Broncommit | Exit | Log in `artifacts/` |
|---|---|---|---|
| `sh scripts/check.sh` | `2d3af6f` | 0 | [check-2d3af6f.log](../artifacts/check-2d3af6f.log) |
| `sh scripts/verify-backup.sh` | `9659c55` | 0 | [verify-backup-20261111T233422Z.log](../artifacts/verify-backup-20261111T233422Z.log) |
| `sh scripts/verify-f2.6.sh` | `2d3af6f` | 0 | [verify-f2.6-20261111T231905Z.log](../artifacts/verify-f2.6-20261111T231905Z.log) |
| `sh scripts/verify-browser.sh` | `9659c55` | 0 | [verify-browser-20261111T233420Z.log](../artifacts/verify-browser-20261111T233420Z.log) |

Documentcontrole: `git diff --check` en controle van de zeven toegevoegde/veranderde
Markdown-links eindigden met exit 0, zonder fouten. Log:
`artifacts/finalize-lichtere-verify-57c8b48.log`.

Verslag en todo bijgewerkt voor staging; commitbericht in `artifacts/commit-message.txt`.
Open: de documentatiecommit en daarna merge via `/merge-deploy`; eigenaaracceptatie
volgens de spec blijft aan Erwin. Er is niet gemerged of gedeployd.

## Merge, CI en deploy lichtere verify (Claude, 12 november 2026)

`/merge-deploy` voor worktree 167 (`feature/lichtere-verify`), vanuit de hoofdmap op `main`.

| Stap | Resultaat | Bewijs |
|---|---|---|
| Hoofdmap | Een ongecommitte kopie van de spec, gelijk aan `3d2932e`, omkeerbaar verplaatst | `artifacts/hoofdmap-opruim-20261112/` (`spec.md`, `spec.diff`); herstel: `git apply artifacts/hoofdmap-opruim-20261112/spec.diff` |
| Merge | `4d8ec1d`, zonder conflict; `main` had sinds de merge-base niets gewijzigd | `git log -1` |
| Laag 1 | exit 0, `LAAG 1 GESLAAGD` | `artifacts/check-merge-4d8ec1d.log` |
| Push | `main` = `origin/main` = `4d8ec1d` | `git rev-parse main origin/main` |
| CI | `Controle`, run `43123865905`: `success` | `gh run view 43123865905` |
| Deploy | exit 0, `DEPLOY GESLAAGD: aimm-dev op 4d8ec1d`, readiness `200 {"status":"ready"}` | `artifacts/deploy-20261112T000000Z.log`; back-up `/srv/aimm-backups/aimm-20261112T000008Z-manual.dump` |
| Schema | De merge bevat geen migratie | `git diff --name-only 3676100 4d8ec1d -- backend/migrations` leeg |

De spec staat nu in `.ai/features/.archive/lichtere-verify/`. Open: eigenaaracceptatie
volgens de spec.

## Afsluiting fase 2

13 november 2026, Claude Code (Anthropic, Claude Opus 5.5), volgens de
[opdracht](opdrachten/fase-2-afsluiting.md). Twee doorlopen: de eerste op `733acf1`
(hieronder), de tweede na de importknop op `5aa74a0` ([tweede doorloop](#tweede-doorloop-na-de-importknop)).
Documentcontrole: in de eerste doorloop zijn geen
tests, verify-scripts, live-proeven of controles tegen `aimm-dev` gedraaid, en er waren geen
betaalde aanroepen. Alleen `sh scripts/verify-select.sh <commit>` is gedraaid om hergebruik te
toetsen; dat voert geen controle uit.

**Getoetste versie:** `main` op `733acf18670e621d08a2d5723c12c268968b78b0`, gelijk aan
`origin/main`. Bij de start toonde `git status --short` alleen de vier ongecommitte
moduleverslagen uit stap 2. `733acf1` is de releasecommit van looprun 131 (`85ab0d1`,
boom `31508a07`) plus drie commits met alleen `*.md` (`git diff --name-only 85ab0d1 733acf1`).
Bewijs op `85ab0d1`, of op een voorouder waarvoor `verify-select.sh` het script niet meer
selecteert, geldt daarom voor de getoetste versie.

Gemeenschappelijk bewijs op die boom: `sh scripts/check.sh` en de integratiesuite
`docker compose run --build --rm test`, beide exit 0 op inhoud `31508a073b7a`
(runspoor looprun 131, [f2-1-twee-aandelen](../.ai/features/.archive/f2-1-twee-aandelen/implementation/report.md),
Controles; `check.sh` ook in `artifacts/release-20261112T225009Z.log` r20-99, `LAAG 1 GESLAAGD`).

| ID | Verificatie | Bewijs (link en versie) | Oordeel |
|---|---|---|---|
| F2.1 | Acceptatietest eigenaar van run 131: Ahold Delhaize en Micron aangemaakt (EODHD-zoeken live), per aandeel een notitie en een document; ieder dossier toont alleen de eigen koppelingen, ook na het herstarten van `api` en `web` (stap 1–8) | Acceptatie AKKOORD 11/11 op `85ab0d1` ([runspoor run 131](../.ai/features/.archive/f2-1-twee-aandelen/implementation/report.md), Acceptatieproeven; [spec](../.ai/features/.archive/f2-1-twee-aandelen/spec.md#acceptatietest-eigenaar)); `sh scripts/verify-f2.1.sh` exit 0 op `64613c5` (zelfde verslag, Bewijs; `verify-select.sh 64613c5` selecteert alleen `check.sh`); `test_each_dossier_shows_and_returns_only_its_own_unchanged_document` in de integratiesuite op `85ab0d1` | **Voldaan** |
| F2.2 | Notitie met kop, vet, opsomming en bronverwijzing opslaan, herladen, wijzigen; conflict tussen twee tabbladen | Acceptatie AKKOORD op `33bfa42` ([runspoor run 124](../.ai/features/.archive/f2-2-notities/implementation/report.md)); latere wijzigingen aan de editor ook in de browser geaccepteerd: ontwerp op `71e1f99` ([run 125](../.ai/features/.archive/f2-2-notities-ontwerp/implementation/report.md)) en F2.3 op `7613214` ([run 129](../.ai/features/.archive/f2-3-zoeken-notities/implementation/report.md)), met vet, opslaan en wijzigen; `note-editor.tsx` en `security-notes.tsx` zijn sinds `7613214` ongewijzigd. Run 131 stap 6 en 8 slaan notities met bron op en heropenen ze op `85ab0d1`. Revisies, verwijzingen en het editorschema: `test_notes_integration.py` en `test_note_content.py` op `85ab0d1` | **Voldaan** |
| F2.3 | Unieke term zoeken, vervangen, opnieuw zoeken, herbouwen; isolatie per aandeel | Acceptatie AKKOORD 6/6 op `7613214` ([runspoor run 129](../.ai/features/.archive/f2-3-zoeken-notities/implementation/report.md)); daarna wijzigde run 131 alleen lezer en scrollen. `test_note_search_integration.py` (zoeken, verwijderde tekst weg, herbouw `0 gewijzigd`) op `85ab0d1`. Run 131 stap 7: zoeken op de term van het andere aandeel geeft geen treffers | **Voldaan** |
| F2.4 | Ontbrekend bestand, referentie buiten de documentmap (`../`, absoluut pad, symlink) en een document van een ander dossier opvragen | `test_missing_file_or_reference_outside_the_map_gives_an_explained_error` (verklaarde melding, geen traceback, geen inhoud van buiten de map) en `test_each_dossier_shows_and_returns_only_its_own_unchanged_document` in de integratiesuite op `85ab0d1`; `test_unknown_deleted_or_foreign_document_gives_404_and_changes_nothing` idem; `test_reference_outside_the_document_directory_gives_an_error_even_if_it_exists` via `check.sh` op `85ab0d1`. Oorspronkelijke acceptatie: run 96 ([F2.4](../.ai/features/.archive/f2-4/implementation/report.md)) | **Voldaan** |
| F2.5 | Back-up automatisch en via het menu, herstel via het menu in een wegwerpproject met een back-up van de huidige stand vooraf, rotatie op 30 met een vreemd bestand, weigering buiten main; bestemming van main | `sh scripts/verify-backup.sh` exit 0, `ALLE CONTROLES GESLAAGD`, op `ae5b98d` ([ui-huisstijl](../.ai/features/.archive/ui-huisstijl/implementation/report.md) r102) en op `9659c55` ([lichtere verify](#afronding-na-review-codex-12-november-2026)); `verify-select.sh` selecteert `verify-backup` voor geen van beide commits. Bestemming: [main schrijft naar `/srv/aimm-backups`](#main-schrijft-naar-srvaimm-backups-claude-1-november); de deploy van run 131 maakte `/srv/aimm-backups/aimm-20261112T225058Z-manual.dump` (`artifacts/release-20261112T225009Z.log` r120-121) | **Voldaan** |
| F2.6 | Fixture importeren, lezen met geblokkeerde leverancier, ook na herstel; beperkte echte levering | Fixture en geblokkeerd lezen met 0 requests: `sh scripts/verify-f2.6.sh` exit 0 op `a3beee9` ([run 129](../.ai/features/.archive/f2-3-zoeken-notities/implementation/report.md) r47; niet geselecteerd voor `a3beee9`). Na herstel 0 requests: `verify-backup.sh` op `ae5b98d` en `9659c55` (EODHD-stap). Lezen zonder requests op use-caseniveau: `test_reading_company_data_makes_no_provider_requests` op `85ab0d1`. Live: `verify-f2.6-live.sh` exit 0 op `636226f` (vier datasets `AD.AS`, 4 data-requests; [F2.6](#f26-eodhd-import-en-lokaal-leespad-claude-3-november-2026)); op `85ab0d1` een echte EODHD-zoekopdracht (run 131 stap 2–3) en een echte fundamentals-import via `verify-f2.9-live.sh` (stap 11) | **Voldaan** |
| F2.7 | Minimale gegevenslijst tegen een volledig en een bewust onvolledig synthetisch Ahold-snapshot | `test_volledigheid_volledig_snapshot_is_volledig_met_alleen_beschikbaar` en `test_volledigheid_onvolledig_snapshot_mist_capex_en_conflicteert_aandelenstand` (lacune capex 2022 en conflict aandelenstand, waarde `None`: geen nul), plus `test_volledigheid_r1_leveranciersnul_telt_pas_na_bevestiging`, via `check.sh` op `85ab0d1`. Catalogusversie 5 bij het snapshot: [run 115](../.ai/features/.archive/f2-9-keuze-snapshot/implementation/report.md) | **Voldaan** |
| F2.8 | Tekst-PDF, aangeleverde tekst en een PDF zonder tekst extraheren; bekende passage zoeken | Echt Ahold-jaarverslag (111 pagina's, treffer op p. 3): `verify-f2.8-live.sh` in run 131 stap 4 op `85ab0d1`; aangeleverde tekst `micron-notitie.txt` passage 1 gevonden in stap 5 en 7. Scan zonder tekst `geen_tekst`, kapotte en beveiligde PDF `mislukt`: `test_scan_broken_and_password_pdf_are_never_read_and_stay_downloadable`; pagina en passage-ID: `test_each_sentence_is_on_its_physical_page_also_after_an_empty_page`, `test_text_file_passages_are_numbered_in_order` en `test_passage_search_integration.py`, alle op `85ab0d1`. Eerdere eigenaarproef: [run 119](../.ai/features/.archive/f2-8-zoeken/implementation/report.md) | **Voldaan** |
| F2.9 | Ontbrekend gegeven toevoegen, leverancierswaarde corrigeren, kiezen, snapshot, herimport, ongeldige invoer, snapshotroutes van het dossier | `verify-f2.9-live.sh` inclusief de snapshotstap in run 131 stap 11 op `85ab0d1` (AKKOORD); daarmee is het open punt uit run 121 gesloten. `test_keuze_snapshot_integration.py`, `test_waarneming_integration.py` en `test_snapshot_http_integration.py` op `85ab0d1`. Bouw en eerdere proeven: [keuze en snapshot](../.ai/features/.archive/f2-9-keuze-snapshot/implementation/report.md), [snapshots in het dossier](../.ai/features/.archive/f2-9-dossier-snapshot/implementation/report.md) | **Voldaan** |

### Tweede doorloop: na de importknop

13 november 2026, Claude Code (Anthropic, Claude Opus 5.5), na het besluit van Erwin onder
[Volgende stap](#volgende-stap) en de release van de importknop.

**Getoetste versie:** `main` op `5aa74a02e2c9da1c774021f937e7ba55e88e49a8`, gelijk aan
`origin/main`; `git status --short` leeg bij de start. Sinds `733acf1` kwamen run 132
(importknop, merge `b6b5cc3`), run 133 (merge `ad95d48`) en run 134 (merge `bfa31ff`); daarna
alleen `*.md` (`git diff --name-only bfa31ff 5aa74a0`). `aimm-dev` draait op `bfa31ff`
(`artifacts/deploy-20261113T030538Z.log`, `DEPLOY GESLAAGD`).

Bewijs dat de eerste doorloop vervangt of aanvult:

| Controle | Versie | Uitkomst | Raakt |
|---|---|---|---|
| `sh scripts/check.sh` en `docker compose run --build --rm test` | inhoud `6049daef07fb` = boom van `bfa31ff` | Beide exit 0 ([runspoor run 134](../.ai/features/.archive/hoofdmap-alleen-conflict/implementation/report.md), Controles). Alle tests die de tabel hierboven noemt, gelden daarmee voor `5aa74a0` | F2.1–F2.9 |
| `sh scripts/verify-f2.1.sh`, `sh scripts/verify-backup.sh` | `8ee6951` (run 132) | Beide exit 0 (bouwverslag van run 132 in `git show 970831d:.ai/features/f2-6-importknop/implementation/report.md`). `verify-select.sh 8ee6951` selecteert geen van beide meer | F2.1, F2.5, F2.6 (herstel) |
| `sh scripts/verify-f2.6.sh` (gerichte controle van deze doorloop) | `5aa74a0` | Exit 0, `F2.6 VERIFICATIE GESLAAGD`: vier imports tegen de nepleverancier (teller 4), daarna lezen via API en dossier met geblokkeerde leverancier, teller blijft 4; geen sleutel in logs, webbuild, database of API-omgeving. Log `artifacts/verify-f2.6-20261113T142554Z.log`. Nodig omdat `verify-select.sh bceb5f3` het script na latere wijzigingen aan `company-data.tsx` weer selecteerde | F2.6 |
| `verify-f2.6-live.sh` (Acceptatietest eigenaar van run 132) | `d1c7d31` | Acceptatie AKKOORD ([runspoor run 132](../.ai/features/.archive/f2-6-importknop/implementation/report.md)): droog en echt, via de knop in het dossier de vier EODHD-datasets en ESEF, kalenderstap in Bevestiging, herhaling zonder EODHD-requests en herstart zonder nieuwe import. `verify-select.sh d1c7d31` selecteert geen feature-script | F2.6 live, F2.9 (kalender) |
| Doel in gebruik op `aimm-dev`: Ahold-import door Erwin via de knop | `bfa31ff` | Alleen-lezen transactie (`BEGIN READ ONLY` … `ROLLBACK`) op 13 november door Claude, na de melding van Erwin: bij Ahold Delhaize (XAMS AD) op 13 november 14:01 de imports `eod` (1280 feiten), `div` (20), `splits` (15), `fundamentals` (2218) en vijf keer `esef` (39), alle `published` met één request per import; 2413 financiële waarnemingen; migratie `0018`. Ahold heeft ook een notitie en een document | Doel van de fase |

Oordeel per criterium: ongewijzigd **voldaan** voor F2.1–F2.9. De browser- en live-proeven op
`85ab0d1` (runs 129 en 131) blijven geldig: de importknop voegde importroutes, de
kalenderstap en `company-data.tsx` toe, en liet notities, documenten, zoeken, waarneming,
keuze en snapshot ongemoeid; hun integratietests zijn groen op `6049daef`. Het doel in gebruik
is nu bereikt: Erwin heeft op `aimm-dev` een echt aandeel met notitie, document, zoeken en
lokale bedrijfsdata, en heeft die data zelf via het dossier opgehaald.

### Moduleverslagen (stap 2)

Vier scans op `733acf1`, elk in een eigen sessie; gecommit in `194bc77`. De nieuwe
bronversie van elk moduleverslag is `733acf1`. Voor de tweede doorloop zijn de modules niet
opnieuw gescand; zie [Beperkingen](#beperkingen).

| Module | Uitkomst scan 2 | Verslag |
|---|---|---|
| Securities | Geen nieuwe bevinding, geen nieuw signaal; de trigger van SEC-2026-07 ging deels af zonder gedragswijziging | [securities.md](onderhoud/securities.md) |
| Evidence | Geen nieuwe bevinding, geen nieuw signaal; de trigger van EVI-2026-04 ging af op een ongerelateerde wijziging van `ARCHITECTURE.md` | [evidence.md](onderhoud/evidence.md) |
| Backups | Geen nieuwe bevinding, geen afgegane trigger met gedragswijziging, geen signaal | [backups.md](onderhoud/backups.md) |
| Equity Intelligence | Geen nieuwe bevinding; formeel een concreet signaal: de trigger van EI-2026-02 ging af door de herbouw uit F2.3. Geen contractzin wijkt af. Het raakt geen criterium van fase 2: F2.3 vraagt dat herbouw dezelfde actuele treffers geeft, en dat normale pad is geverifieerd; het faalpad (een opgeslagen notitie die een strengere validator weigert) is nu onbereikbaar. Daarom een todo-regel, geen herstel binnen fase 2 | [equity_intelligence.md](onderhoud/equity_intelligence.md) |

Alle modules met een verslag zijn gescand.

### Beperkingen

- De acceptatielogs van run 131 stonden in de worktree van die run en zijn verdwenen. Het
  oordeel AKKOORD op `85ab0d1` staat in het runspoor; de details staan bij run 131 in
  PromptManager. Hetzelfde geldt voor de logs van `verify-backup.sh` en `verify-f2.6.sh`.
- De moduleverslagen hebben bronversie `733acf1`. De importknop wijzigde daarna Evidence en de
  applicatielaag; een nieuwe scan op `5aa74a0` is niet gedaan. De volgende scan of ronde van
  Evidence moet `b6b5cc3` meenemen.
- Opgelost in de tweede doorloop: alle vier EODHD-datasets zijn sinds run 132 weer live
  geïmporteerd op de actuele code (eerder alleen op `636226f`).
- De mergecommit `c019178` uit `release-20261112T225009Z.log` staat niet op `main`; `main`
  kreeg `85ab0d1` met dezelfde boom. Het bewijs geldt via die gelijke boom.
- Reviewbevinding run 131 (middel): de echte EODHD-zoekcontrole heeft geen eigen
  live verify-script; ze is in de acceptatie met de hand gedaan.
- Buiten de criteria blijven open: spreker per transcriptpassage, de open punten van
  [UI in de huisstijl](../.ai/features/.archive/ui-huisstijl/implementation/report.md), de
  eigenaaracceptatie van lichtere verify en de uitgestelde moduleverslagpunten in de todo.

### Volgende stap

Besluit Erwin, 13 november 2026: **niet geaccepteerd**. Alle criteria zijn voldaan, maar het doel
van fase 2 is in gebruik niet bereikt: op `aimm-dev` heeft het Ahold-dossier geen bedrijfsdata
en importeren kan alleen via de CLI. Eerst volgt een importknop
([spec](../.ai/features/.archive/f2-6-importknop/spec.md)) en de import van Ahold; daarna wordt deze
afsluiting opnieuw afgerond.

Tweede doorloop op `5aa74a0`: alle criteria voldaan en het doel in gebruik bereikt (zie
[Tweede doorloop](#tweede-doorloop-na-de-importknop)).

Besluit Erwin, 13 november 2026: **fase 2 geaccepteerd**. Daarna volgt een evaluatieronde van
fase 2, vóór fase 3 met opdracht 5. Voorgestelde todo-regel (niet toegevoegd): een volledige
ronde voor Equity Intelligence na het afgaan van de trigger van EI-2026-02.

## Alleen een conflict in de hoofdmap — bouwstap 13 november 2026

Gebouwd volgens `.ai/features/.archive/hoofdmap-alleen-conflict/spec.md`, SHA-256
`b0db9c4fffa0566e9048cb2301cfcd354d875ecbb751a45f1c45000eb6115ec6`.
De spec is ongewijzigd.

- `scripts/deploy.sh`: één definitie van deploy-invoer uit de geordende regels in
  `.dockerignore`, plus `compose.yaml` en `docker/`. Alle lokale paden daarin
  blokkeren, inclusief Markdown; andere bestanden blijven staan.
- `scripts/release.sh`: gebruikt die definitie via de bestaande deployvoorcontrole.
  Controleert daarnaast de geschreven paden van het berekende merge- of revertresultaat,
  inclusief bestand/map-botsingen. Toont maximaal twintig conflicterende paden.
  Een tijdelijke index houdt ongerelateerde staged inhoud buiten de gemaakte commits;
  de oorspronkelijke index behoudt die inhoud, ook na het terugdraaien bij een rode controle.
- `scripts/verify-release.sh` en `scripts/verify-deploy.sh`: uitgebreid met de vier
  gevraagde gevallen, Compose- en Dockerpaden, staged inhoud en botsingen bij merge en revert.
- `README.md`: hoofdmapregel en verwijzing naar de workflow bijgewerkt. Met `grep`
  ook `ARCHITECTURE.md`, `project/*.md` en `.claude/` doorzocht. Eén oude algemene
  eis in dit verslag als historische regel verduidelijkt. De bestaande workflow
  beschreef de nieuwe regel al. Geen dependencies of migraties toegevoegd; todo ongemoeid.

Uitvoering op codeversie `f3bb686b3dc3a75a86ce1196ce765b2b8b7e4543`, met schone,
constante bron tijdens beide verify-scripts. Alleen eigen wegwerpprojecten gebruikt.

| Commando / controle | Exit | Log onder `artifacts/` |
|---|---|---|
| `sh scripts/verify-release.sh` | 0 | `verify-release-20261113T022334Z.log` |
| `sh scripts/verify-deploy.sh` | 0 | `verify-deploy-20261113T022334Z.log` |
| Gerichte padclassificatie: 13 gevallen, inclusief uitgesloten caches en `.env` | 0 | `hoofdmap-conflict-gerichte-controles.log` |
| Gewijzigde documentatielinks en ankers | 0 | `hoofdmap-documentatie-links.log` |
| `sh -n` op de vier gewijzigde scripts; `git diff --check` | 0 | `hoofdmap-conflict-eindcontrole.log` |

Beslissende uitvoer van de uiteindelijke releaseproef:

```text
Ongevolgd scripts/proef.sh en staged .gitignore: branchrelease geslaagd, inhoud ongewijzigd
Ongecommitte backend-wijziging geweigerd, inhoud ongewijzigd
Ongecommitte Markdown in frontend-buildcontext geweigerd
Ongevolgd scripts/proef.sh en staged .gitignore: revert geslaagd, inhoud ongewijzigd
ALLE CONTROLES GESLAAGD
```

Ook de deployproef eindigde met `ALLE CONTROLES GESLAAGD`. Beide proeven bevestigden
na opruimen: geen containers, volumes, netwerken of images van hun wegwerpproject meer.
De eerdere deployproef op `88a35e9` eindigde met exit 1 door een fout in het nieuwe
te controleren testpad (`docker/web.Dockerfile`); dit is hersteld naar
`docker/frontend.Dockerfile`. Eerder log: `verify-deploy-20261113T021920Z.log`.

Zelfcontrole: twee punten hersteld: Git weigert standaard ongerelateerde staged
wijzigingen (opgelost met de tijdelijke index), en het verkeerde Dockerfilepad in
het nieuwe testgeval. Shellsyntax en verwijzingen gecontroleerd.

Open voor de server: de afzonderlijke `check_commands` (`sh scripts/check.sh` en
`docker compose run --build --rm test`) zijn conform de lusregel niet apart gestart.
De geselecteerde releaseproef draaide intern wel `check.sh` op haar wegwerpresultaten.
Na de proeven is uitsluitend deze documentatie aangevuld.

## Alleen een conflict in de hoofdmap — herstelstap 13 november 2026

Uitgangscommit: `64c06b3652c224ae2010d0ab0d91e20e347cd488`. Spec ongewijzigd,
SHA-256 `b0db9c4fffa0566e9048cb2301cfcd354d875ecbb751a45f1c45000eb6115ec6`.
Deze stap wijzigde uitsluitend de twee uitvoeringsscripts, hun bestaande verificaties,
README en dit verslag. Geen dependencies of migraties toegevoegd; todo ongemoeid.

- **R1-F1 — Resultaat 1, vastgelegde deploy-invoer.** `scripts/deploy.sh` geeft
  iedere Compose-aanroep expliciet `-f "$root/compose.yaml"` mee. Een lokale
  override hoort daardoor niet bij de gebruikte configuratie. De bestaande
  deployverificatie draait met een ongeldige ongevolgde `compose.override.yaml`
  en controleert dat het bestand byte voor byte gelijk blijft.
- **R1-F2 — beschermde invariant, `check.sh` op het mergeresultaat.**
  `scripts/release.sh` exporteert HEAD naar een tijdelijke map onder `artifacts/`
  en draait daar de gecommitte controleketen. Dit omvat ook hulpscripts en
  controle-invoer; lokale versies blijven staan. De map wordt ook bij fouten
  opgeruimd. De bestaande releaseverificatie gebruikt lokaal falende versies van
  `check.sh` en `api-types.sh` bij een correct resultaat. Het bestaande foutgeval
  gebruikt juist een lokale `check.sh` met `exit 0`: de gecommitte fout wordt
  alsnog gevonden en het bestaande herstelpad slaagt. Beide gevallen bewaken
  behoud van de lokale inhoud. Hervatten en revert gebruiken dezelfde controleketen.
- **R1-F3 — Resultaat 1 en 3, ongevolgde invoer en geschreven paden.** Beide
  padcontroles inventariseren nu ook genegeerde bestanden met
  `--ignored=traditional --untracked-files=all`. Dat levert losse bestanden op,
  ook in genegeerde mappen. De gedeelde deploydefinitie blijft beslissen welke
  daarvan blokkeren. De bestaande verificaties dekken een lokaal genegeerd
  `backend/src/aimm/local.py` en geneste frontend-Markdown, bij deploy met en
  zonder `--check`, en bij branch en revert. Daarnaast wordt een door
  `.git/info/exclude` genegeerde map buiten de deploy-invoer beschermd wanneer
  de merge daarin schrijft. Weigeringen bewaken inhoud en toestand.
- **README:** expliciete Compose-invoer, genegeerde bestanden en de tijdelijke
  controlekopie beschreven.

Selectie: `sh scripts/verify-select.sh 64c06b3652c224ae2010d0ab0d91e20e347cd488`
(exit 0; `artifacts/herstel-r1-selectie.log`) selecteerde uitsluitend `check.sh`,
`verify-deploy.sh` en `verify-release.sh`. Beide verify-scripts draaiden gelijktijdig
op codecommit `09936411770579adec28735c52ec3ec58365e46d`, met schone, constante bron.

| Uitgevoerd commando | Exit | Log onder `artifacts/` |
|---|---|---|
| `sh scripts/verify-deploy.sh` | 0 | `verify-deploy-20261113T023801Z.log` |
| `sh scripts/verify-release.sh` | 0 | `verify-release-20261113T023801Z.log` |
| `sh -n scripts/deploy.sh scripts/release.sh scripts/verify-deploy.sh scripts/verify-release.sh` | 0 | `herstel-r1-syntax.log` |
| `git diff 64c06b3652c224ae2010d0ab0d91e20e347cd488 HEAD --check` | 0 | `herstel-r1-diffcheck.log` |

Beslissende uitvoer:

```text
Lokale compose.override.yaml niet ingelezen en ongewijzigd
Geweigerd zonder wijziging: genegeerd backend/src/aimm/local.py --check
Geweigerd zonder wijziging: genegeerd frontend/lokaal/map/notes.md --check
RELEASE MISLUKT: check.sh rood (exit 1) op het mergeresultaat. Lokale merge ongedaan; main is gelijk aan origin/main (9d8c624).
```

Beide scripts eindigden met `ALLE CONTROLES GESLAAGD`. Beide bevestigden na
opruimen dat hun eigen wegwerpproject geen containers, volumes, netwerken of
images meer had. Alleen wegwerpprojecten gebruikt.

Zelfcontrole: normaal pad, weigering, rollback, tijdelijke map en bestaande staged
inhoud nagelopen. Eén punt in de nieuwe test hersteld: lokale scripts pas herstellen
nadat de release-uitvoer is gecontroleerd, omdat `must` die uitvoer vervangt.

Open voor de server: de afzonderlijke `check_commands` (`sh scripts/check.sh` en
`docker compose run --build --rm test`) zijn conform de lusregel niet apart gestart.
De geselecteerde releaseverificatie draaide intern wel de gecommitte `check.sh`.
Na de verificaties is alleen dit verslag aangevuld.

## Herstel R2-F1 — gecommitte deployscript (13 november 2026)

Uitgangscommit: `c0ebc707b07ceba79f468a7ae1a2c09478b48d86`.
Deze stap wijzigt `scripts/release.sh`, `scripts/verify-release.sh`, README en dit
verslag. De spec bleef ongewijzigd, met SHA-256
`b0db9c4fffa0566e9048cb2301cfcd354d875ecbb751a45f1c45000eb6115ec6`.

**Geschonden regel:** de beschermde invariant dat de deployvoorcontrole vóór merge
 en push blijft gelden. Een toegestaan lokaal gewijzigd `scripts/deploy.sh` mocht
niet de uitvoering van die controle of de deploy bepalen.

`release.sh` leest nu voor beide aanroepen `scripts/deploy.sh` uit HEAD. Vóór de
merge is dat de huidige maincommit; daarna het gepushte mergeresultaat. Het script
wordt uitgevoerd met het oorspronkelijke scriptpad als `$0`, zodat de hoofdmap,
`.env`, deploy-invoer en loglocatie gelijk blijven. De gedeelde definitie van
deploy-invoer blijft in `deploy.sh`. Branch, hervatten en revert gebruiken dezelfde
aanroepen. README beschrijft deze uitvoering.

De bestaande releaseverificatie is gericht uitgebreid:

- Een lokale `exit 0` omzeilt de back-upvoorwaarde zonder databasevolume niet.
- De bestaande branchrelease en revert slagen met lokaal `exit 89` in deploy.sh;
  de lokale inhoud blijft gelijk.
- Een gevolgde backendwijziging wordt vóór de merge geweigerd, ook met lokale
  `exit 0`. De bestaande gevallen voor genegeerde backend- en frontendinvoer
  weigeren daarmee zowel branch als revert. Toestand en inhoud blijven gelijk.

Selectie: `sh scripts/verify-select.sh c0ebc707b07ceba79f468a7ae1a2c09478b48d86`
(exit 0; `artifacts/r2-f1-selection.log`) selecteerde `check.sh` en
`verify-release.sh`. Conform de lusregel is alleen de geselecteerde verify gedraaid.
De bron was codecommit `babbcaca41d871115e2a119486b1680a4d2487f3`, schoon en constant.

| Uitgevoerd commando | Exit | Log onder `artifacts/` |
|---|---|---|
| `sh scripts/verify-release.sh` | 0 | `verify-release-20261113T025040Z.log` |
| `sh -n scripts/release.sh` en `sh -n scripts/verify-release.sh` | 0 | `r2-f1-syntax.log` |
| `git diff c0ebc707b07ceba79f468a7ae1a2c09478b48d86 HEAD --check` | 0 | `r2-f1-diffcheck.log` |

Beslissende uitvoer:

```text
Geweigerd: de deploy zou weigeren: --require-backup, maar het volume aimm-verify-20261113t025040z-472b23_db-data bestaat niet op de bereikte Docker Engine
Ongecommitte backend-wijziging geweigerd, inhoud ongewijzigd
Bronversie babbcaca41d871115e2a119486b1680a4d2487f3, werkboom schoon
ALLE CONTROLES GESLAAGD
Geen containers, volumes, netwerken of images van aimm-verify-20261113t025040z-472b23 meer
```

Zelfcontrole: normaal pad, weigering, hervatten, revert en behoud van lokale inhoud
nagelopen op de herstel-diff; geen extra punten. Alleen het eigen wegwerpproject
gebruikt. Na verificatie is uitsluitend dit verslag aangevuld; todo bleef ongemoeid.

Open: de afzonderlijke servercontroles `sh scripts/check.sh` en
`docker compose run --build --rm test` zijn conform de lusregel niet apart gestart.
De releaseverificatie draaide intern wel de gecommitte `check.sh`.
R2-F2 (de bestaande formulering over een schone main in README) valt buiten de
opgedragen reparatie van uitsluitend R2-F1 en is niet aangepast.

## Redesign B1 tabbladen — herstel R1-F1 en R1-F2 (14 november 2026)

Uitgangscommit: `f9c2045e948538140835d45c35f85d62f2346a5a`. Spec ongewijzigd, SHA-256
`98a37ee57fcd26c1b13fa022e3ba7ceba3dc604f2b1bb1d1186e6965db85256a`.
Codecommit van deze stap: `59e02deff1b1cb8355600f8a0b622b5f7770a730`.

### R1-F1 — actief tabblad buiten beeld na een later geladen aantal

**Geschonden regel:** Resultaat 1, "het actieve tabblad schuift in beeld" op een telefoon.
`DossierTabs` lijnde alleen opnieuw uit bij een wissel of een andere maat van de rij of
het actieve tabblad. Werd een eerder tabblad breder (een later geladen aantal), dan
schoof het actieve tabblad weg zonder heruitlijning.

Herstel in `frontend/src/components/dossier-overview.tsx`: de `ResizeObserver` volgt
nu de rij en elk tabblad. Elke maatwijziging in de rij lijnt het actieve tabblad dus
opnieuw uit. Dat dekt ook een aantal dat verdwijnt of een later geladen lettertype.

De bestaande smoketest (`frontend/tests/smoke.spec.ts`, 375 px, Gegevens actief) maakt
Overzicht daarna 120 px breder en verwacht Gegevens nog steeds helemaal in de rij. Deze
controle is niet tegen de oude code gedraaid; de redenering staat hierboven.

### R1-F2 — vergelijking met de artboards

Screenshots van het dossier van "AIMM Demo-aandeel" (seed) op 1280 en 375 px, licht en
donker, met een eenmalige proef in een eigen wegwerpproject (`artifacts/screens-b1.sh`
en `artifacts/run140/screens.mjs`). De bestanden staan in `artifacts/run140/b1-screens/`.
Vergeleken met `Dossier-nieuw`, `Dossier-nieuw-donker`, `Telefoon-Dossier-nieuw` en
`Telefoon-Dossier-nieuw-donker`.

Gemeten `scrollWidth` tegen `innerWidth`: 1280/1280 en 375/375, in licht en donker.
Geen overloop.

Wat overeenkomt: het kruimelpad, de naam en de regel eronder; "Aandelendossier" is weg.
Daaronder één rij tabbladen in de vaste volgorde, met het actieve tabblad vet en
onderstreept in de tekstkleur. Het aantal staat als gele pil achter het tabblad, en de
rij heeft een lijn eronder. Op 375 px is het één rij die rechts afloopt ("Beve…") en
binnen zichzelf scrolt, net als het artboard. Donker volgt dezelfde opbouw met de
donkere tokens.

Afwijkingen en waarom:

- **Badge "Fictief" achter de naam.** De spec vraagt die ("naam (met "Fictief")"); het
  artboard toont een echt aandeel.
- **De regel onder de naam** luidt "AIMM Demo · DEMO AIMM-DEMO in EUR" in plaats van
  "onderneming · ISIN · notering · EUR · klasse". Het seedaandeel heeft geen ISIN en
  klasse. De bestaande opbouw van die regel blijft ongewijzigd; die valt buiten B1.
- **Iets meer ruimte boven de naam en tussen naam en tabbladen** (ongeveer 15 px op
  1280 px). Dat komt uit de bestaande paginamarges en de badge; niet aangepast, omdat
  de spec de kop verder ongewijzigd laat.
- **Het aantal staat bij Gegevens, niet bij Bevestiging.** Dat volgt uit de data: het
  seedaandeel heeft twee punten in Gegevens.
- **Inhoud onder de tabbladen** (tegels, Inrichten, Te doen) wijkt af van het artboard.
  Volgens Keuze 3 blijven de tegels tot B2; de rest van Overzicht valt onder B2.
- **Op de donkere telefoonscreenshot oogt "Documenten" lichter.** Dat is de
  hoverstand: de muis stond na de klik op het aandeel op die plek. Het is geen
  ontwerpafwijking.

### Controles

Selectie: `sh scripts/verify-select.sh 7d3850fdb6c467fa288446580d91b206b489b72b` gaf
`check.sh` en `verify-browser.sh`. Volgens de lusregel is `check.sh` niet apart gedraaid;
de server meet die zelf.

| Commando | Exit | Log |
|---|---|---|
| `pnpm exec tsc --noEmit && pnpm exec eslint .` (frontend) | 0 | `artifacts/run140/r1-frontend-static.log` |
| `sh scripts/verify-browser.sh` (bron `59e02de`, schoon) | 0 | `artifacts/verify-browser-20261114T025638Z.log` |
| `sh artifacts/screens-b1.sh` (eenmalige proef) | 0 | `artifacts/screens-b1-20261114T025659Z.log` |

Beslissende uitvoer van verify-browser:

```text
1 passed (38.1s)
Bronversie 59e02deff1b1cb8355600f8a0b622b5f7770a730, werkboom schoon
BROWSER VERIFICATIE GESLAAGD
Geen containers, volumes, netwerken of images van aimm-verify-20261114t025638z-f1d64f meer
```

Zelfcontrole: normaal pad (wissel en draaien) en faalgeval (breder eerder tabblad)
nagelopen op de herstel-diff; geen extra punten. Todo bleef ongemoeid.

## Run 140 — herstel P1-F1 (droge live-proef F2.6)

### Oorzaak en herstel

De droge proef faalde na bevestigingsgeval 3 (401, ontgrendelscherm). Daarna laadde
`open()` in `scripts/import-dossier.mjs` het dossier met `#bedrijfsdata`, terwijl de pagina
al op hetzelfde pad stond met `#bevestiging`. Een navigatie die alleen de hash wijzigt,
laadt het document niet opnieuw. Daardoor bleef de vergrendelde toestand staan en vond het
script de tabel van Bedrijfsdata niet. Op `main` had die URL geen hash en volgde wel een
volledige laadbeurt.

Herstel: `open()` gaat naar het dossier zonder hash en opent daarna het tabblad Bedrijfsdata.
De andere `goto`'s gaan naar een ander pad en laden dus wel opnieuw; ze bleven ongewijzigd.
De app zelf is niet gewijzigd.

### Controles

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/verify-select.sh 59900b7` | 0 | alleen `sh scripts/check.sh`; die meet de server |
| `node --check scripts/import-dossier.mjs` | 0 | — |

De droge live-proef (`verify-f2.6-live.sh --dry-run`) is niet door de bouwer gedraaid. Ze
hoort bij de Acceptatietest eigenaar, en `verify-select.sh` selecteert haar niet. Die proef
blijft dus open voor de acceptatiefase.

Zelfcontrole: normaal pad (eerste `open()`, vanaf een ander dossier) en faalgeval (tweede
`open()`, na de 401 op hetzelfde pad) nagelopen; geen extra punten.

## Redesign B2 overzicht — bouw (14 november 2026)

Opdracht: [redesign-b2-overzicht](../.ai/features/.archive/redesign-b2-overzicht/spec.md), SHA-256
`d14bced65df7490642cd56ec7e67ed49f75edaa22825158cacbaef5a7b1b2894`. Broncommit `4410db5`.
Codecommits: `fb48e95` (bouw), `edad744` (test en knopgrootte), `047e778` (dekkingsraster op
een telefoon).

### Wat is gebouwd

- **Indeling.** De tegels "In één oogopslag" zijn weg. Het Overzicht is een region met links
  het hoofdblok (Inrichten zonder snapshot, anders Kerncijfers) en rechts Te doen, Laatste
  notitie en Dekking. Onder 1024 px is het één kolom met Te doen bovenaan.
- **Eén laadregel.** `SourceGate` in `ui.tsx` is het mechanisme van Inrichten, nu gedeeld: een
  bron die niet laadde geeft "*kaart* is onbekend: *bron* is niet geladen; zie *onderdeel*.",
  een bron die (her)laadt geeft `Loading`. Bronnen per kaart: Inrichten (het aandeel,
  Bedrijfsdata, Bevestiging), Kerncijfers (Snapshots), Te doen (Documenten, Bevestiging,
  Bedrijfsdata), Laatste notitie (Notities), Dekking (Bevestiging). Snapshots en Notities
  melden een herlezing nu als laden, zoals Bevestiging en Bedrijfsdata al deden; het dossier
  meldt het opnieuw lezen van het aandeel na Opnieuw proberen.
- **Kerncijfers.** Eenheid in de kop als alle getoonde waarden haar delen; kolommen Begrip,
  twee nieuwste boekjaren, Verloop en Herkomst; op een telefoon Begrip, nieuwste jaar en
  Verloop, met de statusbadge onder de naam. Verloop is inline SVG vanaf nul, geschaald op de
  grootste absolute waarde in de rij, negatief onder een nullijn, met een toegankelijke naam
  die elke waarde noemt. Voetregel met peildatum (`formatDate`), badge "onvolledig" en "Naar
  Snapshots".
- **Te doen.** Kaart met aantal; per punt onderdeel, Nederlandse begripsnaam met periode,
  badge, reden en knop. Punten met hetzelfde begrip, dezelfde status en dezelfde reden worden
  één punt ("Leasebetalingen 2024–2025"). Het eerste punt krijgt de primaire knop, behalve
  zolang Inrichten er staat: dat blok heeft dan zelf de primaire knop.
- **Laatste notitie.** Uit de lijst van Notities; "Openen" stuurt een verzoek aan Notities dat
  dezelfde route volgt als een klik in de lijst (`leave(() => openNote(id))`).
- **Dekking.** Raster van de vijf begrippen tegen de vijf nieuwste boekjaren uit Bevestiging,
  met ✓, ? of – en tekst voor schermlezers, legenda en "Huidige stand; een nieuw snapshot legt
  deze vast."
- **Begripsnamen.** Eén tabel `conceptName` in `dossier-overview.tsx`; een onbekende sleutel
  blijft zichtbaar als sleutel (mono).
- **ui.md**: Grafiek, Begripsnamen in het Nederlands en de termen verloop, dekking en telt /
  telt niet.
- **`scripts/import-dossier.mjs`** controleert na het snapshot: geen tegels, vijf verlopen,
  Te doen geladen, Dekking met "x van y bruikbaar" gelijk aan het aantal cellen met ✓, en
  maakt beelden van het Overzicht op 1280 en 375 px, licht en donker (`views`, met de
  overloopmeting op 375 px).
- **Nieuwe browsertest** `frontend/tests/overview.ts` (stap in de smoketest, nagebootste API)
  voor acceptatie 2–7: staafjes en naam van het verloop, het samengevoegde punt, `Loading` in Te
  doen en Dekking tijdens het herlezen van Bevestiging na het bevestigen van een boekjaar,
  `Loading` in Laatste notitie na opslaan, Openen met eerst de vraag bij onopgeslagen tekst,
  het aantal ✓ en geen overloop op 375 px.

### Bewuste keuzes en afwijkingen van de tekst

- **Meldingen.** De spec vraagt voor elke kaart "*kaart* is onbekend: …". Daardoor wijzigen
  twee bestaande meldingen: "De stand is onbekend: …" (Inrichten) en "De snapshots zijn niet
  geladen; zie Snapshots." (Kerncijfers). Ook de regel "Niet geladen: …" onder Te doen vervalt:
  Te doen toont nu niets zolang een bron niet geladen is. Geen test of script steunde op die
  teksten (`grep`).
- **Het aandeel als bron** telt alleen bij Inrichten. Een herlezing van het aandeel na
  ontgrendelen wordt niet als laden gemeld; het overzicht is dan nog verborgen.
- **Documenten** meldt een herlezing (de poll bij een lopende extractie) niet als laden; de spec
  noemt Documenten niet bij de bronnen, en anders knippert Te doen elke 3 s.
- **Samenvoegen** gebeurt ook op status: twee punten met dezelfde reden en een andere status
  blijven apart, zodat de badge klopt.
- De tabbladaantallen tellen de samengevoegde punten.

### Vergelijking met de artboards

Beelden met een eenmalige proef in een eigen wegwerpproject: `artifacts/screens-b2.sh` met
`artifacts/run141/screens.mjs`; bestanden in `artifacts/run141/b2-screens/`. Inrichten op het
geseede aandeel; het overzicht met snapshot via een nagebootste API met vijf boekjaren en de
cijfers van het artboard. Gemeten op beide: `scrollWidth` 1280/1280 en 375/375, licht en donker;
het dekkingsraster op 375 px 341/341 binnen zijn vak.

Wat overeenkomt met Dossier-nieuw, Telefoon-Dossier-nieuw en de donkere varianten: Kerncijfers
links met "mln EUR" in de kop, de kolommen 2025, 2024, Verloop 2021–2025 en Herkomst, staafjes
met het nieuwste donker, "—" en de badge bij Leasebetalingen, en de voetregel met peildatum,
"onvolledig" en "Naar Snapshots". Rechts Te doen met aantal, eerste knop gevuld en tweede licht,
Laatste notitie met "Openen", en Dekking met "19 van 25 bruikbaar", raster en legenda. Op de
telefoon de volgorde Te doen, Kerncijfers, Laatste notitie, Dekking. Dossier-inrichten-nieuw:
Inrichten links met "stap n van 5", rechts Laatste notitie en Dekking met "Verschijnt zodra de
boekjaarkalender is bevestigd."

Afwijkingen en waarom:

- **Koers en Dividend** ontbreken: bundel D.
- **Te doen bij Inrichten.** Het artboard van Inrichten toont geen Te doen; de spec vraagt Te
  doen altijd rechts. Zolang Inrichten er staat, heeft Te doen geen gevulde knop.
- **Kolomvolgorde op de telefoon**: Begrip, 2025, Verloop in plaats van Begrip, Verloop, 2025.
  De kolommen verbergen per breedte; een andere volgorde zou een tweede tabel vragen.
- **Dekking toont "–" als "telt niet" in neutrale kleur**, niet rood "ontbrekend" (keuze 3).
- **Begripsnamen in Dekking** zijn die van Kerncijfers ("Bedrijfsresultaat (IFRS)",
  "Nettowinst gewone aandeelhouders"), niet de kortere van het artboard: één naam per begrip.
- **Jaarkoppen** in Dekking zijn het volledige label (2025), niet "25".
- **Herkomst "ESEF · keuze nodig"** van het artboard is er niet: Herkomst toont de herkomst van
  de opgenomen waarde; een keuze die nu nodig is staat in Te doen en Dekking (keuze 1).
- **Laatste notitie zonder bronverwijzingen** (keuze 4).
- **"Verschijnt zodra …"** staat links uitgelijnd, niet gecentreerd.
- **Een derde punt in Te doen** (EODHD-identifier) en het aantal bij Gegevens komen uit de
  nagebootste data zonder EODHD-identifier, niet uit het ontwerp.

### Controles

Selectie: `sh scripts/verify-select.sh` (op `fb48e95`) gaf `check.sh`, `verify-f2.1.sh` en
`verify-browser.sh`; na de herstelcommits `sh scripts/verify-select.sh edad744` gaf `check.sh` en
`verify-browser.sh`. Volgens de lusregel is `check.sh` niet apart gedraaid; de server meet die.

| Commando | Bron | Exit | Log onder `artifacts/` |
|---|---|---|---|
| `pnpm exec tsc --noEmit` en `pnpm exec eslint .` (frontend) | elke commit | 0 | — |
| `sh scripts/verify-f2.1.sh` | `fb48e95` | 0 | `verify-f2.1-20261114T032448Z.log` |
| `sh scripts/verify-browser.sh` | `fb48e95` | 1 | `verify-browser-20261114T032448Z.log` |
| `sh scripts/verify-browser.sh` | `edad744` | 0 | `verify-browser-20261114T032653Z.log` |
| `sh artifacts/screens-b2.sh` (eenmalige proef) | `047e778` | 0 | `screens-b2-20261114T032855Z.log` |
| `sh scripts/verify-browser.sh` | `047e778` | 0 | `verify-browser-20261114T032953Z.log` |
| `node --check scripts/import-dossier.mjs` | `047e778` | 0 | — |

De eerste browserproef faalde in de nieuwe overzichtstest: die verwachtte twee punten, de
nagebootste API gaf er drie (ook "EODHD-identifier" van Gegevens). De test telt nu alleen de
punten van Bevestiging; de app was niet fout.

Beslissende uitvoer van de laatste browserproef:

```text
1 passed (37.5s)
Bronversie 047e77891e1a7d60bfa640de3842fd7d2feea917, werkboom schoon
BROWSER VERIFICATIE GESLAAGD
```

Open: de droge live-proef `verify-f2.6-live.sh --dry-run` met de nieuwe controles in
`import-dossier.mjs` is niet door de bouwer gedraaid. Ze hoort bij de Acceptatietest eigenaar
en `verify-select.sh` selecteert haar niet.

Zelfcontrole: 2 punten hersteld (Correct: dekkingsraster liep op 375 px buiten de kaart;
KISS: ongebruikte klasse `setup` en CSS van de tegels en de oude kop van Inrichten weg).
Normaal pad (snapshot, herlezen, Openen) en faalgevallen (bron niet geladen, onopgeslagen
tekst) nagelopen in de browsertest. Todo bleef ongemoeid.

## Redesign B2 overzicht — herstel R1-F1, R1-F2 en R1-F3 (14 november 2026)

Herstelronde vanaf `8d02be9`; de herstelcommit is `6467104`.

### R1-F1 — catalogussleutels in Bevestiging en Snapshots

Regel: Resultaat §8 en ui.md, begripsnamen in het Nederlands via de ene tabel. Nieuw is
`ConceptLabel` naast `conceptName` in `dossier-overview.tsx`. Bevestiging (combinatie),
Snapshots (opgenomen waarde en volledigheidscontrole) tonen nu de Nederlandse naam; een
onbekende sleutel blijft in mono zichtbaar. De toegankelijke namen van de lijstitems houden de
sleutel (beschermde invariant; `import-dossier.mjs` selecteert erop).

### R1-F2 — oude stand na vergrendelen en ontgrendelen

Regel: Resultaat §2, een kaart toont alleen een volledig geladen bron. Notities verhoogt bij
vergrendelen de leesidentiteit, zodat de oude lijst na ontgrendelen als laden geldt. Snapshots
en Documenten melden hun beginstand `loading` ook na opnieuw monteren, zoals Bevestiging al
deed; zo tonen Kerncijfers en Te doen geen stand van vóór het vergrendelen.

### R1-F3 — Te doen zonder boekjaarkalender

Regel: Resultaat §2 en Te doen per oorzaak. Te doen behandelt Bevestiging als laden zolang de
boekjaarkalender laadt, en als onbekend als die niet laadde (`todoState`). Dekking steunt alleen
op Bevestiging en blijft dan staan.

### Controles

De overzichtstest (`frontend/tests/overview.ts`) controleert nu ook de Nederlandse naam in
Bevestiging, Te doen in `Loading` met Dekking al geladen terwijl de kalender nog leest, en
Laatste notitie en Kerncijfers in `Loading` na vergrendelen en ontgrendelen, met daarna de nieuwe
notitie.

| Commando | Commit | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit && pnpm exec eslint src tests` (frontend) | werkboom vóór `6467104` | 0 | — |
| `sh scripts/verify-select.sh 8d02be9` | `6467104` | 0 | selecteert `verify-f2.1.sh`, `verify-browser.sh` |
| `sh scripts/verify-f2.1.sh` | `6467104` | 0 | `verify-f2.1-20261114T033713Z.log` |
| `sh scripts/verify-browser.sh` | `6467104` | 0 | `verify-browser-20261114T033801Z.log` |

```text
✓  1 tests/smoke.spec.ts:9:5 › ontgrendelen, hernoemen, opnieuw lezen en documenttekst controleren (37.4s)
Bronversie 6467104b41df9834b4a7b08488e01a8aa5a5331d, werkboom schoon
BROWSER VERIFICATIE GESLAAGD
```

De eerste poging van `verify-browser.sh` startte niet: de logmap die ik had opgegeven, bestond
niet meer. De tweede poging draaide normaal. De nieuwe testgevallen zijn niet eerst tegen de oude
code gedraaid; dat ze de fout vangen, volgt uit de code en is niet waargenomen.

Zelfcontrole: 1 punt hersteld (Compleet: Documenten had dezelfde ontbrekende laadmelding na
opnieuw monteren als Snapshots). Todo bleef ongemoeid.

## Redesign B2 overzicht — herstel R2-F1 en R2-F2 (14 november 2026)

Startcommit van deze ronde: `95ddeff`. Herstelcommits: `b37cf32`, `ab7776e` en `5928c18`
(de laatste twee corrigeren alleen locators in de test).

### R2-F1 — Inrichten na ontgrendelen

Regel: Resultaat §2. Elke bron van een kaart laadt opnieuw, ook het aandeel. Na ontgrendelen
startte `getSecurity` opnieuw zonder dat het dossier `reading` zette. `SecurityDossier` zet nu bij
de overgang naar ontgrendeld `reading: true` op een geladen dossier, met hetzelfde patroon als
Notities (`wasLocked`). Inrichten toont dan `Loading` tot het aandeel er weer is.

### R2-F2 — Te doen bij herlezen van Documenten

Regel: Resultaat §2. Na opnieuw uitlezen, verwijderen, toevoegen of een nieuw brontype zette
Documenten alleen `reload` en meldde het de vorige lijst. De lijst onthoudt nu uit welke verversing
ze komt (`read`). Wijkt die af van `reload`, dan meldt Documenten `loading`. Dat geldt voor elke
herlezing, ook de automatische verversing terwijl een document `bezig` is: Te doen toont dan om
de drie seconden kort `Loading`.

### Controles

De overzichtstest voegt een document met een mislukte extractie toe. Ze controleert dat Te doen na
Opnieuw uitlezen `Loading` toont en daarna geen oud punt. Een tweede ontgrendeling zonder snapshot
controleert dat Inrichten laadt tot het aandeel opnieuw gelezen is.

| Commando | Commit | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit && pnpm exec eslint` (gewijzigde bestanden, frontend) | werkboom vóór `b37cf32` | 0 | — |
| `sh scripts/verify-select.sh 95ddeff` | `b37cf32` | 0 | selecteert `verify-f2.1.sh`, `verify-browser.sh` |
| `sh scripts/verify-f2.1.sh` | `b37cf32` | 0 | `verify-f2.1-20261114T034405Z.log` |
| `sh scripts/verify-browser.sh` | `b37cf32` | 1 | `verify-browser-20261114T034456Z.log` (locator) |
| `sh scripts/verify-browser.sh` | `ab7776e` | 1 | `verify-browser-20261114T034641Z.log` (locator) |
| `sh scripts/verify-browser.sh` | `5928c18` | 0 | `verify-browser-20261114T034809Z.log` |

```text
1 passed (38.7s)
Bronversie 5928c18256d5419216b6ba7b004f9f5158d092e0, werkboom schoon
BROWSER VERIFICATIE GESLAAGD
```

Tegenproef op tijdelijke commits, daarna teruggezet naar `5928c18`. Zonder beide herstelwijzigingen
faalt de test op `overview.ts:184` (Te doen laden…). Zonder alleen de dossierwijziging faalt hij
op `overview.ts:249` (Inrichten laden…).

Zelfcontrole: geen. Todo bleef ongemoeid.

## Redesign B2 overzicht — herstel R3-F1 en R3-F2 (14 november 2026)

Startcommit: `fde75217ce6c6be34a2175d001c0030e873f24c6`. Regressieproef: `3743ecf`,
met correctie van de testinvoer in `422a243`. Herstelcommit: `d66ad98`.

### R3-F1 — Kalendertekorten met alleen boekjaren

`security-confirmation.tsx` vertaalt nu ook `gap.concepts` via de bestaande tabel
`conceptName`. Een onbekend begrip blijft als sleutel zichtbaar. De bestaande naam
`Kalendertekorten` en de toegankelijke namen van de combinaties blijven behouden.

De bestaande overzichtstest (`frontend/tests/overview.ts`) geeft Bevestiging uitsluitend
boekjaren 2024 en 2025, met een kalendertekort voor `resultaat_voor_belasting` en
`onbekend_begrip`. Ze controleert de zichtbare tekst in Kalendertekorten:
`Geen tussentijdse perioden in de kalender. (Resultaat voor belasting, onbekend_begrip)`.
De bestaande controle op de toegankelijke naam `resultaat_voor_belasting boekjaar 2025…`
blijft slagen. Dit toetst specifiek de eerder gemiste weergave, naast de combinatieregels.

### R3-F2 — snapshotlijst geladen, detaillezing mislukt en leesherstel

`dossier-overview.tsx` behandelt ook een mislukte detaillezing als bronstatus `failed`.
Het gedeelde `SourceGate` levert daardoor de voorgeschreven melding:
`Kerncijfers is onbekend: Snapshots is niet geladen; zie Snapshots.`
De bestaande foutmelding met `role="alert"` en Opnieuw proberen staan naast de gate,
zodat de onbekendmelding de herstelactie niet verbergt.

De overzichtstest laat de snapshotlijst slagen en de detaillezing met HTTP 503 falen.
Ze controleert de onbekendmelding, de bestaande databasefout en afwezigheid van de tabel.
Daarna klikt ze Opnieuw proberen, houdt de detaillezing vast en controleert `Kerncijfers laden…`.
Na vrijgeven slaagt de lezing: de onbekendmelding verdwijnt en de bestaande controles op
snapshotwaarden, verloop en toegankelijke namen slagen.

### Geselecteerde verificaties en bewijs

`sh scripts/verify-select.sh fde75217ce6c6be34a2175d001c0030e873f24c6` gaf exit 0 en
selecteerde `check.sh`, `verify-f2.1.sh` en `verify-browser.sh` (log:
`artifacts/r3-selection.log`). Volgens de lusregel draait de server `check.sh`; de bouwer
draaide de gerichte frontendcontroles en beide geselecteerde verify-scripts. De twee
verify-scripts draaiden tegelijk in eigen wegwerpprojecten op de schone herstelcommit.

| Commando | Bron | Exit | Log onder `artifacts/` |
|---|---|---|---|
| `pnpm exec tsc --noEmit` (frontend) | code van `d66ad98` vóór commit | 0 | `r3-static.log` (geen uitvoer) |
| `pnpm exec eslint src/components/dossier-overview.tsx src/components/security-confirmation.tsx tests/overview.ts` (frontend) | code van `d66ad98` vóór commit | 0 | `r3-static.log` (geen uitvoer) |
| `sh scripts/verify-browser.sh` | `3743ecf` | 1 | `verify-browser-20261114T090704Z.log` |
| `sh scripts/verify-browser.sh` | `422a243`, productiecode nog zonder herstel | 1 | `verify-browser-20261114T090845Z.log` |
| `sh scripts/verify-browser.sh` | `d66ad98` | 0 | `verify-browser-20261114T091048Z.log` |
| `sh scripts/verify-f2.1.sh` | `d66ad98` | 0 | `verify-f2.1-20261114T091048Z.log` |

De eerste proef faalde op mijn testinvoer: HTTP 503 zonder request-ID wordt volgens het
API-clientcontract vertaald naar `De API is niet bereikbaar.` De fixture geeft nu een
request-ID en verwacht de bestaande databasefout. De tweede proef faalde vervolgens precies
op beide regressiecontroles: de onbekendmelding ontbrak en Kalendertekorten toonde
`resultaat_voor_belasting` in plaats van `Resultaat voor belasting`. Na het herstel slaagde
dezelfde proef, inclusief Opnieuw proberen en het daaropvolgende leesherstel.

Beslissende uitvoer op `d66ad98`:

```text
1 passed (39.2s)
Bronversie d66ad98ad70e687a1438a4c7356d609c60878eba, werkboom schoon
BROWSER VERIFICATIE GESLAAGD
F2.1 IDENTITEIT GESLAAGD
F2.1 VERIFICATIE GESLAAGD
```

Beide scripts meldden na opruimen geen resterende containers, volumes, netwerken of images
van hun wegwerpproject. Zelfcontrole op de herstel-diff: geen aanvullende punten.
Spec-SHA-256 blijft `d14bced65df7490642cd56ec7e67ed49f75edaa22825158cacbaef5a7b1b2894`.
Backend, API, database, dependencies, beschermde paden en todo bleven ongemoeid.
Open voor de server: laag 1 en onafhankelijke review; de Acceptatietest eigenaar blijft bij
de acceptatiefase. Geen resterend technisch punt binnen deze twee reparaties gevonden.

## Redesign B2 overzicht — herstel R4-F1 (14 november 2026)

Startcommit: `cad3cfca91c1df449308867f2cfbe137e873e4a0`. Regressieproef: `1f31ef3`.
Herstelcommit: `534bb28`.

### R4-F1 — vorig detailresultaat bij hetzelfde snapshot na ontgrendelen

Oorzaak: `useLatestSnapshot` bewaarde het detailresultaat met snapshot-id en poging. Na
vergrendelen en ontgrendelen gaf de lijst dezelfde id terug, met dezelfde poging. Het oude
resultaat gold daardoor weer, terwijl de nieuwe detaillezing nog liep.

Herstel in twee regels binnen het bestaande laadmechanisme:

- `dossier-overview.tsx`: zodra de lijst niet gelezen is (`latest.status !== "ready"`), wist
  de hook het eerdere detailresultaat. Kerncijfers toont daarna alleen het antwoord van de
  nieuwe lezing; een mislukking geeft de bestaande onbekendmelding met Opnieuw proberen.
- `security-dossier.tsx`: vergrendelen en ontgrendelen zetten het laatste snapshot op
  `loading`. Snapshots is tijdens vergrendelen ontkoppeld en kan dat zelf niet melden.

De overzichtstest (`frontend/tests/overview.ts`) houdt na ontgrendelen de detaillezing vast,
terwijl de lijst hetzelfde snapshot teruggeeft. Ze controleert `Kerncijfers laden…` zonder
tabel. Daarna laat ze de lezing falen en controleert de onbekendmelding zonder tabel. Opnieuw
proberen laat de lezing slagen en toont de tabel weer.

### Geselecteerde verificaties en bewijs

`sh scripts/verify-select.sh cad3cfca91c1df449308867f2cfbe137e873e4a0` gaf exit 0 en
selecteerde `check.sh`, `verify-f2.1.sh` en `verify-browser.sh` (log:
`artifacts/r4-selection.log`). `check.sh` draait de server. De twee verify-scripts draaiden
tegelijk in eigen wegwerpprojecten op de schone herstelcommit.

| Commando | Bron | Exit | Log onder `artifacts/` |
|---|---|---|---|
| `pnpm exec tsc --noEmit` en `pnpm exec eslint` op de drie gewijzigde bestanden (frontend) | code van `534bb28` vóór commit | 0 | geen uitvoer |
| `sh scripts/verify-browser.sh` | `1f31ef3`, productiecode zonder herstel | 1 | `verify-browser-20261114T091736Z.log` |
| `sh scripts/verify-browser.sh` | `534bb28` | 0 | `verify-browser-20261114T091925Z.log` |
| `sh scripts/verify-f2.1.sh` | `534bb28` | 0 | `verify-f2.1-20261114T091925Z.log` |

De proef op `1f31ef3` faalde precies op de nieuwe regressiecontrole:

```text
> 262 |   await expect(keyFigures.getByRole("status")).toContainText("Kerncijfers laden…");
Error: element(s) not found
1 failed
```

Beslissende uitvoer op `534bb28`:

```text
1 passed (40.1s)
Bronversie 534bb28dd8608c66d061538bb3596b8225fcc6f2, werkboom schoon
BROWSER VERIFICATIE GESLAAGD
F2.1 IDENTITEIT GESLAAGD
F2.1 VERIFICATIE GESLAAGD
```

Beide scripts meldden na opruimen geen resterende containers, volumes, netwerken of images
van hun wegwerpproject. Zelfcontrole op de herstel-diff: geen aanvullende punten.
Spec-SHA-256 blijft `d14bced65df7490642cd56ec7e67ed49f75edaa22825158cacbaef5a7b1b2894`.
Backend, API, database, dependencies, beschermde paden en todo bleven ongemoeid.
Open voor de server: laag 1 en onafhankelijke review; de Acceptatietest eigenaar blijft bij
de acceptatiefase.

## Redesign B2 overzicht — herstel P1-F1 (14 november 2026)

Herstelronde vanaf `43afa53`; selectie met `sh scripts/verify-select.sh 43afa53`.

### P1-F1 — kolomvolgorde van Kerncijfers op een telefoon

Op 375 px stond het nieuwste boekjaar links van Verloop; spec §3 en het telefoonartboard
vragen Begrip, Verloop, nieuwste boekjaar. Een tabelcel volgt de DOM-volgorde, en CSS `order`
werkt niet in een tabel. Daarom staat de cel van het nieuwste boekjaar nu twee keer in de rij:
vóór Verloop alleen op brede schermen (`phone-hide`), na Verloop alleen op een telefoon
(`phone-only`, met `display: table-cell` voor `th` en `td`). De gedeelde cel staat in
`FigureCell`. De overzichtstest controleert op 375 px de zichtbare koppen: Begrip, Verloop,
2025. Desktop houdt Begrip, twee boekjaren, Verloop en Herkomst.

Gewijzigd: `frontend/src/components/dossier-overview.tsx`, `frontend/src/app/globals.css`,
`frontend/tests/overview.ts`. Commit `0b32c55`.

De overige verschillen uit P1-F1 (drie boekjaren, vijf taken en geen notitie in de
proefgegevens; daardoor andere inhoud en kaarthoogten in Dekking en Te doen) komen uit de
testdata, niet uit de indeling; deze ronde wijzigde ze niet.

### Geselecteerde verificaties en bewijs

| Commando | Bron | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit` en `pnpm exec eslint` op de gewijzigde frontendbestanden | code van `0b32c55` vóór commit | 0 | geen uitvoer |
| `sh scripts/verify-browser.sh` | `0b32c55` | 0 | `verify-browser-20261114T092932Z.log` |

Beslissende uitvoer:

```text
✓  1 tests/smoke.spec.ts:9:5 › ontgrendelen, hernoemen, opnieuw lezen en documenttekst controleren (38.5s)
1 passed (39.4s)
Bronversie 0b32c55cd58c04b3c7ae67be94e8dd697e51afbb, werkboom schoon
BROWSER VERIFICATIE GESLAAGD
```

Het script meldde na opruimen geen resterende containers, volumes, netwerken of images van
zijn wegwerpproject. Zelfcontrole op de herstel-diff: geen aanvullende punten.
Spec-SHA-256 blijft `d14bced65df7490642cd56ec7e67ed49f75edaa22825158cacbaef5a7b1b2894`.
Backend, API, database, dependencies, beschermde paden en todo bleven ongemoeid.
Nieuwe screenshots en de vergelijking met de artboards horen bij de acceptatiefase; deze
ronde maakte ze niet.

## Redesign C1 onderdelen — herstel R1-F1, R1-F2 en R1-F3 (14 november 2026)

Opdracht: [redesign-c1-onderdelen](../.ai/features/.archive/redesign-c1-onderdelen/spec.md), SHA-256
`e1612da589928b5b73fd82152c82b15f95afd5448a4bc3e5dbfde2114dd2a123`. Broncommit `925e771`.
Bouwcommits `3ce652f` en `a4e006a`; herstelcommits `37c4343` en `440033d`.

### Gebouwd in C1

- **Bedrijfsdata** (`company-data.tsx`): kaart met "Alle bedrijfsdata importeren", statusregel
  alleen uit `freshness`, `current_until` en `last_success` (keuze 3), tabel Dataset, Opgeslagen
  bereik (`formatPeriod`), Laatste import, Feiten, Actueel tot en Importeren; ESEF als één regel
  "*periode* · *n* rapportages" (sinds herstel R2-F2); "Laatste poging mislukt op …" per EODHD-regel; de
  samenvatting na een import alleen in deze sessie; voetregel met de uitleg per dataset; op een
  telefoon een blok per regel.
- **Snapshots** (`security-snapshots.tsx`): peildatum (vandaag), "Snapshot maken" en de zin in één
  regel; lijst als tabel; detail als kaart met Begrip (Nederlands), Boekjaar, Waarde en Herkomst,
  "Getoond *k* van *n*" en "Alles tonen"; het snapshot-ID alleen onder "Controles en herkomst".
- **Gegevens** (`security-detail.tsx`, `reporting-identity.tsx`): kaarten Aandeel en
  Rapportage-identiteit naast elkaar; technische ID's ingeklapt.
- **Notities** (`security-notes.tsx`): veld Titel; Opslaan, status en Verwijderen (niet gevuld,
  rechts) in één voetregel; lijst met "Gewijzigd *datum en tijd*".
- `formatPeriod` in `ui.tsx`, ui.md, `notes-lock.ts`, `verify-select.sh` en de controles en
  beelden in `scripts/import-dossier.mjs` volgens Resultaat §5.

### Herstel

- **R1-F1 (laadregel).** De tabel van Bedrijfsdata las haar regels uit `local`, ook tijdens een
  herlezing en na een leesfout. Nu komen de regels alleen uit een geslaagde lezing
  (`reading === "read"`). Daarbuiten blijft de tabel staan met datasetnamen, de uitkomsten van
  deze sessie en de knoppen, maar zonder bereik, tijdstip, feiten, actualiteit, badge of
  foutregel. De blokkade "EODHD-sleutel ontbreekt in de API" komt ook uit de lezing en verschijnt
  daarom alleen bij een geldige stand; de blokkades uit de identifiers van het aandeel blijven.
  `import-dossier.mjs` controleert in de droge run na de gecontroleerde statusleesfout dat de
  statusregel "Stand van de bedrijfsdata onbekend." toont en de tabel geen bereik, ESEF-regel of
  tijdstip.
- **R1-F2 (Juridische naam).** De kaart Rapportage-identiteit toont nu LEI, Juridische naam,
  Geldig vanaf en Gekoppeld aan. De API bewaart de juridische naam niet bij de bevestigde
  identifier, en de spec verbiedt een API-wijziging. Daarom komt de naam uit de zoekresultaten van
  deze sessie (per LEI) en blijft hij na bevestigen zichtbaar. Na heropenen staat er "Niet
  opgeslagen; zichtbaar na opnieuw zoeken" tot een nieuwe zoekactie. De naam altijd tonen vraagt
  een veld in de API; dat is een eigen opdracht. `import-dossier.mjs` controleert na bevestigen
  dat de naam er staat en de terugvaltekst niet.
- **R1-F3 (vergelijking).** Dit verslag; de vergelijking staat hieronder.
- **Droge run.** De eerste controle van de statusregel ("bij-openen") zocht Bedrijfsdata terwijl
  het tabblad Bevestiging open stond; `getByRole` vindt een verborgen tabblad niet. De controle
  opent nu eerst Bedrijfsdata (`440033d`).

### Vergelijking met de artboards

Beelden uit `sh scripts/verify-f2.6-live.sh --dry-run` op `440033d`
(`artifacts/verify-f2.6-live-20261114T125823Z/droog/`, `bedrijfsdata-`, `snapshots-`,
`gegevens-` en `notities-` op 1280 en 375 px, licht en donker). Op 375 px is er bij alle vier
geen horizontale overloop (regels "BEELD … geen horizontale overloop").

- **Bedrijfsdata.** Komt overeen in kop, statusregel, kolommen, ESEF-regel en voetregel.
  Afwijkingen: (1) de knop "Status opnieuw lezen" staat rechts op de statusregel; die bestaande
  handeling moet bereikbaar blijven. (2) "Importeren" is een kleine omlijnde knop in plaats van
  een tekstknop, voor de focusring en het klikdoel uit ui.md. (3) De voetregel bevat ook de korte
  uitleg per dataset en de bestaande link "Gegevens controleren", zoals Resultaat §1 vraagt. (4)
  De statustekst luidt "Alle datasets actueel", zoals de spec, waar het artboard "Alle
  bedrijfsdata is actueel" toont. (5) Op een telefoon staat de importknop onder de kop in plaats
  van ernaast, omdat hij anders niet past, en de regel onder de datasetnaam is mono, omdat de
  gedeelde blokstijl `table-stack` (ook bij Back-ups) de waarden zo toont; het artboard toont
  gewone tekst.
- **Snapshots.** Komt overeen in de regel met peildatum, de tabel en het detail. Afwijkingen: (1)
  het datumveld is het systeemveld van de browser ("11/14/2026" in de Chromium van de
  testcontainer); het artboard toont "13 nov 2026". (2) De uitkomstmelding "Snapshot nieuw: …"
  staat onder de invoerregel als `StatusLine`, zoals de spec vraagt. (3) "Getoond 3 van 3" zonder
  "Alles tonen" als er niets verborgen is. (4) "Controles en herkomst" staat ingeklapt onder het
  detail; het artboard toont die sectie niet.
- **Gegevens.** Komt overeen in de twee kaarten en de velden. Afwijkingen: (1) de badge luidt
  "rapportage-identiteit bevestigd", de bestaande tekst die de spec vasthoudt; het artboard toont
  "bevestigd". (2) Juridische naam na heropenen: zie R1-F2. (3) De ingeklapte "Technische ID's"
  heeft een open-dichtpijl.
- **Notities.** Komt overeen in lijst, Titel, voetregel en Verwijderen rechts, niet gevuld.
  Afwijkingen: (1) de werkbalk van de editor heeft de bestaande knoppen (Kop, Subkop, Vet, Cursief,
  Opsomming, Genummerde lijst, Citaat, Bron invoegen); het artboard toont er minder. (2)
  "Nieuwe notitie" is een gewone knop en geen primaire, omdat Opslaan de primaire knop is (één
  per onderdeel). (3) Verwijderen heeft een rand, zodat de focusring en het klikdoel kloppen.

### Bewijs

| Commando | Commit | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit -p .` en `eslint` op de twee componenten | werkboom vóór `37c4343` | 0 | — |
| `sh scripts/verify-f2.6.sh` | `37c4343` | 0 | `artifacts/verify-f2.6-20261114T125423Z.log` |
| `sh scripts/verify-browser.sh` | `37c4343` | 0 | `artifacts/verify-browser-20261114T125558Z.log` (1 passed) |
| `sh scripts/verify-f2.6-live.sh --dry-run` | `37c4343` | 1 | `artifacts/verify-f2.6-live-20261114T125558Z.log`: statusregel niet gevonden, tabblad verborgen |
| `sh scripts/verify-f2.6-live.sh --dry-run` | `440033d` | 0 | `artifacts/verify-f2.6-live-20261114T125823Z.log`: "F2.6 LIVE DROGE RUN GESLAAGD" |
| `sh scripts/verify-f2.6.sh` | `440033d` | 1 | `artifacts/verify-f2.6-20261114T130023Z.log`: alleen de broncontrole, het verslag was tijdens de run gewijzigd |
| `sh scripts/verify-f2.6.sh` | `591f787` (alleen dit verslag na `440033d`) | 0 | `artifacts/verify-f2.6-20261114T130128Z.log`: "F2.6 VERIFICATIE GESLAAGD" |

`sh scripts/check.sh` draait de server zelf na deze stap. Zelfcontrole: 1 punt hersteld (Correct:
de sleutelblokkade kwam tijdens het lezen nog uit de oude lezing).

## Redesign C1 onderdelen — herstel R2-F1 en R2-F2 (14 november 2026)

Eigenaarsbesluit van Erwin, verwerkt als keuzes 4 en 5 in de
[spec](../.ai/features/.archive/redesign-c1-onderdelen/spec.md) (nieuwe SHA-256 na deze wijziging;
de bevroren invoer was `e1612da5…`). Commits `f1cee73` en `07c078a`.

### R2-F1 — juridische naam na heropenen

- Het besluit staat de terugvaltekst "Niet opgeslagen; zichtbaar na opnieuw zoeken" toe
  (keuze 4, Resultaat §3). Blijvende opslag van de naam is een aparte API-opdracht, buiten C1.
- De code was al zo: de naam komt per LEI uit de zoekresultaten van deze sessie en blijft na
  bevestigen staan. Geen codewijziging. Meetbare acceptatie 4 vraagt nu ook de naam na zoeken en
  bevestigen; de droge run controleert dat (`import-dossier.mjs`, na "Bevestigen").

### R2-F2 — ESEF-bereik bij een boekjaar van 53 weken

- `company-data.tsx` rekent geen boekjaarlabel meer uit; `fiscalYear` is verwijderd. De ESEF-regel
  toont `formatPeriod(vroegste periodebegin, laatste periode-einde)` en het aantal rapportages.
- Het begin van een rapportage staat niet in `ReportImport`, wel in de `financials` van dezelfde
  `/reports`-respons (`period_start` met `report_id`). De API-client leest daarvan alleen
  `report_id`, `provider_key` en `period_start`; API, backend en database zijn ongewijzigd. Als
  begin telt de stroom van dezelfde rapportage met hetzelfde periode-einde, zodat vergelijkende
  cijfers het bereik niet verlengen. Ontbreekt dat begin bij een rapportage, dan toont de regel
  "tot en met *einde*" in plaats van een geraden begin.
- De droge run controleert drie gevallen, de laatste twee met een nagebootst `/reports`-antwoord:

  | Rapportages | Getoond |
  |---|---|
  | fixtures, drie boekjaren tot 31 dec 2023, 29 dec 2024 en 28 dec 2025 | ESEF 2 jan 2023 – 28 dec 2025 · 3 rapportages |
  | 2025-06-29–2026-07-04 (53 weken), met vergelijkende cijfers 2024-06-30–2025-06-28 | ESEF 29 jun 2025 – 4 jul 2026 · 1 rapportage |
  | 2023-04-01–2024-03-31 en 2025-06-29–2026-07-04, elk met vergelijkende cijfers | ESEF 1 apr 2023 – 4 jul 2026 · 2 rapportages |

- De laadregelcontrole na een statusleesfout zocht op "boekjaren"; die zoekt nu op
  "rapportages".

### Bewijs

| Commando | Commit | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit -p .`, `eslint` op `company-data.tsx` en `api-client.ts`, `node --check scripts/import-dossier.mjs` | werkboom vóór `f1cee73` | 0 | — |
| `sh scripts/verify-f2.6.sh` | `f1cee73` | 0 | `artifacts/verify-f2.6-20261114T131330Z.log` |
| `sh scripts/verify-browser.sh` | `f1cee73` | 0 | `artifacts/verify-browser-20261114T131330Z.log` |
| `sh scripts/verify-f2.6-live.sh --dry-run` | `f1cee73` | 1 | `artifacts/verify-f2.6-live-20261114T131330Z.log`: fixturegeval geslaagd; `route.fetch` kreeg ECONNREFUSED op de `.localhost`-host |
| `sh scripts/verify-f2.6-live.sh --dry-run` | `07c078a` | 0 | `artifacts/verify-f2.6-live-20261114T131609Z.log`: de drie ESEF-REGEL-regels hierboven en "F2.6 LIVE DROGE RUN GESLAAGD" |

`verify-select.sh f1cee73` selecteert voor `07c078a` alleen `check.sh`; die draait de server.
Zelfcontrole: 1 punt hersteld (Correct: de nagebootste route las de stand via `route.fetch`,
dat de API niet bereikt; nu via de browser-origin).

## Redesign C2 documenten — bouw (14 november 2026)

Opdracht: [redesign-c2-documenten](../.ai/features/.archive/redesign-c2-documenten/spec.md), SHA-256
`036327ee66245626164a80b17c80dc26b1a9ea1c5111a5b44c8dbb8187e38b99`. Broncommit `db82245`.
Bouwcommits `ed4b1d8` en `e9ccb82`.

### Gebouwd

- **Indeling** (`security-documents.tsx`, `globals.css`): het zoekveld over de breedte; daaronder
  de kaart "Alle documenten". Met een geopend document en een lezer staat vanaf 1024 px de lijst
  links (360 px) en de lezer rechts. Onder 1024 px vervangt de lezer zoeken en lijst; "Tekst
  sluiten" gaat terug.
- **Lijst**: de bestandsnaam is de knop die een document opent en sluit (keuze 1, met
  `aria-expanded`). Per document: "*brontype* · *soort* · *grootte* · *aantal*", dan "Toegevoegd
  *datum en tijd*" met de extractiebadge. De extractieregel ("Uitlezen mislukt: …", "Geen tekst
  gevonden …", "Tekst uitlezen… (gestart …)", "Tekst niet uitgelezen", pagina's zonder tekst)
  staat er alleen als hij meer zegt dan badge en aantal. Ingetrokken en de bron-URL blijven.
- **Acties** alleen bij het geopende document: Opnieuw uitlezen (of Tekst uitlezen), Brontype
  wijzigen, Downloaden en Verwijderen (tekstknop in foutkleur, niet gevuld). Elk document kan
  open, ook zonder uitgelezen tekst; dan zonder lezer, met de acties.
- **Toevoegen**: "Document toevoegen" (lichte knop in de kaartkop) opent de twee bestaande
  formulieren met "Annuleren". Het bestandsveld heeft daarnaast het label "Kies een bestand".
  De uitkomst van een handeling staat als statusregel in de kaart, ook als de formulieren dicht
  zijn.
- **Lezer** (`document-reader.tsx`): kop met de bestandsnaam in mono en "Sluiten" (toegankelijke
  naam "Tekst sluiten", keuze 2); een balk met Vorige, Pagina/Passage, "van *n*", Volgende en
  rechts "Fysieke pagina in de PDF". De tekst staat in een vlak van `max(480px, 100dvh − 9rem)`
  hoog met een eigen verticale scroll. PDF-tekst behoudt spaties en regeleinden en breekt een te
  lange regel af (`pre-wrap`, `overflow-wrap: anywhere`).
- **Opnieuw uitlezen** zet de nieuwe extractiestatus meteen in de lijst; de lezer met de oude
  tekst sluit, het document blijft open. Na het uitlezen opent de lezer weer op pagina 1.
- **Tests**: `document-reader.ts` opent via de bestandsnaam en de formulieren via "Document
  toevoegen". Nieuw gecontroleerd: geen acties zonder geopend document (MA1); lijst 360 px en de
  lezer tot de rechterrand op 1280 px (MA2); `scrollWidth` gelijk aan `clientWidth` van het
  tekstvlak, op 1280 en 375 px (MA3); Vorige en Volgende in beeld na scrollen tot het eind van de
  tekst (MA4); formulieren pas na "Document toevoegen" (MA5); `scrollWidth ≤ innerWidth` op 375 px,
  licht en donker, met en zonder geopend document (MA6).
  `notes-lock.ts` gebruikt "Tekst lezen" en de formulieren niet en is ongewijzigd. `overview.ts`
  opent `mislukt.pdf` eerst via de naam, omdat "Opnieuw uitlezen" nu alleen bij het geopende
  document staat (MA1).
- `verify-select.sh`: `frontend/src/components/document-reader.tsx` → `verify-browser`.
- Bevestigingsblok Verwijderen: Annuleren staat nu eerst en "Definitief verwijderen" heeft
  `btn-danger`, zoals ui.md voor een bevestigingsblok vraagt. Namen en rol bleven gelijk.

### Vergelijking met de artboards

Beelden uit de smoketest (`frontend/tests/document-reader.ts`) op `e9ccb82`, met nagebootste
documenten, in het Compose-project van de worktree: `documents-{light,dark}-desktop.png`,
`documents-{light,dark}-phone.png`, `dossier-{light,dark}-phone.png` en
`reader-{light,dark}-phone.png`. Ze stonden onder `artifacts/c2/test-results/` in de runworktree.

- **Desktop met een geopend document.** Dit komt overeen met het artboard: zoekveld over de
  breedte, lijst van 360 px met de getinte geopende regel, en de lezer met kop, balk en tekstvlak.
  Afwijkingen:
  1. Bij het geopende document staat ook **Downloaden**. Die handeling zat onder de
     bestandsnaam. Keuze 1 geeft de naam een andere taak, en de spec schrapt Downloaden niet.
  2. Bij een PDF met lege pagina's staat de bestaande regel "Tekst uitgelezen: *n* pagina's,
     waarvan *m* zonder tekst". Andere extractieregels staan er ook nog. Het artboard toont alleen
     de badge, maar de bestaande meldingen blijven.
  3. De actielinks lopen bij 360 px over twee regels.
- **Telefoon.** Lijst en lezer komen overeen. Afwijkingen:
  1. In de lezer staat "Sluiten" (keuze 2) en niet "‹ Alle documenten".
  2. In de lijstkop staat "Document toevoegen" onder de titel, omdat het naast de titel niet past.
- **Donker.** Op de beelden direct na de wissel naar donker zijn Vorige en Volgende nog licht.
  Dat komt door de overgang van `background-color` (0,15 s) van alle knoppen. Op het latere beeld
  `reader-dark-phone.png` zijn ze donker.
- **Toestanden.** Het blok "extractie mislukt" toont Opnieuw uitlezen zonder dat het document open
  is. MA1 verbiedt dat; de knop verschijnt na een klik op de naam. Het lege blok houdt de
  bestaande tekst "Nog geen documenten." zonder tweede knop "Document toevoegen"; de kaartkop heeft
  die knop al. In het formulier staat Toevoegen vanaf URL als eigen formulier, niet als link;
  beide bestaande formulieren blijven met hun velden.
- Op de eerste beelden stond op de telefoon ~48 px loze ruimte boven de lezer: de lege rasterrijen
  hielden hun tussenruimte. Hersteld in `e9ccb82` (`grid-template-areas: "reader"`).

Zelfcontrole: 2 punten hersteld (Correct: loze ruimte boven de lezer op een telefoon; KISS:
dubbele extractieregel bij een tekstbestand).

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `sh scripts/verify-select.sh --check`, `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | werkboom vóór `ed4b1d8` en vóór `e9ccb82` | 0 | `artifacts/c2/static.log`, `static3.log` |
| `sh scripts/verify-select.sh db82245` | `ed4b1d8` | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-browser` |
| `sh scripts/verify-f2.1.sh` | `ed4b1d8`, `e9ccb82` | 0, 0 | `artifacts/verify-f2.1-20261114T141801Z.log`; tweede run in `artifacts/c2/verify-f2.1-2.log` |
| `sh scripts/verify-browser.sh` | `ed4b1d8` | 0 | `artifacts/verify-browser-20261114T141801Z.log` ("1 passed") |
| `sh scripts/verify-browser.sh` | `e9ccb82` | 0 | `artifacts/verify-browser-20261114T142527Z.log` ("1 passed", "BROWSER VERIFICATIE GESLAAGD") |

Een eerdere `verify-browser`-run (`artifacts/verify-browser-20261114T142332Z.log`) faalde in stap 5:
"HEAD is tijdens de proef gewijzigd (ed4b1d8 -> e9ccb82)". Het script startte door een fout in de
volgorde van mijn commando vóór de commit; de smoketest zelf slaagde. De herhaling hierboven is
op `e9ccb82`. `sh scripts/check.sh` draait de server zelf (`.ai/loop.json`); de bouwer draaide de
frontenddelen ervan.

Open: de acceptatietest van de eigenaar (echte PDF van Ahold Delhaize, pagina 3) is niet door de
bouwer gedraaid. De artboardvergelijking gebruikt nagebootste documenten.

## Redesign C2 documenten — herstel R1-F1 (14 november 2026)

Branch `delivery/run-144-redesign-c2-documenten`, start van het herstel `78a345d`, herstel in
`c472d01`.

### R1-F1 — acties onbereikbaar na Tekst sluiten op een telefoon

Geschonden regel: spec, Resultaat 2 en 1. Bij het geopende document staan de acties, en op een
telefoon gaat "Tekst sluiten" terug naar de lijst. Op 375 px vervangt de lezer de lijst; "Tekst
sluiten" wiste de selectie. Daardoor waren Opnieuw uitlezen, Brontype wijzigen, Downloaden en
Verwijderen voor een gereed uitgelezen document nergens te bereiken.

Herstel in `frontend/src/components/security-documents.tsx`: "Tekst sluiten" verbergt alleen de
lezer (`closed`); het document blijft open met zijn acties, zoals het artboard
Telefoon-Documentenlijst-nieuw toont. Een klik op de naam van dat document opent de lezer
opnieuw, op positie 1, en leest de lijst opnieuw. Een klik op de naam terwijl de lezer open is,
sluit het document zoals voorheen. Dit geldt op elke breedte: op 1280 px krijgt de lijst na
"Tekst sluiten" de volle breedte met de acties bij het open document. `aria-controls` verwijst
alleen naar een lezer die er staat.

`frontend/tests/document-reader.ts` controleert nu op 375 px na "Tekst sluiten" dat het document
open blijft (`aria-expanded="true"`), dat de vier acties zichtbaar zijn, en dat de naam de lezer
opnieuw opent op passage 1. De bestaande stappen (sluiten en opnieuw openen, foutherstel,
acties zonder lezer) blijven ongewijzigd en slagen.

Zelfcontrole: geen punten.

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint` op de gewijzigde bestanden | werkboom vóór `c472d01` | 0 | `artifacts/c2/static-herstel.log` |
| `sh scripts/verify-select.sh 78a345d` | `c472d01` | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-browser` |
| `sh scripts/verify-f2.1.sh` | `c472d01` | 0 | `artifacts/verify-f2.1-20261114T143440Z.log` ("F2.1 VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | `c472d01` | 0 | `artifacts/verify-browser-20261114T143440Z.log` ("1 passed", "BROWSER VERIFICATIE GESLAAGD") |

`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`).

## Redesign C2 documenten — herstel P1-F1 (14 november 2026)

Branch `delivery/run-144-redesign-c2-documenten`, start van het herstel `1ba8e3f`, herstel in
`05ce410`.

### P1-F1 — telefoonweergave wijkt af van het artboard

Geschonden regel: spec, Beoordeelbare acceptatie (lijkt op de artboards op 375 px) en Resultaat 2
("Document toevoegen" rechts in de kaartkop).

Oorzaak, gemeten op het acceptatiebeeld `375-light-list.png`: de kaartkop had op 375 px 299 px
binnenruimte (kaart 341 px, 2 × 20 px opvulling). Titel, tussenruimte en knop vragen samen
~303 px; `.card-h` mag terugslaan, dus de knop viel onder de titel. In de lezerkop mocht de knop
"Sluiten" krimpen naast de lange bestandsnaam en brak af als "Sluit" / "en".

Herstel in `frontend/src/app/globals.css`:

- `.area-list > .card-h` slaat niet terug en de knop krimpt niet. Op een telefoon (≤ 480 px)
  hebben de kaartkop en de documentregels 16 px opvulling, zoals het artboard
  Telefoon-Documentenlijst-nieuw. Dan passen titel en knop naast elkaar.
- `.reader-head button` krimpt niet en breekt niet af; de bestandsnaam ernaast breekt af
  (`overflow-wrap: anywhere`, al aanwezig).

`frontend/tests/document-reader.ts`: het tekstdocument in de fixture heet nu
`financial-statements-and-sustainability-notes.txt`, zoals de lange naam uit de acceptatieproef.
Op 375 px controleert de test dat "Sluiten" op één regel staat en dat "Document toevoegen"
rechts naast de titel "Alle documenten" staat, op dezelfde hoogte.

### Overige afwijkingen van de artboards, niet gewijzigd

- **Bronlink** onder een document dat vanaf een URL kwam: bestaand gedrag ("Ingetrokken en de
  bron-URL blijven", bouwverslag). Beschermde invariant: bestaande meldingen blijven.
- **Downloaden** bij het geopende document: die handeling zat onder de bestandsnaam; keuze 1 gaf
  de naam een andere taak en de spec schrapt Downloaden niet.
- **Omlijnde badges**: de gedeelde stijl `.badge` geldt in alle schermen; C2 wijzigt die niet.
- **Dossiernaam en documentinhoud**: volgen uit de voorgeschreven testgegevens.

Zelfcontrole: geen punten.

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint tests/document-reader.ts src/components` | werkboom vóór `05ce410` | 0 | `artifacts/c2/static-p1.log` |
| `sh scripts/verify-select.sh 1ba8e3f` | `05ce410` | 0 | selecteert `check.sh`, `verify-browser` |
| `sh scripts/verify-browser.sh` | `05ce410` | 0 | `artifacts/verify-browser-20261114T144705Z.log` ("1 passed", "BROWSER VERIFICATIE GESLAAGD") |

`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`). Een nieuwe reeks screenshots tegen
de artboards is niet door de bouwer gemaakt; de plaatsing is bewezen met de asserties hierboven.

## Redesign C2 documenten — herstel P2-F1 (14 november 2026)

Branch `delivery/run-144-redesign-c2-documenten`, start van het herstel `df645ee`, herstel in
`00fa613`.

### P2-F1 — acties zichtbaar zonder geopend document

Geschonden regel: spec, Meetbare acceptatie 1. Het herstel van R1-F1 (`c472d01`) liet "Tekst
sluiten" alleen de lezer verbergen; het document bleef open met Opnieuw uitlezen, Brontype
wijzigen en Verwijderen in de lijst, op 1280 en 375 px.

Herstel, zodat beide eisen tegelijk gelden:

- `frontend/src/components/security-documents.tsx`: "Tekst sluiten" sluit het document weer
  (`setReading(null)`). De toestand `closed` en de heropen-uitzondering in `toggle` zijn weg.
- `frontend/src/app/globals.css`: onder 1024 px met een open lezer verbergt de lijst alleen de
  kaartkop, de toevoegformulieren en de regels van andere documenten. De regel van het open
  document blijft boven de lezer staan, met zijn acties, formulier Brontype, bevestiging
  Verwijderen en de statusregel. Zo blijven de acties op een telefoon bereikbaar zolang het
  document open is (R1-F1). Zoeken en treffers blijven verborgen, zoals voorheen.

Afwijking van het artboard Telefoon-Documenten-nieuw: daar staat boven de lezer geen
documentregel. Zonder die regel zijn de acties van een gereed uitgelezen document op een
telefoon nergens bereikbaar; de lezer houdt de volle breedte.

`frontend/tests/document-reader.ts` bewijst de overgang:

- 375 px, lezer open: de vier acties staan zichtbaar bij het open document, het andere document
  is verborgen. Na "Tekst sluiten": `aria-expanded="false"`, de lijst is terug en de lijst
  bevat geen enkele knop Opnieuw uitlezen, Brontype wijzigen, Downloaden of Verwijderen.
- 1280 px, lezer van de PDF open: na "Tekst sluiten" geen lezer, `aria-expanded="false"` en
  dezelfde vier knoppen nergens in de lijst.
- De verwachting uit R1-F1 (acties en `aria-expanded="true"` na sluiten, naam heropent) is
  vervangen; die botste met criterium 1.

Vindplaatsnavigatie, foutherstel en het sluiten bij een nieuwe extractie zijn ongewijzigd en
slagen in dezelfde test.

Zelfcontrole: geen punten (grep op `closed`/`setClosed`: geen resten).

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint tests/document-reader.ts src/components/security-documents.tsx` | werkboom vóór `00fa613` | 0 | `artifacts/c2-p2-static.log` |
| `sh scripts/verify-select.sh df645eed20117482b2c2b2211ba926aae75c5267` | werkboom | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-browser` |
| `sh scripts/verify-f2.1.sh` | `00fa613` | 0 | `artifacts/verify-f2.1-20261114T145859Z.log` ("F2.1 VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | `00fa613` | 0 | `artifacts/verify-browser-20261114T150051Z.log` ("1 passed", "BROWSER VERIFICATIE GESLAAGD") |

Een eerste browserrun (`verify-browser-20261114T145859Z.log`) faalde zonder testuitkomst: hij
startte vóór de commit en de broncontrole zag HEAD wijzigen. De herhaling op de commit slaagde.
`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`). Nieuwe screenshots tegen de
artboards zijn niet door de bouwer gemaakt; de overgang is bewezen met de asserties hierboven.

## Redesign C3 bevestiging — bouw (14 november 2026)

Opdracht: [redesign-c3-bevestiging](../.ai/features/.archive/redesign-c3-bevestiging/spec.md), SHA-256
`92c333c53f03f40e82b08be7d934e8ec34ade49922a1e642007cffcdf0c53a29`. Broncommit `664f595`.
Bouwcommits `d6ccb98` en `395527a`.

### Gebouwd

- **Kaart en werkbalk** (`security-confirmation.tsx`, `globals.css`): rechts in de kop de eenheid
  ("mln EUR") als alle getoonde bedragen die delen, via `figure` uit het overzicht; anders draagt
  elk bedrag zijn eigen eenheid. Toon heeft standaard het nieuwste boekjaar, daarna de andere
  boekjaren, "Aandacht nodig" en "Alles" (keuze 1). Daarnaast staat "Boekjaren *eerste*–*laatste*
  bevestigd · *x* van *y* waarden tellen in een nieuw snapshot", rechts "ESEF-controles (*n*)".
  De voetregel is "Een eenduidige ESEF-waarde telt automatisch; EODHD is daarnaast informatief."
  Ontbrekende bronnen en kalendertekorten staan boven de werkbalk.
- **Tabel**: Begrip, Status, ESEF, EODHD, Document (rechts in mono, "—" zonder waarde),
  In snapshot ("telt"/"telt niet") en de actie. Bij "Aandacht nodig" en "Alles" staat het boekjaar
  achter de begripsnaam. De toegankelijke naam van een regel blijft de sleutel met periode
  (`netto_omzet boekjaar 2025 (…)`). Op een telefoon is elke regel een blok met begrip en badge,
  de bronwaarden op één regel, "telt (niet) in een nieuw snapshot" en de actie.
- **Eén actie per regel** (keuze 2): bij keuze nodig "Kiezen", anders "Waarneming vastleggen".
  Een regel zonder beide krijgt "Toelichting". Werkregels (ontbrekend, keuze nodig of `attention`)
  krijgen een lichte knop, andere regels een tekstlink in de secundaire kleur (`link-quiet`).
  Een open blok maakt van de actie "Sluiten".
- **Blok onder de regel** (keuze 3): kiezen met keuzerondjes, waarde en vindplaats (link naar de
  lezer) en de bestaande uitleg bij de gekozen bron. Daaronder Reden, "Keuze opslaan" en
  "Annuleren". Waarneming vastleggen, keuze intrekken en waarneming intrekken gebruiken de
  bestaande formulieren in het blok. Onder elk formulier staat de toelichting van de regel:
  reden, aandacht, controles, actieve waarnemingen met "Waarneming intrekken", de keuze met
  "Keuze intrekken", ingetrokken waarnemingen en de geschiedenis.
- **Onopgeslagen invoer**: een tweede blok, Sluiten of een andere keuze in Toon vraagt eerst
  "Blijven" of "Verwerpen". Annuleren sluit zonder vraag. De vraag is de bestaande vraag van
  Notities (`Question`, `Ask`); die staat nu in `ui.tsx`, omdat een tweede scherm haar gebruikt.
  Een tabbladwissel laat het blok staan. Sluiten of herladen van de browser geeft de waarschuwing
  van de browser.
- **Boekjaarkalender** (`fiscal-calendar.tsx`): de periode via `formatPeriod`; het labelveld heet
  "Boekjaarlabel 30 dec 2024 – 28 dec 2025". De bestaande zin "Er zijn nog geen bruikbare
  ESEF-jaarperioden …" staat alleen nog zonder boekjaarkalender. Met een volledige kalender
  stond hij er ten onrechte altijd.
- **Tests en scripts**:
  - `scripts/import-dossier.mjs` controleert dat Toon op "Boekjaar 2025" staat en dat de tabel
    alleen 2025 toont. Het leest de ESEF-waarde uit de cel van Netto-omzet en zoekt de
    kalenderregel op de gewone notatie. `field` vormt die notatie in de browser zelf.
  - In de droge run voegt het script via de API een tekstdocument toe. Daarna gaat via het blok:
    waarneming vastleggen (tekstlink), Kiezen (knop), Annuleren zonder POST, de vraag bij een
    tweede blok, en de tabbladwissel met behouden invoer.
  - Vervolgens maakt het de beelden met een open keuzeblok. Het slaat de keuze op, waarna de regel
    "telt" en de keuze in het blok toont. Ten slotte trekt het keuze en waarneming in.
  - De eerste `waitFor` op het kalenderblok wacht op `attached`, omdat het blok met een volledige
    kalender leeg is.
  - `frontend/tests/document-reader.ts` volgt de vindplaatslink vanuit het keuzeblok, met een
    nagebootste bevestiging. `frontend/tests/overview.ts` zoekt de regel als `row` in plaats van
    `listitem`.

### Vergelijking met de artboards

Beelden uit de droge run op `395527a`: `bevestiging-{1280,375}-{licht,donker}.png` en
`bevestiging-gekozen.png` in `artifacts/verify-f2.6-live-20261114T162307Z/droog/` van de
runworktree. Op 375 px geldt in beide kleurmodi `scrollWidth ≤ innerWidth`, met het keuzeblok
open. Tabel, werkbalk, keuzeblok en voetregel volgen de artboards. Afwijkingen:

1. De vindplaats van een ESEF- of EODHD-waarde is de bestaande `source_path`, bijvoorbeeld
   `23719 ifrs-full:Revenue 2024-12-30T…`, en niet "rapportage 23719". De API levert geen kortere
   tekst, en het scherm leidt niets af.
2. Geen keuzerondje is vooraf gekozen; "Keuze opslaan" is pas actief na een keuze. Het artboard
   kiest ESEF vooraf. Zo wordt niets per ongeluk gekozen.
3. Onder het formulier staat de toelichting van de regel. De spec zet reden, controles,
   intrekken en geschiedenis in het blok. Het artboard toont die niet.
4. De actie van een regel met keuze nodig heet "Kiezen". Het artboard toont alleen de open
   toestand ("Sluiten").
5. Na een keuze toont de badge de status van de API ("conflict"), niet "keuze nodig". De regel
   toont dan "telt" en een tekstlink.
6. Op een telefoon heeft elke regel zijn actie, als knop of tekstlink. Het artboard toont alleen
   de knop bij Leasebetalingen. De spec vraagt de actie in elk blok.
7. Het versienummer van de bronregel (`esef-leidend-1`) staat niet meer op het scherm. De
   voetregel volgt de spec letterlijk.
8. In de droge run staan boven de tabel lange kalendertekorten, met 120 combinaties waarvan 2
   tellen. Dat komt door de fixture; de melding is de bestaande.

Zelfcontrole: 3 punten hersteld in `395527a`:

- Correct: de markering voor onopgeslagen invoer vervalt nu ook als het blok verdwijnt.
- Consistent: de keuzerondjes staan zonder kader van `fieldset`.
- Consistent: "telt (niet) in een nieuw snapshot" staat op de telefoon in gewone letter, niet in
  mono.

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` (in `frontend/`) | werkboom vóór `d6ccb98` en vóór `395527a` | 0, 0 | console |
| `sh scripts/verify-select.sh 664f595` | werkboom | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-f2.6`, `verify-browser` |
| `sh scripts/verify-f2.1.sh` | `d6ccb98`, `395527a` | 0, 0 | `artifacts/verify-f2.1-20261114T162001Z.log`, `…T162307Z.log` |
| `sh scripts/verify-f2.6.sh` | `d6ccb98`, `395527a` | 0, 0 | `artifacts/verify-f2.6-20261114T162001Z.log`, `…T162307Z.log` |
| `sh scripts/verify-browser.sh` | `d6ccb98`, `395527a` | 0, 0 | `artifacts/verify-browser-20261114T162001Z.log`, `…T162307Z.log` ("1 passed", "BROWSER VERIFICATIE GESLAAGD") |
| `sh scripts/verify-f2.6-live.sh --dry-run` (Meetbare acceptatie 8) | `d6ccb98`, `395527a` | 0, 0 | `artifacts/verify-f2.6-live-20261114T162001Z.log`, `…T162307Z.log` |

Beslissende regels uit de droge run op `395527a`:

```
BEVESTIGING netto-omzet 2025 ESEF 92.352 mln EUR; 26 regels, alle boekjaar 2025
BLOK: Annuleren legt niets vast; tweede blok vraagt bevestiging; tabbladwissel behoudt de invoer
BEELD bevestiging: 1280 en 375 px, licht en donker; geen horizontale overloop
KEUZE via het blok: document telt; de keuze staat in het blok van de regel
INTREKKEN via het blok: keuze en waarneming; geen documentwaarde meer
IMPORT BROWSER GESLAAGD
F2.6 LIVE DROGE RUN GESLAAGD (--dry-run, geen echte run): 5 data-requests, 5 API-calls
```

`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`); de bouwer draaide alleen de
frontenddelen ervan. Er is geen backend, API of database gewijzigd en geen dependency toegevoegd.

Open: stap 3 van de acceptatietest van de eigenaar (Ahold via `verify-f2.9-acceptance-live.sh`)
is niet door de bouwer gedraaid.

## Redesign C3 bevestiging — herstel R1-F1 en R1-F2 (14 november 2026)

Branch `delivery/run-145-redesign-c3-bevestiging`, start van het herstel `912fa1d`, herstel in
`fdfad26`, `fa54f25` en `f8a7c19`.

### R1-F1 — bronkeuze verschuift na een herlezing

Geschonden regel: spec, Meetbare acceptatie 3 en Beschermde invariant "de bronregel en wat telt
komen van de API". Het keuzeblok bewaarde de gekozen bron als plaats in de lijst. Een herlezing
die een waarde vóór de gekozen waarde invoegt, verschoof de keuze stil naar een andere bron.

Herstel in `frontend/src/components/security-confirmation.tsx`: de keuze bewaart de identiteit
van de bronwaarde (`valueKey`: bron, herkomst, pad, waarde en valuta). Verdwijnt of wijzigt de
gekozen waarde na een herlezing, dan is geen rondje meer gekozen en blijft "Keuze opslaan"
uit. De keuze verschuift dus nooit naar een andere waarde.

### R1-F2 — Verwerpen laat het blok open

Geschonden regel: spec, Meetbare acceptatie 4 en Beschermde invariant "onopgeslagen invoer gaat
niet verloren door een tweede blok". Verwerpen bij een wissel van Toon wiste alleen de
markering. Het blok bleef open met zijn invoer, en latere invoer gold niet meer als
onopgeslagen.

Herstel: Verwerpen (`guard`) sluit het open blok altijd. Daarna volgt de handeling zelf. De
invoer is dus echt weg, en een nieuw blok meldt zijn invoer opnieuw. Dit geldt voor elke
handeling achter `guard`: de wissel van Toon en het openen of sluiten van een blok.

### Test

`frontend/tests/document-reader.ts` heeft een nieuwe stap in het bestaande keuzeblok:

- Kies Document en vul een reden in. Na een herlezing staat er een EODHD-waarde vóór het
  document. Daarna blijft Document gekozen, en "Keuze opslaan" stuurt `source: "document"`
  met de herkomst en waarde van de waarneming.
- Een gekozen rondje en daarna Toon naar Alles: na Verwerpen staat er geen blok meer open.
  Nieuwe invoer daarna vraagt bij een wissel van Toon weer eerst bevestiging.

De stap wacht vóór de wissel van Toon tot de browser waarschuwt voor onopgeslagen invoer. Zonder
die wachtstap wisselde Playwright Toon voordat het blok zijn invoer had gemeld
(`fa54f25`/`f8a7c19`).

De stap vangt beide fouten. Tegen de oude component faalde hij op "Document is gekozen" na de
herlezing. Met alleen de oude Verwerpen-regel faalde hij op "geen blok open" (regel 209).
Beide proefcommits zijn daarna weggehaald.

Zelfcontrole: 2 punten hersteld (Correct: de browsertest begon bij een al open blok en wisselde
Toon voordat het blok zijn invoer had gemeld).

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm -s typecheck`, `pnpm -s lint` (in `frontend/`) | `fdfad26`, `fa54f25`, `f8a7c19` | 0 | console |
| `sh scripts/verify-select.sh 912fa1d` | werkboom | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-browser` |
| `sh scripts/verify-f2.1.sh` | `fdfad26` | 0 | `artifacts/verify-f2.1-20261114T164753Z.log` ("F2.1 VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | `f8a7c19` | 0 | `artifacts/verify-browser-20261114T165823Z.log` ("1 passed", "BROWSER VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | proef met de oude component | 1 | Document niet gekozen na de herlezing (verwacht) |
| `sh scripts/verify-browser.sh` | proef met de oude Verwerpen-regel | 1 | `getByRole('form')` 1 in plaats van 0 (verwacht) |

`fa54f25` en `f8a7c19` wijzigen alleen `frontend/tests/document-reader.ts`.
`sh scripts/verify-select.sh fdfad26` selecteert dan alleen `check.sh` en `verify-browser`.
`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`). `verify-f2.6-live.sh --dry-run`
uit de acceptatietest is in deze ronde niet door de bouwer gedraaid. Er is geen backend, API
of database gewijzigd en geen dependency toegevoegd.

## Redesign C3 bevestiging — herstel R2-F1 en R2-F2 (14 november 2026)

Branch `delivery/run-145-redesign-c3-bevestiging`, start van het herstel `a58f568`, herstel in
`e1a8d62`.

### R2-F1 — mislukte herlezing verliest het open blok

Geschonden regel: spec, Beschermde invariant "Onopgeslagen invoer gaat niet verloren" en
Resultaat §3 ("Onopgeslagen invoer in een blok vraagt eerst bevestiging"). Een mislukte
herlezing (bijvoorbeeld na "Status opnieuw lezen" in Bedrijfsdata) verving de hele kaart door de
foutmelding. Het open blok verdween zonder vraag, met zijn invoer. "Opnieuw proberen" zette het
onderdeel bovendien terug op laden, met hetzelfde gevolg.

Herstel in `frontend/src/components/security-confirmation.tsx`: de laatst gelezen bevestiging
blijft staan als een herlezing mislukt. De foutmelding met "Opnieuw proberen" staat dan boven
de tabel, en het open blok houdt zijn invoer. "Opnieuw proberen" laat de getoonde bevestiging
staan tot de nieuwe lezing er is. Alleen zonder eerdere lezing toont de kaart de foutmelding
alleen, zoals voorheen. Te doen krijgt bij een mislukte lezing nog steeds `failed`.

Test: `frontend/tests/document-reader.ts` laat in de bestaande keuzeblokstap de herlezing met
503 mislukken, ook na een eerste "Opnieuw proberen". Daarna slaagt de herlezing. In elke stand
blijven Reden "Proef" en het gekozen Document staan. Tegen de oude component faalt de stap op
regel 206 (Reden niet gevonden).

### R2-F2 — Meetbare acceptatie 3 botst met de beschermde invarianten

Geen herstel in code; dit is een tegenstrijdigheid in de spec, en alleen de eigenaar wijzigt
`spec.md`. Meetbare acceptatie 3 vraagt na elke keuze "telt". De invarianten verbieden een
wijziging aan de bronregel en laten "telt" van de API komen. Volgens die bronregel is een
EODHD-waarde soms te kiezen, maar telt zij pas als een documentwaarde gelijk is. Het scherm toont
dan terecht "telt niet", met de bestaande uitleg "Een gekozen EODHD-waarde telt in een snapshot
alleen als een documentwaarde gelijk is." vóór het opslaan.

De bouw volgt de invarianten: "telt" komt altijd uit `usable` van de API. Criterium 3 is bewezen
voor een keuze die volgens de API telt: de documentkeuze in de droge run ("KEUZE via het blok:
document telt") en in stap 3 van de acceptatietest. Open voor de eigenaar: criterium 3 beperken
tot een keuze die volgens de bronregel telt, of de bronregel wijzigen in een eigen opdracht
(nu Buiten deze opdracht).

Zelfcontrole: geen.

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm -s typecheck`, `pnpm -s lint` (in `frontend/`) | werkboom vóór `e1a8d62` | 0 | console |
| `sh scripts/verify-select.sh a58f568` | `e1a8d62` | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-browser` |
| `sh scripts/verify-f2.1.sh` | `e1a8d62` | 0 | `artifacts/verify-f2.1-20261114T171200Z.log` |
| `sh scripts/verify-browser.sh` | `e1a8d62` | 0 | `artifacts/verify-browser-20261114T171200Z.log` ("BROWSER VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | proef met de oude component | 1 | `document-reader.ts:206`, Reden niet gevonden (verwacht); proefcommit weggehaald |

`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`). `verify-f2.6-live.sh --dry-run`
is in deze ronde niet door de bouwer gedraaid. Er is geen backend, API of database gewijzigd en
geen dependency toegevoegd.

## Redesign C3 bevestiging — herstel R4-F1 (14 november 2026)

Branch `delivery/run-145-redesign-c3-bevestiging`, start van het herstel `91d49c8`, herstel in
`611496b`.

### R4-F1 — een nieuwer boekjaar verwijdert het open blok

Geschonden regel: spec, Beschermde invariant "Onopgeslagen invoer gaat niet verloren". Toon
stond standaard op "het nieuwste boekjaar" zonder vaste waarde. Bracht een herlezing een nieuwer
boekjaar (na een kalenderbevestiging), dan sprong Toon zonder `guard` naar dat jaar. De regel met
het open blok viel weg en het formulier verloor zijn invoer.

Herstel in `frontend/src/components/security-confirmation.tsx`: een blok openen legt het getoonde
boekjaar in Toon vast. Een herlezing met een nieuwer boekjaar laat Toon, het blok, zijn invoer en
de markering voor onopgeslagen invoer staan. Een wissel van Toon loopt nog steeds via de vraag
(Blijven of Verwerpen). Bij openen van Bevestiging toont Toon nog steeds het nieuwste boekjaar
(criterium 1). Na het sluiten van het blok blijft Toon op het boekjaar waarin Erwin werkte.
De eerdere herstellen (bronidentiteit, Verwerpen, mislukte herlezing) zijn ongewijzigd.

Test: `frontend/tests/document-reader.ts` voegt in de bestaande keuzeblokstap een nieuwer
boekjaar 2026 toe aan de herlezing, met het blok van 2025 open en Reden "Proef". Daarna staat
Toon op 2025, heeft Reden nog "Proef" en geldt de invoer als onopgeslagen. De bestaande
Verwerpen-controles volgen ongewijzigd. De herlezing loopt in de test via "Status opnieuw lezen";
dat is hetzelfde herlaadpad als `onSaved` van de boekjaarkalender.

Zelfcontrole: geen.

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm -s typecheck`, `pnpm -s lint` (in `frontend/`) | werkboom vóór `611496b` | 0 | console |
| `sh scripts/verify-select.sh 91d49c8` | `611496b` | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-browser` |
| `sh scripts/verify-f2.1.sh` | `611496b` | 0 | `artifacts/verify-f2.1-20261114T213026Z.log` ("F2.1 VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | `611496b` | 0 | `artifacts/verify-browser-20261114T213026Z.log` ("BROWSER VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | proef met de oude component | 1 | `artifacts/verify-browser-20261114T213313Z.log`: `document-reader.ts:201`, Toon `jaar|2026` in plaats van `jaar|2025` (verwacht); proefcommit weggehaald |

`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`). `verify-f2.6-live.sh --dry-run`
is in deze ronde niet door de bouwer gedraaid. Er is geen backend, API of database gewijzigd en
geen dependency toegevoegd.

## Redesign C3 bevestiging — herstel R5-F1 (14 november 2026)

Branch `delivery/run-145-redesign-c3-bevestiging`, start van het herstel `3194628`, test in
`369f1de`, herstel in `4c2b8ef`.

### R5-F1 — hetzelfde blok opnieuw openen houdt invoer zonder markering

Geschonden regel: spec, Meetbare acceptatie 4 en de Beschermde invariant "Onopgeslagen invoer
gaat niet verloren". Het blok had als sleutel zijn soort, regel en doel (`formKey`). Klikte Erwin
in een ingevuld intrekblok opnieuw op "Keuze intrekken" of "Waarneming intrekken" en koos hij
Verwerpen, dan bleef de sleutel gelijk. De gebundelde updates sloten het blok niet echt. Het blok
hield zijn invoer, terwijl de markering voor onopgeslagen invoer op onwaar stond. Een volgende
wissel van blok gooide nieuwe invoer daarna zonder vraag weg.

Herstel in `frontend/src/components/security-confirmation.tsx`: elke opening van een blok telt een
teller op (`opened`), en die teller is de sleutel van het blok. Ook hetzelfde blok opnieuw openen
begint dus leeg, en de markering volgt weer de invoer. Dat geldt voor elke route die een blok
opent (rij-actie, Kiezen, Waarneming vastleggen en beide intrekroutes). Een herlezing opent geen
blok en laat het open blok met zijn invoer staan. `formKey` is vervallen.

Test: `frontend/tests/document-reader.ts` opent in de bestaande keuzeblokstap het intrekblok van
de waarneming, vult Reden en klikt opnieuw op "Waarneming intrekken". Na Verwerpen is Reden leeg
en geldt niets als onopgeslagen. Nieuwe invoer geldt daarna weer als onopgeslagen.

Zelfcontrole: geen.

### Bewijs

| Commando | Versie | Exit | Log |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint` op de twee bestanden (in `frontend/`) | werkboom vóór `369f1de` | 0 | console |
| `sh scripts/verify-select.sh 3194628` | `3194628` | 0 | selecteert `check.sh`, `verify-f2.1`, `verify-browser` |
| `sh scripts/verify-browser.sh` | `369f1de` (test zonder herstel) | 1 | `artifacts/verify-browser-20261114T214200Z.log`: `document-reader.ts:258`, Reden "Proef" in plaats van "" (verwacht) |
| `sh scripts/verify-f2.1.sh` | `4c2b8ef` | 0 | `artifacts/verify-f2.1-20261114T214349Z.log` ("F2.1 VERIFICATIE GESLAAGD") |
| `sh scripts/verify-browser.sh` | `4c2b8ef` | 0 | `artifacts/verify-browser-20261114T214349Z.log` ("BROWSER VERIFICATIE GESLAAGD", 1 passed) |

`sh scripts/check.sh` draait de server zelf (`.ai/loop.json`). `verify-f2.6-live.sh --dry-run`
is in deze ronde niet door de bouwer gedraaid. Er is geen backend, API of database gewijzigd en
geen dependency toegevoegd.

## Redesign C3 bevestiging — herstel R6-F1 (14 november 2026)

Branch `delivery/run-145-redesign-c3-bevestiging`, start van deze ronde
`2a4c190750401270e2e6bdd8ffbb4711d972dc96`. Regressiecontrole in `6ac5098`, herstel en
uitgebreide controle in `08497b8`. De geaccepteerde spec blijft ongewijzigd (SHA-256
`6cc4fe952b1d88e1488f0de00c2d137b2c33eb76ad5901f82405d2ab7e1221b4`).

### Oorzaak en herstel

De tabel monteerde alleen de gefilterde regels. Bij Toon "Aandacht nodig" verwijderde
`attention: null` na een succesvolle herlezing daardoor ook het open formulier. De opruiming
van het formulier wiste bovendien de markering voor onopgeslagen invoer. Een lege kalender,
een verdwenen combinatie of een verdwenen boekjaaroptie kon hetzelfde veroorzaken.

`frontend/src/components/security-confirmation.tsx` houdt het open blok nu onder dezelfde
componentsleutel gemonteerd. Alleen de actuele filterregels zijn als tabelregel zichtbaar.
Valt de regel buiten Toon, dan blijft het blok staan met begrip, boekjaar, een uitleg en
"Sluiten". Dit is een extra toestand zonder apart artboard; het normale scherm verandert niet.
De lege filteruitkomst blijft zichtbaar en de status, bronwaarden en tellingen volgen de
nieuwste API-uitkomst. De eenheid in de kop omvat ook de waarden in het behouden open blok.

Verdwijnt de combinatie helemaal uit de API, dan blijft de context van de oorspronkelijke
regel bewaard. Het formulier behoudt zijn invoer en wijzigingsmarkering, maar toont geen oude
bronkeuzes of toelichting als actuele gegevens. Opslaan is dan zowel in de knop als in de
submit-handler geblokkeerd. Zodra dezelfde combinatie terugkomt, gebruikt het blok opnieuw de
actuele gegevens en kan de gebruiker verder. Opslaan, Annuleren en expliciet Verwerpen sluiten
het blok zoals voorheen. Sluiten met onopgeslagen invoer loopt door de bestaande bevestiging.

### Regressiecontrole en zelfcontrole

`frontend/tests/document-reader.ts` breidt de bestaande Chromium-keten met fictieve API-data uit:

- Open Waarneming vastleggen onder "Aandacht nodig" en vul alle velden in. Laat hetzelfde
  herlaadpad als na een import een bruikbare combinatie met `attention: null` teruggeven.
  Het formulier behoudt alle zes velden; de regel verdwijnt correct uit de filteruitkomst.
- De browserwaarschuwing blijft actief. Toon naar Alles vraagt bevestiging; Blijven behoudt
  de invoer. Ook zonder kalender en combinatie blijft de invoer staan en staat Opslaan uit.
- Na terugkeer van de combinatie verstuurt Opslaan de oorspronkelijke document-ID, pagina,
  waarde, valuta, correctiebron en reden. Alleen het geslaagde API-antwoord sluit het blok.
- Een nieuwe opening begint leeg. Annuleren wist de wijzigingsmarkering. Als het gekozen
  boekjaar als optie verdwijnt, blijft de nieuwe invoer behouden onder de actuele filterstand;
  expliciet Verwerpen verwijdert haar en sluit het blok.

Zelfcontrole op de herstel-diff: alle verwijder- en vervangpaden nagelopen (lege filteruitkomst,
gewijzigde boekjaren en periodesleutels, ontbrekende combinatie, lege kalender, succesvolle en
mislukte herlezing, opslaan, annuleren, sluiten, Verwerpen en opnieuw openen). Twee punten
meegenomen: de eenheid omvat het behouden blok en Sluiten blijft bereikbaar buiten het filter.
De bestaande controles voor bronidentiteit, een nieuwer boekjaar, mislukte herlezingen en
hetzelfde formulier opnieuw openen na Verwerpen blijven onderdeel van de geslaagde browserketen.
De kalendercomponent en haar bevestigingspad blijven ongewijzigd gemonteerd. Zonder open blok
blijft bij de eerste lezing het nieuwste boekjaar de standaard.

### Bewijs

| Commando | Versie | Exit | Log / beslissende uitvoer |
|---|---|---|---|
| `sh scripts/verify-browser.sh` | `6ac5098`, test vóór herstel | 1, verwacht | `artifacts/verify-browser-20261114T220431Z.log`: `document-reader.ts:304`, Reden "Bewaren na import" niet gevonden na de succesvolle herlezing |
| `pnpm exec tsc --noEmit` en `pnpm exec eslint src/components/security-confirmation.tsx tests/document-reader.ts` vanuit `frontend/` | `08497b8` | 0 | console, geen fouten |
| `sh scripts/verify-select.sh 2a4c190750401270e2e6bdd8ffbb4711d972dc96` | `08497b8` | 0 | selecteert `check.sh`, `verify-f2.1.sh` en `verify-browser.sh` |
| `sh scripts/verify-f2.1.sh` | `08497b8`, schone werkboom bij start en einde | 0 | `artifacts/verify-f2.1-20261114T220817Z.log`: `F2.1 VERIFICATIE GESLAAGD` |
| `sh scripts/verify-browser.sh` | `08497b8`, schone werkboom bij start en einde | 0 | `artifacts/verify-browser-20261114T220817Z.log`: `1 passed (56.7s)` en `BROWSER VERIFICATIE GESLAAGD` |

Beide wegwerpprojecten zijn door de scripts opgeruimd; hun logs melden geen achtergebleven
containers, volumes, netwerken of images. Er is geen wijziging aan spec, bronregel, backend,
API of database en geen nieuwe dependency. `project/aimm_todo.md` blijft in de lus onaangeraakt.

Open voor de server: `sh scripts/check.sh` en de acceptatiefase, inclusief de droge live-proef
en de eigenaarstest met openbare bronnen. De bouwer heeft conform `testing.md` geen
acceptatieomgeving of live-script gestart. Deze regressie gebruikt fictieve API-antwoorden;
de echte ESEF-import zelf is hiermee niet opnieuw bewezen. De onafhankelijke review volgt in
een andere sessie.

## Acht tests buiten de kern geschrapt (17 november 2026)

Opdracht van Erwin in deze chat: verwijder de acht expliciet genoemde tests voor
zoekkwaliteit en zichtbare uitvoer, en ruim ongebruikte helpers en fixtures op.
Branch: `refactor/schrap-niet-kern-tests`; eigen worktree 215, project 36.
Basis: `4f0c517101e3cf7e5752060c8172288417a45f27`.
Codecommit: `22011fd54be2f96dad3b7f9cf5719a7574a782dd`.

- `backend/tests/test_passage_search_integration.py`: zes genoemde tests verwijderd,
  plus de ongebruikte helpers `_fragment` en `_marked` en import `ExtractedText`.
- `backend/tests/test_rapporten_zoeken_integration.py`: de genoemde test over kandidaten
  op wacht na een mislukte zoekrun verwijderd. De andere tests gebruiken alle helpers
  en fixtures nog.
- `backend/tests/test_html_text.py`: de genoemde test over titel en publicatiedatum
  verwijderd, met de ongebruikte import `date`.
- De moduleteksten beschrijven de resterende tests. Alle resterende functies zijn
  inhoudelijk ongewijzigd; geen productiecode, dependencies of gedeelde fixtures gewijzigd.

De reden en afbakening volgen Erwins opdracht en
[Alleen de kern testen](../.claude/rules/testing.md#alleen-de-kern-testen).
De bronvergelijking bevestigt precies acht verwijderde tests en twee verwijderde
helpers; `artifacts/testreductie-scope.log`, exit 0. Alle fixtures blijven nodig.
Zelfcontrole: geen aanvullende punten; de resterende functies zijn met de basis
vergeleken, imports en verwijzingen zijn nagegaan en de diff is gecontroleerd.

### Uitvoering en afronding op de branch

`sh scripts/verify-select.sh main` selecteert uitsluitend de twee controles hieronder.
Ze draaiden elk eenmaal op codecommit `22011fd`, met een schone werkboom.

| Commando | Exit | Uitkomst | Log onder `artifacts/` |
|---|---:|---|---|
| `sh scripts/check.sh` | 0 | Laag 1 geslaagd; 431 tests zonder database geslaagd | `check-testreductie.log`, status in `check-testreductie.result` |
| `docker compose run --build --rm test` | 0 | 143 integratietests geslaagd op de eigen testdatabase | `integration-testreductie.log`, status in `integration-testreductie.result` |

Ten opzichte van de basis zijn er één test zonder database en zeven integratietests
minder. Geen nieuwe tests toegevoegd. Geen andere verify-scripts, browserproeven of
live-proeven uitgevoerd. De controle van het mergeresultaat en CI volgen bij merge;
de branchcontroles worden bij afronding niet herhaald na uitsluitend Markdown.

Finalize Changes: de opdracht is uitgevoerd, de geselecteerde controles zijn groen,
verslag en todo zijn bijgewerkt; de vervolgcommit bevat alleen Markdown. De chat is
volgens `worktree/list` de maker van deze worktree. De mergecontrole met
`git merge-tree --write-tree main HEAD` slaagde; `main` en `origin/main` wezen bij
de controle beide naar de basis.

Open: een onafhankelijke review uit een andere sessie. De bouwer heeft geen eigen
reviewoordeel afgegeven. `/merge-deploy` vereist dit bewijs in stap 1.4 en stopt
daarom vóór de wissel naar main, merge, push of deploy. Na ontvangst van de review
kan de al geautoriseerde merge en deploy doorgaan; geldig testbewijs blijft behouden.

### Triage van de onafhankelijke review

**Review:** Claude Code/claude-opus-5-5, PASS t/m
`25cffbf94360aa267284b6021522e809b9331a02`; actuele HEAD vóór triage dezelfde SHA.
Scope: `4f0c517101e3cf7e5752060c8172288417a45f27..25cffbf94360aa267284b6021522e809b9331a02`.
Bron: de externe review die Erwin in deze chat aanleverde.

**Punten:** 0 herstelpunten | **Afgewezen:** 0 | **Geldig:** 0 herstelpunten |
**Informatie:** 4 feitelijke kanttekeningen. **Status: GEEN HERSTEL.**

Alle kanttekeningen zijn geldig als feitelijke informatie, zonder herstelvoorstel.
Er is geen defect of nieuw ontbrekend bewijs vastgesteld. De classificatie is
afgerond vóór het bijwerken van dit verslag; er is geen code gewijzigd.

| Punt | Classificatie | Toets aan opdracht, code en afspraken |
|---|---|---|
| De reviewer zag de oorspronkelijke lijst niet | Geldig, informatie | De bouwer heeft die opdracht wel: de acht genoemde namen komen exact overeen met de verwijderingen in `artifacts/testreductie-scope.log`. Er ontbreekt geen uitvoeringsbewijs. |
| Passagevervanging blijft gedekt | Geldig, informatie | `test_document_text_integration.py` bevat herstart en vervanging vanaf regel 190, rollback bij gedeeltelijke writes vanaf regel 387 en behoud tegenover nieuwere runs vanaf regel 441. Geen aanvullende test nodig. |
| De omzetting van wacht naar overgeslagen heeft geen eigen test meer | Geldig, informatie | `Evidence.finish_report_search` voert die omzetting nog uit. De tests vanaf regels 217, 234 en 256 in `test_rapporten_zoeken_integration.py` bewaken de effecten op documenten en ingehaalde runs. De verwijderde statustest stond expliciet in de opdracht; geen herstel nodig. |
| Moduleteksten en overgebleven helpers kloppen | Geldig, informatie | `_NOW` en `use_cases` worden gebruikt bij de extractiestart; `_REPORT` in de proef zonder netwerk of writes. Imports en fixtures blijven nodig; Laag 1 is groen. |

De eerdere blokkade wegens ontbrekende review is hiermee opgelost. De twee bestaande
resultaatbestanden bevatten `exit=0`. Sinds codecommit `22011fd` is uitsluitend Markdown
gewijzigd; 431 tests zonder database en 143 integratietests blijven geldig. Geen nieuwe
test-, verify- of liverun gestart bij triage of afronding.
Finalize Changes is bijgewerkt met de review en triage; de al geautoriseerde volgende
stap is merge, push, CI, deploy en het opruimen van de eigen worktree via `/merge-deploy`.

### Letterlijke externe review

```markdown
### Review refactor/schrap-niet-kern-tests (Claude Code/claude-opus-5-5)

PASS (t/m `25cffbf`; scope `4f0c517101e3cf7e5752060c8172288417a45f27..25cffbf94360aa267284b6021522e809b9331a02`).

**Kanttekeningen**

- Ik heb de oorspronkelijke opdracht met de acht genoemde tests niet kunnen zien, omdat die in een andere chat stond. Ik heb daarom de inhoud getoetst, niet of de lijst precies klopt. De acht geschrapte tests bewaken zoekkwaliteit (stammen, stopwoorden, woordgroepen), opmaak van fragmenten, het afleiden van titel en publicatiedatum, en de status van kandidaten na een mislukte zoekrun. Dat valt onder presentatie of ligt op de grens van de kern uit [testing.md](.claude/rules/testing.md#alleen-de-kern-testen).

- Na het schrappen van `test_een_nieuwe_extractie_vervangt_de_doorzoekbare_tekst` blijft het vervangen van passages gedekt. Dat gebeurt in [test_document_text_integration.py:190](backend/tests/test_document_text_integration.py:190) (`test_restarting_replaces_the_earlier_outcome_also_after_a_failure`), [:387](backend/tests/test_document_text_integration.py:387) en [:441](backend/tests/test_document_text_integration.py:441). Er blijft dus geen ongedekte kans op dataverlies of verouderde gegevens over.

- Na het schrappen van `test_een_mislukte_zoekrun_laat_geen_kandidaat_op_wacht` test niets meer rechtstreeks de omzetting van `wacht` naar `overgeslagen` in `finish_report_search` ([api.py:2373](backend/src/aimm/evidence/api.py:2373)). Wel getest blijven: de mislukte zoekbeurt zonder document ([test_rapporten_zoeken_integration.py:217](backend/tests/test_rapporten_zoeken_integration.py:217)) en de ingehaalde zoekrun ([:234](backend/tests/test_rapporten_zoeken_integration.py:234), [:256](backend/tests/test_rapporten_zoeken_integration.py:256)). Het gaat om een status die je ziet, niet om dataverlies. Daarom is dit geen bevinding.

- De beschrijvingen bovenaan de drie testmodules kloppen met de tests die overblijven. `_REPORT`, `_NOW` en `use_cases` worden nog gebruikt ([test_passage_search_integration.py:89](backend/tests/test_passage_search_integration.py:89), [:182](backend/tests/test_passage_search_integration.py:182)).

**Open vóór merge**

- Er zijn geen open punten in de code. `check.sh` (exit 0, `artifacts/check-testreductie.log`) en `docker compose run --build --rm test` (exit 0, 143 integratietests, `artifacts/integration-testreductie.log`) zijn vastgelegd op codecommit `22011fd`. Beide `.result`-bestanden bevatten `exit=0`. De eindcommit `25cffbf` wijzigt alleen Markdown (verslag en todo). Er zijn geen ongecommitte wijzigingen.

**Gecontroleerd**

- Juistheid: overgebleven imports, helpers en fixtures, en of de module-docstrings nog kloppen.

- Tests: de geschrapte tests getoetst aan het kernbeleid en gekeken of de dekking van de kern elders blijft, voor passagevervanging, ingehaalde of mislukte zoekruns en `published_on` in `test_document_url_integration.py`.

- Omvang: geen productiecode, dependencies of gedeelde fixtures gewijzigd.

- Bewijs van de bouwer: vastgelegd in het verslag.

- Hergebruik: niet van toepassing, want er is niets toegevoegd.
```


## Verify-versnelling (Codex, 17 november 2026)

Het [featureverslag](../.ai/features/.archive/verify-versnelling/implementation/report.md) bevat
het bouwbewijs, de letterlijke review van Claude Code / claude-opus-5-5, de triage en
het herstelbewijs. Dat verslag blijft de bron; dit projectverslag verwijst ernaar.
Beide specificatiebesluiten zijn verwerkt na Erwins keuze "Beide corrigeren".
Afgerond op de branch na de expliciete opdracht van Erwin om dit in deze chat te doen.
De selectorcorrectie staat in `fb6d4ab`; alleen documentatie en instructies volgen.
Bestaand bewijs hergebruikt: `sh scripts/check.sh`, exit 0
(`artifacts/check-verify-versnelling-r2.log`); `sh scripts/verify-release.sh`, exit 0
op `176c486` (`artifacts/verify-release-20261117T172748Z.log`). De releasecode is
sindsdien ongewijzigd. Selectieproeven, integratie- en livebewijs staan in het
featureverslag. Geen tests herhaald bij afronding. Eigenaarakkoord, merge en deploy open.

## Merge en deploy verify-versnelling (Claude, 17 november 2026)

`/merge-deploy feature/verify-versnelling`, met `scripts/release.sh` in de PromptManager-runner
(`promptmanager-pma_queue-1`, als `appuser`). Op de host faalde `check.sh` eerst omdat `uv`
ontbreekt; de release maakte de merge toen zelf ongedaan.

| Stap | Resultaat | Bewijs |
|---|---|---|
| Merge | `26138fa`; `main` had sinds de merge-base alleen `*.md` gewijzigd | `git log -1` |
| Laag 1 | exit 0, `LAAG 1 GESLAAGD` | `artifacts/release-20261117T190221Z.log` |
| Push | `main` = `origin/main` = `26138fa` | `git rev-parse main origin/main` |
| Deploy | exit 0, `DEPLOY GESLAAGD: aimm-dev op 26138fa`, readiness `200 {"status":"ready"}` | `artifacts/deploy-20261117T190535Z.log`; back-up `/srv/aimm-backups/aimm-20261117T190540Z-manual.dump` |
| Schema | De merge bevat geen migratie | `git diff --name-only a899631 26138fa -- backend/migrations` leeg |

De spec staat nu in `.ai/features/.archive/verify-versnelling/`. Tegelijk is `/merge-deploy`
teruggebracht tot `release.sh`, verslag en opruimen.

## Merge en deploy testreductie (Claude, 17 november 2026)

`/merge-deploy refactor/schrap-niet-kern-tests`. De branch is eerst bijgewerkt met `main`
(`3874eec`; conflicten alleen in verslag en todo, beide kanten behouden).

| Stap | Resultaat | Bewijs |
|---|---|---|
| Integratiesuite na bijwerken | exit 0, 143 geslaagd op `3874eec` | `artifacts/integration-na-update.log` (runworktree) |
| `verify-release.sh` (geselecteerd door commentaar in `release.sh`) | exit 0 | `artifacts/verify-release-20261117T192424Z.log` (runworktree) |
| Merge, laag 1, push | `ff6a799`, `LAAG 1 GESLAAGD`, `main` = `origin/main` | `artifacts/release-20261117T193059Z.log` |
| Deploy | `DEPLOY GESLAAGD: aimm-dev op ff6a799`, readiness `200` | `artifacts/deploy-20261117T193542Z.log`; back-up `/srv/aimm-backups/aimm-20261117T193548Z-manual.dump` |
| Schema | Geen migratie in de merge | `git diff --name-only 07862b2 ff6a799 -- backend/migrations` leeg |

## Tweede ronde: veertien tests buiten unieke kernbewaking geschrapt (17 november 2026)

Uitvoering van [de opdracht](opdrachten/schrap-niet-kern-tests-2.md), vanaf
`863325c` op branch `refactor/schrap-niet-kern-tests-2`, in de via PromptManager
aangemaakte worktree 216 (project 36). Codecommit:
`d52ba759cb80e67602aacb3489d2acfe22b79fc8`.
Alle negentien genoemde tests zijn vóór wijziging volledig gelezen en vergeleken met
andere dekking, volgens [Alleen de kern testen](../.claude/rules/testing.md#alleen-de-kern-testen).
Veertien testfuncties geschrapt; vijf ongewijzigd behouden, zonder splitsing.

### Geschrapt

Alle bestandspaden in de tabellen hieronder zijn relatief aan `backend/tests/`.

| Bestand | Test | Reden |
|---|---|---|
| `test_reporting_identity.py` | `test_the_one_candidate_with_both_checks_is_on_top_and_preselected` | Rangorde en voorselectie van zoekkandidaten; geen bevestigde bron of write. De integratietest `test_search_preselects_and_stores_nothing` bewaakt bovendien het uitblijven van opslag. |
| `test_reporting_identity.py` | `test_deviations_give_a_notice_and_no_preselection` | Meldingen en voorselectie; geen unieke kernregel. |
| `test_reporting_identity.py` | `test_an_isin_hit_is_a_candidate_when_the_name_finds_nothing` | Zoekkwaliteit van het identiteitsvoorstel; bevestigen en opslaan blijven apart getest. |
| `test_reporting_identity.py` | `test_name_and_isin_hits_are_merged_once_per_lei` | Ontdubbelen van een kandidatenlijst, zonder opgeslagen effecten. |
| `test_reporting_identity.py` | `test_a_lapsed_registration_is_marked_as_not_active` | Statusweergave in de kandidatenlijst; geen bronbevestiging. |
| `test_rapporten_zoeken.py` | `test_ma5_nooit_gezochte_perioden_eerst_daarna_het_langst_geleden_gezocht` | Rangorde en begrenzing van zoekperioden. |
| `test_note_search_integration.py` | `test_titel_opmaak_bronverwijzing_en_dossiergrens` | Zoekkwaliteit en filtering van treffers; geen sleutel-, cookie- of Origincontrole. Netwerkbewaking blijft in dezelfde module. |
| `test_passage_search_integration.py` | `test_alleen_gereed_bij_dit_effect_telt_en_ingetrokken_wel` | Filtering en intrekkingsweergave van zoektreffers. Opslag, extractievervanging en dossiergrenzen bij documentinhoud blijven apart getest. |
| `test_passage_search_integration.py` | `test_alleen_de_eerste_100000_tekens_zijn_doorzoekbaar` | Zoeklimiet; volledige extractie en behoud van passages blijven gedekt door `test_document_text_integration.py`. |
| `test_document_rules.py` | `test_accepted_types_include_parameters_and_the_exact_limit` | Mediatypeparameters en de geconfigureerde uploadgrens; weigering zonder achtergebleven data blijft getest. |
| `test_note_content.py` | `test_nesting_tot_en_met_20_niveaus_is_geldig` | Geldige configuratiegrens; ongeldige inhoud en opgeslagen notitie-inhoud blijven getest. |
| `test_document_url_integration.py` | `test_content_of_a_withdrawn_document_returns_it_with_its_withdrawal` | Intrekkingsbehoud bij dezelfde inhoud blijft gedekt door `test_document_met_een_ingetrokken_waarneming_wordt_ingetrokken_en_niet_gewist` in `test_waarneming_integration.py`. Upload en URL delen `_store_document`; ontdubbeling en toevoegen van URL-herkomst blijven in de URL-suite getest. |
| `test_document_delete_integration.py` | `test_the_same_file_can_be_added_again_as_a_new_document` | Triviaal opnieuw aanmaken na verwijderen; correcte opslag, wissen, gedeelde bestanden en gelijktijdig toevoegen blijven afzonderlijk getest. |
| `test_nulkwartalen.py` | `test_het_overzicht_toont_een_afgeleide_nul_als_bruikbaar_zonder_bronwaarde` | Dezelfde kernregel is al gedekt door `test_kwartalen_bevestigen_en_tellen_via_de_jaarsom` in `test_kwartalen_integration.py`: Q1 en Q4 zijn afgeleid en bruikbaar, met nul en bronnen in het snapshot. De pure nulkwartaalregels blijven eveneens staan. |

### Behouden met unieke kerneigenschap

| Bestand | Test | Kerneigenschap die anders ongedekt blijft |
|---|---|---|
| `test_rapporten_zoeken.py` | `test_ma3_de_eerste_pagina_noemt_de_onderneming_zonder_rechtsvorm` | Bronregel: dezelfde onderneming herkennen ondanks rechtsvorm, hoofdletters en witruimte, zonder een andere of onvolledige naam te accepteren. De integratietest met een concurrent bewaakt alleen het weigeren van een verkeerde onderneming, niet deze normalisatie. |
| `test_note_search_integration.py` | `test_stopwoord_vindt_niets_en_zoeken_wijzigt_niets` | Gegevensbehoud: gewone zoekrequests laten titel, inhoud, revisie en `updated_at` van alle notities exact gelijk. De herbouwtest bewaakt een ander pad; de overige zoektest vergelijkt deze opgeslagen velden niet. |
| `test_notes_integration.py` | `test_een_notitie_hoort_bij_een_effect` | Bescherming tegen overschrijven via het verkeerde effect: een PUT met een vreemde effect-ID en een geldige notitierevisie wordt geweigerd. De andere test over een vreemd effect bewaakt DELETE, niet PUT; deze test blijft als geheel staan. |
| `test_documents_integration.py` | `test_correcting_the_source_changes_only_source_type_and_description` | Gegevensbehoud bij broncorrectie: bytes, hash, identiteit en overige vaste metadata blijven gelijk, ook na opnieuw uploaden; een poging om de hash mee te wijzigen wordt geweigerd. Geen andere test doorloopt deze correctieroute. |
| `test_bevestiging_http_integration.py` | `test_bewijs_van_een_ander_effect_van_de_onderneming_is_zichtbaar` | Bronregel: documentbewijs telt voor de hele onderneming, ook bij een ander effect van diezelfde onderneming, met behoud van de vindplaats en het oorspronkelijke effect. Geen andere test maakt voor deze bevestiging twee effecten van dezelfde onderneming. |

### Opruiming en zelfcontrole

Verwijderd: `_quarters` in `test_rapporten_zoeken.py`, `_word` en
`_boundary_passage` in `test_passage_search_integration.py`, de ongebruikte constante
`_NOW` en de hierdoor ongebruikte imports. De betrokken moduleteksten zijn aangepast.
Alle resterende helpers en fixtures blijven gebruikt, ook `FakeServices`, `EIGHT` en
`gleif_record` vanuit de identiteits- en ESEF-integratietests; `_nested` blijft nodig
voor het ongeldige geval met 21 niveaus. Geen gedeelde fixture verwijderd.

De scopevergelijking in `artifacts/testreductie-2-scope.log` bevestigt exact veertien
verwijderde doeltests en drie helpers. Alle overige functies, klassen, decorators en
fixtures zijn via hun AST gelijk aan de basis; verwijzingen naar de geschrapte
testnamen zijn in backendcode afwezig. Alleen de negen hierboven genoemde
testbestanden met verwijderingen en dit verslag wijzigen. Productiecode, andere tests,
verify-scripts en todo blijven conform de expliciete scope onaangeraakt.

Zelfcontrole: geen aanvullende punten (Correct, Consistent, Compleet, DRY, YAGNI,
KISS); scopevergelijking, resterende dekking, imports, verwijzingen en diff gecontroleerd.

### Controles en uitvoeringsbewijs

`sh scripts/verify-select.sh main` selecteerde op codecommit `d52ba75` uitsluitend
`sh scripts/check.sh` en `docker compose run --build --rm test` (exit 0,
`artifacts/verify-select-testreductie-2.log`). Beide controles zijn elk eenmaal,
tegelijk en na die codecommit gestart, met een schone werkboom. Bij Compose is eerst
`unset COMPOSE_PROJECT_NAME` uitgevoerd; de build en database gebruiken het eigen
project `pm36-wt216-d8a9dd`, bepaald door de worktree-`.env`.

| Commando vanuit de worktree-root | Exit | Beslissende uitvoer | Log |
|---|---:|---|---|
| `sh scripts/check.sh` | 0 | `420 passed, 138 deselected`; `LAAG 1 GESLAAGD` | `artifacts/check-testreductie-2.log` |
| `unset COMPOSE_PROJECT_NAME; docker compose run --build --rm test` | 0 | `138 passed, 420 deselected in 174.79s` | `artifacts/integration-testreductie-2.log` |

Ten opzichte van de basis: elf testgevallen zonder database en vijf integratietests
minder (veertien functies; de verwijderde afwijkingentest had drie parametersets).
Geen nieuwe tests toegevoegd en geen andere controles geselecteerd of uitgevoerd.

De formatter- en opruimcommando's draaiden vóór de codecommit, vanuit `backend/`,
met uitsluitend de negen gewijzigde testbestanden als argumenten:
`uv run --locked ruff format tests/test_document_delete_integration.py tests/test_document_rules.py tests/test_document_url_integration.py tests/test_note_content.py tests/test_note_search_integration.py tests/test_nulkwartalen.py tests/test_passage_search_integration.py tests/test_rapporten_zoeken.py tests/test_reporting_identity.py` (exit 0,
`artifacts/format-testreductie-2.log`, negen bestanden ongewijzigd) en
`uv run --locked ruff check --fix tests/test_document_delete_integration.py tests/test_document_rules.py tests/test_document_url_integration.py tests/test_note_content.py tests/test_note_search_integration.py tests/test_nulkwartalen.py tests/test_passage_search_integration.py tests/test_rapporten_zoeken.py tests/test_reporting_identity.py` (exit 0,
`artifacts/lint-fix-testreductie-2.log`, `All checks passed!`). Geen frontend gewijzigd.
De scopecontrole was `backend/.venv/bin/python artifacts/testreductie-2-scope.py`
(exit 0, `artifacts/testreductie-2-scope.log`). Bij deze commando's en de geselecteerde
controles staat de exitstatus ook in het gelijknamige `.result`-bestand.

`git diff --check` gaf exit 0 (`artifacts/testreductie-2-diff-check.log`).
`git diff --exit-code d52ba75 -- . ':(exclude,glob)**/*.md'` gaf exit 0
(`artifacts/testreductie-2-source-stable.log`): de geteste bron is ongewijzigd.
De twee nieuwe Markdown-links, inclusief het anker naar het kernbeleid, zijn geldig
(`artifacts/testreductie-2-links.log`, exit 0).

Alleen dit Markdown-verslag volgt na de codecommit; het testbewijs wordt daarom niet
herhaald. Geen browser- of live-proeven gestart. Open: onafhankelijke review via
`/review-changes` in een andere sessie; de bouwer stopt hier vóór review en afronding.

### Triage van de onafhankelijke review van de tweede testreductie

**Review:** claude/claude-opus-5-5, PASS t/m `b12cb10`; scope `863325c..b12cb10`.
Actuele HEAD vóór triage: `b12cb10`. Bron: de externe review die Erwin in deze chat
heeft aangeleverd.

**Geldig:** 0 herstelpunten (kritiek 0, hoog 0, middel 0, laag 0) |
**Afgewezen:** 0 | **Geldige informatie:** 8 punten. **Status: GEEN HERSTEL.**

De classificatie hieronder is afgerond vóór het wijzigen van dit verslag. De review
bevat geen defecten of herstelvoorstellen; de feitelijke bevestigingen zijn elk aan
broncode, opdracht, Git-diff of bestaand uitvoeringsbewijs getoetst.

| Punt | Classificatie | Bewijs en gevolg |
|---|---|---|
| Afbakening | Geldig, informatie | `git diff --name-only 863325c HEAD` noemt alleen negen testbestanden en dit verslag. Geen productiecode, andere tests of verify-scripts gewijzigd. |
| Telling en behoudredenen | Geldig, informatie | De negentien namen uit de opdracht leveren veertien afwezige en vijf aanwezige functies op. De vijf behouden functies hebben elk een eigen reden in de bovenstaande tabel. |
| Opruiming | Geldig, informatie | `_quarters`, `_word`, `_boundary_passage` en `_NOW` zijn afwezig in de betrokken bestanden; de resterende lokale helpers worden gebruikt. Het bestaande ruff-bewijs bewaakt ongebruikte imports. |
| Nulkwartalen | Geldig, informatie | `backend/tests/test_kwartalen_integration.py:83`, met de assertions vanaf regel 146, bewaakt Q1 en Q4 als afgeleid en bruikbaar, en de nulwaarden en bronnen in het snapshot. Geen ontbrekende kernregel. |
| Intrekkingsbehoud | Geldig, informatie | `backend/tests/test_waarneming_integration.py:419` bewaakt dezelfde document-ID en `withdrawn_at` bij opnieuw toevoegen. Upload en URL gebruiken `_store_document` (`backend/src/aimm/application/use_cases.py:636`); de URL-suite bewaakt nog ontdubbeling en herkomst. |
| Hetzelfde bestand na wissen opnieuw toevoegen | Geldig, informatie | `LocalDocumentFiles.store` (`backend/src/aimm/evidence/adapters/files.py:36`, schrijven vanaf regel 47) schrijft als het bestand ontbreekt. `test_document_delete_integration.py:111`, `:133` en `:303` bewaken wissen, gedeelde bestanden en gelijktijdig toevoegen. De geschrapte proef voegt geen unieke kernregel toe. |
| Testbewijs en verschillen in aantallen | Geldig, informatie | Beide `.result`-bestanden bevatten `exit=0`; de logs melden 420 respectievelijk 138 geslaagde tests. Sinds `d52ba75` veranderde alleen Markdown. De eerder vastgelegde afname van elf plus vijf testgevallen past bij de verwijderde functies en parametersets. |
| Geen open herstelpunten; afronden vóór merge | Geldig, informatie | De review noemt geen bevindingen. De volgorde `/finalize-changes` en daarna, op opdracht van Erwin, `/merge-deploy` volgt `workflow.md`, Ontwikkelcyclus. |

Mechanische broncontrole: `backend/.venv/bin/python artifacts/triage-testreductie-2-inspect.py`,
exit 0, `artifacts/triage-testreductie-2-inspect.log`; status ook in het gelijknamige
`.result`-bestand. De uitvoer bevestigt `19 = 14 + 5`, precies negen testbestanden plus
het verslag, de opruiming en ongewijzigde bron sinds `d52ba75`.
De dekking en de opslagroute zijn daarnaast rechtstreeks in de genoemde bronbestanden gelezen.

Geen codeherstel, nieuw todo-punt of wijziging van afspraken nodig. Alleen dit verslag
is aangevuld. Daarom geen nieuwe selectie, tests, formatter- of verify-runs:
`testing.md`, Welke controles, behoudt het bestaande bewijs bij uitsluitend Markdown.
`sh scripts/check.sh` blijft exit 0 (`artifacts/check-testreductie-2.log`);
`docker compose run --build --rm test` blijft exit 0
(`artifacts/integration-testreductie-2.log`). Dit zijn de eerdere runs op `d52ba75`.

Zelfcontrole: geen; alle reviewpunten zijn geclassificeerd, de letterlijke review is
opgenomen en de wijziging blijft beperkt tot dit verslag. Geen nieuwe Markdown-links.
`git diff --check`: exit 0, `artifacts/triage-testreductie-2-diff-check.log`.
De eerder openstaande onafhankelijke review is hiermee verwerkt. De volgende stap is
`/finalize-changes`; afronding, merge en deploy zijn in deze triage niet uitgevoerd.

### Letterlijke externe review van de tweede testreductie

```markdown
### Review refactor/schrap-niet-kern-tests-2 (claude/claude-opus-5-5)

PASS (t/m `b12cb10`; scope `863325c..b12cb10`).

Ik heb geen bevindingen. De wijziging past bij de opdracht in `project/opdrachten/schrap-niet-kern-tests-2.md`:

- **Afbakening.** De branch wijzigt alleen de negen testbestanden met schrappingen en het implementatieverslag. Productiecode, andere tests en verify-scripts blijven ongewijzigd.

- **Telling.** De veertien geschrapte en vijf behouden tests komen samen precies uit op de negentien tests uit de opdracht. De vijf behouden tests staan nog in hun bestand en hebben elk één regel met een reden in het verslag.

- **Opruiming.** `_quarters`, `_word`, `_boundary_passage`, `_NOW` en de bijbehorende imports zijn weg. Een grep vond in de negen bestanden geen helper of constante meer die alleen nog gedefinieerd is.

- **Dekkingsclaims.** Ik heb ze in de bron nagelezen:

- `test_kwartalen_bevestigen_en_tellen_via_de_jaarsom` controleert dat Q1 en Q4 afgeleid en bruikbaar zijn. Ook controleert hij de waarde `0` en de bronnen in het snapshot. Daarmee is de geschrapte nulkwartaaltest gedekt.

- `test_document_met_een_ingetrokken_waarneming_wordt_ingetrokken_en_niet_gewist` controleert dat een document met dezelfde inhoud opnieuw toevoegen het ingetrokken document teruggeeft, met behoud van `withdrawn_at`. Upload en URL lopen allebei via `_store_document` (`backend/src/aimm/application/use_cases.py:636`).

- De geschrapte test "hetzelfde bestand opnieuw toevoegen" bewaakte geen unieke kernregel. `LocalDocumentFiles.store` schrijft een ontbrekend bestand altijd opnieuw weg (`backend/src/aimm/evidence/adapters/files.py:47`). Wissen, gedeelde bestanden en gelijktijdig toevoegen hebben elk een eigen test.

- **Bewijs.** Het verslag noemt voor `check.sh` exit 0 (`420 passed`) en voor de integratiesuite exit 0 (`138 passed`), allebei op codecommit `d52ba75`. Na die commit veranderde alleen Markdown, dus dit bewijs geldt ook voor de eindstand. De verschillen in testaantallen tegenover de basis (11 zonder database, 5 integratietests) kloppen met de schrappingen.

Volgens het reviewcontract heb ik zelf geen controles gedraaid en geen bestanden gewijzigd.

**Open vóór merge**

- Geen. De volgende stap is `/finalize-changes` en daarna `/merge-deploy` in de sessie van de bouwer.
```

### Finalize Changes van de tweede testreductie

Afgerond op `refactor/schrap-niet-kern-tests-2`, vanaf `b50b89d`.
De eindtoestand uit de opdracht is gehaald: alle negentien tests beoordeeld,
veertien verwijderd en vijf ongewijzigd behouden met hun unieke kerneigenschap.
Opruiming en ongewijzigde overige functies zijn vastgelegd in het scopebewijs;
de onafhankelijke review is PASS en de triage bevat geen herstelpunten.
De wijzigingsset bevat geen geheimen, `.env` of ruwe leveranciersdata.

`sh scripts/verify-select.sh main` gaf exit 0
(`artifacts/finalize-testreductie-2-select.log`) en selecteerde dezelfde twee controles.
Het bestaande bewijs op codecommit `d52ba75` dekt die volledig:

| Controle | Exit | Bestaand bewijs |
|---|---:|---|
| `sh scripts/check.sh` | 0 | 420 geslaagd; `artifacts/check-testreductie-2.log` en `.result` |
| `unset COMPOSE_PROJECT_NAME; docker compose run --build --rm test` | 0 | 138 geslaagd; `artifacts/integration-testreductie-2.log` en `.result` |

`git diff --exit-code d52ba75 HEAD -- . ':(exclude,glob)**/*.md'` gaf exit 0
(`artifacts/finalize-testreductie-2-source.log`): sinds de codecommit veranderde
uitsluitend Markdown. Geen ontbrekende controle; geen tests of verify-runs herhaald.
De twee nieuwe todo-links zijn gecontroleerd (exit 0,
`artifacts/finalize-testreductie-2-links.log`); `git diff --check` gaf exit 0
(`artifacts/finalize-testreductie-2-diff-check.log`).

De todo bevat nu de afgeronde bouwtaak en een verwijzing naar dit bewijs.
Deze afrondingscommit bevat alleen verslag en todo. Zelfcontrole: geen.
Open voor Erwin: `/merge-deploy refactor/schrap-niet-kern-tests-2`.
Merge, push, deploy en opruimen zijn nog niet uitgevoerd.

## Merge en deploy tweede testreductie (17 november 2026)

`sh scripts/release.sh refactor/schrap-niet-kern-tests-2`, vanuit de hoofdmap in de
PromptManager-runner, met vooraf `unset COMPOSE_PROJECT_NAME`.
Mergecommit: `d327e6bacb850d9f5f851baec6713fa1861694fb`.

| Uitvoering | Exit | Bewijs |
|---|---:|---|
| Eerste release: merge en laag 1 | 1 | `artifacts/release-20261117T200905Z.log`: laag 1 geslaagd met 420 tests; gestopt na de push omdat `main` tijdens de release veranderde. |
| Onderzoek van de onderbreking | 0 | `artifacts/release-testreductie-2-diagnose.log`: documentatiecommits en pushes op dezelfde hoofdmap vielen tussen push en eindcontrole. De merge was al gepusht; daarna waren lokaal `main` en GitHub gelijk op `89732ea`. |
| Hervatte release | 0 | `artifacts/release-20261117T202316Z.log`: bestaande merge herkend, geen nieuwe merge of testrun; `RELEASE GESLAAGD`. |
| Deploy met verplichte back-up | 0 | `artifacts/deploy-20261117T202635Z.log`: `200 {"status":"ready"}`; alle vier diensten draaien. |

De succesregel luidt:

```text
DEPLOY GESLAAGD: aimm-dev op 89732ea; back-up: /srv/aimm-backups/aimm-20261117T202640Z-manual.dump (hostpad van de Docker Engine)
```

De merge bevat geen migratie (`git diff --name-only d327e6b^1 d327e6b -- backend/migrations`,
exit 0, lege uitvoer). Sinds de gecontroleerde merge zijn alleen Markdown-bestanden
gewijzigd; het eerdere branchbewijs met 138 geslaagde integratietests blijft geldig.
Het volledige hervatte commando en zijn exitstatus staan ook in
`artifacts/merge-deploy-testreductie-2-hervat.log` en `.result`.

De todo is bijgewerkt. Deze DOC-commit op `main` legt alleen het resultaat vast en
wordt gepusht. Daarna volgt het opruimen van de eigen, schone en gemergede worktree
216 via PromptManager, inclusief het eigen Compose-project `pm36-wt216-d8a9dd` en
het bewaren van de artifacts door die tool. Geen nieuwe Markdown-links toegevoegd.
Zelfcontrole: geen; geen open herstel- of deploypunten.

## Merge en deploy release zonder blokkade door ongerelateerde wijzigingen (17 november 2026)

`sh scripts/release.sh fix/release-ongerelateerde-wijzigingen`, vanuit de hoofdmap in de
PromptManager-runner. Mergecommit: `2d67da0c0ec3038b51ba09d6a708cfb8c98a030b`.

| Uitvoering | Exit | Bewijs |
|---|---:|---|
| Eerste release | 1 | `artifacts/release-20261117T211230Z.log`: merge en laag 1 tot de frontend geslaagd; `RELEASE MISLUKT: afgebroken` doordat de agentrun na 3 min 49 s werd geannuleerd. De merge bleef lokaal staan, niets gepusht. |
| Hervatte release | 0 | `artifacts/release-20261117T213727Z.log`: bestaande merge herkend, laag 1 geslaagd, gepusht; `RELEASE GESLAAGD`. |
| Deploy met verplichte back-up | 0 | `artifacts/deploy-20261117T214021Z.log` |

De succesregel luidt:

```text
DEPLOY GESLAAGD: aimm-dev op 2d67da0; back-up: /srv/aimm-backups/aimm-20261117T214024Z-manual.dump (hostpad van de Docker Engine)
```

De afgebroken run liet `artifacts/.release-check.PCLgap` achter; die map is verplaatst naar
`/projects/aim/aimm-release-rest/`. De trage voorcontrole die de run lang stil liet lijken,
wordt aangepakt op `fix/release-versnelling`.

## Release versnellen (fix/release-versnelling, 17 november 2026)

Aanleiding: een release duurde ongeveer 5 minuten, waarvan ruim 2 minuten in de
padcontroles van `deploy.sh` en `release.sh`. Die liepen met `--untracked-files=all` in een
shell-lus langs elk bestand in `node_modules`, `.venv` en `artifacts/` (ruim 30.000 paden).
Git vat genegeerde en niet-gevolgde mappen nu samen; `check.sh` in de release krijgt een vaste
mypy-cache. Gemeten: `deploy.sh --check --require-backup` tegen de hoofdmap van 2 min 9 s naar
1,8 s (exit 0, zelfde uitkomst); mypy in een verse kopie met gedeelde cache van 33 s naar 3 s.

Bouw (`00c4b9b`): `sh scripts/check.sh`, `sh scripts/verify-deploy.sh` en
`sh scripts/verify-release.sh`, alle exit 0 (`artifacts/versnelling-*.log`,
`artifacts/verify-deploy-20261117T212712Z.log`, `artifacts/verify-release-20261117T212712Z.log`).

### Review

GPT-6 Codex, letterlijk:

> **FAIL** (t/m `3374cc3`; scope `c054ba2b1997a7b4ee73aa2a5601d7a06a273412..3374cc37d54a32bb99581dfcda20c240b1cbc7bf`).
>
> - scripts/deploy.sh:123 — **hoog** — Zonder expliciete `--untracked-files` bepaalt `status.showUntrackedFiles` welke bestanden zichtbaar zijn. Bij instelling `no` mist de voorcontrole ongevolgde bestanden, bijvoorbeeld onder `backend/src/`, terwijl Docker die wel kopieert. Daarmee kan ongecommitte code worden gedeployd. Ook `release.sh:180` heeft deze afhankelijkheid. Herstel: zet bij beide aanroepen expliciet `--untracked-files=normal`; dat behoudt de versnelling. `[ZEKER]`
> - scripts/release.sh:180 — **middel** — Een samengevatte map wordt behandeld alsof ieder bestand daaronder lokaal gewijzigd is. Bijvoorbeeld: lokaal staat alleen `.ai/features/nieuw/notities.md`, terwijl de branch `.ai/features/nieuw/spec.md` toevoegt. Git rapporteert de lokale map; de overlapcontrole weigert vervolgens de release, hoewel beide bestanden kunnen blijven bestaan. Herstel: onderzoek bij een mapoverlap de concrete bestanden voordat je weigert. `[ZEKER]`

### Triage

**Review:** GPT-6 Codex, FAIL t/m `3374cc3`; actuele HEAD `3374cc3`
**Geldig:** 2 (hoog 1, middel 1) | **Afgewezen:** 0

- `scripts/deploy.sh:123` — hoog — geldig: met `status.showUntrackedFiles no` toont
  `git status --porcelain --ignored=traditional` niets, ook geen genegeerde paden (nagespeeld
  in een wegwerprepo); de oude `--untracked-files=all` overschreef de instelling wel.
  Herstel: expliciet `--untracked-files=normal` in `deploy.sh` en `release.sh`.
- `scripts/release.sh:180` — middel — geldig: de samengevatte map `.ai/features/nieuw` ving
  via `"$dirty"/*` elk geschreven pad eronder. Herstel: de map houdt zijn `/`; een geschreven
  pad eronder botst alleen als op dat pad al iets staat, of op een tussenliggend pad iets
  anders dan een map (`blocked_below`).

### Herstel

Commit `79bf298`. Regressiebewaking in bestaande gevallen, zonder extra release of deploy:
beide wegwerp-hoofdmappen zetten `status.showUntrackedFiles no` (de weigering van een
genegeerd bestand in de deploy-invoer in `verify-deploy.sh` faalt anders), en de geslaagde
release in `verify-release.sh` voegt `.ai/features/proef/spec.md` toe naast het lokale
`losse notities.md`. `blocked_below` los nagespeeld: nieuw bestand of nieuwe submap naast
lokaal werk vrij; bestaand bestand, bestand als tussenpad en pad onder een bestand botsen.

`sh scripts/verify-select.sh 3374cc3` selecteerde `check.sh`, `verify-deploy.sh` en
`verify-release.sh`; tegelijk gedraaid op `79bf298`:

| Controle | Exit | Log |
|---|---:|---|
| `sh scripts/check.sh` | 0 | `artifacts/triage-check.log` (`LAAG 1 GESLAAGD`) |
| `sh scripts/verify-deploy.sh` | 0 | `artifacts/verify-deploy-20261117T220138Z.log` |
| `sh scripts/verify-release.sh` | 0 | `artifacts/verify-release-20261117T220138Z.log` (`ALLE CONTROLES GESLAAGD`) |

Open: `verify-deploy.sh` (5,5 min) en `verify-release.sh` (8,4 min, tegelijk gedraaid)
overschrijden de grens van 5 minuten uit `testing.md`; dat bestond al vóór deze branch
(todo: Verify-scripts sneller).

Zelfcontrole: geen.

### Verify-scripts sneller (opdracht `verify-sneller`)

Commit `d455b2f`. De CLI-laag van de backend-image (666 MB, `docker history`) stond na de
broncode; elke codewijziging exporteerde hem opnieuw (`exporting layers 106.6s`). Hij staat
nu vóór de broncode. `verify-select.sh` selecteert niets extra voor een pad met alleen lege
regels of commentaarregels (`scripts/verify-select-comments.py`; een `#`-regel in een
heredoc, meerregelige string of YAML-bloktekst telt als code). Afwijking van de opdracht:
de proefcommits wijzigen nog `backend/src`; na de herordening is dat goedkoop en bewijzen ze
nog steeds de code in de draaiende api.

Selectie `sh scripts/verify-select.sh fa247a5`, tegelijk gedraaid met `unset COMPOSE_PROJECT_NAME`:

| Controle | Exit | Log |
|---|---:|---|
| `sh scripts/check.sh` | 0 | `artifacts/sneller-check.log` (`LAAG 1 GESLAAGD`) |
| `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261117T222519Z.log` |
| `sh scripts/verify-deploy.sh` | 0 | `artifacts/verify-deploy-20261117T222519Z.log` |

Duur `verify-deploy`, uit de tijdstempels: stap 8 (deploy na een nieuwe commit) van 2 min 40 s
(`verify-deploy-20261117T220138Z.log`, build 2 min 5 s) naar 37 s (build 6 s, export 0,4 s).
Totaal 5 min 21 s → 4 min 17 s; daarin zat eenmalig een volledige herbouw in stap 4
(2 min 1 s tegen 56 s) door de nieuwe laagvolgorde. `verify-release` is niet opnieuw gedraaid
(niet geselecteerd); in het vorige log exporteerde alleen stap 6 de CLI-laag opnieuw
(`exporting layers 108.2s`); die stap wint naar verwachting circa 100 s.
Selector los nagespeeld: alleen commentaar in `scripts/release.sh` geeft alleen `check.sh`,
met een coderegel erbij ook `verify-release.sh`.

### Release teruggebracht tot een kleine kern

Commits `f80b496` en `64cf2f2` (besluit Erwin, 17 november 2026: "een kleine kern van
zinvolle regels, de rest radicaal weg"). `release.sh` van 362 naar 145 regels: Git weigert
zelf een conflict (exit 3) en het overschrijven van lokaal werk (exit 2); `check.sh` draait
alleen als het mergeresultaat buiten `*.md` afwijkt van de branch. Vervallen: de
`*.md`-regel, de `merge-tree`-voorcontrole, de eigen overlapcontrole, de aparte merge-index,
`--revert` en de Co-Authored-By-weigering (ook `.githooks/commit-msg` en de regel in
`commits.md`).

`sh scripts/verify-select.sh 6cf7714` selecteerde `check.sh` en `verify-release.sh`; tegelijk
gedraaid op `64cf2f2` met `unset COMPOSE_PROJECT_NAME`:

| Controle | Exit | Log |
|---|---:|---|
| `sh scripts/check.sh` | 0 | `artifacts/kern-check.log` (`LAAG 1 GESLAAGD`) |
| `sh scripts/verify-release.sh` | 0 | `artifacts/verify-release-20261117T224126Z.log` (`ALLE CONTROLES GESLAAGD`) |

Duur `verify-release`: 8 min 24 s (`verify-release-20261117T220138Z.log`) → 2 min 27 s.
De geslaagde release in de proef (stap 6: merge, push, deploy met back-up) duurt 40 s.

### Review 2 en triage

Claude (claude-opus-5-5), PASS t/m `a68fdb0`, scope `c054ba2..a68fdb0`, letterlijk:

> - scripts/release.sh:115 — middel — De README, regel 258, belooft: "Ander lokaal werk blijft staan". Dat klopt niet voor bestanden die Git negeert. `git merge` overschrijft zulke bestanden standaard zonder melding (`--overwrite-ignore`). [...] Herstel: gebruik `git merge --no-ff --no-overwrite-ignore …`. Git weigert dan zelf, en het script geeft exit 2. `[ZEKER]`
> - scripts/verify-select-comments.py:31 — middel — `comment()` behandelt elke regel die met `#` begint als commentaar. In een Dockerfile is `# syntax=docker/dockerfile:1` echter een parserdirective die de build bepaalt. [...] Herstel: geef exit 1 zodra een directiveregel bovenaan een Dockerfile verschilt. `[ZEKER]`
> - README.md:258 — laag — Volgens de tekst weigert Git zelf "of als de merge lokaal werk zou overschrijven". Dat geldt niet voor genegeerde bestanden. `[ZEKER]`

**Review:** Claude, PASS t/m `a68fdb0`; actuele HEAD `a68fdb0`
**Geldig:** 3 (middel 2, laag 1) | **Afgewezen:** 0

- `scripts/release.sh` — middel — geldig; nagespeeld met Git 2.50.1: de merge overschrijft een
  genegeerd bestand, óók met `--no-overwrite-ignore` (exit 0, inhoud vervangen). Het
  voorgestelde herstel werkt dus niet. Herstel: vóór de merge `git ls-files -o -i
  --exclude-standard` op de paden die de branch schrijft; niet leeg → exit 2. Nagespeeld:
  zonder lokaal bestand leeg, met genegeerd lokaal bestand (pad met spatie) gemeld.
  Regressiegeval in `verify-release.sh` (weigering, geen deploy).
- `scripts/verify-select-comments.py` — middel — geldig; herstel: verschillen de
  parserdirectives bovenaan een Dockerfile, dan exit 1. Nagespeeld: gewijzigde
  `# syntax=` selecteert `verify-1b`, `verify-deploy`; commentaar op regel 2 niet.
- `README.md` — laag — geldig; de zin noemt nu het genegeerde bestand.

Herstel in `41ae4fc`. `sh scripts/verify-select.sh a68fdb0` selecteert `check.sh` en
`verify-release.sh`; tegelijk gedraaid op `41ae4fc`:

| Controle | Exit | Log |
|---|---:|---|
| `sh scripts/check.sh` | 0 | `artifacts/triage2-check.log` (`LAAG 1 GESLAAGD`) |
| `sh scripts/verify-release.sh` | 0 | `artifacts/verify-release-20261117T224847Z.log` (`ALLE CONTROLES GESLAAGD`, 2 min 14 s) |

Het nieuwe geval weigerde met "de merge zou genegeerde lokale bestanden overschrijven:
artifacts/botsing/notitie.txt".

Zelfcontrole: geen.

### Afronding (release-versnelling)

Eindstand `9082608`; de laatste codecommit is `41ae4fc`. Eindtoestand van de
[opdracht](opdrachten/verify-sneller.md) en wat erbij is gekomen:

| Punt | Stand | Bewijs |
|---|---|---|
| 1. Alleen commentaar of witruimte selecteert niets extra | Gehaald, ook voor ongecommitte bestanden; een Dockerfile-directive (`# syntax=`) telt als code | Selector los nagespeeld (sectie "Verify-scripts sneller" en "Review 2 en triage") |
| 2. Goedkopere proefcommits | **Anders opgelost**: de proefcommits wijzigen nog `backend/src`; de CLI-laag staat nu vóór de broncode, waardoor die wijziging goedkoop is (stap 8 van `verify-deploy` 2 min 40 s → 37 s) | `artifacts/verify-deploy-20261117T222519Z.log` |
| 3. Regel in `testing.md` | Gehaald | `d455b2f` |
| Buiten de opdracht, op verzoek van Erwin | Padcontroles in `deploy.sh`/`release.sh`; `release.sh` tot een kleine kern; `commit-msg`-hook en Co-Authored-By-regel weg | secties hierboven |

De beschermde invariant "`release.sh` en `deploy.sh` krijgen geen testvlag of omweg; de
wijziging zit alleen in de verify-scripts en de selector" geldt voor de opdracht zelf. Deze
branch raakt die scripts en `docker/backend.Dockerfile` wel, op uitdrukkelijk verzoek van
Erwin in dezelfde sessie; er is geen testvlag of omweg bijgekomen.

Geldig bewijs voor de eindstand (`sh scripts/verify-select.sh main`: `check.sh`,
`verify-1b.sh`, `verify-deploy.sh`, `verify-release.sh`):

| Controle | Exit | Op commit | Log |
|---|---:|---|---|
| `check.sh` | 0 | `41ae4fc` | `artifacts/triage2-check.log` |
| `verify-release.sh` | 0 | `41ae4fc` | `artifacts/verify-release-20261117T224847Z.log` |
| `verify-deploy.sh` | 0 | `d455b2f` | `artifacts/verify-deploy-20261117T222519Z.log` |
| `verify-1b.sh` | 0 | `d455b2f` | `artifacts/verify-1b-20261117T222519Z.log` |

`verify-deploy` en `verify-1b` blijven geldig: sinds `d455b2f` veranderden alleen
`release.sh`, `verify-release.sh`, `verify-select-comments.py` en `.githooks/commit-msg`
buiten Markdown, en geen daarvan valt onder hun selectie. De logs staan in de worktree
van de branch en verdwijnen daarmee bij het opruimen.

Open: merge en deploy; `verify-deploy` (4 min 17 s) blijft de zwaarste controle.
Zelfcontrole: geen.

## Merge en deploy release-versnelling (17 november 2026)

`sh scripts/release.sh fix/release-versnelling`, vanuit de hoofdmap in de PromptManager-runner,
exit 0, 3 min 10 s (nog met de oude `release.sh` van `main`). Mergecommit:
`8e0a4b61413320d72ba5cae1e5045687f09daaf1`. Logs: `artifacts/release-20261117T225425Z.log` en
`artifacts/deploy-20261117T225650Z.log`.

```text
DEPLOY GESLAAGD: aimm-dev op 8e0a4b6; back-up: /srv/aimm-backups/aimm-20261117T225654Z-manual.dump (hostpad van de Docker Engine)
```

Vanaf de volgende release geldt de nieuwe kern van `release.sh`.


## Jaarsom over gemengde kwartalen (esef-leidend-6, lus, 18 november 2026)

Bronregel `esef-leidend-6`: per kwartaal de beste waarde telt via de jaarsom als minstens één
uit een document komt, ook op een leidend EODHD-jaar. Bouw, herstel van R1-F1/R1-F2 en de
live-proef (exit 0, capex en afschrijvingen 2025-Q1 tot en met -Q4 bruikbaar) staan in het
[featureverslag](../.ai/features/.archive/esef-leidend-6/implementation/report.md).

## Bruto schuld zonder leases en onderliggend bedrijfsresultaat 2021 (lus, 19 november 2026)

`bruto_schuld_zonder_leases` volgt uit `bruto_schuld_totaal` (EODHD `shortLongTermDebtTotal`) min
`leaseverplichtingen` uit dezelfde EODHD-levering; `underlying_bedrijfsresultaat` 2021 komt uit het
Q4 2021-bericht. Looprun 172 stopte na Review 4 met één ontbrekende melding; het herstel `7788e47`
is daarna met de hand gecontroleerd. Op `7788e47`: servercontroles groen, `verify-f2.6.sh` en
`verify-invoerbehoud.sh` exit 0, live-proef met Claude exit 0
(`artifacts/verify-documentcijfers-live-20261119T010419Z.log` in de run-werkboom): 2021 3.331 mln
van p. 20 en vijf afgeleide waarden met een afwijking van hoogstens 0,493% van de publicaties.

`sh scripts/release.sh delivery/run-172-bruto-schuld-grote-jaarverslagen`, exit 0. Mergecommit:
`fde259f`. Logs: `artifacts/release-20261119T010641Z.log` en `artifacts/deploy-20261119T010647Z.log`.

```text
DEPLOY GESLAAGD: aimm-dev op fde259f; back-up: /srv/aimm-backups/aimm-20261119T010653Z-manual.dump (hostpad van de Docker Engine)
```

## Geen controles bij alleen markdown (19 november 2026)

`scripts/verify-select.sh` begon altijd met `check.sh`, ook bij een wijziging die alleen `*.md`
raakt; finalize en triage draaiden daardoor pytest voor documentatie, tegen `testing.md` in.
Nu volgt bij alleen markdown niets. Nagelopen: lege uitvoer bij een markdown-commit, `check.sh`
bij markdown plus script, `check.sh` en de integratiesuite bij een backend-commit, `--check` groen.

`sh scripts/release.sh fix/verify-select-alleen-md`, exit 0. Mergecommit: `26ee2b3`. Logs:
`artifacts/release-20261119T024315Z.log` en `artifacts/deploy-20261119T024321Z.log`.

```text
DEPLOY GESLAAGD: aimm-dev op 26ee2b3; back-up: /srv/aimm-backups/aimm-20261119T024323Z-manual.dump (hostpad van de Docker Engine)
```

## Underlying uit de ESEF-segmenttoelichting (lus, 20 november 2026)

De ESEF-normalisatie leidt `underlying_bedrijfsresultaat` af uit het segmenttekstblok: per boekjaar
telt eerst elke tabel waarvan de regel "operating income" past bij het getagde bedrijfsresultaat;
alleen bij precies één kandidaat bepalen kop, laatste cel en somcontrole de waarde. Looprun 176
eindigde zonder release na vier herstelrondes: twee over de telling van kandidaat-tabellen, twee door
een geweigerde release na de overname van specvoorstel 2 (startsituatie van de live-proef mag een
demo-aandeel bevatten). Op `18f33e1`: Review PASS, servercontroles groen, live-proef vanaf een lege
stack exit 0 (`artifacts/verify-esef-segmenten-live-20261120T191822Z.log` in de run-werkboom):
2021 3.331 en 2022 3.728 mln EUR uit ESEF, en een nieuw snapshot met underlying 2021.

`sh scripts/release.sh delivery/run-176-esef-segmenten`, exit 0. Mergecommit: `7d9ac34`. Logs:
`artifacts/release-20261120T194804Z.log` en `artifacts/deploy-20261120T194811Z.log`.

```text
DEPLOY GESLAAGD: aimm-dev op 7d9ac34; back-up: /srv/aimm-backups/aimm-20261120T194814Z-manual.dump (hostpad van de Docker Engine)
```

## Omgekeerde toets telt één oplossing (bugfix, 21 november 2026)

Branch `bugfix/omgekeerde-toets-telling`; bugverslag met diagnose, review en triage:
[report.md](../.ai/bugfix/.archive/omgekeerde-toets-telling/report.md).

Bevestigde groeien binnen één roosterstap (0,5 procentpunt) tellen als één oplossing;
`aantal_oplossingen` telt groepen. De gemelde groei en terugrekening blijven die van de
kleinste bevestigde groei. Gewijzigd: `backend/src/aimm/analytics/api.py`,
`backend/tests/test_analytics.py` (reviewlabels bij elke test van de omgekeerde toets) en
Resultaat 3 van de gearchiveerde spec.

Review: anthropic/claude-opus-5-5, PASS t/m `23c0ded`, één bevinding (laag), geldig en
hersteld in het bugverslag (commit `86105f2`).

| Commando | Resultaat | Log |
|---|---|---|
| `uv run --locked pytest -q tests/test_analytics.py -k omgekeerde` (backend/) | Exit 0, 12 geslaagd; op de oude `api.py` 5 gefaald | `artifacts/bugfix-omgekeerde-toets-pytest.log`, `-voor.log` |
| `sh scripts/check.sh` | Exit 0, "LAAG 1 GESLAAGD" | `artifacts/bugfix-omgekeerde-toets-check.log` |
| `docker compose run --build --rm test` | Exit 0, 170 geslaagd | `artifacts/bugfix-omgekeerde-toets-integratie.log` |

De drie controles draaiden op `af40c01`. Daarna wijzigden alleen `*.md`-bestanden
(`git diff af40c01..HEAD -- backend scripts` is leeg). `verify-select.sh 7205d27` selecteert
`check.sh` en de integratiesuite; beide zijn gedekt. Open punten: geen.

## Merge en deploy bugfix omgekeerde toets (21 november 2026)

`sh scripts/release.sh bugfix/omgekeerde-toets-telling`, exit 0: merge-commit `4d956fc`
gepusht naar `origin/main`. Release-log: `artifacts/release-20261121T221643Z.log`;
deploylog: `artifacts/deploy-20261121T221650Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261121T221652Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op 4d956fc.

## Methodereden zichtbaar bij varianten (bugfix, 22 november 2026)

Branch `bugfix/variant-methodereden-onzichtbaar`; bugverslag met diagnose:
[report.md](../.ai/bugfix/.archive/variant-methodereden-onzichtbaar/report.md). Herkomst: R3-F1 van
Loop #179.

`invoerverschillen` noemt een gewijzigde, toegevoegde of verwijderde reden op `methode` als
eigen verschil met pad `methode`. De validatie blijft ongewijzigd. Gewijzigd:
`backend/src/aimm/analytics/runs.py` en `backend/tests/test_runopslag_integration.py`
(bestaande tests `test_varianten_en_identiteit` en `test_omhulde_methodewissel`).

Review: claude-code/claude-opus-5-5, PASS t/m `e0ac84b` (scope `2e8d94c..e0ac84b`), geen
bevindingen; geen triage.

| Commando | Resultaat | Log |
|---|---|---|
| `sh scripts/check.sh` | Exit 0, "LAAG 1 GESLAAGD" | `artifacts/bugfix-methodereden-check.log` |
| `docker compose run --build --rm test` | Exit 0, 178 geslaagd | `artifacts/bugfix-methodereden-integratie.log` |

Beide controles draaiden op `e0ac84b`; daarna wijzigt alleen `*.md`. `verify-select.sh 2e8d94c`
selecteert `check.sh` en de integratiesuite; beide zijn gedekt. Open punten: geen.

## Merge en deploy bugfix methodereden bij variant (22 november 2026)

`sh scripts/release.sh bugfix/variant-methodereden-onzichtbaar`, exit 0: merge-commit
`afbd1ba` gepusht naar `origin/main`. Release-log: `artifacts/release-20261121T233735Z.log`;
deploylog: `artifacts/deploy-20261121T233741Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261121T233747Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op afbd1ba.

## Bugfix live-proefdata in de acceptatieomgeving (25 november 2026)

Branch `bugfix/verify-acceptatieomgeving`. Herkomst: Loop #195 (19-beslissen). De acceptatieproef
mocht het wegwerpproject van `verify-ahold-keten-live.sh --keep` niet laten staan, en de
acceptatieomgeving had alleen de demoseed; daardoor bleven 4 van 5 stappen van de acceptatietest
open.

De vier live-scripts met `--keep` (Ahold-keten, rapporten-zoeken, rapporten-zoeken-nazorg,
documentcijfers) kennen `--acceptatie`: `live_project` in `scripts/verify-live-lib.sh` leegt de
draaiende acceptatieomgeving van de worktree (`down --volumes`) en laadt de proefdata daar. Het
weigert vóór de reset de hoofdmap, `aimm-dev` en het project van de hoofdmap, een project zonder
containers en elk project waarvan een container niet uit deze worktree is gestart (volledig
pad van `working_dir`, `/opt/dev` gelijk aan `/projects`). De env-kopie staat zonder
leverancierssleutels in een `mktemp`-bestand. `.claude/rules/workflow.md` schrijft `--acceptatie`
voor bij data voor de eigenaar.

Review: OpenAI/GPT-6, drie rondes FAIL (t/m `0a659ba`, `b2ec71b`, `4db8feb`); alle geldige
bevindingen hersteld in `b2ec71b`, `4db8feb` en `2582a57`, zonder vierde review (besluit Erwin).

| Commando | Resultaat | Log |
|---|---|---|
| `sh scripts/verify-ahold-keten-live.sh --acceptatie` op `2582a57` | Exit 0, "VERIFICATIE GESLAAGD"; Ahold-pagina HTTP 200 | `artifacts/verify-ahold-keten-live-20261125T115452Z.log` |
| `sh scripts/check.sh` | Exit 0, "LAAG 1 GESLAAGD" (in de runner) | geen apart log |
| `sh scripts/verify-cleanup.sh` | Exit 0, niets op te ruimen | `artifacts/verify-cleanup-20261125T120028Z.log` |

De weigeringen zijn aangetoond met een proef met gestubde `must` en echte Docker-opvragingen.
`verify-select.sh a748d52` selecteert `check.sh` en `verify-cleanup.sh`; de drie andere
live-scripts draaiden niet met `--acceptatie`.

## Merge en deploy bugfix live-proefdata in de acceptatieomgeving (25 november 2026)

`sh scripts/release.sh bugfix/verify-acceptatieomgeving`, exit 0: merge-commit `6fd3246` gepusht
naar `origin/main`. Release-log: `artifacts/release-20261125T120308Z.log`; deploylog:
`artifacts/deploy-20261125T120315Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261125T120322Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op 6fd3246.

## Merge en deploy bugfix rapport-tekstruimte (27 november 2026)

Loop-run 216 bouwde de reparatie op `delivery/run-216-rapport-tekstruimte`; de acceptatie liep
vast op pagina 5 (‘Verantwoording: tekst buiten pagina’). `0544d40` zet bronnen en begrippen op
pagina 5 op 7,5 pt en laat de rapportdownload in het acceptatiescript de weigering loggen.
`sh scripts/verify-ahold-keten-live.sh --acceptatie` op `0544d40`: exit 0, "VERIFICATIE
GESLAAGD", inclusief stap 21 (grensproef). Opdracht:
[report.md](../.ai/bugfix/.archive/rapport-tekstruimte/report.md).

`sh scripts/release.sh delivery/run-216-rapport-tekstruimte`, exit 0: merge-commit `5694e21`
gepusht naar `origin/main`. Release-log: `artifacts/release-20261126T235751Z.log`; deploylog:
`artifacts/deploy-20261126T235758Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261126T235805Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op 5694e21.

## Merge en deploy bugfix rapport-bronnenlijst (27 november 2026)

Loop-run 221 bouwde de reparatie op `delivery/run-221-rapport-bronnenlijst`; de laatste review
gaf PASS (score 9). De acceptatieomgeving startte niet: stap 22 van
`scripts/verify-ahold-keten-live.sh` eiste proefbronnen van 180 tot 220 tekens en bron 1 had er
225. `df5e028` kortte die bron in tot 219 tekens. Daarna weigerde de lus de release, omdat de
servercontroles bij een oudere versie hoorden; Erwin stopte de lus en accepteerde de feature.
Opdracht: [report.md](../.ai/bugfix/.archive/rapport-bronnenlijst/report.md).

`sh scripts/release.sh delivery/run-221-rapport-bronnenlijst`, exit 0: merge-commit `0540ae4`
gepusht naar `origin/main`. Release-log: `artifacts/release-20261127T194042Z.log`; deploylog:
`artifacts/deploy-20261127T194049Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261127T194053Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op 0540ae4.

## Merge en deploy bugfix rapport-herkomsten (27 november 2026)

Na `0540ae4` gaf elk Ahold-rapport met rekenversie 5 een 409 op p. 5, ook run 10 die eerder paste:
p. 5 noemde alle 90 herkomsten van het runsnapshot, waarvan 83 documentwaarnemingen. `a4434b2` noemt
alleen de herkomsten die p. 1–4 gebruiken; `0029652` geeft alleen getoonde boekjaren een bronnummer.
`uv run --locked pytest -q tests/test_rapport.py`: 32 geslaagd. Opdracht:
[report.md](../.ai/bugfix/.archive/rapport-herkomsten/report.md).

`sh scripts/release.sh bugfix/rapport-herkomsten`, exit 0: merge-commit `dce6d44` gepusht naar
`origin/main`. Release-log: `artifacts/release-20261127T202726Z.log`; deploylog:
`artifacts/deploy-20261127T202734Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261127T202740Z-manual.dump`.

Na de deploy gaven de vijf Ahold-runs met rekenversie 5 (`3527a014`, `519e64a2`, `214e4fc1`,
`db3af7bd`, `e4c33904`) elk HTTP 200 met vijf pagina’s: negen F-regels op p. 5, elke markering van
p. 1–4 op p. 5, geen ongebruikte herkomst en geen XBRL-concept of EODHD-veldpad.

DEPLOY GESLAAGD: aimm-dev op dce6d44.

### Reviewherstel rapport-herkomsten (27 november 2026)

De review na de release gaf PASS met twee lage punten. `5d0191e` laat de p. 2-grafiek de historie
tekenen die het schema levert (`rows = history`), zodat alleen `_jaarwaarden` het aantal jaren bepaalt,
en corrigeert het commentaar bij p. 4. `sh scripts/check.sh`: exit 0; `docker compose run --build --rm
test` in de worktree: 204 geslaagd.

`sh scripts/release.sh bugfix/rapport-herkomsten`, exit 0: merge-commit `101c118` gepusht naar
`origin/main`. Release-log: `artifacts/release-20261127T203441Z.log`; deploylog:
`artifacts/deploy-20261127T203448Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261127T203454Z-manual.dump`. Het rapport van run 13 (`3527a014`) gaf daarna
vijf pagina’s.

DEPLOY GESLAAGD: aimm-dev op 101c118.

## Merge en deploy bugfix acceptatiehook-proeffout (27 november 2026)

Loop-runs 216 en 221 stopten met exit 1 van `.promptmanager/acceptance-start.sh`, terwijl de stack
draaide en het verify-script van de opdracht faalde. `1fe4b6d` laat de hook dan exit 3 geven, met de
mislukte stap, de laatste foutregels en het logpad vóór de gewone `ACCEPTANCE_URL`-regel; de hook
filtert ook `AIMM_API_KEY` uit het log. Dit volgt het hookcontract van PromptManager-spec
`loop-acceptatiefout`. Opdracht: [report.md](../.ai/bugfix/.archive/acceptatiehook-proeffout/report.md).

| Controle | Uitkomst |
|---|---|
| `sh scripts/verify-acceptance-start.sh` | VERIFICATIE GESLAAGD, 28 stappen, waaronder ‘Scriptfalen met diagnostiek: exit 3, stap en URL, geen geheimen’ |
| `sh scripts/verify-compose-setup.sh` | COMPOSE-SETUP VERIFICATIE GESLAAGD |
| `sh scripts/check.sh` op `main` na de deploy | LAAG 1 GESLAAGD: 617 tests geslaagd, 15 contracten behouden; een eerdere run in de worktree brak af doordat de worktree tijdens de run werd verwijderd |

`sh scripts/release.sh bugfix/acceptatiehook-proeffout`, exit 0: merge-commit `b9e1cc1` gepusht naar
`origin/main`. Release-log: `artifacts/release-20261127T211936Z.log`; deploylog:
`artifacts/deploy-20261127T211944Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261127T211951Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op b9e1cc1.

## Merge en deploy bugfix acceptatiehook-vrije-tekst (27 november 2026)

Loop-run 222 gaf PASS (score 8), maar de acceptatiehook weigerde: een opsomming in de sectie Acceptatie liep
door op een regel die met een verify-script in proza begon, en de hook eiste precies één voorbereidingsregel.
`e602674` laat de hook alleen het exacte codefragment `sh scripts/verify-<naam>-live.sh --acceptatie` zoeken;
de eerste treffer telt en andere tekst telt niet. Zonder treffer volgt de standaardseed; een genoemd script dat
niet bestaat, blijft een weigering. Opdracht: [report.md](../.ai/bugfix/.archive/acceptatiehook-vrije-tekst/report.md).

| Controle | Uitkomst |
|---|---|
| `sh scripts/verify-acceptance-start.sh` | VERIFICATIE GESLAAGD, 29 stappen, waaronder ‘Exact commando, rest genegeerd: proza’ |
| `sh scripts/verify-compose-setup.sh` | COMPOSE-SETUP VERIFICATIE GESLAAGD |
| Parser op het rapport van run 222 | vindt `sh scripts/verify-ahold-keten-live.sh --acceptatie` |
| `sh scripts/check.sh` op `main` na de deploy | LAAG 1 GESLAAGD: 617 tests geslaagd, 15 contracten behouden, frontend en API-typen actueel |

`sh scripts/release.sh bugfix/acceptatiehook-vrije-tekst`, exit 0: merge-commit `a90093f` gepusht naar
`origin/main`. Release-log: `artifacts/release-20261127T220610Z.log`; deploylog:
`artifacts/deploy-20261127T220617Z.log`. Back-up vooraf:
`/srv/aimm-backups/aimm-20261127T220620Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op a90093f.

## Merge en deploy bugfix rapport-gevoeligheden-argumenten (27 november 2026)

Loop-run 222 bouwde de reparatie op `delivery/run-222-rapport-gevoeligheden-argumenten`; review 2 gaf PASS
(score 8). De acceptatiehook van de run weigerde op een vermelding van een verify-script in proza (zie
[acceptatiehook-vrije-tekst](../.ai/bugfix/.archive/acceptatiehook-vrije-tekst/report.md)); Erwin stopte de lus.
Opdracht: [report.md](../.ai/bugfix/.archive/rapport-gevoeligheden-argumenten/report.md).

| Controle | Uitkomst |
|---|---|
| Acceptatiehook van `main` op de worktree van run 222 (`pm36-wt260-44d0bc`) | Exit 0, ‘Voorbereiding geslaagd’; `verify-ahold-keten-live.sh --acceptatie`: VERIFICATIE GESLAAGD, met ‘GEVOELIGHEID GETOETST’ voor EV/EBITDA per scenario en ander scenariogewicht |
| `check.sh` in `release.sh` (main had code die de branch niet had) | Groen |
| Run 13 (`3527a014`) op aimm-dev vóór de deploy | p. 1 ‘ev ebitda 4,986, ev ebitda 5,724’; p. 3 twee keer ‘Beperking: minder dan twee onderbouwde argumenten’ |
| Run 13 na de deploy | ‘EV/EBITDA Negatief 4,986×; Tegenvaller, …’, ‘gewicht Negatief 0,2; Basis 0,4’, geen beperkingsregel |
| Vijf Ahold-runs met rekenversie 5 na de deploy | Elk vijf pagina’s, geen `ev ebitda` of `p fcfe`, geen beperkingsregel |

`sh scripts/release.sh delivery/run-222-rapport-gevoeligheden-argumenten`, exit 0: merge-commit `a4dd792`
gepusht naar `origin/main`. Release-log: `artifacts/release-20261127T221949Z.log`; deploylog:
`artifacts/deploy-20261127T222127Z.log`. Back-up vooraf: `/srv/aimm-backups/aimm-20261127T222131Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op a4dd792.

## Merge en deploy bugfix acceptatiehook-omgeving-na-proef (28 november 2026)

Loop-run 229 escaleerde met ‘the offered port is not published by a healthy container of this loop’.
`verify-ahold-keten-live.sh --acceptatie` leegt de omgeving eerst (`down --volumes`) en start web pas na de
basisimport; de proef faalde in stap 4 op een fout van de Claude CLI, de hook gaf exit 3 zonder draaiende
web-container en PromptManager zag een omgevingsfout. Na een afgekeurde proef migreert de hook nu en start
hij api en web opnieuw (`--no-recreate`, hooguit 60 s; reserve 90 s), zodat de afkeuring als afgekeurde proef
de lus bereikt. Twee reviews in een andere sessie; een bouwregel voor de proef en een herkenning van een
weggevallen bron zijn na review weer verwijderd: de Director weegt de foutregels.

| Controle | Uitkomst |
|---|---|
| `sh scripts/verify-acceptance-start.sh` | VERIFICATIE GESLAAGD, 31 stappen, waaronder ‘Scriptfalen met diagnostiek: exit 3, stap en URL, geen geheimen’ (met migratie en herstart) en ‘Herstart na de afgekeurde proef faalt: exit 1 zonder URL’ |
| `sh scripts/verify-compose-setup.sh` | COMPOSE-SETUP VERIFICATIE GESLAAGD |
| `sh scripts/verify-select.sh --check` | Koppeling volledig |
| `sh scripts/check.sh` op `main` na de deploy (runner) | LAAG 1 GESLAAGD: 630 tests geslaagd |

`sh scripts/release.sh bugfix/acceptatiehook-omgeving-na-proef`, exit 0: merge-commit `f6572b5` gepusht naar
`origin/main`. Release-log: `artifacts/release-20261128T104353Z.log`; deploylog:
`artifacts/deploy-20261128T104400Z.log`. Back-up vooraf: `/srv/aimm-backups/aimm-20261128T104406Z-manual.dump`.

DEPLOY GESLAAGD: aimm-dev op f6572b5.

## Kasbrug-kruistoets — bouw (29 november 2026)

Opdracht: [spec](../.ai/features/.archive/kasbrug-kruistoets/spec.md), ongewijzigd.

| Eis | Wijziging en uitvoeringsbewijs |
|---|---|
| Catalogus v14 | `evidence/catalog.py` voegt betaalde rente buiten CFO exclusief leases toe, definieert bruto kascapex en gebruikt de generieke gepubliceerde vrije kasstroom met definitie in de vindplaats. De bestaande volledigheidstest volgt v14. `test_v13_snapshot_levert_generieke_vrije_kasstroom_zonder_mutatie` bewijst de vertaling van het oude begrip bij lezen naar analyse-invoer; het snapshot verandert niet. |
| Historie op kasbasis | `analytics/kasbrug.py` rekent CFO min bruto kascapex en beide betalingen buiten CFO. `test_leases_in_cfo_niet_nogmaals_aftrekken_en_ontbrekend_is_geen_nul` onderscheidt binnen/buiten CFO, ontbrekende rente en expliciete nul. |
| Jaarbrug en sluitende toets | `Kasbasis` in het bestaande jaarcontract geeft kascapex, beide betalingen, de reeds verwerkte rentelast en vindplaats door. `projection.py` telt de rentelast terug en verwerkt betalingen precies eenmaal. `test_gecombineerde_lease_en_rentelast_tellen_een_keer`: zes vooraf bepaalde rijen, gerealiseerd 21, Basis J1 25, verschil 4, definitieverschil 2, aansluiting binnen A.13; negatieve capex en een addback boven de modelrentelast worden geweigerd. |
| Status en opslag | `test_statussen_en_nulnoemer` toetst aansluitend, verklaard/onverklaard afwijkend, exact 10%, negatieve noemer en nul. Bewezen H-punten blijven beschikbaar bij een nulnoemer; alleen de vergelijking krijgt status met reden. `test_onbruikbare_invoer` toetst ontbrekende begrippen en ongelijke/onbewezen kasbasis. `test_onverklaard_wordt_opgeslagen_v7_herhaalt_en_v6_weigert` voert de publieke Runs-route met geheugenopslag uit: onverklaard wordt opgeslagen, v7 herhaalt met nul verschillen, v6 weigert. |
| Rapport v7 en v6 | De adapter leest uitsluitend opgeslagen kasbrug- en historiebedragen; p. 2 gebruikt H-punten met bewijs, p. 4 de vergelijkingstabel. PDF-tekstproef: drie volledige vijfpagina-PDF's, v7 met dezelfde definitie en bedragen op p. 2/4, onbewezen modelkasbasis met reden op p. 2, v6 met ‘niet in deze versie’. Log `artifacts/kasbrug-pdf.log`, PDF's en uitgelezen tekst `artifacts/kasbrug-{v7,onbewezen,v6}.{pdf,txt}`. |
| Zware proef | Vier Ahold-scenario's, vier modeljaren, H=3, bestaande modelaannames en bronbedragen 2025 uit de bewaarde Q4-teksten en canonical-broncontrole. Expliciet synthetische koers/aandelenstand. Gerealiseerd 2.220.000.000, Basis J1 2.049.659.338,80, verschil −170.340.661,20; definitieverschil 380.000.000; aansluitend. Alle zes rijverschillen sluiten op het totaal. Uitvoering via rekenkern → rapportadapter → volledige PDF → uitgelezen tekst. Dit is een lokale fixtureproef, geen live-import of databaseproef. Log `artifacts/kasbrug-realistisch.log`, script/PDF/tekst in dezelfde map. |

Nieuwe invoer: per modeljaar `kasbasis` met `kascapex`, `betaalde_rente_buiten_cfo`,
`leasebetalingen_buiten_cfo`, `rentelast_in_cfo`, `vindplaats` en optioneel
`gelijke_kasbasis` (onwaar geeft ongelijke kasbasis). `historische_kasbasis` bevat per
boekjaar `leasebetalingen_buiten_cfo` als boolean en de vindplaats. De optionele aanname
`kasbrugafwijking` vereist een reden. Deze invoer volgt het bestaande aannamepad en wordt
met de run bewaard; er is geen nieuwe leesroute met netwerkverkeer.

Gewijzigde bestanden: `analytics/{contracts,api,projection,_run_input,run_output,kasbrug}.py`,
`application/{use_cases,rapport_schema}.py`, `evidence/catalog.py`,
`report/{company,price_quality}.py`, de begripsnamen in `dossier-overview.tsx`,
`tests/test_kasbrug.py`, de bestaande catalogus-/rekenversietests en
`scripts/verify-ahold-keten-live.sh`. De ketenproef heeft een eigen stap `kasbrug` voor dit
featuredossier: documentwaarnemingen met vindplaats, nieuwe v7-run, herhaling, ongewijzigd
oud snapshot en PDF-tekstcontroles, inclusief een v6-proefkopie in geheugen.

Controles:

- `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`; 714 eenheidstests geslaagd,
  lint, typen, importgrenzen, frontend en API-typecontrole. Log `artifacts/kasbrug-check.log`.
- `uv run --locked --project backend pytest backend/tests/test_kasbrug.py -q`: exit 0,
  10 tests geslaagd; log `artifacts/kasbrug-unit.log` (dezelfde tests ook in laag 1).
- `uv run --locked --with pypdf --project backend python artifacts/kasbrug-realistisch.py`:
  exit 0; log `artifacts/kasbrug-realistisch.log`. Pypdf uitsluitend tijdelijk voor de
  tekstinspectie; projectdependencies en lockfiles veranderen niet.
- `sh -n scripts/verify-ahold-keten-live.sh` en compilatie van de ingebedde kasbrug-Python:
  exit 0. `git diff --check`: exit 0.
- `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/kasbrug-kruistoets sh scripts/verify-ahold-keten-live.sh --acceptatie`:
  op de schone checkpointcommit `c424b34` exit 1 in stap 1: het gebonden project
  `pm36-wt272-6536a9` heeft geen containers. Log `artifacts/kasbrug-live.log` en
  `artifacts/verify-ahold-keten-live-20261129T201419Z.log`. De eerdere poging stopte
  op de vereiste schone commit (`artifacts/kasbrug-live-start.log`). De stap `kasbrug`
  met live-data en daadwerkelijke PostgreSQL-opslag is dus nog niet uitgevoerd.

Open: de aangewezen `project/aimm_development_standards.md` bestaat niet; de bestaande
`.claude/rules/coding-standards.md` en Securities-grenzen zijn gevolgd. Er is geen
specwijziging of wijziging aan bestaande opgeslagen runs/snapshots uitgevoerd.

## Merge en deploy refactor/02a-principes (1 december 2026)

Marktinvoer vereenvoudigd na `/toets-principes`: valuta en een oudere schuldbron worden een
opmerking in de bèta-reden, één zoekfunctie op het snapshot vervangt drie kopieën, en de live
ketenstap `marktinvoer` met zijn proefscript vervalt.

- Branchcommit `cb386a8`; merge-commit `a92f076`.
- `sh scripts/check.sh` op de branch: `LAAG 1 GESLAAGD`, 846 eenheidstests. De integratiesuite
  draaide niet vóór de merge: de worktree-setup vanuit PromptManager bereikte de agent-Engine niet.
- Release-log `artifacts/release-20261201T190112Z.log`; deploy-log
  `artifacts/deploy-20261201T190121Z.log`.
- `DEPLOY GESLAAGD: aimm-dev op a92f076`.

## Merge en deploy refactor/tests-snoeien (1 december 2026)

Niet-essentiële tests weggehaald volgens `.claude/rules/testing.md`: presentatie, teksten, randgevallen,
races, boekhouding rond intrekken en verwijderen, oude migraties en dubbele dekking. Van 632 naar 230
testfuncties; 15.595 regels testcode minder. `test_seed_integration.py` blijft, omdat
`scripts/verify-test-databases.sh` hem aanroept.

- Branchcommit `c677ea8`; merge-commit `85d6d89`.
- `sh scripts/check.sh` op de branch: `LAAG 1 GESLAAGD`, 218 eenheidstests in 28,5 s (was 857 in ongeveer 95 s).
- Integratiesuite op de branch: 54 geslaagd in 51,05 s met 4 werkers (was 256 in ongeveer 160 s).
- Release-log `artifacts/release-20261201T203305Z.log`; deploy-log `artifacts/deploy-20261201T203314Z.log`.
- `DEPLOY GESLAAGD: aimm-dev op 85d6d89`.

## Merge en deploy feature/relevante-tests (1 december 2026)

Alleen de tests die een wijziging raakt: `scripts/relevante-tests.py` kiest uit de importgraaf de unit- en
integratietests die een gewijzigde module gebruiken. Composition roots (`bootstrap`, `http`, `cli`) en
testhelpers geven een wijziging niet door. Gedeelde testinfrastructuur selecteert alles, een migratie of
de test-image de hele integratiesuite. `check.sh` draait alleen de geselecteerde unit-tests,
`verify-select.sh` noemt alleen de geselecteerde integratietests, en CI haalt twee commits op.
PromptManager voert de integratieregel met bestanden uit (`d71cca12`).

- Branchcommit `a81c48d`; merge-commit `7f5dd4a`.
- Proef op een wijziging in `evidence/adapters/esef.py`: 2 unit- en 4 van 30 integratiebestanden.
- `sh scripts/check.sh` op de branch: `LAAG 1 GESLAAGD`, "Geen relevante unit-tests".
- Release-log `artifacts/release-20261201T210225Z.log`.

## Merge en deploy refactor/actualiteit-melding (1 december 2026)

A1 uit de inventaris van poorten: documentactualiteit is een melding bij de aanbeveling, geen weigering.
`geldigheid()` weigert niet meer op actualiteit en eist geen bron uit de nieuwste verwachte periode; de
opdracht gaat door met de passages die er zijn. De reden staat op de geslaagde opdracht en onder de
aanbeveling. De zoekbeurt bij niet-actuele documenten blijft (todo "Aanbevelingsopdracht zonder zoekpad").

- Branchcommit `b04ab65`; merge-commit `94ec2e5`.
- `sh scripts/check.sh` op de branch: `LAAG 1 GESLAAGD`, 6 relevante unit-tests in 2,08 s.
- De 4 geselecteerde integratiebestanden: 6 geslaagd in 23,73 s.
- Release-log `artifacts/release-20261201T215433Z.log`; deploy-log `artifacts/deploy-20261201T215442Z.log`.
- `DEPLOY GESLAAGD: aimm-dev op 94ec2e5`.

## Merge en deploy refactor/kalender-weg (1 december 2026)

A2 uit de inventaris van poorten: geen opgeslagen boekjaarkalender en geen bevestigingsstap meer.
Boekjaren komen uit de periodes van de ESEF-filings (`derive_fiscal_years`); bij afwijkende filings
telt de nieuwste. EODHD koppelt binnen 7 dagen van het ESEF-jaareinde. Kwartalen worden alleen ter
plekke berekend voor actualiteit, rapporten zoeken en volgmoment. Weg: kalenderopslag, HTTP
`/fiscal-calendar`, CLI `aimm kalender`, de kalenderstap in Inrichten en Bevestiging, jaarsom,
nulkwartalen, R3 en de kwartaaleisen in de catalogus (versie 17). Migratie 0036 verwijdert
`evidence.fiscal_periods`. In de scripts: kalenderstappen weg, `verify-rapporten-zoeken-live.sh` weg
(gedekt door de keten- en nazorgproef). 51 + 10 bestanden, netto ongeveer −3.300 regels.

- Branchcommits `265a5f7` en `6d6972e`; merge-commit `28a207f`.
- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`. Volledige integratiesuite op `265a5f7`: 66 geslaagd in 50,96 s.
- `verify-f2.6.sh`, `verify-backup.sh` en `verify-invoerbehoud.sh` op `6d6972e`: exit 0.
- aimm-dev na de deploy: migratie 0036, tabel weg; de zes afgeleide Ahold-boekjaren (2020–2025) en
  hun 24 kwartalen gelijk aan de oude opgeslagen kalender.
- Niet gedraaid (betaald, op aanvraag): de live-scripts; het nieuwe ESEF-importblok in
  `verify-documentcijfers-live.sh` voor 2021–2023 is onbeproefd.
- Release-log `artifacts/release-20261201T225912Z.log`; deploy-log `artifacts/deploy-20261201T225920Z.log`.
- `DEPLOY GESLAAGD: aimm-dev op 28a207f`.

## Marktgegevens aanvullen (05)

Eerste analyse opstellen vult ontbrekende marktbegrippen eerst aan: één zoekbeurt (WebSearch en WebFetch),
AIMM haalt de bron zelf op, kiest de passage met het brongetal, controleert waarde = brongetal na omzetting,
legt de waarneming vast en maakt een snapshot op dezelfde peildatum. Looprun 275 (Build, review R1/R2,
herstel) is na vier mislukte live ketenproeven gestopt; afgemaakt in `fa6175b` (WebFetch voor de
marktzoekbeurt), `c41c0d3` (geen rij- en kolombinding meer) en `a22d389` (spec resultaat 3).

- Merge-commit `d3b145f`; release zonder review na R2, op akkoord van Erwin.
- Gerichte tests `tests/test_marktgegevens.py`: 14 geslaagd; ruff schoon.
- Live in de acceptatieomgeving: eerste analyse Ahold `gereed` (run `ceb4b510`), vijf marktwaarden;
  belastingtarief 0,258. Rente en ERP kwamen uit de poging op `fa6175b`.
- Niet gedraaid op `fa6175b`–`a22d389`: `check.sh`, integratiesuite en een volledige ketenproef vanaf nul.
- Release-log `artifacts/release-20261202T010330Z.log`; deploy-log `artifacts/deploy-20261202T010338Z.log`.
- `DEPLOY GESLAAGD: aimm-dev op d3b145f`.
