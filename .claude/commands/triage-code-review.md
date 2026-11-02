---
allowed-tools: Read, Grep, Glob, Bash(git status:*), Bash(git diff:*), Bash(git log:*), Bash(git show:*), Bash(git merge-base:*), Bash(git rev-parse:*), Bash(git branch:*)
description: Beoordeel een externe codereview tegen de AIMM-code en -afspraken en scheid geldige van afgewezen punten
label: Triage Code Review
min_level: standard
argument-hint: '{geplakte review}'
---

# Triage Code Review

Lees `.claude/skills/triage-code-review.md` volledig en volg dat contract. Dit
bestand bevat alleen de aanroep; het skillbestand is de bron.

Je bent de bouwer die een externe review verwerkt. Deze triage wijzigt geen code.

## Task

Beoordeel de volgende externe codereview kritisch tegen de actuele code en de
AIMM-afspraken. Classificeer elk punt als afgewezen of geldig, met bewijs.

$ARGUMENTS
