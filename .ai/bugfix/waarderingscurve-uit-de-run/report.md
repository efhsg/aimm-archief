# Waarderingscurve uit de run

**Status:** open
**Doel:** het prijsoordeel toont bij elke analyse wat het aandeel oplevert bij welke verkoopwaardering, en welke groei
de koers inprijst. Nu staat bij elke analyse van AIMM "Nog geen curve: de analyse bevat geen bruikbare
waarderingsreeks", en bij een duur aandeel "Impliciete omzetgroei: onbeschikbaar: geen oplossing in het interval".
Gezien bij Apple (8 december 2026); de analyse van Ahold op aimm-dev mist de curve ook.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Rekenkern
(`backend/src/aimm/analytics/run_output.py`, `analytics/api.py`) en de bestaande rapportweergave. Geen nieuw begrip,
geen nieuw scherm. Geldt voor elke analyse.
**Vastgelegd:** 8 december 2026, na het eerste Apple-rapport (besluit Erwin: "Ja, schrijven").

## Symptoom

Apple-rapport, run 6660cf02: p. 1 en p. 3 "EV/EBITDA over 5 jaar: Nog geen curve … Een positieve verkoopmaatstaf en
netto brug per scenario zijn vereist"; p. 2 "Impliciete omzetgroei · M: onbeschikbaar: geen oplossing in het
interval" bij zoekinterval −3,0% tot 6,0%.

## Oorzaak

1. `_waarderingscurve` leest de verkoopmaatstaf op H en de netto brug per scenario uit het invoerveld
   `waarderingsbasis` (`aanvullend`). Alleen de rekenregels-skill van november (runs 201/203) vulde dat veld; de
   eerste analyse in AIMM vraagt er niet om. De rekenkern heeft de gegevens zelf: per scenario `horizonbrug` en
   `verkoopaanname`, en `multiplebasis` rekent er maatstaf en brug uit (`curve_heeft_verkoopmaatstaf` doet dat al ter
   controle).
2. `_omgekeerde_toets` meldt zonder oplossing alleen "geen oplossing in het interval", ook als elk punt van het
   rooster dezelfde kant op wijst. Bij een duur aandeel ligt de ingeprijsde groei boven de bovengrens; die richting
   is bekend maar wordt niet gemeld.

## Gewenst gedrag

1. **Curve zonder invoerveld.** De rekenkern leidt `maatstaf_op_h` (basisscenario) en `netto_brug_op_h` (per
   scenario) af uit `horizonbrug` en `verkoopaanname` met `multiplebasis`, voor EV/EBITDA- en P/FCFE-verkoop. De
   multiple nu bij P0 en de historische band komen uit de bestaande uitvoer van de run (dezelfde waarden als
   "EV/EBITDA bij P0" en "band" op p. 2). `_waarderingscurve` gebruikt die. Bij een vast verkoopbedrag zonder
   multiple blijft de bestaande reden.
2. **Invoerveld niet meer gevraagd.** `waarderingsbasis` wordt niet meer gevraagd; een run of invoer die het veld
   bevat, blijft leesbaar en geldig (onder meer `verify-ahold-keten-live.sh`).
3. **Rapportpoort.** `schema8` (`application/rapport_schema.py` r.2687–2698) toont de curve als de run curvepunten
   heeft en alle gewogen scenario's dezelfde verkoopsoort gebruiken. De controle met `curve_heeft_verkoopmaatstaf`
   geldt alleen nog voor een run met opgeslagen `waarderingsbasis`.
4. **Richting buiten het interval.** Heeft `_omgekeerde_toets` geen oplossing, dan meldt zij de richting alleen als
   V0 op beide grenzen bestaat en van onder- naar bovengrens stijgt:
   - V0 ook op de bovengrens onder P0: reden "ingeprijsde groei boven {bovengrens} p.j. (bovengrens zoekinterval)";
   - V0 al op de ondergrens boven P0: reden "ingeprijsde groei onder {ondergrens} p.j. (ondergrens zoekinterval)".
   In elk ander geval blijft "geen oplossing in het interval". De waarde blijft leeg.
