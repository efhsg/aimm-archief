# Design analysescherm: oordeel eerst

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en tekst.
Geen canvas: het scherm bestaat en verandert alleen in volgorde en vorm. De getallen hieronder zijn ASML van
11 december 2026.

## Plek

De analysekaart in tabblad Analyse. De volgorde wordt: kop (oordeel, koper in jaar 5, kerncijfers, prijsladder,
jouw beslissing), dan ingeklapt ‘Advies’, ‘Waarom deze uitkomst’, ‘Aannames’, ‘Onderbouwing’ en ‘Alle analyses’.
‘Aannames’ en de prijsladder blijven zoals ze zijn.

## Kop

1. **Oordeel.** Eén regel: de uitkomst van het advies groot (`--fs-6`), daarnaast in `.muted` ‘model: KOPEN’ en de
   badge ‘q gehaald’. Zijn advies en model gelijk, dan staat er één woord. Zonder advies staat de modelzone groot,
   zoals nu, met ‘advies volgt’ in `.muted` zolang de achtergrondbeurt loopt.
2. **Reden van de afwijking.** Direct onder het oordeel, alleen bij een afwijking: de afwijkingstekst van het advies,
   hooguit drie regels, met ‘volledig advies’ als link naar het ingeklapte blok.
3. **Koper in jaar 5.** Twee zinnen gewone tekst, getallen in mono. Ontbreekt een waarde, dan vervalt die zin en
   staat de reden in `.muted`.
4. **Kerncijfers.** Eén rij met vier cijfers, elk met een korte naam eronder: positielimiet, stressverlies, kans onder
   de eis, kasrendement jaar 1. ‘kasbasis onbewezen’ is een `badge-warn` naast het kasrendement.
5. **Dichtst bij omslag.** Onder de kerncijfers volgens [Resultaat 4](spec.md#resultaat).
6. **Prijsladder en ‘Jouw beslissing’.** Ongewijzigd; de primaire knop blijft ‘Beslissing vastleggen’.

## Meer gegevens

- **Scenario-aannames.** Per scenario één `Table` in `table-box`: rijen zijn de aannames (omzetgroei, EBIT-marge,
  investeringsratio, …), kolommen jaar 1–5; de eenheid staat in de rijnaam of de kop. Is een aanname in alle jaren
  gelijk, dan staat ze één keer onder de tabel (‘in elk jaar: belastingtarief 17,78%, …’). Terminale aannames en de
  verkoop op H staan als korte lijst eronder.
- **Marktinvoer.** Alleen het bestaande blok ‘Marktinvoer’; ‘Vaste aannames’ en de indexvergelijking verwijzen
  ernaar. Een formule toont afgeronde getallen; de volledige vindplaats blijft erachter.
- **Openingswaarden.** De bestaande `Provenance`, zonder de losse sleutelregels (waarde, valuta, eenheid).
- **Ontbreekt.** Eén regel per onderdeel: ‘Gevoeligheden: niet doorgerekend’, ‘Indexvergelijking: beperkt
  vergelijkbaar, …’ voor alle scenario’s samen.

## Tabel Scenario’s en stroken

Scenarionamen breken alleen op een spatie (‘Bescheiden’ / ‘tegenvaller’). De as van een strook loopt van de laagste
tot de hoogste scenariowaarde, met de historie en ‘nu’ erbinnen.

## Telefoon (375 px)

De kop onder elkaar: oordeel, reden, koper in jaar 5, kerncijfers als twee bij twee, eventuele omslag, prijsladder, jouw
beslissing. De scenario-aannames scrollen in `table-box`; de pagina zelf schuift niet zijwaarts.
