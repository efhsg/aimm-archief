---
name: audit-config
description: Snoei het AIMM-agentharnas tot een minimale set simpele regels en heldere doelen; voorstel eerst, doorvoeren na akkoord
---

# Audit Config — snoeironde

Een agent leest zo weinig mogelijk: een kleine kern van heldere doelen en simpele regels.
Haal ruis weg zonder een regel te verliezen die een terugkerende, dure fout voorkomt.

## Principes

1. Begin bij doel en vereiste kwaliteit; kies de eenvoudigste route.
2. Eén regel erin, één eruit. Elke afspraak heeft één eigenaar; de rest verwijst.
3. Een regel alleen voor een fout die terugkomt en duur is; de rest is oordeel van de agent.
4. Geen gates of goedkeuringsvragen zonder concrete noodzaak.

## Scope en grens

- Kern: `CLAUDE.md` en `.claude/rules/*.md` zonder `ui.md`, samen hooguit 8.000 tekens.
- Zonder bestandsargument: de kern en de skills in `.claude/skills/`.
- Met een bestandsargument: alleen het genoemde bestand, ook als het `ui.md` of een
  bestand in `.claude/config/` is.
- De Loop-templates en het draaiboek staan in PromptManager; die horen bij `/audit-config`
  daar.

## Werkwijze

1. **Meten.** Tel per bestand de tekens (`wc -c`).
2. **Toetsen.** Vraag per regel: welke fout voorkomt hij, geldt die nog, en dwingt
   `check.sh`, een test of de pre-commit-hook hem al af? Zoek dubbelingen en
   tegenstrijdigheden met de kern.
3. **Voorstel.** Geef per bestand wat blijft, wat weg kan en waarom, met de omvang vóór en na.
   Wijzig nog niets.
4. **Doorvoeren na akkoord.** Laat koppen staan waar ankers naar verwijzen
   (`grep -rn "rules/<bestand>.md#"`). Behoud de regels die code of hooks bewaken, zoals
   `AIMM_OWNER` en alleen `*.md` direct op `main`.
5. **Controleren.** Geen testrun ([testing.md](../rules/testing.md#wanneer-testen)); wel een
   controle op dode links en ankers.
6. **Vastleggen.** Commit als `DOC:` op `main` volgens [commits.md](../rules/commits.md) en push.
   Niet tijdens een lopende Loop: dat geeft een extra server-update.

## Uitvoer

Per bestand de omvang vóór en na, wat bewust bleef staan, en de commit.
