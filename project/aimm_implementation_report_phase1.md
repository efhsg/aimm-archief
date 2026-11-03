# AIMM — Implementatieverslag fase 1 (archief)

Bewijs en beperkingen per fase. Taakstatus staat uitsluitend in de [todo](aimm_todo.md).

## Fase 1a — Skelet

**Getoetste versie laag 1:** code op commit `c8ceacc` (branch `main`, niet gepusht); de
vervolgwijziging van `compose.yaml` raakt geen code die laag 1 controleert.
**Uitvoerder laag 1:** Claude (Opus 5.5) in de PromptManager-runner, 30 oktober 2026.
**Laag 2:** Claude (Opus 5.5) in de PromptManager-runner via de agent-Engine, 31 oktober
2026, op commit `647a432`; zie [Laag 2 in de runner](#laag-2-in-de-runner-31-oktober).

### Versies

| Onderdeel | Versie |
|---|---|
| Runner | Python 3.15.2 (`/opt/uv`), uv 0.13.6, Node 26.13.0, pnpm 12.16.1 |
| Images (tags op 30 okt in de registry gecontroleerd) | `python:3.15.2-slim-trixie`, `ghcr.io/astral-sh/uv:0.13.6`, `node:26.13.0-trixie-slim`, `postgres:18.6-trixie` |
| Backend (`uv.lock`) | FastAPI 0.162.0, Starlette 1.10.0, Pydantic 2.14.2, SQLAlchemy 2.1.6, psycopg 3.3.6 (binary), Alembic 1.20.1, uvicorn 0.54.0 |
| Backend-dev | ruff 0.17.3, mypy 2.4.1, import-linter 2.15, pytest 9.2.0, httpx2 2.16.0 |
| Frontend (`pnpm-lock.yaml`) | Next.js 16.4.3, React 19.3.1, TypeScript 6.0.3, ESLint 9.39.5, eslint-config-next 16.4.3, @types/node 26.6.6 |

Keuzes binnen de lijnen van het plan:

- **Next.js 16.4.3** is in de opdracht vastgelegd. Het [implementatieplan](aimm_implementation_plan.md#2-vastgelegde-keuzes)
  vroeg eerst om pinnen ná de security-release van 3 november 2026; sinds 31 oktober gaat
  Next.js mee in het gewone dependencyonderhoud en is het actueel vóór fase 2.
- **ESLint 9.39.5** in plaats van 10.x: eslint-config-next 16.4.3 gebruikt
  eslint-plugin-react, -import en -jsx-a11y, die ESLint 10 nog niet in hun peer-range hebben.
- **httpx2** in plaats van httpx voor de `TestClient`: Starlette 1.10 markeert httpx als verouderd.
- **Buildscripts:** `unrs-resolver` geweigerd in `frontend/pnpm-workspace.yaml` (reden staat erbij).
- **Rewrite:** Next.js legt rewrites vast tijdens `next build` (gecontroleerd in
  `next/dist/server/lib/router-utils/filesystem.js`); `AIMM_API_URL` is daarom een
  build-argument van `web`.
- **Images zonder bronmounts:** `api` en `web` draaien de gebouwde image; een codewijziging
  vraagt een nieuwe build van die dienst.
- **PostgreSQL:** de officiële image `postgres:18.6-trixie`, gestart met `user: postgres`
  en `cap_drop: [ALL]`. De server draait als UID 999 (niet 1000) en de entrypoint start
  niet als root. Dat werkt omdat `/var/lib/postgresql` in de image eigendom is van
  `postgres` (gecontroleerd in de officiële Dockerfile) en een nieuw named volume die
  eigenaar overneemt; een volume dat eerder door een andere UID is aangemaakt vraagt
  `docker compose down --volumes`. De eerdere eigen image (`docker/db.Dockerfile`) is vervallen.
- **Healthcheck `db` via TCP** (`pg_isready -h 127.0.0.1`): tijdens de eerste initialisatie
  luistert de tijdelijke server alleen op de unix-socket en mag `db` nog niet gezond heten.

### Laag 1: commando's en exitstatus

Commando's uit [AGENTS.md](../.claude/config/project.md#commandos), vanuit de worktree-root.

| Commando | Exit | Relevante uitvoer |
|---|---|---|
| `cd backend && uv sync --locked` | 0 | 43 pakketten opgelost |
| `cd backend && uv run --locked ruff format --check . && … ruff check . && … mypy && … lint-imports` | 0 | 16 bestanden geformatteerd; mypy strict zonder fouten; 6 contracten kept |
| `cd backend && uv run --locked pytest -m "not integration"` | 0 | 2 passed |
| `cd frontend && pnpm install --frozen-lockfile` | 0 | Lockfile up to date |
| `cd frontend && pnpm exec tsc --noEmit && pnpm exec eslint .` | 0 | Geen meldingen |

Na de controles toonde `git status` geen gewijzigde bestanden.

**Falende controles (tijdelijk, daarna teruggedraaid met `git checkout`):**

| Ingreep | Commando | Exit | Uitvoer |
|---|---|---|---|
| `aimm.application.use_cases` importeert `aimm.securities.adapters.postgres` | `lint-imports` | 1 | 2 contracten broken: adapter alleen via bootstrap; use-cases zonder adapters |
| `def _typefout() -> int: return "geen int"` in `securities/contracts.py` | `mypy` | 1 | `Incompatible return value type (got "str", expected "int")` |
| `const typefout: number = "geen getal"` in `api-client.ts` | `tsc --noEmit` | 2 | `TS2322: Type 'string' is not assignable to type 'number'` |

Na het terugdraaien waren backend- en frontendcontroles weer exit 0.

### Aanvullende waarnemingen in de runner

Waarnemingen van 30 oktober, toen de runner nog geen Docker had; geen vervanging van laag 2.

- `alembic upgrade head --sql` (offline, dummy-`DATABASE_URL`) rendert schema
  `securities` met `companies`, `securities` en `listings`; de DDL uit de ORM-mapping
  is gelijk op de volgorde van constraints na.
- `next build` met `AIMM_API_URL=http://api:8000` slaagt zonder draaiende API; de
  rewrite staat in `routes-manifest.json`.
- `next start` plus uvicorn met onbereikbare database: `/` 200 met laadstatus,
  `/api/v1/securities` via de rewrite 503 met request-ID, `/health/ready` via `web` 404.
- `aimm seed` zonder `DATABASE_URL` exit 2, met onbereikbare database exit 1;
  configuratiefouten noemen de variabele zonder waarde.
- `docker/setup-env.sh` in een wegwerprepository: main `aimm-dev`/8504, worktrees
  `aimm-feature-x`/8505 en `aimm-y`/8506, tweede run laat `.env` ongemoeid, rechten 600.
  De runner heeft geen `ss`; de controle op bezette hostpoorten is daar niet getoetst
  (sinds 31 oktober vervangen door een Docker-probe, zie laag 2).
- `compose.yaml` geparst met js-yaml (merges correct); `docker compose config` is niet uitgevoerd.
- `scripts/verify-1a.sh` (`sh -n` en een proefrun met nagebootste `docker` en `curl`):
  het goede pad doorloopt stap 0–20 met exit 0; een tweede migratie met `Running upgrade`
  stopt in stap 11 met exit 1 en voegt `docker compose ps -a` en `logs` aan het log toe.
  Dit toetst alleen de controlelogica, niet Docker zelf.

### Laag 2 in de runner (31 oktober)

**Omgeving:** PromptManager-runner als `appuser` (UID 1000, groep `pma-docker-api`),
`DOCKER_HOST=unix:///run/pma-docker/docker.sock` (rootless agent-Engine), Docker Engine
29.9.2, Compose v5.6.1. De runner heeft geen `ss` en bereikt `127.0.0.1` van de host niet.

**Aanpassingen** (commits `06d694e` en `647a432`):

- `docker/setup-env.sh` toetst een webpoort met een korte probecontainer
  (`docker run --rm -p 127.0.0.1:<poort>:5432 --entrypoint true <db-image>`) op dezelfde
  Engine die de stack start, in plaats van met `ss`. Bezet (hostproces of andere
  container) betekent een volgende poort; in main stopt het script. Elke andere
  Docker-fout, of een onbereikbare Engine, stopt het script zonder `.env`.
- `scripts/verify-1a.sh` doet de HTTP-controles van stap 16–20 vanuit de `web`-container
  (`docker compose exec -T web node -e …`) op `http://web:3000` en `http://api:8000`, in
  plaats van `curl` naar `127.0.0.1:<poort>`. Stap 1 toetst na `down` met dezelfde probe
  of de webpoort te publiceren is. `curl` is geen vereiste meer.

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Stap 1a volledig | `sh scripts/verify-1a.sh` op commit `647a432` | 0 | `ALLE CONTROLES GESLAAGD`; log `artifacts/verify-1a-20261031T153815Z.log` |
| Bezette webpoort | Zelfde script terwijl een andere container `127.0.0.1:8504` publiceert | 1 | `AFWIJKING in stap 1: poort 8504 op 127.0.0.1 is niet te publiceren`; log `artifacts/verify-1a-20261031T153735Z.log` |
| `setup-env.sh`, main | Wegwerpkloon onder `$HOME`, 8504 bezet door `aimm-dev` | 1 | `Poort 8504 op 127.0.0.1 is bezet`; geen `.env` |
| `setup-env.sh`, worktree | Wegwerpworktree, 8505 bezet door een probecontainer | 0 | `AIMM_WEB_PORT=8506`, `.env` mode 600 |
| `setup-env.sh`, Engine weg | `DOCKER_HOST=unix:///nonexistent.sock` | 1 | `Docker Engine onbereikbaar`; geen `.env` |
| Bezette hostpoort via Engine | Probe op 8503 (rootful `pma_nginx`) | 125 | `RootlessKit PortManager.AddPort(): listen tcp4 127.0.0.1:8503: bind: address already in use` |
| Bestandsrechten | `git ls-files -z \| xargs -0 stat -c '%a'` | 0 | 54× `644`, 1× `755`; geen `600` |
| Laag 1 | Commando's uit AGENTS.md (backend en frontend) | 0 | ruff, mypy, 6 contracten kept, 2 passed, `tsc` en ESLint zonder meldingen |

Waarnemingen uit het log van de geslaagde run: Python 3.15.2 en uv 0.13.6, Node v26.13.0
en pnpm 12.16.1 in de tooling-images; `uv lock --check` en `pnpm install --lockfile-only
--frozen-lockfile` op alleen-lezen mounts slagen. Migratie `-> 0001` op een nieuw volume,
tweede run zonder upgrade en `0001 (head)`. Seed twee keer hetzelfde id. `api`, `web` en
`db` healthy; alleen `web` gebonden op `127.0.0.1:8504`; UID's 1000, 1000 en 999. Via `web`:
HTML-schil met `lang="nl"` en laadstatus, lijst en detail met het seed-id en
`is_fictitious: true`, `/health/ready` 404. Na `down`/`up` precies één effect. Readiness
200, zonder `db` binnen 0 s 503 en de API 503 met `Database tijdelijk niet beschikbaar`,
na herstart weer 200.

Beperkingen:

- De images kwamen uit de buildcache van de agent-Engine (stap 2, 5 en 8 duurden
  enkele seconden). Een build zonder cache hoort bij de schone installatie van 1b.
- Dat de pagina op de host via `127.0.0.1:8504` laadt, kan de runner niet waarnemen;
  `verify-1a.sh` controleert de binding met `docker inspect`.
- De eerste host-run (`verify-1a-20261031T003332Z.log`) faalde in stap 7 op
  `Permission denied` voor `pnpm-lock.yaml` in de container. Dat past bij een bestand
  met mode `600` onder de subuid van de Engine; nu heeft geen getrackt bestand die mode.

### Browsercontrole (31 oktober)

**Uitvoerder:** Claude in de PromptManager-runner, op commit `65ac300` en de draaiende
stack uit `verify-1a.sh`. **Image:** `mcr.microsoft.com/playwright/python:v1.64.1-noble`
met het pakket `playwright==1.64.1` (in de wegwerpcontainer geïnstalleerd), Chromium
156.0.8078.4. **Netwerk:** `aimm-dev_default`, URL `http://web:3000/`; `--cap-drop ALL`,
`no-new-privileges`, geen mounts. Het controlescript ging via stdin, de screenshots
via stdout naar `artifacts/`. Ad hoc: de Playwright-smoketest in de repository volgt in 1b.

| Fase | Handeling | Waarneming |
|---|---|---|
| A | Pagina laden | Lijst `AIMM Demo-aandeel AIMM-DEMO` met label `Fictief`; detail met label, symbool `AIMM-DEMO`, beurs `DEMO`, valuta `EUR`, het seed-id |
| B | `docker compose stop api` (runner, exit 0), pagina herladen | Binnen `<main>`: `Aandelen laden mislukt: De API gaf een fout (HTTP 500).` met knop `Opnieuw proberen`; detail `Kies een aandeel.` |
| C | `docker compose start api` (exit 0), na `/health/live` op "Opnieuw proberen" klikken | Aandeel weer zichtbaar, geen foutmelding in `<main>` |

**Resultaat:** container exit 0, `BROWSERCONTROLE GESLAAGD`. Log
`artifacts/browser-1a-20261031T155448Z.log`, screenshots `…-aandeel.png`,
`…-foutstatus.png` en `…-herstel.png` (zelf bekeken).

Waarnemingen en beperkingen:

- Drie eerdere pogingen faalden op het controlescript, niet op de applicatie. Bij de
  eerste stopte de runner `api` niet (shellvariabelen in een achtergrondjob; A geslaagd).
  Bij de tweede telde de controle "geen alert" ook de route-announcer van Next.js mee
  (A en B geslaagd); die heeft `role="alert"` en lege tekst in de shadow root van
  `next-route-announcer`. De controle kijkt nu alleen binnen `<main>`. Bij de derde
  slaagde die controle, maar crashte de diagnoseregel die de announcer benoemt
  (`browser-1a-20261031T155419Z.log`). Alleen dat log van de mislukte pogingen is bewaard.
- Bij een gestopte `api` geeft de Next.js-rewrite HTTP 500, niet 502 of 503. De pagina
  meldt daarom "De API gaf een fout (HTTP 500)" en niet "De API is niet bereikbaar".
  Dat is functioneel juist, maar de tekst kan duidelijker; beoordeling hoort bij 1b.
- De lege status is niet getoetst; die is naar 1b verschoven.
- De browser draaide in het stacknetwerk, niet op de host; de hostbinding blijft
  gecontroleerd met `docker inspect`.

### Open controles

Laag 2 draait de agent met `sh scripts/verify-1b.sh` (zie de [README](../README.md#verificatie-in-één-commando));
het log in `artifacts/` legt versies, commit, commando's, exitstatus en uitvoer vast.
Tot 31 oktober was dat `scripts/verify-1a.sh`; de logs van 1a hierboven horen daarbij.

| Controle (implementatieplan, hoofdstuk 9) | Status |
|---|---|
| Migraties, persistentie, gereedheid, poorten en gebruikers (1a) | Geslaagd (31 okt), opnieuw in de schone run van 1b |
| Tooling- en app-images zonder buildcache; schone installatie met nieuwe volumes | Geslaagd (31 okt, [gebruiksketen](#gebruiksketen-31-oktober)) |
| Browser: aandeel met fictief-label, foutstatus en herstel, lege status | Geslaagd (31 okt; lege status en onbereikbare API in 1b) |
| Databasecontract, single-user toegang, atomiciteit, frontendketen | Geslaagd (31 okt, [gebruiksketen](#gebruiksketen-31-oktober)) |
| Contractaansluiting (driftcontrole) | Geslaagd (31 okt, laag 1) |
| Gebouwde start zonder bronmounts; rewrite | Geslaagd (31 okt) |
| Dependencies: installatie wijzigt geen lockfiles | Geslaagd (31 okt, schone run) |
| Dependencies: gewijzigde dependency actief na herbouw, seedrecord behouden | Uitgevoerd door een andere Claude-run ([Dependencyonderhoud](#dependencyonderhoud-31-oktober)) |
| Testdatabase apart | Geslaagd (31 okt): `aimm_test` met eigen gebruiker, alleen daar wissen de tests |
| Zelfstandigheid: start zonder PromptManager, host-Python, -Node of -database | Later aangetoond in een verse clone met alleen eigen runtimeconfiguratie en opslag; via de agent-Engine, niet op een andere host. Zie [Afsluiting fase 1](#afsluiting-fase-1) |
| CI: een geslaagde run op GitHub | Geslaagd (31 okt, Erwin; [CI-run op GitHub](#ci-run-op-github-31-oktober)) |
| Agentworkflow: Codex volgt `AGENTS.md` en draait laag 1 zelf | Geslaagd (31 okt), inclusief falende controles en volledig herstel; zie [Review 1b (Codex)](#review-1b-codex) |
| Next.js actueel vóór fase 2, via het gewone dependencyonderhoud | Gecontroleerd op 1 nov: pin en npm `latest` beide 16.4.3; zie [Afsluiting fase 1](#afsluiting-fase-1) |

## Fase 1b — Gebruiksketen

### Dependencyonderhoud (31 oktober)

**Uitvoerder:** Claude (Opus 5.5) in de PromptManager-runner, laag 2 via de agent-Engine,
op commit `a06e27e` plus de gewijzigde `frontend/pnpm-lock.yaml`. Dezelfde run herhaalde de
falende controles van 1a; het Codex-deel daarvan blijft open (zie [Open controles](#open-controles)).

**Falende controles** (log `artifacts/faalcontrole-20261031T163254Z.log`; dezelfde ingrepen
als op 30 oktober, teruggedraaid met `git checkout`):

| Ingreep | Commando | Exit | Uitvoer |
|---|---|---|---|
| `use_cases.py` importeert `aimm.securities.adapters.postgres` | `lint-imports` | 1 | `Contracts: 4 kept, 2 broken.` (adapter alleen via bootstrap; use-cases zonder adapters) |
| `_typefout() -> int` geeft `"geen int"` in `securities/contracts.py` | `mypy` | 1 | `Incompatible return value type (got "str", expected "int")` |
| `const typefout: number = "geen getal"` in `api-client.ts` | `tsc --noEmit` | 2 | `TS2322: Type 'string' is not assignable to type 'number'.` |

Na het terugdraaien: `git status` schoon, `lint-imports` 6 kept, `mypy` en `tsc` exit 0.

**Dependency-update** (log `artifacts/deps-1b-20261031T163442Z.log`):

| Handeling | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Backend zoeken | `uv tree --outdated --depth 1`; `uv lock --upgrade --dry-run --refresh` | 0 | Geen nieuwere versie; `No lockfile changes detected` (ook transitief) |
| Frontend zoeken | `pnpm outdated` | 1 | Alleen ESLint 10.14.0 en TypeScript 7.0.2, beide buiten de vastgelegde lijnen |
| Transitief zoeken | `pnpm update --lockfile-only` in een wegwerpkopie onder `$HOME` | 0 | `electron-to-chromium` 1.5.467 → 1.5.468, `node-releases` 2.0.61 → 2.0.62 |
| Bijwerken | `cd frontend && pnpm update electron-to-chromium` | 0 | Lockfilediff: alleen `electron-to-chromium` (pakket, snapshot en de verwijzing in `browserslist`); `package.json` ongewijzigd |
| Installatie | `pnpm install --frozen-lockfile` | 0 | `Lockfile is up to date`; geen verdere wijziging |
| Herbouwen | `docker compose build web`; `docker compose up -d --wait web` | 0 | Nieuwe image; alleen `web` vervangen, `db` (`f699fd6f158c`) en `api` (`8225f62cfa07`) liepen door |
| Actief | `ls -d /app/node_modules/.pnpm/electron-to-chromium@*` en resolutie langs `next` → `styled-jsx` → `@babel/core` → `browserslist` in `web` | 0 | Vóór 1.5.467, daarna 1.5.468 |
| Seedrecord | `GET http://web:3000/api/v1/securities` vanuit `web`, vóór en na | 0 | Beide keren `200` met id `d68ff803-1ae8-4428-b018-70687b1ed0cd` |

`electron-to-chromium` hangt onder `next` (via `styled-jsx`) en `eslint-config-next`, en staat
dus ook in de `web`-image.

**Daarna:** laag 1 groen (`artifacts/laag1-20261031T163655Z.log`: ruff, mypy, 6 contracten
kept, 2 passed, `tsc` en ESLint zonder meldingen) en `sh scripts/verify-1a.sh` exit 0,
`ALLE CONTROLES GESLAAGD` (`artifacts/verify-1a-20261031T163721Z.log`; stap 7 `pnpm install
--lockfile-only --frozen-lockfile` op de nieuwe lockfile geslaagd, stap 8 bouwt `web` opnieuw).

Waarnemingen en beperkingen:

- De update is transitief: backend en directe frontend-dependencies waren binnen hun lijnen
  al actueel. Next.js 16.4.3 is de `latest` op npm.
- `verify-1a.sh` begint met `down --volumes`; het seedrecord krijgt daarna een nieuw id
  (`0d29efd5-…`). Het behoud is daarom vóór die run aangetoond.
- pnpm meldt `deprecated eslint@9.39.5`. ESLint 10 blijft geblokkeerd door de peer-ranges
  van eslint-config-next (zie [Versies](#versies)).
- pnpm in de runner gebruikt de store `/projects/.pnpm-store` (buiten de worktree, sinds
  30 oktober), omdat de store onder `$HOME` niet te hardlinken is.
- Tijdens deze run schreef een tweede agentrun in dezelfde worktree (vanaf 16:38:28Z:
  `aimm openapi`, `openapi-typescript`, `scripts/api-types.sh`). De laag-1-run en stap 8 van
  `verify-1a.sh` (klaar om 16:37:40Z) lagen daarvoor; `git status` in beide logs toont alleen
  de lockfile. Die wijzigingen zijn geen onderdeel van dit bewijs of deze commit.

### Gebruiksketen (31 oktober)

**Uitvoerder:** Claude (Opus 5.5) in de PromptManager-runner; laag 2 via de agent-Engine
(Docker Engine 29.9.2, Compose v5.6.1). **Code:** commits `5ab4498` tot en met `ae9e05b`
op `main`, gepusht; de bewijsrun hieronder liep op `ae9e05b`.

#### Keuzes binnen het plan

- **Sessiecookie:** een HMAC-SHA256-token `<verloopmoment>.<handtekening>`, ondertekend
  met de API-sleutel (`application/auth.py`). De server bewaart geen sessies; rotatie van
  de sleutel maakt alle cookies ongeldig. Vergelijkingen lopen in constante tijd.
- **Toegang:** `Authorization: Bearer` voor lokale clients, anders de cookie. Wijzigende
  cookie-requests (`PATCH`, vergrendelen) en ontgrendelen vereisen `Origin` gelijk aan de
  web-origin, en bij een JSON-body `application/json` (anders 403 of 415). Die controle
  draait als dependency vóór de bodyvalidatie: een laag-1-test liet zien dat een
  formulier-POST anders 422 kreeg in plaats van 415.
- **Web-origin:** Compose vormt `AIMM_WEB_ORIGIN` uit `AIMM_HOSTNAME` en `AIMM_WEB_PORT`.
  Via `http://127.0.0.1:<poort>` kan de browser daarom niet ontgrendelen of wijzigen; de
  README verwijst naar de hostnaam.
- **Databaserollen:** `docker/db-init.sh` maakt bij een nieuw volume `aimm_app` (geen
  superuser, `CREATEDB` of `CREATEROLE`) en de testdatabase `aimm_test` met eigen eigenaar;
  elke rol mag alleen met zijn eigen database verbinden. Migratie `0002` geeft `aimm_app`
  `SELECT`, `INSERT` en `UPDATE` op `securities` (ook via default privileges) en leesrecht
  op `alembic_version` voor readiness. `migrate` blijft `POSTGRES_USER`, de eigenaar.
  Een volume uit 1a vraagt daarom eenmalig `docker compose down --volumes`.
- **`setup-env.sh`:** een bestaande `.env` blijft staan; ontbreken daarin
  `AIMM_API_KEY`, `AIMM_DB_APP_PASSWORD` of `AIMM_DB_TEST_PASSWORD`, dan voegt het script
  alleen die toe (256 bits, 64 hextekens). Zo blijft "een bestaande waarde blijft" waar en
  krijgt de main-worktree zijn sleutel zonder dat `.env` wordt overschreven. Getoetst op
  de main-`.env` (bestaande regels gelijk, mode 600) en in een wegwerpworktree.
- **OpenAPI:** `aimm openapi` bouwt de app met placeholderconfiguratie; de engine maakt
  pas bij gebruik verbinding, dus zonder database of sleutel. `scripts/api-types.sh`
  genereert `frontend/src/generated/` (`openapi.json`, `api.ts`); `--check` vergelijkt met
  `diff -r`. Ook een extra, ontbrekend of gewijzigd bestand liet die controle falen.
  openapi-typescript 7.13.0 heeft `typescript ^5.x` als peer; met TypeScript 6.0.3 werkt
  het, pnpm meldt een peerwaarschuwing.
- **Playwright:** `@playwright/test` 1.64.1 exact gepind. De `e2e`-stage gebruikt
  `mcr.microsoft.com/playwright:v1.64.1-noble` met Node 26.13.0 en pnpm 12.16.1 uit de
  tooling-stage (de image zelf heeft Node 24.22.1, waarop `engines` faalt). Chromium opent
  de echte web-origin en verbindt via `--host-resolver-rules=MAP <host>:<poort> web:3000`
  met `web`; vooraf getoetst: `location.origin` is `http://aimm-dev.localhost:8504`.
- **Eén smoketest:** `frontend/tests/smoke.spec.ts`. De lege status en de onbereikbare
  API zijn herhaalbare browsercontroles in `verify-1b.sh` (`scripts/browser-state.mjs`),
  geen extra tests.
- **Onbereikbare API:** de Next.js-rewrite geeft dan 500 zonder `X-Request-ID`; elk
  antwoord van de API zelf heeft die header. De client meldt daarom "De API is niet
  bereikbaar." (in 1a: "De API gaf een fout (HTTP 500)").
- **Verificatie:** `verify-1a.sh` is `verify-1b.sh` geworden en bevat 1a. Standaard bouwt
  het alles zonder buildcache (`--cached` voor snelle runs); sleutel en cookie gaan alleen
  via de omgeving naar de controlecontainers.
- **Bijvangst:** `Row.tuple()` vervangen; die is deprecated in SQLAlchemy 2.1 en gaf een
  waarschuwing in de integratietest.

#### Laag 1

| Commando | Exit | Relevante uitvoer |
|---|---|---|
| `sh scripts/check.sh` (commando's uit AGENTS.md plus driftcontrole) op `ae9e05b` | 0 | ruff, mypy strict (20 bestanden), 6 contracten kept, `8 passed, 1 deselected`, `tsc` en ESLint zonder meldingen, `API-typen actueel`; log `artifacts/laag1-20261031T172251Z.log` |

Na elke stap van deze run was laag 1 groen vóór de commit.

#### Laag 2: `sh scripts/verify-1b.sh`, schone installatie

Op commit `ae9e05b`, 31 oktober 17:24–17:30Z, exit 0, `ALLE CONTROLES GESLAAGD`, 32 stappen;
log `artifacts/verify-1b-20261031T172405Z.log`, screenshots `…-leeg.png`, `…-doorloop.png`, `…-onbereikbaar.png` en
`…-herstel.png` (`…-leeg.png` en `…-onbereikbaar.png` zelf bekeken).
Bouwmodus `clean`: `docker build --no-cache` voor beide tooling-images en
`docker compose --profile tools build --no-cache` voor `backend`, `backend-test`, `web` en `e2e`.

| Controle (implementatieplan, hoofdstuk 9) | Stap | Waarneming |
|---|---|---|
| Databasecontract | 21 | Trimmen naar `Hernoemd via verify`, 200 tekens geldig; `""`, spaties, 201 tekens, getal, `null`, `{}`, extra veld, array en geen JSON 422; ongeldige UUID 422, onbekende 404; daarna naam ongewijzigd |
| Single-user toegang | 17, 24 | Zonder of met foute sleutel 401 (met `no-store`); cookie `HttpOnly; Max-Age=2592000; Path=/api/v1; SameSite=strict`, geen `Domain`; vreemde of ontbrekende Origin 403; na rotatie oude cookie en sleutel 401, nieuwe 200. Smoketest: `document.cookie` leeg |
| Rollen en testdatabase | 12, 13 | `aimm_app|f|f|f`, `aimm_test|f|f|f`; tabellen van de migratierol; `aimm_app` kan geen tabel maken en niet met `aimm_test` verbinden, `aimm_test` niet met `aimm` |
| Atomiciteit | 13 | `test_failed_listing_leaves_no_partial_seed_identity PASSED` tegen `aimm_test`, met `-W error` |
| Frontendketen | 18, 22, 23, 25 | Lege status; smoketest `1 passed` (foute sleutel, ongeldige naam met behouden invoer, opslaan zonder GET, herladen, vergrendelen); na `stop api` HTTP 500 zonder request-ID en "Aandelen laden mislukt: De API is niet bereikbaar.", na `start api` weer de naam |
| Opleverdoorloop | 19–23, 26 | Seed twee keer id `fc0a3811-…`; hernoemd in de browser; onafhankelijk gelezen; opnieuw seeden geeft `Seed gereed: AIMM-DEMO 'AIMM Demo-aandeel (hernoemd in de browser)'` met hetzelfde id; `--force-recreate` van `api` en `web` en `down`/`up`: één effect met de nieuwe naam |
| Contractaansluiting | laag 1 | `sh scripts/api-types.sh --check` in `scripts/check.sh`; `git status` daarna alleen documentatie |
| Dependencies | 4, 7, 31 | Lockfiles actueel op alleen-lezen mounts; `git hash-object` van beide lockfiles vóór en na gelijk. Gewijzigde dependency na herbouw: zie [Dependencyonderhoud](#dependencyonderhoud-31-oktober) (andere run) |
| Gebouwde start | 8, 15, 20 | Build terwijl geen container draaide; `api` en `web` `0 mounts`; `web` zonder `AIMM_API_KEY` of `DATABASE_URL`; rewrite naar `/api/v1` werkt, `/health/ready` via `web` 404 |
| Schone installatie | 1–11 | `down --volumes`, alle images zonder cache, migratie `-> 0001` en `0001 -> 0002` op het nieuwe volume, tweede run zonder upgrade |
| Migraties, persistentie, gereedheid (1a) | 10, 11, 26–29 | `0002 (head)`; één effect na `down`/`up`; readiness zonder `db` binnen 1 s 503, daarna 200 |
| Geen geheimen in logs | 30 | Sleutel, rotatiesleutel, wachtwoorden en cookie niet in containerlogs of in het log |
| CI | — | Workflow gepusht; geslaagde run later door Erwin aangetoond, zie [CI-run op GitHub](#ci-run-op-github-31-oktober) |

**Tegenproef atomiciteit** (log op 1 november met toestemming van Erwin verwijderd
wegens een zichtbaar databasewachtwoord; alleen deze historische waarneming blijft): met een
tijdelijke verborgen `commit()` in `add_company` (en een sessie zonder `begin()`-bewaking,
anders weigert SQLAlchemy die commit) faalt de integratietest met
`assert (2, 1, 1) == (1, 1, 1)`: er bleef een onderneming achter. Na terugdraaien:
`1 passed` met `-W error`.

#### Waarnemingen en beperkingen

- **CI:** `.github/workflows/check.yml` draait `sh scripts/check.sh` bij elke push
  (uv 0.13.6, Node 26.13.0, pnpm 12.16.1). `gh` in de runner heeft een ongeldig token
  (`gh auth status`: "The token in default is invalid") en krijgt op de private
  repository HTTP 404; de geslaagde runs heeft Erwin daarom vastgesteld, zie
  [CI-run op GitHub](#ci-run-op-github-31-oktober).
- **Vergrendelen** wist de cookie in de browser. Een eerder gekopieerde cookie blijft
  geldig tot het verloop (standaard 30 dagen) of tot rotatie van de sleutel.
- **`Secure`** is niet getoetst: fase 1 heeft geen HTTPS. De code zet het zodra de
  web-origin met `https://` begint.
- **Schone installatie:** `--no-cache` bouwt alle lagen opnieuw; de basisimages (`python`,
  `node`, `postgres`, `playwright`) kwamen uit de lokale store van de Engine, niet opnieuw
  van de registry.
- **Agent-Engine vol:** de eerste schone run (`artifacts/verify-1b-20261031T172129Z.log`)
  faalde in stap 8 op `no space left on device`. De Engine heeft eigen opslag van 20 GB.
  Opgeruimd: de buildcache (11,9 GB) en de ongebruikte `playwright/python`-image van de
  browsercontrole van 1a (3,5 GB); daarna 13 GB vrij. De `e2e`-image is 4,7 GB; met
  herhaalde schone builds loopt de Engine weer vol.
- **Browser:** Chromium draait in het stacknetwerk, niet op de host; de hostbinding
  blijft gecontroleerd met `docker inspect`.
- **Gelijktijdige run:** tijdens deze run voerde een andere agentrun in dezelfde worktree
  het dependencyonderhoud uit (commit `906ab18`, zie hierboven). Mijn eerste lockfilediff
  bevatte daardoor ook diens `electron-to-chromium`-update; gecommit is alleen de eigen
  wijziging (openapi-typescript), op `906ab18`.

### CI-run op GitHub (31 oktober)

**Uitvoerder:** Erwin, `gh run list -R efhsg/aimm -L 3` (buiten de runner; daar geeft
`gh run view` nog HTTP 404). Workflow "Controle" (`.github/workflows/check.yml`, laag 1
via `sh scripts/check.sh`), branch `main`, event `push`:

| Run | Commit | Status | Duur |
|---|---|---|---|
| 41224946674 | `145e972` DOC: stap 1b in README, AGENTS, architectuur, todo en verslag | ✓ | 41 s |
| 41227866742 | `974a00b` DOC: AGENTS.md werkwijze en check.sh als enige bron | ✓ | 47 s |
| 41228311702 | `82acc87` DOC: ontwikkelstandaard 1.14 ingekort; latere-faseregels naar eigenaars | ✓ | 51 s |

De commit staat niet in de uitvoer; de koppeling volgt uit de titel, die in `git log`
uniek is. De opmerking over CI in [Review 1b (Codex)](#review-1b-codex) beschrijft de
stand vóór deze vaststelling.

## Review 1b (Codex)

**Uitvoerder:** Codex, onafhankelijke reviewer in de PromptManager-runner, 31 oktober
2026. **Diff:** `906ab18..82acc87e13a2990b019b2de602b14386c5f2331b` (HEAD bij aanvang).
Gelezen: `AGENTS.md`, ontwikkelstandaard hoofdstukken 1–4, implementatieplan
hoofdstukken 4–9, README, modulebeschrijvingen in `ARCHITECTURE.md`, gewijzigde code,
tests, scripts, todo en verslag. De productcode is niet aangepast; alleen de hieronder
beschreven foutinjecties zijn tijdelijk aangebracht en volledig teruggedraaid.

**Eindoordeel: FAIL.** De bestaande controles zijn groen, maar R1 en R2 hieronder
blokkeren goedkeuring. De geslaagde agentcontrole staat los van dit productoordeel.

### Uitvoeringsbewijs

Alle commando's hieronder zijn door Codex uitgevoerd op bovenstaande versie.
Laag 2 gebruikte Docker Engine 29.9.2 en Compose v5.6.1 via de agent-Engine.

| Controle / commando | Exit | Waarneming en log onder `artifacts/` |
|---|---|---|
| `sh scripts/check.sh`, vóór de foutinjecties | 0 | ruff groen; mypy: 20 bestanden zonder fouten; 6 importcontracten kept; `8 passed, 1 deselected`; tsc, ESLint en driftcontrole groen. `review-codex-check-before-20261031T182051Z.log` |
| Verboden import onderaan `application/use_cases.py`: `import aimm.securities.adapters.postgres`; `cd backend && uv run --locked lint-imports` | 1 | `Contracts: 4 kept, 2 broken`: adapter buiten bootstrap en use-case met adapter. `review-codex-faalcontrole-20261031T182123Z.log` |
| Tijdelijk `_review_type_error() -> int` met `return "geen int"` in `securities/contracts.py`; `cd backend && uv run --locked mypy` | 1 | `Incompatible return value type (got "str", expected "int")`. Zelfde faalcontrolelog |
| Tijdelijk `const reviewTypeError: number = "geen getal"` in `src/lib/api-client.ts`; `cd frontend && pnpm exec tsc --noEmit` | 2 | TS2322: string niet toewijsbaar aan number. Zelfde faalcontrolelog |
| Foutinjecties herstellen; daarna `sh scripts/check.sh` | 0 | Alle drie bronbestanden bytegelijk hersteld; opnieuw 6 kept, 8 tests geslaagd en alle overige laag-1-controles groen. `review-codex-check-after-20261031T182133Z.log` |
| `sh scripts/verify-1b.sh` | 0 | 18:21:43–18:28:26Z, bouwmodus `clean`, alle 32 stappen geslaagd. `verify-1b-20261031T182143Z.log` en vier bijbehorende screenshots |
| Aanvullende inline TestClient-proef: `cd backend && uv run --locked python -` | 0 | Ongeldige unlock-invoer met een synthetische sleutel geeft 422 en reflecteert die sleutel in het antwoord; geen cookie gezet. `review-codex-http-randgevallen.log` |
| `docker compose run --rm -T --no-deps e2e node --input-type=module - < artifacts/review-codex-browser-randgevallen.mjs` | 0 | Invoerverlies bij vertraagd PATCH-antwoord en tegenproef van de HttpOnly-assertie gereproduceerd; oorspronkelijke naam hersteld met HTTP 200. `review-codex-browser-randgevallen.log`; controlescript naast het log |

De schone doorloop bevestigt migratie naar `0002 (head)` en een tweede migratie zonder
upgrade, beperkte applicatierechten en gescheiden databases, de atomiciteitstest tegen
`aimm_test` (`1 passed`), toegang en sleutelrotatie, PATCH-validatie, de Chromium-smoketest
(`1 passed`), idempotent seeden, vervangen van containers, persistentie na `down`/`up`
en readiness bij database-uitval (503 binnen 0 s) en herstel (200). API en web hebben
geen bronmounts; alleen web publiceert `127.0.0.1:8504`. Lockfilehashes vóór en na zijn
gelijk; gegenereerde bestanden zijn ongewijzigd. De screenshots voor leeg en
onbereikbare API zijn ook visueel bekeken.

### Bevindingen

**R1 — Blokkerend: een opslagantwoord wist nieuwere invoer.**
Bestand en regel: `frontend/src/components/security-detail.tsx:42` (naamveld blijft
bewerkbaar op regel 62–70). Het formulier schakelt alleen de opslagknop uit.
Tijdens een lopende PATCH kan de gebruiker verder typen; zodra het eerdere antwoord
arriveert, vervangt `setDraft(saved.name)` die nieuwere tekst en verschijnt
`Opgeslagen.`. De browserproef hield het echte HTTP-200-antwoord tegen na uitvoering
van de PATCH: vóór vrijgave stond er `Review: nieuwe invoer tijdens opslaan`, daarna
`Review: eerste naam`. Dit veroorzaakt stil verlies van gebruikersinvoer. De bestaande
smoketest wacht op het antwoord voordat hij verder typt en vangt dit niet.
**Voorgestelde oplossing:** maak het naamveld tijdens opslaan tijdelijk niet bewerkbaar,
of behoud een inmiddels gewijzigde draft en toon daarvoor geen opslagbevestiging.
Controleer dit met een vertraagd opslagantwoord in de bestaande browserketen.

**R2 — Blokkerend: validatiefouten sturen de sleutel terug.**
Bestand en regel: `backend/src/aimm/application/http.py:94` (`UnlockRequest`, gebruikt
door de unlock-route op regel 273). De standaard validatiefout bevat de ruwe invoer.
Een POST naar `/api/v1/auth/unlock` met de juiste Origin en bijvoorbeeld
`{"key": ["<synthetische sleutel>"]}` of een array als body met daarin een sleutel
geeft 422 met die sleutel in `detail[].input`. Beide gevallen zijn gereproduceerd
zonder echte geheimen te gebruiken of af te drukken. Dit is reflectie van aangeleverde
invoer, geen aangetoonde toegangsbypass of onthulling van een onbekende serversleutel;
het schendt wel de opdrachtregel dat een sleutel nooit in antwoorden terechtkomt.
**Voorgestelde oplossing:** geef voor validatiefouten van de unlock-route uitsluitend
geschoonde foutinformatie terug, zonder ruwe invoer, ook bij een ongeldige bodyvorm.
Alleen het veld naar `SecretStr` veranderen dekt een fout op de volledige body niet af.
Breid de bestaande HTTP-controle uit met deze twee invoervormen en controleer dat de
synthetische sleutel nergens in het antwoord staat.

**R3 — Verbeterpunt: de browserassertie bewijst HttpOnly niet.**
Bestand en regel: `frontend/tests/smoke.spec.ts:27`. De pagina staat op `/`, terwijl
de cookie `Path=/api/v1` heeft. Daardoor is `document.cookie` hier ook leeg zonder
HttpOnly. Tegenproef: alleen in de testbrowser de bestaande cookie op `httpOnly: false`
gezet; de assertie bleef waar en de aandelenpagina bleef toegankelijk.
**Voorgestelde oplossing:** controleer de sessiecookie via `context.cookies()` op
`httpOnly: true`, of voer de JavaScript-controle uit op een passend pad.
De HTTP-tests en `verify-1b.sh` controleren het HttpOnly-attribuut al; er is dus geen
aangetoonde fout in de werkelijke cookieconfiguratie.

### Opslag, grenzen, tests en administratie

Geen blokkerende bevinding bij opslag of importgrenzen: de adapter levert expliciete
contractobjecten en commit niet; de use-case omvat de transactiecontext uit bootstrap
en retourneert pas na commit. Routes bevatten geen SQL of workflowlogica. Concrete
adapterimports blijven in bootstrap; contracten en publieke Securities-operaties
kennen geen infrastructuur. De importtegenproef bevestigt het vangnet.

De seedtest heeft onderscheidende waarde: een echte unieke-sleutelfout bij de notering
moet onderneming en effect terugrollen, terwijl de bestaande identiteit behouden
blijft. De HTTP-tests beschermen de toegangsgrens; de ene smoketest toetst foutinvoer,
herstel, het PATCH-resultaat zonder extra GET en onafhankelijk opnieuw lezen.
R1 en R2 laten concrete ontbrekende controles zien; R3 beperkt één bewijsclaim.

`verify-1b.sh`, todo en het eerdere verslag sluiten aan op de waargenomen gebruiksketen.
De groene verificatie dekt de aanvullende randgevallen R1 en R2 niet. CI blijft
onbewezen: `gh api 'repos/efhsg/aimm/actions/runs?per_page=1'` gaf exit 1 / HTTP 404;
`gh auth status` gaf exit 1 met `The token in default is invalid`
(`artifacts/review-codex-ci.log`). De eerdere dependency-update is niet herhaald;
deze run bewijst lockfilebehoud bij installatie en herbouw. Start buiten PromptManager
op de host en HTTPS/Secure zijn ook nu niet getoetst. De bestaande beperkingen rond
gekopieerde cookies na vergrendelen blijven juist beschreven.

Het Codex-deel van de agentcontrole mag worden afgevinkt: lezen, groen draaien,
bedoeld falen en volledig groen herstellen zijn alle uitgevoerd. R1 en R2 vereisen
herstel en een nieuwe inhoudelijke beoordeling voordat het productoordeel PASS kan
worden. Deze review levert uitsluitend documentatiewijzigingen op.

Documentcontrole: 51 lokale links en ankers gecontroleerd, geen fouten
(`artifacts/review-codex-documentcontrole.log`); `git diff --check` exit 0.
De diff buiten dit verslag en de todo is leeg (exit 0). De al aanwezige, ongetrackte
map `.claude/` is niet gewijzigd of meegenomen.

### Herstel R1 en R2 (Claude, 31 oktober)

**Uitvoerder:** Claude (Opus 5.5) in de PromptManager-runner, laag 2 via de agent-Engine,
op `d7c2de3` plus de werkkopie die daarna als `1cd85be` en `aeba8ee` is gecommit. R3 is
niet aangepakt.

| Bevinding | Herstel | Controle |
|---|---|---|
| R2 (`1cd85be`) | Validatiefouten van `/api/v1/auth/unlock` geven alleen `type` en `msg` per fout, met `loc` `["body"]`: geen `input`, geen `ctx`, geen veldnamen uit de body. Andere routes houden de standaardfout | Nieuwe test `test_invalid_unlock_body_never_reflects_the_key`: `{"key": [s]}`, `[s]`, `[{"key": s}]` en `{s: s}` geven 422 zonder de synthetische sleutel. Tegenproef met de handler uitgeschakeld: de test faalt op `secret not in response.text` |
| R1 (`aeba8ee`) | Het naamveld is `readOnly` zolang de PATCH loopt; een tweede submit tijdens het opslaan doet niets | De smoketest houdt de PATCH in de browser vast, controleert "Opslaan…" en een niet-bewerkbaar veld, typt verder en ziet de invoer ongewijzigd; na vrijgave "Opgeslagen.". Tegenproef zonder `readOnly` (`artifacts/tegenproef-r1-20261031T184505Z.log`): `expect(locator).not.toBeEditable() failed`, daarna hersteld `1 passed` |

**Logs:** laag 1 `artifacts/laag1-20261031T184622Z.log` (exit 0), laag 2
`artifacts/verify-1b-20261031T184134Z.log` (`--cached`, `ALLE CONTROLES GESLAAGD`, stap 22
`1 passed`). De eerste laag-2-run (`artifacts/verify-1b-20261031T183916Z.log`) faalde in stap
22 op de testopzet: `route.fetch` loopt via Node, dat de `host-resolver-rules` van Chromium
niet kent (`ECONNREFUSED 127.0.0.1:8504`). De test houdt het request nu in de browser vast
met `route.continue()`.

**Beperkingen:** de smoketest houdt het request vast, niet het antwoord van een al
uitgevoerde PATCH; voor de UI is dat dezelfde toestand (een lopende PATCH). Geen schone
installatie herhaald; de wijziging raakt geen build of dependencies. Herbeoordeling van R1
en R2 door een reviewer staat open.

### Herstel R3 en 401 bij onleesbare JSON (Claude, 31 oktober)

**Uitvoerder:** Claude (Opus 5.5), op `f2d7c80` plus de werkkopie die daarna als `7a76f62`
en `1b476c6` is gecommit.

| Punt | Herstel | Controle |
|---|---|---|
| Gemist in review 1b (`7a76f62`): het log `review-codex-http-randgevallen.log` toont "PATCH zonder toegang met ongeldige JSON: HTTP 422". FastAPI meldt onleesbare JSON vóór de dependencies; hoofdstuk 6 van het implementatieplan vraagt 401 | De handler voor validatiefouten controleert eerst toegang (routes onder `/api/v1`) of Origin en mediatype (unlock); pas daarna 422 | Nieuwe test `test_access_checks_precede_invalid_json`: zonder toegang 401, vreemde origin 403 (PATCH en unlock), met toegang 422. Vóór het herstel faalde de test met `assert 422 == 401` |
| R3 (`1b476c6`) | De smoketest leest de sessiecookie uit `page.context().cookies()` en eist `httpOnly: true`, `sameSite: "Strict"` en `path: "/api/v1"` | Tegenproef (`artifacts/tegenproef-r3-20261031T190936Z.log`): `api` tijdelijk met `httponly=False` gebouwd; de smoketest faalt op `"httpOnly": false`. Hersteld en `api` opnieuw gebouwd: `1 passed` |

**Logs:** laag 1 `artifacts/laag1-20261031T190517Z.log` (exit 0, 10 unit-tests), laag 2
`artifacts/verify-1b-20261031T190532Z.log` (`--cached`, `ALLE CONTROLES GESLAAGD`).
Schone installatie met alle herstelcommits: de herhaalde agentcontrole door Codex draaide
`sh scripts/verify-1b.sh` zonder buildcache op `dd29316` met een schone worktree
(`artifacts/verify-1b-20261031T191220Z.log`, smoketest `1 passed`, `ALLE CONTROLES GESLAAGD`).

**Beoordeling van de review:** de feiten en logs van review 1b kloppen (logs, regelnummers,
reproducties en push van `cee3940` nagegaan). Twee kanttekeningen. R2 noemt een regel "dat
een sleutel nooit in antwoorden terechtkomt"; die staat in geen projectdocument (hoofdstuk 6
verbiedt de sleutel in logs en traces). De reflectie gaat naar de afzender zelf, met
`no-store`; herstel is zinvol, maar blokkerend volgt alleen als die regel bij de eigenaar
wordt vastgelegd. De voorgestelde oplossing (geen ruwe invoer) dekte bovendien een sleutel
als veldnaam in `loc` niet; het herstel in `1cd85be` wel. R1 als blokkerend is streng
(typen tijdens een korte PATCH), maar verdedigbaar: het verlies was stil.

### Agentcontrole Codex herhaald (31 oktober)

Op `dd29316` de leesroute gevolgd en de [agentcontrole](#bijlage-stap-1a--skelet)
herhaald: `sh scripts/check.sh` vóór en na de foutproeven exit 0 (10 unit-tests);
`lint-imports` exit 1, `mypy` exit 1 en `tsc --noEmit` exit 2 op de tijdelijke
fouten, alle drie bestanden byte voor byte hersteld. `sh scripts/verify-1b.sh`
zonder buildcache exit 0, alle controles geslaagd (inclusief integratietest en
Playwright). Commando's en logverwijzingen staan per stap in de todo. Index en
gevolgde werkboom waren vóór de documentatie-update schoon; het al aanwezige
ongetrackte `.claude/settings.local.json` bleef ongemoeid. Alleen todo en verslag
gewijzigd; deze uitvoering is geen inhoudelijke herbeoordeling van review 1b.

## Herbeoordeling review 1b

**Uitvoerder:** Codex, onafhankelijke reviewer, 31 oktober 2026. De fixes zijn niet
in deze run geschreven. **Beoordeeld:** `ac84f467aa20305545cf12095945fd34eb8d5750`
(`main`), met `1cd85be` (R2), `aeba8ee` (R1), `7a76f62` (401/422) en `1b476c6`
(R3). Beginstatus: gevolgde werkboom en index schoon; alleen het bestaande
`?? .claude/`, ongemoeid gelaten. `/proc/*/cwd` en `cmdline` gecontroleerd omdat
`ps` ontbreekt: alleen de eigen Codex app-server en code-mode-host, geen andere
Claude/Codex-run in deze worktree. Het recent gewijzigde verslag hoorde bij de
HEAD-commit. Vastlegging: `artifacts/herreview-preparation.log`.

Gelezen: AGENTS, README, architectuur, ontwikkelstandaard (inclusief hoofdstuk 4),
implementatieplan (met name hoofdstukken 6–7), oorspronkelijke review, herstelclaims,
beide oorspronkelijke randgevallen-artifacts en de betrokken code/tests. De
herstelverslagen zijn als claims behandeld. Productcode en bestaande tests zijn
na de tijdelijke proeven volledig hersteld; alleen dit verslag en de todo worden
gecommit. Geen push.

**Eindoordeel stap 1b: FAIL. R1 PASS, R2 PASS, R3 PASS; 401/422 FAIL op volledigheid.**
De oorspronkelijke kapotte-JSON-reproductie is opgelost, maar ongeldige UTF-8
omzeilt nog de bedoelde volgorde van foutafhandeling (N1). Dit bewijst geen
gegevens- of authenticatiebypass. De R1/R2-herstelopdracht kan wel worden afgevinkt;
het resterende toegangsprobleem blijft apart open in de todo.

### Oordeel per fix

| Punt | Oordeel, locatie en reproductie | Bewijs |
|---|---|---|
| R2 | **PASS.** `backend/src/aimm/application/http.py:280`: de unlock-handler verwijdert ruwe invoer, context en aangeleverde veldnamen. De oorspronkelijke bodies `{"key":[s]}` en `[s]`, plus geneste objecten, extra veld met sleutel als naam, null/bool/getal/string, onleesbare JSON, verkeerd mediatype en vreemde/ontbrekende Origin geven geen synthetische sleutel terug in body of headers. 422/415/403 volgens de invoer. | `cd backend && uv run --locked python ../artifacts/herreview-http.py`, exit 0, 47 proeven, `herreview-http.log`; via de gebouwde rewrite `docker compose exec -T api python - < artifacts/herreview-network.py`, exit 0, `herreview-network.log`. |
| R1 | **PASS.** `frontend/src/components/security-detail.tsx:70` maakt het veld readOnly; regel 39 blokkeert herhaald submitten, regels 35/45/51 beschermen unmount. De oorspronkelijke proef is opnieuw uitgevoerd met een echt HTTP-200-antwoord dat ná de databasewijziging wordt vastgehouden. Typen, Enter, dubbel klikken en twee extra submits houden de draft gelijk en leveren samen één PATCH. Bij een geïnjecteerde 503 blijft de draft staan, verschijnt een fout zonder succes en wordt het veld weer bewerkbaar. Herselectie/unmount en vergrendelen tijdens een lopende PATCH laten geen oud antwoord de nieuwe draft of het ontgrendelscherm overschrijven. | `docker compose run --rm -T --no-deps e2e node --input-type=module - < artifacts/herreview-browser.mjs`, exit 0, `herreview-browser.log`. Naamherstel HTTP 200. |
| 401/422 | **FAIL (onvolledig).** `backend/src/aimm/application/http.py:265` onderschept alleen `RequestValidationError`. De oorspronkelijke body `{` geeft nu zonder toegang 401, met geldige Bearer/cookie 422, met cookie en vreemde Origin 403. Maar `Content-Type: application/json` met byte `ff` geeft zonder toegang nog 400, ook via web; zie N1. | `herreview-http.py` (exit 0), `herreview-auth-matrix.log` (72 combinaties, exit 0), `herreview-network.log` (exit 0). Geldige/ongeldige Bearer, lock/PATCH, wel/geen cookie, eigen/vreemde/ontbrekende Origin en beide kapotte bodies afzonderlijk vastgelegd. |
| R3 | **PASS.** `frontend/tests/smoke.spec.ts:29`: de test leest de opgeslagen cookie, regel 30 eist alle drie attributen. In een verse wegwerpbrowser is telkens één attribuut veranderd: HttpOnly=false, SameSite=Lax of Path=/. De bestaande smoketest faalt telkens precies op die assertie. De oude `document.cookie`-proef op `/` blijft zonder HttpOnly waar en is dus terecht vervangen. | `python3 artifacts/herreview-cookie-mutations.py`, exit 0; de drie interne Playwright-runs elk exit 1, met respectievelijk `httpOnly`, `sameSite` en `path` in de diff; `herreview-cookie-mutations.log`. Met de oude assertie teruggezet en HttpOnly=false slaagt de hele smoketest ten onrechte: `herreview-r3-old-assertion.log`, exit 0. |

Bij unmount/vergrendelen kan een reeds gecommitteerde PATCH niet door browserannulering
worden teruggedraaid; de proef controleert het uitblijven van verouderde UI-updates.
Dit past bij het contract dat de laatste commit wint.

### Nieuwe bevindingen

**N1 — Middel, blokkerend voor het expliciete 401-contract: ongeldige UTF-8 geeft
400 vóór authenticatie.** Locatie: `backend/src/aimm/application/http.py:265`
(handler alleen voor validatiefouten; de routes registreren toegang als dependency
op regels 315 en 328). Reproductie: PATCH `/api/v1/securities/not-a-uuid`, geen
cookie/Bearer, `Content-Type: application/json`, body `b'\xff'`. Zowel rechtstreeks
naar `api:8000` als via `web:3000`: HTTP 400 met
`{"detail":"There was an error parsing the body"}`, in plaats van 401. Ook unlock
met vreemde/ontbrekende Origin krijgt voor deze body 400 vóór de Origin-controle.
De geïnstalleerde FastAPI-parser zet deze decodeerfout om in een HTTPException;
de nieuwe handler wordt niet aangeroepen. `herreview-http.log`,
`herreview-auth-matrix.log` en `herreview-network.log`, alle exit 0, tonen dit.
**Voorstel:** voer de bestaande toegang voor beschermde API-operaties vóór
bodyparsing uit, met expliciete behandeling van unlock en health; breid de
bestaande toegangsproef uit met deze bytes. Alleen nog een validatiefoutvariant
toevoegen dekt deze uitzondering niet.

**N2 — Laag, niet blokkerend: routing geeft zonder toegang nog 404/405.** Locatie:
`backend/src/aimm/application/http.py:224` (routerregistratie), `:328`
(toegangsdependency binnen de Securities-router). GET `/api/v1/missing` geeft
404; DELETE `/api/v1/securities` geeft 405 met de standaard methodeninformatie.
De letterlijke claim dat geen enkel pad zonder toegang meer informatie dan 401
geeft, is dus niet waar. Geen persoonlijke data of validatiedetails onthuld.
Reproductie in `herreview-http.log`, exit 0. **Voorstel:** leg vast of de eis alleen
bestaande ondersteunde API-operaties betreft; als ook routediscovery afgeschermd
moet zijn, moet de toegang vóór routing liggen. Dit is geen nieuwe regressie.

**N3 — Laag, niet blokkerend: ongeldige Unicode-sleutel veroorzaakt 500.** Locatie:
`backend/src/aimm/application/auth.py:15` (`candidate.encode()`). POST unlock met
eigen Origin en JSON `{"key":"\ud800"}` geeft 500 met request-ID: een losse
surrogaatcode kan niet naar UTF-8 worden gecodeerd. Vreemde Origin geeft bij deze
wel parseerbare JSON terecht 403. `cd backend && uv run --locked python -`
(proef vastgelegd in `artifacts/herreview-unicode.log`), exit 0. Een beschermde
PATCH met geldige Bearer en dezelfde surrogaatstring als volledige body geeft
ook 500 bij serialisatie van de standaard validatiefout (`http.py:279`).
**Voorstel:** behandel ongeldige Unicode bij sleutelvergelijking als niet-match
(401), en zorg dat validatiefouten met surrogaten veilig serialiseren (422).
Geen toegang verkregen; geen sleutel in het antwoord waargenomen.

Deze drie bevindingen zijn ook zonder bronwijziging tegen de geladen HTTP-module
uit `82acc87` gereproduceerd: `cd backend && uv run --locked python
../artifacts/herreview-baseline.py`, exit 0, `herreview-baseline.log`. Het zijn
bestaande gaten, geen door deze vier commits geïntroduceerde regressies.

### Onderscheidende tests en uitvoering

Alle logs hieronder staan onder `artifacts/`. Exit 1 bij een foutinjectie is het
verwachte onderscheidende resultaat, geen geslaagde gewone testuitvoering.

| Commando / proef | Exit en resultaat | Log |
|---|---|---|
| `sh scripts/check.sh`, vóór de proeven | 0; 10 unit-tests, 6 importcontracten, typen/lint en OpenAPI-drift groen | `herreview-check-before.log` |
| `python3 artifacts/herreview-mutations.py` | 0; zonder R2-sanering faalt de nieuwe reflectietest (pytest exit 1); zonder de toegangscontrole in de validatiehandler faalt de nieuwe 401-test (pytest exit 1, 422 != 401). HTTP-bron bytegelijk hersteld; alle 7 HTTP-tests daarna groen (exit 0). | `herreview-mutations.log` |
| `sh scripts/verify-1b.sh` (zonder cache) | 1; Engine vol bij exporteren van images, stap 8. Geen geslaagde schone installatie geclaimd. | `verify-1b-20261031T195749Z.log`, `herreview-verify-console.log` |
| `sh scripts/verify-1b.sh --cached`, eerste poging | 1; dezelfde ruimtefout, stap 5. `docker builder prune --force` verwijderde daarna alleen ongebruikte buildcache, exit 0, 8.889 GB. | `verify-1b-20261031T195918Z.log`, `herreview-cache-cleanup.log` |
| `sh scripts/verify-1b.sh --cached`, na cache-opruiming | 0; `ALLE CONTROLES GESLAAGD`: migraties, rollen, integratietest, browserketen, rotatie, persistentie, herstel en log-/lockfilecontroles | `verify-1b-20261031T200001Z.log`, `herreview-verify-retry-console.log` |
| `python3 artifacts/herreview-r1-mutation.py` | 0; `readOnly` en submitguard tijdelijk verwijderd, web gebouwd; smoketest exit 1 op `not.toBeEditable`. Bron bytegelijk teruggezet, originele web-image herbouwd en gestart; dezelfde smoketest exit 0 (`1 passed`). | `herreview-r1-mutation.log` |
| `python3 artifacts/herreview-cookie-mutations.py` | 0; drie afzonderlijke attribuutmutaties elk exit 1 op de nieuwe cookieassertie. Alleen wegwerpcontainers/browsers aangepast; bestaande testbron ongewijzigd. | `herreview-cookie-mutations.log` |
| `sh scripts/check.sh`, na alle foutinjecties | 0; opnieuw alle laag-1-controles groen, inclusief OpenAPI-drift | `herreview-check-after.log` |
| `git diff --exit-code` en `git diff --cached --exit-code`, vóór de documentatie-update | beide 0; geen bron-, test-, lockfile- of gegenereerde wijzigingen over; alleen de vooraf aanwezige ongetrackte `.claude/` | `herreview-source-restored.log` |

De aanvullende browserproef had eerst twee fouten in het tijdelijke proefscript:
een te brede `alert`-locator vond ook de Next-route-announcer (exit 1,
`herreview-browser-first.log`); daarna moest het script het al afgehandelde,
geannuleerde request bij unmount accepteren (exit 1,
`herreview-browser-second.log`). Na correctie uitsluitend van het proefscript is
de hele browserproef groen (exit 0, `herreview-browser.log`). De demo-naam is na
alle proeven teruggezet naar de naam uit de geslaagde verificatiedoorloop en apart
opnieuw gelezen: `herreview-data-restore.log`, exit 0.

Geen regressie waargenomen in normale routes, foutmeldingen, no-store,
OpenAPI-typen of bestaande tests. Alle 47 HTTP-proeven en de 72 combinaties hadden
`Cache-Control: no-store`; ook de netwerkproeven via web behouden dit. De
containerlogs van api/web bevatten noch de synthetische sleutel noch de ingestelde
sleutel: `herreview-log-scan.log`, PASS. Geen nieuwe permanente tests toegevoegd;
de bestaande gerichte tests blijken onderscheidend voor hun herstelde fouten,
maar de 401-test mist ongeldige UTF-8. CI, hostuitvoering buiten PromptManager en
HTTPS zijn in deze herbeoordeling niet opnieuw uitgevoerd. Een schone build is
geprobeerd maar niet voltooid; de geslaagde run gebruikte buildcache.

### Weging van R2 en advies aan de documenteigenaar

R2 onthulde de door de afzender zelf aangeleverde synthetische invoer, geen onbekende
serversleutel en geen toegang. Het antwoord had no-store. Hoofdstuk 6 verbiedt
sleutels in logs/traces, maar noemt antwoorden niet. **Op uitsluitend de vastgelegde
projectacceptatie was R2 daarom niet zelfstandig als blokkerend te onderbouwen.**
Als de opdracht expliciet geen sleutel in antwoorden toestaat (zoals de roltekst
in deze opdracht), is afkeur tegen die opdrachtregel wel terecht. De oorspronkelijke
review had opdrachtregel en projectacceptatie duidelijker moeten onderscheiden.
Het herstel is zinvol en nu aantoonbaar volledig voor de onderzochte reflectiepaden.

Advies: voeg bij de eigenaar, hoofdstuk 6 van het implementatieplan, expliciet toe
dat sleutel, Authorization en cookie niet in foutantwoorden worden gereflecteerd,
inclusief bodywaarden, veldnamen en validatiecontext. Maak daarbij de functionele
uitzondering duidelijk: unlock moet de nieuw uitgegeven sessiecookie via Set-Cookie
kunnen zetten en lock moet die kunnen wissen. Dit is een advies; het plan is niet
gewijzigd. Het aan R2 toegeschreven beveiligingsrisico blijft invoerreflectie, geen
bewezen credentialdiefstal.

Documentcontrole: 58 lokale links/ankers gecontroleerd, PASS; `git diff --check`
exit 0; `git diff --exit-code -- . ':!project/aimm_implementation_report.md'
':!project/aimm_todo.md'` exit 0 (`artifacts/herreview-documentcheck.log`).

### Herstel N1, N2 en N3 (Claude, 31 oktober)

**Uitvoerder:** Claude (Opus 5.5), op `b716855` plus de werkkopie die als `74d7799` is
gecommit. Alle drie bevindingen eerst zelf gereproduceerd (400, 404/405, 500), plus een
variant die de herbeoordeling niet noemt: `{"name": "\ud800"}` met geldige Bearer gaf ook 500.

| Punt | Oorzaak | Herstel |
|---|---|---|
| N1, N2 | De toegang zat in route-dependencies; FastAPI parseert de body (400/422) en kiest de route (404/405) daarvoor | Middleware `_add_access_check` vóór routing en bodyparsing: alles onder `/api/v1` vereist toegang, unlock eerst Origin en mediatype. Zij ligt binnen de request-contextmiddleware, dus ook een weigering krijgt `no-store` en een request-ID. De dependencies blijven voor OpenAPI. De toegangscontrole in de validatiehandler (`7a76f62`) is daarmee overbodig en vervallen |
| N3 en variant | `str.encode()` faalt op een losse surrogaat, in `key_matches` en bij het UTF-8-serialiseren van de standaard-422 | `key_matches` codeert met `surrogatepass` (niet-match, 401); 422-antwoorden worden ASCII-JSON (surrogaat als escape). De vorm van de 422 blijft gelijk |

**Controles**

| Commando | Exit | Resultaat en log onder `artifacts/` |
|---|---|---|
| `uv run --locked pytest -q tests/test_http.py -k "precede or unicode"` op `http.py`/`auth.py` van `b716855` | 1 (verwacht) | `2 failed` (o.a. `assert 500 == 401`); daarna hersteld, `git diff --exit-code` 0, `8 passed`. `tegenproef-n1-n3-20261031T202002Z.log` |
| `sh scripts/check.sh` | 0 | 11 unit-tests, OpenAPI-typen ongewijzigd. `laag1-20261031T201516Z.log` |
| `cd backend && uv run --locked python -I ../artifacts/herreview-http.py` | 0 | 47 proeven: zonder toegang overal 401 (ook `\xff`, surrogaat, onbekend pad, DELETE); geen sleutelreflectie; overal `no-store` |
| `sh scripts/verify-1b.sh --cached` | 0 | `ALLE CONTROLES GESLAAGD`, smoketest `1 passed`. `verify-1b-20261031T201610Z.log` |
| `docker compose exec -T api python - < artifacts/herreview-network.py` | 0 | Via `api` en via `web`: `{` en `\xff` zonder toegang 401. `herstel-n1-network-20261031T201940Z.log` |

**Beperkingen:** met geldige toegang geeft ongeldige UTF-8 nog 400 (FastAPI), wat binnen het
contract valt. Een unlock met een andere methode dan POST geeft zonder juiste Origin 403 in
plaats van 405. Geen schone installatie herhaald (eerder liep de Engine vol; deze wijziging
raakt geen build of dependencies). Herbeoordeling staat open.

## Herbeoordeling 74d7799

**Uitvoerder:** Codex, onafhankelijke reviewer, 31 oktober 2026. Alleen fix
`74d77991449db52fc87dc7823f3f95bf8e12eb4f` beoordeeld; niet in deze run geschreven.
Uitgevoerd op `5ec2739058a359995be51ed310793e77d1f42171` (`main`): uitsluitend
verslag en todo verschillen van de fixcommit. `git diff --exit-code 74d7799 HEAD
-- backend frontend scripts docker compose.yaml` gaf exit 0. Gevolgde werkboom en
index waren schoon; de bestaande ongetrackte `.claude/` is ongemoeid gelaten.

Gelezen: [Herbeoordeling review 1b](#herbeoordeling-review-1b), inclusief N1–N3,
en [Herstel N1, N2 en N3](#herstel-n1-n2-en-n3-claude-31-oktober). De hersteltekst
is als claim behandeld. Daarnaast de commitdiff, actuele HTTP-/authcode en tests,
AGENTS, README, architectuur, ontwikkelstandaard en relevante acceptatie uit het
implementatieplan en plan van aanpak gecontroleerd. Geen productcode, bestaande
tests, dependencies of gegenereerde bestanden gewijzigd; aanvullende proeven staan
alleen onder het genegeerde `artifacts/`.

**Eindoordeel stap 1b: PASS binnen deze herbeoordelingsscope. N1 PASS, N2 PASS,
N3 PASS; geen regressie in de gevraagde gebruiksketen.** Het blokkerende N1 is
opgelost. De eerdere PASS-oordelen over R1/R2/R3 blijven het afzonderlijke bewijs
voor die fixes; deze review beoordeelt die commits niet opnieuw.

| Punt | Oordeel en waarneming | Code en bewijs |
|---|---|---|
| N1 | **PASS.** PATCH `/api/v1/securities/not-a-uuid` met JSON-byte `ff`, zonder toegang of met foute Bearer, geeft 401. Unlock met vreemde of ontbrekende Origin geeft voor zowel `{` als `ff` 403 vóór bodyparsing. Rechtstreeks naar `api:8000` én via `web:3000` herhaald. | `http.py:224–225,266–289`: de toegangsmiddleware ligt vóór routing/bodyparsing en binnen de request-contextmiddleware. `review-74d7799-http.log`, `review-74d7799-network-replay.log`, `review-74d7799-probes-local.log`, `review-74d7799-probes-network.log`. |
| N2 | **PASS voor de gemelde routinggevallen.** Zonder toegang geven GET `/api/v1/missing`, DELETE `/api/v1/securities` en GET `/api/v1` 401, rechtstreeks en via web. Met geldige Bearer of cookie blijven onbekende route en methode respectievelijk 404 en 405. De unlock-uitzondering en webnormalisatie hieronder begrenzen dit oordeel. | `http.py:279–284` controleert de API-prefix vóór de router. Beide `review-74d7799-probes-*.log`; de oorspronkelijke GET-/DELETE-reproducties ook in `review-74d7799-http.log`. |
| N3 | **PASS.** Unlock met `{"key":"\ud800"}` of `\udfff` geeft 401. Een beschermde PATCH met geldige Bearer geeft 422 voor beide surrogaten als volledige stringbody én als `name`, ook met een geldige UUID. Geen 500. Ook een cookie-PATCH met surrogaatnaam geeft 422. | `auth.py:14–16` vergelijkt surrogaatveilig; `http.py:292–305` serialiseert validatiefouten als ASCII-JSON. Beide `review-74d7799-probes-*.log`. |
| Geen regressie | **PASS.** Interne health/live en health/ready zonder toegang 200; health via web blijft 404. Unlock geeft 204 en een bruikbare cookie; geldige toegang behoudt 404/405/422. Laag 2 bevestigt lezen/opslaan, integratietest, browserketen, rotatie, persistentie, readiness 503 bij database-uitval en herstel. API-antwoorden in de gerichte proeven hebben `no-store` en request-ID. | Beide `review-74d7799-probes-*.log` en `verify-1b-20261031T211657Z.log`. De lokale proef gebruikt bewust een onbereikbare database: readiness daar 503, liveness 200. |

### Uitvoering en grenzen

Alle onderstaande logs staan onder `artifacts/`; alle genoemde eindruns hadden
exit 0. Python 3.15.2/uv 0.13.6 en Node 26.13.0/pnpm 12.16.1 zijn in de schone
verificatierun gecontroleerd.

| Commando vanuit de worktree-root | Resultaat | Log |
|---|---|---|
| `sh scripts/check.sh` | `LAAG 1 GESLAAGD`; 11 unit-tests, 6 importcontracten, formatting/lint/typen en OpenAPI-drift groen | `review-74d7799-check.log` |
| `cd backend && uv run --locked python -I ../artifacts/herreview-http.py` | Alle 47 oorspronkelijke HTTP-proeven herhaald; geen synthetische sleutelreflectie | `review-74d7799-http.log` |
| `cd backend && uv run --locked python -I ../artifacts/review-74d7799-probes.py` | 30 aanvullende proeven met expliciete verwachte statuscodes | `review-74d7799-probes-local.log` |
| `sh scripts/verify-1b.sh` | Zonder `--cached`, bouwmodus `clean`, 21:16:57–21:22:11 UTC: `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed`; nieuwe volumes, alle images zonder buildcache | `verify-1b-20261031T211657Z.log`, `review-74d7799-verify-console.log` |
| `docker compose exec -T api python - < artifacts/herreview-network.py` | Oorspronkelijke netwerkproeven herhaald: `{` en `ff` zonder toegang 401, rechtstreeks en via rewrite; geen reflectie | `review-74d7799-network-replay.log` |
| `docker compose exec -T api python - --network < artifacts/review-74d7799-probes.py` | 59 controles op de gebouwde stack: N1/N2/N3, Bearer/cookie, health en afzonderlijk de webredirect hieronder | `review-74d7799-probes-network.log` |

**Begrenzing van N2:** Next.js normaliseert een afsluitende slash vóór de rewrite.
Zonder automatisch volgen geeft web voor `/api/v1/missing/` en
`/api/v1/auth/unlock/` eerst 308 naar hetzelfde pad zonder slash; rechtstreeks geeft
de API voor beide 401. De eerste aanvullende netwerkrun volgde redirects en faalde
met exit 1 op de te brede verwachting dat `/auth/unlock/` via web 401 zou geven:
na de redirect naar unlock zonder Origin werd het 403
(`review-74d7799-probes-network-first.log`). Apart zonder redirectvolgen vastgesteld
in `review-74d7799-redirect.log` (exit 0), daarna als afzonderlijke grenscontrole in
de proef opgenomen. Dit is geen bewijs dat letterlijk iedere web-URL vóór
normalisatie 401 geeft. De frontend/configuratie is ongewijzigd in `74d7799`; dit
valt buiten de gemelde N2-reproducties. Ook het exacte unlock-pad is bewust een
uitzondering: de Origin-/mediatypecontrole gaat daar vóór routing, ook voor een
andere methode dan POST. Geldige toegang tot beschermde routes behoudt 404/405.

Met geldige toegang geeft ongeldige UTF-8 nog 400 van FastAPI; de gevraagde 401
betreft requests zonder toegang. Dit is afzonderlijk bevestigd en geen regressie.
Geen codefoutinjecties gedaan. CI op de fixcommit, hostuitvoering buiten de runner
en HTTPS zijn in deze run niet opnieuw geverifieerd; daarvoor wordt geen nieuw
bewijs geclaimd. De eerdere ruimtebeperking verhinderde deze schone run niet.

Documentcontrole: 61 lokale links/ankers PASS; `git diff --check` exit 0 en
`git diff --exit-code -- . ':!project/aimm_implementation_report.md'
':!project/aimm_todo.md'` exit 0. Bewijs: `review-74d7799-documentcheck.log`.
Alleen verslag en todo worden gestaged, gecommit en naar `main` gepusht.

## Auditherstel M2, M3, M5 en L6 (Claude, 31 oktober)

Branch `fix/audit-1`. Uitvoerder: Claude (Opus 5.5) in de PromptManager-runner, laag 2
via de agent-Engine. Alle logs staan onder `artifacts/`.

### M2: pre-commit-hook

`.githooks/pre-commit` weigert een commit op `main` zodra de index iets buiten `*.md`
bevat (ook verwijderingen en beide kanten van een hernoeming); het afronden van een
merge (`MERGE_HEAD`) en commits op andere branches of een losse HEAD blijven
toegestaan. Activering en regel staan in [AGENTS.md](../.claude/rules/workflow.md);
`git config core.hooksPath .githooks` is in deze clone gezet.

Proef in een wegwerprepository (`sh $HOME/hooktest/run.sh`, Git 2.50.1): tien gevallen,
alle tien zoals verwacht. Toegestaan: alleen `.md` op main (top en submap), `.py` op
een branch, een conflicterende merge afronden, losse HEAD. Geweigerd op main: `.py`,
`.md` met `.py`, verwijderde niet-`.md`, `notes.txt` → `notes.md`, nieuw bestand met
spatie, `.py` gestaged naast ongestagede `.md`. Log `hook-pre-commit-20261031T222835Z.log`.

Grenzen: de hook is lokaal. Een clone zonder `core.hooksPath`, `--no-verify` of een push
vanaf een andere machine omzeilt hem; een fast-forward-merge draait geen hook (dat is
de bedoelde merge na review). Een serverzijdige branchbeveiliging is niet ingericht.

### M3: zelfstandigheid (F1.1)

| Stap | Resultaat | Log |
|---|---|---|
| `git clone --branch main git@github.com:efhsg/aimm.git /projects/aim/aimm-f11` | exit 0; `a093993` = `origin/main`; geen `core.hooksPath`, geen `.env` | `f11-setup-20261031T223045Z.log` |
| `sh docker/setup-env.sh` in de clone | exit 1, geen `.env`: een losse clone telt als main (`aimm-dev`, 8504) en 8504 was bezet door de main-stack | idem |
| Eigen `.env` (`COMPOSE_PROJECT_NAME=aimm-f11`, poort 8505 via probecontainer), daarna `sh docker/setup-env.sh` | exit 0; alleen de drie geheimen toegevoegd; `.env` 600 | idem |
| `sh scripts/verify-1b.sh`, eerste poging | exit 1 in stap 8: `no space left on device` op de Engine (20 GB, 693 MB vrij) | `f11-verify-1b-20261031T223102Z-ruimte.log` |
| `docker builder prune --force` | exit 0; 5,953 GB ongebruikte buildcache weg; 6,0 GB vrij; main-stack bleef healthy | `f11-cache-cleanup-20261031T223045Z.log` |
| `sh scripts/verify-1b.sh` (bouwmodus clean, zonder buildcache), 22:32:42–22:38:50 UTC | exit 0, `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed` | `f11-verify-1b-20261031T223242Z.log` (+ screenshots), `f11-verify-console-20261031T223045Z.log` |
| `docker inspect` van `api`, `db`, `web`; `docker compose --profile tools config` | Zie hieronder | `f11-inspect-20261031T223045Z.log` |
| Opruimen: `docker compose --profile tools down --volumes --remove-orphans`, `docker rmi` van de vier `aimm-f11-*`-images, `rm -rf /projects/aim/aimm-f11` | Alle exit 0; geen containers, volumes, netwerken of images met project `aimm-f11` meer; main-stack healthy | `f11-cleanup-20261031T223045Z.log` |

`docker inspect` van de draaiende stack: elke container zit alleen op `aimm-f11_default`
(bridge, niet extern); `api` en `web` hebben geen mounts; `db` alleen het eigen volume
`aimm-f11_db-data` en `docker/db-init.sh` van de clone, alleen-lezen. Omgevingsvariabelen
(alleen namen gelogd) zijn de AIMM-variabelen plus image-standaarden; geen
PromptManager-credential. Alle containers `cap_drop: ALL`, niet privileged, alleen `web`
op `127.0.0.1:8505`. De Compose-configuratie met profiel `tools` toont hetzelfde voor
`migrate`, `test` en `e2e`: geen volumes, alleen het eigen netwerk, geen externe netwerken,
volumes, secrets of configs.

Een patroonzoektocht (`promptmanager`, `pma`, `/var/www`, `docker.sock`, `.ssh`, `.claude`,
`.codex`, …) over de volledige inspect-JSON gaf tien treffers. Dat zijn allemaal paden onder
de `DockerRootDir` van de rootless Engine (`/home/pma-docker/.local/share/docker`):
`resolv.conf`, `hostname` en `hosts` per container en de data van het benoemde volume.
Die beheert de Engine zelf; het is geen mount uit PromptManager. De waarden staan in het log.

Grenzen: build en start liepen op de agent-Engine van PromptManager, niet op een host
zonder PromptManager. Bewezen is dat de AIMM-containers geen PromptManager-mount,
-netwerk of -credential hebben; uitvoering op een andere Docker-host is niet getoetst.

**Bevinding (deels opgelost in `8bc3f15`; projectnaam nog FAIL bij de review hieronder):** `setup-env.sh` koos in elke losse clone `aimm-dev` en poort 8504.
Op dezelfde Engine faalt dat veilig zolang de main-stack draait (poort bezet). Staat
die stack stil, dan krijgt de clone dezelfde projectnaam en begint `verify-1b.sh` met
`docker compose down --volumes` op het volume van main. In fase 1 is dat fictieve data.
Het wegwerpproject uit `8bc3f15` verhelpt het wissen door verificatie, maar niet
de gedeelde projectnaam bij een nieuwe clone in een map `aimm`. Zie het
[aanvullende herstel](#herstel-projectnaam-codex-1-november) voor de huidige status.

### M5: dependencywijzigingen via de runner

Schrijfproef: beide tooling-images (`id`: UID 1000) zien een gemounte worktree-map als
UID 65534; `touch` geeft `Permission denied`, exit 1 (`m5-schrijfproef-20261031T222852Z.log`).
De README zet `uv add` en `pnpm add` daarom in de runner en houdt de tooling-images
alleen voor de alleen-lezende lockfilecontrole. Die commando's, letterlijk uit de README:
`uv lock --check` exit 0 (`Resolved 43 packages`) en
`pnpm install --lockfile-only --frozen-lockfile` exit 0 (`m5-lockcheck-20261031T222912Z.log`).
Implementatieplan hoofdstuk 5 en de techstack zeggen nu hetzelfde.
`uv add`/`pnpm add` zelf zijn niet uitgevoerd: er was geen dependencywijziging nodig.

### L6: documenten

- Techstack regel 109 en implementatieplan hoofdstuk 2: CI draait `sh scripts/check.sh`.
  Ook hoofdstuk 3 en het kopje in hoofdstuk 8 noemden CI nog bij laag 2; dat is geschrapt.
- Implementatieplan hoofdstuk 7: de veld- en routetabellen vervangen door een verwijzing
  naar OpenAPI (`frontend/src/generated/openapi.json`, driftcontrole). Alleen gedrag dat
  OpenAPI niet vastlegt staat er nog (seedwaarden, trimmen, sortering, last-commit-wins).
  De ontwikkelstandaard verwijst daarnaar.
- Herhaalde modulegrenzen geschrapt in `ARCHITECTURE.md` (Application en Securities) en
  in techstack hoofdstuk 5; die verwijzen nu naar de ontwikkelstandaard.

Documentcontrole: lokale links en ankers in de 15 Markdown-bestanden van root en
`project/`: 0 gebroken (`python3 -I $HOME/linkcheck/check.py …`).

### Controles op de branch

| Commando | Resultaat | Log |
|---|---|---|
| `sh scripts/check.sh` op `098e575` | exit 0, `LAAG 1 GESLAAGD`; 11 unit-tests, 6 importcontracten KEPT, API-typen actueel | `laag1-audit1-20261031T223106Z.log` |
| `docker builder prune --force` vóór de branchrun | exit 0; 2,78 GB; 6,1 GB vrij | `audit1-cache-cleanup-20261031T223950Z.log` |
| `sh scripts/verify-1b.sh` op `098e575` | Bouwmodus clean (zonder buildcache), 22:39:56–22:45:23 UTC: exit 0, `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed` | `verify-1b-20261031T223956Z.log` (+ screenshots), `audit1-verify-console-20261031T223956Z.log` |

CI op de branch wordt na de push gecontroleerd.

### Herstel: verify-1b in een wegwerpproject (Claude, 1 november)

Commit `8bc3f15` op `fix/audit-1`, vóór de review.

- `scripts/verify-1b.sh` leest en raakt de werkinstantie niet meer. Het maakt een eigen
  project `aimm-verify-<utc>-<hex>` met eigen env-bestand (`artifacts/.verify-1b-<UTC>.env`,
  600, nieuwe geheimen). Elke Compose-aanroep krijgt `-p` en `--env-file`, en geëxporteerde
  Compose-variabelen worden eerst gewist. Projectnaam en webpoort (vanaf 8600) worden
  atomair geclaimd met een containernaam (`<project>-claim`, `aimm-verify-poort-<poort>`).
  Bij elke afloop, ook na een afwijking of SIGTERM, verwijdert een `EXIT`-trap containers,
  netwerk, volume, de vier images, de claims en het env-bestand. Daarna controleert het
  script dat er niets over is; zo niet, dan exit 1. Het log wordt atomair aangemaakt; een
  tweede run in dezelfde seconde en map stopt meteen.
- `docker/setup-env.sh` leidt de projectnaam af van de mapnaam: alleen de map `aimm` wordt
  `aimm-dev` (poort 8504), elke andere map `aimm-<map>` (vanaf 8505). `aimm-dev` buiten de
  map `aimm` en `aimm-verify-*` zijn gereserveerd.
- README, `.env.example` en implementatieplan (hoofdstukken 2 en 3) beschrijven dit.

| Proef | Resultaat | Log |
|---|---|---|
| `docker compose -p … --env-file <bestand zonder AIMM_API_KEY> config` terwijl `.env` hem wel heeft | exit 1, `required variable AIMM_API_KEY is missing`: de `.env` van de werkinstantie wordt niet geladen | `envfile-proef-20261101T000736Z.log` |
| `setup-env.sh` in wegwerprepositories | Map `aimm` kiest `aimm-dev` (stopt op bezette 8504); losse clone `aimm-f11` → `aimm-f11`:8505; worktree `aimm-wt1` → `aimm-wt1`:8506 (8505 in de `.env` van de clone); `Feature_X` → `aimm-feature-x`; `aimm-dev` en `verify-1` geweigerd, exit 1 | `setup-env-naam-20261031T233212Z.log` |
| SIGTERM tijdens stap 10 (`--cached`) | exit 130; migratiecontainer, `db`, volume, netwerk, images, poortreservering en env-bestand weg | `verify-afbreken-20261031T235329Z.log`, `verify-1b-20261031T235329Z.log` |
| Twee runs tegelijk (`--cached`, 1 s na elkaar) | Poorten 8600 en 8601 (tweede: "gereserveerd door een andere verify-run"); beide `ALLE CONTROLES GESLAAGD`, exit 0, niets over | `verify-gelijktijdig-20261031T235941Z.log` |
| Twee runs in dezelfde seconde en map | Eén stopt meteen (log bestaat al, exit 1, geen Docker-acties); de ander na SIGTERM exit 130, claim en reservering weg | `verify-zelfde-seconde-20261101T000008Z.log` |
| Overlevingsproef: `sh scripts/verify-1b.sh` (clean) op `8bc3f15`, schone werkboom, terwijl `aimm-dev` draait met naam `Overlevingsproef 20261101T000133Z` | verify exit 0, `ALLE CONTROLES GESLAAGD`, project `aimm-verify-20261101t000139z-f5911a` op 8600 en daarna weg. `aimm-dev` in alle 23 samples (15 s) healthy. Snapshot vóór (twee keer, identiek) en na: container-ID's, `StartedAt`, restarts, images, volume, netwerk, `.env`-hash, rij `id|name` en de hash van `pg_dump --data-only --schema=securities` gelijk; `diff` exit 0 | `overleving-20261101T000133Z.log`, `verify-1b-20261101T000139Z.log` (+ screenshots) |
| `sh scripts/check.sh` vóór de commit | exit 0, `LAAG 1 GESLAAGD` | `laag1-audit1b-20261101T000104Z.log` |

Shellcheck (`koalaman/shellcheck:stable -S warning`) op `verify-1b.sh`: exit 0.
Links en ankers in de 15 Markdown-bestanden: 0 gebroken.

**Eerdere pogingen van de overlevingsproef, niet als bewijs gebruikt:**

1. `overleving-20261031T233355Z.log`: verify geslaagd, maar de dumphash verschilde al
   tussen twee snapshots vóór de run. PostgreSQL 18 zet in elke `pg_dump` een
   `\restrict`-regel met een willekeurige sleutel; twee dumps direct na elkaar
   verschilden alleen daarin. Daarna filtert de snapshot die regels.
2. `overleving-20261031T234122Z.log`: de agent-Engine viel weg tijdens stap 8 (23:43:38,
   socket ontbrak) en was om 23:44:02 terug. `verify-1b.sh` meldde fail-closed
   `OPRUIMEN ONVOLLEDIG`, exit 1. Twee images van dat project bleven staan en zijn
   handmatig verwijderd. Door de herstart van de Engine startten de `aimm-dev`-containers
   opnieuw (restart-policy); daarom zegt deze poging niets over het script.
3. `overleving-20261031T234433Z.log`: geslaagd (`diff` exit 0), maar op het script vóór
   de claims. Tijdens die run startte een ander proces in deze map ook `verify-1b.sh`
   (23:44:34, gebruiker `appuser`, andere umask). Dat koos dezelfde poort 8600 en faalde
   in stap 14 op de poortbinding, maar ruimde zijn eigen project op. Die race leidde tot
   de poort- en projectclaims.

**Waarnemingen en grenzen:**

- Om 23:22–23:27 UTC draaide `root` in deze map `verify-1b.sh` (oude versie) op `1fa3dc3`;
  dat herbouwde de `aimm-dev`-stack. Met het oude script was elke run een `down --volumes`
  op `aimm-dev`; dat kan nu niet meer.
- Schijfruimte op de Engine (20 GB): vóór de runs drie keer `docker builder prune`
  (`audit1b-cache-cleanup-*.log`), de laatste keer `--all` (10,88 GB, alle buildcache was
  niet-actief). Daarna moest de volgende build zonder cache beginnen. Images, containers
  en volumes bleven staan. Een schone run laat buildcache achter; het script ruimt die
  bewust niet op, omdat die met andere projecten wordt gedeeld.
- Een run die halverwege de Engine kwijtraakt, kan resten achterlaten. Het script meldt
  dat; opruimen staat in de probleemdiagnose van de README.
- CI op de branch is in de runner niet te controleren: `gh` is niet ingelogd.

## Review fix/audit-1

Review van `main..fix/audit-1` (`a093993..243cded`) op 1 november, 00:13–00:30 UTC, in
de PromptManager-runner; laag 2 via de agent-Engine. De claims in de secties hierboven
zijn als claims behandeld en zelf nagelopen. Code is niet gewijzigd. Alle logs staan
onder `artifacts/review-audit1-*`, met daarbij `verify-1b-20261101T002024Z.log`.

**Reviewer:** Claude (Opus 5.5). De opdracht vroeg om een Codex-review, maar is door
Claude uitgevoerd. Dat is dezelfde agent als de auteur, dus deze review telt niet als
"review door de andere agent" uit [AGENTS.md](../.claude/rules/workflow.md). Een Codex-review
blijft nodig vóór de merge.

| Punt | Oordeel | Bewijs |
|---|---|---|
| M2: hook weigert code op `main`, laat documentatie toe | PASS | Hook letterlijk uit de branch in een wegwerprepository (Git 2.50.1): 16/16 zoals verwacht. Toegestaan: `.md` op main (top en submap), een branch, een losse HEAD, een merge afronden. Geweigerd op main: `.py`, `.md` met `.py`, een verwijdering, `notes.txt` → `notes.md`, een bestandsnaam met spatie, `.py` gestaged naast ongestagede `.md`, een bestand onder `.githooks/`, `X.MD`, `commit -a` en `commit <pad>`. `core.hooksPath` = `.githooks` in deze clone. Log `review-audit1-hook-20261101T002858Z.log`. |
| M3: zelfstandigheid (F1.1) | PASS, op logs | Niet opnieuw in een verse clone gedraaid. Gecontroleerd: alle genoemde `f11-*`-logs bestaan. `f11-verify-1b-20261031T223242Z.log` draait op `a093993` met project `aimm-f11` en eindigt met `ALLE CONTROLES GESLAAGD`. De treffers voor `PromptManager` in `f11-inspect-*` zijn de paden `ResolvConfPath`, `HostnamePath` en `HostsPath`, plus één volumebron, zoals het verslag zegt. Grens zoals vastgelegd: alleen de agent-Engine. |
| M5: dependencies via de runner | PASS | Schrijfproef: beide tooling-images draaien als UID 1000, zien de gemounte map als 65534, `touch` geeft `Permission denied`, exit 1 (`review-audit1-m5-20261101T002820Z.log`). De lockfilecontroles letterlijk uit de README: `uv lock --check` exit 0 (`Resolved 43 packages`) en `pnpm install --lockfile-only --frozen-lockfile` exit 0 (`review-audit1-readme-20261101T002216Z.log`). `(cd backend && uv add six)` en `(cd frontend && pnpm add is-number)` in een wegwerpclone: de lockfilediff toont beide toevoegingen (`review-audit1-deps-20261101T002233Z.log`; de exitstatus daar is die van `tail`, de diff is het bewijs). |
| L6: documenten | PASS | `.github/workflows/check.yml` draait `sh scripts/check.sh`. `openapi.json` bevat de routes, `404`/`422`, `additionalProperties: false` op `RenameSecurityRequest` en `name` 1–200, dus de geschrapte tabellen verliezen niets. De geschrapte modulegrenzen in `ARCHITECTURE.md` en de techstack staan in de ontwikkelstandaard, hoofdstuk 3 (Exacte importgrenzen). |
| Wegwerpproject: een draaiende `aimm-dev` overleeft `verify-1b.sh` | PASS | `sh scripts/verify-1b.sh` (clean) op `243cded`, schone werkboom, met `aimm-dev` actief en de rij `Overlevingsproef 20261101T000133Z` in de database: exit 0, `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed`. Project `aimm-verify-20261101t002024z-85f099` op 8600. `aimm-dev` was in alle 42 samples (elke ±10 s, 00:20:24–00:27:42) healthy, met 0 restarts en readiness 200. Momentopnamen vóór (twee keer, identiek) en na: container-ID's, `StartedAt`, restarts, image-ID's, volume, netwerk, `.env`-hash, rij en de dumphash van `securities` gelijk; `diff` exit 0. Daarna 0 containers, volumes, netwerken en images `aimm-verify-*` en geen `artifacts/.verify-1b-*`. Alle Compose-variabelen uit `compose.yaml` staan in de `unset`-lijst. Logs `verify-1b-20261101T002024Z.log`, `review-audit1-{snap-*,samples,verify-console}-20261101T002013Z.*`. |
| Projectnaam uit de mapnaam | FAIL | Het gedrag klopt met de README: `aimm-r1` → `aimm-r1`:8505, `Feature_X` → `aimm-feature-x`, `aimm-dev` en `aimm-verify-x` geweigerd. Maar een clone in een andere map met de naam `aimm` (de standaardnaam van `git clone …/aimm.git`) leidt ook `aimm-dev` af. Dat stopt nu alleen omdat 8504 bezet is (`review-audit1-setupenv-20261101T002908Z.log`). Staat de main-stack stil, dan delen die clone en main project, containers en volume. Dan kloppen het commentaar in `docker/setup-env.sh` ("raakt die nooit het volume van main") en "opgelost" bij de bevinding in M3 niet. De nieuwe `.env` heeft andere wachtwoorden dan het bestaande volume, en de probleemdiagnose van de README wijst bij `password authentication failed` naar `docker compose down --volumes`. |
| README-commando's | PASS | De lockfilecontroles, `uv add`/`pnpm add`, `setup-env.sh` en de nieuwe diagnoseregel (`docker compose ls -a`, `docker ps -a --filter name=aimm-verify-`, beide exit 0) zijn uitgevoerd, zie hierboven. `verify-1b.sh` werkt zoals beschreven. Niet uitgevoerd: de ongewijzigde startcommando's (die zouden `aimm-dev` herbouwen) en `--cached`. |
| Links en ankers | PASS | 166 lokale links en ankers in de 15 getrackte Markdown-bestanden: 0 gebroken. Tegenproef: een ontbrekend anker en bestand worden gemeld. Alle vijf de nieuwe ankers in de diff bestaan. `git diff --check main..fix/audit-1` exit 0. |
| `sh scripts/check.sh` | PASS | Exit 0, `LAAG 1 GESLAAGD`; 11 unit-tests, 6 importcontracten KEPT, API-typen actueel (`review-audit1-laag1-20261101T002034Z.log`). Shellcheck `-S warning` op `verify-1b.sh`, `setup-env.sh` en de hook: exit 0 (`review-audit1-shellcheck-20261101T002305Z.log`). |

**Eindoordeel: FAIL.** Alleen het punt over de projectnaam faalt. Het destructieve
pad uit de bevinding (`down --volumes` door `verify-1b.sh`) is wel weg: het
wegwerpproject raakt de werkinstantie aantoonbaar niet. Herstel vóór de merge, naar
keuze van de auteur:

- maak de keuze voor `aimm-dev` strenger, zodat alleen de hoofdcheckout die naam
  krijgt, niet elke map met de naam `aimm`;
- of beschrijf de grens eerlijk in `setup-env.sh`, de README en het verslag, en zet de
  bevinding uit M3 op "deels opgelost".

**Grenzen en waarnemingen:**

- CI op de branch is niet gecontroleerd: `gh run list --branch fix/audit-1` geeft
  HTTP 404 vanuit de runner.
- De hook laat bij een merge met `MERGE_HEAD` ook extra code toe die vóór het afronden
  is gestaged (`merge --no-commit` plus `a.py`: toegestaan). Dat volgt uit de regel; de
  hook blijft daarnaast lokaal, zoals de auteur vastlegt.
- Om 00:12–00:18 UTC liep een niet in het verslag genoemde `verify-1b.sh` op `243cded`
  (`verify-1b-20261101T001224Z.log`, geslaagd, opgeruimd).

## Herstel projectnaam (Codex, 1 november)

Herstel van het FAIL-punt uit de review van `fix/audit-1`, codecommit `cb95465`.
De eerste controles startten op `c3d4e3d` plus de werkboomwijziging die daarna
ongewijzigd is gecommit; de cloneproef is herhaald op `cb95465` zonder lokale
aanpassingen. SHA-256 van de getoetste `docker/setup-env.sh`:
`447fc79280812e9362b38904f9329024c44f02818619b4cdbc13fde480ec5052`.

Elke nieuwe `.env` krijgt nu `aimm-<genormaliseerde mapnaam>-<4 hex van SHA-256 van
het absolute pad>` en een vrije poort vanaf 8505. De uitzondering voor een map
`aimm` is verwijderd: setup genereert nooit `aimm-dev`. Bestaande `.env`-waarden
blijven behouden, inclusief de bestaande main-instantie. Vier hextekens sluiten
botsingen tussen andere nieuwe projecten niet volledig uit.
README, `.env.example` en de naamafspraak in het implementatieplan zijn aangepast.
Bij een wachtwoordfout verwijst de README naar de oorspronkelijke `.env`, of een
nieuwe projectnaam met bijpassende hostnaam; het bestaande volume blijft behouden.

**M3-status:** `8bc3f15` loste de bevinding deels op (verificatie in een
wegwerpproject); de projectnaam bleef FAIL in de daaropvolgende review. Dit herstel
neemt ook die resterende fout weg, zoals onderstaande cloneproef aantoont. Het
historische reviewoordeel hierboven blijft staan; een nieuwe onafhankelijke review
en geslaagde branch-CI blijven open vóór een merge. De eerdere beperking van F1.1
blijft gelden: uitgevoerd via de agent-Engine, niet op een andere Docker-host.

| Commando / proef | Exit | Waarneming en log onder `artifacts/` |
|---|---|---|
| `git clone --no-local --branch fix/audit-1 /projects/aim/aimm <elders>/aimm`, daarna `sh docker/setup-env.sh` | 0 | Twee verse clones op `cb95465`, schone werkboom zonder `.env` of lokale aanpassingen: `/home/appuser/aimm-commitbewijs-m0umv2if/eerste/aimm` → `aimm-aimm-15aa`; `/home/appuser/aimm-commitbewijs-m0umv2if/tweede/aimm` → `aimm-aimm-119e`. Verwachte SHA-256-prefixen apart berekend; beide namen verschillen van `aimm-dev` en van elkaar. `.env`-modus 600; herhaalde setup bytegelijk. `setup-env-clone-commit-20261101.log` |
| `sh docker/setup-env.sh` opnieuw, met gegenereerde `.env`, met legacy `aimm-dev` in een clone en met de echte bestaande `.env` van main | 0 | Alle `.env`-bestanden vóór/na bytegelijk; bestaande projectnaam `aimm-dev` behouden. `setup-env-clone-projectnaam-20261101.log` (eerste proef op dezelfde setupcode vóór de commit); beide clones daarna verwijderd. |
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`; 11 unit-tests, zes importcontracten intact, ruff/mypy/TypeScript/ESLint en API-typedrift groen. `laag1-audit1-projectnaam-20261101.log` |
| `sh scripts/verify-1b.sh` (zonder buildcache) | 0 | `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed`, persistentie, sleutelrotatie, fout/herstel en readiness groen; lockfiles ongewijzigd. Project `aimm-verify-20261101t004353z-c4f369` volledig opgeruimd. `verify-1b-20261101T004353Z.log` en `verify-audit1-projectnaam-console-20261101.log` |
| Lokale Markdown-links en ankers; `git diff --check` | 0 | 168 links/ankers in 15 getrackte Markdown-bestanden, geen gebroken verwijzingen; `links-audit1-projectnaam-20261101.log`. |

## Review fix/audit-1 (Codex)

**Reviewer:** Codex, 1 november 2026, circa 01:01–01:14 UTC. Opdracht: review
van Claudes commits in `main..fix/audit-1`, zonder codewijzigingen en zonder merge.
Beoordeeld: `a093993..c3d4e3d`; eigen commits `cb95465` en `9457adf` zijn uitgesloten.
De eerdere review door Claude hierboven geldt niet als onafhankelijke goedkeuring.

De actuele branch stond op `9457adf`. `sh scripts/check.sh` en de schone
`sh scripts/verify-1b.sh` zijn daar zelf uitgevoerd. De scripts, hook, applicatiecode,
Compose en applicatie-Dockerfiles zijn bytegelijk aan `c3d4e3d`:
`git diff --exit-code c3d4e3d HEAD -- scripts .githooks backend frontend compose.yaml
docker/backend.Dockerfile docker/frontend.Dockerfile` gaf exit 0. De zelfstandige
README-doorloop is bovendien in een verse, onafhankelijke clone met detached HEAD
op `c3d4e3d` uitgevoerd. Het eigen projectnaamherstel is niet opnieuw beoordeeld;
het M3-oordeel hieronder betreft F1.1 (runtimezelfstandigheid). Claims uit eerdere
verslagen zijn niet als vervanging voor deze proeven gebruikt.

**Eindoordeel: FAIL.** M2, F1.1, M5, L6 en de overlevingsproef slagen. Eén nieuwe
bevinding blokkeert goedkeuring van de wegwerpverificatie: R1, anonieme volumes
blijven achter terwijl het script volledige opruiming meldt en exit 0 geeft.

Alle genoemde logs en momentopnamen staan onder `artifacts/` en zijn niet gecommit.

| Punt | Oordeel | Zelf waargenomen bewijs |
|---|---|---|
| M2: pre-commit-hook | **PASS** | Letterlijke hook in een wegwerprepository met `core.hooksPath=.githooks`: 14/14 commitproeven volgens verwachting. Toegestaan: `.md` op main (root en submap), code op een branch, afronden van een merge en detached HEAD. Geweigerd op main: bronbestand, hoofdletterextensie `X.MD`, spatie of newline in de naam, verborgen bestand, `Makefile`, code onder een map `a.md`, verwijdering en hernoemen van bronbestand naar `.md`. Geweigerde commits exit 1, toegestane exit 0. `codex-review-audit1-hook.log`. De hook is lokaal en heeft de afgesproken merge-uitzondering; hij bewijst geen serverzijdige branchbeveiliging. |
| M3 / F1.1: zelfstandigheid | **PASS** | Verse clone via `git clone --no-local`, daarna checkout van `c3d4e3d`, zonder bestaande `.env`. README-installatie, migratie, seed, integratietest, Playwright en herstart uitgevoerd. Alle drie diensten healthy; readiness 200. `api` en `web` hebben geen mounts; `db` alleen `aimm-standalone_db-data` en de alleen-lezen `docker/db-init.sh` uit de clone. Alle containers uitsluitend op `aimm-standalone_default`, niet privileged, capabilities ALL verwijderd; alleen AIMM- en imagevariabelen, geen PromptManager-credentials. `codex-review-audit1-readme-final.log` en `codex-review-audit1-standalone-inspect.json`. Grens: uitgevoerd via de agent-Engine, niet op een andere Docker-host. |
| M5: dependencies via de runner | **PASS** | Op `c3d4e3d` in een aparte wegwerpclone: `uv add six` en `pnpm add is-number`, beide exit 0; manifests en lockfilediff tonen de toevoegingen. Beide alleen-lezende lockfilecommando's uit de README exit 0 (`Resolved 43 packages`, frozen pnpm-lock geldig). Op het gedeelde projectpad draaien beide tooling-images als UID 1000, zien `/work` als `nobody:nogroup` en weigeren `touch`, exit 1. `codex-review-audit1-deps.log` en `codex-review-audit1-tooling-write.log`. Geen dependencies of lockfiles in de beoordeelde werkboom gewijzigd. |
| L6: documenten | **PASS** | Werkelijke workflow `.github/workflows/check.yml` draait `sh scripts/check.sh`, zonder Docker. OpenAPI bevat lijst/detail/PATCH, 404/422, een verplichte string `name` van 1–200 tekens en `additionalProperties: false`. Gedrag zoals trimmen, sortering en seedidentiteit blijft in het implementatieplan. De geschrapte importgrenzen staan bij hun eigenaar in ontwikkelstandaard hoofdstuk 3. `codex-review-audit1-documenten.log`; driftcontrole groen. |
| Overleven van draaiende `aimm-dev` | **PASS** | Schone verificatie terwijl de bestaande stack blijft draaien: alle 45 meetmomenten readiness 200 en drie healthy containers (135 containerwaarnemingen). Twee beginmomentopnamen waren identiek; vóór/na ook identiek: container-ID's, starttijden, restarts, image-ID's, mounts inclusief volume, netwerkidentiteit, `.env`-SHA-256 en hash van de data uit schema `securities`. De dumphash filtert alleen de willekeurige `pg_dump`-restrictregels. `diff -u …-before.json …-after.json` exit 0. Bewijs: `codex-review-audit1-20261101T010355Z-{before,after}.json`, `…-samples.log`, `…-result.log` en `…-verify-console.log`. |
| README-commando's: installatie en gebruik | **PASS** | Zelf uitgevoerd op `c3d4e3d`: setup, `docker compose build`, database starten, migreren, seeden, web/api starten, status/logs, readiness, tools-images bouwen, `run --rm test`, `run --rm e2e`, `down` en opnieuw `up`. Elk commando exit 0; integratietest en Playwright elk `1 passed`; readiness vóór en na herstart `200 {"status":"ready"}`. Voor de runtime-inspectie en readiness expliciet gewacht met `up --wait`. De clone was daarna Git-schoon. `codex-review-audit1-readme-final.log`. De README-claim over volledige opruiming door verify faalt afzonderlijk bij R1. |
| Verificatie in een volledig opgeruimd wegwerpproject | **FAIL — R1** | `sh scripts/verify-1b.sh` zonder buildcache gaf exit 0, `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed`, lockfiles ongewijzigd. Project `aimm-verify-20261101t010356z-eb2d5c`, poort 8600. Compose-resources, projectimages en tijdelijk env-bestand verwijderd, maar twee anonieme volumes van de claimcontainers bleven achter. Het script meldde toch dat geen volumes over waren. `verify-1b-20261101T010356Z.log`, `codex-review-audit1-claim-volumes-before.json` en `codex-review-audit1-orphan-proof.log`. |
| `sh scripts/check.sh` | **PASS** | Exit 0, `LAAG 1 GESLAAGD`: 11 unit-tests, zes importcontracten intact, formatting/lint/mypy/TypeScript/ESLint en API-typedrift groen. `codex-review-audit1-laag1.log`. |
| Links en verwijzingen | **PASS** | Alle 15 getrackte Markdown-bestanden gecontroleerd: 0 gebroken lokale links/ankers. `git diff --check main..fix/audit-1` exit 0. `codex-review-audit1-links.log`. |

### R1 — P2: claimcontainers laten anonieme volumes achter

Locatie: `scripts/verify-1b.sh:105`, ook het foutpad op regel 277;
aanmaak op regels 261–272 en onvolledige eindcontrole op regel 92.

De projectclaim en poortreservering gebruiken `postgres:18.6-trixie`. Die image
verklaart `VOLUME /var/lib/postgresql`; ook `docker create --entrypoint true`
maakt daarom een anoniem volume. De containerlabels worden niet op dat volume
overgenomen. `docker rm -f` verwijdert de claimcontainer maar behoudt het volume.
`leftovers()` zoekt uitsluitend volumes met `com.docker.compose.project=$project`
en ziet deze anonieme volumes niet. Hetzelfde lek bestaat bij een mislukte poortprobe.

Voor de volledige run zijn de mounts van beide claimcontainers vooraf vastgelegd:

| Claimcontainer | Achtergebleven volume |
|---|---|
| `aimm-verify-poort-8600` | `40d9aa152ae5ba53179bba9197c5ac9fa1ab5790727d22b373ddbfa0c879a2ee` |
| `aimm-verify-20261101t010356z-eb2d5c-claim` | `40624b93a0e127b08c24f4669e9ef90afdc834e697c76d5109e31a2bf621008f` |

Na script-exit 0 gaf `docker volume inspect <id>` voor beide exit 0, met alleen
het label `com.docker.volume.anonymous`; `docker ps -aq --filter volume=<id>` gaf
exit 0 zonder containers. Toch staat op 01:11:45 UTC in het verificatielog:
`Geen containers, volumes, netwerken of images van … meer`.
De README-belofte van volledige opruiming en de eerdere bewijsclaims daarover
zijn daarmee niet aangetoond en voor deze run weerlegd.

**Benodigd herstel:** verwijder ook de anonieme volumes van claimcontainers, zowel
in cleanup als bij een afgewezen poortprobe, en laat de eindcontrole deze resources
meenemen. Code is in deze review niet aangepast. Na vastleggen van het bewijs zijn
alleen de twee bovenstaande restvolumes handmatig verwijderd, elk exit 0.

### Uitvoeringsgrenzen en opruiming

- De eerste schone verify-poging (`verify-1b-20261101T010150Z.log`) en eerste
  README-build liepen vast op `no space left on device`. De gelijktijdige builds
  zijn daarna na elkaar uitgevoerd. `docker builder prune --all --force` verwijderde
  13,22 GB ongebruikte buildcache; geen containers of applicatievolumes verwijderd.
  De mislukte verify gaf exit 1 en liet `aimm-dev` eveneens ongewijzigd
  (`codex-review-audit1-20261101T010149Z-result.log`). Ook de twee anonieme volumes
  van die poging zijn op basis van hun aanmaaktijd geïdentificeerd en afzonderlijk
  verwijderd; bewijs in `codex-review-audit1-failed-run-volume-cleanup.log`.
  De schijfruimtefout betrof de buildcache, niet de lege claimvolumes.
- Een eerste tooling-bindmountproef onder `$HOME` gaf exit 126: de Engine kon dat
  runnerpad niet bereiken. De relevante proef is herhaald op het gedeelde
  `/projects`-pad; daar is de bedoelde schrijffout met exit 1 zelf vastgesteld.
  De runtimeclone stond daarom onder `artifacts/codex-review-disposable/standalone`.
- De runtimeclone is opgeruimd met `docker compose --profile tools down --volumes
  --rmi local`, exit 0. Eigen wegwerpclones en proefbestanden zijn daarna verwijderd;
  bewijslogs blijven bewaard. Bestaande oudere anonieme volumes zijn niet aangeraakt.
- Geen nieuwe gelijktijdigheids- of signaalproef uitgevoerd; een geslaagde normale
  afloop weerlegt de algemene opruimclaim al. De schone verificatie is zelf herhaald;
  `--cached` is in deze review niet afzonderlijk uitgevoerd.
- Branch-CI is niet opnieuw gecontroleerd. Alleen dit verslag wordt op
  `fix/audit-1` gecommit en gepusht; todo, code en bestaande `.claude/` blijven
  ongemoeid. Er wordt niet gemerged.

## Herstel R1 (Claude)

Herstel van R1 uit de [review van Codex](#r1--p2-claimcontainers-laten-anonieme-volumes-achter),
1 november, 01:30–01:50 UTC, in de PromptManager-runner via de agent-Engine.
Codecommit `5d069af`; SHA-256 van het getoetste `scripts/verify-1b.sh`:
`4dd1b27a9d05e10114f2bde33cf053a4a52cf5482ecc1dcf89998e615773ccfa`. De run hieronder
draaide op `b314be9` plus precies deze werkboomwijziging, die daarna ongewijzigd is
gecommit (samen met één regel README-diagnose).

- Claimcontainers gaan weg met `docker rm -fv`: in de opruiming en bij een afgewezen
  poortprobe. De probe zelf draaide al met `docker run --rm`, dat het anonieme volume
  meeneemt.
- Na elke `docker create` van een claim legt het script de volume-ID's vast en logt ze
  (`Claimcontainer …, volume: …`). `leftovers()` zoekt die ID's exact
  (`docker volume ls -q --filter name=^<id>$`). Een overgebleven volume of een
  Docker-fout geeft dus `OPRUIMEN ONVOLLEDIG` en exit 1; kan het script het volume niet
  vastleggen, dan stopt het meteen.
- README, probleemdiagnose: handmatig opruimen van `aimm-verify-*`-containers met
  `docker rm -fv`.

| Proef | Exit | Waarneming en log onder `artifacts/` |
|---|---|---|
| `sh scripts/verify-1b.sh` (zonder buildcache), terwijl `aimm-dev` draait en een eigen container `127.0.0.1:8600` bezet houdt | 0 | `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed`. Project `aimm-verify-20261101t013530z-5e8c62`. Poort 8600 afgewezen (`Poort 8600 is bezet`), 8601 gereserveerd. Drie claimvolumes gelogd: projectclaim `035dd0f4…`, afgewezen `aimm-verify-poort-8600` `4496f92a…`, `aimm-verify-poort-8601` `15daa865…`. Log `verify-1b-20261101T013530Z.log`, console `r1-claude-20261101T013520Z-verify-console.log`. |
| Vóór: `docker volume inspect` van de gelogde ID's, 20 s na de start | — | `035dd0f4…` en `15daa865…` bestaan, alleen label `com.docker.volume.anonymous`. `4496f92a…` is dan al weg: de afgewezen reservering is meteen met haar volume verwijderd. `r1-claude-20261101T013520Z-claimvolumes-tijdens.txt` |
| `docker events` (volumes en containers) tijdens de hele run | — | `4496f92a…` create 01:35:31, destroy 01:35:32 (foutpad). `035dd0f4…` en `15daa865…` create 01:35:31/32, destroy 01:42:58 (opruiming). `r1-claude-20261101T013520Z-events.log` |
| Na: `docker volume inspect` van alle drie de ID's | 1, 1, 1 | Geen van de drie bestaat nog. Het script meldde pas daarna `Geen containers, volumes, netwerken of images van … meer`. Volumelijst van de Engine vóór en na: `diff` exit 0. Containers, volumes, netwerken en images `aimm-verify-*`: 0; geen `artifacts/.verify-1b-*`. `r1-claude-20261101T013520Z-na.log` |
| `aimm-dev` vóór (twee keer, identiek) en na | 0 | Container-ID's, `StartedAt`, restarts 0, health, image-ID's, volume, netwerk, `.env`-hash, rij `Overlevingsproef 20261101T000133Z` en de dumphash van `securities` gelijk; `diff` exit 0. Alle drie containers daarna `healthy`. `r1-claude-20261101T013520Z-{voor1,voor2,na}.txt`, script `r1-claude-snap.sh` |
| Tegenproef eindcontrole: claimcontainer met `docker rm -f` (oud) en met `docker rm -fv` (nieuw) | 0 | Oud: de controlelus uit `leftovers()` meldt het achtergebleven volume. Nieuw: meldt niets. `r1-claude-tegenproef-eindcontrole.log` |
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`. `laag1-r1-claude-20261101T013924Z.log` |
| Shellcheck `koalaman/shellcheck:stable -S warning` op `verify-1b.sh` | 0 | geen meldingen |

Grenzen: geen nieuwe proef met SIGTERM of uitval van de Engine; de opruiming gebruikt
in die paden dezelfde `cleanup()`. Vóór de run is `docker builder prune -f` gedraaid
(2,04 GB ongebruikte buildcache). De poortbezetter (`r1-claude-bezet`, zonder volume) is
daarna verwijderd. Branch-CI niet gecontroleerd.

## Review naamfix (Claude)

**Reviewer:** Claude (Opus 5.5), 1 november, 01:35–01:50 UTC. Beoordeeld: de commits
van Codex `cb95465` (FIX: projectnaam met padhash) en `9457adf` (verslag en todo). De
getoetste `docker/setup-env.sh` is bytegelijk aan `cb95465` (SHA-256 `447fc792…`, gelijk
aan het verslag). Proeven in wegwerp-worktrees onder `artifacts/`, daarna verwijderd met
hun volumes. Log: `artifacts/review-naam-claude-setupenv.log`.

| Proef | Resultaat |
|---|---|
| Twee worktrees met mapnaam `aimm` op verschillende paden | `aimm-aimm-1da7` (poort 8505) en `aimm-aimm-a62d` (8506). De hash is apart berekend met Python `hashlib` en klopt. De tweede slaat de poort van de eerste over. |
| Mapnamen `dev` en `Feature_X` | `aimm-dev-9643` en `aimm-feature-x-c2db`; nooit `aimm-dev`. `.env` modus 600. |
| Main | `sh docker/setup-env.sh` in `/projects/aim/aimm`: `.env bestaat al en blijft ongewijzigd`, bytegelijk, `aimm-dev`/8504. |
| Stabiel na herstart | Setup opnieuw in alle vier worktrees: `.env` bytegelijk. `docker compose up -d db`, `down`, `up -d db`: zelfde projectlabel `aimm-aimm-1da7` en zelfde volume `aimm-aimm-1da7_db-data` met dezelfde `CreatedAt`. |
| Symlinkpad | `git rev-parse --show-toplevel` geeft het fysieke pad, dus dezelfde hash via een symlink. |
| Worktree opnieuw op hetzelfde pad, oud volume nog aanwezig | Zelfde naam `aimm-aimm-a62d`, setup exit 0 zonder waarschuwing. Het nieuwe wachtwoord past niet: `password authentication failed for user "aimm"` (psql via het stacknetwerk). Een eerste psql-poging via loopback in de db-container slaagde, maar telt niet: daar geldt `trust`. |
| Verslag en todo van `9457adf` | De claims komen overeen met wat ik zie (script-hash, namen anders dan `aimm-dev`, bestaande `.env` behouden). |

| Criterium | Oordeel |
|---|---|
| Correct | Ja. Een nieuwe `.env` krijgt nooit `aimm-dev`; dezelfde mapnaam op een ander pad geeft een andere naam. Het FAIL-punt uit de review van `fix/audit-1` is weg. |
| Consistent | Grotendeels; zie B1 en B2. |
| Compleet | Ja voor het FAIL-punt; zie B3 voor een bestaande grens. |
| DRY | Zie B4. |
| YAGNI / KISS | Ja. De uitzondering voor `aimm`, de reservering van namen en de aparte tak voor poort 8504 zijn weg; één codepad. |

**Bevindingen (alle laag, geen blokkade):**

- **B1.** In het implementatieplan, hoofdstuk 3, staat nog `aimm-<suffix>.localhost` als
  voorbeeldhostnaam. `<suffix>` is niet meer gedefinieerd; het moet
  `aimm-<mapnaam>-<hash>.localhost` zijn. Hoofdstuk 5 noemt voor `web` vast
  `127.0.0.1:8504`; dat geldt alleen nog voor main. De gewijzigde regel in hoofdstuk 3
  is bovendien veel langer dan de rest.
- **B2.** In de kop van het implementatieplan staat `**Versie:** 1.40\`, met een
  backslash in plaats van de twee spaties van de andere kopregels.
- **B3.** Een worktree die opnieuw op hetzelfde pad wordt aangemaakt, krijgt dezelfde
  naam en treft het oude volume met andere wachtwoorden (zie de proef). Dat was vóór
  `cb95465` ook zo, en de diagnose in de README dekt het. Een goedkope verbetering:
  laat setup stoppen als `<project>_db-data` al bestaat.
- **B4.** De naamformule staat letterlijk op vijf plekken: commentaar in
  `setup-env.sh`, `.env.example`, README en twee keer in het implementatieplan. Volgens
  AGENTS.md hoort een afspraak bij één eigenaar, met verwijzingen vanaf de andere plekken.
- Waarneming: `aimm-` wordt niet meer van de mapnaam gestript. PromptManager-worktrees
  `aimm-<x>` worden dus `aimm-aimm-<x>-<hash>`. Dat is lelijker maar simpeler, en klopt
  met de beschreven formule.

**Eindoordeel: PASS.** De fix is correct, eenvoudig en aantoonbaar; B1–B4 zijn
verbeteringen op documentatie en robuustheid, geen blokkade voor de merge. Nog open vóór
de merge: branch-CI (niet te controleren vanuit de runner) en een PASS van Codex op
`5d069af` (Herstel R1).

## Review herstel R1 (Codex)

**Eindoordeel: PASS.** Beoordeeld: commit `5d069af` op `fix/audit-1`, met eigen
proeven op branch-head `e9edaee` op 1 november 2026, 01:50–01:58 UTC. Het script en
de README zijn bytegelijk aan `5d069af` (`git diff 5d069af -- scripts/verify-1b.sh
README.md`: leeg). SHA-256 van `scripts/verify-1b.sh`:
`4dd1b27a9d05e10114f2bde33cf053a4a52cf5482ecc1dcf89998e615773ccfa`.

| Criterium | Oordeel |
|---|---|
| Correct | PASS: `docker rm -fv` verwijdert de anonieme volumes zowel bij een afgewezen poortprobe als bij de eindopruiming. De eindcontrole zoekt alle vastgelegde claimvolume-ID's exact en verandert een succesvolle afloop in exit 1 als er een rest bestaat. |
| Consistent | PASS: beide opruimpaden gebruiken dezelfde Docker-optie; de README-diagnose sluit daarop aan. |
| Compleet | PASS voor R1: projectclaim, afgewezen poortclaim en gekozen poortclaim zijn afgedekt; fouten bij het inspecteren stoppen de run. De tegenproef toont de foutstatus van de echte eindopruiming aan. |
| DRY | PASS: één functie legt de claimvolumes vast; dezelfde `leftovers()` wordt bij de start en de eindopruiming gebruikt. |
| YAGNI / KISS | PASS: gerichte shellwijziging zonder nieuwe dependencies, framework of extra productgedrag. |

### Eigen proeven

Logs en hulpproeven staan onder `artifacts/`; de repositorycode is niet gewijzigd.

| Proef | Exit | Waarneming en bewijs |
|---|---|---|
| `sh scripts/check.sh` op `e9edaee` | 0 | `LAAG 1 GESLAAGD`; 11 unit-tests, zes importcontracten, formatting, lint, typen en API-typedrift groen. `codex-r1-check-branch.log`. |
| `sh scripts/verify-1b.sh`, zonder buildcache, met eigen poortbezetter op `127.0.0.1:8600` | 0 | `ALLE CONTROLES GESLAAGD`; integratietest en Playwright elk `1 passed`. Project `aimm-verify-20261101t015054z-6f4ce9`; 8600 bezet, 8601 gekozen. `verify-1b-20261101T015054Z.log`, `codex-r1-verify-console.log`, `codex-r1-verify-result.log`. De poortbezetter is na afloop met `docker rm -fv` verwijderd. |
| `docker volume inspect` van alle drie gelogde claimvolume-ID's, tijdens en na de run | Tijdens: 0/1/0; na: 1/1/1 | Tijdens de run bestaan projectclaim en gekozen poortclaim; de afgewezen claim is al verwijderd. Na exit 0 bestaat geen van de drie volumes meer (`no such volume`). `codex-r1-volumes-{during,after}.log`. |
| Momentopnamen van `aimm-dev` vóór en na; `diff -u artifacts/codex-r1-before.txt artifacts/codex-r1-after.txt` | 0 | Gelijke container-ID's, starttijden, restarts, health, image-ID's, volume- en netwerkidentiteit, `.env`-hash en data uit `securities` (rijen en dumphash). Momentopnamen via het bestaande alleen-lezende `r1-claude-snap.sh`. Alle 40 tussentijdse metingen: drie healthy containers en readiness `200 {"status":"ready"}`; `codex-r1-samples.log`. |
| Tegenproef: ongewijzigde scriptinitialisatie en `cleanup()`/`leftovers()` uit het gereviewde script, met echte claimcontainer die bewust met `docker rm -f` wordt verwijderd; vervolgens `exit 0` | 1 | De EXIT-trap meldt `OPRUIMEN ONVOLLEDIG` met het achtergebleven volume `530acbe7d0d5d907de96d3c6677fd2b2e864bef35a06cdd646bd8fd94d70bf8e`. Afzonderlijke `docker volume inspect` bevestigt daarna dat het volume bestaat (exit 0); vervolgens alleen dat proefvolume verwijderd. `codex-r1-negative.sh`, `codex-r1-negative.log`, `verify-1b-20261101T015112Z.log`. |
| Lokale Markdown-links en ankers; `git diff --check`; `sh -n scripts/verify-1b.sh` | 0 | Links en ankers gecontroleerd met `codex-r1-links.py`; shellsyntax geldig, geen whitespacefouten. |

Geen nieuwe proef met signalen of uitval van de Engine uitgevoerd. De tegenproef
gebruikt het echte opruimblok in isolatie en voert niet opnieuw de hele bouw- en
gebruiksketen uit. De ongetrackte map `.claude/` is niet gewijzigd of gestaged.

### Mergevoorwaarde nog open

De codebeoordeling is PASS, maar groene branch-CI is niet vastgesteld.
`gh run list --branch fix/audit-1 --limit 5 --json headSha,status,conclusion,url`
geeft exit 1 en HTTP 404; `gh auth status` meldt een ongeldig token. Bewijs:
`codex-r1-ci.log`. Git via SSH werkt (`git ls-remote origin`). Volgens
[AGENTS.md](../.claude/rules/workflow.md) moet CI groen zijn vóór de merge. Daarom nog geen
merge, laag-1-run op main of push van main; de daaropvolgende documentatiecorrecties
B1/B2/B4 zijn nog niet uitgevoerd. B3 blijft ongewijzigd.

## Afronding auditherstel en documentatie (Codex)

Op 1 november 2026 is de eerdere CI-blokkade opgeheven. Zelf gecontroleerd met
`gh run list --branch fix/audit-1` en `gh run view 41263298673`: branch-head
`efa32f17feec11825c367e85e275a44a17883b08`, status `completed`, conclusie `success`;
job `Laag 1` en alle stappen geslaagd. Bewijs:
[GitHub Actions-run](https://github.com/efhsg/aimm/actions/runs/41263298673) en
`artifacts/codex-r1-ci-confirmed.json`. Daarmee zijn de mergevoorwaarden uit de
[review herstel R1](#review-herstel-r1-codex) vervuld.

- `git merge --no-ff fix/audit-1` op de bijgewerkte main: exit 0, mergecommit
  `421f51d320e2015a91c6ede233c9e243249ced11`.
- `sh scripts/check.sh` op deze mergecommit: exit 0, `LAAG 1 GESLAAGD`;
  11 unit-tests, zes importcontracten en de overige laag-1-controles groen.
  Log: `artifacts/codex-r1-check-main.log`.
- `git push origin main`: exit 0, `a093993..421f51d`; `git ls-remote origin
  refs/heads/main` bevestigt de volledige merge-SHA.

Daarna uitsluitend Markdown gewijzigd op main naar aanleiding van de
[review naamfix](#review-naamfix-claude):

| Bevinding | Afhandeling |
|---|---|
| B1 | Implementatieplan: hostnaam beschreven als `<COMPOSE_PROJECT_NAME>.localhost`, vastgelegd in `AIMM_HOSTNAME`; webpoort uit `.env` via `AIMM_WEB_PORT`. Poort 8504 alleen voor main. De lange alinea over worktrees opnieuw afgebroken. |
| B2 | Kop van het implementatieplan: de losse backslash na versie 1.40 vervangen door de twee Markdown-spaties van de andere kopregels. |
| B4 | Het [setupscript](../docker/setup-env.sh) aangewezen als eigenaar van de naamformule. README en beide plekken in het implementatieplan verwijzen naar die eigenaar in plaats van de formule te herhalen. `.env.example` verwijst al in de eerste regel naar dat script; script en template zijn ongewijzigd. Historische proefresultaten in verslag en todo blijven bewijs van toen. |
| B3 | Ongewijzigd, zoals gevraagd; bestaande wachtwoorddiagnose in de README behouden. |

De todo is na de aantoonbaar geslaagde merge bijgewerkt. Lokale Markdown-links en
ankers gecontroleerd met `python3 artifacts/codex-r1-links.py`: exit 0; log
`artifacts/codex-r1-links-final.log`. Voor deze documentatiewijziging geen testruns.
De ongetrackte map `.claude/` blijft buiten de commits.

## Verify met buildcache (Claude, 1 november)

Branch `fix/verify-buildcache`, 1 november, 02:20–02:35 UTC, in de PromptManager-runner
(`pma_queue` als `appuser`) via de agent-Engine. De runs draaiden op `9ba4a61` plus de
werkboomwijziging die daarna ongewijzigd is gecommit. SHA-256 van het getoetste
`scripts/verify-1b.sh`: `18fa6afff95f18f8887a1d5199732377a79c0125453524f44e50905efd239aa3`.

Aanleiding: elke run zonder buildcache vulde de buildcache opnieuw en verving de
tooling-images. Vóór deze wijziging stond op de agent-Engine 9,825 GB buildcache.

- `verify-1b.sh` bouwt standaard mét buildcache; `--no-cache` is de expliciete optie
  voor de schone proef. `--cached` bestaat niet meer en geeft, net als elke andere
  onbekende optie, de gebruiksregel en exit 2. README en [AGENTS.md](../AGENTS.md)
  aangepast.
- Het opruimen van het wegwerpproject is ongewijzigd: containers, claims, netwerk,
  volumes en de vier `<project>-*`-images verdwijnen.
- Eenmalig opgeruimd op de agent-Engine: images zonder container, behalve die van
  `aimm-dev` (`aimm-backend-tooling`, `aimm-frontend-tooling`,
  `python:3.15.2-slim-trixie`, `mcr.microsoft.com/playwright:v1.64.1-noble`,
  `koalaman/shellcheck:stable`), daarna `docker builder prune -a -f`. Ook de ongebruikte
  images `aimm-dev-e2e` en `aimm-dev-backend-test` zijn als onderdeel van `aimm-dev`
  blijven staan. De host-Engine van PromptManager is niet aangeraakt.

| Moment | Images | Buildcache | Volumes | Log onder `artifacts/` |
|---|---|---|---|---|
| Vóór opruimen | 10, 7,142 GB | 107 records, 9,825 GB | 17 | `schijf-buildcache-20261101T022322Z.log` |
| Na opruimen | 5, 6,963 GB | 0, 0 B | 17 | idem |
| Na verify-run 1 (exit 0, 7:01 min) | 7, 7,119 GB | 55 records, 6,536 GB | 17 | `schijf-buildcache-runs-20261101T022348Z.log`, run `verify-1b-20261101T022348Z.log` |
| Na verify-run 2 (exit 0, 3:48 min) | 7, 7,119 GB | 55 records, 6,536 GB | 17 | idem, run `verify-1b-20261101T023055Z.log` |

Run 1 vulde de lege buildcache; run 2 veranderde geen enkel getal van
`docker system df`. Beide runs: `bouwmodus cached`, `ALLE CONTROLES GESLAAGD`,
integratietest en Playwright elk `1 passed`, en `Geen containers, volumes, netwerken
of images van <project> meer`. `aimm-dev` bleef ongewijzigd: dezelfde container-ID's,
`Up 3 hours (healthy)`, volume `aimm-dev_db-data` met dezelfde aanmaaktijd.

| Proef | Exit | Waarneming |
|---|---|---|
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`; log `laag1-buildcache-20261101T022243Z.log` |
| `sh scripts/verify-1b.sh --cached` | 2 | `Gebruik: sh scripts/verify-1b.sh [--no-cache]`; er ontstaat geen log of project |
| `docker images -a -f dangling=true` na run 2 | 0 | leeg |

Grenzen:

- De tooling-images krijgen per run een andere image-ID (de indexdigest), met dezelfde
  `Created`-tijd van run 1. De vorige index blijft niet achter: geen dangling images
  en een gelijk aantal images.
- `--no-cache` is niet opnieuw uitgevoerd. Dat pad is het ongewijzigde codepad van de
  vorige standaardrun.
- De 16 lege anonieme volumes (0 B, aangemaakt op 31 oktober en 1 november vóór
  `5d069af`) vielen buiten deze opdracht en staan er nog. Ze groeiden niet tijdens
  de twee runs.
- Shellcheck niet gedraaid: de image is opgeruimd en een nieuwe pull zou de meting
  verstoren. `sh -n scripts/verify-1b.sh`: exit 0.

CI: workflow "Controle" op branch-head `afd5173` (code en verslag) is geslaagd,
gecontroleerd met `gh run view 41265870379`: status `completed`, conclusie `success`,
job `Laag 1` `success` ([run](https://github.com/efhsg/aimm/actions/runs/41265870379)).
Niet gemerged; review door Codex staat open.

## Review verify met buildcache (Codex)

**Eindoordeel: PASS.** `main..fix/verify-buildcache` tot en met `3b78fe9`
(`90aa431`, `afd5173`, `3b78fe9`) onafhankelijk beoordeeld op correctheid,
consistentie, volledigheid, DRY, YAGNI en KISS. De wijziging beperkt zich tot de
standaardmodus, de expliciete optie en bijbehorende documentatie. Beide modi
gebruiken dezelfde bestaande bouw- en opruimcode; geen extra bouwpad, abstractie
of functionaliteit. Geen blokkerende bevindingen binnen deze scope.

Uitgevoerd op 1 november 2026, 02:47–03:03 UTC, als `appuser` in de
PromptManager-runner, werkmap `/projects/aim/aimm`, via
`DOCKER_HOST=unix:///run/pma-docker/docker.sock` (agent-Engine, Docker 29.9.2).
Getoetst script SHA-256:
`18fa6afff95f18f8887a1d5199732377a79c0125453524f44e50905efd239aa3`.
De host-Engine is alleen gebruikt om de runner met `docker exec` te benaderen.
Alle onderstaande logs staan onder `artifacts/`.

| Eigen proef | Exit | Bewijs |
|---|---|---|
| `sh scripts/verify-1b.sh --no-cache` | 0 | `verify-1b-20261101T024702Z.log`; `ALLE CONTROLES GESLAAGD`, integratietest en Playwright elk `1 passed`, volledige cleanup |
| `sh scripts/verify-1b.sh`, eerste standaardrun | 0 | `verify-1b-20261101T025405Z.log`; bouwmodus `cached`, alle controles en cleanup geslaagd |
| `sh scripts/verify-1b.sh`, tweede standaardrun | 0 | `verify-1b-20261101T025901Z.log`; bouwmodus `cached`, alle controles en cleanup geslaagd |
| `sh scripts/verify-1b.sh --onbekend` | 2 | Gebruiksregel met `[--no-cache]`; `codex-buildcache-unknown.log` |
| ShellCheck via `docker run --rm -i koalaman/shellcheck:stable -S warning - < scripts/verify-1b.sh` | 0 | Geen meldingen; `codex-buildcache-shellcheck-warning.log` |
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`, 11 unit-tests, 6 importcontracten, API-typen actueel; `codex-buildcache-check-branch.log` |

ShellCheck gebruikt hierboven de bestaande projectinstelling `-S warning`.
Ook zonder die instelling uitgevoerd: exit 1 met uitsluitend zes bestaande
SC2016-informatiemeldingen over bewust in JavaScript of de binnenste shell
geëxpandeerde variabelen (`codex-buildcache-shellcheck.log`); geen waarschuwingen
of fouten. De ShellCheck-image is vóór de beginmeting opgehaald.

| Meting met `docker system df` | Images | Containers | Volumes | Buildcache |
|---|---|---|---|---|
| Vóór de schone proef | 8 / 7,139 GB | 3 / 90,11 kB | 17 / 73,96 MB | 55 / 6,536 GB |
| Na `--no-cache` | 8 / 7,139 GB | 3 / 90,11 kB | 17 / 73,96 MB | 89 / 9,078 GB |
| Na standaardrun 1 | 8 / 7,139 GB | 3 / 90,11 kB | 17 / 73,96 MB | 69 / 7,803 GB |
| Na standaardrun 2 | 8 / 7,139 GB | 3 / 90,11 kB | 17 / 73,96 MB | 69 / 7,803 GB |

Geen groei tijdens de twee standaardruns; hun eindmetingen zijn bytegelijk.
De cache daalde tijdens de eerste standaardrun; de oorzaak is niet afzonderlijk
onderzocht. `docker image ls -aq --filter dangling=true` was vóór en na alle runs
leeg. De lijsten containers, netwerken, volumes en imagetags waren na elke run
bytegelijk aan de beginstand. Geen tijdelijke `.verify-1b-*`-bestanden over.
Alle drie de wegwerpprojecten verdwenen volledig, inclusief claimvolumes.

`aimm-dev` bleef ongewijzigd: dezelfde container-ID's, image-ID's, starttijden,
restarttellers (0), mounts en status `running healthy` van alle drie diensten.
De inspectie van `aimm-dev_db-data` en de SHA-256 van `.env` bleven bytegelijk.
Meetproef: `sh artifacts/codex-buildcache-review.sh`; afzonderlijke exits en
meetresultaten in `codex-buildcache-results.log`, snapshots
`codex-buildcache-{before,clean,cached1,cached2}-*`. Onafhankelijke vergelijking
met Python: exit 0, `codex-buildcache-comparisons.log`.

Branch-CI op de gereviewde head `3b78fe9` gecontroleerd met `gh run list`:
`completed/success`, [run 41265949823](https://github.com/efhsg/aimm/actions/runs/41265949823)
(`codex-buildcache-ci-initial.json`). Merge volgt pas na groene CI op de
reviewcommit. De 16 ongebruikte anonieme volumes zijn tijdens de review bewaard;
de gevraagde volumeprune volgt na de merge.

## Afronding buildcache-review en volumeprune (Codex)

1 november 2026, na de bovenstaande PASS-review. Reviewverslag en todo gestaged,
gecommit als `965cd89` (`DOC: leg review van verify met buildcache vast`) en
gepusht naar `origin/fix/verify-buildcache`. CI op exact die commit:
`completed/success`, job `Laag 1` `success`,
[run 41267792651](https://github.com/efhsg/aimm/actions/runs/41267792651).
Bewijs: `gh run view 41267792651 --json headSha,status,conclusion,jobs,url`, exit 0;
`artifacts/codex-buildcache-ci-review.json`.

Daarna, na `git fetch origin`, `main` gelijk aan `origin/main` vastgesteld en
`git merge --no-ff fix/verify-buildcache` uitgevoerd: exit 0, mergecommit `225bbd6`
met ouders `9ba4a61` en `965cd89`. `sh scripts/check.sh` op deze main in de runner:
exit 0, `LAAG 1 GESLAAGD`, 11 unit-tests en actuele API-typen;
`artifacts/codex-buildcache-check-main.log`. `git push origin main`: exit 0,
`9ba4a61..225bbd6`; daarna `git status --short --branch`: schoon en gelijk aan
`origin/main`. Main-CI op `225bbd6` gecontroleerd:
`completed/success`, job `Laag 1` `success`,
[run 41267975501](https://github.com/efhsg/aimm/actions/runs/41267975501).
Bewijs: `gh run view 41267975501 --json headSha,status,conclusion,jobs,url`, exit 0;
`artifacts/codex-buildcache-ci-main.json`.

Vervolgens uitsluitend op de agent-Engine, als `appuser` in de runner met
`DOCKER_HOST=unix:///run/pma-docker/docker.sock`:

| Controle/handeling | Exit | Waarneming |
|---|---|---|
| `docker volume ls -q` vóór de prune | 0 | 17 volumes |
| `docker volume prune -f` (zonder `--all`) | 0 | 16 ongebruikte anonieme volumes verwijderd; `Total reclaimed space: 0B` |
| `docker volume ls -q` na de prune | 0 | 1 volume: `aimm-dev_db-data` |
| `docker volume inspect aimm-dev_db-data` vóór/na, daarna `diff` | 0 | Inspecties bytegelijk; databasevolume behouden |
| Containerinspecties van `aimm-dev` vergeleken met de reviewbeginstand | 0 | Zelfde ID's, images, starttijden, restarttellers en mounts; alle drie `running healthy` |

Volledig log: `artifacts/codex-buildcache-prune.log`; volumelijsten
`codex-buildcache-prune-{before,after}.txt`, volume-inspecties
`codex-buildcache-prune-db-{before,after}.json` en containerinspectie
`codex-buildcache-prune-dev-after.txt` onder `artifacts/`.
De host-Engine is niet gepruned. Geen AIMM-code gewijzigd na de gereviewde versie.


## Afsluiting fase 1

1 november 2026, Codex, documentcontrole op main `5058ecb`. De acceptatie uit het
[plan van aanpak](aimm_plan_van_aanpak.md#4-fase-1--werkend-fundament) is aangetoond:
AIMM toont en hernoemt een fictief aandeel via de beveiligde API en database in
een zelfstandige Docker-stack. Onderstaande beoordeling hergebruikt uitgevoerd
bewijs; in deze documentatieronde zijn geen tests of builds gedraaid.

| Punt | Uitkomst en bewijs in verslag en todo |
|---|---|
| F1.1 | Aangetoond. [Review fix/audit-1](#review-fixaudit-1-codex), M3 en README-doorloop op `c3d4e3d`: verse clone, installatie-/migratie-/seed-/startcommando's exit 0, drie healthy diensten, readiness 200; alleen eigen netwerk, configuratie en opslag. Logs `artifacts/codex-review-audit1-readme-final.log` en `artifacts/codex-review-audit1-standalone-inspect.json`. Todo: [Auditherstel](#bijlage-auditherstel-branch-fixaudit-1), M3 en naamherstel. |
| F1.2 | Aangetoond. [Gebruiksketen](#gebruiksketen-31-oktober), databasecontract, single-user toegang en frontendketen op `ae9e05b`: ontgrendelen, lezen en hernoemen; foute toegang 401; ongeldige naam 422 zonder wijziging. `sh scripts/verify-1b.sh` exit 0, log `artifacts/verify-1b-20261031T172405Z.log`. Latere auth- en invoerfixes PASS in [Herbeoordeling 74d7799](#herbeoordeling-74d7799). Todo: [Stap 1b](#bijlage-stap-1b--gebruiksketen), toegang, PATCH en herbeoordelingen. |
| F1.3 | Aangetoond. Dezelfde [gebruiksketen](#gebruiksketen-31-oktober), stappen 19–23 en 26: onafhankelijk lezen, opnieuw seeden, `--force-recreate` en `down`/`up` behouden één effect met ID `fc0a3811-4c22-4e36-85b5-5133318d336e` en de gewijzigde naam. Zelfde log en exit 0. Todo: [Stap 1b](#bijlage-stap-1b--gebruiksketen), opleverdoorloop. |
| F1.4 | Aangetoond. Claude: [Dependencyonderhoud](#dependencyonderhoud-31-oktober), log `artifacts/faalcontrole-20261031T163254Z.log`; verboden import exit 1, mypy-typefout exit 1 en TypeScript-typefout exit 2, daarna hersteld en laag 1 groen. Codex: [Agentcontrole herhaald](#agentcontrole-codex-herhaald-31-oktober) op `dd29316`, dezelfde foutuitkomsten en `sh scripts/check.sh` vóór/na exit 0; logs `artifacts/agentcontrole-codex-{check-before-20261031T191135Z,faalcontrole-20261031T191159Z,check-after-20261031T191207Z}.log`. Todo: [Stap 1a](#bijlage-stap-1a--skelet), beide agents en foutproeven. |
| F1.5 | Aangetoond. [Gebruiksketen](#gebruiksketen-31-oktober) koppelt de controles uit implementatieplan hoofdstuk 9 aan stappen en resultaten; aanvullingen F1.1/F1.4 hierboven. Laatste scriptwijziging: [Review verify met buildcache](#review-verify-met-buildcache-codex), schone en twee cacheruns exit 0, laag 1 groen. Log schone proef `artifacts/verify-1b-20261101T024702Z.log`. [Afronding buildcache](#afronding-buildcache-review-en-volumeprune-codex): main `225bbd6`, laag 1 exit 0 en CI `completed/success`, [run 41267975501](https://github.com/efhsg/aimm/actions/runs/41267975501), opgeslagen in `artifacts/codex-buildcache-ci-main.json`. Todo: [Stap 1a](#bijlage-stap-1a--skelet), [Stap 1b](#bijlage-stap-1b--gebruiksketen), [Auditherstel](#bijlage-auditherstel-branch-fixaudit-1) en [Verify met buildcache](#bijlage-verify-met-buildcache-branch-fixverify-buildcache). |

Next.js: `pnpm view next dist-tags` vanuit `/projects/aim/aimm` op 1 november 2026,
exit 0, geeft `"latest": "16.4.3"`; de exacte pin in
[frontend/package.json](../frontend/package.json) is eveneens `16.4.3`.
`canary: 16.5.0-canary.36` is geen stabiele release. Geen manifest of lockfile gewijzigd.

Grenzen blijven gelden: de zelfstandige runtime is op de agent-Engine aangetoond,
niet op een andere Docker-host; Chromium draaide in het stacknetwerk. De
[webnormalisatie bij een afsluitende slash](#herbeoordeling-74d7799) en cookielevensduur
blijven zoals beschreven. Back-up/herstel vóór echte import en HTTPS bij gebruik
vanaf een ander apparaat horen bij fase 2. De volgende afhankelijke stap is fase 2,
na een afzonderlijke opdracht; deze afsluiting start die fase niet.

Documentcontrole: `python3 artifacts/codex-r1-links.py` exit 0, 214 lokale links
en ankers gecontroleerd, `PASS`; `git diff --check` exit 0. Alleen todo, verslag
en changelog gewijzigd; de bestaande ongetrackte `.claude/` blijft ongemoeid.

## Database vanaf de host (Claude, 1 november)

Branch `feat/db-hostpoort`, commit `15cbf56` op `f85adaa`, 1 november 12:11–12:16 UTC,
in de PromptManager-runner via de agent-Engine. Doel: in dev altijd vanaf de host
(DBeaver) bij de database kunnen. De runs draaiden op de werkboom die daarna
ongewijzigd is gecommit; SHA-256 van de getoetste bestanden:
`scripts/verify-1b.sh` `0bbe8d59…44aa`, `compose.yaml` `7c810032…c6c9`,
`docker/setup-env.sh` `20f5eb9b…c915`, gelijk aan `15cbf56`.

- `compose.yaml`: `db` publiceert `127.0.0.1:${AIMM_DB_PORT}:5432`; zonder variabele
  weigert Compose te starten met een verwijzing naar `setup-env.sh`.
- `docker/setup-env.sh`: `AIMM_DB_PORT` = `AIMM_WEB_PORT` + 10000. Een nieuwe `.env`
  krijgt het eerste paar vanaf 8505/18505 waarvan geen van beide poorten in de `.env`
  van een andere worktree staat (zonder `AIMM_DB_PORT` geldt daar webpoort + 10000)
  en dat één probecontainer op 127.0.0.1 kan publiceren. In een bestaande `.env`
  komt alleen een ontbrekende `AIMM_DB_PORT` erbij, en alleen als die poort vrij is;
  anders exit 1 en blijft `.env` bytegelijk. Ontbrekende geheimen aanvullen werkt
  zoals voorheen, ook zonder Docker.
- `scripts/verify-1b.sh`: de reservering `aimm-verify-poort-<webpoort>` geldt voor het
  paar 8600–8699 / 18600–18699; de probe toetst beide poorten. Stap 15 eist voor elke
  draaiende dienst: `web` precies `127.0.0.1:<webpoort>`, `db` precies
  `127.0.0.1:<databasepoort>`, alle andere geen hostpoort.
- README: sectie [Database vanaf de host](../README.md#database-vanaf-de-host) met de
  DBeaver-gegevens; `.env.example` en implementatieplan hoofdstuk 5 bijgewerkt.

| Proef | Exit | Waarneming en log onder `artifacts/` |
|---|---|---|
| `setup-env.sh` in een wegwerprepository, tien gevallen | 0 | Nieuw: 8505/18505, rechten 600. 18505 of 8505 bezet: 8506/18506. Andere worktrees met `AIMM_WEB_PORT=8505` en `AIMM_DB_PORT=18506`: 8507/18507. Bestaande `.env` zonder regeleinde: alleen `AIMM_DB_PORT=18504` toegevoegd (`diff`), tweede run bytegelijk. 18504 bezet of Docker onbereikbaar: exit 1, `.env` bytegelijk. Alleen een ontbrekend geheim: zonder Docker aangevuld. Geen geldige webpoort: exit 1. `setup-env-dbpoort-20261101T121116Z.log` |
| ShellCheck `-S warning` op `setup-env.sh` en `verify-1b.sh` | 0 | geen meldingen |
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`; `laag1-dbpoort-20261101T121127Z.log` |
| `sh scripts/verify-1b.sh` (buildcache) | 0 | Poorten 8600/18600; `api ''`, `db '127.0.0.1:18600->5432/tcp '`, `web '127.0.0.1:8600->3000/tcp '`; `ALLE CONTROLES GESLAAGD`; niets van het project over. `verify-1b-20261101T121139Z.log` |
| Tegenproef: `db` tijdelijk op `127.0.0.2` | 1 | `AFWIJKING in stap 15: db: poortbinding '127.0.0.2:18600->5432/tcp ', verwacht '127.0.0.1:18600->5432/tcp '`; opruimen volledig; `compose.yaml` daarna bytegelijk hersteld. `verify-1b-20261101T121439Z.log` |
| `aimm-dev` omzetten | 0 | `setup-env.sh` op de `.env` van main: alleen `AIMM_DB_PORT=18504` toegevoegd, rechten 600. `docker compose up -d --no-deps --wait db`: alleen `db` opnieuw (nieuw ID, `127.0.0.1:18504->5432/tcp`); `api` en `web` dezelfde ID's, volume `aimm-dev_db-data` dezelfde aanmaaktijd. `aimm-dev-dbpoort-20261101T121557Z.log` |
| `psql -h 127.0.0.1 -p 18504` | 0 | Als `aimm`: PostgreSQL 18.6 en het seedrecord `9e9d9cdb-…`, `AIMM-DEMO`/`DEMO`, fictief, met de naam uit de eerdere overlevingsproef, gelijk aan vóór de wissel. Als `aimm_app`: 1 aandeel; `CREATE TABLE` geweigerd (`permission denied for schema securities`). Readiness daarna `200`. Zelfde log |
| Branch-CI | — | "Controle" op `15cbf56`: `completed/success`, job `Laag 1` ([run 41305686149](https://github.com/efhsg/aimm/actions/runs/41305686149)) |

Tijdens de verify-runs bleef `aimm-dev` draaien met dezelfde container-ID's. Geen
geheime waarde staat in de logs (gecontroleerd met `grep -F` op de vier waarden).

Grenzen:

- `psql` draaide in een container met `--network host` op de agent-Engine. Dat bewijst
  de binding op 127.0.0.1 van de Engine; DBeaver op de host is niet door mij getoetst,
  de runner bereikt `127.0.0.1` van de host niet. De webpoort gebruikt hetzelfde
  publicatiemechanisme; de controle met DBeaver staat open voor Erwin.
- Tot de merge mist `compose.yaml` op `main` de poort: een `docker compose up -d` vanaf
  `main` maakt `db` dan zonder hostpoort opnieuw aan (volume blijft).
- `--no-cache` is niet opnieuw gedraaid; de builds zijn niet gewijzigd.
- Niet gemerged; review door Codex staat open.


## Review db-hostpoort (Codex)

**Oordeel: PASS.** Review op 1 november 2026, 12:36–12:41 UTC, van
`main..feat/db-hostpoort` (`f85adaa..8c298e0`), inclusief eigen proeven in de
PromptManager-runner via de agent-Engine. Geen blokkerende bevindingen op correctheid,
consistentie, volledigheid, DRY, YAGNI of KISS. De wijziging blijft bij
Compose-publicatie, poortkeuze en de bestaande verificatiedoorloop; geen nieuwe
applicatielogica, afhankelijkheden of abstrahering. Poortcontrole wordt hergebruikt
voor één of twee poorten; de bestaande geheimenaanvulling blijft behouden.
README, voorbeeldconfiguratie en implementatieplan sluiten aan op de uitvoering.

| Eigen proef | Exit | Waargenomen resultaat en bewijs onder `artifacts/` |
|---|---|---|
| `python3 artifacts/codex-db-hostpoort-probes.py` | 0 | Wegwerprepository met het ongewijzigde setupscript. Nieuwe `.env`: 8505/18505, rechten 600. Webpoort 8505 bezet en afzonderlijk db-poort 18505 bezet: 8506/18506. Bestaande `.env` met alle geheimen: uitsluitend ontbrekende `AIMM_DB_PORT=18505` toegevoegd, gehele byteprefix behouden; tweede run bytegelijk. Bij bezette db-poort of onbereikbare Docker: script exit 1, `.env` bytegelijk. Eigen probecontainers inclusief volumes en wegwerprepository opgeruimd. `codex-db-hostpoort-probes.log` |
| Compose-configuratie, in dezelfde proef | 0 / 1 | `docker compose --env-file <proef> config --format json`: db exact één binding, `host_ip=127.0.0.1`, doel 5432, gepubliceerde poort uit `AIMM_DB_PORT`. Zonder variabele: `config --quiet` exit 1 met `AIMM_DB_PORT` in de foutmelding. Geen geheimen gelogd. |
| `sh scripts/check.sh` op `8c298e0` | 0 | `LAAG 1 GESLAAGD`, 11 unit-tests geslaagd, 1 integratietest uitgesloten; typen actueel. `codex-db-hostpoort-check-branch.log` |
| `sh scripts/verify-1b.sh` (buildcache) | 0 | `ALLE CONTROLES GESLAAGD`; stap 15: api geen publicatie, db exact `127.0.0.1:18600->5432/tcp`, web exact `127.0.0.1:8600->3000/tcp`. Volledige integratie- en browserketen geslaagd. `verify-1b-20261101T123805Z.log` |
| Opruiming en behoud `aimm-dev` | 0 | Verify meldt geen containers, volumes, netwerken of images van `aimm-verify-20261101t123805z-661eca` meer; aanvullende Docker-query's leeg en tijdelijk env-bestand afwezig. `cmp` van `codex-db-hostpoort-before.txt` en `codex-db-hostpoort-after.txt`: dezelfde volledige container-ID's, healthy-status, mounts en bindings. Db blijft `127.0.0.1:18504->5432/tcp`; api en web eveneens healthy. `sha256sum -c artifacts/codex-db-hostpoort-env-before.sha`: `.env: OK`. Readiness via bestaande webcontainer: `200 {"status":"ready"}` in `codex-db-hostpoort-dev-ready.log`. |
| Branch-CI op gereviewde tip | — | `gh run view 41305815828 --json headSha,status,conclusion,url`: exact `8c298e01d05904fcf444d6e50b189aa5828a3ddf`, `completed/success`; [Controle 41305815828](https://github.com/efhsg/aimm/actions/runs/41305815828). `codex-db-hostpoort-ci-original.json` |

Grenzen: buildcache gebruikt; geen nieuwe schone build vereist omdat Dockerfiles en
locks ongewijzigd zijn. DBeaver op de host niet bediend; de open gebruikerscontrole
blijft staan. ShellCheck is niet beschikbaar in deze runner en is niet uitgevoerd.
De bestaande ongetrackte `.claude/` is ongemoeid gelaten. Dit oordeel betreft de
branch tot en met `8c298e0`; reviewdocumentatie wordt afzonderlijk gecommit en de CI
op die nieuwe branchtip wordt vóór de merge opnieuw gecontroleerd.

### Merge db-hostpoort (Codex)

De reviewdocumentatie en todo zijn afzonderlijk gestaged, gecontroleerd met
`git diff --cached --stat` en gecommit als `dd181d2` (`DOC:`), daarna naar de branch
gepusht. CI op die exacte reviewcommit: `completed/success`,
[Controle 41307707627](https://github.com/efhsg/aimm/actions/runs/41307707627), bevestigd
met `gh run watch --exit-status` (exit 0) en `gh run view`;
`artifacts/codex-db-hostpoort-ci-review.json` bevat SHA en uitkomst.

Vervolgens `git switch main` en `git merge --no-ff feat/db-hostpoort`: exit 0,
mergecommit `c081127`. `sh scripts/check.sh` op main na de merge: exit 0,
`LAAG 1 GESLAAGD`; log `artifacts/codex-db-hostpoort-check-main.log`.
Deze aanvulling wijzigt alleen documentatie; lokale links en `git diff --check`
worden vóór de documentatiecommit gecontroleerd. Push, main-CI en branchverwijdering
volgen na deze vastlegging; hun gecontroleerde eindtoestand staat in het
opleverantwoord, zodat deze tekst geen toekomstige uitvoering als bewijs opvoert.

## DBeaver-proef (1 november)

Erwin bevestigt op 1 november 2026 dat DBeaver op de host verbindt met
`127.0.0.1:18504` als gebruiker `aimm`. Dit is aangeleverd gebruikersbewijs voor
de bestaande fase-1-installatie, geen uitvoering vanuit de runner. DBeaver-versie
en exact tijdstip zijn niet aangeleverd; de handeling was verbinden via DBeaver,
zonder CLI-commando. De bijbehorende todo is op die bevestiging afgevinkt.
Erwin gaf expliciet opdracht dit vinkje op zijn bevestiging te zetten. Die
opdrachtspecifieke gebruikersacceptatie gaat hier vóór de algemene bewijsregel
uit AGENTS.md; de ontbrekende versie blijft als beperking vermeld.

## Aanvullend auditherstel (1 november)

Branch: `fix/fase1-auditherstel`, vanaf fase-1-commit `63323d5` op main.

De integratiefixture levert `SecretStr` in plaats van een gewone URL-string.
Pytest toont daardoor een gemaskeerde fixturewaarde bij een falende test. Alleen
de bestaande databaseaanroepen pakken de waarde uit; productiecode blijft gelijk.
Dit gebruikt de bestaande Pydantic-dependency en voegt geen blijvende test toe.

`artifacts/tegenproef-seed-20261031T170629Z.log` is met expliciete toestemming van
Erwin verwijderd. Het bestand was niet gevolgd door Git; het bevatte het actuele
`AIMM_DB_TEST_PASSWORD`. Een exacte bytezoekactie naar alle niet-lege actuele
waarden uit `.env` in alle bestanden onder `artifacts/` vond vóór verwijdering
geen andere bestanden met actuele geheimen (`POSTGRES_PASSWORD`,
`AIMM_DB_APP_PASSWORD`, `AIMM_DB_TEST_PASSWORD`, `AIMM_API_KEY`).
Andere treffers betroffen uitsluitend niet-geheime configuratie: projectnaam,
web-/databasepoort, hostnaam, database-/gebruikersnaam, logniveau en interne API-URL.
Bestanden en variabelenamen, zonder waarden: `artifacts/env-scan-auditherstel-20261101.log`.
De scan toetst exacte waarden in bestandsbytes, geen afbeeldingen of oude geheimen.

Het vorige implementatieverslag staat nu in dit fase-1-archief; het actuele
[verslag voor fase 2](aimm_implementation_report.md) bevat alleen een verwijzing
en nog geen uitvoering. Fase 2 is niet gestart. De todo bevat voor fase 1 alleen
status en verwijzingen naar dit archief. Bestaande verwijzingen vanuit architectuur
en changelog verwijzen naar dit archief.

### Controles

- Tijdelijk de laatste assert van de bestaande integratietest laten falen met
  `docker compose run --rm --volume <testbestand>:/app/tests/test_seed_integration.py:ro test`:
  exit 1, `1 failed`; pytest toont `test_database_url = SecretStr('**********')`.
  De ruwe gecombineerde stdout/stderr is in geheugen gecontroleerd op alle actuele
  wachtwoorden en de API-sleutel uit `.env`: geen treffers. Log:
  `artifacts/auditherstel-fixture-faalproef-20261101.log`.
  Het bronbestand is in een `finally` bytegelijk teruggezet naar de herstelde versie.
- `docker compose build test`: exit 0; `docker compose run --rm test` na herstel:
  exit 0, `1 passed`. Logs: `artifacts/auditherstel-test-build-20261101.log` en
  `artifacts/auditherstel-integration-20261101.log`. De test gebruikt alleen `aimm_test`.
- `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`; log
  `artifacts/auditherstel-check-20261101.log`.
- `sh scripts/verify-1b.sh`: exit 0, `ALLE CONTROLES GESLAAGD`; volledige fase-1-keten
  inclusief integratietest, browser, persistentie en opruiming. Consolelog:
  `artifacts/auditherstel-verify-console-20261101.log`; eigen runlog:
  `artifacts/verify-1b-20261101T125901Z.log`.
- Lokale Markdown-linkcontrole: 173 links en ankers gecontroleerd, 0 fouten; log
  `artifacts/auditherstel-links-20261101.log`. Ook de archiefverwijzingen naar
  de vervallen todo-kopjes zijn bijgewerkt.
- Herhaalde exacte geheimenscan na verwijdering en foutproef: 528 bestanden,
  0 treffers; log `artifacts/auditherstel-geheimenscan-na-20261101.log`.

### Branch en CI

Wijzigingen expliciet gestaged en gecommit als `4a158b4` en met
`git push -u origin fix/fase1-auditherstel` gepusht (exit 0).
`git rev-parse HEAD origin/fix/fase1-auditherstel` gaf dezelfde volledige SHA;
index en gevolgde werkboom waren schoon. Het vooraf aanwezige `.claude/` bleef
ongevolgd en ongemoeid.

`gh run watch 41309284764 --exit-status --interval 10`: exit 0; branch-CI op
`4a158b4` geslaagd ([Controle](https://github.com/efhsg/aimm/actions/runs/41309284764)).
Log: `artifacts/auditherstel-ci-4a158b4-20261101.log`. Deze administratieve
afronding legt dat resultaat vast en vinkt het auditherstel af. De branch blijft
ongemerged; een onafhankelijke review door Claude en merge zijn niet uitgevoerd
binnen deze opdracht.

## Herstel review auditherstel (1 november)

Uitgangspunt: `fa61784`, branch `fix/fase1-auditherstel`. De review van
`4a158b4` en `fa61784` constateerde terecht dat de oorspronkelijke foutproef
alleen het testframe controleerde en bewijs uit de oude todo niet was overgenomen.
De eerdere afvinking betekent geen PASS op deze review; dit herstel vereist nog
een onafhankelijke herbeoordeling vóór een merge.

### Afscherming van helper- en configuratieargumenten

`_counts` ontvangt nu `SecretStr` en pakt die alleen in `create_engine` uit.
`Settings.database_url` heeft `Field(repr=False)`, zodat een fout in
`Runtime.__init__` de URL niet via het `settings`-argument toont. Dat laatste
wijzigt alleen de objectweergave; validatie, databasegebruik en serialisatie
blijven gelijk. De standaard tracebackstijl blijft behouden, ook bij de directe
Compose-aanroep. Dit is geen algemene bescherming voor expliciet afdrukken,
serialiseren of `--showlocals`; de proef controleert de bestaande pytest-aanroep.

### Behoud historisch bewijs

De volledige fase-1-sectie uit `63323d5:project/aimm_todo.md` staat hieronder als
bijlage, inclusief Erwins startcontroles. Alleen checkboxnotatie, koppen en
verwijzingen zijn aangepast; de destijds open DBeaver-proef is expliciet gemarkeerd.
De negen eerder veralgemeniseerde links verwijzen nu naar de bedoelde bijlagekoppen.
De actuele todo blijft de enige afvinkbare voortgangslijst.

### Gebruikersacceptatie en restrisico

De DBeaver-afvinking blijft berusten op Erwins expliciete opdracht en bevestiging
van 1 november, zoals verduidelijkt bij de DBeaver-proef. De versie is onbekend;
AGENTS.md is niet gewijzigd.

Het testdatabasewachtwoord is bewust niet geroteerd in deze wijziging. Het gelekte
log is verwijderd, maar verwijdering trekt eventuele kopieën in runner-transcripts
niet in. Zulke kopieën zijn niet vastgesteld. Het resterende risico betreft de
lokale testdatabase; productie- en applicatiewachtwoorden zijn niet in dat log
aangetroffen. Rotatie wordt hier niet als uitgevoerd geclaimd.

### Uitvoeringsbewijs

- `docker compose build test`: exit 0; log `artifacts/reviewherstel-test-build-20261101.log`.
- Foutproef binnen `_counts`: tijdelijk een niet-bestaande tabel in de query;
  `docker compose run --rm --volume <tijdelijke testbron>:/app/tests/test_seed_integration.py:ro test`
  exit 1, `1 failed`; helperframe toont `url = SecretStr('**********')`.
  Ruwe stdout/stderr in geheugen gescand op alle actuele wachtwoorden en API-sleutel
  uit `.env`: geen treffers. Log `artifacts/reviewherstel-faalproef-counts-20261101.log`.
- Foutproef binnen `Runtime.__init__`: tijdelijk een `RuntimeError` vóór
  `create_engine`, gemount op de geïnstalleerde module onder
  `/opt/venv/lib/python3.15/site-packages/aimm/application/bootstrap.py`.
  `docker compose run --rm --volume <tijdelijke bootstrap>:<geïnstalleerde module>:ro test`
  exit 1, `1 failed`; frame toont `settings = Settings(log_level='INFO')`, zonder URL.
  Dezelfde controle van ruwe stdout/stderr: geen actuele geheimen. Log
  `artifacts/reviewherstel-faalproef-runtime-20261101.log`.
  De eerste poging met `/app/src/…` als mountpad raakte de geïnstalleerde module
  niet en gaf exit 0; die poging telt niet als bewijs van foutafscherming (log
  `artifacts/reviewherstel-runtime-verkeerd-mountpad-20261101.log`).
- Beide tijdelijke bronkopieën zijn in `finally` verwijderd. Werkboombronnen
  bleven bytegelijk aan de herstelde versie; geen foutcode gecommit.
- `docker compose run --rm test` zonder tijdelijke mount: exit 0, `1 passed`;
  log `artifacts/reviewherstel-integration-20261101.log`.
- `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`;
  log `artifacts/reviewherstel-check-20261101.log`.
- Lokale linkcontrole: 228 verwijzingen en ankers, 0 fouten;
  log `artifacts/reviewherstel-links-20261101.log`.
- `sh scripts/verify-1b.sh`: exit 0, `ALLE CONTROLES GESLAAGD`, inclusief
  opruiming van het wegwerpproject. Logs `artifacts/reviewherstel-verify-console-20261101.log`
  en `artifacts/verify-1b-20261101T131617Z.log`.
- Historische bijlage vergeleken met de oude todo na alleen de beschreven
  notatie-, kop- en linkaanpassingen: inhoud gelijk; log
  `artifacts/reviewherstel-archiefvergelijking-20261101.log`.
- Nieuwe opgeslagen scan: 2026-11-01T13:19:44.842907+00:00: 547 bestanden; 0 actuele geheimtreffers.
  Log `artifacts/reviewherstel-env-scan-20261101.log` bevat meettijdstip, aantal,
  bestandsnamen en variabelenamen. Overige treffers zijn niet-geheime configuratie.
  De eerdere aantallen 528 en 531 betroffen verschillende meetmomenten; de
  531-bestandenscan stond alleen in de runner-tooluitvoer, niet in een apart log.
  Bovenstaande opgeslagen meting vervangt die als afsluitend scanbewijs van dit herstel.

### Commit, push en branch-CI van het herstel

Code en administratie expliciet gestaged en gecommit als `5af722b`;
`git push` exit 0. Index en gevolgde werkboom waren daarna schoon.
`gh run watch 41310728279 --exit-status --interval 10` exit 0;
`gh run view` bevestigt `completed/success` op de volledige SHA van `5af722b`
([Controle](https://github.com/efhsg/aimm/actions/runs/41310728279)). Log:
`artifacts/reviewherstel-ci-5af722b-20261101.log`.
Deze administratieve afronding vinkt de uitvoering van het reviewherstel af;
een onafhankelijke herbeoordeling met PASS blijft vóór merge vereist.
De branch wordt gepusht en blijft ongemerged.

## Korte tracebacks in de testdienst (Claude, 1 november)

Uitgangspunt: `d740927`. De herbeoordeling vond dat `SecretStr` alleen eigen
frames afschermt. Pytest toont in de standaard tracebackstijl ook de argumenten
van libraryframes; psycopg krijgt `conninfo` en `kwargs` met het wachtwoord mee.
Elke verbindingsfout (database niet klaar, verkeerd wachtwoord, netwerk) toonde
daardoor het testwachtwoord, in de fixture, `_counts` en `Runtime`.

Herstel: de dienst `test` in `compose.yaml` zet `PYTEST_ADDOPTS: --tb=short`.
Korte tracebacks tonen geen frame-argumenten. Dit geldt voor de directe
`docker compose run --rm test` en voor de integratiestap in `verify-1b.sh`.
`SecretStr` en `Field(repr=False)` blijven als extra laag staan. Wie zelf
`--tb=long` of `--showlocals` meegeeft, zet de afscherming weer uit.

### Uitvoeringsbewijs

- `docker compose build test`: exit 0; log `artifacts/tbshort-test-build-20261101.log`.
  `docker compose config test` toont `PYTEST_ADDOPTS: --tb=short`.
- Foutproef verbindingsfout: een override buiten de repository zet
  `TEST_DATABASE_URL` op poort 5433 met het echte wachtwoord via
  Compose-interpolatie, dus niet op de commandoregel.
  `docker compose -f compose.yaml -f <override> run --rm -T test`: exit 1,
  `1 error` in de fixture, `psycopg.OperationalError ... Connection refused`.
  Ruwe uitvoer in geheugen getoetst op de vier actuele geheimen uit `.env`:
  0 treffers; geen `conninfo =` of `kwargs =` in de uitvoer.
  Log `artifacts/tbshort-faalproef-verbinding-20261101.log`.
- Tegenproef met dezelfde override en `-e PYTEST_ADDOPTS=` (standaardstijl):
  exit 1, `conninfo =` en `kwargs =` zichtbaar, 4 treffers van
  `AIMM_DB_TEST_PASSWORD`. Daarmee is het lek aangetoond en is `--tb=short` de
  oorzaak van de afscherming. Alleen tijdstip, exit, tellingen en markers zijn
  opgeslagen, geen uitvoer: `artifacts/tbshort-tegenproef-standaardstijl-20261101.log`.
- `docker compose run --rm -T test` zonder override: exit 0, `1 passed`;
  log `artifacts/tbshort-integration-20261101.log`.
- `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`; log `artifacts/tbshort-check-20261101.log`.
- `sh scripts/verify-1b.sh` (buildcache): exit 0, `ALLE CONTROLES GESLAAGD`,
  integratiestap `1 passed`, wegwerpproject opgeruimd. Logs
  `artifacts/tbshort-verify-console-20261101.log` en `artifacts/verify-1b-20261101T133824Z.log`.
  `--no-cache` niet gedraaid: Dockerfiles en lockfiles zijn ongewijzigd.

Grens: de tegenproef bevestigt het lek met het actuele testwachtwoord in het
geheugen van de proef. Die uitvoer is niet bewaard; de container is met `--rm`
verwijderd.

### Scan, links, commit en CI

- Exacte bytescan van alle 560 bestanden onder `artifacts/` op de vier actuele
  geheimen uit `.env`, na beide proeven: 0 bestanden met treffers; log met tijdstip
  `artifacts/tbshort-geheimenscan-20261101.log`.
- Lokale Markdown-links en ankers: 229 gecontroleerd, 0 fouten; `git diff --check`
  exit 0. Log `artifacts/tbshort-links-20261101.log`.
- Expliciet gestaged en gecommit als `1d1d739`, gepusht; `git rev-parse` van
  `HEAD` en `origin/fix/fase1-auditherstel` gelijk. `gh run watch 41312588584
  --exit-status` exit 0; `gh run view`: `completed/success` op de volledige SHA van
  `1d1d739` ([Controle](https://github.com/efhsg/aimm/actions/runs/41312588584)).
  Log `artifacts/tbshort-ci-1d1d739-20261101.log`.
- Niet gemerged; een onafhankelijke herbeoordeling door Codex met PASS staat open.

## Herbeoordeling auditherstel (Codex)

**Oordeel: PASS na R1-herstel.** Op 1 november 2026 herbeoordeeld:
`main..fix/fase1-auditherstel`, vanaf `63323d5`, inclusief `997e4d4` en het
hieronder beschreven R1-herstel. De eerste beoordeling in `d3250bf` was FAIL.
Erwin heeft daarna het criterium verduidelijkt: beoordeel ook het nut buiten de
testdienst. Mijn eis om `Field(repr=False)` te verwijderen was daardoor onjuist.

### R1 — Verwijder de overbodige tracebacklagen

R1 is opgelost door alleen de testfixture te vereenvoudigen:
`backend/tests/test_seed_integration.py` gebruikt weer gewone strings in de
fixture, `_counts` en de test, zonder SecretStr-import of -conversies.
`compose.yaml` behoudt `PYTEST_ADDOPTS: --tb=short`. Deze laag voorkomt dat
pytest wachtwoordargumenten in psycopg-frames toont, ook bij verbindingsfouten.

`Settings.database_url` behoudt `Field(repr=False)`: deze laag heeft buiten de
testdienst een eigen bijdrage. De database-URL ontbreekt in de representatie
van productie-instellingen en daarmee in logs of foutmeldingen die die
representatie gebruiken. Een eigen proef controleert `repr(settings)`,
`str(settings)` en `str(RuntimeError(settings))`; de URL-waarde zelf blijft
beschikbaar voor databasegebruik. Dit is geen afscherming van expliciete
veldtoegang of serialisatie. `AuthSettings.api_key: SecretStr` blijft eveneens
ongewijzigd.

De uiteindelijke oplossing heeft dus twee verschillende verantwoordelijkheden:
geen frameargumenten in pytest en geen database-URL in de Settings-representatie.
De extra SecretStr-laag binnen de integratietest vervalt. Geen overige
bevindingen op correctheid, consistentie, volledigheid, DRY, YAGNI of KISS.

### Eigen uitvoeringsbewijs vóór R1-herstel

Historisch bewijs op `997e4d4`, vóór de hierboven beschreven correctie.
Commando: `python3 artifacts/codex-auditherstel-probes.py`, exit 0.
Het script voert `docker compose run --rm --no-deps -T test` uit; `--no-deps`
voorkomt wijzigingen aan de bestaande databasecontainer. Voor de verbindingsfout
zet een tijdelijke Compose-override alleen de test-URL op db-poort 5433. Het
wachtwoord wordt via Compose-interpolatie doorgegeven. Voor de tegenproef komt
`-e PYTEST_ADDOPTS=` erbij. Ruwe stdout/stderr blijft uitsluitend in geheugen;
alleen tellingen, foutmarkers en toestandsmetadata worden bewaard in
`artifacts/codex-auditherstel-probes.json`.

| Eigen proef | Exit | Waarneming |
|---|---|---|
| Bestaande fixture, verbinding geweigerd, `--tb=short` | 1 | 0 treffers op alle vier actuele geheimen; geen conninfo-/kwargs-argumenten |
| Dezelfde fout, zonder `--tb=short` | 1 | 4 treffers op het testwachtwoord, 0 op de andere geheimen; conninfo-/kwargs-argumenten aanwezig |
| `_counts`, ontbrekende tabel, huidige lagen | 1 | Juiste foutmarker; 0 geheimtreffers |
| `Runtime.__init__`, geïnjecteerde RuntimeError, huidige lagen | 1 | Juiste foutmarker; 0 geheimtreffers |
| Dezelfde twee foutinjecties, SecretStr en repr=False samen verwijderd | elk 1 | Beide juiste foutmarkers; beide 0 geheimtreffers |
| Ongewijzigde integratietest | 0 | Geslaagd; 0 geheimtreffers |

De aangepaste bronbestanden bestaan alleen in de wegwerpcontainers. Het script
herlaadt gewijzigde modules vóór pytest; de foutmarkers controleren dat de
injecties daadwerkelijk geraakt zijn. Een eerdere runtime-injectiepoging raakte
de al geladen module niet (test exit 0) en telt niet als foutproef. Geen ruwe
proefuitvoer opgeslagen en geen geheimen getoond. Tijdelijke override verwijderd.

Overige controles:

- `docker compose build test`: exit 0; alleen de testimage gebouwd, log
  `artifacts/codex-auditherstel-build.log`.
- `sh scripts/check.sh` op `997e4d4`: exit 0, `LAAG 1 GESLAAGD`; log
  `artifacts/codex-auditherstel-check.log`.
- `python3 artifacts/codex-r1-links.py`: exit 0, 229 lokale links en ankers
  gecontroleerd vóór toevoeging van deze review, 0 fouten; log
  `artifacts/codex-auditherstel-links.log`. Archiefverwijzingen vanuit architectuur,
  changelog en todo kloppen. De historische fase-1-todo is vergeleken met
  `63323d5`: alleen checkboxnotatie, bijlagekoppen, linkdoelen en de expliciete
  aanduiding van de destijds open DBeaver-proef verschillen; log
  `artifacts/codex-auditherstel-archief.log`.
- Linkcontrole na toevoeging van review en todostatus: exit 0, 230 lokale links
  en ankers, 0 fouten; `artifacts/codex-auditherstel-links-final.log`.
  `git diff --check`: exit 0.
- De fase-1-todo bevat compacte statusregels en bewijsverwijzingen; het fase-2-verslag
  bevat uitsluitend de lege startmelding en archiefverwijzing. Fase 2 niet gestart.
- Exacte bytescan van 577 bestanden onder `artifacts/`: 0 bestanden met een van de
  vier actuele geheimen; `artifacts/codex-auditherstel-scan.json` bevat meettijdstip
  en tellingen. Geen geheime waarden opgeslagen in het bewijs.
- `aimm-dev` vóór/na: dezelfde volledige container-ID's, images, starttijden,
  mounts en poortbindings voor db, api en web; alle drie healthy. `.env` bytegelijk
  op SHA-256. Vergelijkingsresultaat staat in het proef-JSON. Alleen de aparte
  testdatabase is door de bestaande integratiefixture gebruikt en opnieuw ingericht.
- `gh run view 41312687659 --json headSha,status,conclusion,url`: exit 0,
  exact `997e4d440e52ce928f1ac3b3cfce8dd9d282b9f4`, `completed/success`;
  [branch-CI](https://github.com/efhsg/aimm/actions/runs/41312687659),
  `artifacts/codex-auditherstel-ci.json`.

### Uitvoering R1-herstel

- `docker compose build test`: exit 0; `artifacts/auditherstel-r1-build.log`.
- `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`;
  `artifacts/auditherstel-r1-check.log`.
- Lokale Markdown-linkcontrole: exit 0, 230 links en ankers, 0 fouten;
  `artifacts/auditherstel-r1-links.log`. `git diff --check`: exit 0.
- `python3 artifacts/auditherstel-r1-probes.py`: exit 0. Het script gebruikt
  `docker compose run --rm --no-deps -T test`, met uitsluitend voor de lekproef
  een tijdelijke Compose-override naar gesloten db-poort 5433. Ruwe uitvoer wordt
  uitsluitend in geheugen op de vier actuele geheimen gescand. Bewijs:
  `artifacts/auditherstel-r1-probes.json`.

| Herhaalde proef | Exit | Uitkomst |
|---|---|---|
| Falende integratiefixture met `--tb=short` | 1 | 0 treffers op alle vier geheimen |
| Dezelfde fout zonder `--tb=short` | 1 | 4 treffers op het testwachtwoord; 0 op overige geheimen |
| Productie-Settings: repr, str en exceptionrepresentatie | 0 | Geen database-URL in representaties; veldwaarde ongewijzigd; 0 geheimtreffers |
| Ongewijzigde integratietest | 0 | `1 passed`; 0 geheimtreffers |

Geen geheimen getoond of opgeslagen; alleen tellingen en foutmarkers bewaard.
Tijdelijke override verwijderd. De bestaande db-, api- en webcontainers van
`aimm-dev` zijn vóór/na gelijk op ID, image, starttijd, mounts en poortbindings;
alle drie healthy. `.env` bytegelijk op SHA-256. Alleen de aparte testdatabase
is door de bestaande integratiefixture opnieuw ingericht.

Er is geen nieuwe test toegevoegd: de bestaande integratietest en gerichte
lekproef dekken deze vereenvoudiging. Geen nieuwe volledige verify-run; deze
opdracht vraagt laag 1, integratietest en lekproef en verbiedt de merge.
Fase 2 blijft ongewijzigd en niet gestart. De review is bijgewerkt in dezelfde
FIX-commit als het herstel. De branch wordt gepusht; geen merge of
branchverwijdering. Het opleverantwoord vermeldt de gecontroleerde pushstatus.
De gevraagde vergelijking met `997e4d4` staat in
`artifacts/auditherstel-r1.diff`, gegenereerd met
`git diff 997e4d4..HEAD -- backend compose.yaml` na de herstelcommit.

### Onafhankelijke review en mergeopdracht

Erwin bevestigt op 1 november 2026: **review van `528a6b1` door Claude: PASS**.
Dit is door de gebruiker aangeleverd reviewbewijs; de onderliggende reviewtekst
is niet in deze run gelezen. Daarmee is ook het R1-herstel door de andere agent
beoordeeld. Codex heeft de herstelbranch niet zelfstandig als onafhankelijke
reviewer van zijn eigen wijziging opgevoerd.

Branch-CI op exact `528a6b1f26999ba383580f2bbae544754fad9e34` gecontroleerd met
`gh run view 41314241760 --json headSha,status,conclusion,url`: exit 0,
`completed/success`; [Controle](https://github.com/efhsg/aimm/actions/runs/41314241760).
De bestaande volledige verify op de voorafgaande code staat hierboven beschreven;
R1 wijzigt uitsluitend de integratietest, waarvoor laag 1, de integratietest en
lekproef opnieuw groen zijn uitgevoerd.

Erwin geeft nu expliciet opdracht tot merge met `--no-ff`, laag 1 op main,
push, controle van main-CI en verwijdering van de herstelbranch lokaal en op
origin. Dit vervangt het eerdere mergeverbod voor het R1-herstel.
Deze reviewvastlegging wordt eerst afzonderlijk gecommit en gepusht; vóór merge
wordt ook de CI van die nieuwe branchtip gecontroleerd. Het opleverantwoord en
de logs onder `artifacts/auditherstel-merge-*` leggen de daarna waargenomen
merge-, controle-, push- en opruimstatus vast.

## Bijlage — Historische fase-1-takenlijst

Overgenomen uit `63323d5:project/aimm_todo.md`; inhoud en historische status
blijven bewijs van die stand. Checkboxmarkeringen zijn gewone opsommingen
geworden; verwijzingen en bijlagekoppen zijn aangepast aan dit archief.
De DBeaver-proef stond destijds nog open en is later door Erwin bevestigd.

Acceptatie: F1.1–F1.5 in het plan van aanpak.

### Bijlage Stap 0 — Startcontrole

- PromptManager-runner op Node 26.13.0 (Erwin, 30 okt; pins in `docker/yii/Dockerfile`, `pma_npm` en `pma_docs` gecontroleerd).
- Versie- en toolkeuzes vastgelegd in het [implementatieplan](aimm_implementation_plan.md#2-vastgelegde-keuzes).
- Laag 1 in de runner geverifieerd (Erwin, 30 okt, `pma_queue` als `appuser`): Node 26.13.0, uv 0.13.6, Python 3.15.2 uit `/opt/uv` zonder download; ruff, mypy strict en pytest geslaagd; pnpm 12.16.1 installeert TypeScript; AIMM leesbaar op `/projects/aim/aimm`.
- `worktree.useRelativePaths=true` gezet; `.git/config` toont ook `extensions.relativeWorktrees` (30 okt).
- PromptManager-project voor AIMM aangemaakt (Erwin, 30 okt): stack `static`, root `/projects/aim/aimm`, uitgesloten mappen `.venv`, `node_modules`, `.next`, `artifacts`.
- Testworktree via PromptManager (Erwin, 30 okt; geen worktree-resten in `.git`): `.git` bevat een relatief pad, `git status` werkt op de host en in de runner, `worktree list` toont niets als prunable; daarna verwijderen.
- Git-binding gecontroleerd (Erwin, 30 okt, `gh`): `/opt/dev/aim/aimm` is een werkmap op `main`, gekoppeld aan private `efhsg/aimm` met ADMIN-recht; SSH-toegang werkt; Git 2.53.
- Webpoort 8504 vrij (Erwin, 30 okt; alleen 8503 in gebruik door `pma_nginx`).
- TypeScript 6.0.x gekozen: TypeScript 7.0.2 breekt typescript-eslint en openapi-typescript (30 okt getest); zie implementatieplan, hoofdstuk 2.
- Exacte patchversies kiezen. Gekozen bij stap 1a ([verslag](#fase-1a--skelet)); Next.js (nu 16.4.3) gaat mee in het gewone dependencyonderhoud, zie stap 1b.

### Bijlage Stap 1a — Skelet

- Minimale backend- en frontendstructuur; tooling-stages; packages en lockfiles daarmee genereren. Structuur en lockfiles gereed (runner, zelfde versies als de tooling-stages); tooling-images gebouwd, toolversies en beide lockfiles actueel in `verify-1a.sh` stap 2–7 (Claude via de agent-Engine, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](#laag-2-in-de-runner-31-oktober)).
- ruff, mypy strict, import-linter, `tsc` strict, ESLint en pytest inrichten volgens de ontwikkelstandaard (Claude, 30 okt; [verslag](#fase-1a--skelet)).
- Compose met `db`, `api`, `web`, `migrate`, zonder vaste projectnaam of poort; configuratievoorbeelden, secretscheiding, volumes en healthchecks. `verify-1a.sh` stap 8–20: healthchecks, alleen `web` op 127.0.0.1, UID's, volume na `down`/`up` (Claude, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](#laag-2-in-de-runner-31-oktober)).
- Setupcommando dat per worktree een ontbrekende `.env` aanmaakt (eigen `COMPOSE_PROJECT_NAME`, poort, hostnaam `aimm-<suffix>.localhost`, vanaf 1b ook de sleutel); een bestaande `.env` blijft ongemoeid. `docker/setup-env.sh`, getest in een wegwerprepository (Claude, 30 okt; [verslag](#fase-1a--skelet)). Poortcontrole via een probecontainer op de Docker Engine in plaats van `ss`, in de runner getest met bezette en vrije poorten (Claude, 31 okt; [verslag](#laag-2-in-de-runner-31-oktober)).
- SQLAlchemy Data Mapper, Alembic, eerste Securities-migratie en seed; leesroutes volgens het [eerste gebruikscontract](aimm_implementation_plan.md#eerste-gebruikscontract). Migratie, seed en lijst-/detailroute via `web` in `verify-1a.sh` stap 10–12 en 16 (Claude, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](#laag-2-in-de-runner-31-oktober)).
- Read-only Next.js-pagina met laad-, leeg- en foutstatus. Laadstatus via `web` (`verify-1a.sh` stap 16); aandeel met fictief-label, foutstatus bij gestopte `api` en herstel via "Opnieuw proberen" in Chromium met Playwright in het stacknetwerk (Claude, 31 okt; log en screenshots `artifacts/browser-1a-20261031T155448Z*`; [verslag](#browsercontrole-31-oktober)). De lege status is naar 1b verschoven.
- README met hostcommando's; commandosectie in [AGENTS.md](../AGENTS.md) vervangen door geteste commando's (Claude, 30 okt; hostcommando's zelf nog niet uitgevoerd, zie volgende taak; [verslag](#fase-1a--skelet)).
- Bouwen en starten; migratie twee keer, persistentie na `down`/`up` en readiness bij database-uitval controleren. Eén commando: `sh scripts/verify-1a.sh` (log in `artifacts/`); `db` gebruikt de officiële image als UID 999. Exit 0 in de runner via de agent-Engine op commit `647a432` (Claude, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](#laag-2-in-de-runner-31-oktober)).
- Beide agents volgen de leesroute en draaien laag 1 zelf; tijdelijke verboden import en typefout laten de controles falen. Claude gedaan (30 okt; [verslag](#fase-1a--skelet)) en bij de eerste dependency-update herhaald (31 okt; log `artifacts/faalcontrole-20261031T163254Z.log`; [verslag](#dependencyonderhoud-31-oktober)). Codex herhaald op `dd29316` (31 okt; [verslag](#agentcontrole-codex-herhaald-31-oktober)):
  - `sh scripts/check.sh` vóór de foutproeven: exit 0, `LAAG 1 GESLAAGD`; log `artifacts/agentcontrole-codex-check-before-20261031T191135Z.log`.
  - Tijdelijk `import aimm.securities.adapters.postgres` in `application/use_cases.py`: `(cd backend && uv run --locked lint-imports)` exit 1 (twee gebroken contracten); tijdelijk `int = "geen getal"` in `securities/contracts.py`: `(cd backend && uv run --locked mypy)` exit 1 (`[assignment]`); tijdelijk `number = "geen getal"` in `src/lib/api-client.ts`: `(cd frontend && pnpm exec tsc --noEmit)` exit 2 (`TS2322`). Log met alle commando's, fouten en byte-voor-byte-herstel: `artifacts/agentcontrole-codex-faalcontrole-20261031T191159Z.log`.
  - Na herstel `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`; `git diff --exit-code` en `git diff --cached --exit-code`: beide exit 0. Log `artifacts/agentcontrole-codex-check-after-20261031T191207Z.log` bevat ook `git status --porcelain=v1 --untracked-files=all`: uitsluitend het vooraf aanwezige, ongemoeid gelaten `?? .claude/settings.local.json`; gevolgde werkboom en index schoon.
  - `sh scripts/verify-1b.sh` zonder buildcache: exit 0, `ALLE CONTROLES GESLAAGD`; log `artifacts/verify-1b-20261031T191220Z.log`, commando-exitstatus ook in `artifacts/agentcontrole-codex-verify-console.log`.
- Compacte gedeelde leesroute toegevoegd: [AGENTS.md](../AGENTS.md) en [CLAUDE.md](../CLAUDE.md); documentverwijzingen gecontroleerd.

### Bijlage Stap 1b — Gebruiksketen

- Blokkerende bevindingen R1 (invoerverlies tijdens opslaan) en R2 (sleutelreflectie in validatiefouten) uit [Review 1b (Codex)](#review-1b-codex) herstellen en opnieuw laten beoordelen. Herstel `aeba8ee` / `1cd85be` onafhankelijk getoetst door Codex op `ac84f46`: beide PASS; ook R3 (`1b476c6`) PASS. Oorspronkelijke proeven, varianten en onderscheidende tegenproeven uitgevoerd; laag 1 vóór/na en `verify-1b.sh --cached` exit 0. [Herbeoordeling](#herbeoordeling-review-1b), logs `artifacts/herreview-*.log` en `artifacts/verify-1b-20261031T200001Z.log`.
- N1, N2 en N3 uit de [herbeoordeling](#herbeoordeling-review-1b) herstellen en opnieuw beoordelen. Fix `74d7799` onafhankelijk getoetst door Codex (31 okt): N1 PASS (ongeldige UTF-8 zonder toegang 401; unlock met vreemde/ontbrekende Origin 403), N2 PASS voor de gemelde routinggevallen (onbekende route/methode zonder toegang 401), N3 PASS (surrogaten 401/422, geen 500). Rechtstreeks en via web; geldige toegang behoudt 404/405/422, health en unlock werken. Laag 1 en `verify-1b.sh` zonder buildcache exit 0; stap 1b PASS binnen deze reviewscope. Webredirects bij afsluitende slash en overige grenzen expliciet vastgelegd in [Herbeoordeling 74d7799](#herbeoordeling-74d7799); logs `artifacts/review-74d7799-*.log` en `artifacts/verify-1b-20261031T211657Z.log`.
- Single-user sleutel, ontgrendelen/vergrendelen en authcontroles. `setup-env.sh` maakt de sleutel; zonder of met foute sleutel 401, cookie `HttpOnly`/`SameSite=Strict`/`Path=/api/v1`, vreemde origin 403, verkeerd mediatype 415, `no-store`, rotatie trekt sleutel en cookie in, geen geheimen in logs; applicatierol zonder superuser- of migratierechten en een aparte testdatabase (Claude, 31 okt; laag-1-tests en log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](#gebruiksketen-31-oktober)).
- `PATCH` en naamveld met opslaan; het teruggegeven object gebruiken zonder extra GET. Ongeldige invoer en onbekende ID via de rewrite getoetst; de smoketest bevestigt dat opslaan geen GET doet (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](#gebruiksketen-31-oktober)).
- TypeScript-typen vanuit OpenAPI met driftcontrole. `sh scripts/api-types.sh` (generatie) en `--check` (ook extra en ontbrekende bestanden falen), onderdeel van `scripts/check.sh` (Claude, 31 okt; log `artifacts/laag1-20261031T172251Z.log`; [verslag](#gebruiksketen-31-oktober)).
- Integratietest atomiciteit seed; één Playwright-smoketest in Chromium. `docker compose run --rm test` tegen `aimm_test`, met tegenproef (`artifacts/tegenproef-seed-20261031T170629Z.log`); `docker compose run --rm e2e` in het stacknetwerk (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](#gebruiksketen-31-oktober)).
- Lege status van de aandelenpagina in de browser aantonen (uit 1a verschoven), plus een duidelijke melding als de API onbereikbaar is (was "HTTP 500"). Chromium toont "Er zijn nog geen aandelen" en "Aandelen laden mislukt: De API is niet bereikbaar.", daarna herstel (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`, screenshots `artifacts/verify-1b-20261031T172405Z-leeg.png` en `-onbereikbaar.png`; [verslag](#gebruiksketen-31-oktober)).
- Lichte GitHub Actions-pushcontrole en een geslaagde run. Workflow `.github/workflows/check.yml` (`sh scripts/check.sh`) op `main`; workflow "Controle" geslaagd bij de push van `145e972` (run 41224946674, 41 s), `974a00b` (41227866742, 47 s) en `82acc87` (41228311702, 51 s) (Erwin, 31 okt, `gh run list -R efhsg/aimm -L 3`; [verslag](#ci-run-op-github-31-oktober)).
- Dependencyonderhoud zonder gegevensverlies. `electron-to-chromium` 1.5.467 → 1.5.468 via `pnpm update` (transitief onder `next`; backend en directe frontend-dependencies waren al actueel binnen hun lijnen); alleen de lockfile gewijzigd, `web` herbouwd en vervangen, nieuwe versie actief, seedrecord en `db`-container behouden; daarna laag 1 en `verify-1a.sh` groen (Claude, 31 okt; logs `artifacts/deps-1b-20261031T163442Z.log`, `artifacts/laag1-20261031T163655Z.log`, `artifacts/verify-1a-20261031T163721Z.log`; [verslag](#dependencyonderhoud-31-oktober)).
- Gebouwde start zonder bronmounts; schone installatie met nieuwe volumes. Alle images zonder buildcache gebouwd terwijl geen database of API draaide, `api` en `web` zonder mounts, rewrite werkt, nieuw volume (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](#gebruiksketen-31-oktober)).
- Next.js actueel vóór fase 2: `pnpm view next dist-tags` op 1 november 2026, exit 0, geeft `latest: 16.4.3`; gelijk aan de exacte pin `dependencies.next` in `frontend/package.json`. Geen dependencywijziging nodig; [bewijs](#afsluiting-fase-1).
- Opleverdoorloop uit het implementatieplan uitvoeren; README en één compact verslag met resultaten en open controles. Ontgrendelen, lezen, hernoemen, onafhankelijk lezen, opnieuw seeden, containers vervangen en opnieuw controleren in één doorloop (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](#gebruiksketen-31-oktober)).

### Bijlage Auditherstel (branch `fix/audit-1`)

- M2: `.githooks/pre-commit` weigert commits op `main` met wijzigingen buiten `*.md`; activering en regel in [AGENTS.md](../AGENTS.md). Tien gevallen in een wegwerprepository zoals verwacht (Claude, 31 okt; log `artifacts/hook-pre-commit-20261031T222835Z.log`; [verslag](#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- M3 / F1.1: zelfstandigheid aantonen. Verse clone van `origin/main` (`a093993`) naar `/projects/aim/aimm-f11`; `sh scripts/verify-1b.sh` zonder buildcache met Compose-project `aimm-f11` exit 0; `docker inspect`: alleen eigen netwerk, volume en `db-init.sh` (ro), geen PromptManager-mount, -netwerk of -credential; clone, stack, volume en images opgeruimd (Claude, 31 okt; logs `artifacts/f11-*`, `artifacts/f11-verify-1b-20261031T223242Z.log`; [verslag](#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)). Grens: uitgevoerd op de agent-Engine, niet op een host zonder PromptManager. De projectnaam uit `setup-env.sh` bleef na dit bewijs onveilig bij een clone in een map `aimm`; zie het aanvullende herstel hieronder.
- M5: README: dependencywijzigingen via de runner; tooling-images alleen voor de alleen-lezende lockfilecontrole. Schrijven vanuit de tooling-images faalt op de agent-Engine; de README-lockfilecontroles exit 0 (Claude, 31 okt; logs `artifacts/m5-*`; [verslag](#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- L6: techstack en implementatieplan: CI draait `sh scripts/check.sh`; hoofdstuk 7 verwijst naar OpenAPI; herhaalde modulegrenzen geschrapt (Claude, 31 okt; links gecontroleerd; [verslag](#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- `sh scripts/check.sh` en `sh scripts/verify-1b.sh` (zonder buildcache) op de branch: beide exit 0 (Claude, 31 okt; logs `artifacts/laag1-audit1-20261031T223106Z.log`, `artifacts/verify-1b-20261031T223956Z.log`; [verslag](#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- Verificatiedeel van het risico uit M3 hersteld (`8bc3f15`): `verify-1b.sh` draait in een eigen wegwerpproject `aimm-verify-<utc>-<hex>` met geclaimde naam en poort en ruimt dat bij elke afloop op; `setup-env.sh` leidt de projectnaam af van de mapnaam. Overlevingsproef: een draaiende `aimm-dev` met gewijzigde naam bleef tijdens een schone `verify-1b.sh` (exit 0) healthy en ongewijzigd (containers, volume, `.env`, data; `diff` exit 0). Ook afbreken, gelijktijdige runs en `setup-env.sh` per mapnaam getoetst; `sh scripts/check.sh` exit 0 (Claude, 1 nov; logs `artifacts/overleving-20261101T000133Z.log`, `artifacts/verify-1b-20261101T000139Z.log`, `artifacts/laag1-audit1b-20261101T000104Z.log`; [verslag](#herstel-verify-1b-in-een-wegwerpproject-claude-1-november)).
- Resterend FAIL-punt projectnaam uit M3 herstellen: nieuwe `.env` altijd `aimm-<mapnaam>-<4 hex van SHA-256 van het absolute pad>`, nooit `aimm-dev`; bestaande `.env` behouden. Twee verse clones op `cb95465` in een map `aimm` kregen `aimm-aimm-15aa` en `aimm-aimm-119e`; bestaande main-`.env` bytegelijk. README-wachtwoorddiagnose, setupcommentaar en M3-status gecorrigeerd; `sh scripts/check.sh` en `sh scripts/verify-1b.sh` zonder buildcache beide exit 0 (Codex, 1 nov; logs `artifacts/setup-env-clone-{commit,projectnaam}-20261101.log`, `artifacts/laag1-audit1-projectnaam-20261101.log`, `artifacts/verify-1b-20261101T004353Z.log`; [verslag](#herstel-projectnaam-codex-1-november)).
- R1 uit de Codex-review hersteld (`5d069af`): claimcontainers gaan met hun anonieme volumes weg, ook na een afgewezen poortprobe; de eindcontrole toetst de vastgelegde volume-ID's. Schone `sh scripts/verify-1b.sh` exit 0 met 8600 bezet: alle drie claimvolumes daarna weg, `aimm-dev` ongewijzigd (`diff` exit 0); `sh scripts/check.sh` exit 0 (Claude, 1 nov; logs `artifacts/verify-1b-20261101T013530Z.log`, `artifacts/r1-claude-20261101T013520Z-*`; [verslag](#herstel-r1-claude)). Review van de naamfix (`cb95465`, `9457adf`) door Claude: PASS ([verslag](#review-naamfix-claude)).
- CI op branch-head `efa32f1` geslaagd ([run](https://github.com/efhsg/aimm/actions/runs/41263298673)); review door Codex met PASS op het R1-herstel ([verslag](#review-herstel-r1-codex)). Daarna `fix/audit-1` met `--no-ff` gemerged als `421f51d`; `sh scripts/check.sh` op main exit 0 en main gepusht (Codex, 1 nov; [afronding](#afronding-auditherstel-en-documentatie-codex)).

### Bijlage Verify met buildcache (branch `fix/verify-buildcache`)

- `verify-1b.sh` bouwt standaard met buildcache; `--no-cache` voor de schone proef. Het wegwerpproject ruimt zijn eigen images op zoals voorheen (Claude, 1 nov; [verslag](#verify-met-buildcache-claude-1-november)).
- Eenmalig ongebruikte images en buildcache op de agent-Engine opgeruimd; `aimm-dev` en zijn volume ongemoeid. Buildcache 9,825 GB → 0 B (Claude, 1 nov; log `artifacts/schijf-buildcache-20261101T022322Z.log`; [verslag](#verify-met-buildcache-claude-1-november)).
- Geen groei aangetoond: na twee opeenvolgende verify-runs (beide exit 0) is `docker system df` gelijk: 7 images, 7,119 GB; buildcache 55 records, 6,536 GB; 17 volumes. `sh scripts/check.sh` exit 0 (Claude, 1 nov; logs `artifacts/schijf-buildcache-runs-20261101T022348Z.log`, `artifacts/verify-1b-20261101T02{2348,3055}Z.log`, `artifacts/laag1-buildcache-20261101T022243Z.log`; [verslag](#verify-met-buildcache-claude-1-november)).
- CI groen op de branch: workflow "Controle" op `afd5173` geslaagd ([run 41265870379](https://github.com/efhsg/aimm/actions/runs/41265870379); Claude, 1 nov, `gh run view`).
- Review door Codex: PASS op `3b78fe9`; schone proef en twee standaardruns exit 0, geen groei of dangling images, cleanup volledig, `aimm-dev` ongewijzigd en healthy; ShellCheck `-S warning` en laag 1 groen ([verslag](#review-verify-met-buildcache-codex)).
- Reviewcommit `965cd89` gepusht en branch-CI groen ([run](https://github.com/efhsg/aimm/actions/runs/41267792651)); merge met `--no-ff` als `225bbd6`, laag 1 op main exit 0, gepusht en main-CI groen ([run](https://github.com/efhsg/aimm/actions/runs/41267975501)). Daarna `docker volume prune -f` op de agent-Engine exit 0: 17 → 1 volume, `aimm-dev_db-data` behouden en `aimm-dev` ongewijzigd healthy ([verslag](#afronding-buildcache-review-en-volumeprune-codex)).

- **Acceptatie fase 1 behaald (1 november 2026):** F1.1–F1.5 aangetoond; beoordeling en bewijs per punt in [Afsluiting fase 1](#afsluiting-fase-1). De fictieve aandelenpagina werkt via de beveiligde API en
database; de agents controleren hun eigen code; installatie en gegevensbehoud
zijn aangetoond. Back-up, HTTPS-ingang, worker, financiële analyse en
CLI-integraties horen niet bij fase 1.

### Bijlage Database vanaf de host (branch `feat/db-hostpoort`)

- `db` publiceert alleen op `127.0.0.1:${AIMM_DB_PORT}`; `setup-env.sh` kiest een vrij poortpaar (db = web + 10000) en vult in een bestaande `.env` alleen een ontbrekende `AIMM_DB_PORT` aan; `.env.example`, README ("Database vanaf de host") en implementatieplan hoofdstuk 5 bijgewerkt. Tien setupgevallen in een wegwerprepository zoals verwacht (Claude, 1 nov; log `artifacts/setup-env-dbpoort-20261101T121116Z.log`; [verslag](#database-vanaf-de-host-claude-1-november)).
- `verify-1b.sh` claimt ook de databasepoort en eist dat alleen `web` en `db` publiceren, beide uitsluitend op 127.0.0.1; opruimen volledig. Run exit 0, tegenproef met `db` op 127.0.0.2 exit 1 in stap 15 (Claude, 1 nov; logs `artifacts/verify-1b-20261101T121139Z.log`, `artifacts/verify-1b-20261101T121439Z.log`; [verslag](#database-vanaf-de-host-claude-1-november)).
- `aimm-dev` omgezet: `AIMM_DB_PORT=18504` via `setup-env.sh`, alleen `db` opnieuw aangemaakt, volume en seedrecord behouden; `psql` via `127.0.0.1:18504` verbindt als `aimm` en `aimm_app` (Claude, 1 nov; log `artifacts/aimm-dev-dbpoort-20261101T121557Z.log`; [verslag](#database-vanaf-de-host-claude-1-november)).
- `sh scripts/check.sh` exit 0 en branch-CI groen op `15cbf56` ([run 41305686149](https://github.com/efhsg/aimm/actions/runs/41305686149)); log `artifacts/laag1-dbpoort-20261101T121127Z.log`.
- (Destijds open) DBeaver op de host verbindt met `127.0.0.1:18504` (Erwin; de runner bereikt `127.0.0.1` van de host niet).
- Review door Codex met PASS op `8c298e0`; eigen setup-, Compose-, laag-1- en verify-proeven geslaagd, `aimm-dev` ongewijzigd en healthy ([Review db-hostpoort](#review-db-hostpoort-codex)).
