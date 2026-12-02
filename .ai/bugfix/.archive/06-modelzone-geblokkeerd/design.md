# Design Geblokkeerde modelzone

**Ontwerp:** canvas ‘AIMM — Bedrijfsdata, Snapshots en Analyse met marktgegevens’
(https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c), artboard ‘Analyse: modelzone geblokkeerd’ (`Geblokkeerd`).
- Bij een verschil met het canvas wint dit bestand; het [rapport](report.md) wint van beide.
- Bedragen op het artboard komen van Analyse nr. 1 van Ahold op aimm-dev (2 dec 2026); `[haken]` is een voorbeeld.
- Stijl, tokens, badges en getallen: [ui.md](../../../../.claude/rules/ui.md). Alleen de uitkomst bovenaan de analyse
  verandert; scenario’s, gewichten en aannames eronder blijven zoals nu.

## Indeling

| Breedte | Volgorde |
|---|---|
| ≥ 820 px | Kop met knoppen rechts · Modelzone · zin · tabel · overige redenen · rest van de analyse zoals nu |
| < 820 px | Knoppen onder de kop, zelfde volgorde; de tabel scrollt in haar eigen `table-box` |

`scrollWidth` = `innerWidth` op 375 px.

## Uitkomst bij een geblokkeerde modelzone

Geldt als de modelzone geen zone (KOPEN, HOUDEN, VERKOPEN) heeft.

| Element | Inhoud en bron | Opmaak |
|---|---|---|
| Kop | ‘Analyse nr. {nummer}’, tijdstip en snapshot zoals nu | zoals nu |
| Knoppen | **Nieuwe analyse** primair, **Rapport maken** secundair (bestaande routes) | één primaire knop |
| Modelzone | Label ‘Modelzone’ en `Badge` met de status van `modelzone` (bijvoorbeeld ‘geblokkeerd’); geen redenen in de kop | label tekst 2, badge-warn |
| Zin | Buffertekort: ‘Het model rekent geen rendement: in elk scenario is de geplande uitkering groter dan de kas die het snapshot toelaat.’ Financieringstekort: ‘… groter dan de financiering die het snapshot toelaat.’ ‘Nieuwe analyse’ als link | `--fs-3` |
| Tabel | Kop ‘Buffertekort per scenario’ of ‘Financieringstekort per scenario’. Rij per scenario in de volgorde van de run, kolom per jaar met een tekort in enig scenario; cel = `tekort` uit de opgeslagen liquiditeit van dat scenario en jaar, in mln van de runvaluta via `formatAmount` met één decimaal; ‘geen’ bij `toereikend`. Eenheid één keer in de kop (‘Scenario · € mln’). Toegankelijke naam ‘Buffertekort per scenario en jaar, in miljoenen {valuta}’ | regel ~38 px, cijfers rechts in mono, ‘geen’ tekst 2 |
| Overige redenen | Redenen van `modelzone` die geen tekort per jaar zijn, elk als gewone tekstregel onder de tabel | `--fs-2`, tekst 2 |

Bij een zone (KOPEN, HOUDEN, VERKOPEN) blijft de uitkomst zoals nu.
