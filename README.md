# AIMM

Fase 1a (skelet): een Next.js-pagina toont via FastAPI een fictief aandeel uit
PostgreSQL. Alles draait in Docker; op de host zijn alleen Git en Docker Engine met
Compose v2 (BuildKit) nodig, geen host-Python, -Node of -database.

Leesroute en agentregels: [AGENTS.md](AGENTS.md). Technische inrichting:
[implementatieplan](project/aimm_implementation_plan.md). Voortgang:
[todo](project/aimm_todo.md).

## Opbouw

| Pad | Inhoud |
|---|---|
| `backend/` | FastAPI, SQLAlchemy, Alembic; `aimm.securities` (module) en `aimm.application` (HTTP, CLI, samenstelling) |
| `frontend/` | Next.js App Router; `src/lib/api-client.ts` is de enige API-client |
| `docker/` | Dockerfiles (`tooling`- en `app`-stage) en `setup-env.sh` |
| `scripts/verify-1a.sh` | Laag-2-verificatie van stap 1a, op de host of in de runner |
| `compose.yaml` | Diensten `db`, `api`, `web` en het eenmalige `migrate` |

| Dienst | Bereikbaarheid |
|---|---|
| `web` | `127.0.0.1:<AIMM_WEB_PORT>`; stuurt `/api/v1/*` door naar `api` |
| `api` | Alleen intern (`api:8000`); ook `/health/live` en `/health/ready` |
| `db` | Alleen intern; eigen volume `db-data` per Compose-project |
| `migrate` | Alleen via `docker compose run --rm migrate` (profiel `tools`) |

`api`, `migrate` en `web` draaien als UID/GID 1000, `db` (officiële `postgres`-image) direct
als `postgres` (UID 999); geen enkele container heeft extra capabilities of een root-entrypoint.

## Installatie en start

Alle commando's vanuit de worktree-root, op de host of in de PromptManager-runner
(daar wijst `DOCKER_HOST` naar de agent-Engine).

```sh
sh docker/setup-env.sh                   # maakt een ontbrekende .env (bestaande blijft)
docker compose build                     # bouwt backend- en web-image
docker compose up -d db
docker compose run --rm migrate          # lege database naar head
docker compose run --rm api aimm seed    # fictief demo-aandeel; herhaalbaar
docker compose up -d web api
docker compose ps
```

