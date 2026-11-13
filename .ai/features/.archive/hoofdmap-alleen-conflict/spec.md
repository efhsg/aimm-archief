# Alleen een conflict in de hoofdmap blokkeert release en deploy

**Sluit:** geen acceptatie-ID. Verbetering van de werkwijze.
**Status:** opgesteld op 12 november 2026; besluit Erwin dezelfde dag, klaar voor de lus van
PromptManager.
**Besluit:** Erwin, 12 november 2026: ongecommitte wijzigingen blokkeren alleen bij een
conflict. De regel staat in [workflow → Branches en worktrees](../../../../.claude/rules/workflow.md#branches-en-worktrees).
**Bronnen:** [README → release](../../../../README.md#release-voor-de-lus-van-promptmanager),
`.dockerignore` (de buildcontext).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Aanleiding

`release.sh` en `deploy.sh` weigeren nu elke ongecommitte of ongevolgde wijziging in de
hoofdmap buiten Markdown, ook als die niets met de merge of de deploy te maken heeft. Een
release liep daardoor eerder vast op een ongevolgd bestand. Volgens de nieuwe regel blokkeert
alleen een conflict: de handeling schrijft hetzelfde pad, of het pad gaat mee in wat gebouwd of
gedeployd wordt.

## Resultaat

1. **Deploy-invoer.** Eén gedeelde definitie van wat de deploy gebruikt: de buildcontext uit
   `.dockerignore` (elk pad, ook Markdown), `compose.yaml` en alles onder `docker/`. Een
   ongecommit of ongevolgd pad daarin is een conflict.
2. **`scripts/deploy.sh`** weigert alleen nog bij een conflicterend pad volgens punt 1. Andere
   ongecommitte bestanden blijven staan en worden niet aangeraakt. Dit is een beschermd pad.
3. **`scripts/release.sh`** weigert, voor zowel een branchmerge als `--revert`, alleen nog als
   een ongecommit of ongevolgd pad door de merge of revert wordt geschreven, of in de
   deploy-invoer valt. Dit is een beschermd pad.
4. **De melding** noemt bij een weigering de conflicterende paden (hooguit twintig) en of het om
   de merge of de deploy-invoer gaat.
5. **Documentatie.** README → "Wat de hoofdmap mag bevatten" beschrijft de nieuwe regel en
   verwijst naar de workflow. Zoek met `grep` ook andere plekken die "schone hoofdmap" of een
   gelijke voorwaarde beschrijven (`ARCHITECTURE.md`, `project/*.md`, `.claude/`) en werk ze bij.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. `sh scripts/verify-release.sh` eindigt met exit 0 en bevat deze nieuwe gevallen:
   - een ongevolgd bestand buiten de deploy-invoer dat geen Markdown is (bijvoorbeeld
     `scripts/proef.sh`) houdt een branchrelease niet tegen en blijft onveranderd staan;
   - een ongecommitte wijziging in `backend/` laat de release weigeren vóór de merge, met dat
     pad in de melding;
   - een ongecommitte Markdown in de buildcontext (bijvoorbeeld `frontend/LEESMIJ.md`) laat de
     release weigeren;
   - bij `--revert` houdt een ongevolgd bestand buiten de deploy-invoer de revert niet tegen.
3. De bestaande gevallen van `verify-release.sh` blijven groen.

## Beoordeelbare acceptatie

- De deploy-invoer is op één plek gedefinieerd en wordt door beide scripts gebruikt.
- Geen nieuwe dependency; geen wijziging buiten de twee scripts, hun verify en de documentatie.

## Beschermde invarianten

- `main` gelijk aan of voor op `origin/main`, de voorcontrole van de deploy, `check.sh` op het
  mergeresultaat en het terugdraaien bij een rode `check.sh` of push blijven zoals nu.
- Een weigering wijzigt niets: geen merge, geen push, geen bestand.
- Ongecommitte bestanden die de release laat staan, zijn na de release byte voor byte gelijk.
- De beschermde paden uit `.ai/loop.json` wijzigen alleen zoals in Resultaat; de lus legt de
  diff eerst aan Erwin voor. Niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

1. Draai in de worktree van de branch `sh scripts/verify-release.sh`. Verwacht: exit 0, en in de
   uitvoer de vier nieuwe gevallen uit Meetbare acceptatie 2 als geslaagd.

Akkoord als de stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- De archivering van de lus in PromptManager; die krijgt een eigen spec in de PromptManager-repository.
- Ongecommitte wijzigingen in een feature-worktree; daar blijft een schone werkboom de regel voor
  de verify-scripts (`verify-lib.sh`).
