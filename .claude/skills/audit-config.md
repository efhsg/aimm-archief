---
name: audit-config
description: Snoei het AIMM-agentharnas tot een minimale set simpele regels en heldere doelen; voorstel eerst, doorvoeren na akkoord
---

# Audit Config — snoeironde

Een agent leest zo weinig mogelijk: een kleine kern van heldere doelen en simpele regels.
Haal ruis weg zonder een regel te verliezen die een terugkerende, dure fout voorkomt.

## Principes

1. Een regel alleen voor een fout die terugkomt en duur is; de rest is oordeel van de agent.
2. Eén regel erin, één eruit. Elke afspraak heeft één eigenaar; de rest verwijst.

## Scope

Kern: `CLAUDE.md` en `.claude/rules/*.md` zonder `ui.md`; de grens staat in
[workflow.md](../rules/workflow.md#samenwerking).
Zonder argument de kern en `.claude/skills/`; met argument alleen dat bestand. Loop-templates
en draaiboek: `/audit-config` in PromptManager. De ronde wijzigt alleen `*.md`; de rest wordt
een voorstel voor een branch.

## Werkwijze

1. **Meten.** Tel per bestand de tekens (`wc -c`).
2. **Toetsen.** Zoek per regel de fout die hij voorkomt, dubbelingen en tegenstrijdigheden
   met de kern. Weg mag een regel die alleen herhaalt wat `scripts/check.sh`, een test of de
   pre-commit-hook al afdwingt. Blijven moet wat een agent nodig heeft om met die controle te
   werken, zoals `AIMM_OWNER` en alleen `*.md` direct op `main`.
3. **Voorstel.** Per bestand wat blijft, wat weg kan en waarom, met de omvang vóór en na.
   Onder de grens, zonder dubbeling of tegenstrijdigheid: meld *niets te doen* en stop.
4. **Doorvoeren na akkoord.** Laat koppen staan waar ankers naar verwijzen
   (`grep -rn "<bestand>.md#" .claude docs CLAUDE.md AGENTS.md`).
5. **Controleren.** Geen testrun ([testing.md](../rules/testing.md#wanneer-testen)). Zoek
   dode verwijzingen met dezelfde `grep` op geraakte bestandsnamen en koppen.
6. **Vastleggen.** Commit als `DOC:` op `main` volgens [commits.md](../rules/commits.md),
   push, en meld per bestand de omvang vóór en na en wat bewust bleef staan. Niet tijdens een
   lopende Loop: dat geeft een extra server-update.
