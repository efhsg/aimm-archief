---
name: finalize-changes
description: Rond een AIMM-wijzigingsset af: opdracht, bewijs, verslag, todo en commit
---

# Finalize Changes

Stap 4 van `.claude/rules/workflow.md` → Ontwikkelcyclus: maak de branch klaar voor
`/merge-deploy`. Dit commando bouwt en herstelt niet; ontbreekt iets of faalt iets, dan
meldt het dat.

## Algoritme

1. **Opdracht.** Loop de eindtoestand uit de opdracht na en zoek per punt het bewijs in
   het verslag. Geen geheimen, `.env` of ruwe leveranciersdata in de wijzigingsset.
2. **Bewijs.** Codewijzigingen zijn gecommit. Bepaal met `sh scripts/verify-select.sh`
   welke controles horen en vergelijk met het bestaande bewijs
   ([testing.md](../rules/testing.md#welke-controles)). Draai alleen een ontbrekende
   controle; faalt die, meld het met logpad en stop.
3. **Verslag en todo.** Werk de sectie in `project/aimm_implementation_report.md` bij
   (commando, exitstatus, logpad, open punten) en de todo (status en verwijzing).
   Is de review volgens de directe route uit `workflow.md` zonder triage aangeleverd,
   neem haar dan letterlijk op met reviewer, oordeel, beoordeelde commit en scope.
   Leg het geldige controlebewijs uit stap 2 erbij vast; maak geen aparte triagecommit.
   In de lus raak je de todo niet aan.
4. **Commit.** Stage alleen wat bij de taak hoort en commit op de branch volgens
   `.claude/rules/commits.md`; geen push.

## Uitvoer

Branch, eindtoestand gehaald of wat ontbreekt, bewijs per controle, commit en open punten.
De volgende stap is `/merge-deploy`: zet `/merge-deploy / Stoppen?` als laatste regel,
zodat Erwin het met één klik start.
