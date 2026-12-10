# AIMM

Fase 1 (ontwikkelfundament): een Next.js-pagina toont via FastAPI een fictief aandeel
uit PostgreSQL en laat het hernoemen, na ontgrendelen met één API-sleutel. Alles draait
in Docker; op de host zijn alleen Git en Docker Engine met Compose v2 (BuildKit) nodig,
geen host-Python, -Node of -database.

Leesroute en agentregels: [CLAUDE.md](CLAUDE.md). Technische inrichting:
[implementatieplan](project/aimm_implementation_plan.md). Voortgang:
[todo](project/aimm_todo.md).

## Opbouw

| Pad | Inhoud |
|---|---|
| `backend/` | FastAPI, SQLAlchemy, Alembic; `aimm.securities`, `aimm.backups`, `aimm.evidence` en `aimm.equity_intelligence` (modules) en `aimm.application` (HTTP, toegang, CLI, samenstelling) |
| `frontend/` | Next.js App Router. `src/lib/api-client.ts` is de enige API-client en `src/generated/` bevat het OpenAPI-schema, de API-typen en de begripsnamen uit de catalogus. |
| `docker/` | Dockerfiles (`tooling`-, `lockcheck`-, `app`-, `test`- en `e2e`-stage; `db.Dockerfile` met de stages `db` en `backup`), `setup-env.sh`, `db-init.sh` (databaserollen), `backup.sh` (back-updienst) en `eodhd-search.env` (leverancierssleutel naar `api`, alleen als `.env` er een heeft) |
| `scripts/check.sh` | Laag 1 in één commando, ook in CI; controleert ook dat elk verify-script in `verify-select.sh` staat |
| `scripts/test-databases.sh` | Maakt ontbrekende werkerdatabases van de parallelle integratietests op een bestaand volume ([Integratietests](#integratietests)) |
| `scripts/api-types.sh` | OpenAPI-export en TypeScript-typen; `--check` is de driftcontrole |
| `scripts/verify-1b.sh` | Laag-2-verificatie van fase 1 in één doorloop, op de host of in de runner |
| `scripts/verify-backup.sh` | Laag-2-verificatie van de databaseback-up, inclusief herstel van een EODHD-dataset |
| `scripts/verify-lib.sh` | Gedeelde logica van de verify-scripts: wegwerpproject, opruimen op projectlabel en de gecommitte bronversie (`source_commit`) |
| `scripts/verify-live-lib.sh` | Uitbreiding voor live-proeven; bewaart met `keep_project` project en env-bestand na `--keep` |
| `scripts/verify-select.sh` | Drukt af welke controles een branch nodig heeft (uit `git diff main...HEAD`); de enige koppeling tussen paden en controles |
| `scripts/verify-cleanup.sh` | Toont verlaten wegwerpprojecten van hard gestopte verify-runs (geen lock op het log, ouder dan `--max-age`, standaard twee uur) en projecten die een live-proef met `--keep` bewaarde; `--apply` ruimt ze op, met het bewaarde env-bestand |
| `scripts/deploy.sh` | Brengt aimm-dev na een merge naar de stand van `main` ([Bijwerken na een merge](#bijwerken-na-een-merge-aimm-dev)) |
| `scripts/verify-deploy.sh` | Laag-2-verificatie van `deploy.sh` in een wegwerpproject, nooit op aimm-dev |
| `scripts/verify-compose-setup.sh` | Laag-2-verificatie van `.promptmanager/compose-setup.sh` in een wegwerpclone ([PromptManager-worktree](#promptmanager-worktree)) |
| `scripts/verify-acceptance-start.sh` | Laag-2-verificatie van `.promptmanager/acceptance-start.sh` in een wegwerpclone met een nagebootste `docker` ([PromptManager-worktree](#promptmanager-worktree)) |
| `scripts/verify-f2.6.sh` | Laag-2-verificatie van de EODHD-import met een nepleverancier (F2.6) |
| `scripts/verify-invoerbehoud.sh` | De enige browserproef: onopgeslagen notitietekst overleeft een 401 en ontgrendelen, en een open blok in Bevestiging houdt zijn invoer bij een mislukte herlezing; nagebootste API via `scripts/invoerbehoud.mjs` in de `e2e`-container |
| `scripts/verify-f2.9-live.sh` | ESEF-bronregel op echte data via de API van het dossier: boekjaren uit de filing, controles, documentconflict, gebonden keuze, herstel en onveranderlijke snapshots (F2.9), met ESEF-filing 23719 en één EODHD-request voor `AD.AS`, alleen op aanvraag; vraagt `EODHD_API_KEY` |
| `scripts/verify-document-url-live.sh` | Document toevoegen vanaf een URL met een officiële Ahold-PDF en RFC 9110, plus twee geweigerde interne adressen; alleen op aanvraag, zonder sleutel |
| `.githooks/` | `pre-commit` (geen code op `main`); actief via `git config core.hooksPath .githooks` |
| `.promptmanager/compose-setup.sh` | `.env` van een PromptManager-worktree met de Compose-projectnaam van PromptManager |
| `.promptmanager/acceptance-start.sh` | Acceptatieomgeving van een loop van PromptManager: stack met seeddata of de proefdata van de opdracht, en de URL als laatste regel |
| `compose.yaml` | Diensten `db`, `api`, `web`, `backup` en de eenmalige `migrate`, `test` en `e2e` |
| `.github/workflows/check.yml` | Lichte CI bij elke push: `scripts/check.sh` |

| Dienst | Bereikbaarheid |
|---|---|
| `web` | `127.0.0.1:<AIMM_WEB_PORT>`; stuurt `/api/v1/*` door naar `api` |
| `api` | Alleen intern (`api:8000`); ook `/health/live` en `/health/ready`; documenten in het eigen volume `documents` |
| `db` | `127.0.0.1:<AIMM_DB_PORT>` voor een databaseclient op de host; eigen volume `db-data` per Compose-project |
| `backup` | Geen poort; schrijft naar het volume `backups` van het project, alleen bij main naar het hostpad `AIMM_BACKUP_DIR` ([Back-up en herstel](#back-up-en-herstel)); leest `documents` alleen |
| `migrate`, `test`, `e2e` | Alleen eenmalig (profiel `tools`): `docker compose run --rm <dienst>`; `e2e` is de Node- en Chromium-runtime voor de hulpscripts van de verify-scripts en draait geen testsuite |

`api`, `migrate`, `test` en `web` draaien als UID/GID 1000, `e2e` als `pwuser` (1001),
`db` direct als `postgres` (UID 999). `backup` draait als containerroot: op de rootless
agent-Engine is dat de Engine-gebruiker `pma-docker`, de eigenaar van de back-upmap van
main (UID 999 zou daar een sub-UID zijn). Geen enkele container heeft capabilities
(`cap_drop: [ALL]`, `no-new-privileges`), ook `backup` niet: root negeert daar geen
bestandsrechten en schrijft alleen in een map die van hem is.

Geen container krijgt een bind-mount van projectbestanden: de agent-Engine ziet de
projectpaden niet. Wat een container nodig heeft, komt via de buildcontext in de image
(`COPY`), ook `db-init.sh` en de lockfilecontrole. De enige bind-mount is
`AIMM_BACKUP_DIR` van main; `docker compose config` toont verder alleen volumes en een
leeg tmpfs op `/var/lib/postgresql` van `backup`. Dat pad is een `VOLUME` van de
postgres-image; zonder die mount kreeg elke back-upcontainer een anoniem volume.

Databaserollen: `migrate` en `backup` gebruiken `POSTGRES_USER` (eigenaar van schema's en tabellen);
`api` en de seed gebruiken `aimm_app` zonder superuser- of migratierechten. Integratietests
gebruiken de aparte database `aimm_test` met gebruiker `aimm_test`. Elke rol mag alleen
met zijn eigen database verbinden. `docker/db-init.sh` (in de image `<project>-db`) maakt de
rollen bij een nieuw volume.

Alleen in een geïsoleerde testomgeving (een worktree of een verify-wegwerpproject, met
`AIMM_DB_TEST_AS_APP=1`) mag `aimm_test` met `SET ROLE` omschakelen naar `aimm_app`, zodat een
integratietest de code met de productierechten draait. Het lidmaatschap heeft geen overerving
en geen `ADMIN`: `aimm_test` krijgt zelf geen apprechten, ook geen toegang tot de
applicatiedatabase. `setup-env.sh` zet de vlag nooit in de `.env` van main, ook niet via een
ander pad of een symlink ernaartoe, en niet in een env-bestand van project `aimm-dev`;
`--project aimm-dev` weigert het. Staat de vlag toch aan voor `aimm-dev`, of zonder
projectnaam, dan weigert `docker/db-init.sh` de initialisatie van een nieuw volume vóórdat er
een rol bestaat. Een volume van vóór deze inrichting krijgt het eenmalig met de hand,
alleen in een worktree en nooit voor `aimm-dev`; controleer eerst `COMPOSE_PROJECT_NAME` in
`.env`:

```sh
sh docker/setup-env.sh   # vult AIMM_DB_TEST_AS_APP=1 aan in de .env van een worktree
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "GRANT aimm_app TO aimm_test WITH ADMIN FALSE, INHERIT FALSE, SET TRUE"'
```

Zonder dat lidmaatschap faalt de integratietest die het verwijderen als `aimm_app` draait.


### Huisstijl

De schermen volgen de huisstijl van aim_old in gewone CSS: één `frontend/src/app/globals.css`
met de tokens als custom properties (licht en, via `prefers-color-scheme`, donker) en een
kleine set klassen (`card`, `btn`, `badge`, `table` en dergelijke). Kleuren staan alleen in
die tokenblokken (en in het logo `frontend/src/app/icon.svg`); de rest gebruikt de tokens.
Inter en IBM Plex Mono komen lokaal uit de `@fontsource`-pakketten; de browser vraagt geen
lettertype bij een andere host op.

De regels voor schermen en teksten staan in [`.claude/rules/ui.md`](.claude/rules/ui.md).

## Installatie en start

Alle commando's vanuit de worktree-root, op de host of in de PromptManager-runner
(daar wijst `DOCKER_HOST` naar de agent-Engine).

```sh
sh docker/setup-env.sh                   # maakt een ontbrekende .env, of vult ontbrekende geheimen aan
docker compose build                     # bouwt backend- en web-image
docker compose up -d db
docker compose run --rm migrate          # lege database naar head
docker compose run --rm api aimm seed    # fictief demo-aandeel; herhaalbaar
docker compose up -d web api backup
docker compose ps
```

Open daarna de URL die `setup-env.sh` toont: `http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>`
(main: <http://aimm-dev.localhost:8504>). `*.localhost` wijst in de browser naar
127.0.0.1. Gebruik deze hostnaam en niet `127.0.0.1`: de API accepteert wijzigende
browserrequests alleen van die origin, en de sessiecookie hoort bij die host.

De pagina vraagt eerst om de API-sleutel: de waarde van `AIMM_API_KEY` in `.env`
(bijvoorbeeld `grep '^AIMM_API_KEY=' .env`). Na ontgrendelen bewaart de browser een
HttpOnly-cookie voor `/api/v1` (standaard 30 dagen); "Vergrendelen" wist die. Lokale
clients gebruiken `Authorization: Bearer <sleutel>`.

Voor elke nieuwe `.env` bepaalt het [setupscript](docker/setup-env.sh) de projectnaam;
dat script beheert de naamformule. Ook een clone in een map `aimm` krijgt een eigen
naam. `aimm-dev` blijft alleen bestaan via de bestaande `.env` van main; setup
genereert die naam nooit. De korte padhash beperkt botsingen tussen nieuwe projecten,
maar sluit ze niet volledig uit.
Web- en databasepoort vormen een paar: `AIMM_DB_PORT` = `AIMM_WEB_PORT` + 10000. Het
script kiest het eerste paar vanaf 8505/18505 waarvan geen van beide poorten in de
`.env` van een andere worktree staat en dat Docker op 127.0.0.1 kan publiceren. Dat
toetst een korte probecontainer met de `db`-image, zodat het ook in de runner klopt
(die ziet de hostpoorten niet). Is Docker onbereikbaar, dan stopt het script zonder
`.env`. De `.env` krijgt rechten 600, een willekeurig databasewachtwoord en drie
geheimen van 256 bits: `AIMM_API_KEY`, `AIMM_DB_APP_PASSWORD` en
`AIMM_DB_TEST_PASSWORD`. Bestaat `.env` al, dan voegt het script alleen ontbrekende
geheimen en een ontbrekende `AIMM_DB_PORT` (webpoort + 10000, alleen als die vrij is)
toe; elke bestaande waarde blijft. Na het toevoegen van `AIMM_DB_PORT` maak je alleen
`db` opnieuw aan: `docker compose up -d --no-deps db`; het volume blijft.

**Van stap 1a naar 1b:** de databaserollen ontstaan alleen bij een nieuw volume. Een
volume uit 1a (alleen fictieve data) vervang je met `docker compose down --volumes`,
daarna de stappen hierboven.

### PromptManager-worktree

Bij `worktree/create` draait PromptManager in de nieuwe worktree
`sh .promptmanager/compose-setup.sh <naam>` en verwijdert het bij `worktree/remove` het
Compose-project met die naam (containers, netwerk, volumes en gebouwde images). Het
[script](.promptmanager/compose-setup.sh) start niets: het zorgt via `setup-env.sh`
alleen voor een `.env` met `COMPOSE_PROJECT_NAME=<naam>`. Uit de `.env` van de hoofdmap
neemt het alleen de EODHD-sleutel over (de laatste niet-lege `EODHD_API_KEY`), zodat zoeken
en importeren in de worktree werken; een niet-lege sleutel in de worktree blijft staan. De
waarde komt nooit in de uitvoer. Een bestaande `.env` met die
naam wordt aangevuld; een `.env` met een andere naam (bijvoorbeeld gekopieerd van main)
wordt eerst `.env.voor-compose-setup`. In de hoofdmap weigert het script. Mislukt de
setup, herstel dan de oorzaak en kies **Retry Setup** in het Worktrees-paneel. Wanneer
je zelf nog moet opruimen: [werkwijze](.claude/rules/workflow.md#branches-en-worktrees).
`sh scripts/verify-compose-setup.sh` toetst het script in een wegwerpclone.

Voor een loop start PromptManager na een geslaagde review
`sh .promptmanager/acceptance-start.sh <naam>` met alleen `PATH`, `HOME` en `DOCKER_HOST`.
Het [script](.promptmanager/acceptance-start.sh) weigert in de hoofdmap, bouwt `db`, `api` en
`web`, migreert en start `api` en `web` met `--wait`; `backup` start niet. Heeft de opdracht
in `PROMPTMANAGER_TASK_PATH` onder ‘Acceptatietest eigenaar’ (`spec.md`) of ‘Acceptatie’
(`report.md`) een regel `` `sh scripts/verify-<naam>-live.sh --acceptatie` ``, dan draait de hook
dat script eenmaal (log `artifacts/acceptatie/verify-<naam>-live.log`); het leegt en vult de
omgeving. Anders draait `aimm seed` en blijft bestaande data staan. De laatste regel is
`ACCEPTANCE_URL=http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>`. De omgeving heeft de eigen geheimen
van de worktree, geen geheimen van aimm-dev, behalve de EODHD-sleutel en de Claude-login.
`sh scripts/verify-acceptance-start.sh` toetst de hook met een nagebootste `docker`.

## Bijwerken na een merge (aimm-dev)

Na een merge naar `main` en de push, in de hoofdmap:

```sh
sh scripts/deploy.sh
```

**Waar:** aimm-dev draait op de agent-Engine. Draai de deploy daarom in de
PromptManager-runner (daar wijst `DOCKER_HOST` naar de agent-Engine), of op de host met
`DOCKER_HOST` naar die Engine. De standaard-Docker van de host is een andere Engine.

Die plek is bewust gekozen: zo kan PromptManager de containers van AIMM bouwen, deployen
en beheren. AIMM zelf heeft PromptManager niet nodig: de containers hebben geen mount,
database of credentials van PromptManager, en aimm-dev blijft draaien als PromptManager
stopt. De agent-Engine is een losse rootless Docker-daemon op de host (gebruiker
`pma-docker`); zonder die Engine draait aimm-dev niet. `docker ps` zonder meer kijkt naar de
standaard-Engine en toont aimm-dev dus niet. Zo zie je de containers:

```sh
docker --context pma-agent ps
```

Het script weigert zonder iets te wijzigen (exit 2) buiten de hoofdmap (in een
gekoppelde worktree), buiten branch `main`, met lokale wijzigingen in de deploy-invoer,
of als `main` afwijkt van `origin/main`; daarvoor haalt het eerst `origin/main` op.
De deploy-invoer bestaat uit de buildcontext uit [.dockerignore](.dockerignore),
`compose.yaml` en alles onder `docker/`. Elk ongecommit of ongevolgd pad daarin
blokkeert, ook Markdown. Andere lokale bestanden blijven onaangeroerd; zie
[release](#release-voor-de-lus-van-promptmanager).
Het weigert ook als `.env`
`AIMM_BACKUP_DIR` zet (alleen de echte instantie) en het volume
`<COMPOSE_PROJECT_NAME>_db-data` niet bestaat op de bereikte Engine: dan is het de
verkeerde Engine, en zonder die weigering zou het een lege aimm-dev starten. De melding
noemt `DOCKER_HOST`. Daarna:

1. **Back-up** via de back-updienst, zoals **Back-up maken** in het beheermenu, met de
   draaiende images; alleen als die slaagt gaat het verder. Een project zonder
   databasevolume of zonder schema heeft niets te back-uppen.
2. **Bouwen** (`docker compose build`), zonder de standaard provenance-attestatie, zodat
   een build met gelijke inhoud hetzelfde image-ID houdt.
3. **Vooruit migreren**: `db` starten en `docker compose run --rm migrate`.
4. **Starten** met `up -d --wait --remove-orphans`: `api` en `web` healthy, readiness
   `200`.
5. **Opruimen**: oude images van het project weg; daarna mogen er alleen de draaiende
   diensten en hun images zijn, anders faalt het script.

Bij een fout stopt het (exit 1) met de reden en het pad van de back-up (bij main in
`/srv/aimm-backups`). Er volgt geen automatisch herstel: herstel handmatig via het
beheermenu ([Back-up en herstel](#back-up-en-herstel)). Een tweede run zonder nieuwe
commits verandert niets behalve een nieuwe back-up. Log: `artifacts/deploy-<UTC>.log`.

`sh scripts/verify-deploy.sh` toetst dit in een wegwerpproject (log
`artifacts/verify-deploy-<UTC>.log`, de deploylogs als `…-deploy-<n>.log`). Het draait
`deploy.sh` in een clone van de gecommitte HEAD op `main`, met een lokale bare
repository als `origin`: de weigering bij `AIMM_BACKUP_DIR` zonder databasevolume
(geen container, volume of image), eerste deploy op een leeg project, testdata, een tweede
deploy (data intact, één back-up erbij, schema op head, containers en images gelijk),
met gewijzigde en niet-gevolgde Markdown buiten de buildcontext, de weigeringen zonder
enige wijziging, ook met `--check`, een deploy na een nieuwe commit (oude image
weg) en een mislukte migratie (stopt met het pad van de back-up; schema, `api` en data
ongewijzigd).

**`--require-backup`.** Met `sh scripts/deploy.sh --require-backup` is een deploy
zonder back-up een fout: zonder databasevolume weigert het script (exit 2, niets
gewijzigd), bij een database zonder schema stopt het vóór het bouwen (exit 1). Zonder
de vlag blijft het gedrag hierboven. De succesregel is
`DEPLOY GESLAAGD: <project> op <korte-sha>; back-up: <notitie>`.

**`--check`.** `sh scripts/deploy.sh --check [--require-backup]` controleert alleen
dezelfde voorwaarden en eindigt met exit 0 of de weigering (exit 2). Het bouwt, start,
migreert en back-upt niets en schrijft geen log. Het eist niet dat `main` gelijk is
aan `origin/main`; dat controleert de echte deploy na de push.

### Release voor de lus van PromptManager

De lus van PromptManager roept `release_command` uit [.ai/loop.json](.ai/loop.json) aan
in de hoofdmap en leest exitcode en log:

```sh
sh scripts/release.sh <branch>    # merge, push, deploy
```

Buiten de lus draait [`/merge-deploy`](.claude/skills/merge-deploy.md) hetzelfde script in de
PromptManager-runner. Het [script](scripts/release.sh) houdt een kleine kern aan:

1. Vooraf: de hoofdmap staat op `main`, gelijk aan of voor op `origin/main`; het nieuwste
   `artifacts/deploy-*.log` is geslaagd; `sh scripts/deploy.sh --check --require-backup`
   slaagt (geen ongecommitte deploy-invoer, zie [Bijwerken na een merge](#bijwerken-na-een-merge-aimm-dev)).
2. `git merge --no-ff`. Git weigert zelf bij een conflict (exit 3) of als de merge lokaal
   werk zou overschrijven (exit 2); een genegeerd lokaal bestand op een pad dat de branch
   schrijft, weigert het script zelf (exit 2). Ander lokaal werk blijft staan.
3. `check.sh` alleen als het mergeresultaat buiten `*.md` afwijkt van de branch: dan heeft
   `main` intussen code gekregen en is de combinatie nog niet gecontroleerd. Anders is de
   branch al gecontroleerd; CI draait `check.sh` na de push.
4. `git push origin main`; bij een rode `check.sh` of push gaat `main` terug naar
   `origin/main`.
5. `sh scripts/deploy.sh --require-backup`, met `deploy.sh` uit het gepushte resultaat.

Een herhaalde aanroep is veilig: zit de branch al in `main`, dan volgt geen nieuwe merge;
een niet-gepushte `main` wordt gepusht en de deploy volgt als het nieuwste deploylog de
branch nog niet bevat. Is het nieuwste deploylog niet geslaagd, controleer dan eerst de
instantie en deploy buiten de lus met `sh scripts/deploy.sh --require-backup`. Een
merge terugzetten gaat met een gewone revert op een branch en dezelfde release.

| Exit | Betekenis |
|---|---|
| `0` | Geslaagd; de uitvoer bevat de succesregel van `deploy.sh` |
| `1` | Fout na een wijziging (`check.sh` rood, push of deploy mislukt); een lokale merge is ongedaan gemaakt, een push niet |
| `2` | Geweigerd, niets gewijzigd |
| `3` | Mergeconflict, niets gewijzigd; werk de branch bij met `main` |

Log: `artifacts/release-<UTC>.log`, plus het deploylog. `sh scripts/verify-release.sh`
toetst `release.sh` en `--require-backup` in een wegwerpproject en een wegwerpclone
(log `artifacts/verify-release-<UTC>.log`).

## Database vanaf de host

`db` publiceert PostgreSQL alleen op `127.0.0.1:<AIMM_DB_PORT>` (main: 18504), zodat
een client op dezelfde machine, zoals DBeaver, rechtstreeks verbindt:

| Veld | Waarde |
|---|---|
| Host | `127.0.0.1` |
| Poort | `AIMM_DB_PORT` uit `.env` |
| Database | `aimm` |
| Gebruiker | `aimm` met wachtwoord `POSTGRES_PASSWORD` (eigenaar, migratierechten), of `aimm_app` met `AIMM_DB_APP_PASSWORD` voor alleen applicatierechten |

De databases `aimm_test` en `aimm_test_gw0` t/m `aimm_test_gw3` (gebruiker `aimm_test`)
zijn van de integratietests; die wissen daar hun gegevens. Vanuit de PromptManager-runner
is `127.0.0.1` van de host niet bereikbaar; gebruik daar `docker compose exec db psql -U aimm -d aimm`.

## Docker-commando's

| Handeling | Commando | Verwachte uitkomst |
|---|---|---|
| Tooling-image backend | `docker build --target tooling -t aimm-backend-tooling:py3.15.2-uv0.13.6 -f docker/backend.Dockerfile .` | Image gebouwd |
| Tooling-image frontend | `docker build --target tooling -t aimm-frontend-tooling:node26.13.0-pnpm12.16.1 -f docker/frontend.Dockerfile .` | Image gebouwd |
| App-images | `docker compose build` | `db` (image `<project>-db`: `postgres:18.6-trixie` met `db-init.sh`), `api` (`<project>-backend`, ook voor `migrate`), `web` en `backup` gebouwd |
| Testimage | `docker compose --profile tools build test` | Daarnaast `<project>-backend-test` |
| Database starten | `docker compose up -d db` | `db` wordt `healthy` |
| Migreren | `docker compose run --rm migrate` | `Running upgrade  -> 0001`, `0001 -> 0002`, `0002 -> 0003`, `0003 -> 0004` en `0004 -> 0005`; een volgende run toont geen upgrade |
| Seeden | `docker compose run --rm api aimm seed` | `Seed gereed: AIMM-DEMO 'AIMM Demo-aandeel' (id …)`; herhalen geeft hetzelfde id en laat een gewijzigde naam staan |
| Applicatie starten | `docker compose up -d web api backup` | `api` en `web` worden `healthy`; `backup` draait en maakt de dagelijkse back-up |
| Integratietests | `docker compose run --rm test` | Vier werkers met elk een eigen testdatabase, of serieel op `aimm_test`; wist alleen daar ([Integratietests](#integratietests)) |
| Status en logs | `docker compose ps`, `docker compose logs api web` | Requestregels met request-ID, zonder payloads, headers of cookies |
| Readiness | `docker compose exec web node -e "fetch('http://api:8000/health/ready').then(async (r) => console.log(r.status, await r.text()))"` | `200 {"status":"ready"}`; zonder database of migratie `503 {"status":"not_ready"}` |
| Stoppen | `docker compose down` (zonder `--volumes`) | Containers en netwerk weg; de volumes (`db-data`, `documents`, `backups`) blijven |

### Verificatie in één commando

```sh
sh scripts/verify-1b.sh              # standaard: met buildcache
sh scripts/verify-1b.sh --no-cache   # schone proef: alle images zonder buildcache
```

De standaardrun hergebruikt de buildcache en laat de Engine daardoor niet groeien.
Gebruik `--no-cache` alleen als bewijs van een schone installatie: die run bouwt de
app-images opnieuw en vult de buildcache opnieuw. Builds daarna gebruiken de nieuwe
dependencylagen; de draaiende images van `aimm-dev` delen die pas na hun volgende build.

Images van verschillende projecten delen hun lagen alleen via de buildcache: een stap
die opnieuw draait, levert een nieuwe laag op, ook bij gelijke inhoud. Daarom kopiëren
de Dockerfiles manifest en lockfile via de stage `manifests` (vaste modus 644, zodat
de umask van de checkout de cachesleutel niet verandert), en bestaan de e2e-images
alleen tijdens een run van een verify-script. De Playwright-basis blijft
één keer in de buildcache (±3,6 GB); `docker builder prune` ruimt die met alle andere
ongebruikte buildcache op, waarna de volgende e2e-run hem opnieuw downloadt.

Het script draait in een eigen wegwerpproject `aimm-verify-<utc>-<hex>` met een eigen
env-bestand (`artifacts/.verify-1b-<UTC>.env`, rechten 600, nieuwe geheimen) en het
eerste vrije poortpaar vanaf 8600 (web) / 18600 (db), gereserveerd met een containernaam
(`aimm-verify-poort-<webpoort>`), zodat gelijktijdige runs niet dezelfde poorten kiezen.
Dat env-bestand schrijft hetzelfde [setupscript](docker/setup-env.sh) als voor een
worktree, met `--env-file`, `--project` en `--port` (inclusief de poortprobe), zodat
verify ook dat pad dekt. Elke Compose-aanroep krijgt expliciet `-p` en
`--env-file`; de `.env`, containers en het volume van je werkinstantie (`aimm-dev` of
een worktree) leest of raakt het niet, die blijft gewoon draaien. Het toetst de kern van
fase 1a en 1b: de app-images (bouwen terwijl er geen database of API draait), migratie
op een lege database tot de head en een tweede migratie zonder wijziging,
databaserollen, alleen `web` en `db` gepubliceerd en beide uitsluitend op 127.0.0.1,
`web` zonder sleutel of database-URL, seed twee keer zonder tweede effect of
overschreven naam, toegang via de proxy van `web` (zonder sleutel 401, vreemde Origin
403, sleutel en cookie 200), persistentie na `down`/`up` en geen geheimen in logs.
Lockfiles, de seedtransactie en de toegangsregels zelf toetsen `check.sh` en de
integratiesuite. HTTP-verzoeken gaan via servicenamen in het stacknetwerk, vanuit een
wegwerpcontainer van de web-image, zodat het script ook in de runner werkt. Sleutel en
cookie gaan alleen via de omgeving naar die containers en komen niet in het log.

Het stopt bij de eerste afwijking met exitstatus 1 en schrijft alles met tijdstempels
naar `artifacts/verify-1b-<UTC>.log`, bij een fout
aangevuld met `docker compose ps -a` en `docker compose logs`. Na afloop, ook na een
afwijking of afbreken, verwijdert het containers, netwerk, volume en images van het
wegwerpproject en het env-bestand, en controleert dat er niets van over is (anders
exitstatus 1). De buildcache blijft. Het script gebruikt
naast Docker en Compose alleen `git` (alleen-lezen) en `base64`.

Wijzig je code, bouw dan alleen de betrokken image opnieuw en vervang die container,
bijvoorbeeld `docker compose build api && docker compose up -d api`. Starten werkt
dependencies nooit bij; de database blijft in zijn volume.

## Echte aandelen en identiteit (basis F2.1)

Via **Aandeel aanmaken** voer je onderneming, naam, ISIN en minstens één notering in,
en kies je de aandelenklasse uit een vaste lijst: `Gewoon`, `Preferent`, `Klasse A`,
`Klasse B` of `Certificaat` (ADR's en andere certificaten). De server weigert bij het
aanmaken elke andere waarde (422); een bestaand aandeel met een afwijkende of lege
aandelenklasse blijft ongewijzigd leesbaar. Elke notering heeft een MIC, ticker, ISO 4217-valuta en koerseenheid:
het aantal valuta-eenheden per koerspunt (bijvoorbeeld `1` EUR of `0.01` GBP voor
pence). MIC krijgt een vormcontrole van vier letters/cijfers; er is geen beursregister
of leveranciersaanroep. De valutacodes komen uit het gelockte pakket `iso4217`.

Een optionele leveranciersidentifier hoort bij één notering en heeft leverancier,
code, begindatum en eventueel een einddatum (inclusief). De leverancier wordt naar
kleine letters omgezet; de code behoudt hoofdletters. Leverancier plus code is uniek,
ook bij een beëindigde geldigheid. Een effect heeft per leverancier hooguit één geldige
identifier: binnen één effect overlappen de geldigheidsperioden van twee identifiers van
dezelfde leverancier nooit, ook niet op verschillende noteringen. Een periode zonder
einddatum loopt door; aansluitende perioden mogen. Het aanmaakformulier biedt één
identifier per notering aan.

`POST /api/v1/securities` maakt het geheel atomair aan en bevestigt na commit (`201`).
Ongeldige identiteit geeft `422`; bestaande ISIN, beurs/ticker of leverancier/code, en
overlappende identifiers van één leverancier in de aanvraag, geven `409`, zonder
gedeeltelijk dossier. OpenAPI beschrijft de velden. Het dossier op
`/aandelen/<effect-UUID>` toont de opgeslagen identiteit en alle noteringen. Elke
onderneming, elk effect en elke notering heeft een eigen stabiele UUID; de ISIN is
bovendien uniek. De oude platte noteringsvelden in het API-antwoord vertegenwoordigen
de eerste notering op UUID-volgorde; `listings` bevat alle noteringen.

Migratie `0004` behoudt fictieve gegevens en hun UUID's; ze krijgen geen verzonnen
ISIN. Deze migratie is uitsluitend vooruit: herstel vraagt een back-up die past bij
de applicatieversie. Validatie, unieke identiteit, gelijktijdige duplicaten en behoud
van bestaande gegevens bij migratie dekken de tests
(`docker compose run --build --rm test`).

## Aandeel zoeken bij het aanmaken (F2.1)

Boven het formulier op `/aandelen/nieuw` zoekt **Zoeken** (klik of Enter) bij EODHD op
naam, ticker of ISIN; typen alleen doet niets. Eén zoekopdracht is precies één
leveranciersrequest (`search/<term>`, `type=stock`, hoogstens 50 treffers) via
`GET /api/v1/securities/search?q=<term>`, na ontgrendelen. De zoekterm is na trimmen 2 tot
en met 100 tekens; anders volgt 422 zonder request.

Kies bij **Beurs** een beurs om direct haar notering te zien, ook als die daar niet
primair is. **Alle beurzen** is de standaard. Een beurskeuze gaat als `exchange` mee
in dezelfde zoekopdracht, bijvoorbeeld `exchange=AS` voor Euronext Amsterdam.

**Notering kiezen** toont alleen gewone aandelen, per ISIN gegroepeerd in de volgorde
van de API, met naam, ISIN en land. Een ADR heeft een eigen ISIN en dus een eigen groep. Per
notering staan beurs (naam, beurscode en MIC), ticker en de laatste slotkoers met valuta en
datum (`previousClose`, `previousCloseDate`, `Currency` zoals geleverd, ook `GBX`): de gekozen
notering bepaalt welke koersen AIMM importeert. Per onderneming staat eerst de primaire
notering; de andere staan achter **{n} andere noteringen tonen**. Eén rondje geldt voor alle
ondernemingen en niets is vooraf gekozen. **Aandeel aanmaken** onder de tabel slaat de
gekozen notering en de leveranciersidentifier op (`eodhd`, code zoals `AD.AS`, geldig
vanaf vandaag in UTC). **Gegevens wijzigen** opent de ingevulde velden. Het dossier opent na
opslaan met `?inrichten=start`, dat Inrichten één keer laat vaststellen en daarna uit het
adres verdwijnt.

De aandelenklasse begint op **Gewoon**; kies zelf een andere bij een preferent aandeel of
certificaat, want ook die kan bij de leverancier als `Common Stock` terugkomen. Voor `GBX`,
`GBp` en `ZAc` vult AIMM de hoofdvaluta in met koerseenheid 0,01. Ontbreekt de naam, valuta
of koerseenheid, dan staan de velden direct open.

Voor beurscodes met één bekende MIC vult AIMM de MIC in. Bij een ontbrekende MIC, zoals bij
`MSFT.US`, vraagt **Aandeel aanmaken** de MIC op bij EODHD via
`GET /api/v1/securities/search/mic?code=<code>` en stuurt die mee
bij het opslaan. Als de opvraag mislukt, opent AIMM de velden met de foutmelding en de focus
op **Beurs (MIC)**. De andere waarden blijven ingevuld.

**Gegevens zelf invullen** onder het zoekveld opent lege velden. Zonder EODHD-code is de
MIC verplicht. Zonder sleutel (503) of bij een fout of onleesbaar antwoord van de
leverancier (502) meldt het zoekvak dat. Als Gegevens dicht is, verwijst de melding naar
**Gegevens zelf invullen**. Reeds ingevulde gegevens blijven staan.

## Rapportage-identiteit op de dossierpagina

Gedeponeerde rapportages worden gevonden via de **rapportagebron**: per regio een adapter
(eerst ESEF: GLEIF en filings.xbrl.org, openbaar en zonder sleutel). Daarvoor heeft de
notering een identifier van die bron nodig; voor Europa `esef` met de LEI als code.

Inrichten vraagt na het aanmaken of met **Zoeken bij het register**
`POST /api/v1/securities/<id>/reporting-identity/establish` aan. AIMM zoekt met de
ondernemingsnaam en ISIN. Bij een voorgeselecteerde kandidaat en doelnotering bevestigt
AIMM de identiteit en bewaart de juridische naam uit GLEIF. Heeft geen kandidaat
rapportages, dan legt AIMM de datum vast waarop het aandeel zonder ESEF verdergaat.
Anders kiest de belegger in de kandidatentabel of gebruikt **Geen van deze: verder zonder
ESEF** (`POST /api/v1/securities/<id>/reporting-identity/without-esef`). Een bestaande
identiteit geeft bij beide routes 409. Na het bevestigen of verdergaan zonder ESEF start
de import. Tijdens de import toont **Activiteit** op het overzicht de voortgang per onderdeel.
Daar staan ook de laatste taken, eventuele foutredenen en nieuwe gegevens na het laatste snapshot.
Bij een bezoek aan een bestaand dossier opent Inrichten zonder zoekopdracht.

In Gegevens opent **Rapportage-identiteit zoeken** een zoekveld, voorgevuld met de
ondernemingsnaam. **Zoeken** doet `GET /api/v1/securities/<id>/reporting-identity/search?q=<naam>`:
drie requests buiten een transactie (GLEIF op naam, GLEIF op de ISIN van het effect, het
register voor alle kandidaten), en slaat niets op. Kandidaat is elke LEI uit beide
GLEIF-vragen, één keer per LEI; zo vindt de ISIN de onderneming ook als de naam afwijkt van
de juridische naam bij GLEIF. Per kandidaat staan identifier,
juridische naam, land, status en de controles **ISIN-koppeling** en **rapportages
aanwezig**. Kandidaten met beide controles staan bovenaan; precies één is voorgeselecteerd.
Een status anders dan `ACTIVE/ISSUED` krijgt een waarschuwing. Geen treffer, geen kandidaat
met ISIN-koppeling of meer dan één kandidaat met beide controles geeft een melding en geen
voorselectie. De zoekterm is na trimmen 2 tot en met 100 tekens; een effect zonder ISIN kan
niet zoeken. Een onbereikbare dienst geeft 503.

Heeft het effect meer noteringen, dan kies je de doelnotering; voorgeselecteerd is die met de
geldige `eodhd`-identifier. **Bevestigen** (`POST /api/v1/securities/<id>/reporting-identity`)
zet de identifier en de optionele juridische naam op die notering, geldig vanaf vandaag
(UTC) zonder einddatum. Een effect
heeft hooguit één geldige identifier per bron: een andere code op dezelfde notering of een
geldige identifier van de bron op een andere notering geeft 409, dezelfde opnieuw voegt
niets toe. Een bestaande identifier toont de actie en vervangt niets. Aandelenklassen
van dezelfde onderneming kunnen bij bevestigen dezelfde ESEF-LEI krijgen. De koersimport
gebruikt de EODHD-notering van het betreffende aandeel.

Zonder database, voor een controle in de runner:

```bash
cd backend && uv run --locked aimm identiteit zoek "Ahold Delhaize" --isin NL0011794037
```

Dit drukt de kandidaten met hun controles af (`*` = voorgeselecteerd) en slaat niets op.

## Gedeponeerde rapportages: ESEF-import

Met de `esef`-identifier importeren de dossierknop en de CLI de gedeponeerde jaarverslagen uit het openbare
register `filings.xbrl.org` (geen sleutel), voor de notering met precies één op vandaag
geldige `esef`-identifier:

```sh
docker compose run --rm api aimm import esef <effect-id>
docker compose run --rm api aimm import esef <effect-id> --force
docker compose run --rm api aimm import esef <effect-id> --filing <filing-ID>
```

Elke import vraagt eerst het register welke filings er zijn (zo wordt een nieuwe filing
ontdekt) en selecteert per boekjaar (periode-einde) van de laatste vijf afgesloten
boekjaren de filing met het laatste registratiemoment. Daarna haalt hij per geselecteerde
filing die niet actueel is (30 dagen) het xBRL-JSON-bestand op; `--force` haalt ook een
actuele filing op, `--filing` beperkt de import tot één filing uit de selectie. Bewaard
worden alleen `documentInfo`, de feiten met een eenheid en de feiten met een gemapt
concept (een gemapt geldbedrag zonder eenheid maakt de levering ongeldig; Ahold 2025: circa 110 kB in
plaats van 16 MB), met de hash van de volledige download, het filing-ID en de
`package_url` van het originele rapportpakket. Een filing met een andere LEI of met
fouten volgens het register mislukt met reden.

Elke filing publiceert in een eigen transactie: levering, waarnemingen en importregel
slagen samen of niet, en een gelijke inhoud maakt niets nieuws. De CLI drukt per filing
de uitkomst af en eindigt met exit 1 zodra een filing mislukt, het register onbereikbaar
is of er geen filings zijn; anders exit 0. Er loopt hoogstens één import tegelijk.

De normalisatie gebruikt de mappingtabel IFRS-ESEF (`IFRS_ESEF` in
`backend/src/aimm/evidence/normalization.py`): alleen niet-dimensionale jaarcijfers, met
begin- en einddatum inclusief, valuta uit het feit en als bronpad filing-ID, concept en
periode. Vergelijkende cijfers tellen als eigen waarnemingen van die filing. Het leespad
(`use_cases.company_reports`) toont per boekjaar de nieuwste geslaagd geïmporteerde filing
binnen het bereik van de laatste import, zonder netwerk; oudere en vervangen filings
blijven als historie bewaard. Of ESEF en EODHD dezelfde waarde geven, toont
[`aimm bevestiging`](#boekjaren-en-bevestiging-f29); welke waarde telt, bepaalt een
[keuze](#keuze-en-snapshot-f29).

| Controle | Commando |
|---|---|
| Aansluitproef met filing 23719 van Ahold uit het echte register, alleen op aanvraag | `sh scripts/verify-esef-live.sh` (log `artifacts/verify-esef-live-<UTC>.log`) |

## Boekjaren en bevestiging (F2.9)

Boekjaren komen uit de periodes van de actuele ESEF-filings, ook uit vergelijkende cijfers.
EODHD vult aan met jaarsleutels met een balanstotaal, een jaarresultaat en een valuta in beide
rijen. Die sleutels tellen zonder ESEF of meer dan 7 dagen na het nieuwste ESEF-jaareinde.
Er is geen opgeslagen kalender en niets te bevestigen. Elke jaarstroom van 364 tot en met 371 dagen is een
boekjaar; het label is het kalenderjaar met de meeste dagen. Wijken twee filings af over
hetzelfde jaar, dan telt de nieuwste en noemt de bron van het boekjaar de afwijking.
Kwartalen worden niet opgeslagen: actualiteit, rapporten zoeken en volgmoment berekenen ze ter
plekke uit het boekjaar (kwartalen van drie maanden als het boekjaar op een maandgrens loopt,
anders Q1 tot en met Q3 elk 13 weken en Q4 de rest). Dit commando en die van
[handmatige waarnemingen](#handmatige-waarneming-met-documentvindplaats-f29) gebruiken alleen
lokale gegevens, zonder leverancier of register:

```sh
docker compose run --rm api aimm bevestiging <effect-id>
```

- `bevestiging` geeft per begrip (catalogusvolgorde) en periode (chronologisch) één status,
  met de waarde en vindplaats per bron. De bronsoorten zijn `esef`, `eodhd` en `document`
  (de niet-ingetrokken handmatige waarnemingen). Gelijk is numeriek gelijk met dezelfde
  eenheid en valuta, zonder afrondingsmarge; over een periode bevestigt een documentwaarde een
  ESEF-, SEC- of EODHD-waarde ook als ze hooguit 0,5% afwijkt, en die bronwaarde blijft tellen;
  binnen die 0,5% van een gekozen waarde blijft de keuze tellen (bronregel `esef-leidend-7`). EODHD koppelt aan het boekjaar dat hooguit 7
  dagen van zijn sleutel eindigt, als precies één sleutel zo dichtbij ligt. ESEF en
  documenten koppelen op de echte datums: een stroom aan het boekjaar met dezelfde begin- en
  einddatum, een stand aan het einde van een boekjaar. Niets wordt gekozen of opgeslagen.
- Met een ESEF-waarde geldt bronregel **esef-leidend-4**: een eenduidige ESEF-waarde is
  **leidend** en telt automatisch, of **bevestigd** als EODHD of een document dezelfde
  waarde geeft. Een afwijkende EODHD-waarde is een informatieve melding, geen conflict. Bij
  een herpresentatie tussen filings telt de filing over de laatste verslagperiode; een
  melding noemt elke filing met haar waarde. Per periode-einde telt de laatst geregistreerde
  filing. Een afwijkende actieve documentwaarde is een **conflict**. Zonder ESEF gelden de regels van F2.9: **conflict** (twee waarden
  verschillen, ook binnen EODHD of de documenten), **bevestigd** (minstens twee
  bronsoorten, alle waarden gelijk) of **één bron**. Uitzondering: een EODHD-jaarwaarde
  zonder andere bron is **leidend** en telt automatisch. Een EODHD-kwartaalwaarde blijft
  **één bron**, behalve via de jaarsom: tellen de vier EODHD-kwartalen van een afgesloten
  boekjaar, elk zonder keuze, tweede bron of conflict en zonder twee gelijke, binnen de
  afrondingsmarge op tot de getelde jaarwaarde van
  ESEF of een document (ook een keuze daarvoor), dan zijn ze **leidend**. De marge is de som
  van de halve afrondingseenheden van de vijf getallen (ESEF volgens `decimals`, EODHD een
  half miljoen, een document nul); de melding zegt dat de jaarsom het totaal bewijst, niet
  elk kwartaal. Bij een begrip dat niet negatief kan zijn, mag een kwartaal daarbij geen
  waarde hebben: sluiten de aanwezige kwartalen, dan is het **afgeleid** met waarde nul en
  telt het in een nieuw snapshot. Bij een conflict noemt de reden de waarde per bronsoort.
- De uitvoer begint met de ESEF-controles (zie hieronder). Per combinatie volgen de
  bronwaarden, een informatief EODHD-verschil, de controles over die periode, een
  eventuele blokkade en de toepassing: telt de combinatie in een nieuw snapshot, en heeft
  ze aandacht nodig. Daarna de niet-gekoppelde waarden, het aantal bruikbare combinaties
  en het aantal per status.

**Rekencontrole op ESEF-filings.** Bij elk lezen controleert Evidence in de opgeslagen
levering van elke geselecteerde filing per jaarperiode en valuta
`Revenue − CostOfSales = GrossProfit`, met alleen niet-dimensionale IFRS-feiten. De
tolerantie is de som van de afrondingsafstanden (`0,5 × 10^(-decimals)` per feit, nul
zonder `decimals`). Uitkomst: `geslaagd`, `mislukt`, `fout` (een onleesbare waarde of
precisie, met vindplaats) of `niet uitvoerbaar` (een feit ontbreekt of is nil). `mislukt`
of `fout` in één filing blokkeert de automatische opname van `netto_omzet` en `brutomarge`
voor die periode, ook als een andere filing dezelfde waarde geeft. Een gelijke actieve
documentwaarde draagt één combinatie alsnog; de bevinding blijft zichtbaar. Andere
perioden en begrippen blijven bruikbaar. De controle verandert de import niet en doet geen
request; EODHD telt er niet in mee. Een geslaagde controle bewijst geen juiste tagbetekenis.

De notering per bron volgt dezelfde regel als de import: precies één geldige identifier.
Zonder identifier meldt de uitvoer dat die bron ontbreekt (exit 0). Met meer dan één
geldige identifier volgt exit 1 met de reden. Een onbekend effect geeft ook exit 1.

## Handmatige waarneming met documentvindplaats (F2.9)

Een handmatige waarneming vult een waarde aan of corrigeert er een, met een vindplaats in
een document van het effect: fysieke PDF-pagina of tekstpassage, vanaf 1. Een bron buiten
een PDF wordt eerst een document, bijvoorbeeld als aangeleverde tekst. De waarneming hoort
bij de onderneming van het effect; de leverancierswaarde blijft bestaan.

```sh
docker compose run --rm api aimm waarneming vastleggen <effect-id> --begrip netto_omzet   --periode 2024 --waarde 89356000000 --valuta EUR --document <document-id> --positie 3   --reden "Resultatenrekening jaarverslag 2025" [--corrigeert esef|eodhd]
docker compose run --rm api aimm waarneming intrekken <effect-id> <waarneming-id> --reden "tikfout"
```

- `waarneming vastleggen` toont het ID en de vastgelegde waarneming. Alleen begrippen met
  eenheid `bedrag` of `aantal`. De periode is het label van een actuele kalenderperiode
  (`2025` of `2025-Q1`); bij een stroom bewaart de waarneming begin en einde, bij een stand
  het einde. Een latere kalendercorrectie verschuift haar niet. De waarde is het volledige
  getal, zonder schaalfactor. Bij een bedrag is de valuta verplicht (drie hoofdletters), bij
  een aantal verboden. `--corrigeert` bewaart de betwiste waarde van die bron voor hetzelfde
  begrip en dezelfde periode uit de actuele bevestiging, met haar vindplaats; de status
  verandert daar niet door. Geweigerd, met de reden en exit 1: een onbekend begrip of een
  andere eenheid, geen getal, een negatieve waarde bij een niet-negatief begrip, een
  ontbrekende, ongeldige of verboden valuta, een label buiten de kalender, een document van
  een ander effect of een ingetrokken document, een positie onder 1 of boven het aantal
  pagina's of passages, een lege reden, en een correctie zonder (of met meer dan één
  verschillende) waarde van die bron.
- `waarneming intrekken` legt reden en moment vast; de waarneming blijft bewaard en telt
  niet meer mee in de bevestiging. Een waarneming van een andere onderneming of een al
  ingetrokken waarneming geeft exit 1.

`bevestiging` toont per documentwaarde de bestandsnaam met `p. <n>` of `passage <n>` en het
waarneming-ID, en bij een correctie de betwiste waarde met haar vindplaats. Een document
waarnaar een waarneming verwijst, wordt bij verwijderen ingetrokken (zie
[Documenten](#documenten-per-aandeel-f24)).

## Keuze en snapshot (F2.9)

Een snapshot legt per begrip en periode vast welke waarde een analyse gebruikt. Een waarde
met status **leidend** of **bevestigd** telt vanzelf, tenzij een ESEF-controle haar
blokkeert. Bij een **conflict** en bij **één bron** met een documentwaarde kiest de
eigenaar, met reden. Automatische selectie schrijft geen keuze. Ook deze commando's
gebruiken alleen lokale gegevens:

```sh
docker compose run --rm api aimm keuze vastleggen <effect-id> --begrip netto_omzet --periode 2024 \
  --bron esef|eodhd|document [--oorsprong <id>] --reden "jaarverslag p. 3"
docker compose run --rm api aimm keuze intrekken <effect-id> <keuze-id> --reden "toch ESEF"
docker compose run --rm api aimm snapshot maken <effect-id> [--peildatum 2026-03-31]
docker compose run --rm api aimm snapshot toon <effect-id> [<snapshot-id>]
```

- `keuze vastleggen` kiest een waarde die de actuele bevestiging voor dit begrip en deze
  periode toont. Bij een stand is de periode het label van de periode waarvan het einde de
  datum is. Bij één bron is alleen een documentwaarde te kiezen: leg voor een waarde van
  alleen EODHD eerst een [waarneming](#handmatige-waarneming-met-documentvindplaats-f29)
  vast. Bij een controleblokkade omzeilt opnieuw kiezen de blokkade niet; leg dan een
  documentwaarde vast. Heeft de bron meer dan één verschillende waarde, dan noemt `--oorsprong` het
  filing-, leverings- of waarneming-ID, of het bronpad: één EODHD-levering kan op dezelfde
  datum een jaar- en een kwartaalstand geven. De keuze bewaart de gekozen waarde zelf, met
  vindplaats en de periode zoals in de kalender. Geweigerd, met de reden en exit 1: een
  onbekend effect of begrip, een label buiten de kalender, geen waarde van die bron, een
  bron met meer waarden zonder (passende) oorsprong, een bevestigde of leidende waarde
  ("geen keuze nodig"), een controleblokkade, één bron EODHD, en een lege reden.
- Per begrip en periode geldt de laatste niet-ingetrokken keuze; een nieuwe keuze vervangt
  de vorige, die bewaard blijft. `keuze intrekken` legt reden en moment vast; daarna geldt
  weer de vorige keuze, of geen. Een import verandert geen keuze: geeft de bron daarna een
  andere waarde dan de gekozen, dan toont de bevestiging het conflict naast de keuze, ook als
  de bronnen onderling gelijk zijn; naast ESEF telt een EODHD-verschil daarvoor niet. Een
  keuze voor een ingetrokken waarneming is vervallen en telt niet. Een keuze vervalt ook
  als haar periode in de kalender wordt gecorrigeerd: de actuele periode met dezelfde soort
  en hetzelfde label heeft een ander einde, bij een stroom een ander begin, of ontbreekt.
  Kies dan opnieuw; een eerdere keuze neemt de plaats van een vervallen keuze niet in.
- `bevestiging` toont onder elke combinatie met een keuze
  `gekozen: <bron> <waarde> <eenheid> — keuze <id>: <reden>`, of `keuze <id> vervallen`. Een
  combinatie zonder bronwaarde, ook als de bron van een keuze is ingetrokken, staat er als
  `<begrip> <periode>: ontbrekend`, met de keuze en de aandachtstekst eronder. Daarnaast
  staan de kalendertekorten bovenaan, zoals in `GET /confirmation`; "aandacht nodig: N"
  telt de getoonde aandachtspunten.
- `snapshot maken` neemt per combinatie de actuele keuze, anders de automatisch bruikbare
  waarde (leidend of bevestigd, zonder blokkade); een conflict, blokkade of één bron zonder
  keuze komt er niet in. Daarna volgt de
  [volledigheidscontrole](project/aimm_canonical_validatie.md#5-volledigheidscontrole-f27)
  op de peildatum (standaard vandaag, niet later), met de actuele kalender. Een onopgelost
  conflict is daar `conflicterend`, een controleblokkade `ongeldig`, met reden. Een
  ESEF-waarde telt via de bronregel, ook bij verwachte bron D of E→D; een gekozen
  ESEF-waarde telt zonder document als geen controle in haar periode faalt. Een gekozen
  EODHD-waarde telt alleen als een documentwaarde gelijk is. `document_confirmed` is alleen
  waar als een actieve documentwaarde de opgenomen waarde draagt. Perioden die
  de kalender nog mist, staan als ontbrekend in de uitkomst. Alleen bedragen en aantallen
  hebben invoer; tekst, reeksen, per-aandeelwaarden en verhoudingen blijven ontbrekend. De
  uitvoer noemt het snapshot-ID, nieuw of bestaand, de uitkomst en de afwijkingen.
- Een snapshot is onveranderlijk en bewaart de waarden zelf, met herkomst (`bevestigd` voor
  elke automatische opname, of `keuze` met keuze-ID en reden; beide met alle dragende
  bronwaarden en hun vindplaats), de uitkomst met de catalogusversie, en de bronregel met de
  controle-uitkomsten. Dezelfde opgenomen waarden, peildatum, catalogusversie, bronregel,
  controles en volledigheidsuitkomst geven het bestaande snapshot terug; anders ontstaat
  een nieuw. Een latere keuze, intrekking of import verandert geen bestaand snapshot; een
  snapshot van vóór de bronregel blijft zoals het is.
- `snapshot toon` geeft zonder ID de lijst (ID, peildatum, catalogusversie, uitkomst en
  vastlegmoment), met ID de opgenomen waarden, de afwijkingen en de bronregel met de
  controles.

### Bevestiging in het dossier

Het dossier van een aandeel heeft een onderdeel **Bevestiging**, naast de CLI. Het toont per
begrip en periode of datum de status, de waarden per bron (exact, met cijfergroepering) en
de vindplaats van elke waarde. Daarnaast staan de vereiste combinaties van bedragen en
aantallen volgens de catalogus en de boekjaren uit ESEF en EODHD op de datum van vandaag.
Zonder bronwaarde zijn ze `ontbrekend`. Een vereist boekjaar dat beide bronnen missen,
staat er als tekort met de reden.

- **Filters:** standaard **Aandacht nodig** (onopgeloste conflicten en controleblokkades,
  vervallen keuzes en ontbrekende waarden die een berekening blokkeren; Evidence deelt in),
  daarnaast **Alles** (ook informatieve EODHD-verschillen, overige ontbrekende waarden en
  opgeloste controlebevindingen), **Keuze nodig** en per periode. Boven de lijst staan de
  bronregel, de ESEF-controles en het aantal bruikbare combinaties; **Geen aandachtspunten**
  is geen volledigheidsclaim.
- **Waarneming vastleggen** staat bij elke combinatie in de kalender, behalve bij één bron
  met al een documentwaarde: document, pagina of passage, waarde, valuta, reden en
  eventueel wat de waarde corrigeert. **Waarneming intrekken** vraagt een reden; de
  waarneming blijft zichtbaar als ingetrokken.
- **Kies deze waarde** staat bij elke waarde van een conflict en bij de documentwaarde van
  één bron, met verplichte reden; bij een controleblokkade alleen bij de documentwaarde, en
  bij leidend en bevestigd is kiezen niet nodig. Een blokkade die een documentwaarde of
  documentkeuze opheft, staat er als opgeheven en is geen aandachtspunt. De keuze bindt aan de getoonde waarde: heeft een import
  die intussen veranderd, dan weigert de API ("gewijzigd sinds het laden") en laad je
  opnieuw. Onder de regel staat de actuele keuze, of `keuze vervallen`, en de geschiedenis.
- Een klik op de vindplaats van een documentwaarde opent de leesweergave op die pagina of
  passage, in het dossier van het effect van het document.

De routes staan onder `/api/v1/securities/{security_id}`: `GET /confirmation`,
`POST /observations`, `POST /observations/{id}/withdrawal`, `POST /choices` en
`POST /choices/{id}/withdrawal`. Een weigering wordt `422` met de melding; er is dan niets
opgeslagen. Alles is lokaal: geen request naar een leverancier of register.

### Snapshots in het dossier

Het dossier heeft ook een onderdeel **Snapshots**, naast `aimm snapshot`. Snapshots horen bij
de onderneming: elk effect van dezelfde onderneming toont dezelfde snapshots.

- **Snapshot maken** met een peildatum (standaard vandaag). De peildatum bepaalt welke
  perioden de volledigheidscontrole vraagt; het snapshot gebruikt de huidige bevestiging en
  keuzes, ook bij een eerdere peildatum. Het resultaat zegt "nieuw" of "bestond al", met de
  uitkomst en het aantal afwijkingen. Een peildatum in de toekomst wordt geweigerd.
- De **lijst** toont peildatum, catalogusversie, uitkomst, aantal afwijkingen en
  vastlegmoment, nieuwste eerst. Een klik op de peildatum opent het detail.
- Het **detail** toont de opgenomen waarden exact, met herkomst: bij `bevestigd` de dragende
  bronwaarden met vindplaats (als tekst), bij `keuze` de reden. Onder bronregel
  `esef-leidend-1` staat een automatische ESEF-opname als **ESEF automatisch**, onder een
  latere bronregel elke automatische opname met haar eerste bron (bijvoorbeeld **EODHD,
  automatisch**); `bevestigd`
  beweert geen onafhankelijke tweede bron, en documentonderbouwing staat er apart bij.
  Daaronder de bronregel met de controles (uitkomst, verschil, tolerantie en reden) en de
  volledigheidscontrole per status; alleen de afwijkingen staan open.
- Een snapshot heeft geen bewerk- of verwijderknop; het verandert nooit.

De routes staan onder `/api/v1/securities/{security_id}/snapshots`: `POST` (`201` nieuw,
`200` bij dezelfde inhoud, `422` bij een peildatum in de toekomst), `GET` (nieuwste eerst) en
`GET /{snapshot_id}` (`404` als het onbekend is of bij een andere onderneming hoort).

## Bedrijfsdata: EODHD-import (F2.6)

Bedrijfsdata komt alleen via een expliciete import binnen. Dossier, API en analyses
lezen daarna uitsluitend de lokale opslag; een gewone leesactie roept de leverancier
nooit aan, ook niet als een dataset ontbreekt of verouderd is
([MVP-contract](project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron)). Zo blijft
alles leesbaar zonder leverancierstoegang en na herstel van een back-up.

De hoofdactie **Alle bedrijfsdata importeren** in het dossier verwerkt achtereenvolgens
`eod`, `div`, `splits`, `fundamentals` en ESEF. Losse importknoppen blijven beschikbaar.
De browser wacht op elk antwoord; de server gebruikt dezelfde use-cases als de CLI.
Ontbrekende sleutel of identifier blokkeert alleen de betreffende bron. Herstel probeert
alleen mislukte onderdelen opnieuw, zonder `force`. Na een onzekere afloop volgt eerst
een lokale statuslezing; herladen hervat nooit automatisch een importreeks.

Importeren gaat per dataset, voor de notering met een op vandaag geldige
leveranciersidentifier `eodhd` (bijvoorbeeld `AD.AS`; precies één per effect):

```sh
docker compose run --rm -e EODHD_API_KEY api aimm import eodhd <effect-id> --dataset eod
docker compose run --rm -e EODHD_API_KEY api aimm import eodhd <effect-id> --dataset div --force
docker compose run --rm api aimm import eodhd <effect-id> --dataset fundamentals --opgeslagen
```

`-e EODHD_API_KEY` zonder waarde neemt de sleutel uit `.env`. De draaiende `api` gebruikt dezelfde sleutel voor de importknoppen en
[zoeken bij het aanmaken](#aandeel-zoeken-bij-het-aanmaken-f21); `web`, `db`, `backup` en de
browser krijgen hem nooit. Zonder sleutel weigert de import met exit 2. Er loopt hoogstens één import tegelijk. Exit 0 bij een
gepubliceerde, ongewijzigde of overgeslagen import, 1 bij een mislukte.

| Dataset | Request | Opslag | Actueel na de laatste geslaagde import |
|---|---|---|---|
| `eod` | `eod/<code>`, vijf jaar tot vandaag | Koerswaarnemingen: handelsdag, open/hoog/laag, slot zoals verhandeld, aangepaste slot, volume; valuta van de notering | 1 dag |
| `div` | `div/<code>`, vanaf 2016-01-01 | Dividenden: ex-, aankondigings-, registratie- en betaaldatum, soort, onaangepast bedrag (`unadjustedValue`), valuta uit de levering, anders van de notering | 7 dagen |
| `splits` | `splits/<code>` | Splitsingen: datum, teller en noemer | 30 dagen |
| `fundamentals` | `v1.1/fundamentals/<code>` | Ruwe levering, genormaliseerde financiële waarnemingen en aandelenstanden | 30 dagen |

De actualiteitsregel staat in code (`MAX_AGE` in `backend/src/aimm/evidence/contracts.py`).
Zonder `--force` slaat een import een actuele dataset over, zonder request; staat die
dataset onder een oudere normalisatieversie, dan normaliseert de import haar opgeslagen
levering opnieuw, ook zonder request (een importregel met 0 requests). `--opgeslagen`
doet alleen dat laatste, ook bij een verouderde dataset: nooit een request en geen sleutel
nodig. `--force` haalt hem toch op. Elke import legt leverancier, notering en code, dataset, endpoint
en versie, parameters zonder sleutel, periode, ophaaltijd, HTTP-status, aantal
requests, uitkomst en fout vast. De ruwe levering staat in JSONB met een SHA-256
inhoudshash. Een gelijke hash maakt geen nieuwe levering of feiten; de import telt dan
als controle (`ongewijzigd`). Normalisatie leest de opgeslagen payload, getallen
decimaal (nooit via float); leeg blijft leeg. Een ongeldige of mislukte levering wordt
met foutstatus bewaard, maar niet de actuele dataset: de laatste geldige blijft
actueel. Alles in schema `evidence` is alleen toevoegen.

Lezen: `GET /api/v1/securities/<id>/company-data` (actualiteit per notering en dataset)
en `GET /api/v1/securities/<id>/listings/<notering-id>/company-data/<dataset>` (de
feiten van de actuele levering). Het dossier toont de sectie **Bedrijfsdata**: per
dataset de laatste geslaagde import (ophaaltijd, uitkomst, aantal feiten), de
actualiteit en een latere mislukte poging. De importknoppen gebruiken
`POST /api/v1/securities/<id>/imports/eodhd/<dataset>` en `POST .../imports/esef`, zonder body.
`GET .../reports` toont de lokale ESEF-selectie en laatste pogingen afzonderlijk.
De browser wacht 120 seconden op EODHD en 600 seconden op ESEF; dit garandeert geen
maximumlooptijd van de server. **Gegevens controleren** opent Bevestiging met opnieuw gelezen
lokale gegevens. Een geslaagde import bewijst opslag, geen volledige analyse-invoer.

| Controle | Commando |
|---|---|
| Import van de vier datasets via de CLI en lezen met geblokkeerde leverancier, in een wegwerpproject | `sh scripts/verify-f2.6.sh` (log `artifacts/verify-f2.6-<UTC>.log`) |
| Herstel van een back-up: de dataset van de back-up, nul leveranciersrequests | `sh scripts/verify-backup.sh` (log `artifacts/verify-backup-<UTC>.log`) |

`verify-f2.6.sh` en `verify-backup.sh` gebruiken een synthetische nepleverancier ([eodhd-fake.mjs](scripts/eodhd-fake.mjs))
die elke request telt, nooit de echte leverancier. Echte leveranciersdata komt niet in
Git.

## Documenten per aandeel (F2.4)

In het dossier van een aandeel voegt **Documenten** een PDF, HTML-bestand of tekstbestand
(UTF-8) tot 50 MB toe, of haalt het op vanaf een URL ([hieronder](#document-toevoegen-vanaf-een-url)); de lijst toont naam, brontype, type, grootte en datum, nieuwste bovenaan, en
een klik op de naam downloadt het oorspronkelijke bestand. Hetzelfde bestand opnieuw bij
hetzelfde aandeel geeft het bestaande document, met zijn bewaarde brontype. Evidence
bewaart het bestand ongewijzigd in het named volume `documents` (in `api` op
`/data/documents`, op zijn SHA-256); PostgreSQL bewaart de metadata en een relatieve
verwijzing (`evidence.documents`). Van een document is alleen het brontype te wijzigen;
verwijderen kan wel (zie hieronder). De upload gaat via de bestaande
Next.js-rewrite; die buffert een requestbody tot 51 MB (`proxyClientMaxBodySize` in
`frontend/next.config.ts`).

**Brontype (F2.8).** Elk document heeft precies één brontype uit een vaste lijst:
`jaarverslag`, `kwartaalbericht`, `transcript`, `presentatie`, `toezichthouder`,
`statistiek` of `overig`. De lijst wijzigt alleen met een besluit. Het formulier begint
zonder keuze; zonder brontype voegt het niets toe. Bij `overig` hoort een korte
omschrijving (hoogstens 200 tekens), bij een ander type geen. De API weigert een
ontbrekend of onbekend brontype, en `overig` zonder omschrijving, met 422 en slaat dan
niets op. **Brontype wijzigen** bij een document in de lijst corrigeert alleen brontype
en omschrijving; bestand, hash, naam, grootte en datum blijven gelijk
(`PATCH /api/v1/securities/{id}/documents/{document_id}`).

**Eerste indeling.** Migratie `0007` zet bestaande documenten op `overig` met de
omschrijving `Nog niet ingedeeld`; de lijst toont ze als `Overig: Nog niet ingedeeld`.
Deel ze daarna elk via **Brontype wijzigen** in. De migratie is alleen vooruit, zoals
`0006`: terugzetten kan alleen met een passende back-up.

**Tekst van documenten (F2.8).** Na het toevoegen leest de API de tekst van een nieuw
document op de achtergrond uit; het toevoegen wacht daar niet op en slaagt ook als het
uitlezen mislukt. Een PDF levert de tekst per fysieke pagina (`pdftotext -layout` uit
`poppler-utils`), een tekstbestand passages, gesplitst op lege regels. HTML levert een
passage per blokelement en per tabelrij (cellen gescheiden door ` | `), zonder script,
stijl, `noscript`, `template`, `svg` en `iframe` (extractor `aimm-html`); een pagina met
alleen JavaScript wordt `geen_tekst`. De charset komt uit de response of het Content-Type
van de upload en staat vast bij het document, anders uit de `meta`-tag, anders UTF-8.
Een HTML-document opent nooit als pagina: de download is altijd een bijlage met
`X-Content-Type-Options: nosniff`. De tekst staat in
`evidence.document_passages`, genummerd vanaf 1; het oorspronkelijke bestand en de hash
blijven ongewijzigd. Geen OCR, geen tabelinterpretatie en geen AI. De lijst in het
dossier toont per document de status en ververst zichzelf zolang een document bezig is:

| Status | Betekenis |
|---|---|
| Tekst niet uitgelezen | Geen extractie, zoals een document van vóór migratie `0008` |
| `bezig` | De extractie loopt, met de starttijd. Blijft dit staan nadat de API herstartte of de database onbereikbaar was, start dan opnieuw |
| `gereed` | Tekst gevonden; een PDF noemt hoeveel pagina's geen tekst hebben |
| `geen_tekst` | Leesbaar, maar nergens tekst, zoals een scan; telt niet als gelezen |
| `mislukt` | Met een korte reden: kapotte PDF, wachtwoord, een limiet, een ontbrekend bestand of "uitkomst niet vastgelegd" (de database weigerde de tekst; de vorige tekst is dan verwijderd, niet half vervangen) |

Elke aanroep van `pdftotext` heeft een tijdlimiet van 120 seconden, een geheugenlimiet
van 2 GiB (`prlimit --as`) en een uitvoerlimiet van 64 MiB (`prlimit --fsize`), zonder
shell en zonder geheimen in de omgeving; bij overschrijding stopt het proces en wordt de
status `mislukt`. **Opnieuw uitlezen** (of **Tekst uitlezen** bij een document zonder
extractie) start een nieuwe extractie, ook als er nog een loopt. De uitkomst vervangt
status en tekst van dat document in één transactie; alleen de laatst gestarte run legt
vast. De API geeft de tekst van één pagina of passage; **Tekst lezen** opent de leesweergave.

| Handeling | API |
|---|---|
| Extractie (opnieuw) starten; antwoordt 202 met `bezig` | `POST /api/v1/securities/{id}/documents/{document_id}/extraction` |
| Tekst van pagina of passage `n` (vanaf 1); 404 als die er niet is of bij een ander aandeel | `GET /api/v1/securities/{id}/documents/{document_id}/passages/{n}` |

| Handeling | Commando |
|---|---|
| Bestanden in de documentmap | `docker compose exec api ls -lR /data/documents` |
| Kopie in de back-up | `docker compose exec backup ls -lR /backups/documents` |

**Zoeken in documenten (F2.8 zoeken).** Boven de documentenlijst zoekt **Zoeken** in de
uitgelezen tekst van alle documenten van het aandeel met extractie `gereed`, ook ingetrokken
documenten. De zoekterm volgt `websearch_to_tsquery` in het Engels en het Nederlands samen:
woorden (ook verbogen vormen, zoals `belastingen` voor "belasting"), `"woordgroep"` en
`-woord`. Een term die in beide talen alleen stopwoorden bevat (zoals `is`) vindt niets.
Het antwoord geeft hoogstens 50 treffers, best passend eerst, dan het nieuwste document, dan
de laagste positie; bij meer staat er "Meer dan 50 treffers; verfijn de zoekterm." Elke
treffer toont bestandsnaam, toevoegmoment, de eerste 12 tekens van de SHA-256, `p. <n>` (PDF)
of `passage <n>`, "ingetrokken" waar dat geldt, en een fragment met de treffers gemarkeerd.
Een klik opent de lezer op die pagina of passage. Een lege, te lange (meer dan 200 tekens)
of NUL bevattende zoekterm geeft 422 met een melding bij het veld. Zoeken doet geen request
naar een leverancier of het web en wijzigt niets.

Doorzoekbaar zijn alleen de eerste 100.000 tekens van elke pagina of passage (tekens, geen
bytes; migratie `0016`). Tekst daarna blijft leesbaar maar wordt niet gevonden. Een nieuwe
extractie werkt de zoekrepresentatie in dezelfde transactie bij. Beperking van PostgreSQL
bij woordgroepen: woordposities boven 16.383 vallen samen, en het samenvoegen van de
Engelse en Nederlandse vector met `||` verschuift de posities van de tweede taal, zodat een
woordgroep over de grens tussen de talen kan lopen. Daarom zet de vector beide taalvormen van
een woord op de echte positie van dat woord, en elke positie boven 15.383 op 16.383. Een
woordgroep treft zo alleen woorden die in de tekst naast elkaar staan (`"tax income"` vindt
"Income taxes." niet, ook niet in een lange passage). Een woordgroep voorbij woordpositie
15.383 kan daardoor ook binnen de tekengrens gemist worden; losse woorden worden wel gevonden.

| Handeling | API |
|---|---|
| Zoeken in de uitgelezen tekst van de documenten van het aandeel | `GET /api/v1/securities/{id}/passages?q=<zoekterm>` |

**Verwijderen.** **Verwijderen** staat bij elk document, ook een ingetrokken. Het blok leest
de gevolgen opnieuw (`gevolgen` per document in de lijst) en noemt wat meegaat of wat het
tegenhoudt. Gebruikt niets blijvends het document, dan zijn na **Definitief verwijderen** in
één transactie weg: het document met herkomst, extractie, passages, intrekking en cijferruns,
alle waarnemingen erop (ook ingetrokken) en de ingetrokken keuzes daarop
(`DELETE /api/v1/securities/{id}/documents/{document_id}?uitkomst=verwijderen&waarnemingen=<n>&ingetrokken_keuzes=<m>`,
antwoord 204). Zou verwijderen meer wissen dan bevestigd, of werd een bevestigd intrekken
intussen verwijderen, dan volgt 409 met de actuele gevolgen en verandert niets; het blok vraagt
opnieuw bevestiging. Een onbekend document, een al verwijderd document of een document van een
ander aandeel geeft 404 en wijzigt niets. Hetzelfde bestand kan daarna opnieuw worden
toegevoegd, als nieuw document met een nieuwe extractie. Er is geen prullenbak.

**Intrekken.** Houdt een niet-ingetrokken keuze op een
[waarneming](#handmatige-waarneming-met-documentvindplaats-f29) van het document, een snapshot
met zo'n bron of een citaat in een analyse het tegen, dan wordt het document niet gewist maar
ingetrokken (antwoord 200 met het document, zijn intrekmoment `withdrawn_at` en `tegenhouders`
met soort en label, zoals `keuze voor netto_omzet 2025`). Bestand, extractie en passages
blijven; opnieuw intrekken verandert niets. Het keuzelabel opent in Bevestiging het intrekken
van precies die keuze, ook uit Geschiedenis; daarna is het document te verwijderen (zie
[MVP](project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek)).

**Gedeelde bestanden.** Hetzelfde bestand bij twee aandelen is één bestand in de
documentmap. Na het verwijderen, en pas na de commit, verdwijnt het bestand alleen als
geen enkel ander document dezelfde SHA-256 heeft. Mislukt dat opruimen, dan blijft het
document verwijderd en blijft een ongebruikt bestand staan; dat is onschadelijk. Het
logboek van `api` meldt dan `Documentbestand niet opgeruimd na verwijderen`. Een
gelijktijdige toevoeging van hetzelfde bestand wacht op het opruimen of omgekeerd (een
advisory lock per bestand), zodat nooit een document zonder bestand ontstaat.

**Herstel van een oudere back-up.** Back-ups worden bij verwijderen niet aangepast. Een
herstel van een back-up van vóór het verwijderen brengt het document terug; dat is
verwacht gedrag. Was zijn bestand opgeruimd, dan geeft de download "Het bestand van dit
document ontbreekt in de documentopslag" (500), tot het bestand is teruggezet zoals bij
**Documentvolume verloren**: de back-upbestemming bewaart elk gekopieerd bestand. Verwijder
het document daarna zo nodig opnieuw.

**Documentvolume verloren.** Herstel via het beheermenu raakt alleen de database. Zet
de bestanden handmatig terug uit de back-upbestemming; bestaande bestanden blijven
staan. Gebruik voor main (`aimm-dev`) in `BACKUP_DIR` het pad uit `AIMM_BACKUP_DIR`
in `.env` (doorgaans `/srv/aimm-backups`). Bij herstel op een vervangende host is dit
het eerder gekozen `BACKUP_DIR`.

```sh
docker compose run --rm --no-deps \
    -v "${BACKUP_DIR:?stel de back-upmap in}/documents:/herstel:ro" \
    api cp -Rn /herstel/. /data/documents/
```

In een worktree is de bron het volume `<project>_backups`, met de map `documents`
erin.

## Document toevoegen vanaf een URL

Naast de upload haalt **Toevoegen vanaf URL** bij de documenten in het dossier één URL op,
met dezelfde keuze van brontype (`POST /api/v1/securities/{id}/documents/url` met `url`,
`source_type` en `source_description`). Daarna volgt het pad van een upload: controleren,
hashen, wegschrijven, vastleggen en de tekst uitlezen. Een nieuw document geeft 201,
dezelfde inhoud bij dit aandeel 200 met het bestaande document, ook als het is
ingetrokken; brontype, bestandsnaam en charset blijven dan gelijk. De bestandsnaam is de
`title` van een HTML-pagina, anders het laatste deel van het URL-pad, met de extensie bij
het mediatype.

**Herkomst.** Per gevraagde URL bewaart AIMM de uiteindelijke URL, het ophaalmoment, de
titel en de publicatiedatum (alleen uit één geldige `article:published_time`, anders
onbekend; `Last-Modified` telt niet). Het dossier toont per herkomst de bron-URL als
externe link en het ophaalmoment. Dezelfde inhoud via een nieuwe URL voegt die herkomst
toe; dezelfde URL opnieuw voegt niets toe, en gewijzigde inhoud op dezelfde URL is een
nieuw document. Herkomst is niet te wijzigen; wissen van het document wist haar mee,
intrekken laat haar staan (`evidence.document_origins`, migratie `0014`).

**Grenzen van het ophalen.** Alleen deze expliciete handeling haalt iets van het web; de
lijst, de leesweergave, de extractie en `aimm bevestiging` doen nooit een webrequest.

| Grens | Waarde |
|---|---|
| URL | `http` of `https`, zonder gebruikersnaam of wachtwoord, hooguit 2048 tekens |
| Adres | Alleen openbare adressen: geen loopback, privé, link-local, multicast, gereserveerd of niet-gespecificeerd (IPv4 en IPv6), bij elke omleiding opnieuw; de verbinding gaat naar het gecontroleerde adres |
| Omleidingen | Hooguit vijf |
| Tijd | 30 seconden voor het geheel |
| Grootte | Hooguit 50 MB; daarboven stopt het lezen |
| Mediatype | `application/pdf`, `text/html` of `text/plain` |
| Verder | Geen cookies, geen inloggegevens, geen JavaScript; User-Agent `AIMM/<versie>`, met `AIMM_CONTACT` `AIMM/<versie> (<adres>)` (SEC EDGAR weigert anders) |

Een geweigerde URL, een geweigerd adres, een ander mediatype of een te groot antwoord geeft
422; een onbereikbare bron of een HTTP-fout geeft 502 met de reden (bijvoorbeeld
`HTTP 404`). Geen van beide slaat iets op, en de melding bevat nooit inhoud van de pagina.
Zonder toegang volgt 401, met een sessiecookie en een andere Origin 403, en zonder
`application/json` 415; dan wordt niets opgehaald.

Live-proef op aanvraag, in een eigen wegwerpproject en zonder sleutel:
`sh scripts/verify-document-url-live.sh` (een officiële PDF van Ahold Delhaize, RFC 9110
als HTML-pagina, en twee geweigerde interne adressen).

## Cijfers uit kwartaalberichten en jaarverslagen

Na een geslaagde tekstextractie van een document met brontype `jaarverslag` of
`kwartaalbericht` start vanzelf een **figure-run**: één headless beurt van de Codex CLI of
van Claude Code (`AIMM_AI_PROVIDER` in `.env`: `codex`, de standaard, of `claude`) herkent tabelregels voor de vereiste combinaties die nog niet bruikbaar zijn (de eigen
automatische waarden van het document tellen daarbij niet mee). Evidence accepteert een
waarde alleen als regellabel en getoond getal samen op één regel van de genoemde pagina
staan, met kolomkop, valuta en (bij duizend, miljoen of miljard) een schaalwoord, en het getal
een toegestane notatie heeft. Een geaccepteerde waarde wordt een documentwaarneming met de
pagina als vindplaats, de reden "Automatisch uit document" en haar bewijs (regel, kolomkop,
getoonde tekst en schaal); ze telt volgens bronregel `esef-leidend-5`. De documentlijst toont
per document de status van de laatste run en het aantal geaccepteerde en afgewezen waarden,
met de reden per afgewezen waarde. **Cijfers opnieuw lezen**
(`POST /api/v1/securities/{id}/documents/{document_id}/figures`, 202) start een nieuwe run;
alleen de laatst gestarte run schrijft, en een run trekt alleen een automatische waarde in die
ze door een andere vervangt (reden "vervangen"). Een mislukte run (CLI-fout, geen login,
time-out van 15 minuten, ongeldige JSON, een toolaanroep, of meer dan 300.000 tekens) wijzigt
geen waarneming. De documentlijst noemt per run de provider en, na een uitgevoerde beurt, het
model. Tabellen: `evidence.figure_runs` (provider sinds migratie `0021`) en het bewijs in
`evidence.manual_observations` (migratie `0020`).

### CLI-versies

De backendimage bevat de Codex CLI en Claude Code voor de architectuur van de build. Standaard
neemt de build de nieuwste release uit de officiële bron (de GitHub-release van Codex, het
release-manifest van Claude) en controleert het binaire bestand op de SHA-256 uit diezelfde
bron; ontbreekt die of wijkt ze af, dan faalt de build. Die laag blijft in de buildcache. Een
versie vastzetten kan in `.env` met `AIMM_CODEX_VERSION` of `AIMM_CLAUDE_VERSION`. Bijwerken
naar de nieuwste versies, vanuit de hoofdmap:

```bash
DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/update-ai-clis.sh
```

Het script schrijft `AIMM_AI_CLI_REFRESH` met het huidige tijdstip in `.env`, draait
`scripts/deploy.sh` en toont daarna de versie van beide CLI's in de api.

### Codex-login

De backendimage bevat de Codex CLI (`docker/backend.Dockerfile`). De CLI draait
read-only, zonder tools en zonder sessiebestanden, met alleen `PATH`, `HOME` en de loginmap
in haar omgeving; er is geen API-sleutelroute. De login staat in het externe volume
`aimm-codex`. Eenmalig, vanuit de hoofdmap of een worktree:

```bash
sh scripts/verify-documentcijfers-live.sh --login   # bouwt de image, draait codex login --device-auth
```

Voor aimm-dev staat de login op de agent-Engine:

```bash
DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-documentcijfers-live.sh --login
```

De `.env` van main heeft `AIMM_CODEX_VOLUME=aimm-codex` en `AIMM_CODEX_EXTERNAL=true`
(`.env.example`; `docker/setup-env.sh` zet ze bij een nieuwe `.env` van de hoofdmap), zodat de
dienst api van aimm-dev het volume koppelt. Zonder die twee regels
krijgt elk project een eigen leeg volume en mislukt cijfers lezen met de reden "geen
Codex-login"; `down --volumes` raakt het externe volume nooit.

### Claude-login

Claude Code logt in met een token van een jaar: maak het eenmalig met `claude setup-token` en
zet het als `CLAUDE_CODE_OAUTH_TOKEN` in de `.env` van main. Alleen de dienst api krijgt het,
met `AIMM_AI_PROVIDER` en `AIMM_CLAUDE_MODEL` (standaard `claude-sonnet-5-5`). Het proces van
de CLI krijgt alleen `PATH`, een tijdelijke `HOME`, een lege `CLAUDE_CONFIG_DIR` en het token,
en draait zonder tools, MCP, instellingen of sessiebestanden. Er is geen API-sleutelroute:
staat `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` of `ANTHROPIC_BASE_URL` in de omgeving van
de api, dan weigert de adapter. Verloopt of vervalt het token, dan mislukt een run met de reden
"Claude-login verlopen of ingetrokken"; vervang dan de regel in `.env`. Een nieuwe
PromptManager-worktree krijgt het token uit de `.env` van de hoofdmap.

Live-proef op aanvraag, met één betaalde EODHD-request:
`EODHD_API_KEY=… CLAUDE_CODE_OAUTH_TOKEN=… sh scripts/verify-documentcijfers-live.sh`
(Ahold Delhaize met het Q4 2025-rapport, gelezen met Codex en daarna met Claude; `--provider
codex|claude` leest met één provider; `--keep` laat het wegwerpproject draaien en toont de URL
van het dossier).

**Rapporten zoeken.** De knop "Rapporten zoeken" in Documenten laat de gekozen provider met
alleen zijn eigen zoektool de kwartaalberichten en jaarverslagen noemen voor de perioden met een
open vereiste combinatie (hooguit 12, eerst de nooit gezochte, nieuwste eerst). AIMM haalt elke
kandidaat zelf op zoals "Toevoegen vanaf URL" (alleen `https`, een gevraagde periode, hooguit 12
kandidaten) en toont per kandidaat de uitkomst. Een figure-run leest alleen een document
waarvan de eerste pagina de naam van de onderneming noemt. Een echte zoekrun en haar voortgang
bewijst een live-proef op aanvraag zonder EODHD-request en zonder
sleutel (Codex via het volume `aimm-codex`): `sh scripts/verify-rapporten-zoeken-nazorg-live.sh [--keep]`.
Met `--keep` blijven bij de live-proeven het wegwerpproject en zijn env-bestand staan; het
script toont het pad, met daarin `AIMM_API_KEY` om het dossier te ontgrendelen. De gerichte proef
laat daarbij een zoekrun `bezig` achter (gestart en door een herstart van de API onderbroken),
zodat het dossier "Opnieuw zoeken" met de bevestigingsvraag toont. Open het dossier in een
browser op de host van de Docker-daemon, zoals aimm-dev. Ruim het daarna op met
`sh scripts/verify-cleanup.sh --apply --max-age 0`.

## Notities in het dossier (F2.2)

Het onderdeel **Notities** staat in het dossier na Documenten: de lijst met titel en laatst
gewijzigd, en **Nieuwe notitie**. Een notitie is eigen onderzoek (module Equity
Intelligence, schema `equity_intelligence`, migratie `0017`), los van de documenten.

**Onderzoeksvraag en lege start.** Werk met één notitie per onderzoeksvraag; de vraag is
de titel (hooguit 200 tekens). Een nieuwe notitie begint leeg, met één lege alinea en zonder
voorgevulde koppen; de indeling is vrij. **Nieuwe notitie** slaat nog niets op.

**Toegestane opmaak.** Kop en subkop, vet, cursief, opsomming, genummerde lijst, citaat en
een harde regelovergang (Shift+Enter). Ongedaan maken en opnieuw met Ctrl+Z en Ctrl+Y.
Plakken houdt alleen deze opmaak over; links, tabellen en afbeeldingen worden gewone tekst
of vallen weg. De backend controleert de inhoud zelf: een andere node, mark of attribuut,
een NUL-teken, nesting dieper dan 20 niveaus of meer dan 1 MB JSON geeft 422 met de reden.

**Bron invoegen.** Kies een document met extractie `gereed` en een pagina- of
passagenummer. De bron toont "bestandsnaam p. 3" (PDF) of "bestandsnaam passage 3" en
opent de lezer van het dossier op die positie in een **nieuw tabblad**; de editor behoudt
zijn onopgeslagen tekst. De notitie bewaart alleen document-ID en positie; de bestandsnaam
komt bij het openen van Evidence en volgt de actuele extractie.

**Handmatig opslaan.** **Opslaan** bewaart titel en inhoud; "Niet opgeslagen" staat er
zolang er wijzigingen zijn, ook na een opslagfout. Bij wisselen van notitie of naar een
andere pagina vraagt AIMM **Blijven** of **Verwerpen**; sluiten of herladen van het tabblad
geeft de waarschuwing van de browser. Er is geen automatisch opslaan of lokaal concept: een
browsercrash verliest de wijzigingen sinds de laatste opslag.

**Revisieconflict.** Elke opslag verhoogt de revisie. Is de notitie intussen elders
opgeslagen, dan meldt AIMM "Deze notitie is intussen gewijzigd" (HTTP 409) en blijft je
tekst in de editor om te kopiëren. **Nieuwe versie laden** vraagt eerst bevestiging, want
de niet opgeslagen tekst verdwijnt dan.

**Definitief verwijderen.** **Verwijderen** vraagt bevestiging met de titel; daarna is de
notitie weg, zonder prullenbak of versiegeschiedenis. Opslaan van een notitie die intussen
elders is verwijderd, meldt "Deze notitie is verwijderd"; de tekst blijft in de editor.

**Verwijderd brondocument.** Een notitie houdt een document niet vast: verwijder je het
document, dan blijft de verwijzing staan en toont de notitie "bron niet meer beschikbaar";
opslaan lukt nog. Een ingetrokken document blijft een gewone bron. Een nieuwe bron moet
naar een bestaande pagina of passage van een document van hetzelfde aandeel wijzen.

API onder `/api/v1/securities/{id}/notes`, met dezelfde toegang als de documenten: `GET`
(lijst), `POST` (titel en inhoud; 201 met revisie 1), `GET /{note_id}` (met per bron
bestandsnaam, mediatype, `withdrawn_at` en `available`), `PUT /{note_id}` (met de verwachte
`revision`; 409 met de actuele revisie bij een andere) en `DELETE /{note_id}?revision=N`
(204, of 409). Bij elke opslag legt AIMM ook de leesbare tekst vast (`search_text`), voor
het zoeken in notities (F2.3); die is niet via de API te wijzigen.

### Zoeken in notities (F2.3)

Boven de notitielijst zoekt **Zoeken** in de titel en de tekst van de notities van dit
aandeel. De zoekterm werkt zoals bij documenten: woorden, `"woordgroep"`, `-woord` en `OR`,
in het Engels en het Nederlands; tekst die door opmaak is gesplitst ("**be**lasting") telt
als één woord. Een treffer toont titel, laatst gewijzigd en een fragment met de treffers
gemarkeerd; een klik opent de notitie in de editor. Zonder treffers staat er "Geen treffers
in notities"; bij meer dan 50 "Meer dan 50 treffers; verfijn de zoekterm." Een lege, te
lange (meer dan 200 tekens) of ongeldige zoekterm geeft een melding bij het veld. Gezocht
wordt in de actuele tekst: na een wijziging of verwijdering verdwijnt oude tekst direct uit
de treffers. Bronverwijzingen leveren geen zoektekst.

| Handeling | API |
|---|---|
| Zoeken in de notities van het aandeel; hoogstens 50 treffers met `truncated` | `GET /api/v1/securities/{id}/notes/search?q=<zoekterm>` |

**Herbouw.** Na een wijziging van de extractor (`equity_intelligence/content.py`) past de
opgeslagen zoektekst niet meer bij de nieuwe regels. Leid die dan opnieuw af:

```sh
docker compose run --rm api aimm notities herbouw
```

De herbouw werkt in één transactie en wijzigt alleen de zoektekst; inhoud, titel, revisie
en laatst gewijzigd blijven gelijk. Uitvoer: `Herbouwd: N notities, M gewijzigd`. Een
tweede run meldt `0 gewijzigd`. Weigert de huidige controle een opgeslagen notitie, dan
meldt de herbouw welke en wijzigt hij niets (exit 1).

## Back-up en herstel

De database en de documenten, volgens het [back-upbeleid](project/aimm_techstack.md#back-up--vastgesteld).
De dienst `backup` (`docker/backup.sh`, image `<project>-backup`, stage `backup` van
`docker/db.Dockerfile`) draait mee met `docker compose up -d` en maakt per UTC-dag één back-up,
zodra hij draait. In de app opent **Beheer** het menu: **Back-up maken**, of bij een
back-up **Herstellen** en daarna **Bevestig herstel**. De API legt alleen de aanvraag
vast; de dienst voert hem binnen enkele seconden uit en het menu toont de uitkomst.
**Beheer** toont **schemaversie past** en **Herstellen** bij een passende dump.
Bij verschillende of onleesbare versies toont het menu de versie van beide kanten,
met **onbekend** waar nodig. De dienst controleert de versies opnieuw bij de aanvraag.
Bij herstel bewaart hij eerst de huidige stand (`…-pre-restore.dump`) en zet hij de dump
in één transactie terug. Mislukt het herstel, dan blijft de database ongewijzigd.
Bij start en na een schemaversiewijziging maakt de dienst zo nodig een passende
`manual`. De rotatie volgt het [back-upbeleid](project/aimm_techstack.md#back-up--vastgesteld).

Na elke geslaagde dump kopieert de dienst de nog ontbrekende documenten uit het volume
`documents` (alleen lezen) naar `documents/` in de bestemming, dus bij main naar
`/srv/aimm-backups/documents`. Elke kopie wordt tegen haar SHA-256 gecontroleerd. De
kopie voegt alleen toe en valt buiten de rotatie; herstel via het menu raakt alleen
de database. Een herstelde oudere back-up kan naar een sindsdien verwijderd document
verwijzen; zet dan het bestand terug zoals beschreven bij
[Documenten per aandeel](#documenten-per-aandeel-f24) (Herstel van een oudere back-up).
Een mislukte kopie staat in het logboek
(`Documentkopie mislukt`); de volgende back-up kopieert de ontbrekende bestanden alsnog.

Een bestaande instantie krijgt de dienst met `docker compose build`,
`docker compose run --rm migrate` en `docker compose up -d db api web backup`. `db`
draait dan op de image `<project>-db`; het volume en de rollen blijven.
Draaide `backup` al vóór de tmpfs op `/var/lib/postgresql`, dan neemt een nieuwe
container het anonieme volume van de vorige over. Eenmalig:
`docker compose up -d --wait --force-recreate --renew-anon-volumes backup`; het oude
volume is daarna los en verdwijnt met `docker volume prune -f`.

| Handeling | Commando |
|---|---|
| Logboek van de dienst | `docker compose logs backup` |
| Bestanden bekijken | `docker compose exec backup ls -l /backups` |
| Verificatie in een wegwerpproject | `sh scripts/verify-backup.sh` (log `artifacts/verify-backup-<UTC>.log`) |

**Bestemming.** Standaard het volume `backups` van het Compose-project; zo werken
worktrees en de verify-projecten. Alleen main (`aimm-dev`) zet in zijn `.env`
`AIMM_BACKUP_DIR=/srv/aimm-backups`, een hostpad van de Docker Engine buiten elk
project. Die map wordt alleen in `backup` gemount, de enige bind-mount van AIMM. Elk
ander project met `AIMM_BACKUP_DIR` weigert te starten (`Geweigerd: AIMM_BACKUP_DIR is
alleen voor aimm-dev`) en schrijft dus niet naar die map. De rotatie tot 30 doet
`backup` zelf, ook in die map. De dienst schrijft als containerroot zonder
capabilities, op de rootless agent-Engine dus als `pma-docker`: de map moet op de host
bestaan en van `pma-docker` zijn (bijvoorbeeld `install -d -o pma-docker -g pma-docker
-m 700 /srv/aimm-backups`). Na het zetten: `docker compose up -d backup`.

### Kopie buiten de host

Erwin richt op de Docker-host via PromptManagers `setup-agent-docker.sh` de timer
`pma-aimm-backup-sync.timer` in. Die draait ieder uur de service
`pma-aimm-backup-sync.service` met `rclone sync` van `/srv/aimm-backups` naar
`gdrive:bu/lenovo-ubuntu/aimm`. De Drive-map is een spiegel van de hele map, inclusief
`documents/`. Zodra rotatie een lokale dump verwijdert, verdwijnt die ook bij de
volgende geslaagde sync.

**Vervangende host.** Voer de systeemcommando's op de nieuwe host uit. Kies een verse
back-upmap en stel `PMA_SETUP` in op het absolute pad naar `setup-agent-docker.sh`
in de PromptManager-checkout. Voer het setupcommando vanuit die checkout uit. Ga
bij een fout pas verder nadat het commando is geslaagd.

```sh
BACKUP_DIR=/srv/aimm-backups
MIRROR=gdrive:bu/lenovo-ubuntu/aimm
TEMP_REMOTE="gdrive:bu/lenovo-ubuntu/aimm-herstel-tijdelijk-$(date -u +%Y%m%dT%H%M%SZ)"

if systemctl cat pma-aimm-backup-sync.timer >/dev/null 2>&1; then
    sudo systemctl stop pma-aimm-backup-sync.timer
fi
if systemctl cat pma-aimm-backup-sync.service >/dev/null 2>&1; then
    sudo systemctl stop pma-aimm-backup-sync.service
fi
sudo env BACKUP_DIR="$BACKUP_DIR" BACKUP_REMOTE="$TEMP_REMOTE" bash "$PMA_SETUP"
sudo systemctl stop pma-aimm-backup-sync.timer
sudo systemctl stop pma-aimm-backup-sync.service
systemctl show -p ActiveState pma-aimm-backup-sync.timer pma-aimm-backup-sync.service
sudo systemctl cat pma-aimm-backup-sync.service
```

Controleer dat beide units `inactive` zijn en de service het tijdelijke doel gebruikt.
Stel `RCLONE_CONFIG` in op
het absolute pad naar de rclone-configuratie met de `gdrive`-remote die de service
gebruikt. Richt zo nodig die remote in met `sudo rclone --config "$RCLONE_CONFIG" config`.
Kopieer daarna de hele spiegel. Ga pas verder als `rclone check` exit 0
geeft. Die controle vergelijkt de bestandsnamen in beide richtingen en leest de
inhoud aan beide kanten, ook onder `documents/`. Noteer de dumpnamen uit de spiegel
zodat je ze na het starten van de dienst kunt herkennen.

```sh
sudo install -d -m 700 -o pma-docker -g pma-docker "$BACKUP_DIR"
sudo rclone --config "$RCLONE_CONFIG" copy "$MIRROR" "$BACKUP_DIR"
sudo rclone --config "$RCLONE_CONFIG" check --download "$MIRROR" "$BACKUP_DIR"
sudo rclone --config "$RCLONE_CONFIG" lsf --files-only "$MIRROR"
sudo chown -R pma-docker:pma-docker "$BACKUP_DIR"
```

Maak in de AIMM-checkout een `.env` op de
[agent-Engine](#bijwerken-na-een-merge-aimm-dev).

```sh
export DOCKER_CONTEXT=pma-agent
sh docker/setup-env.sh
```

Zet in `.env` de projectnaam op `COMPOSE_PROJECT_NAME=aimm-dev` en `AIMM_BACKUP_DIR`
op het gekozen `BACKUP_DIR`. Neem `POSTGRES_USER` over van de oude host. Laat
`AIMM_DB_TEST_AS_APP` leeg. Maak bij `AIMM_CODEX_EXTERNAL=true` het externe volume
aan met `docker volume create aimm-codex`.

Kies een dump uit de genoteerde spiegelbestanden, met uitzondering van de oudste
`daily`. Vul die bestandsnaam in bij `DUMP`. De volgende commando's lezen de
Alembic-versie uit de dump en tonen de schemaversie van de AIMM-checkout.

```sh
docker compose build db api web backup
DUMP=aimm-YYYYMMDDTHHMMSSZ-manual.dump
docker compose run --rm -T --no-deps --entrypoint pg_restore backup \
    --data-only --schema=public --table=alembic_version --file=- "/backups/$DUMP"
docker compose run --rm -T --no-deps migrate alembic heads
```

Ga verder als de versie onder `COPY public.alembic_version` gelijk is aan de getoonde
Alembic-head. Gebruik zo nodig een passende AIMM-codeversie en herhaal de vergelijking
met de daarbij gebouwde images. Migreer daarna de lege database terwijl `backup`
stilstaat. Het SQL-commando toont de databaseversie ter controle. Start `backup` als
die versie bij de dump past.

```sh
docker compose up -d --wait db
docker compose run --rm migrate
docker compose exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT version_num FROM public.alembic_version"'
docker compose up -d --wait api web
```

Gebruikt de passende checkout nog één gezamenlijke limiet van 30 dumps (zoals
bij Alembic-head `0025`), zet dan vóór de start alle andere eigen dumps tijdelijk
in een submap. Anders kan de eerste `daily` ook de gekozen `manual` verwijderen,
bijvoorbeeld bij een spiegel met 30 `daily` en 30 `manual`. De gekozen dump blijft
onder haar oorspronkelijke naam staan. De documentkopie blijft in `documents/`.

```sh
sudo -u pma-docker sh -eu -c '
    cd "$1"
    test -f "$2"
    mkdir .herstel-bewaard
    d8="[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]"
    t6="[0-9][0-9][0-9][0-9][0-9][0-9]"
    for kind in daily manual pre-restore; do
        for file in aimm-${d8}T${t6}Z-"$kind".dump; do
            [ -f "$file" ] && [ "$file" != "$2" ] || continue
            mv -- "$file" .herstel-bewaard/
        done
    done
' sh "$BACKUP_DIR" "$DUMP"
```

Start de dienst met `docker compose up -d backup`. Met rotatie per soort kan de
eerste nieuwe `daily` de oudste `daily` wegroteren. Open **Beheer**, zoek de eerder
gekozen bron op met de bestandsnaam uit de spiegel en kies **Herstellen** en
**Bevestig herstel**. Gebruik bij een verloren documentvolume
[Documentvolume verloren](#documenten-per-aandeel-f24). Maak zodra Beheer geslaagd
herstel meldt via **Back-up maken** een nieuwe dump.

Heb je dumps tijdelijk apart gezet, stop dan na de succesmelding van de nieuwe
back-up de oude dienst en leg de dumps terug voordat je de sync inricht. Als een
bestandsnaam al bestaat, blijft de bewaarde dump in de submap en stopt deze stap.

```sh
docker compose stop backup
sudo -u pma-docker sh -eu -c '
    cd "$1"
    for file in .herstel-bewaard/*.dump; do
        [ -f "$file" ] || continue
        mv -n -- "$file" .
    done
    rmdir .herstel-bewaard
' sh "$BACKUP_DIR"
```

Hervat automatische back-ups zodra de host is [bijgewerkt](#bijwerken-na-een-merge-aimm-dev)
naar een versie met rotatie per soort.

Richt pas na de succesmelding van die nieuwe back-up de sync naar de echte spiegel
in. Voer het setupcommando opnieuw vanuit de PromptManager-checkout uit. Tot dit
moment blijft de echte spiegel beschikbaar als bron voor een nieuwe herstelpoging.

```sh
sudo env BACKUP_DIR="$BACKUP_DIR" BACKUP_REMOTE="$MIRROR" bash "$PMA_SETUP"
sudo systemctl start pma-aimm-backup-sync.timer
sudo systemctl start pma-aimm-backup-sync.service
```

### Dependencies en lockfiles

Een dependency toevoegen of bijwerken gebeurt in de PromptManager-runner, die dezelfde
uv/Python- en Node/pnpm-versies heeft als de tooling-stages:

```sh
(cd backend && uv add <pakket>)
(cd frontend && pnpm add <pakket>)
```

Controleer daarna de lockfilediff, draai `sh scripts/check.sh` en bouw de betrokken
app-image opnieuw. `@playwright/test` staat exact gepind; bij een update hoort de tag
van de Playwright-image in de `e2e`-stage van `docker/frontend.Dockerfile` mee te gaan.

Containers schrijven niet in de worktree en krijgen er ook geen mount van. De
lockfilecontrole is daarom een build-stap: de stage `lockcheck` kopieert manifest en
lockfile in de image en faalt als ze niet bij elkaar passen; laag 1 (`check.sh`)
controleert de lockfiles al. Los draaien: `--no-cache-filter lockcheck` dwingt de controle af terwijl de tooling-stage
uit de buildcache komt, `--output type=cacheonly` laat geen image achter:

```sh
docker build --no-cache-filter lockcheck --output type=cacheonly --target lockcheck -f docker/backend.Dockerfile .
docker build --no-cache-filter lockcheck --output type=cacheonly --target lockcheck -f docker/frontend.Dockerfile .
```

## Controles

De snelle controles (laag 1: formatting, lint, typen, importgrenzen, pytest zonder
database, driftcontrole van de API-typen) staan in [project.md](.claude/config/project.md#commandos);
`sh scripts/check.sh` draait ze allemaal, in de PromptManager-runner, in CI of in een
omgeving met dezelfde toolversies. Tests die PostgreSQL nodig hebben krijgen de marker
`integration` en draaien met een verse image: `docker compose run --build --rm test`.

### Integratietests

Tests met de marker `integration` draaien in de dienst `test` tegen de testdatabases van
het eigen Compose-project, nooit tegen `aimm-dev`: zonder projectnaam of voor `aimm-dev`
stopt Compose al bij het laden (`docker/test-project/aimm-dev.env`), vóór het de db-dienst
start, en weigert ook de suite zelf vóór databasecontact. Vanuit de worktree-root:

```sh
docker compose run --build --rm test                                                 # parallel: vier werkers
docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider  # serieel: nul werkers
```

Parallel krijgt werker `gwN` de eigen database `aimm_test_gwN` (`aimm_test_gw0` t/m
`aimm_test_gw3`); serieel is dat `aimm_test`. Vóór de eerste test kiest de suite vier
werkers als elke werkerdatabase bereikbaar is als `aimm_test` met de verwachte naam; anders
draait ze met nul werkers en meldt ze het provisioningsscript. Vóór elk wissen eist de
fixture exact de toegewezen database en gebruiker `aimm_test`.

Een nieuw databasevolume van een testproject krijgt de werkerdatabases van
`docker/db-init.sh`. Op een bestaand volume maakt dit script alleen de ontbrekende aan, als
migratierol en met eigenaar en effectieve rechten van `aimm_test` (zonder rechten voor
`PUBLIC` en zonder `CONNECT` voor `aimm_app`); pas daarna is ze bereikbaar onder haar naam.
Een nieuwe ontstaat onbereikbaar onder een eigen werknaam van de aanroep (`<naam>_w<token>`)
en krijgt pas na de controle van eigenaar en rechten haar naam. Bestaande databases, ook een
bewust gesloten werkerdatabase of een werknaam van een onderbroken aanroep, rollen en data
blijven staan; herhalen wijzigt niets. Het weigert voor `aimm-dev` of zonder projectnaam:

```sh
docker compose up -d db
sh scripts/test-databases.sh
```

Rechtentests (verwijderen en waarnemen als `aimm_app`, en de weigering van een andere
gebruiker door de fixture) slagen alleen met `AIMM_DB_TEST_AS_APP=1`: alleen dan is
`aimm_test` lid van `aimm_app`, met `INHERIT FALSE`, `ADMIN FALSE` en `SET TRUE`
([Opbouw](#opbouw), Databaserollen).

Na een API- of cataloguswijziging genereert `sh scripts/api-types.sh`
`frontend/src/generated/` opnieuw. Het exporteert OpenAPI en de begripsnamen zonder
database of sleutel en leidt de typen af met openapi-typescript. Bewerk die bestanden
nooit met de hand. `sh scripts/api-types.sh --check` faalt bij drift.

## Configuratie

`.env` staat buiten Git en buiten de buildcontext; [.env.example](.env.example)
beschrijft elke variabele.

| Variabele | Gebruik |
|---|---|
| `COMPOSE_PROJECT_NAME` | Compose-project per worktree; ook de prefix van de images |
| `AIMM_WEB_PORT`, `AIMM_HOSTNAME` | Hostpoort van `web` (alleen 127.0.0.1) en browserhostnaam; samen ook de web-origin (`AIMM_WEB_ORIGIN` van `api`) |
| `AIMM_DB_PORT` | Hostpoort van `db` (alleen 127.0.0.1), standaard `AIMM_WEB_PORT` + 10000; zie [Database vanaf de host](#database-vanaf-de-host) |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Database en migratierol; Compose vormt hieruit `DATABASE_URL` voor `migrate` |
| `AIMM_DB_APP_PASSWORD` | Rol `aimm_app`; Compose vormt hieruit `DATABASE_URL` voor `api` |
| `AIMM_DB_TEST_PASSWORD` | Rol `aimm_test` van de testdatabase; alleen voor `test` |
| `AIMM_DB_TEST_AS_APP` | `1` alleen buiten main (worktree, verify): `aimm_test` mag omschakelen naar `aimm_app`, bij een nieuw volume; geweigerd voor `aimm-dev`; zie [Opbouw](#opbouw), Databaserollen |
| `AIMM_API_KEY` | Single-user sleutel (minimaal 64 tekens); alleen voor `api` (en `e2e`, dat als gebruiker ontgrendelt), nooit voor `web` |
| `AIMM_SESSION_DAYS` | Optioneel: geldigheid van de sessiecookie in dagen (standaard 30) |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING` of `ERROR` voor de API |
| `AIMM_API_URL` | Interne API-URL voor de rewrite; build-argument van `web` (wijzigen vraagt een nieuwe `web`-build) |
| `EODHD_API_KEY` | Leverancierssleutel voor `aimm import eodhd` via `docker compose run --rm -e EODHD_API_KEY api …`, en voor de importknoppen en zoeken bij het aanmaken in de dienst `api`; nooit voor `web`, `db`, `backup` of de browser. Leeg mag; dan weigert de import en werkt aanmaken alleen handmatig. Wijzigen vraagt `docker compose up -d api`. Zie [Bedrijfsdata](#bedrijfsdata-eodhd-import-f26) en [Aandeel zoeken](#aandeel-zoeken-bij-het-aanmaken-f21) |
| `EODHD_BASE_URL` | Optioneel, alleen voor een nepleverancier (`verify-f2.6.sh`, `verify-backup.sh`); leeg of afwezig is `https://eodhd.com/api` |
| `AIMM_BACKUP_DIR` | Alleen main: `/srv/aimm-backups`, hostpad van de Engine voor de back-ups; zonder deze variabele het volume `backups`. Zie [Back-up en herstel](#back-up-en-herstel) |

De API valideert zijn configuratie bij start en stopt met een melding die de
variabele noemt, nooit de waarde. Zonder sleutel start de API niet.

**Sleutel roteren:** vervang de waarde van `AIMM_API_KEY` in `.env` (bijvoorbeeld met
`od -An -N32 -tx1 /dev/urandom | tr -d ' \n'`) en start `api` opnieuw met
`docker compose up -d api`. De oude sleutel en alle cookies vervallen; ontgrendel
daarna met de nieuwe sleutel. Vergrendelen wist alleen de cookie in deze browser.

## Probleemdiagnose

| Symptoom | Controle |
|---|---|
| `required variable … is missing` | `.env` ontbreekt of mist een geheim of `AIMM_DB_PORT`: `sh docker/setup-env.sh` |
| `api` start niet: `Ongeldige configuratie: AIMM_API_KEY …` | Sleutel ontbreekt of is te kort: `sh docker/setup-env.sh` of zelf een langere waarde |
| `api` of seed: `password authentication failed for user "aimm_app"` | Gebruik de oorspronkelijke `.env` die bij dit volume hoort. Ontbreekt die, kies dan voor een nieuwe instantie een nieuwe `COMPOSE_PROJECT_NAME` en bijpassende `AIMM_HOSTNAME` in `.env`, en voer de installatiestappen uit; het oude volume blijft behouden |
| Import: `Ongeldige configuratie: EODHD_API_KEY …` (exit 2) | Sleutel ontbreekt in `.env` of `-e EODHD_API_KEY` ontbreekt in het commando |
| Import: `… geldige eodhd-identifiers; verwacht precies één` | Het effect heeft geen of meerdere op vandaag geldige `eodhd`-identifiers |
| Import: `Er loopt al een import` | Wacht tot de andere import klaar is; een afgebroken import geeft de lock vrij |
| Pagina toont het ontgrendelscherm | Sleutel uit `.env` invullen; na rotatie of 30 dagen opnieuw nodig |
| Ontgrendelen of opslaan geeft "Origin niet toegestaan" (403) | Open de pagina via `http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>`, niet via `127.0.0.1` |
| Pagina toont "Er zijn nog geen aandelen" | Seed nog niet uitgevoerd |
| Pagina toont "De API is niet bereikbaar" | `docker compose ps api` en `docker compose logs api`; de rewrite bereikt `api` niet |
| Pagina of API geeft 503 | Readinesscommando hierboven; `docker compose ps db`; migratie uitgevoerd? |
| Poort bezet (`setup-env.sh`) | Pas `AIMM_WEB_PORT` of `AIMM_DB_PORT` in `.env` aan en maak `web` of `db` opnieuw aan (`docker compose up -d --no-deps <dienst>`) |
| `verify-1b.sh`: geen vrij poortpaar in 8600-8699 / 18600-18699 | Na een onderbroken run (bijvoorbeeld uitval van de Engine of `kill -9`) kunnen resten blijven: `sh scripts/verify-cleanup.sh` toont verlaten `aimm-verify-*`-projecten, `--apply` ruimt ze op |
| `migrate`: image ontbreekt | Eerst `docker compose build` (bouwt `<project>-backend`) |
| Beheermenu: "wacht op de back-updienst" | `docker compose ps backup` en `docker compose logs backup`; draait de dienst en is de migratie uitgevoerd? |
| `backup` herstart steeds: `Geweigerd: AIMM_BACKUP_DIR …` | Alleen main mag `AIMM_BACKUP_DIR` zetten; haal hem uit de `.env` van dit project |
| `backup` start niet bij main: `bind source path does not exist` of `Geweigerd: /backups is niet schrijfbaar` | `/srv/aimm-backups` ontbreekt op de host van de Engine of is niet van `pma-docker` (de containerroot van de rootless Engine) |
| `backup` herstart steeds in een worktree: `Geweigerd: /backups is niet schrijfbaar … (eigenaar 999:999 …)` | Volume van vóór de dienst als containerroot draaide. Alleen in een worktree (de back-ups daarin gaan verloren): `docker compose rm -sf backup`, `docker volume rm <COMPOSE_PROJECT_NAME>_backups`, `docker compose up -d backup` |
| Logboek van `backup`: `Documentkopie mislukt: <map>/<sha256>` | Het bestand is niet leesbaar voor de dienst (moet 0644 zijn, mappen 0755) of de bestemming is vol; de volgende back-up probeert het opnieuw |
| Download: "Het bestand van dit document ontbreekt in de documentopslag" (500) | Het bestand staat niet (meer) in het volume `documents`, bijvoorbeeld na herstel van een back-up van vóór het verwijderen: zet het terug uit de back-up (Documenten per aandeel → Documentvolume verloren) |
| Document blijft `bezig` | De API herstartte tijdens het uitlezen, of de database was onbereikbaar bij het vastleggen (logboek: `Tekstextractie niet vastgelegd`); **Opnieuw uitlezen** start een nieuwe extractie |
| `mislukt`: "tijdlimiet van 120 seconden overschreden" of "uitvoerlimiet …" | Het bestand is te groot of te zwaar voor de limieten in `evidence/adapters/pdf_text.py`; meld het, de limieten zijn een besluit |
| Upload: "Het bestand is groter dan 50 MB" (413) | Alleen bestanden tot 50 MB; een groter bestand wordt niet bewaard |
| Herstel: `Niet hersteld: andere schemaversie …` | De back-up hoort bij een andere migratieversie dan de database; herstel alleen een back-up met dezelfde versie |
| Driftcontrole faalt | `sh scripts/api-types.sh` en de diff van `frontend/src/generated/` committen |
