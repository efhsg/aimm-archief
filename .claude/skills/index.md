# Skills Index

Commands in `.claude/commands/` roepen de skills aan; het skillbestand is de bron. Plakt
PromptManager onder de aanroep een eigen contract (bijvoorbeeld met `yii/`- of PHP-paden),
dan geldt het skillbestand van AIMM.

| Stap | Command | Wat | Wie |
|------|---------|-----|-----|
| 2 | `/review-changes` | Onafhankelijke review met PASS of FAIL | Reviewer, niet de bouwer |
| 3 | `/triage-code-review` | Review toetsen en geldige punten herstellen | ia |
| 4 | `/finalize-changes` | Bewijs, verslag, todo en commit op de branch | ia |
| 5–6 | `/merge-deploy` | Goedgekeurde branch releasen, verslag en opruimen | Gestart door Erwin |
| — | `/commit-push` | Commit `*.md` op `main` en push, of een losse branchcommit | Iedereen |
| — | `/module-review` | Eén module tegen haar contract; schrijft het moduleverslag | Eigen sessie op `main` |
| — | `/audit-config` | Snoeironde van het agentharnas; voorstel eerst | Iedereen |
| — | `/start-loop` | Start een lus via de PromptManager-MCP en volgt haar live | Erwin, of een agent op zijn verzoek; een specreview start een agent zelf |
| — | `/loop-monitor` | Volgt een lopende Loop live; de skill staat in PromptManager | Iedereen |
| — | `/loop-spec-focus` | Toetst na een Loop spec-helderheid en focus per stap; de skill staat in PromptManager | Iedereen |
| — | `/toets-principes` | Toetst wijziging, spec, run, module of skill aan de principes; noemt wat weg kan | Iedereen |
| — | `/controleer-analyse` | Controleert de laatste analyse en het rapport van één aandeel tegen primaire bronnen | Eigen sessie, niet de maker van de analyse |

De volgorde staat in [workflow.md](../rules/workflow.md#ontwikkelcyclus).
