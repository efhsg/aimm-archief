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
| Bedrijfsdata laden en actualiseren | [MVP](project/aimm_mvp.md): Lokale bedrijfsdata als analysebron; techstack: Leveranciersimport en lokale opslag |
| Financiële functionaliteit | MVP: actuele scope en methodebesluit; [specificatie kwaliteits- en prijsanalyse](project/price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md); [herontwerp kwaliteit en prijs](project/price_quality_analysis/herontwerp_kwaliteit_prijs.md) |

Lees bij codewijzigingen ook de bestaande code en de modulesectie in
[ARCHITECTURE.md](ARCHITECTURE.md). Definitie en changelog zijn geen standaard leeswerk.
Bij tegenstrijdigheid geldt de documenteigenaar uit het implementatieplan,
hoofdstuk 1; leg een onopgelost conflict voor.

## Uitvoeren

- Agents werken in de PromptManager-runner en voeren laag 1 en laag 2 zelf uit. Docker
  is beschikbaar: `DOCKER_HOST` wijst naar de agent-Engine. Gebruik voor builds,
  starten, migraties, integratietests, Playwright en controles de commando's uit de
  [README](README.md); fase 1 (1a en 1b) verifieer je met `sh scripts/verify-1b.sh`
  (standaard met buildcache, `--no-cache` voor de schone proef) en het log in
  `artifacts/`. Grenzen en netwerk:
  [uitvoeringscontract](project/aimm_implementation_plan.md#3-uitvoeringscontract).
- `/tmp` is `noexec`: maak omgevingen, builds en tijdelijke bestanden in de worktree
  of onder `$HOME`.
- Code via een branch. Laag 1 groen per commit. Toets vóór de review zelf de
  randgevallen en het opruimen van je wijziging; de review is een controle, geen
  zoektocht. Vóór de merge naar `main`: `check.sh` en `verify-*.sh` groen in de worktree,
  en een onafhankelijke review met eindoordeel PASS: door de andere agent
  (Claude ↔ Codex), of door Erwins reviewer in claude.ai als Erwin dat aangeeft. Een
  bouwer reviewt nooit zijn eigen werk. Na een FAIL beoordeelt de reviewer alleen het
  herstel.
- Zoek bij een fout eerst de oorzaak en herstel die in één keer; stapel geen lagen op
  een symptoom.
- Breid `verify-1b.sh` niet uit buiten fase 1. Nieuwe controles krijgen een eigen,
  klein `scripts/verify-<stap>.sh`; deel alleen de wegwerpprojectlogica.
- Alleen documentatie: direct op `main`, na controle van links.
- `.githooks/pre-commit` weigert commits op `main` met wijzigingen buiten `*.md`;
  het afronden van een merge (`MERGE_HEAD`) blijft toegestaan. Activeer de hook
  eenmalig per clone met `git config core.hooksPath .githooks` (geldt dan ook voor
  alle worktrees); omzeil hem niet met `--no-verify`.
- Push alleen `main`. Branches van worktrees blijven lokaal en gaan nooit naar de
  remote; CI draait na de push op `main` (dezelfde `check.sh`).
- Code-branches alleen in een eigen worktree; de hoofdmap blijft op `main`. Eén
  schrijvende run per map. Maak, bekijk en verwijder worktrees met de PromptManager-tool
  (`worktree/create`, `worktree/list`, `worktree/remove`), nooit met `git worktree`; dan
  ziet Erwin ze in het Worktrees-paneel. Verwijderen lukt pas na de merge en bewaart
  `artifacts/` zelf. Ruim vóór het verwijderen in de worktree je eigen Compose-project
  op met `docker compose down --volumes --rmi all`, nooit in de hoofdmap; PromptManager
  doet dat nog niet.
- `aimm-dev` (de instantie van de hoofdmap) is Erwins werkinstantie met echte data.
  Test er niet tegen; werk hem alleen bij na een merge, met `sh scripts/deploy.sh`.
- Neem technische keuzes binnen de afgesproken richting zelf. Leg Erwin alleen
  echte keuzes voor: scope, risico of iets onomkeerbaars.
- Bouw alleen wat de taak vraagt. Volg het Securities-patroon; geen generiek
  framework, geen lege modules.
- Wijzig afspraken bij hun eigenaar; kopieer geen regels naar andere documenten.

## Commando's

Laag 1 draait met `sh scripts/check.sh`, lokaal en in CI; dat script is de bron.
Voor een losse controle draai je de betreffende regel uit het script. Versies staan
in implementatieplan hoofdstuk 2. Controles wijzigen geen code of lockfiles;
formatteren en genereren zijn aparte handelingen. Laag-2-commando's (Docker/Compose)
staan in de [README](README.md).

| Handeling | Commando (vanuit de worktree-root) |
|---|---|
| Laag 1 (ook CI) | `sh scripts/check.sh` |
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
- Todo bijgewerkt na aantoonbare uitvoering: status en een verwijzing, geen
  bewijsdetails. In het verslag per taak kort: commando, exitstatus, logpad en open
  punten; geen kopie van logs of todo.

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
