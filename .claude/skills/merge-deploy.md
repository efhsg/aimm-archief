---
name: merge-deploy
description: Merge een goedgekeurde AIMM-branch en deploy hem naar aimm-dev met scripts/release.sh
---

# Merge Deploy

Stap 5–6 van `.claude/rules/workflow.md` → Ontwikkelcyclus. Erwin start `/merge-deploy
<branch>` als de branch is goedgekeurd. Dat autoriseert de merge, de push, de deploy van
aimm-dev, de DOC-commit op `main` en het opruimen van de worktree.

## Algoritme

1. **Release.** Draai `scripts/release.sh` in de hoofdmap, in de PromptManager-runner;
   alleen daar staan `uv`, de Docker Engine van aimm-dev en de Git-sleutel. In de runner:
   `sh scripts/release.sh <branch>`. Vanaf de host:

   ```sh
   docker exec -u appuser -w /projects/aim/aimm promptmanager-pma_queue-1 \
       sh scripts/release.sh <branch>
   ```

   Het script controleert vooraf, merget, pusht en deployt. Het is
   herhaalbaar ([README](../../README.md#release-voor-de-lus-van-promptmanager)). Het duurt
   enkele minuten; meld dat vooraf. Leid de uitvoer niet om: het script schrijft zelf
   `artifacts/release-<UTC>.log`. Is de
   exitcode niet 0, stop dan en meld de exitcode, de laatste regels en het logpad. Exit 3
   betekent: werk de branch bij met `main`.
2. **Verslag en todo.** Voeg aan `project/aimm_implementation_report.md` een korte sectie
   toe met de merge-commit, het release-log en de regel `DEPLOY GESLAAGD`. Werk
   `project/aimm_todo.md` bij. Staat de opdracht in `.ai/features/<naam>/` of
   `.ai/bugfix/<naam>/`, verplaats die map dan met `git mv` naar `.archive/<naam>/` in
   dezelfde bovenmap en pas relatieve links aan, ook die in de map zelf. Commit als
   `DOC:` op `main` en push.
3. **Opruimen.** Verwijder de worktree met PromptManager `worktree/remove`. Ontbreekt die
   tool, laat de worktree dan staan en meld dat Erwin hem in het Worktrees-paneel
   verwijdert.

## Uitvoer

Merge-commit, release-log, deployregel, DOC-commit (gepusht) en de stand van de worktree.
