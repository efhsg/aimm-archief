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

Dit commando draait in PromptManager bewust op een licht model (effort low). Het
controleert, draait ontbrekende controles en staget; het bouwt en herstelt niet.
Ontbreekt iets of faalt iets, dan stopt het met een lijst. De ia herstelt dat in een
gewone beurt en roept `/finalize-changes` daarna opnieuw aan.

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

1. Loop de eindtoestand uit de opdracht na, punt voor punt, en zoek in het verslag het
   bewijs per punt. Ontbreekt bewijs: noteer het punt voor de stoplijst.
2. Toets de gewijzigde paden aan de regels die de brontabel aanwijst. Een overtreding
   gaat op de stoplijst; herstel haar niet zelf.
3. Geen geheimen, `.env`, echte leveranciersdata of ruwe EODHD-antwoorden in de
   wijzigingsset (`security.md`); die horen in `artifacts/`.
4. Is er een triage, dan zijn alle geldige punten hersteld of met reden een todo-punt.

### 3. Bewijs op de eindstand

1. Staan er nog niet-gecommitte codewijzigingen, dan gaat dat op de stoplijst: bewijs
   hoort bij een commit.
2. Bepaal welke controles nodig zijn met `sh scripts/verify-select.sh` (paden uit
   `git diff --name-only main...HEAD`) en draai de commando's die het afdrukt. Draai
   niet standaard alle verify-scripts.
3. Hergebruik een log alleen als het de huidige commit en een schone werkboom noemt,
   of als sindsdien uitsluitend `*.md` is gewijzigd. Draai anders opnieuw.
4. Ontbreekt een geldig log, draai die controle dan in de voorgrond. Faalt ze, dan gaat
   ze met logpad op de stoplijst; zoek of herstel de oorzaak niet zelf.
5. Is de stoplijst niet leeg, stop dan hier (zie Stoppunten).

### 4. Verslag en todo

1. Werk in `project/aimm_implementation_report.md` de sectie van deze taak bij:
   commando, exitstatus, logpad en open punten per controle; geen kopie van logs.
2. Werk `project/aimm_todo.md` bij met status en een verwijzing, geen bewijsdetails.
3. Controleer de links in de gewijzigde Markdown.

### 5. Stagen en bericht

1. Stage alleen wat bij deze taak hoort. Laat andere wijzigingen ongemoeid; gebruik
   geen `git add -A` als oplossing.
2. Schrijf het commitbericht volgens `.claude/rules/commits.md` naar
   `artifacts/commit-message.txt`; `/commit-push` gebruikt dat bestand letterlijk.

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

- De stoplijst is niet leeg: meld per punt wat ontbreekt of faalt, met logpad, en
  eindig met:

  ```text
  Herstellen / Stoppen?
  ```

  "Herstellen" is een opdracht aan de ia in een gewone beurt, niet aan dit commando.

## Klaar

- De eindtoestand uit de opdracht is gehaald of het verschil staat onder Open.
- `check.sh` en de benodigde `verify-*.sh` zijn groen op de eindcommit, met logpad.
- Verslag en todo zijn bijgewerkt en gestaged; er is een commitbericht.
- Geen controle overgeslagen of als geslaagd gemeld zonder log.
