# AGENTS.md — Agentconfiguratie AIMM

Dit bestand configureert **Codex** en **Antigravity** voor de AIMM-repository.
Claude Code leest `CLAUDE.md` direct. Andere agenttools worden niet gebruikt.

## Eén bron

Alle configuratie, regels en patronen staan in [CLAUDE.md](CLAUDE.md). Lees en volg
dat bestand volledig aan het begin van elk gesprek, ook bij vragen en advies zonder
codewijziging.

Regels: `.claude/rules/`
Projectconfiguratie: [`.claude/config/project.md`](.claude/config/project.md)

## Snelle verwijzing

- Laag 1 (ook CI): `sh scripts/check.sh` vanuit de worktree-root; overige
  commando's in [project.md → Commando's](.claude/config/project.md#commandos)
- Slash commands: [`.claude/skills/index.md`](.claude/skills/index.md)
