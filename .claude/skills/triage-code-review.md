---
name: triage-code-review
description: Beoordeel een externe codereview van een AIMM-branch kritisch tegen code en afspraken en herstel geldige punten binnen de opdracht
---

# Triage Code Review

Toets elk reviewpunt aan de actuele code en de afspraken.

Bevat de review geen bevindingen, volg dan de directe route uit `workflow.md`:
verwijs naar `/finalize-changes` zonder aparte triage of triagecommit.

## Algoritme

1. **Ontleden.** Haal elk punt uit de review, met bestand, bewering en ernst, en noteer
   de commit waarop de review slaat. Is `HEAD` nieuwer, toets dan tegen de actuele code.
2. **Toetsen.** Lees per punt het bestand en de aanroepers. Een punt is **geldig** of
   **afgewezen**, met bewijs. Redenen voor afwijzing: feitelijk onjuist, al opgevangen
   (noem de plek), strijdig met een AIMM-afspraak (noem document en paragraaf), verouderd,
   al afgedwongen door `check.sh` of door een bibliotheek geregeld.
   Leg een aangetoond gebrek buiten de opdracht met reden vast als todo voor vervolgwerk.
3. **Herstellen.** Herstel geldige punten binnen de opdracht, zwaarste eerst, zonder nieuwe
   keuzevraag. Controleer op de hersteldiff het normale geval, faalgevallen en aanroepers.
   Commit het herstel op de branch. Selecteer daarna volgens [testing.md](../rules/testing.md#welke-controles)
   met de commit vóór herstel als basis. Draai ook eerder gefaalde controles opnieuw.
4. **Vastleggen.** Zet in het verslag de review letterlijk met reviewer, de triage, het
   herstel met commit, commando, exitstatus en logpad, en de zelfcontrole. Commit het verslag op de branch.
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
