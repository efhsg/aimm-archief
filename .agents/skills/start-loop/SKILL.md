---
name: start-loop
description: Start an AIMM spec review, implementation or bugfix loop in PromptManager and follow it live. Use when asked to start a loop or specreview for an AIMM folder, optionally with --focus.
---

Follow `.claude/skills/start-loop.md` from the AIMM repository root with the user's arguments.

Usage: `$start-loop [spec | implementation | bugfix] <directory> [--focus "topic"] [options] [--zonder-monitor]`

For live monitoring, follow `/opt/dev/pma/promptmanager/.agents/skills/loop-monitor/SKILL.md` from the PromptManager root with the returned run ID.
