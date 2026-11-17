---
name: finalize-changes
description: Rond een AIMM-wijzigingsset af: regels, bewijs op de eindcommit, verslag, todo en commit
---

# Finalize Changes

Stap 4 van `.claude/rules/workflow.md` → Ontwikkelcyclus. Maak een wijzigingsset klaar
voor `/merge-deploy`: toets de opdracht en de regels, zorg dat het bewijs bij de
eindstand hoort, werk verslag en todo bij en commit het resultaat op de branch.

Afgeleid van PromptManager `.claude/skills/finalize-changes.md`. Weggelaten:
spec-archivering, Jev-testselectie en het applicatiejournaal; AIMM kent die niet.

Dit commando draait in PromptManager bewust op een licht model (effort low). Het
controleert, draait ontbrekende controles en commit verslag en todo; het bouwt en
herstelt niet.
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
   In een feature-worktree: `worktree/list` toont voor deze worktree `created_by_this_chat`
   `true`. Anders stop je vóór enige wijziging: afronden hoort bij de chat van de ia
   (`workflow.md` → Ontwikkelcyclus), niet bij een reviewsessie.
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
2. Bepaal welke controles bij de branch horen met `sh scripts/verify-select.sh` en
   vergelijk die met het bestaande bewijs. Voer de afgedrukte lijst niet automatisch uit.
3. Toets de geldigheid volgens [Bestaand bewijs eerst](../rules/testing.md#bestaand-bewijs-eerst).
   Ook Laag 1 blijft geldig na alleen Markdown-wijzigingen; het vaste `check.sh` in
   de selectoruitvoer is geen reden voor een nieuwe run. Afronden herhaalt geen
   geslaagde bouw- of herstelronde.
4. Ontbreekt een geldig log, draai alleen die controle in de voorgrond, binnen de
   geldende uitvoeringsrechten. In de lus draait de server zijn controles. Faalt ze, dan gaat
   ze met logpad op de stoplijst; zoek of herstel de oorzaak niet zelf.
5. Is de stoplijst niet leeg, stop dan hier (zie Stoppunten).

### 4. Verslag en todo

1. Werk in `project/aimm_implementation_report.md` de sectie van deze taak bij:
   commando, exitstatus, logpad en open punten per controle; geen kopie van logs.
2. Werk `project/aimm_todo.md` bij met status en een verwijzing, geen bewijsdetails.
3. Controleer de links in de gewijzigde Markdown.

### 5. Stagen en commit

1. Stage alleen wat bij deze taak hoort. Laat andere wijzigingen ongemoeid; gebruik
   geen `git add -A` als oplossing.
2. Feature-worktree: commit met een bericht volgens `.claude/rules/commits.md`, met de
   normale hooks; geen push. Is er niets gestaged, dan volgt geen commit.
3. Op `main` (alleen `*.md`): schrijf het commitbericht naar
   `artifacts/commit-message.txt`; `/commit-push` commit en pusht daarna.

## Uitvoer

| Veld | Inhoud |
|---|---|
| Werkboom en branch | Pad en branch |
| Opdracht | Eindtoestand gehaald, of wat ontbreekt |
| Bewijs | Per controle: commando, commit, exit, logpad |
| Commit | Hash en bericht op de branch, of geen commit met reden |
| Open | Wat niet is opgelost, met reden en eigenaar |

Binnen de ontwikkelcyclus is de volgende stap `/merge-deploy`, door Erwin in deze chat.

## Stoppunten

- Deze chat heeft de worktree niet gemaakt: meld dat `/finalize-changes` in de chat
  van de ia moet draaien en stop zonder keuze.
- De stoplijst is niet leeg: meld per punt wat ontbreekt of faalt, met logpad, en
  eindig met:

  ```text
  Herstellen / Stoppen?
  ```

  "Herstellen" is een opdracht aan de ia in een gewone beurt, niet aan dit commando.

## Klaar

- De eindtoestand uit de opdracht is gehaald of het verschil staat onder Open.
- Voor `check.sh` en de benodigde `verify-*.sh` is geldig bewijs voor de eindstand,
  met geteste versie en logpad; hergebruik volgt `testing.md`.
- Verslag en todo zijn bijgewerkt en gecommit op de branch (op `main`: gestaged, met
  een commitbericht voor `/commit-push`).
- Geen controle overgeslagen of als geslaagd gemeld zonder log.
