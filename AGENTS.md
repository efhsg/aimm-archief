# AIMM — Leesroute en agentcontract

Geldt voor Claude, Codex en menselijke ontwikkelaars. Dit bestand claimt geen
werkende software; controleer de actuele bestanden.

## Begin bij de opdracht

Volg de actuele gebruikersopdracht. [project/aimm_todo.md](project/aimm_todo.md) is
de enige afvinkbare voortgangslijst; pak geen volgende fase op zonder opdracht.
Fasen en acceptatie staan in het [plan van aanpak](project/aimm_plan_van_aanpak.md),
de inrichting van fase 1 in het [implementatieplan](project/aimm_implementation_plan.md).

## Lees gericht

| Werk | Leidende bron |
|---|---|
| Docker, configuratie, installatie, uitvoering | Implementatieplan, hoofdstukken 3, 5 en 8 |
| Eerste aandelenpagina en API | Implementatieplan, hoofdstukken 6 en 7 |
| Backendcode, database en modulegrenzen | [Ontwikkelstandaard](project/aimm_development_standards.md), hoofdstukken 1–3 |
| Frontendcode en tests | Ontwikkelstandaard, hoofdstuk 4; implementatieplan, hoofdstuk 4 |
| Versies en toolkeuzes | Implementatieplan, hoofdstuk 2 |
| AI-uitvoering en chat | [Chatontwerp](project/aimm_chat_architecture.md): begin bij CLI-proef en Minimale eerste uitvoering |
| Editor, zoeken, back-up of technologiekeuze | [Techstack](project/aimm_techstack.md), alleen het betrokken onderwerp |
| Bedrijfsdata laden en actualiseren | [MVP](project/aimm_mvp.md): Lokale bedrijfsdata als analysebron; techstack: FMP-import en lokale opslag |
| Financiële functionaliteit | MVP: actuele scope en methodebesluit |

Lees bij codewijzigingen ook de bestaande code en de modulesectie in
[ARCHITECTURE.md](ARCHITECTURE.md). Definitie en changelog zijn geen standaard leeswerk.
Bij tegenstrijdigheid geldt de documenteigenaar uit het implementatieplan,
hoofdstuk 1; leg een onopgelost conflict voor.

## Uitvoeren

- Jij werkt in de PromptManager-runner en voert laag 1 en laag 2 zelf uit. Docker
  is beschikbaar: `DOCKER_HOST` wijst naar de agent-Engine. Gebruik voor builds,
  starten, migraties, integratietests, Playwright en controles de commando's uit de
  [README](README.md); fase 1 (1a en 1b) verifieer je met `sh scripts/verify-1b.sh`
  (`--cached` voor een snelle run) en het log in `artifacts/`. Grenzen en
  netwerk: [uitvoeringscontract](project/aimm_implementation_plan.md#3-uitvoeringscontract).
- `/tmp` is `noexec`: maak omgevingen, builds en tijdelijke bestanden in de worktree
  of onder `$HOME`.
- Bouw alleen wat de taak vraagt. Volg het Securities-patroon; geen generiek
  framework, geen lege modules.
- Wijzig afspraken bij hun eigenaar; kopieer geen regels naar andere documenten.

## Commando's

Laag 1, getest in de runner bij stap 1a en 1b (uv 0.13.6, Python 3.15.2, Node 26.13.0,
pnpm 12.16.1); CI draait `sh scripts/check.sh`. Controles wijzigen geen code of lockfiles; formatteren en genereren
zijn aparte handelingen. Laag-2-commando's (Docker/Compose) staan in de [README](README.md).

| Handeling | Commando (vanuit de worktree-root) |
|---|---|
| Backend-dependencies | `cd backend && uv sync --locked` |
| Backend-controles | `cd backend && uv run --locked ruff format --check . && uv run --locked ruff check . && uv run --locked mypy && uv run --locked lint-imports` |
| Backendtests (laag 1) | `cd backend && uv run --locked pytest -m "not integration"` |
| Frontend-dependencies | `cd frontend && pnpm install --frozen-lockfile` |
| Frontend-controles | `cd frontend && pnpm exec tsc --noEmit && pnpm exec eslint .` |
| API-typen, driftcontrole | `sh scripts/api-types.sh --check` (na beide installaties) |
| Laag 1 in één keer (ook CI) | `sh scripts/check.sh` |
| Formatteren | `cd backend && uv run --locked ruff format .` |
| API-typen genereren | `sh scripts/api-types.sh` (OpenAPI-export naar `frontend/src/generated/`) |

Een dependency toevoegen of bijwerken is een bewuste handeling (`uv add`,
`pnpm add`); controleer daarna de lockfilediff. Bewerk lockfiles nooit met de hand.
Het buildscriptbeleid van pnpm staat met reden in `frontend/pnpm-workspace.yaml`.

## Klaar (Definition of Done)

- De wijziging is minimaal en past bij de opdracht.
- Gewijzigde code: de laag-1-controles zijn groen; benodigde laag-2-controles
  zijn uitgevoerd of staan expliciet open.
- Alleen documentatie gewijzigd: links en verwijzingen gecontroleerd; geen testruns.
- Een nieuwe test alleen als die een relevante fout vangt die bestaande controles
  missen (ontwikkelstandaard, hoofdstuk 4).
- Todo bijgewerkt na aantoonbare uitvoering; bewijs en beperkingen in het
  implementatieverslag.

## Bewijs

Claim alleen wat je hebt waargenomen: commando, exitstatus en relevante output.
Een geschreven test, workflow of commando is geen geslaagde uitvoering. Resultaten
van Erwin tellen als bewijs wanneer versie, commando en uitkomst zijn vastgelegd.
Meld gestaged, gecommit en gepusht als afzonderlijk gecontroleerde toestanden.

## Commits

Prefix plus korte, gebiedende beschrijving (±70 tekens); de body legt zo nodig
uit waarom. Geen AI-attributie.

| Prefix | Wanneer |
|---|---|
| `ADD:` | Nieuwe functionaliteit |
| `CHG:` | Gewijzigd gedrag |
| `FIX:` | Bugfix |
| `DEL:` | Verwijderd |
| `TXT:` | Tekst in code of templates, geen functionele wijziging |
| `REFACTOR:` | Structuur gewijzigd, gedrag gelijk |
| `DOC:` | Alleen documentatie |
