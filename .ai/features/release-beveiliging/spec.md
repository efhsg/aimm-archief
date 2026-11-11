# Releasebeveiliging — Releases die niet halverwege of op een migratie stranden

**Status:** opgesteld op 11 november 2026; ter beoordeling door Erwin.
**Aanleiding:** op 11 november 2026 strandde de release van looprun 119 (F2.8 zoeken) na de
merge en de push: `deploy.sh` weigerde een niet-gevolgde spec in de hoofdmap, terwijl
`release.sh` ongecommitte Markdown toestaat. `main` en `origin/main` hadden de feature, `aimm-dev`
niet; de lus verbruikte twee herstelrondes en een geslaagde review. Met meer parallelle lussen
komen daar twee risico's bij: twee features die elk de volgende migratie (`0016`) maken, en
specs die dat nummer vooraf vastleggen.
**Bronnen:** `scripts/release.sh`, `scripts/deploy.sh`, `.dockerignore`;
[testing](../../../.claude/rules/testing.md); [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes ter beoordeling

1. **`deploy.sh` staat ongecommitte Markdown toe buiten de buildcontext.** `.dockerignore` laat
   alleen `backend/`, `frontend/`, `docker/db-init.sh` en `docker/backup.sh` toe, dus zo'n
   bestand komt nooit in een image: wat live staat blijft gelijk aan Git. Markdown binnen
   `backend/` of `frontend/` blijft geweigerd. Dit volgt de regel die `release.sh` al heeft.
2. **`release.sh` weigert vóór de merge wat de deploy zou weigeren.** Een release die toch niet
   kan deployen, eindigt dan met exit 2 ("er is niets gewijzigd") in plaats van exit 1 na de
   push. PromptManager telt een weigering niet als herstelronde.
3. **Eén Alembic-head als laag-1-test.** Twee migraties met dezelfde `down_revision` geven
   geen Git-conflict, maar wel twee heads; de migratie van de deploy faalt dan op `aimm-dev`.
   Een pytest-test zonder database vangt dat in `check.sh`, dus vóór de push.
4. **Een spec noemt geen migratienummer.** De spec zegt "een nieuwe migratie"; de bouwer kiest
   het volgende vrije nummer bij de bouw en past nummer en `down_revision` aan als een merge
   met `main` er een tweede head van maakt.

## Resultaat

1. **Deploy.** `scripts/deploy.sh` staat niet-gevolgde en gewijzigde `*.md` toe buiten de
   buildcontext (keuze 1). Andere wijzigingen blijven een weigering met exit 2. Het script
   krijgt een modus die alleen de voorwaarden controleert en niets wijzigt.
2. **Release.** `scripts/release.sh` draait die controlemodus in stap 1, vóór de merge
   (keuze 2). Faalt zij, dan eindigt de release met exit 2 en de reden van de deploy.
3. **Migraties.** Een test in de pytest-suite zonder database faalt bij meer dan één
   Alembic-head en noemt de heads in de melding (keuze 3).
4. **Regel.** De regels voor specs in de lus krijgen keuze 4, op één plek; de spec-voorbeelden
   die een nummer noemen, volgen niet met terugwerkende kracht.
5. **Documentatie.** De README beschrijft bij de release wat de hoofdmap mag bevatten.

## Budget

Herstelrondes: 3

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`), inclusief de nieuwe test.
2. **Deploy-controle**, in een wegwerpkopie van de hoofdmap, elk zonder iets te wijzigen:
   - een niet-gevolgde `.ai/features/x/spec.md`: de controle slaagt;
   - een niet-gevolgde `backend/notes.md`: exit 2 met het pad in de melding;
   - een gewijzigd `backend/`-bronbestand: exit 2.
3. **Release** met een niet-gevolgd `backend/notes.md` in de hoofdmap: exit 2, geen merge, geen
   push; `main` en `origin/main` blijven gelijk aan de stand ervoor.
4. **Migraties:** de test slaagt op `main`; met een tweede migratie met `down_revision` gelijk
   aan die van de laatste faalt zij en noemt zij beide revisies.
5. `verify-release` en `verify-deploy` eindigen met exit 0.

## Beoordeelbare acceptatie

- De toegestane paden volgen uit `.dockerignore` of zijn daar aantoonbaar aan gelijk; er is geen
  tweede lijst die kan afwijken zonder dat een test faalt.
- De controlemodus deelt zijn voorwaarden met de echte deploy; er is geen gekopieerde logica.
- De regel van keuze 4 staat op één plek en wordt vanuit het specsjabloon of de lusregel genoemd.

## Beschermde invarianten

- Wat live staat, is gelijk aan Git: geen ongecommit bestand komt in een image.
- `release.sh` pusht nooit met force en wijzigt bij exit 2 niets.
- `deploy.sh` blijft weigeren buiten de hoofdmap, buiten `main` en bij een afwijkende
  `origin/main`.
- `.ai/loop.json` blijft ongewijzigd.

## Acceptatietest eigenaar

Draai in de werkboom van de branch, met een wegwerpkopie van de hoofdmap zoals het verslag
beschrijft:

1. Zet een niet-gevolgde `.ai/features/proef/spec.md` neer en draai de deploy-controle.
   Verwacht: geslaagd, niets gewijzigd.
2. Zet een niet-gevolgde `backend/proef.md` neer en draai `sh scripts/release.sh <branch>`.
   Verwacht: exit 2 met dat pad in de melding; `git log -1 main` en `origin/main` onveranderd.
3. Draai `sh scripts/check.sh`. Verwacht: exit 0 en de migratietest in de uitvoer.
4. Bekijk de regel van keuze 4. Verwacht: één plek, met het voorbeeld van twee features en
   de volgende migratie.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Het mergen van `main` vóór de review, het regenereren van gegenereerde API-bestanden bij een
  conflict en checks na een releasemerge; dat is werk in PromptManager.
- Automatisch hernummeren van migraties; de bouwer doet het bij de merge, de test bewaakt het.
- Een release van een andere branch dan `main`.
