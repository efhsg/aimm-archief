# AIMM — Implementatieverslag

Bewijs en beperkingen per fase. Taakstatus staat uitsluitend in de [todo](aimm_todo.md).

## Fase 1a — Skelet

**Getoetste versie laag 1:** code op commit `c8ceacc` (branch `main`, niet gepusht); de
vervolgwijziging van `compose.yaml` raakt geen code die laag 1 controleert.
**Uitvoerder laag 1:** Claude (Opus 5.5) in de PromptManager-runner, 30 oktober 2026.
**Laag 2:** nog niet uitgevoerd; Erwin draait `sh scripts/verify-1a.sh`, zie [Open controles](#open-controles).

### Versies

| Onderdeel | Versie |
|---|---|
| Runner | Python 3.15.2 (`/opt/uv`), uv 0.13.6, Node 26.13.0, pnpm 12.16.1 |
| Images (tags op 30 okt in de registry gecontroleerd) | `python:3.15.2-slim-trixie`, `ghcr.io/astral-sh/uv:0.13.6`, `node:26.13.0-trixie-slim`, `postgres:18.6-trixie` |
| Backend (`uv.lock`) | FastAPI 0.162.0, Starlette 1.10.0, Pydantic 2.14.2, SQLAlchemy 2.1.6, psycopg 3.3.6 (binary), Alembic 1.20.1, uvicorn 0.54.0 |
| Backend-dev | ruff 0.17.3, mypy 2.4.1, import-linter 2.15, pytest 9.2.0, httpx2 2.16.0 |
| Frontend (`pnpm-lock.yaml`) | Next.js 16.4.3, React 19.3.1, TypeScript 6.0.3, ESLint 9.39.5, eslint-config-next 16.4.3, @types/node 26.6.6 |

Keuzes binnen de lijnen van het plan:

- **Next.js 16.4.3** is in de opdracht vastgelegd, maar het [implementatieplan](aimm_implementation_plan.md#2-vastgelegde-keuzes)
  vraagt pinnen ná de security-release van 3 november 2026. Herpinnen na die release staat open.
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

Geen vervanging van laag 2; ze verkleinen alleen het risico vóór Erwins uitvoering.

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
  De runner heeft geen `ss`; de controle op bezette hostpoorten is daar niet getoetst.
- `compose.yaml` geparst met js-yaml (merges correct); `docker compose config` is niet uitgevoerd.
- `scripts/verify-1a.sh` (`sh -n` en een proefrun met nagebootste `docker` en `curl`):
  het goede pad doorloopt stap 0–20 met exit 0; een tweede migratie met `Running upgrade`
  stopt in stap 11 met exit 1 en voegt `docker compose ps -a` en `logs` aan het log toe.
  Dit toetst alleen de controlelogica, niet Docker zelf.

### Open controles

Uit te voeren door Erwin met `sh scripts/verify-1a.sh` (zie de [README](../README.md#verificatie-stap-1a-in-één-commando));
het log in `artifacts/` legt versies, commit, commando's, exitstatus en uitvoer vast.
Stap 16 controleert de HTML-schil en de API via de rewrite met `curl`; dat de browser het
aandeel en het fictief-label rendert, blijft een korte handmatige controle.

| Controle (implementatieplan, hoofdstuk 9) | Status |
|---|---|
| Tooling-images en app-images bouwen | Niet geverifieerd |
| Migraties: lege database naar head; tweede run zonder wijziging | Niet geverifieerd |
| Seed: tweede run geeft hetzelfde id | Niet geverifieerd |
| Pagina en API via `web`: HTML-schil, lijst en detail met het seed-id | Niet geverifieerd |
| Browser toont het aandeel met fictief-label | Niet geverifieerd (handmatig) |
| Poorten en gebruikers: alleen `web` op 127.0.0.1; `api`/`web` UID 1000, `db` UID 999 | Niet geverifieerd |
| Persistentie: record blijft na `down`/`up` | Niet geverifieerd |
| Gereedheid: databaseuitval maakt readiness negatief, herstel positief | Niet geverifieerd |
| Zelfstandigheid: start zonder PromptManager, host-Python, -Node of -database | Niet geverifieerd |
| Agentworkflow: Codex volgt `AGENTS.md` en draait laag 1 zelf | Niet geverifieerd (alleen Claude) |
| Testdatabase apart (migraties) | Open: 1a heeft nog geen integratietest of testdatabase; volgt met de seedtest in 1b |
| Next.js herpinnen na de security-release van 3 november | Open |
