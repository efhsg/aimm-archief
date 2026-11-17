---
name: commit-push
description: Commit de gestagede AIMM-wijzigingen; push alleen main vanuit de hoofdmap
---

# Commit and Push

Voor werk dat direct op `main` mag (`*.md`), en voor een losse commit op een branch. Een
aanroep autoriseert de commit en, op `main` in de hoofdmap, de push.

## Algoritme

1. Bekijk de staging (`git status --porcelain`, `git diff --staged`). Lege staging: meld
   het en stop. Voeg niets toe met `git add -A`.
2. Bericht: een expliciet bericht ongewijzigd, anders een Nederlands bericht volgens
   `.claude/rules/commits.md`. Gebruik `git commit -F <bestand>` of veilige quoting.
3. Commit met de normale hooks, nooit `--no-verify`.
4. Op `main` in de hoofdmap: `git push origin main` en controleer dat `main` gelijk is aan
   `origin/main`. Een featurebranch push je niet.
5. Bij een fout: onderzoek de toestand; geen herhaling, rebase of force-push zonder opdracht.

## Uitvoer

Branch, commit (hash en bericht) en push (remote-hash, overgeslagen of mislukt).
