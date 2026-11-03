# Opdracht — Compose-setup voor PromptManager-worktrees

**Status:** klaar om te bouwen (3 november 2026).
**Cyclus:** [Ontwikkelcyclus](../../.claude/rules/workflow.md#ontwikkelcyclus), stap 1.
**Branch:** `feature/compose-setup`, in een eigen worktree (`worktree/create`).
**Mergevolgorde:** na `feature/f2.6-eodhd-import`. Is F2.6 eerder gemerged, werk deze
worktree dan bij en draai de controles opnieuw vóór `/merge-deploy`.

## Doel

AIMM is in PromptManager een project met stack Compose. PromptManager voert bij het
maken van een worktree `sh .promptmanager/compose-setup.sh <naam>` uit en ruimt bij
`worktree/remove` het Compose-project met die naam op. Dat script ontbreekt; elke
nieuwe worktree meldt nu "Setup failed: Compose setup". Lever het script, zodat
een worktree meteen een eigen `.env` heeft en het opruimen automatisch gaat.

## Contract van PromptManager

Bron, alleen lezen: `docs/techdoc/worktree-details.md` (compose-stack) en
`yii/services/worktree/ComposeSetupRunner.php` in PromptManager.

- PromptManager roept het script aan met de worktreeroot als werkmap, zonder
  `COMPOSE_PROJECT_NAME`, `COMPOSE_PROFILES` en `COMPOSE_FILE` in de omgeving.
- Daarna moet `docker compose config --format json` de naam `<naam>` geven, en er mogen
  geen containers met het projectlabel zijn. Het script start dus niets.
- Exit 0 is geslaagd. Opnieuw draaien geeft hetzelfde resultaat.
- Het opruimen verwijdert gebouwde images per tag. Een image mag dus geen vaste naam
  hebben die de hoofdmap of een andere worktree ook gebruikt; controleer dat in
  `compose.yaml`.

## Gedrag

- Weiger altijd in de hoofdmap (`git rev-parse --git-dir` gelijk aan
  `--git-common-dir`): daar draait aimm-dev.
- Geen `.env`: `sh docker/setup-env.sh --project <naam>`.
- `.env` met `COMPOSE_PROJECT_NAME=<naam>`: `sh docker/setup-env.sh`, die alleen
  ontbrekende waarden aanvult.
- `.env` met een andere naam (bijvoorbeeld gekopieerd van de hoofdmap): hernoem hem naar
  `.env.voor-compose-setup` en maak een nieuwe zoals hierboven. Wis niets.
- Ongeldige of ontbrekende `<naam>`: exit 2 met de gebruiksregel.
- Geen geheimen in de uitvoer; PromptManager bewaart de laatste uitvoer bij een fout.

## Aanpassen

- `README.md`: kort, bij de worktree-instructies.
- `.claude/rules/workflow.md` (Branches en worktrees) en `.claude/skills/merge-deploy.md`
  stap 8: de handmatige `docker compose down --volumes --rmi all` vervalt voor een
  worktree met een geslaagde compose-setup, want dan ruimt PromptManager op bij
  `worktree/remove`. Zonder geslaagde setup blijft de handmatige stap.

## Verificatie

- `sh scripts/check.sh`.
- Een kleine `scripts/verify-compose-setup.sh` in een wegwerpclone of tijdelijke
  worktree: geen `.env`, dezelfde naam opnieuw, een andere naam (met de hernoemde
  `.env.voor-compose-setup`), weigering in de hoofdmap, en daarna telkens
  `docker compose config --format json` met de juiste naam en nul containers.
  Leg SHA en werkboom vóór en na vast zoals `verify-f2.1.sh`. Ruim alles op.
- In de eigen worktree: **Retry Setup** in het Worktrees-paneel geeft status
  `complete`. Kan de ia die knop niet zelf gebruiken, dan vraagt hij Erwin één klik
  en legt hij de status vast.
- `verify-1b.sh`, `verify-deploy.sh` en `verify-backup.sh` blijven groen; breid
  `verify-1b.sh` niet uit.

## Eindtoestand

- [ ] `.promptmanager/compose-setup.sh` voldoet aan het contract en weigert in de hoofdmap.
- [ ] Retry Setup in de eigen worktree geeft `complete`; een tweede run geeft hetzelfde resultaat.
- [ ] Geen gedeelde image-tags tussen projecten.
- [ ] README, `workflow.md` en `merge-deploy.md` bijgewerkt.
- [ ] `check.sh`, `verify-compose-setup.sh` en de bestaande verify-scripts groen op de eindcommit.
- [ ] Verslag en todo bijgewerkt; daarna review, triage, `/finalize-changes` en `/commit-push` volgens de cyclus.
