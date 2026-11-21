---
name: triage-code-review
description: Beoordeel een externe codereview van een AIMM-branch kritisch tegen code en afspraken en herstel alle geldige punten
---

# Triage Code Review

Stap 3 van `.claude/rules/workflow.md` → Ontwikkelcyclus. Toets elk reviewpunt aan de
code en de afspraken en herstel daarna alle geldige punten op de branch. Neem geen punt
over zonder bewijs: de reviewer kan zich vergissen of een oudere commit lezen.

Bevat de review geen bevindingen, volg dan de directe route uit `workflow.md`:
verwijs naar `/finalize-changes` zonder aparte triage of triagecommit.

## Algoritme

1. **Ontleden.** Haal elk punt uit de review, met bestand, bewering en ernst, en noteer
   de commit waarop de review slaat. Is `HEAD` nieuwer, toets dan tegen de actuele code.
2. **Toetsen.** Lees per punt het bestand en de aanroepers. Een punt is **geldig** of
   **afgewezen**, met bewijs. Redenen voor afwijzing: feitelijk onjuist, al opgevangen
   (noem de plek), strijdig met een AIMM-afspraak (noem document en paragraaf), verouderd,
   al afgedwongen door `check.sh`, door een bibliotheek geregeld, of buiten scope.
3. **Herstellen.** Herstel alle geldige punten, zwaarste eerst, zonder nieuwe keuzevraag.
   Controleer op de hersteldiff het normale geval, relevante faalgevallen en de geraakte
   aanroepers. Draai alleen de controles die `verify-select.sh <commit vóór herstel>`
   selecteert plus wat faalde. Een geldig punt buiten de opdracht wordt een todo-punt met
   reden.
4. **Vastleggen.** Zet in het verslag de review letterlijk met reviewer, de triage, het
   herstel met commando, exitstatus en logpad, en de zelfcontrole. Commit op de branch.
   De volgende stap is `/finalize-changes`; zet `/finalize-changes / Stoppen?` als
   laatste regel.

Vraagt een punt een afspraak zelf te wijzigen, wijs het dan af onder de huidige afspraak,
herstel de rest en leg de vraag na afloop aan Erwin voor.

## Uitvoer

```markdown
## Triage

**Review:** {reviewer}, {PASS|FAIL} t/m `{sha}`; actuele HEAD `{sha}`
**Geldig:** N (kritiek N, hoog N, middel N, laag N) | **Afgewezen:** N

## Afgewezen
- {punt} — {reden}; bewijs: {pad:regel of document §}

## Geldig
- [{pad}:{regel}]({pad}:{regel}) — {ernst} — {probleem}; herstel: {aanpak}
```

Laat lege kopjes weg.
