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
- Ruim vóór het verwijderen in de worktree je eigen Compose-project op met
  `docker compose down --volumes --rmi all`, nooit in de hoofdmap; PromptManager
  doet dat nog niet.
- Alleen documentatie of agentinstructies (`*.md`): direct op `main`, na controle
  van links.
- `.githooks/pre-commit` weigert commits op `main` met wijzigingen buiten `*.md`;
  het afronden van een merge (`MERGE_HEAD`) blijft toegestaan. Activeer de hook
  eenmalig per clone met `git config core.hooksPath .githooks` (geldt dan ook voor
  alle worktrees); omzeil hem niet met `--no-verify`.
- Push alleen `main`. Branches van worktrees blijven lokaal en gaan nooit naar de
  remote; CI draait na de push op `main` (dezelfde `check.sh`).

## Review en merge

- Laag 1 groen per commit. Toets vóór de review zelf de randgevallen en het opruimen
  van je wijziging; de review is een controle, geen zoektocht.
- Vóór de merge naar `main`: `check.sh` en `verify-*.sh` groen in de worktree, en een
  onafhankelijke review met eindoordeel PASS: door de andere agent (Claude ↔ Codex),
  of door Erwins reviewer in claude.ai als Erwin dat aangeeft. Een bouwer reviewt
  nooit zijn eigen werk. Na een FAIL beoordeelt de reviewer alleen het herstel.
- Gebruik `/review-changes` als reviewer en `/triage-code-review` als bouwer.
