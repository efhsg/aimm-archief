# Analysescherm: oordeel eerst

**Doel** — De belegger leest in de kop van een analyse, zonder iets open te klappen: wat het oordeel is, waarom het
advies van het model afwijkt, wat de koper in jaar 5 moet betalen om zijn eis te halen, en hoeveel hij hooguit koopt.
De herkomst blijft volledig, maar leesbaar en één keer. Alleen bestaande uitkomsten; geen nieuw rekenwerk aan het
oordeel. Ontwerp: [design.md](design.md).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes), [testing.md](../../../../.claude/rules/testing.md) en
[ui.md](../../../../.claude/rules/ui.md). Het scherm rekent niets; elke waarde komt uit de API
(`application/analysis_read.py`). Bronnen: `aanbevelingen`, `modelzone`, `samenvatting.irr`, `gewogen_omslagmultiple`,
`omslag_k_e`, `eigenvermogenskosten`, het indexrendement uit de marktinvoer, `aannames.stroken`, `stress` met
`positielimiet`, `kasrendement_j1`, `kasbrugtoets`, `multiples`. Schermdelen: `Outcome`, `KeyFigures`, `TurnLine`,
`Why`, `MoreData`, `Facts` en `MarketInputs` in `frontend/src/components/security-analyses.tsx`.

**Aanleiding.** ASML, analyse nr. 1 van 11 december 2026: de kop toont groot KOPEN (13,45% tegen q 9%), het advies
HOUDEN staat ingeklapt op één regel. De reden van het verschil, de benodigde verkoopmultiple en de positielimiet staan
twee klikken diep; ‘Vaste aannames’ toont ruim 500 regels ruwe sleutels.

## Resultaat

1. **Eén oordeel bovenaan.** Heeft de analyse een aanbeveling, dan opent de kaart met haar uitkomst en samenvatting;
   de modelzone staat ernaast als ‘model: KOPEN’. Wijkt het advies af, dan staat de afwijkingsreden open in de kop.
   Zonder aanbeveling blijft de modelzone de kop, zoals nu. De prijsladder blijft. *Erwin ziet ‘HOUDEN · model: KOPEN’
   en direct eronder waarom het advies afwijkt.*
2. **Wat de koper in jaar 5 moet betalen.** Onder het oordeel staan twee zinnen met bestaande waarden. De eerste: de
   gewogen verkoopmultiple voor q, tegen de multiple nu en de eigen band. De tweede: het rendement waarmee die koper
   bij verkoop op economische waarde genoegen moet nemen (`omslag_k_e`), tegen kₑ en het indexrendement. Ze vervangen
   de tegels ‘Verkoopmultiple voor q’ en ‘Omslag-kₑ’. *Erwin ziet: ‘Voor 9% moet de koper over 5 jaar 22,35× EV/EBITDA
   betalen; nu 27,3×, eigen band 23,3–37,7×. Op kasstromen gewaardeerd krijgt die koper 5,65%, tegen 9,49%
   kapitaalkosten en 7,86% voor de index.’*
3. **Hoeveel en hoe zeker.** De kerncijfers in de kop zijn: de positielimiet uit de stresstoets, het stressverlies
   met pad en horizon, en de kans onder de eis. Die kans is de som van de gewichten van de scenario’s met een
   rendement onder q; de leeslaag leidt haar af uit de opgeslagen gewichten en rendementen. Het kasrendement jaar 1
   blijft, met ‘kasbasis onbewezen’ als `badge-warn` in plaats van een losse zin. *Erwin ziet ‘hooguit 9,85% van je
   portefeuille’, ‘40,63% verlies in Negatief over 5 jaar’ en ‘40% kans onder je eis’.*
4. **Omslag in aannames, broncontrole apart.** ‘Dichtst bij omslag’ in de kop en de titelregel van ‘Waarom deze uitkomst’
   toont de omslag van de eerste strook met een omslagafstand in ‘Aannames’ en vervalt als zo’n strook ontbreekt.
   De bronpost staat alleen nog in ‘Eerste broncontrole’.
5. **Herkomst leesbaar en één keer.** ‘Vaste aannames’ en ‘Rekenversie en herkomst’ tonen geen ruwe sleutels. De
   aannames per scenario staan in één tabel met jaar 1–5 als kolommen en de eenheid in de kop. De marktinvoer staat
   alleen in ‘Marktinvoer’. Datums, percentages en getallen lopen via de `format…`-functies; een peildatum heet
   ‘peildatum’. Geen waarde verdwijnt. *Erwin ziet per scenario één tabel van vijf kolommen, de bèta als 1,3543 en
   nergens ‘jaar 2.026’.*
6. **Niets leegs, alles in beeld.** Een onderdeel zonder uitkomst is één regel met de reden; dezelfde reden voor alle
   scenario’s staat één keer (indexvergelijking, gevoeligheden). De as van een aannamestrook omvat alle
   scenariostippen. Een scenarionaam breekt niet midden in een woord. *Erwin ziet Negatief (18×) op de strook
   Verkoopmultiple en ‘Negatief’ op één regel in de tabel Scenario’s.*

## Buiten deze opdracht

De taal van de aanbevelingstekst (sleutelnamen als `omslag_k_e` en `basis_j1`), een brug tussen de economische en de
verkoopmultiple, een ruimer zoekinterval voor de omgekeerde toets, multiplehistorie vóór 2021, de omzetverwachting
van het bedrijf als anker (documentketen stap 4) en de
[werkkapitaalsprong in jaar 1](../../../bugfix/.archive/opening-werkkapitaal-volgt-ratio/report.md).

## Meetbare acceptatie

- Kans onder de eis, één normaal en één faalgeval: gewichten 15/25/45/15 met rendementen −10,16%, 6,00%, 15,15% en
  30,02% tegen q 9% geven 40%; ontbreekt een rendement, dan is de kans onbeschikbaar met die reden.
- Kop en titelregel tonen dezelfde omslag als ‘Aannames’ markeert. Zonder omslagafstand ontbreekt ‘Dichtst bij omslag’
  op beide plekken.
- Bestaande analyses tonen de nieuwe kop zonder nieuwe rekenversie.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Op 375 en 1280 px leest Erwin in de kop, zonder open te klappen, het oordeel, de reden van een afwijking, wat de
koper in jaar 5 moet betalen en de positielimiet. In ‘Meer gegevens’ vindt hij elke invoerwaarde één keer terug.

## Beschermde invarianten

- Bestaande analyses, hun invoer en uitkomst blijven gelijk; geen nieuwe rekenversie.
- Elke waarde en vindplaats die nu in de herkomst staat, blijft bereikbaar.
- Bestaande meldingen blijven letterlijk (ui.md); de modelzone en de prijsladder rekenen zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Erwin opent de eerste analyse van ASML uit
het log en ziet de kop met oordeel, de twee zinnen over de koper in jaar 5 en de drie kerncijfers; onder ‘Meer
gegevens’ ziet hij de scenario-aannames als tabel.
