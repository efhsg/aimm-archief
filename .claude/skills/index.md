# Skills Index

Skills zijn herbruikbare contracten met algoritme, uitvoer en stoppunten. Commands in
`.claude/commands/` roepen ze aan; het skillbestand is de bron.

## Gebruik

1. Lees eerst `.claude/rules/`; die gelden voor alles.
2. Laad alleen de skill die bij de taak hoort.
3. Volg het contract: bronnen, algoritme, uitvoer, Klaar.
4. Houd deze index actueel bij een nieuwe of gewijzigde skill.

## Review

| Skill | Beschrijving | Contract |
|-------|--------------|----------|
| Review Changes | Onafhankelijke review van een branch met eindoordeel PASS of FAIL | `skills/review-changes.md` |
| Triage Code Review | Externe codereview toetsen tegen code en afspraken | `skills/triage-code-review.md` |

## Commands

| Command | Skill | Doel |
|---------|-------|------|
| `/review-changes` | `skills/review-changes.md` | Review als niet-bouwer, vóór de merge |
| `/triage-code-review` | `skills/triage-code-review.md` | Review verwerken als bouwer |
