# Testsuite terug naar de kern

**Doel:** de automatische tests en verify-scripts toetsen alleen nog de kern: gedrag dat in de UI
niet of niet eenvoudig te zien is. Bouwen en herstellen gaat daardoor sneller. **Aanleiding:** op
16 november 2026 besloot Erwin de tests tot de kern te beperken
([testing.md → Alleen de kern testen](../../../../.claude/rules/testing.md#alleen-de-kern-testen)).
De suite was gegroeid tot 13.300 regels backendtests naast 16.200 regels backendcode. De
Playwright-suite (`frontend/tests/`, 1.570 regels) toetst vooral zichtbaar gedrag: tabbladen,
telefoonbreedte, hernoemen, de documentlezer. In run 156 kostte `verify-browser.sh` 3 minuten per
poging, en hij faalde drie keer door een time-out, ook op de ongewijzigde `main`.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 16 november 2026; Erwin koos dezelfde dag voor beide aanbevelingen. Na
R1-F1 in run 157 aangepast: keuze 1 krijgt één smalle browserproef op invoerbehoud (keuze van
Erwin, 16 november).
**Start:** pas na de release van run 156 (kwartalen-automatisch). Die run wijzigt
`frontend/tests/`, dat deze opdracht verwijdert.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Geen browsertests meer, ook geen minimale smoketest, met één uitzondering.** Een kapot
   scherm ziet Erwin zelf direct; `tsc`, ESLint en de typedriftcontrole vangen compileerfouten.
   De uitzondering is het behoud van onopgeslagen invoer bij vergrendelen en bij een mislukte
   herlezing: dat verlies zie je pas als het gebeurt. Daarvoor blijft één smalle browserproef,
   die alleen draait als de editor, de documentlezer of het vergrendelen verandert.
   Alternatief: geen uitzondering; dan bewaakt niets dat getypte tekst een verlopen sessie
   overleeft. Gekozen na R1-F1: de smalle uitzondering.
2. **Bestaande tests snoeien in deze opdracht, niet alleen de regel voor nieuwe tests.**
   Alternatief: alleen voortaan minder tests schrijven; dan blijft elke run de huidige suite
   draaien. Aanbeveling: snoeien.

## Resultaat

- De Playwright-suite bestaat niet meer: `frontend/tests/`, `frontend/playwright.config.ts`,
  `scripts/verify-browser.sh` en `scripts/e2e.sh` zijn verwijderd. Ook verwijderd zijn
  `scripts/verify-f2.1.sh` en de hulpscripts die alleen die verwijderde scripts gebruikten.
  De regels voor die scripts in `scripts/verify-select.sh` verdwijnen ook.
- De `e2e`-stage en -dienst blijven bestaan als Node- en Chromium-runtime voor de
  verify-scripts die hem gebruiken (`http-check.mjs`, de nepleverancier, `company-data-read.mjs`,
  `backup-menu.mjs`). Ze draaien geen testsuite meer; `@playwright/test` blijft daarvoor een
  dependency. De standaardopdracht van de stage en het kopiëren van `frontend/tests` vervallen.
- `scripts/verify-1b.sh` verliest de stappen die alleen zichtbaar gedrag toetsen: de
  Playwright-smoketest, het ontgrendelen en de lege status in de browser, en de melding in de
  browser bij een onbereikbare API. De stappen voor toegang, migraties, rollen, persistentie,
  readiness, sleutelrotatie en geheimen blijven.
- In `backend/tests/` blijven alleen tests die een kerneigenschap toetsen volgens
  [testing.md → Alleen de kern testen](../../../../.claude/rules/testing.md#alleen-de-kern-testen).
  Een test voor zichtbaar gedrag, voor triviaal gedrag of die een andere test herhaalt, gaat
  eruit. Dubbele tests voor dezelfde regel worden één test met het kenmerkende normale geval
  en faalgeval. Een integratietest die de database niet nodig heeft, wordt een test zonder
  database of gaat eruit.
- Toetst een verwijderde browser- of verify-stap een kerneigenschap die geen andere controle
  dekt, dan krijgt die eigenschap een korte pytest-test.
- Nieuw: `scripts/verify-invoerbehoud.sh` met een hulpscript `scripts/invoerbehoud.mjs` dat in de
  `e2e`-container draait, zoals de andere hulpscripts; geen Playwright-testrunner. Het script
  toetst alleen het invoerbehoud uit de verwijderde `notes-lock.ts` en `document-reader.ts`:
  onopgeslagen notitietekst overleeft een 401 en het opnieuw ontgrendelen, en een open
  documentblok houdt zijn invoer bij een mislukte herlezing en bij "Opnieuw proberen". De API
  mag daarbij worden nagebootst, zoals in die bestanden. `verify-select.sh` selecteert het
  script alleen voor `frontend/src/components/note-editor.tsx`,
  `frontend/src/components/document-reader.tsx`, `frontend/src/components/lock-state.tsx`,
  `frontend/src/components/unlock-form.tsx`, `frontend/src/lib/api-client.ts` en het script en
  hulpscript zelf.
- README, `compose.yaml`, `docker/frontend.Dockerfile` en het
  [implementatieplan](../../../../project/aimm_implementation_plan.md) (§1 fase 1b en §4
  repository-indeling) beschrijven de nieuwe toestand.
- Het verslag bevat één tabel met elke verwijderde of samengevoegde test en elk verwijderd
  script of elke verwijderde stap. Per regel staat de reden (zichtbaar, triviaal, dubbel), of
  de test die de eigenschap nu dekt. Het verslag noemt ook de duur van de integratiesuite en het
  aantal tests, vóór en na.

## Meetbare acceptatie

1. `git grep -nE 'verify-browser|verify-f2\.1|scripts/e2e\.sh|smoke\.spec|playwright\.config|frontend/tests'
   -- ':!.ai' ':!project/aimm_implementation_report*.md' ':!project/opdrachten' ':!project/onderhoud'
   ':!project/evaluaties' ':!project/aimm_todo.md'` geeft geen uitvoer. De uitgesloten paden zijn
   geschiedenis.
2. `sh scripts/check.sh` geeft exit 0, inclusief `verify-select.sh --check`.
3. De integratiesuite (`docker compose run --build --rm test`) slaagt.
4. De verify-scripts die `verify-select.sh` voor deze diff selecteert, geven exit 0.
5. Elke rij van de verslagtabel noemt een reden of een dekkende test. Een eigenschap uit de lijst
   "Wel automatisch testen" in testing.md staat nooit met de reden "zichtbaar" of "triviaal" in de
   tabel.
6. `sh scripts/verify-invoerbehoud.sh` geeft exit 0. `verify-select.sh` selecteert het voor een
   wijziging aan `frontend/src/components/note-editor.tsx`, en niet voor een wijziging aan
   `frontend/src/components/ui.tsx`.

## Beoordeelbare acceptatie

- De overgebleven tests lezen als een lijst van kernregels: bij elk testbestand is zonder uitleg
  duidelijk welke kerneigenschap het bewaakt.

## Beschermde invarianten

- Elke kerneigenschap die vóór deze opdracht een geslaagde automatische controle had, heeft die
  daarna nog. Uitgangen: dezelfde test, of een test die de verslagtabel als dekking noemt.
- Productiecode onder `backend/src/` en `frontend/src/` verandert niet.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai in de worktree `test -e frontend/tests || test -e scripts/verify-browser.sh || test -e
   scripts/verify-f2.1.sh || echo VERWIJDERD`. Verwacht: de uitvoer `VERWIJDERD`.
2. Draai `git diff --stat main...HEAD -- backend/src frontend/src`. Verwacht: geen uitvoer.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- De e2e-image vervangen door een kleinere Node-image.
- `verify-backup.sh`, `verify-deploy.sh`, `verify-release.sh`, `verify-compose-setup.sh`,
  `verify-f2.6.sh` en de live-scripts inhoudelijk wijzigen, behalve wat het verwijderen hierboven
  vraagt.
