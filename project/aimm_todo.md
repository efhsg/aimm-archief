# AIMM — Todo

**Datum:** 1 november 2026

**Status:** Fase 1 geaccepteerd: F1.1–F1.5 aangetoond met de vastgelegde uitvoeringslogs, agentreviews en geslaagde CI. Auditherstel en verify met buildcache zijn gereviewd, gemerged en gepusht. Next.js-pin 16.4.3 gelijk aan npm `latest` (1 nov, `pnpm view next dist-tags`, exit 0). Zie [Afsluiting fase 1](aimm_implementation_report.md#afsluiting-fase-1). Fase 2 is niet gestart.

Dit is de enige afvinkbare voortgangslijst. Het [plan van aanpak](aimm_plan_van_aanpak.md)
beheert de zes fasen en hun acceptatie. Het [implementatieplan](aimm_implementation_plan.md),
de [techstack](aimm_techstack.md), de [ontwikkelstandaard](aimm_development_standards.md)
en het [chatontwerp](aimm_chat_architecture.md) blijven leidend voor de details.
Vink een taak pas af wanneer het resultaat is gerealiseerd en de bijbehorende
controle is uitgevoerd. Verwijs bij afgeronde taken naar het uitvoeringsbewijs;
houd niet-uitgevoerde controles open. Het implementatieverslag bevat bewijs en
beperkingen, geen tweede taakstatus. Configuratiewaarden staan bij de documenteigenaar.

Agents draaien de snelle controles (laag 1) en Docker/Compose (laag 2) zelf in de
PromptManager-runner, laag 2 via de agent-Engine; Erwin richt die eenmalig in. Zie het
[uitvoeringscontract](aimm_implementation_plan.md#3-uitvoeringscontract).
AIMM blijft zelfstandig zonder PromptManager draaien.

## Fase 1 — Werkend fundament

Acceptatie: F1.1–F1.5 in het plan van aanpak.

### Stap 0 — Startcontrole

- [x] PromptManager-runner op Node 26.13.0 (Erwin, 30 okt; pins in `docker/yii/Dockerfile`, `pma_npm` en `pma_docs` gecontroleerd).
- [x] Versie- en toolkeuzes vastgelegd in het [implementatieplan](aimm_implementation_plan.md#2-vastgelegde-keuzes).
- [x] Laag 1 in de runner geverifieerd (Erwin, 30 okt, `pma_queue` als `appuser`): Node 26.13.0, uv 0.13.6, Python 3.15.2 uit `/opt/uv` zonder download; ruff, mypy strict en pytest geslaagd; pnpm 12.16.1 installeert TypeScript; AIMM leesbaar op `/projects/aim/aimm`.
- [x] `worktree.useRelativePaths=true` gezet; `.git/config` toont ook `extensions.relativeWorktrees` (30 okt).
- [x] PromptManager-project voor AIMM aangemaakt (Erwin, 30 okt): stack `static`, root `/projects/aim/aimm`, uitgesloten mappen `.venv`, `node_modules`, `.next`, `artifacts`.
- [x] Testworktree via PromptManager (Erwin, 30 okt; geen worktree-resten in `.git`): `.git` bevat een relatief pad, `git status` werkt op de host en in de runner, `worktree list` toont niets als prunable; daarna verwijderen.
- [x] Git-binding gecontroleerd (Erwin, 30 okt, `gh`): `/opt/dev/aim/aimm` is een werkmap op `main`, gekoppeld aan private `efhsg/aimm` met ADMIN-recht; SSH-toegang werkt; Git 2.53.
- [x] Webpoort 8504 vrij (Erwin, 30 okt; alleen 8503 in gebruik door `pma_nginx`).
- [x] TypeScript 6.0.x gekozen: TypeScript 7.0.2 breekt typescript-eslint en openapi-typescript (30 okt getest); zie implementatieplan, hoofdstuk 2.
- [x] Exacte patchversies kiezen. Gekozen bij stap 1a ([verslag](aimm_implementation_report.md#fase-1a--skelet)); Next.js (nu 16.4.3) gaat mee in het gewone dependencyonderhoud, zie stap 1b.

### Stap 1a — Skelet

- [x] Minimale backend- en frontendstructuur; tooling-stages; packages en lockfiles daarmee genereren. Structuur en lockfiles gereed (runner, zelfde versies als de tooling-stages); tooling-images gebouwd, toolversies en beide lockfiles actueel in `verify-1a.sh` stap 2–7 (Claude via de agent-Engine, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](aimm_implementation_report.md#laag-2-in-de-runner-31-oktober)).
- [x] ruff, mypy strict, import-linter, `tsc` strict, ESLint en pytest inrichten volgens de ontwikkelstandaard (Claude, 30 okt; [verslag](aimm_implementation_report.md#fase-1a--skelet)).
- [x] Compose met `db`, `api`, `web`, `migrate`, zonder vaste projectnaam of poort; configuratievoorbeelden, secretscheiding, volumes en healthchecks. `verify-1a.sh` stap 8–20: healthchecks, alleen `web` op 127.0.0.1, UID's, volume na `down`/`up` (Claude, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](aimm_implementation_report.md#laag-2-in-de-runner-31-oktober)).
- [x] Setupcommando dat per worktree een ontbrekende `.env` aanmaakt (eigen `COMPOSE_PROJECT_NAME`, poort, hostnaam `aimm-<suffix>.localhost`, vanaf 1b ook de sleutel); een bestaande `.env` blijft ongemoeid. `docker/setup-env.sh`, getest in een wegwerprepository (Claude, 30 okt; [verslag](aimm_implementation_report.md#fase-1a--skelet)). Poortcontrole via een probecontainer op de Docker Engine in plaats van `ss`, in de runner getest met bezette en vrije poorten (Claude, 31 okt; [verslag](aimm_implementation_report.md#laag-2-in-de-runner-31-oktober)).
- [x] SQLAlchemy Data Mapper, Alembic, eerste Securities-migratie en seed; leesroutes volgens het [eerste gebruikscontract](aimm_implementation_plan.md#eerste-gebruikscontract). Migratie, seed en lijst-/detailroute via `web` in `verify-1a.sh` stap 10–12 en 16 (Claude, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](aimm_implementation_report.md#laag-2-in-de-runner-31-oktober)).
- [x] Read-only Next.js-pagina met laad-, leeg- en foutstatus. Laadstatus via `web` (`verify-1a.sh` stap 16); aandeel met fictief-label, foutstatus bij gestopte `api` en herstel via "Opnieuw proberen" in Chromium met Playwright in het stacknetwerk (Claude, 31 okt; log en screenshots `artifacts/browser-1a-20261031T155448Z*`; [verslag](aimm_implementation_report.md#browsercontrole-31-oktober)). De lege status is naar 1b verschoven.
- [x] README met hostcommando's; commandosectie in [AGENTS.md](../AGENTS.md) vervangen door geteste commando's (Claude, 30 okt; hostcommando's zelf nog niet uitgevoerd, zie volgende taak; [verslag](aimm_implementation_report.md#fase-1a--skelet)).
- [x] Bouwen en starten; migratie twee keer, persistentie na `down`/`up` en readiness bij database-uitval controleren. Eén commando: `sh scripts/verify-1a.sh` (log in `artifacts/`); `db` gebruikt de officiële image als UID 999. Exit 0 in de runner via de agent-Engine op commit `647a432` (Claude, 31 okt; log `artifacts/verify-1a-20261031T153815Z.log`; [verslag](aimm_implementation_report.md#laag-2-in-de-runner-31-oktober)).
- [x] Beide agents volgen de leesroute en draaien laag 1 zelf; tijdelijke verboden import en typefout laten de controles falen. Claude gedaan (30 okt; [verslag](aimm_implementation_report.md#fase-1a--skelet)) en bij de eerste dependency-update herhaald (31 okt; log `artifacts/faalcontrole-20261031T163254Z.log`; [verslag](aimm_implementation_report.md#dependencyonderhoud-31-oktober)). Codex herhaald op `dd29316` (31 okt; [verslag](aimm_implementation_report.md#agentcontrole-codex-herhaald-31-oktober)):
  - `sh scripts/check.sh` vóór de foutproeven: exit 0, `LAAG 1 GESLAAGD`; log `artifacts/agentcontrole-codex-check-before-20261031T191135Z.log`.
  - Tijdelijk `import aimm.securities.adapters.postgres` in `application/use_cases.py`: `(cd backend && uv run --locked lint-imports)` exit 1 (twee gebroken contracten); tijdelijk `int = "geen getal"` in `securities/contracts.py`: `(cd backend && uv run --locked mypy)` exit 1 (`[assignment]`); tijdelijk `number = "geen getal"` in `src/lib/api-client.ts`: `(cd frontend && pnpm exec tsc --noEmit)` exit 2 (`TS2322`). Log met alle commando's, fouten en byte-voor-byte-herstel: `artifacts/agentcontrole-codex-faalcontrole-20261031T191159Z.log`.
  - Na herstel `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`; `git diff --exit-code` en `git diff --cached --exit-code`: beide exit 0. Log `artifacts/agentcontrole-codex-check-after-20261031T191207Z.log` bevat ook `git status --porcelain=v1 --untracked-files=all`: uitsluitend het vooraf aanwezige, ongemoeid gelaten `?? .claude/settings.local.json`; gevolgde werkboom en index schoon.
  - `sh scripts/verify-1b.sh` zonder buildcache: exit 0, `ALLE CONTROLES GESLAAGD`; log `artifacts/verify-1b-20261031T191220Z.log`, commando-exitstatus ook in `artifacts/agentcontrole-codex-verify-console.log`.
- [x] Compacte gedeelde leesroute toegevoegd: [AGENTS.md](../AGENTS.md) en [CLAUDE.md](../CLAUDE.md); documentverwijzingen gecontroleerd.

### Stap 1b — Gebruiksketen

- [x] Blokkerende bevindingen R1 (invoerverlies tijdens opslaan) en R2 (sleutelreflectie in validatiefouten) uit [Review 1b (Codex)](aimm_implementation_report.md#review-1b-codex) herstellen en opnieuw laten beoordelen. Herstel `aeba8ee` / `1cd85be` onafhankelijk getoetst door Codex op `ac84f46`: beide PASS; ook R3 (`1b476c6`) PASS. Oorspronkelijke proeven, varianten en onderscheidende tegenproeven uitgevoerd; laag 1 vóór/na en `verify-1b.sh --cached` exit 0. [Herbeoordeling](aimm_implementation_report.md#herbeoordeling-review-1b), logs `artifacts/herreview-*.log` en `artifacts/verify-1b-20261031T200001Z.log`.
- [x] N1, N2 en N3 uit de [herbeoordeling](aimm_implementation_report.md#herbeoordeling-review-1b) herstellen en opnieuw beoordelen. Fix `74d7799` onafhankelijk getoetst door Codex (31 okt): N1 PASS (ongeldige UTF-8 zonder toegang 401; unlock met vreemde/ontbrekende Origin 403), N2 PASS voor de gemelde routinggevallen (onbekende route/methode zonder toegang 401), N3 PASS (surrogaten 401/422, geen 500). Rechtstreeks en via web; geldige toegang behoudt 404/405/422, health en unlock werken. Laag 1 en `verify-1b.sh` zonder buildcache exit 0; stap 1b PASS binnen deze reviewscope. Webredirects bij afsluitende slash en overige grenzen expliciet vastgelegd in [Herbeoordeling 74d7799](aimm_implementation_report.md#herbeoordeling-74d7799); logs `artifacts/review-74d7799-*.log` en `artifacts/verify-1b-20261031T211657Z.log`.
- [x] Single-user sleutel, ontgrendelen/vergrendelen en authcontroles. `setup-env.sh` maakt de sleutel; zonder of met foute sleutel 401, cookie `HttpOnly`/`SameSite=Strict`/`Path=/api/v1`, vreemde origin 403, verkeerd mediatype 415, `no-store`, rotatie trekt sleutel en cookie in, geen geheimen in logs; applicatierol zonder superuser- of migratierechten en een aparte testdatabase (Claude, 31 okt; laag-1-tests en log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).
- [x] `PATCH` en naamveld met opslaan; het teruggegeven object gebruiken zonder extra GET. Ongeldige invoer en onbekende ID via de rewrite getoetst; de smoketest bevestigt dat opslaan geen GET doet (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).
- [x] TypeScript-typen vanuit OpenAPI met driftcontrole. `sh scripts/api-types.sh` (generatie) en `--check` (ook extra en ontbrekende bestanden falen), onderdeel van `scripts/check.sh` (Claude, 31 okt; log `artifacts/laag1-20261031T172251Z.log`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).
- [x] Integratietest atomiciteit seed; één Playwright-smoketest in Chromium. `docker compose run --rm test` tegen `aimm_test`, met tegenproef (`artifacts/tegenproef-seed-20261031T170629Z.log`); `docker compose run --rm e2e` in het stacknetwerk (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).
- [x] Lege status van de aandelenpagina in de browser aantonen (uit 1a verschoven), plus een duidelijke melding als de API onbereikbaar is (was "HTTP 500"). Chromium toont "Er zijn nog geen aandelen" en "Aandelen laden mislukt: De API is niet bereikbaar.", daarna herstel (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`, screenshots `artifacts/verify-1b-20261031T172405Z-leeg.png` en `-onbereikbaar.png`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).
- [x] Lichte GitHub Actions-pushcontrole en een geslaagde run. Workflow `.github/workflows/check.yml` (`sh scripts/check.sh`) op `main`; workflow "Controle" geslaagd bij de push van `145e972` (run 41224946674, 41 s), `974a00b` (41227866742, 47 s) en `82acc87` (41228311702, 51 s) (Erwin, 31 okt, `gh run list -R efhsg/aimm -L 3`; [verslag](aimm_implementation_report.md#ci-run-op-github-31-oktober)).
- [x] Dependencyonderhoud zonder gegevensverlies. `electron-to-chromium` 1.5.467 → 1.5.468 via `pnpm update` (transitief onder `next`; backend en directe frontend-dependencies waren al actueel binnen hun lijnen); alleen de lockfile gewijzigd, `web` herbouwd en vervangen, nieuwe versie actief, seedrecord en `db`-container behouden; daarna laag 1 en `verify-1a.sh` groen (Claude, 31 okt; logs `artifacts/deps-1b-20261031T163442Z.log`, `artifacts/laag1-20261031T163655Z.log`, `artifacts/verify-1a-20261031T163721Z.log`; [verslag](aimm_implementation_report.md#dependencyonderhoud-31-oktober)).
- [x] Gebouwde start zonder bronmounts; schone installatie met nieuwe volumes. Alle images zonder buildcache gebouwd terwijl geen database of API draaide, `api` en `web` zonder mounts, rewrite werkt, nieuw volume (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).
- [x] Next.js actueel vóór fase 2: `pnpm view next dist-tags` op 1 november 2026, exit 0, geeft `latest: 16.4.3`; gelijk aan de exacte pin `dependencies.next` in `frontend/package.json`. Geen dependencywijziging nodig; [bewijs](aimm_implementation_report.md#afsluiting-fase-1).
- [x] Opleverdoorloop uit het implementatieplan uitvoeren; README en één compact verslag met resultaten en open controles. Ontgrendelen, lezen, hernoemen, onafhankelijk lezen, opnieuw seeden, containers vervangen en opnieuw controleren in één doorloop (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).

### Auditherstel (branch `fix/audit-1`)

- [x] M2: `.githooks/pre-commit` weigert commits op `main` met wijzigingen buiten `*.md`; activering en regel in [AGENTS.md](../AGENTS.md). Tien gevallen in een wegwerprepository zoals verwacht (Claude, 31 okt; log `artifacts/hook-pre-commit-20261031T222835Z.log`; [verslag](aimm_implementation_report.md#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- [x] M3 / F1.1: zelfstandigheid aantonen. Verse clone van `origin/main` (`a093993`) naar `/projects/aim/aimm-f11`; `sh scripts/verify-1b.sh` zonder buildcache met Compose-project `aimm-f11` exit 0; `docker inspect`: alleen eigen netwerk, volume en `db-init.sh` (ro), geen PromptManager-mount, -netwerk of -credential; clone, stack, volume en images opgeruimd (Claude, 31 okt; logs `artifacts/f11-*`, `artifacts/f11-verify-1b-20261031T223242Z.log`; [verslag](aimm_implementation_report.md#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)). Grens: uitgevoerd op de agent-Engine, niet op een host zonder PromptManager. De projectnaam uit `setup-env.sh` bleef na dit bewijs onveilig bij een clone in een map `aimm`; zie het aanvullende herstel hieronder.
- [x] M5: README: dependencywijzigingen via de runner; tooling-images alleen voor de alleen-lezende lockfilecontrole. Schrijven vanuit de tooling-images faalt op de agent-Engine; de README-lockfilecontroles exit 0 (Claude, 31 okt; logs `artifacts/m5-*`; [verslag](aimm_implementation_report.md#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- [x] L6: techstack en implementatieplan: CI draait `sh scripts/check.sh`; hoofdstuk 7 verwijst naar OpenAPI; herhaalde modulegrenzen geschrapt (Claude, 31 okt; links gecontroleerd; [verslag](aimm_implementation_report.md#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- [x] `sh scripts/check.sh` en `sh scripts/verify-1b.sh` (zonder buildcache) op de branch: beide exit 0 (Claude, 31 okt; logs `artifacts/laag1-audit1-20261031T223106Z.log`, `artifacts/verify-1b-20261031T223956Z.log`; [verslag](aimm_implementation_report.md#auditherstel-m2-m3-m5-en-l6-claude-31-oktober)).
- [x] Verificatiedeel van het risico uit M3 hersteld (`8bc3f15`): `verify-1b.sh` draait in een eigen wegwerpproject `aimm-verify-<utc>-<hex>` met geclaimde naam en poort en ruimt dat bij elke afloop op; `setup-env.sh` leidt de projectnaam af van de mapnaam. Overlevingsproef: een draaiende `aimm-dev` met gewijzigde naam bleef tijdens een schone `verify-1b.sh` (exit 0) healthy en ongewijzigd (containers, volume, `.env`, data; `diff` exit 0). Ook afbreken, gelijktijdige runs en `setup-env.sh` per mapnaam getoetst; `sh scripts/check.sh` exit 0 (Claude, 1 nov; logs `artifacts/overleving-20261101T000133Z.log`, `artifacts/verify-1b-20261101T000139Z.log`, `artifacts/laag1-audit1b-20261101T000104Z.log`; [verslag](aimm_implementation_report.md#herstel-verify-1b-in-een-wegwerpproject-claude-1-november)).
- [x] Resterend FAIL-punt projectnaam uit M3 herstellen: nieuwe `.env` altijd `aimm-<mapnaam>-<4 hex van SHA-256 van het absolute pad>`, nooit `aimm-dev`; bestaande `.env` behouden. Twee verse clones op `cb95465` in een map `aimm` kregen `aimm-aimm-15aa` en `aimm-aimm-119e`; bestaande main-`.env` bytegelijk. README-wachtwoorddiagnose, setupcommentaar en M3-status gecorrigeerd; `sh scripts/check.sh` en `sh scripts/verify-1b.sh` zonder buildcache beide exit 0 (Codex, 1 nov; logs `artifacts/setup-env-clone-{commit,projectnaam}-20261101.log`, `artifacts/laag1-audit1-projectnaam-20261101.log`, `artifacts/verify-1b-20261101T004353Z.log`; [verslag](aimm_implementation_report.md#herstel-projectnaam-codex-1-november)).
- [x] R1 uit de Codex-review hersteld (`5d069af`): claimcontainers gaan met hun anonieme volumes weg, ook na een afgewezen poortprobe; de eindcontrole toetst de vastgelegde volume-ID's. Schone `sh scripts/verify-1b.sh` exit 0 met 8600 bezet: alle drie claimvolumes daarna weg, `aimm-dev` ongewijzigd (`diff` exit 0); `sh scripts/check.sh` exit 0 (Claude, 1 nov; logs `artifacts/verify-1b-20261101T013530Z.log`, `artifacts/r1-claude-20261101T013520Z-*`; [verslag](aimm_implementation_report.md#herstel-r1-claude)). Review van de naamfix (`cb95465`, `9457adf`) door Claude: PASS ([verslag](aimm_implementation_report.md#review-naamfix-claude)).
- [x] CI op branch-head `efa32f1` geslaagd ([run](https://github.com/efhsg/aimm/actions/runs/41263298673)); review door Codex met PASS op het R1-herstel ([verslag](aimm_implementation_report.md#review-herstel-r1-codex)). Daarna `fix/audit-1` met `--no-ff` gemerged als `421f51d`; `sh scripts/check.sh` op main exit 0 en main gepusht (Codex, 1 nov; [afronding](aimm_implementation_report.md#afronding-auditherstel-en-documentatie-codex)).

### Verify met buildcache (branch `fix/verify-buildcache`)

- [x] `verify-1b.sh` bouwt standaard met buildcache; `--no-cache` voor de schone proef. Het wegwerpproject ruimt zijn eigen images op zoals voorheen (Claude, 1 nov; [verslag](aimm_implementation_report.md#verify-met-buildcache-claude-1-november)).
- [x] Eenmalig ongebruikte images en buildcache op de agent-Engine opgeruimd; `aimm-dev` en zijn volume ongemoeid. Buildcache 9,825 GB → 0 B (Claude, 1 nov; log `artifacts/schijf-buildcache-20261101T022322Z.log`; [verslag](aimm_implementation_report.md#verify-met-buildcache-claude-1-november)).
- [x] Geen groei aangetoond: na twee opeenvolgende verify-runs (beide exit 0) is `docker system df` gelijk: 7 images, 7,119 GB; buildcache 55 records, 6,536 GB; 17 volumes. `sh scripts/check.sh` exit 0 (Claude, 1 nov; logs `artifacts/schijf-buildcache-runs-20261101T022348Z.log`, `artifacts/verify-1b-20261101T02{2348,3055}Z.log`, `artifacts/laag1-buildcache-20261101T022243Z.log`; [verslag](aimm_implementation_report.md#verify-met-buildcache-claude-1-november)).
- [x] CI groen op de branch: workflow "Controle" op `afd5173` geslaagd ([run 41265870379](https://github.com/efhsg/aimm/actions/runs/41265870379); Claude, 1 nov, `gh run view`).
- [x] Review door Codex: PASS op `3b78fe9`; schone proef en twee standaardruns exit 0, geen groei of dangling images, cleanup volledig, `aimm-dev` ongewijzigd en healthy; ShellCheck `-S warning` en laag 1 groen ([verslag](aimm_implementation_report.md#review-verify-met-buildcache-codex)).
- [x] Reviewcommit `965cd89` gepusht en branch-CI groen ([run](https://github.com/efhsg/aimm/actions/runs/41267792651)); merge met `--no-ff` als `225bbd6`, laag 1 op main exit 0, gepusht en main-CI groen ([run](https://github.com/efhsg/aimm/actions/runs/41267975501)). Daarna `docker volume prune -f` op de agent-Engine exit 0: 17 → 1 volume, `aimm-dev_db-data` behouden en `aimm-dev` ongewijzigd healthy ([verslag](aimm_implementation_report.md#afronding-buildcache-review-en-volumeprune-codex)).

- [x] **Acceptatie fase 1 behaald (1 november 2026):** F1.1–F1.5 aangetoond; beoordeling en bewijs per punt in [Afsluiting fase 1](aimm_implementation_report.md#afsluiting-fase-1). De fictieve aandelenpagina werkt via de beveiligde API en
database; de agents controleren hun eigen code; installatie en gegevensbehoud
zijn aangetoond. Back-up, HTTPS-ingang, worker, financiële analyse en
CLI-integraties horen niet bij fase 1.

### Database vanaf de host (branch `feat/db-hostpoort`)

- [x] `db` publiceert alleen op `127.0.0.1:${AIMM_DB_PORT}`; `setup-env.sh` kiest een vrij poortpaar (db = web + 10000) en vult in een bestaande `.env` alleen een ontbrekende `AIMM_DB_PORT` aan; `.env.example`, README ("Database vanaf de host") en implementatieplan hoofdstuk 5 bijgewerkt. Tien setupgevallen in een wegwerprepository zoals verwacht (Claude, 1 nov; log `artifacts/setup-env-dbpoort-20261101T121116Z.log`; [verslag](aimm_implementation_report.md#database-vanaf-de-host-claude-1-november)).
- [x] `verify-1b.sh` claimt ook de databasepoort en eist dat alleen `web` en `db` publiceren, beide uitsluitend op 127.0.0.1; opruimen volledig. Run exit 0, tegenproef met `db` op 127.0.0.2 exit 1 in stap 15 (Claude, 1 nov; logs `artifacts/verify-1b-20261101T121139Z.log`, `artifacts/verify-1b-20261101T121439Z.log`; [verslag](aimm_implementation_report.md#database-vanaf-de-host-claude-1-november)).
- [x] `aimm-dev` omgezet: `AIMM_DB_PORT=18504` via `setup-env.sh`, alleen `db` opnieuw aangemaakt, volume en seedrecord behouden; `psql` via `127.0.0.1:18504` verbindt als `aimm` en `aimm_app` (Claude, 1 nov; log `artifacts/aimm-dev-dbpoort-20261101T121557Z.log`; [verslag](aimm_implementation_report.md#database-vanaf-de-host-claude-1-november)).
- [x] `sh scripts/check.sh` exit 0 en branch-CI groen op `15cbf56` ([run 41305686149](https://github.com/efhsg/aimm/actions/runs/41305686149)); log `artifacts/laag1-dbpoort-20261101T121127Z.log`.
- [ ] DBeaver op de host verbindt met `127.0.0.1:18504` (Erwin; de runner bereikt `127.0.0.1` van de host niet).
- [x] Review door Codex met PASS op `8c298e0`; eigen setup-, Compose-, laag-1- en verify-proeven geslaagd, `aimm-dev` ongewijzigd en healthy ([Review db-hostpoort](aimm_implementation_report.md#review-db-hostpoort-codex)).

## Fase 2 — Aandelendossier en eerste data-import

Acceptatie: F2.1–F2.9 in het plan van aanpak.

- [ ] Vóór de eerste echte import: back-up en herstel in Docker inrichten volgens het [back-upbeleid](aimm_techstack.md#bestandsopslag--vastgesteld), inclusief planning, naamgeving en rotatie per omgeving.
- [ ] Schrijfrechten, externe synchronisatie en retentie op de externe bestemming verifiëren; een lokale back-up bewijst geen externe kopie.
- [ ] Databaseherstel naar een geïsoleerde instantie uitvoeren vóór de eerste echte import.
- [ ] Private HTTPS-ingang inrichten zodra AIMM vanaf een ander apparaat wordt gebruikt.
- [ ] Zichtbaarheid van `efhsg/aimm` heroverwegen (AIMM is ook een werkproef): FMP-data alleen synthetisch in Git, geen persoonlijke dossiers, secret-scan, en de geschiedenis controleren vóór openbaar maken.
- [ ] Echte aandelen en dossierkoppelingen realiseren.
- [ ] Vóór implementatie van de canonical datamodellen en opslag een validatieronde van de **eigen getypeerde AIMM-structuur** uitvoeren. Toets met concrete FMP-fixtures en bruikbare voorbeelden uit `aim_old`: veldbetekenis en mapping, datatypes/precisie, eenheden/valuta, boekjaren en verslagperioden, ontbrekende waarden, bronherkomst en revisies. Leg bevindingen en de gevalideerde structuur vast; neem oude aannames niet ongecontroleerd over.
- [ ] Bij de canonical-validatie de minimale Ahold-gegevenslijst vastleggen en een volledigheidscontrole realiseren volgens het MVP.
- [ ] Beperkte handmatige aanvullingen en correcties met expliciete bronselectie realiseren; leveranciersdata en historie behouden.
- [ ] Eerste FMP-adapter binnen Evidence bouwen: gerichte import, blijvende ruwe en genormaliseerde bedrijfsdata en herkomst volgens het MVP-contract.
- [ ] Fixture en echte import toetsen; lokale dataset met geblokkeerde FMP-toegang lezen en herstellen.
- [ ] Tiptap-notities, documentopslag en zoeken realiseren volgens de techstack.
- [ ] Teksthoudende PDF's en aangeleverde tekst ontsluiten met bron-/pagina-/passageverwijzingen; onleesbare inhoud zichtbaar afhandelen.
- [ ] Samenhangend herstel uitbreiden met bestanden en de dossierdoorloop verifiëren (F2.5).

## Fase 3 — Eerste financiële analyse

Acceptatie: F3.1–F3.6 in het plan van aanpak.

- [ ] Het financiële contract harmoniseren met de dan actuele methode vóór financiële code en de minimale gegevenslijst daartegen bevestigen.
- [ ] De kleine Ahold-methodeset vastleggen met vakbronnen, toepassingsgrenzen en onafhankelijke controlevoorbeelden volgens [kennisborging](aimm_kennisborging.md).
- [ ] Erwin de eenmalige inhoudelijke beoordeling van methodeset en Ahold-dossier laten organiseren; bevindingen en afhandeling vastleggen. Tot uitvoering blijft deze validatie open.
- [ ] Analytics en versieopslag bouwen met onafhankelijk controleerbare rekengevallen.
- [ ] Ahold doorrekenen met opgeslagen invoer; reproduceerbaarheid en nul FMP-aanroepen bij herhaalde analyses aantonen.
- [ ] Bewijzen dat een handmatige correctie alleen een nieuwe analysevariant beïnvloedt en de eerdere analyse intact laat.

## Fase 4 — Efficiënte actualisatie en uitbreiding

Acceptatie: F4.1–F4.6 in het plan van aanpak.

- [ ] Bestaande FMP-import uitbreiden met benodigde datasets, eenvoudige actualiteitsregels en gerichte actualisatie.
- [ ] Hergebruik, requesttellingen, leverancierscorrecties en behoud van historische snapshots controleren; ook conflicten met geselecteerde handmatige correcties toetsen.
- [ ] PostgreSQL-worker toevoegen bij de eerste achtergrondtaak; herhaling en onderbreking controleren.
- [ ] Fixturecontroles en een beperkte echte leveranciersimport uitvoeren.

## Fase 5 — AI-dialogen en opdrachten

Acceptatie: F5.1–F5.7 in het plan van aanpak.

- [ ] Eerst de [CLI-proef](aimm_chat_architecture.md#cli-proef-vóór-de-volledige-ai-integratie) uitvoeren.
- [ ] Codex aansluiten volgens de [minimale eerste uitvoering](aimm_chat_architecture.md#minimale-eerste-uitvoering).
- [ ] Dialogen en headless opdrachten op dezelfde interne AIMM-uitvoering aansluiten.
- [ ] Passagegebonden brongebruik en inhoudelijk juiste verwijzingen naar PDF-pagina's of tekstpassages verifiëren.
- [ ] Kwalitatieve conclusies toetsen op onderscheid tussen feiten, aannames en gevolgtrekkingen, onzekerheden en relevant tegenbewijs volgens kennisborging.
- [ ] Kwalitatief onderzoek met geselecteerde bronnen realiseren; CLI-ondersteuning voor gericht webonderzoek aantonen vóór aanbieden, anders de aangeleverde-bronnenroute gebruiken.
- [ ] Streaming, annulering, toolrechten en fout-/herstelgedrag controleren volgens het chatontwerp.
- [ ] Persistente CLI-opslag en samenhangend herstel uitbreiden en verifiëren.
- [ ] Claude aansluiten en diens abonnementslogin en sessiehervatting afzonderlijk bewijzen.

## Fase 6 — Beslissingsondersteuning en leren

Acceptatie: F6.1–F6.5 in het plan van aanpak.

- [ ] Scenario's, analyseworkflows, dashboards en export op dezelfde rekenkern aansluiten.
- [ ] Beslissingen, revisievergelijking en forecastevaluatie realiseren; afwijkingen waar onderbouwbaar verklaren volgens kennisborging, met behoud van oorspronkelijke verwachtingen.
- [ ] De geharmoniseerde MVP-criteria en volledig herstel toetsen met Ahold, Micron en gerichte fictieve gevallen.

## Nice-to-have — geen oplevervoorwaarde

- [x] Laag 2 in de PromptManager-runner: PostgreSQL-integratietests, migraties en Playwright door de agent. Builds, start, migraties, integratietest en Playwright via de agent-Engine (Claude, 31 okt; log `artifacts/verify-1b-20261031T172405Z.log`; [verslag](aimm_implementation_report.md#gebruiksketen-31-oktober)).
- [ ] Beperkt containerbeheer vanuit PromptManager (status, logs, starten/stoppen) later specificeren; nog geen beheervoorziening bouwen.

Productiedeployment valt buiten deze oplevering. Aanvullende infrastructuur wordt
pas toegevoegd wanneer een concrete behoefte dat rechtvaardigt.
