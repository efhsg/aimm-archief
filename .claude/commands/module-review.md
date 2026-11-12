---
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(git status:*), Bash(git diff:*), Bash(git log:*), Bash(git show:*), Bash(git rev-parse:*), Bash(git merge-base:*), Bash(git grep:*), Bash(sh scripts/verify-select.sh:*), Bash(date:*), Bash(wc:*)
description: Beoordeel één AIMM-module tegen haar contract en bewijs, als volledige ronde of korte scan
label: Module Review
min_level: standard
argument-hint: '<module> [volledig | scan]'
---

# Module Review

Lees `.claude/skills/module-review.md` volledig en volg dat contract. Dit bestand
bevat alleen de aanroep; het skillbestand is de bron.

Schrijf alleen `project/onderhoud/<module>.md`. Wijzig geen code, tests of andere
documentatie en commit niets.

## Task

$ARGUMENTS

Gebruik:

- `/module-review <module>` — een scan als er een moduleverslag is, anders een volledige ronde
- `/module-review <module> volledig` of `/module-review <module> scan` — expliciete modus
