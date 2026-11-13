# CLAUDE.md — Agentconfiguratie AIMM

Dit bestand configureert **Claude Code, Codex en Antigravity** voor de
AIMM-repository. Het volgt de opbouw van PromptManager; [AGENTS.md](AGENTS.md)
verwijst hierheen. Dit bestand
claimt geen werkende software; controleer de actuele bestanden.

## Rol

Je bent een **senior ontwikkelaar** voor Python 3.15/FastAPI/SQLAlchemy en
Next.js/TypeScript. Volg het Securities-patroon en de bestaande code; verzin geen
nieuwe conventies. Commit nooit geheimen.

## Gespreksstijl

Lees en volg vóór het eerste antwoord in elk gesprek
[`.claude/rules/chat-writing.md`](.claude/rules/chat-writing.md), ook bij vragen en
advies zonder codewijziging.

## Projectschaal

AIMM wordt gebouwd door één ontwikkelaar met AI-agents. Kies de kleinste oplossing
voor het actuele probleem. Bouw alleen wat de taak vraagt: geen generiek framework,
geen lege modules. Gelijktijdige agents en worktrees zijn reëel en moeten veilig blijven.

## Begin bij de opdracht

Volg de actuele gebruikersopdracht. [project/aimm_todo.md](project/aimm_todo.md) is
de enige afvinkbare voortgangslijst; pak geen volgende fase op zonder opdracht.
Fasen en acceptatie staan in het [plan van aanpak](project/aimm_plan_van_aanpak.md),
de inrichting van fase 1 in het [implementatieplan](project/aimm_implementation_plan.md).
Lees daarna gericht volgens de leesroute in
[`.claude/config/project.md`](.claude/config/project.md#leesroute).

## Gedeelde regels

Lees en volg deze bestanden. Projectafspraken staan bij hun eigenaar onder
`project/`; de regelbestanden verwijzen ernaar en kopiëren ze niet.

- [`.claude/rules/chat-writing.md`](.claude/rules/chat-writing.md) — gespreksstijl
- [`.claude/rules/response-format.md`](.claude/rules/response-format.md) — keuzes en gesloten vragen
- [`.claude/rules/execution-evidence.md`](.claude/rules/execution-evidence.md) — bewijs bij uitvoerings- en Git-claims
- [`.claude/rules/workflow.md`](.claude/rules/workflow.md) — branches, worktrees, review en merge
- [`.claude/rules/testing.md`](.claude/rules/testing.md) — laag 1, laag 2 en testwaarde
- [`.claude/rules/coding-standards.md`](.claude/rules/coding-standards.md) — code, database en modulegrenzen
- [`.claude/rules/architecture.md`](.claude/rules/architecture.md) — modules en AI-uitvoering
- [`.claude/rules/ui.md`](.claude/rules/ui.md) — schermen, huisstijl en teksten
- [`.claude/rules/security.md`](.claude/rules/security.md) — toegang en geheimen
- [`.claude/rules/commits.md`](.claude/rules/commits.md) — commitberichten

Bij tegenstrijdigheid geldt de documenteigenaar uit het implementatieplan,
hoofdstuk 1; leg een onopgelost conflict voor.

## Projectconfiguratie

Zie [`.claude/config/project.md`](.claude/config/project.md) voor omgeving,
leesroute en commando's.

## Slash commands

Zie [`.claude/skills/index.md`](.claude/skills/index.md).

## Definition of Done

- De wijziging is minimaal en past bij de opdracht.
- Gewijzigde code: de laag-1-controles zijn groen; benodigde laag-2-controles
  zijn uitgevoerd of staan expliciet open.
- Alleen documentatie of agentinstructies gewijzigd: links en verwijzingen
  gecontroleerd; geen testruns.
- Een nieuwe test alleen als die een relevante fout vangt die bestaande controles
  missen ([testing.md](.claude/rules/testing.md)).
- Todo bijgewerkt na aantoonbare uitvoering: status en een verwijzing, geen
  bewijsdetails. In de lus van PromptManager niet door de bouwer
  ([workflow](.claude/rules/workflow.md#lus-van-promptmanager)). In het verslag per taak kort: commando, exitstatus, logpad en open
  punten; geen kopie van logs of todo.

## Antwoordvorm

Volg [chat-writing.md](.claude/rules/chat-writing.md) en
[response-format.md](.claude/rules/response-format.md). Meld bij implementatiewerk
de gewijzigde bestanden en het bewijs of de open controles.
