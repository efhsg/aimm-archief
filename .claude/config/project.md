# Projectconfiguratie

Omgeving, leesroute en commando's voor AIMM. Afspraken zelf staan bij hun eigenaar
onder `project/`; dit bestand verwijst ernaar.

## Omgeving

- Agents werken in de PromptManager-runner en voeren laag 1 en laag 2 zelf uit.
  Docker is beschikbaar: `DOCKER_HOST` wijst naar de agent-Engine. Grenzen en netwerk:
  [uitvoeringscontract](../../project/aimm_implementation_plan.md#3-uitvoeringscontract).
- `/tmp` is `noexec`: maak omgevingen, builds en tijdelijke bestanden in de worktree
  of onder `$HOME`.
- `aimm-dev` (de instantie van de hoofdmap) is Erwins werkinstantie met echte data.
  Test er niet tegen; werk hem alleen bij na een merge, via `/merge-deploy`
  (dat draait `scripts/release.sh`).

## Leesroute

| Werk | Leidende bron |
|---|---|
| Docker, configuratie, installatie, uitvoering | Implementatieplan, hoofdstukken 3, 5 en 8 |
| Eerste aandelenpagina en API | Implementatieplan, hoofdstukken 6 en 7 |
| Backendcode, database en modulegrenzen | [Codestandaard](../rules/coding-standards.md) |
| Frontendcode en tests | [Codestandaard](../rules/coding-standards.md); [ui.md](../rules/ui.md); [testing.md](../rules/testing.md); implementatieplan, hoofdstuk 4 |
| Versies en toolkeuzes | Implementatieplan, hoofdstuk 2 |
| AI-uitvoering en chat | [Chatontwerp](../../project/aimm_chat_architecture.md): begin bij CLI-proef en Minimale eerste uitvoering |
| Editor, zoeken, back-up of technologiekeuze | [Techstack](../../project/aimm_techstack.md), alleen het betrokken onderwerp |
| Bedrijfsdata laden en actualiseren | [MVP](../../project/aimm_mvp.md): Lokale bedrijfsdata als analysebron; techstack: Leveranciersimport en lokale opslag |
| Financiële functionaliteit | MVP: actuele scope en methodebesluit; [specificatie kwaliteits- en prijsanalyse](../../project/price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md); [herontwerp kwaliteit en prijs](../../project/price_quality_analysis/herontwerp_kwaliteit_prijs.md) |

Het implementatieplan staat in
[project/aimm_implementation_plan.md](../../project/aimm_implementation_plan.md).
Lees bij codewijzigingen ook de bestaande code en de modulesectie in
[ARCHITECTURE.md](../../ARCHITECTURE.md). Definitie en changelog zijn geen standaard
leeswerk.

## Commando's

Laag 1 draait met `sh scripts/check.sh`, lokaal en in CI; dat script is de bron.
Voor een losse controle draai je de betreffende regel uit het script. Versies staan
in implementatieplan hoofdstuk 2. Controles wijzigen geen code of lockfiles;
formatteren en genereren zijn aparte handelingen. Laag-2-commando's (Docker/Compose)
staan in de [README](../../README.md).

| Handeling | Commando (vanuit de worktree-root) |
|---|---|
| Laag 1 (ook CI) | `sh scripts/check.sh` |
| Formatteren | `cd backend && uv run --locked ruff format .` |
| API-typen genereren | `sh scripts/api-types.sh` (OpenAPI-export naar `frontend/src/generated/`) |
| Gerichte integratietest | `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/<bestand>.py` (wist alleen de testdatabases) |
| Tekst uit een PDF | `docker compose run --rm -T --no-deps --entrypoint pdftotext test -layout - - < <bestand>.pdf` |
| Browserproef tegen de web-origin van deze worktree, ook de acceptatieomgeving | `docker compose --profile tools run --build --rm -T --no-deps e2e node --input-type=module - < <proef>.mjs` (Playwright, `E2E_BASE_URL`, `E2E_WEB_TARGET` en `AIMM_API_KEY` staan klaar; host-mapping zoals in `scripts/invoerbehoud.mjs`) |

Een dependency toevoegen of bijwerken is een bewuste handeling (`uv add`,
`pnpm add`); controleer daarna de lockfilediff. Bewerk lockfiles nooit met de hand.
Het buildscriptbeleid van pnpm staat met reden in `frontend/pnpm-workspace.yaml`.
