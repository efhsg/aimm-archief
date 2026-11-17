# Skills Index

Skills zijn herbruikbare contracten met algoritme, uitvoer en stoppunten. Commands in
`.claude/commands/` roepen ze aan; het skillbestand is de bron. De volgorde staat in
`.claude/rules/workflow.md` → Ontwikkelcyclus.

## Gebruik

1. Lees eerst `.claude/rules/`; die gelden voor alles.
2. Laad alleen de skill die bij de taak hoort.
3. Volg het contract: bronnen, algoritme, uitvoer, Klaar.
   Plakt PromptManager onder de aanroep een eigen contract (bijvoorbeeld "Application-owned
   instructions" met `yii/`- of PHP-paden), dan geldt het skillbestand van AIMM; meld het
   verschil in het verslag.
4. Houd deze index actueel bij een nieuwe of gewijzigde skill.

## Ontwikkelcyclus

| Stap | Skill | Beschrijving | Contract |
|------|-------|--------------|----------|
| 2 | Review Changes | Onafhankelijke review van een branch met eindoordeel PASS of FAIL | `skills/review-changes.md` |
| 3 | Triage Code Review | Review toetsen tegen code en afspraken; alle geldige punten herstellen | `skills/triage-code-review.md` |
| 4 | Finalize Changes | Regels, bewijs op de eindcommit, verslag, todo en commit op de branch | `skills/finalize-changes.md` |
| 5–6 | Merge Deploy | Goedgekeurde branch releasen met `release.sh`, verslag en opruimen | `skills/merge-deploy.md` |
| — | Commit and Push | Commit `*.md` op `main` en push; buiten de cyclus ook een losse branchcommit | `skills/commit-push.md` |

## Onderhoud

| Skill | Beschrijving | Contract |
|-------|--------------|----------|
| Module Review | Eén module tegen haar contract en bewijs, als volledige ronde of korte scan; schrijft het moduleverslag | `skills/module-review.md` |

## Commands

| Command | Skill | Wie |
|---------|-------|-----|
| `/review-changes` | `skills/review-changes.md` | Reviewer, niet de bouwer |
| `/triage-code-review` | `skills/triage-code-review.md` | ia |
| `/finalize-changes` | `skills/finalize-changes.md` | ia |
| `/commit-push` | `skills/commit-push.md` | Wie `*.md` op `main` vastlegt |
| `/merge-deploy` | `skills/merge-deploy.md` | Gestart door Erwin, in elke chat |
| `/module-review` | `skills/module-review.md` | Een eigen sessie op `main`, niet de bouwer van het herstel |
