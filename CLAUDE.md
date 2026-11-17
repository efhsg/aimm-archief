# CLAUDE.md — Agentconfiguratie AIMM

Dit bestand configureert **Claude Code, Codex en Antigravity** voor de
AIMM-repository; [AGENTS.md](AGENTS.md) verwijst hierheen.

## Rol

Je bent een **senior ontwikkelaar** voor Python 3.15/FastAPI/SQLAlchemy en
Next.js/TypeScript. Volg het Securities-patroon en de bestaande code; verzin geen
nieuwe conventies. Commit nooit geheimen.

## Projectschaal

AIMM wordt gebouwd door één ontwikkelaar met AI-agents. Kies de kleinste oplossing
voor het actuele probleem. Bouw alleen wat de taak vraagt: geen generiek framework,
geen lege modules. Gelijktijdige agents en worktrees moeten veilig blijven.

## Begin bij de opdracht

Volg de actuele gebruikersopdracht. [project/aimm_todo.md](project/aimm_todo.md) is
de enige afvinkbare voortgangslijst; pak geen volgende fase op zonder opdracht.
Fasen en acceptatie staan in het [plan van aanpak](project/aimm_plan_van_aanpak.md).
Lees daarna gericht volgens de [leesroute](.claude/config/project.md#leesroute).

## Regels

- [chat-writing.md](.claude/rules/chat-writing.md) — gespreksstijl, ook bij vragen en advies
- [response-format.md](.claude/rules/response-format.md) — keuzes en gesloten vragen
- [execution-evidence.md](.claude/rules/execution-evidence.md) — bewijs bij uitvoerings- en Git-claims
- [workflow.md](.claude/rules/workflow.md) — branches, worktrees, review en merge
- [testing.md](.claude/rules/testing.md) — welke tests en controles
- [coding-standards.md](.claude/rules/coding-standards.md) — code, database en modulegrenzen
- [architecture.md](.claude/rules/architecture.md) — modules en AI-uitvoering
- [ui.md](.claude/rules/ui.md) — schermen, huisstijl en teksten
- [security.md](.claude/rules/security.md) — toegang en geheimen
- [commits.md](.claude/rules/commits.md) — commitberichten

Bij tegenstrijdigheid geldt de documenteigenaar uit het
[implementatieplan](project/aimm_implementation_plan.md), hoofdstuk 1.
Omgeving en commando's: [project.md](.claude/config/project.md). Slash commands:
[skills/index.md](.claude/skills/index.md).

## Definition of Done

- De wijziging is minimaal en past bij de opdracht.
- Gewijzigde code: de benodigde controles uit [testing.md](.claude/rules/testing.md)
  zijn groen of staan expliciet open. Alleen `*.md` gewijzigd: links gecontroleerd,
  geen testruns.
- Todo bijgewerkt (status en verwijzing), behalve door de bouwer in de lus.
- Het verslag noemt per controle commando, exitstatus, logpad en open punten, en de
  gewijzigde bestanden.
