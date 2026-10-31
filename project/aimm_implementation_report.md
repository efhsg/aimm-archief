# AIMM — Implementatieverslag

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

Commando's uit [AGENTS.md](../AGENTS.md#commandos), vanuit de worktree-root.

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

Laag 2 draait de agent met `sh scripts/verify-1a.sh` (zie de [README](../README.md#verificatie-stap-1a-in-één-commando));
het log in `artifacts/` legt versies, commit, commando's, exitstatus en uitvoer vast.
Stap 16 controleert de HTML-schil en de API via de rewrite vanuit het stacknetwerk; de
weergave in Chromium staat bij de [browsercontrole](#browsercontrole-31-oktober).

| Controle (implementatieplan, hoofdstuk 9) | Status |
|---|---|
| Tooling-images en app-images bouwen | Geslaagd (31 okt, uit buildcache); zonder cache open tot 1b |
| Migraties: lege database naar head; tweede run zonder wijziging | Geslaagd (31 okt) |
| Seed: tweede run geeft hetzelfde id | Geslaagd (31 okt) |
| Pagina en API via `web`: HTML-schil, lijst en detail met het seed-id | Geslaagd (31 okt) |
| Browser toont het aandeel met fictief-label | Geslaagd (31 okt, Playwright in het stacknetwerk); ook foutstatus en herstel. Lege status naar 1b |
| Poorten en gebruikers: alleen `web` op 127.0.0.1; `api`/`web` UID 1000, `db` UID 999 | Geslaagd (31 okt) |
| Persistentie: record blijft na `down`/`up` | Geslaagd (31 okt) |
| Gereedheid: databaseuitval maakt readiness negatief, herstel positief | Geslaagd (31 okt) |
| Zelfstandigheid: start zonder PromptManager, host-Python, -Node of -database | Gedeeltelijk: alle processen in containers op een eigen Compose-project; start zonder PromptManager op de host niet getoetst |
| Agentworkflow: Codex volgt `AGENTS.md` en draait laag 1 zelf | Niet geverifieerd: de eerste dependency-update (31 okt) is door Claude uitgevoerd, niet door Codex; volgt bij de eerste echte Codex-run |
| Testdatabase apart (migraties) | Open: 1a heeft nog geen integratietest of testdatabase; volgt met de seedtest in 1b |
| Next.js actueel vóór fase 2, via het gewone dependencyonderhoud | Open; op 31 okt is 16.4.3 de `latest` op npm |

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
