# Verify-scripts terug naar de kern

**Doel:** de verify-scripts toetsen alleen nog de kern en draaien alleen als een wijziging hun
kern kan raken, zodat een run minuten korter is en een andere formulering geen run laat falen.
**Aanleiding:** een inventarisatie op 16 november 2026, na het besluit om alleen de kern te testen
([testing.md → Alleen de kern testen](../../../.claude/rules/testing.md#alleen-de-kern-testen)),
vond in de verify-scripts ongeveer 45 stappen die presentatie, letterlijke tekst, triviaal gedrag
of dubbel werk toetsen, drie live-scripts die alleen browseracceptatie van gearchiveerde specs
dienen, en drie selectieregels die een script laten draaien voor paden die zijn kern niet raken.
`verify-1b.sh` duurt 4 tot 5,5 minuten, waarvan ongeveer 2 minuten zulke stappen.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 16 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbeveling bij de keuze; daarmee ook toestemming voor de ene betaalde EODHD-request van de
acceptatietest.
**Start:** na de release van run 158; los van de spec
[tests-zonder-tekst](../tests-zonder-tekst/spec.md), die andere bestanden raakt.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **De acceptatietest draait `verify-f2.9-live.sh` eenmaal, met één betaalde EODHD-request.**
   Het script wordt ingekort en leest voortaan JSON in plaats van CLI-tekst; alleen een echte run
   bewijst dat het nog werkt. Alternatief: niet draaien; dan blijkt een fout pas bij de volgende
   spec die het script als acceptatie gebruikt. Aanbeveling: de ene request.

## Resultaat

- Verwijderd: `scripts/verify-f2.6-live.sh`, `scripts/verify-f2.8-live.sh`,
  `scripts/verify-f2.9-acceptance-live.sh`, en de hulpscripts die daarna niemand meer gebruikt,
  waaronder `scripts/browser-state.mjs`, `scripts/import-dossier.mjs`,
  `scripts/import-fixture-api.py` en `scripts/backup-menu.mjs`. `scripts/eodhd-fake.mjs` verliest
  de eindpunten die alleen die scripts gebruikten.
- In elk overgebleven verify-script en hulpscript geldt daarna:
  - Een stap toetst een kerneigenschap: toegang via de proxy, migraties en rollen, persistentie,
    geen geheim in logs of build, geen netwerkfallback (requestteller), back-up en herstel,
    release en deploy, invoerbehoud.
  - Geen presentatie en geen browser, behalve `verify-invoerbehoud.sh`. Back-up en herstel in
    `verify-backup.sh` lopen via de API-routes in plaats van het beheermenu in Chromium; het
    lezen van bedrijfsdata in `verify-backup.sh` en `verify-f2.6.sh` gebeurt via de API met de
    requestteller, zonder browser.
  - Geen letterlijke vergelijking van uitvoertekst of meldingen. Een stap toetst exitstatus,
    toestand (database, bestanden, Git-SHA's, aantallen) of JSON-velden. Het slotteken dat het
    script zelf afdrukt (`… VERIFICATIE GESLAAGD`) blijft.
  - Geen stap die `check.sh`, de integratiesuite of een ander verify-script al toetst, zoals de
    lockcheck en de seed-test in `verify-1b.sh`, of de weigeringen van `deploy.sh` in
    `verify-release.sh`.
  - Geen triviale stap: toolversies, een 422- of 404-lus, een veld dat doorkomt, een
    configuratielimiet, de 503 van readiness.
  - Per eigenschap het kleinste aantal gevallen: één normaal en één faalgeval.
  - Een script bouwt alleen de images die het gebruikt.
- `scripts/verify-select.sh`: `frontend/src/components/company-data.tsx` en
  `frontend/src/components/fiscal-calendar.tsx` selecteren `verify-f2.6` niet meer;
  `frontend/src/app/beheer/*`, `frontend/src/components/backups-view.tsx` en
  `scripts/backup-menu.mjs` selecteren `verify-backup` niet meer; `docker/*` selecteert
  `verify-1b` alleen nog via de bestanden die het gebruikt (`docker/*.Dockerfile`,
  `docker/db-init.sh`, `docker/setup-env.sh`). `frontend/next.config.ts` selecteert
  `verify-1b`, omdat de proxy daar staat.
- README en de andere documenten buiten de geschiedenis noemen de verwijderde scripts niet
  meer (Meetbare acceptatie 1).
- Het verslag noemt per verify-script de duur vóór en na, uit bestaande logs en uit de runs van
  Meetbare acceptatie 3; geen extra runs om te meten. Per verwijderde stap noemt het de reden of
  de controle die de eigenschap nu dekt.

## Meetbare acceptatie

1. `git grep -nE 'verify-f2\.6-live|verify-f2\.8-live|verify-f2\.9-acceptance-live|backup-menu|browser-state|import-dossier|import-fixture-api' -- ':!.ai' ':!project/aimm_implementation_report*.md' ':!project/opdrachten' ':!project/onderhoud' ':!project/evaluaties' ':!project/aimm_todo.md'`
   geeft geen uitvoer.
2. `sh scripts/check.sh` geeft exit 0, inclusief `verify-select.sh --check`.
3. Elk verify-script dat `verify-select.sh` voor deze diff selecteert, geeft exit 0.
4. `verify-1b.sh` duurt volgens het log van de run uit Meetbare acceptatie 3 ten minste 90 s
   korter dan de referentie van 253 s (de kortste van de laatste drie geslaagde runs vóór deze
   wijziging, uit de inventarisatie van 16 november 2026). Geen extra run voor deze meting.
5. De regels van `verify-select.sh` koppelen de paden uit Resultaat zoals daar beschreven.

## Beoordeelbare acceptatie

- Elke stap van een verify-script laat zonder uitleg zien welke kerneigenschap hij bewaakt.

## Beschermde invarianten

- Elke kerneigenschap die vóór deze opdracht een geslaagde automatische controle had, heeft die
  daarna nog. Uitgangen: dezelfde stap met een structurele in plaats van tekstuele controle, of
  een controle die het verslag als dekking noemt.
- Productiecode onder `backend/src/` en `frontend/src/` verandert niet; `scripts/check.sh`,
  `scripts/release.sh` en `scripts/deploy.sh` ook niet.
- Een verify-script raakt nooit `aimm-dev` en draait in een eigen wegwerpproject.
- Geen migratie en geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de
   bestaande omgeving. Verwacht: exit 0 en de regel `VERIFICATIE GESLAAGD`.
2. Draai `git diff --stat main...HEAD -- backend/src frontend/src scripts/check.sh scripts/release.sh scripts/deploy.sh`.
   Verwacht: geen uitvoer.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- De integratiesuite en `backend/tests/`; die regelt de spec tests-zonder-tekst.
- De e2e-image vervangen door een kleinere image.
