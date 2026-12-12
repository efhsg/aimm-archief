# AIMM — Technisch implementatieplan

**Datum:** 30 oktober 2026  
**Versie:** 1.40  
**Status:** Plan voor fase 1 (ontwikkelfundament); fase 1 is uitgevoerd en geaccepteerd, zie
[Afsluiting fase 1](aimm_implementation_report_phase1.md#afsluiting-fase-1). De technische
afspraken in dit plan blijven gelden voor latere fasen. Het eerste gebruikscontract (§7) beschrijft
alleen de doorsnede van fase 1; het actuele gedrag van Securities staat in
[ARCHITECTURE → Securities](../ARCHITECTURE.md#securities). De voortgang staat in de [todo](aimm_todo.md).  
**Doelproject:** `/opt/dev/aim/aimm`

## 1. Doel en oplevergrens

Fase 1 levert een zelfstandige ontwikkelomgeving waarin een Next.js-interface via
FastAPI een fictief aandeel uit PostgreSQL toont en laat hernoemen. Claude en Codex
schrijven en onderhouden de code; zij moeten hun eigen wijzigingen kunnen controleren.

| Deel | Inhoud |
|---|---|
| **1a Skelet** | Repository, tooling, Compose met `db`/`api`/`web`/`migrate`, Securities-migratie en seed, leesroutes, read-only pagina, snelle controles in de PromptManager-runner, README |
| **1b Gebruiksketen** | Single-user sleutel, hernoemen, OpenAPI-typen met driftcontrole, importgrenzen, lichte CI, gebouwde start en schone installatie |

Buiten fase 1: back-up en herstel, private HTTPS-ingang, worker, leveranciersimport, AI-functionaliteit,
financiële berekeningen en productiedeployment. Back-up en herstel worden ingericht
vóór de eerste echte import in fase 2; het beleid staat in de
[techstack](aimm_techstack.md#back-up--vastgesteld). Fase 1 gebruikt alleen
localhost; de private HTTPS-ingang volgt zodra AIMM vanaf een ander apparaat wordt gebruikt.

Het [plan van aanpak](aimm_plan_van_aanpak.md) beheert fasevolgorde en acceptatie,
de [codestandaard](../.claude/rules/coding-standards.md) coderegels en het
Securities-referentiepatroon, de [techstack](aimm_techstack.md) de technologierichting.
Dit plan beheert de technische inrichting van fase 1. De naamformule voor nieuwe
Compose-projecten wordt beheerd door het [setupscript](../docker/setup-env.sh);
documentatie verwijst voor die formule naar het script. Wijzig een afspraak bij haar
eigenaar. De [todo-lijst](aimm_todo.md) is de enige voortgangslijst.

## 2. Vastgelegde keuzes

| Onderwerp | Besluit |
|---|---|
| Architectuur | Eén repository; modulaire monoliet met expliciete publieke contracten |
| Backend | Python 3.15 (uv-beheerd; runner 3.15.2), FastAPI, Pydantic 2, SQLAlchemy 2.x synchroon met psycopg 3, Alembic; `uvicorn` zonder `[standard]` |
| API | REST/JSON onder `/api/v1`, beschreven met OpenAPI |
| Frontend | TypeScript 6.0.x, Next.js 16.4.x met App Router, React volgens Next.js |
| Database | PostgreSQL 18 |
| Dependencybeheer | uv ≥ 0.13 met `uv.lock` (runner 0.13.6); pnpm 12.x met `pnpm-lock.yaml`, vastgelegd via `packageManager`, geen corepack (runner 12.16.1) |
| Node | 26 LTS, gelijk aan de PromptManager-runner (26.13.0) |
| Kwaliteit | ruff, mypy strict, import-linter; `tsc` strict, ESLint (flat config); pytest voor de kern; geen browsertests behalve de proef op invoerbehoud (`scripts/verify-invoerbehoud.sh`, [testing.md](../.claude/rules/testing.md#alleen-de-kern-testen)) |
| API-typen | openapi-typescript, gegenereerd uit een geëxporteerd schema |
| Compose | Eén Compose-project per worktree; naam volgens het [setupscript](../docker/setup-env.sh), naam en webpoort uit `.env`; nieuwe instanties vanaf poort 8505; `aimm-dev`/8504 alleen via de bestaande `.env` van main; `verify-1b.sh` in een wegwerpproject vanaf 8600 |
| Toegang | Eén eigenaar, één langlevende API-sleutel; geen gebruikers of rollen |
| Repository en CI | GitHub `efhsg/aimm`, private tot fase 2; lichte GitHub Actions-controle bij push (`sh scripts/check.sh`), geen deployment |
| Agentomgeving | Ontwikkelen via PromptManager, project-stack `static`, root `/projects/aim/aimm`; zie hoofdstuk 3 |

Exacte patchversies worden bij stap 0 vastgelegd in Dockerfiles, `.python-version`,
`packageManager` en lockfiles, niet in dit plan. Images krijgen geen `latest`-tag.
Next.js gaat mee in het gewone dependencyonderhoud en is actueel vóór fase 2.
TypeScript blijft op 6.0.x: TypeScript 7 heeft nog geen JavaScript-API, waardoor
typescript-eslint (peer-range `<6.1.0`) en openapi-typescript (getest: crash) er niet mee werken.
Heroverweeg zodra typescript-eslint TypeScript 7 ondersteunt.

## 3. Uitvoeringscontract

AIMM-processen draaien uitsluitend in containers. De agent voert beide lagen zelf uit
in de PromptManager-runner. Voor laag 2 wijst `DOCKER_HOST` daar naar de rootless
agent-Engine van PromptManager (`docker/agent-docker/README.md` in die repository).
Erwin richt die Engine en de koppeling met de runner eenmalig in op de host en
bedient voor AIMM verder geen Docker.

| Laag | Wie | Wat | Waar |
|---|---|---|---|
| 1 Snel | Agent | Dependencies installeren uit locks, formatting, linting, typen, importgrenzen, pytest zonder database, OpenAPI-export en typegeneratie | PromptManager-runner (Node 26, uv, Python 3.15, pnpm) |
| 2 Zwaar | Agent | Imagebuilds, starten, migraties, PostgreSQL-integratietests | PromptManager-runner via de agent-Engine: Compose-commando's uit de README en `scripts/verify-1b.sh` |

Laag 1 gebruikt de commando's uit [project.md](../.claude/config/project.md#commandos), laag 2 die uit
de [README](../README.md); op de host en in de runner zijn ze gelijk.

- De agent-Engine krijgt geen hostpaden van projecten. AIMM gebruikt daarom geen
  bind-mounts van projectbestanden: wat een container nodig heeft, komt via de
  buildcontext in de image (`COPY`), zoals `docker/db-init.sh` en de lockfilecontrole
  (stage `lockcheck`). De enige bind-mount is de back-upmap van main
  (`AIMM_BACKUP_DIR`, een hostpad buiten elk project). `.env` blijft `600`; die leest
  alleen de Compose-client, niet een container.
- De runner ziet `127.0.0.1` en de luisterpoorten van de host niet. HTTP-controles
  lopen daarom binnen het stacknetwerk (`docker compose exec -T web …`) en
  `docker/setup-env.sh` toetst een webpoort met een probecontainer op de Engine.
  De hostbinding van `web` controleert `verify-1b.sh` met `docker inspect`. Chromium
  opent in het stacknetwerk de echte web-origin en verbindt via `--host-resolver-rules`
  met `web:3000`, zodat Origin en cookiehost gelijk zijn aan die op de host.

- In de runner staat `/opt/dev` op `/projects`; AIMM is daar `/projects/aim/aimm`.
  Gebruik in configuratie en scripts alleen relatieve paden.
- `/tmp` in de runner is `noexec`. Maak virtuele omgevingen, builds en tijdelijke
  projecten in de worktree of onder `$HOME`, niet in `/tmp`.
- De runner mag `backend/.venv` en `frontend/node_modules` in de worktree aanmaken.
  Ze staan in `.gitignore` en `.dockerignore`; AIMM-containers mounten ze nooit.
- Tests die PostgreSQL nodig hebben krijgen de pytest-marker `integration`; laag 1
  draait `-m "not integration"`.
- Agentisolatie volgt het bestaande PromptManager-niveau, zoals bij groeiwijze.nl.
  Aanscherping hoort bij het beheer van PromptManager.
- `.env` bevat in fase 1 alleen ontwikkelgeheimen. Echte leveranciers- of providercredentials
  komen pas in latere fasen en staan dan buiten de worktree.
- PromptManager beheert de worktrees (`/opt/dev/aim/aimm-<suffix>`) met stack `static`:
  geen setupstappen. De repository gebruikt `worktree.useRelativePaths=true`, zodat
  worktrees op de host en in de runner werken.
- Eigen database per worktree: elke worktree is een eigen Compose-project met eigen
  containers, netwerk en PostgreSQL-volume. Het setupcommando maakt de ontbrekende
  `.env` van de worktree aan met eigen `COMPOSE_PROJECT_NAME` volgens het
  [setupscript](../docker/setup-env.sh), webpoort, hostnaam en (vanaf 1b) sleutel.
  Start een tweede stack pas wanneer je hem nodig hebt. `verify-1b.sh` raakt de
  werkinstantie niet: het draait in een eigen wegwerpproject en ruimt dat na afloop op.
- Elke instantie heeft een eigen hostnaam: `<COMPOSE_PROJECT_NAME>.localhost`,
  vastgelegd als `AIMM_HOSTNAME` in `.env`. Host-only cookies zijn per hostnaam
  gescheiden, een andere poort alleen niet.
- Eén schrijvende agentrun per worktree.

## 4. Repository-indeling

| Pad | Inhoud |
|---|---|
| `project/` | Projectdocumentatie |
| `README.md` | Installatie, start, controles en probleemdiagnose |
| `ARCHITECTURE.md` | Compact overzicht van de ingevoerde modules |
| `CLAUDE.md`, `.claude/` | Agentcontract (regels, projectconfiguratie, skills); `AGENTS.md` verwijst alleen |
| `backend/pyproject.toml`, `backend/uv.lock`, `backend/.python-version` | Backendpackage en toolingconfiguratie |
| `backend/src/aimm/application/` | HTTP, CLI, use-cases, configuratie en samenstelling |
| `backend/src/aimm/securities/` | Eerste domeinmodule en opslagadapter |
| `backend/migrations/` | Alembic-migratiegeschiedenis |
| `backend/tests/` | Gerichte unit- en integratietests |
| `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/pnpm-workspace.yaml` | Frontendpackage, lock en pnpm-instellingen (toegestane buildscripts) |
| `frontend/src/app/`, `frontend/src/components/`, `frontend/src/lib/` | Routes, componenten en API-client |
| `docker/`, `compose.yaml` | Images en lokale diensten |
| `artifacts/` | Genegeerde logs en browserdiagnostiek |

Maak geen lege modules voor latere fasen. Publieke modulegrenzen, transacties en
importuitzonderingen staan in de [codestandaard](../.claude/rules/coding-standards.md).

### Frontend en API

- Next.js stuurt `/api/v1/*` via een beperkte rewrite door naar de interne FastAPI-service;
  geen eigen authenticatie of bedrijfslogica in de rewrite. De bestemming komt uit
  serverconfiguratie.
- De pagina gebruikt een Server Component voor de structuur en een Client Component
  die via één gedeelde API-client ophaalt. Ophalen gebeurt tijdens gebruik, niet tijdens
  de build; de build vereist geen draaiende API.
- De API-client behandelt fouten, time-outs en annulering op één manier. Een `401`
  toont het ontgrendelscherm. Een ouder antwoord overschrijft geen nieuwere selectie.
- Na een geslaagde mutatie gebruikt de client het teruggegeven object. Geen
  automatische retries van writes, geen optimistische updates, geen gedeelde cache.
- Server Actions en Route Handlers bevatten geen bedrijfslogica. Kies geen
  component- of chartbibliotheek voor deze voorbeeldpagina.
- TypeScript-typen worden gegenereerd uit een OpenAPI-export die geen database of
  sleutel nodig heeft. Gegenereerde bestanden worden niet handmatig gewijzigd.

## 5. Docker, dependencies en configuratie

| Service | Uitvoering | Opslag en bereikbaarheid |
|---|---|---|
| `web` | Next.js in eigen Node-image | `127.0.0.1:<AIMM_WEB_PORT>` uit `.env` (8504 alleen voor main) |
| `api` | FastAPI in Python-image | Alleen intern; `/health/live` en `/health/ready` |
| `db` | PostgreSQL 18 | Eigen volume; `127.0.0.1:<AIMM_DB_PORT>` uit `.env` (`AIMM_WEB_PORT` + 10000; 18504 voor main) voor een databaseclient op de host, nooit op een ander adres |
| `migrate` | Eenmalig commando, zelfde backendimage | Expliciet vóór de API |

Geen vaste `container_name` en geen extern gedeeld netwerk. Applicatieprocessen
draaien zonder root. `db` gebruikt de officiële PostgreSQL-image met alleen
`docker/db-init.sh` erin en draait direct als `postgres` (`user: postgres`,
`cap_drop: [ALL]`), zonder root-entrypoint. Uitzondering: de back-updienst draait als
containerroot zonder capabilities, zodat hij op de rootless agent-Engine als
`pma-docker` in de hostmap van main schrijft (README: Back-up en herstel). Mount geen
Docker-socket, SSH-map of PromptManager-credentials.

**Dependencies.** Elke Dockerfile heeft een kleine `tooling`-stage met de gepinde
uv/Python- of Node/pnpm-versie. Lockfiles ontstaan en wijzigen in de PromptManager-runner,
met precies die versies; de stage `lockcheck` controleert ze als build-stap, zonder
mounts. Applicatie-images installeren met `uv sync --locked`
en `pnpm install --frozen-lockfile`. De backendomgeving staat in `/opt/venv`, de
frontenddependencies in `/app/node_modules` van de image. Geen bind-mounts van
projectpaden en geen dependencyvolumes die een nieuwe image overschaduwen.
Starten werkt dependencies nooit bij. Een dependencywijziging: lockfilediff controleren,
image herbouwen, alleen de betrokken container vervangen; databasevolumes blijven.
Behoud de dependency-isolatie van pnpm; leg toegestane buildscripts vooraf vast.

**Configuratie.** Lever `.env.example`, `.gitignore` en `.dockerignore`. Geheimen
blijven buiten Git, buildcontext, browserbundel en logs. Setup overschrijft een
bestaande `.env` nooit. `compose.yaml` bevat geen vaste projectnaam of poort.
Documenteer `COMPOSE_PROJECT_NAME`, web- en databasepoort en hostnaam, databaseconfiguratie,
testdatabase, logniveau, interne API-URL, web-origin en `AIMM_API_KEY`.
`DATABASE_URL` en de sleutel gaan alleen naar backendprocessen; de frontend krijgt
geen credentials. Configuratie wordt bij start gevalideerd met een bruikbare fout
zonder geheime inhoud. Logs gaan naar stdout/stderr met request-ID; geen payloads.

Een gebouwde start zonder bronmounts moet werken. Een imagebuild vereist geen
database, leveranciers- of LLM-account.

## 6. Single-user toegang (fase 1b)

Fase 1a draait alleen op localhost met fictieve data en heeft nog geen sleutel.

- Eén willekeurige sleutel van minimaal 256 bits, eenmalig gemaakt door het
  setupcommando, met beperkte bestandsrechten in de genegeerde `.env`. Een bestaande
  waarde blijft. Zonder sleutel start de API niet.
- `POST /api/v1/auth/unlock` controleert de sleutel in constante tijd en zet een
  host-only cookie: `HttpOnly`, `SameSite=Strict`, `Path=/api/v1`, `Secure` zodra
  HTTPS wordt gebruikt, geldigheid configureerbaar (standaard 30 dagen).
  `POST /api/v1/auth/lock` wist de cookie. Het formulier leegt zijn veld; JavaScript
  bewaart de sleutel nergens.
- Browserrequests gebruiken alleen de cookie, lokale CLI-clients `Authorization: Bearer`.
  Alle andere routes falen met `401`; health-routes zijn alleen intern bereikbaar.
- Wijzigende cookie-requests: `Origin` moet de geconfigureerde web-origin zijn en
  het mediatype moet kloppen. Geen brede CORS. Persoonlijke antwoorden krijgen
  `Cache-Control: no-store`.
- Met `AIMM_LOCAL_TRUST=1` accepteert de API op een lokale HTTP-origin ook
  browserrequests zonder bearer of sessiecookie als `X-Forwarded-Host` exact met
  de host en poort van die origin overeenkomt en `Sec-Fetch-Site` `same-origin`
  is, met dezelfde Origin- en mediatypecontrole bij wijzigingen.
- Een optionele `AIMM_PRIVATE_ORIGIN` (alleen `https`) is een tweede toegestane origin
  voor andere apparaten via `tailscale serve` op de host, met een `Secure`-cookie; een
  request met `X-Forwarded-For` kwam via een ingang en krijgt geen lokaal vertrouwen.
- Sleutel, cookie en Authorization-header komen niet in logs of traces. Rotatie:
  waarde vervangen en de API herstarten; oude sleutel en cookies vervallen.
- De backend gebruikt een applicatierol zonder superuser- of migratierechten;
  migraties een eigen rol. De testdatabase en testgebruiker staan los van de
  applicatiedatabase; fixtures controleren de database-identiteit vóór ze data wissen.

## 7. Database en eerste gebruikscontract

Eén PostgreSQL-server, één applicatiedatabase, een schema per ingevoerde module
(eerst `securities`). Synchrone SQLAlchemy-sessies; blokkerende aanroepen niet op de
async eventloop. Alembic beheert één migratiegeschiedenis; autogeneratie is een
voorstel dat wordt gecontroleerd. Web- en workerprocessen migreren niet zelf.

### Eerste gebruikscontract

Dit contract begrenst fase 1; het is een referentiepatroon, geen definitief
effectenregister. Het Securities-model mag in fase 2 na de canonical-validatie
worden vervangen.

Routes, velden en statuscodes staan in OpenAPI, de bron voor het transportcontract:
`frontend/src/generated/openapi.json` (geëxporteerd met `sh scripts/api-types.sh`,
bewaakt door de driftcontrole). Lijst (`GET /api/v1/securities`) en detail
(`GET /api/v1/securities/{security_id}`) horen bij 1a, hernoemen (`PATCH`) bij 1b.
Hieronder alleen het gedrag dat OpenAPI niet vastlegt.

De seed maakt onderneming, effect en notering atomair aan via een stabiele interne
seedidentiteit: het fictieve aandeel `AIMM-DEMO` op beurscode `DEMO` in `EUR`, met
beginnaam `AIMM Demo-aandeel`; de UI toont altijd een fictief-label. Het `id` is een
UUID die bij de eerste seed ontstaat. Herhaald seeden behoudt identifiers en
gebruikerswijzigingen. Geen seed tijdens de normale start.

De lijst is gesorteerd op `id`; leeg geeft `[]`. Alleen `name` is bewerkbaar:
witruimte trimmen, daarna 1–200 tekens, geen impliciete conversie. `PATCH` geeft het
volledige object na commit. Een ongeldige wijziging schrijft niets. Bij gelijktijdige
wijzigingen wint de laatste commit. Geen create-, delete- of foutinjectie-endpoints.

De frontend haalt de lijst op en opent het gekozen aandeel via de detailroute,
zonder hardgecodeerd ID. Toon laden, leeg, succes en fout. Bij een mislukte opslag
blijft de invoer staan; toon geen succes vóór bevestiging door de API.

`/health/live` bewijst dat het proces reageert. `/health/ready` controleert met
begrensde wachttijd de database en de verwachte migratiestatus.

## 8. Stappen

### Stap 0 — Startcontrole

- Laag 1 in de runner werkt: Node 26, uv, Python 3.15 en pnpm voor de appgebruiker.
- PromptManager-project voor AIMM is ingericht: stack `static`, root `/projects/aim/aimm`,
  uitgesloten mappen `.venv`, `node_modules`, `.next`, `artifacts`; relatieve worktreepaden aan.
- Git- en GitHub-binding vastgesteld; maak niet blind een nieuwe repository.
- Webpoort vrij; exacte patchversies gekozen.

**Gereed:** de agent kan in de runner `uv` en `pnpm` gebruiken binnen de AIMM-worktree.

### Stap 1a — Skelet

- Indeling, tooling-stages, packages en lockfiles; ruff, mypy, import-linter, `tsc`,
  ESLint en pytest geconfigureerd.
- Compose met `db`, `api`, `web`, `migrate`, zonder vaste projectnaam of poort;
  setupcommando dat per worktree een `.env` aanmaakt; Securities-mapping, eerste migratie, seed.
- Leesroutes en health-routes; read-only pagina met laad-, leeg- en foutstatus.
- README met hostcommando's; de commandosectie in `AGENTS.md` geverifieerd.

**Gereed:** bouwen en starten volgens de README slaagt (`scripts/verify-1a.sh`, sinds 1b
opgenomen in `scripts/verify-1b.sh`); de
pagina toont het fictieve aandeel. De agent draait laag 1 zelf groen. Migratie op een lege database slaagt,
een tweede keer wijzigt niets. Gegevens overleven `down`/`up`.

### Stap 1b — Gebruiksketen

- Sleutel, ontgrendelen/vergrendelen en de authcontroles uit hoofdstuk 6.
- `PATCH`, naamveld met opslaan, OpenAPI-typen met driftcontrole.
- Integratietest voor atomiciteit van de seed.
- Lichte GitHub Actions-controle; bewijs van dependencyonderhoud; gebouwde start
  zonder bronmounts; schone installatie met nieuwe volumes.

**Gereed:** alle controles uit hoofdstuk 9 zijn uitgevoerd of staan expliciet open.

### Laag-2-commando's (agent)

| Handeling | Commando |
|---|---|
| Tooling-image bouwen | `docker build --target tooling …` per Dockerfile (README legt context en tag vast) |
| Images bouwen | `docker compose build` |
| Database starten | `docker compose up -d db` |
| Migreren | `docker compose run --rm migrate` |
| Applicatie starten | `docker compose up -d web api` |
| Status en logs | `docker compose ps`, `docker compose logs` |
| Stoppen | `docker compose down` (zonder `--volumes`) |

De README geeft per handeling het exacte commando, ook voor laag-2-controles via
`docker compose run --rm`. Scripts binnen containers roepen zelf geen Docker aan.

## 9. Acceptatie

Eén compacte opleverdoorloop per deel, geen aparte test per regel. De doorloop:
ontgrendelen, lezen, hernoemen, onafhankelijk opnieuw lezen, opnieuw seeden,
containers vervangen en de wijziging opnieuw controleren.

| Controle | Vereist bewijs | Deel |
|---|---|---|
| Agentworkflow | Beide agents volgen `AGENTS.md` en draaien laag 1 zelf | 1a |
| Falende controles | Een tijdelijke verboden import en typefout laten de controles falen; daarna hersteld | 1a |
| Migraties | Lege database naar head; tweede run zonder wijziging; testdatabase apart | 1a |
| Persistentie | Record blijft na stop/start | 1a |
| Gereedheid | Database-uitval maakt readiness negatief; herstel positief | 1a |
| Zelfstandigheid | Start zonder PromptManager, host-Python, -Node of -database | 1a |
| Databasecontract | Ongeldige invoer en onbekende ID geven de bedoelde fout | 1b |
| Single-user toegang | Zonder of met foute sleutel `401`; cookie niet leesbaar door JavaScript; rotatie trekt toegang in; vreemde origin kan niet muteren | 1b |
| Atomiciteit | Mislukte notering laat geen gedeeltelijke identiteit achter | 1b |
| Frontendketen | Browser toont, hernoemt en herstelt na een fout | 1b |
| Contractaansluiting | Driftcontrole slaagt en wijzigt geen werkbestanden | 1b |
| Dependencies | Installatie wijzigt geen lockfiles; gewijzigde dependency is actief na herbouw, seedrecord behouden | 1b |
| Gebouwde start | Build zonder API/database; start zonder bronmounts; rewrite werkt | 1b |
| Schone installatie | Build en start vanuit README, lockfiles en nieuwe volumes | 1b |
| CI | Een geslaagde run op GitHub | 1b |

Leg per controle vast: getoetste versie, commando, uitvoerder, exitstatus en
loglocatie. Uitvoering door Erwin telt als bewijs. Een niet-uitgevoerde controle
blijft open; een geschreven workflowbestand bewijst geen geslaagde CI-run. Bij later
onderhoud: alleen de controles die de wijziging raakt ([testing.md](../.claude/rules/testing.md#alleen-de-kern-testen)).

## 10. Naslag

Raadpleeg bij implementatie de documentatie van de gepinde versies:
[FastAPI en Docker](https://fastapi.tiangolo.com/deployment/docker/),
[Next.js rewrites](https://nextjs.org/docs/app/api-reference/config/next-config-js/rewrites),
[SQLAlchemy](https://docs.sqlalchemy.org/en/21/intro.html),
[Alembic autogenerate](https://alembic.sqlalchemy.org/en/latest/autogenerate.html),
[uv en Docker](https://docs.astral.sh/uv/guides/integration/docker/),
[pnpm en Docker](https://pnpm.io/docker),
[pnpm-buildscripts](https://pnpm.io/cli/approve-builds),
[Docker-beveiliging](https://docs.docker.com/engine/security/).