Open daarna de URL die `setup-env.sh` toont: `http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>`
(main: <http://aimm-dev.localhost:8504>). `*.localhost` wijst in de browser naar
127.0.0.1; `http://127.0.0.1:<poort>` werkt ook.

`setup-env.sh` kiest in main `aimm-dev` en poort 8504, in een worktree `aimm-<suffix>`
en de eerste poort vanaf 8505 die niet in de `.env` van een andere worktree staat en
die Docker op 127.0.0.1 kan publiceren. Dat toetst een korte probecontainer met de
`db`-image, zodat het ook in de runner klopt (die ziet de hostpoorten niet). Is 8504
in main bezet of Docker onbereikbaar, dan stopt het script zonder `.env`. De `.env`
krijgt rechten 600 en een willekeurig databasewachtwoord.

## Docker-commando's

| Handeling | Commando | Verwachte uitkomst |
|---|---|---|
| Tooling-image backend | `docker build --target tooling -t aimm-backend-tooling:py3.15.2-uv0.13.6 -f docker/backend.Dockerfile .` | Image gebouwd |
| Tooling-image frontend | `docker build --target tooling -t aimm-frontend-tooling:node26.13.0-pnpm12.16.1 -f docker/frontend.Dockerfile .` | Image gebouwd |
| App-images | `docker compose build` | `api` (image `<project>-backend`, ook voor `migrate`) en `web` gebouwd; `db` gebruikt `postgres:18.6-trixie` |
| Database starten | `docker compose up -d db` | `db` wordt `healthy` |
| Migreren | `docker compose run --rm migrate` | `Running upgrade  -> 0001`; een volgende run toont geen upgrade |
| Seeden | `docker compose run --rm api aimm seed` | `Seed gereed: AIMM-DEMO 'AIMM Demo-aandeel' (id …)`; herhalen geeft hetzelfde id |
| Applicatie starten | `docker compose up -d web api` | `api` en `web` worden `healthy` |
| Status en logs | `docker compose ps`, `docker compose logs api web` | Requestregels met request-ID, zonder payloads |
| Readiness | `docker compose exec web node -e "fetch('http://api:8000/health/ready').then(async (r) => console.log(r.status, await r.text()))"` | `200 {"status":"ready"}`; zonder database of migratie `503 {"status":"not_ready"}` |
| Stoppen | `docker compose down` (zonder `--volumes`) | Containers en netwerk weg; volume `db-data` blijft |

### Verificatie stap 1a in één commando

```sh
sh scripts/verify-1a.sh
```

Het script maakt zo nodig `.env`, begint daarna met `docker compose down --volumes`
(de fictieve database van dit project wordt gewist) en toetst of de webpoort vrij is.
Daarna doorloopt het alle stappen hierboven: tooling- en app-images, migratie twee keer,
seed twee keer, poorten en gebruikers, pagina en API via `web`, persistentie na
`down`/`up` en readiness met en zonder database. HTTP-verzoeken gaan vanuit de
`web`-container naar de servicenamen, zodat het script ook in de runner werkt.
Het stopt bij de eerste afwijking met exitstatus 1 en schrijft alles met tijdstempels
naar `artifacts/verify-1a-<UTC>.log`, bij een fout aangevuld met `docker compose ps -a`
en `docker compose logs`. Daarna blijft de stack draaien. Het script gebruikt naast Docker
en Compose alleen `sh docker/setup-env.sh` en `git` (alleen-lezen, voor de commit in het log).

Wijzig je code, bouw dan alleen de betrokken image opnieuw en vervang die container,
bijvoorbeeld `docker compose build api && docker compose up -d api`. Starten werkt
dependencies nooit bij; de database blijft in zijn volume.

### Tooling-images: lockfiles en dependencies

De tooling-stages bevatten exact dezelfde uv/Python- en Node/pnpm-versies als de
runner. Gebruik ze voor lockfilecontrole en dependencywijzigingen:

```sh
docker run --rm -v "$PWD/backend:/work" aimm-backend-tooling:py3.15.2-uv0.13.6 uv lock --check
docker run --rm -v "$PWD/backend:/work" aimm-backend-tooling:py3.15.2-uv0.13.6 uv add <pakket>
docker run --rm -v "$PWD/frontend:/work" aimm-frontend-tooling:node26.13.0-pnpm12.16.1 pnpm install --lockfile-only --frozen-lockfile
docker run --rm -v "$PWD/frontend:/work" aimm-frontend-tooling:node26.13.0-pnpm12.16.1 pnpm add <pakket> --lockfile-only
```

De backendomgeving van de tooling-container staat in `/opt/venv` binnen de container,
niet in `backend/.venv`. Controleer daarna de lockfilediff en bouw de app-image opnieuw.

## Controles

De snelle controles (laag 1: formatting, lint, typen, importgrenzen, pytest zonder
database) staan in [AGENTS.md](AGENTS.md#commandos) en draaien in de PromptManager-runner
of in een omgeving met dezelfde toolversies. Tests die PostgreSQL nodig hebben krijgen de
marker `integration`; fase 1a heeft er nog geen.

## Configuratie

`.env` staat buiten Git en buiten de buildcontext; [.env.example](.env.example)
beschrijft elke variabele.

| Variabele | Gebruik |
|---|---|
| `COMPOSE_PROJECT_NAME` | Compose-project per worktree; ook de prefix van de images |
| `AIMM_WEB_PORT`, `AIMM_HOSTNAME` | Hostpoort van `web` (alleen 127.0.0.1) en browserhostnaam |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Database; Compose vormt hieruit `DATABASE_URL`, alleen voor `api` en `migrate` |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING` of `ERROR` voor de API |
| `AIMM_API_URL` | Interne API-URL voor de rewrite; build-argument van `web` (wijzigen vraagt een nieuwe `web`-build) |

De API valideert zijn configuratie bij start en stopt met een melding die de
variabele noemt, nooit de waarde.

## Probleemdiagnose

| Symptoom | Controle |
|---|---|
| `required variable COMPOSE_PROJECT_NAME is missing` | `.env` ontbreekt: `sh docker/setup-env.sh` |
| Pagina toont "Er zijn nog geen aandelen" | Seed nog niet uitgevoerd |
| Pagina of API geeft 503 | Readinesscommando hierboven; `docker compose ps db`; migratie uitgevoerd? |
| `api` start niet | `docker compose logs api`: configuratiefout of ontbrekende migratiebestanden |
| Poort bezet (`setup-env.sh` of stap 1 van `verify-1a.sh`) | Pas `AIMM_WEB_PORT` in `.env` aan en start `web` opnieuw |
| `migrate`: image ontbreekt | Eerst `docker compose build` (bouwt `<project>-backend`) |
