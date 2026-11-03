# Werkwijze

## Samenwerking

- Neem technische keuzes binnen de afgesproken richting zelf. Leg Erwin alleen
  echte keuzes voor: scope, risico of iets onomkeerbaars.
- Zoek bij een fout eerst de oorzaak en herstel die in één keer; stapel geen lagen op
  een symptoom.
- Wijzig afspraken bij hun eigenaar; kopieer geen regels naar andere documenten.

## Branches en worktrees

- Code via een branch, alleen in een eigen worktree; de hoofdmap blijft op `main`.
  Eén schrijvende run per map.
- Maak, bekijk en verwijder worktrees met de PromptManager-tool (`worktree/create`,
  `worktree/list`, `worktree/remove`), nooit met `git worktree`; dan ziet Erwin ze in
  het Worktrees-paneel. Verwijderen lukt pas na de merge en bewaart `artifacts/` zelf.
- `worktree/create` geeft de worktree via `.promptmanager/compose-setup.sh` een eigen
  `.env` en Compose-project ([README](../../README.md#promptmanager-worktree)). Staat
  de setup in `worktree/list` op `complete`, dan ruimt `worktree/remove` dat project
  zelf op. Anders ruim je vóór het verwijderen in de worktree je eigen Compose-project
  op met `docker compose down --volumes --rmi all`, nooit in de hoofdmap en nooit
  voor `aimm-dev`.
- Alleen documentatie of agentinstructies (`*.md`): direct op `main`, na controle
  van links.
- `.githooks/pre-commit` weigert commits op `main` met wijzigingen buiten `*.md`;
  het afronden van een merge (`MERGE_HEAD`) blijft toegestaan. Activeer de hook
  eenmalig per clone met `git config core.hooksPath .githooks` (geldt dan ook voor
  alle worktrees); omzeil hem niet met `--no-verify`.
- Push alleen `main`. Branches van worktrees blijven lokaal en gaan nooit naar de
  remote; CI draait na de push op `main` (dezelfde `check.sh`).

## Ontwikkelcyclus

De regie ligt in PromptManager. Eén implementatieagent (ia) bouwt een specificatie
zelfstandig af; Erwin geeft de review door en start de merge.

| # | Stap | Wie | Hoe |
|---|---|---|---|
| 1 | Worktree maken en de specificatie bouwen | ia; `worktree/create` zet de chat vanaf de volgende beurt in de nieuwe worktree | Het item uit het [plan van aanpak](../../project/aimm_plan_van_aanpak.md) met de opdracht in `project/opdrachten/<feature>.md` |
| 2 | Review | andere sessie, bij voorkeur een andere provider | `/review-changes` |
| 3 | Triage en herstel van alle geldige punten | ia | `/triage-code-review <review>` |
| 4 | Afronden | ia | `/finalize-changes` |
| 5 | Commit op de branch | ia | `/commit-push` |
| 6–7 | Merge, push, CI, deploy en opruimen, in één run | de chat van de ia, na "terug naar hoofdmap"; gestart door Erwin | `/merge-deploy <worktree>` |

- Laag 1 groen per commit. Toets vóór de review zelf de randgevallen en het opruimen
  van je wijziging; de review is een controle, geen zoektocht en geen poort.
- Een bouwer reviewt niet zijn eigen werk. Na het herstel volgt geen tweede review.
- Een opdracht beschrijft de eindtoestand, zodat "klaar" te controleren is.
- De ia maakt de worktree zelf en beëindigt dan zijn beurt. Pas in de volgende beurt
  werkt de chat in de worktree; controleer dat eerst met `git rev-parse --show-toplevel`.
- `/merge-deploy` draait in de chat die de worktree maakte: alleen die chat mag hem met
  `worktree/remove` verwijderen. Erwin klikt in die chat eerst "terug naar hoofdmap"
  bij de worktreemelding; de volgende prompt draait dan in de hoofdmap.
- Merge niet via de merge-back-knop van PromptManager: dan volgen push en deploy
  niet vanzelf, en kan een andere wijziging ertussen komen. `/merge-deploy` voert
  merge, push, CI, deploy en opruimen in vaste volgorde uit.
