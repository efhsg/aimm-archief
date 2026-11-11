# Releasebeveiliging — Releases die niet halverwege of op een migratie stranden

**Status:** opgesteld op 11 november 2026, herzien na review 1; ter beoordeling door Erwin.
Erwin beoordeelt de richting van Resultaat 1 tot en met 4; de lus legt de diff van de
beschermde scripts `release.sh` en `deploy.sh` vooraf aan hem voor.
**Aanleiding:** op 11 november 2026 strandde de release van looprun 119 (F2.8 zoeken) na de
merge en de push: `deploy.sh` weigerde een niet-gevolgde spec in de hoofdmap, terwijl
`release.sh` ongecommitte Markdown toestaat. `main` en `origin/main` hadden de feature, `aimm-dev`
niet; de lus verbruikte twee herstelrondes en een geslaagde review. Met meer parallelle lussen
komen daar twee risico's bij: twee features die elk migratie `0016` maken, en specs die dat
nummer vooraf vastleggen.
**Bronnen:** `scripts/release.sh`, `scripts/deploy.sh`, `.dockerignore`,
`scripts/verify-release.sh`, `scripts/verify-deploy.sh`;
[testing](../../../../.claude/rules/testing.md); [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Markdown buiten de buildcontext.** `scripts/deploy.sh` staat niet-gevolgde en gewijzigde
   `*.md` toe buiten de buildcontext. `.dockerignore` laat alleen `backend/`, `frontend/`,
   `docker/db-init.sh` en `docker/backup.sh` toe, dus zo'n bestand komt nooit in een image en
   wat live staat blijft gelijk aan Git. Markdown binnen `backend/` of `frontend/` en elke
   andere wijziging blijven een weigering met exit 2. Dit volgt de regel die `release.sh` al
   heeft; `release.sh` blijft weigeren als lokale Markdown hetzelfde bestand raakt als de merge.
2. **Voorcontrole per fase.** `scripts/deploy.sh` krijgt een modus die alleen controleert:
   hoofdmap, branch `main`, geen gekoppelde worktree, schone werkmap volgens Resultaat 1 en, bij
   een release, de back-upverplichting van `--require-backup`. Die modus bouwt, start, migreert
   en back-upt niets; alleen `git fetch` mag de remote-tracking-ref bijwerken. Zij eist niet
   dat `main` gelijk is aan `origin/main`. `scripts/release.sh` draait die modus in stap 1, vóór
   de merge, en eindigt bij een weigering met exit 2 en de reden van de deploy. Zo weigert een
   release die niet kan deployen vóór de push, terwijl de bestaande hervatting blijft werken:
   een `main` met precies de bedoelde, nog niet gepushte merge gaat door naar check, push en
   deploy. Andere niet-gepushte commits blijven geweigerd. De echte deploy eist na de push nog
   steeds dat `main` gelijk is aan `origin/main`.
3. **Migraties.** Een test in de pytest-suite zonder database faalt tenzij er precies één
   Alembic-head is en alle revisie-ID's uniek zijn. De melding noemt de botsende ID's of de
   heads met hun bestanden. Er komt geen eigen migratieframework.
4. **Lusregel.** [Lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager)
   krijgt één regel: een spec zegt "een nieuwe migratie" en noemt geen nummer; de bouwer kiest
   het volgende vrije nummer bij de bouw en past nummer en `down_revision` aan als een merge met
   `main` een botsing geeft. Hij wijzigt alleen zijn eigen, nog niet uitgeleverde migratie.
5. **Bestaande check blijft.** `release.sh` blijft `check.sh` op het mergeresultaat draaien
   vóór de push. Daarmee vangt de test van Resultaat 3 botsende migraties vóór push en deploy;
   een rood resultaat maakt de lokale merge ongedaan (exit 1), zoals nu.
6. **Documentatie.** De README beschrijft bij de release wat de hoofdmap mag bevatten.

## Budget

Herstelrondes: 3

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`), inclusief de migratietest.
2. **Migratietest**, met tijdelijke migratiebestanden in de test zelf:
   - de keten op `main` slaagt;
   - twee bestanden met dezelfde nieuwe `revision` en dezelfde voorganger falen, met de ID en
     beide paden in de melding;
   - twee verschillende opvolgers van dezelfde revisie falen, met beide heads;
   - een lege keten (nul heads) faalt.
3. **`verify-deploy`** eindigt met exit 0, met:
   - de bestaande weigering van een gewijzigd `README.md` omgezet in een positieve proef: een
     gewijzigd `README.md` en een niet-gevolgde `.ai/features/proef/spec.md` laten de deploy
     slagen, en beide bestanden blijven inhoudelijk gelijk;
   - een niet-gevolgde `backend/notes.md`: exit 2 met het pad in de melding, niets gewijzigd;
   - de controlemodus: bij beide gevallen dezelfde uitkomst als de deploy, zonder build,
     containerstart, migratie of back-upaanvraag.
4. **`verify-release`** eindigt met exit 0, met:
   - een release met dezelfde gewijzigde en niet-gevolgde Markdown buiten de buildcontext: de
     release slaagt en `main` = `origin/main` = de gedeployde SHA;
   - een release met een niet-gevolgde `backend/notes.md`: exit 2, geen merge, geen push;
   - de bestaande hervatting na een merge zonder push: dezelfde merge-SHA, `check.sh`, push en
     één deploy, ook als de voorcontrole draait;
   - een `main` met een andere niet-gepushte commit naast de merge: exit 2;
   - het bestaande geval `check.sh` rood: lokale merge ongedaan, exit 1.

## Beoordeelbare acceptatie

- De toegestane paden volgen uit `.dockerignore` of zijn daar aantoonbaar aan gelijk; er is
  geen tweede lijst die kan afwijken zonder dat een test faalt.
- De controlemodus deelt zijn voorwaarden met de echte deploy; er is geen gekopieerde logica.
- De lusregel van Resultaat 4 staat op één plek.

## Beschermde invarianten

- Wat live staat, is gelijk aan Git: geen ongecommit bestand komt in een image.
- `release.sh` pusht nooit met force en wijzigt bij exit 2 niets.
- De echte deploy blijft weigeren buiten de hoofdmap, buiten `main` en bij een `main` die
  afwijkt van `origin/main`.
- `.ai/loop.json` blijft ongewijzigd.

## Acceptatietest eigenaar

De technische gevallen staan in Meetbare acceptatie en draaien in `check.sh`,
`verify-deploy` en `verify-release`. Deze test controleert alleen wat die niet bewijzen. Draai
in de werkboom van de branch:

1. `grep -n "nieuwe migratie" .claude/rules/workflow.md`. Verwacht: één regel onder
   "Lus van PromptManager" die zegt dat een spec geen migratienummer noemt en dat de bouwer
   het nummer kiest en aanpast.
2. `grep -n -i "markdown" README.md`. Verwacht: bij de release een uitleg dat ongecommitte
   Markdown buiten `backend/` en `frontend/` de release en de deploy niet tegenhoudt.

Akkoord als beide stappen de verwachte uitkomst hebben.

## Buiten deze opdracht

- Een extra checkronde in PromptManager na een releasemerge, het mergen van `main` vóór de
  review en het opnieuw maken van gegenereerde API-bestanden; dat is de PromptManager-spec
  `loop-parallel-release`. De bestaande check van `release.sh` blijft (Resultaat 5).
- Automatisch hernummeren van migraties; de bouwer doet het bij de merge, de test bewaakt het.
- Een release van een andere branch dan `main`.