5. **Rekenversie:** `CALCULATION_VERSION` van 15 naar 16. Tests die de versie letterlijk noemen, gaan mee.
6. **Wat Erwin daarna ziet:** in een nieuwe analyse staat op p. 1 en p. 3 de EV/EBITDA-curve over 5 jaar. Bij Apple
   staat de tegel impliciete omzetgroei nog op "onbeschikbaar", met in de subregel "ingeprijsde groei boven 6,0%
   p.j. (bovengrens zoekinterval)".

## Acceptatie

- `backend/tests/test_rekenregels_v4.py`, bij `test_waarderingscurve_bewaart_irr_of_reden_per_punt`:
  - normaal geval: een EV/EBITDA-invoer (zoals `_ev_invoer`) zonder `waarderingsbasis` geeft curvepunten;
  - faalgeval: een vast `Verkoopbedrag` zonder `waarderingsbasis` geeft de bestaande reden.
- `backend/tests/test_rapport.py`: `rapport_fixture` zonder `waarderingsbasis` toont een curve.
- `backend/tests/test_analytics.py`, bij `test_omgekeerde_toets_varieert_omzet_en_herinvestering`: P0 boven V0 op de
  bovengrens bij stijgende V0 geeft de reden met "boven"; dalende V0 houdt "geen oplossing in het interval".
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen live-proef: de rekenkern doet geen webrequest en de tests dekken het gedrag. Na de release start Erwin (of
  Claude Code op zijn verzoek) een nieuwe Apple-analyse en opent het rapport.

## Beschermde invarianten

- Opgeslagen runs en rapporten behouden hun uitkomst en rekenversie.
- De waardering zelf (V0, P[H], IRR, modelzone) verandert niet; alleen de curve en de reden komen erbij.

## Buiten deze opdracht

- Het kwaliteitsoordeel tegen de vrije kasstroom (eigen bugfix `kwaliteit-tegen-gerealiseerde-fcf`).
- Afgekapte toelichtingen op p. 5 en bedragen tot op de cent: todo-item.

## Reparatie

De curve las de verkoopmaatstaf en de netto brug uit `waarderingsbasis`. Zonder dat veld
brak de berekening af, ook als de run de benodigde horizonbrug en verkoopaanname al had.
De omgekeerde toets liet de richting weg wanneer het rooster geen oplossing opleverde.

Rekenversie 16 leidt met `multiplebasis` de verkoopmaatstaf van Basis en de netto brug
per gewogen scenario af. De curve gebruikt de EV/EBITDA bij P0 en de historische band
uit de run, of de huidige multiple uit de P/FCFE-toets. Bij een vaste verkoopprijs blijft
de bestaande reden gelden. `schema8` gebruikt de curvepunten bij een gelijke verkoopsoort
voor alle gewogen scenario's en vergelijkt de opgeslagen grondslag alleen als het oude
invoerveld aanwezig is. Bestaande invoer met dat veld blijft geldig. De omgekeerde toets
gebruikt de twee al berekende grenswaarden van V0 en vermeldt bij stijgende V0 of de
ingeprijsde groei boven of onder het zoekinterval ligt. De groeiwaarde blijft leeg.

`test_waarderingscurve_bewaart_irr_of_reden_per_punt` controleert de EV/EBITDA-punten,
de huidige multiple en de historische band zonder `waarderingsbasis`, plus de reden bij
een vaste verkoopprijs. `test_rapport_toont_curve_uit_de_run` controleert de curve op p. 1
en p. 3 voor EV/EBITDA en P/FCFE. `test_omgekeerde_toets_varieert_omzet_en_herinvestering`
controleert beide richtingen bij stijgende V0 en de algemene reden bij dalende V0.

De renderer brak de PDF af zodra op p. 3 een curvelabel geen vrije plek tussen de lijnen
had. Op het kladcanvas kiest de renderer in dat geval een legenda onder de grafiek. Daar
staan de volledige labels van het modelpunt en de beschikbare omslagpunten. De curve en
de stippen blijven in de grafiek. Bij voldoende ruimte blijven de labels bij de stippen.

`test_eerste_analyse_levert_rapportinvoer_tot_in_het_rapport` vereist voor beide varianten
curvepunten met de EV/EBITDA-modelmultiple 6,2 op p. 3 én een renderbare PDF.
