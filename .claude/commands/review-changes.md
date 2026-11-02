---
allowed-tools: Read, Grep, Glob, Bash(git status:*), Bash(git diff:*), Bash(git log:*), Bash(git show:*), Bash(git merge-base:*), Bash(git rev-parse:*), Bash(git branch:*), Bash(git worktree list:*)
description: Review een AIMM-branch onafhankelijk op defecten en afspraken, met eindoordeel PASS of FAIL
label: Review Code Changes
min_level: standard
argument-hint: '[branch | base..sha] [herstel <vorige-sha>]'
---

# Review Changes

Lees `.claude/skills/review-changes.md` volledig en volg dat contract. Dit bestand
bevat alleen de aanroep; het skillbestand is de bron.

Je bent de reviewer, niet de bouwer. Wijzig geen bestanden en voer geen herstel uit.

## Task

$ARGUMENTS

Gebruik:

- `/review-changes` — de branch van de huidige worktree tegen `main`
- `/review-changes <branch>` of `/review-changes <base>..<sha>` — een expliciete scope
- `/review-changes herstel <vorige-sha>` — herbeoordeling na FAIL: alleen het herstel na `<vorige-sha>`
