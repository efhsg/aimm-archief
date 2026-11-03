---
name: finalize-changes
description: Rond een AIMM-wijzigingsset af: regels, bewijs op de eindcommit, verslag en todo, staging en commitbericht
---

# Finalize Changes

Stap 4 van `.claude/rules/workflow.md` → Ontwikkelcyclus. Maak een wijzigingsset klaar
voor `/commit-push`: toets de opdracht en de regels, zorg dat het bewijs bij de
eindstand hoort, werk verslag en todo bij en stage het resultaat. Een gevonden
probleem los je op en daarna toets je opnieuw.

Afgeleid van PromptManager `.claude/skills/finalize-changes.md`. Weggelaten:
spec-archivering, Jev-testselectie en het applicatiejournaal; AIMM kent die niet.

## Persona

Implementatieagent die zijn eigen werk afmaakt. Claimt alleen wat aantoonbaar is
uitgevoerd (`.claude/rules/execution-evidence.md`) en omzeilt geen falende controle.

## Bronnen

- De opdracht: `project/opdrachten/<feature>.md` en het item in het plan van aanpak.
- `.claude/rules/`: vooral `coding-standards.md`, `testing.md`, `security.md`.
- De brontabel in `.claude/skills/review-changes.md` → Bronnen, voor de gewijzigde paden.

## Algoritme

### 1. Scope

1. Bepaal werkboom en branch: `git rev-parse --show-toplevel`, `git branch --show-current`.
   Code hoort in een feature-worktree; op `main` alleen `*.md` (`workflow.md` → Branches en worktrees).
2. Bepaal de wijzigingsset: `git merge-base main HEAD`, `git log --oneline <base>..HEAD`,
   `git status --porcelain` en `git diff --stat <base>`.
3. Bij hervatting: lees de actuele Git-toestand en het verslag; ga verder bij de
   eerste stap waarvan het resultaat nog niet is vastgelegd.

### 2. Opdracht en regels

1. Loop de eindtoestand uit de opdracht na, punt voor punt. Ontbreekt iets, bouw het af.
2. Toets de gewijzigde paden aan de regels die de brontabel aanwijst. Herstel een
   overtreding bij de oorzaak.
3. Geen geheimen, `.env`, echte leveranciersdata of ruwe EODHD-antwoorden in de
   wijzigingsset (`security.md`); die horen in `artifacts/`.
4. Is er een triage, dan zijn alle geldige punten hersteld of met reden een todo-punt.

### 3. Bewijs op de eindstand

1. Commit eerst de codewijzigingen die nog open staan op de branch, zodat het bewijs
   aan een commit hangt.
2. Bepaal welke controles nodig zijn met `sh scripts/verify-select.sh` (paden uit
   `git diff --name-only main...HEAD`) en draai de commando's die het afdrukt. Draai
   niet standaard alle verify-scripts.
3. Hergebruik een log alleen als het de huidige commit en een schone werkboom noemt,
   of als sindsdien uitsluitend `*.md` is gewijzigd. Draai anders opnieuw.
4. Faalt een controle: zoek de oorzaak, herstel die, commit en draai opnieuw. Ga pas
   verder als alles groen is.

### 4. Verslag en todo

1. Werk in `project/aimm_implementation_report.md` de sectie van deze taak bij:
   commando, exitstatus, logpad en open punten per controle; geen kopie van logs.
2. Werk `project/aimm_todo.md` bij met status en een verwijzing, geen bewijsdetails.
3. Controleer de links in de gewijzigde Markdown.

### 5. Stagen en bericht

1. Stage alleen wat bij deze taak hoort. Laat andere wijzigingen ongemoeid; gebruik
   geen `git add -A` als oplossing.
2. Stel een commitbericht voor volgens `.claude/rules/commits.md`.

## Uitvoer

| Veld | Inhoud |
|---|---|
| Werkboom en branch | Pad en branch |
| Opdracht | Eindtoestand gehaald, of wat ontbreekt |
| Bewijs | Per controle: commando, commit, exit, logpad |
| Gestaged | Bestanden |
| Commitbericht | Voorstel |
| Open | Wat niet is opgelost, met reden en eigenaar |

Binnen de ontwikkelcyclus ga je daarna direct door met `/commit-push`.

## Stoppunten

- Een controle blijft falen na herstel van de gevonden oorzaak, of het herstel vraagt
  een andere afspraak (scope, risico of iets onomkeerbaars): meld oorzaak, bewijs en
  het ontbrekende besluit, en eindig met:

  ```text
  Besluit nemen / Stoppen?
  ```

## Klaar

- De eindtoestand uit de opdracht is gehaald of het verschil staat onder Open.
- `check.sh` en de benodigde `verify-*.sh` zijn groen op de eindcommit, met logpad.
- Verslag en todo zijn bijgewerkt en gestaged; er is een commitbericht.
- Geen controle overgeslagen of als geslaagd gemeld zonder log.
