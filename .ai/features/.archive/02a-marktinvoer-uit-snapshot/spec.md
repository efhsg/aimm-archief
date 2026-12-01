# Marktinvoer uit het snapshot

**Doel** — `analyse_run` stelt een ontbrekende `markt` zelf samen uit de marktbegrippen van het snapshot, met een
herleverde bèta volgens [MVP A.8](../../../../project/aimm_mvp.md#statustabel). Een agent of
[Eerste analyse opstellen](../../02-eerste-analyse-opstellen/spec.md) levert dan geen marktwaarden meer.

**Vereiste kwaliteit** — Pure Analytics-rekenfunctie, de bestaande `Markt`-vorm en de
[marktbegrippen](../01-catalogus-met-geldigheid/spec.md#resultaat) uit het snapshot. Geen tweede route naast `analyse_run`.

## Resultaat

1. **Herleveren.** β = β_ongeleverd × (1 + (1 − tarief) × D/E). D/E = `bruto_schuld_totaal` van het laatste afgesloten
   boekjaar / (`slotkoers` × `aandelen_uitstaand`), alle uit het snapshot.
2. **Weigeren.** Weiger met reden en zonder run bij negatieve D/E, geen positieve beurswaarde, schuld en beurswaarde
   in verschillende valuta, een ontbrekend begrip of alleen een schuldstand van vóór het laatste afgesloten boekjaar.
   De reden noemt begrip en boekjaar.
3. **Samenstellen.** `markt` bevat rente, bèta, ERP en indexrendement, elk met document, positie en datum.
   Bèta krijgt als reden de berekening met haar vijf invoerwaarden en hun vindplaats, en de nieuwste invoerdatum als peildatum.
4. **Gebruik.** `use_cases.analyse_run` en `aimm analyse run` vullen een ontbrekende `markt` zo aan, ook bij een opvolger:
   elke run krijgt de marktinvoer van haar eigen snapshot. Een opgegeven `markt` blijft ongewijzigd.

## Buiten deze opdracht

kₑ-band uit vier combinaties, eigen regressie als kruistoets, kascorrectie en netto D/E (MVP A.8, later).
Starten vanuit de browser ([Eerste analyse opstellen](../../02-eerste-analyse-opstellen/spec.md)).

## Meetbare acceptatie

- **Herlevering.** β_ongeleverd 0,70, D/E 0,65 en tarief 0,258 geven 1,0367 ± 0,5%
  ([BMA-01](../../../../project/evaluaties/beoordeling-methode-ahold.md#bevindingen)).
- **Weigering.** D/E < 0, EUR-schuld bij USD-beurswaarde en alleen een oudere schuldstand geven een reden met begrip
  en boekjaar, zonder run.
- **CLI.** `aimm analyse run` zonder `markt` bewaart een run met vier bronwaarden volgens 3. Met `markt` geeft
  dezelfde invoer dezelfde invoerhash als nu.
- `sh scripts/check.sh` slaagt.
- **Ahold-ketenstap `marktinvoer`** (map `02a-marktinvoer-uit-snapshot`, na `marktbegrippen` en `ouderrun`).
  Maak na `marktbegrippen` één snapshot en draai daarop de invoer van `ouderrun` zonder `markt`, met koers en
  aandelen uit dat snapshot. Meld de run-URL, de vier vindplaatsen en de bètaberekening;
  0 verschillen bij `aimm analyse herhaal`.

## Beoordeelbare acceptatie

De bètaberekening en de vier marktwaarden zijn op de run-URL zonder document te volgen.

## Beschermde invarianten

- Snapshot, bestaande runs en de rekenuitkomst bij een opgegeven `markt` blijven gelijk.
- Analytics doet geen IO; de herlevering doet geen webrequest of LLM-beurt.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `marktinvoer`. Erwin opent de run-URL en volgt de bèta naar haar vijf invoerwaarden.
