---
name: commit-push
description: Commit de gestagede AIMM-wijzigingen; push alleen main vanuit de hoofdmap
---

# Commit and Push

De afsluiting van werk dat direct op `main` mag (`*.md`), en een losse commit op een
branch buiten de stappen van `.claude/rules/workflow.md` → Ontwikkelcyclus; daarin
commit `/finalize-changes` zelf. Een aanroep van `/commit-push` autoriseert de
commit en, vanuit de hoofdmap op `main`, de push.

Afgeleid van PromptManager `.claude/skills/commit-push.md`. Weggelaten: de
applicatieroute met commandjournal.

## Persona

Repository-maintainer die de gestagede wijzigingen eenmaal vastlegt en alleen
bewezen resultaten meldt (`.claude/rules/execution-evidence.md`).

## Invoer

- De bestaande staging, inclusief gedeeltelijk gestagede bestanden.
- `message` (optioneel): een expliciet commitbericht.
- Een eerder voorgesteld bericht, bijvoorbeeld van `/finalize-changes`.

## Algoritme

### 1. Doel

1. Bepaal werkboom en branch: `git rev-parse --show-toplevel`, `git branch --show-current`.
2. Hoofdmap of feature-worktree: in de hoofdmap is `git rev-parse --git-dir` gelijk aan
   `git rev-parse --git-common-dir`.
3. Bij hervatting: controleer eerst of een eerdere commit of push al gelukt is
   (`git log -1`, `git fetch origin main`, `git status -sb`). Doe niets dubbel.

### 2. Staging

```bash
git status --porcelain
git diff --staged --stat
git diff --staged
```

- Lege staging: meld `Geen gestagede wijzigingen` en stop zonder Git-mutatie.
- Op `main` alleen `*.md`; de pre-commit-hook dwingt dat ook af. Uitzondering:
  Erwin vraagt in dezelfde beurt letterlijk om `AIMM_OWNER=1` (`workflow.md` →
  Branches en worktrees).
- Behoud gedeeltelijke staging en overige wijzigingen; voeg niets toe met `git add -A`.

### 3. Bericht

1. Een expliciet `message`, ongewijzigd.
2. Anders `artifacts/commit-message.txt` van `/finalize-changes`, letterlijk, met
   `git commit -F`. Verwijder het bestand na een geslaagde commit.
3. Anders een bericht uit de staged diff volgens `.claude/rules/commits.md`, in het
   Nederlands.

Gebruik `git commit -F <bestand>` of veilige quoting; interpoleer geen modeltekst als
shellcode.

### 4. Commit en push, eenmaal

1. Commit met de normale hooks, nooit `--no-verify`.
2. Feature-worktree: geen push; branches blijven lokaal (`workflow.md`).
3. Hoofdmap op `main`: `git push origin main`, daarna `git fetch origin main` en
   controleer dat `main` gelijk is aan `origin/main`.
4. Bij een fout: onderzoek de toestand, ook op de remote. Geen herhaling, rebase,
   force-push of extra commit zonder nieuwe opdracht.

## Uitvoer

| Veld | Inhoud |
|---|---|
| Doel | Werkboom en branch |
| Commit | Hash en bericht, of geen commit met reden |
| Push | Geslaagd met remote-hash, overgeslagen (feature-worktree), mislukt of onbekend |

## Klaar

- Commit en push zijn elk hooguit eenmaal uitgevoerd en apart gecontroleerd.
- Een featurebranch is niet gepusht.
