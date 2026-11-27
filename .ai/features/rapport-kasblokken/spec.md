# Rapport toont de waarderings- en kasuitkomsten van de run zoals de skill

**Doel** — P. 3 en 4 van het rapport tonen voor elk aandeel de k_e-waardering en de kasbrug, zoals het Ahold-rapport
van de skill (`aandeel-report-handoff/examples/Ahold/analyse.pdf`). De rekenkern berekent deze uitkomsten al
([MVP A.9 en A.11](../../../project/aimm_mvp.md#a9-rendement-herwaardering-en-veiligheidsmarge)); alleen het rapport
toont ze niet.
**Vereiste kwaliteit** — Alleen opgeslagen runvelden tonen, op weergaveprecisie. De adapter rekent niets na. Geen
nieuwe rekenregel of rekenversie; [R2](../.archive/r2-rapport/spec.md) blijft gelden.

## Resultaat

1. **P. 3, vier tegels (M).** Deze tegels vervangen de huidige vier:
   - **Waarde bij k_e:** gewogen V0 met `eigenvermogenskosten`, en Basis `waardering.v0` met `opwaarts_potentieel`.
   - **Ingeprijsde groei:** `omgekeerde_toets.omzetgroei`, met het zoekinterval.
   - **Omslag-k_e:** `omslag_k_e`, tegenover `eigenvermogenskosten`.
   - **Tegenover historie:** EV/EBITDA bij P0 tegenover de historische band uit `historie`.

   Elke tegel toont bij een onbruikbare maat de opgeslagen status en reden.
2. **P. 4, kasbrug J1 (M).** Dit blok vervangt ‘EBIT-marge per boekjaar’. Het toont uit `scenarios[basis].jaren[0]`
   de posten operationele kasstroom, investeringen, nieuwe schuld, aflossing, FCFE, kas begin, buffer en uitkeerbaar
   (`dividend`), met hun opgeslagen bedragen.
3. **P. 4, kasbuffer (M).** Dit blok vervangt ‘Balans’. Het toont `scenarios[basis].liquiditeit` per jaar: kas,
   buffer en ruimte of tekort.
4. **Voetnoot p. 4:** ‘Basispad van de run (M); uitkeerbaar is capaciteit, geen dividendprognose.’

## Meetbare acceptatie

- **Eenheidstests, per blok een normaal geval en een faalgeval:** een bruikbare run, en een run met een onbruikbare
  maat waarvan status en reden zichtbaar zijn.
- **Waarden:** elke getoonde waarde is gelijk aan het opgeslagen runveld op weergaveprecisie.
- **Kasbrug:** in de Ahold-proef sluiten de posten van de kasbrug in de opgeslagen bedragen aan op uitkeerbaar, binnen
  [A.13-tolerantie](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles). De test toetst dit;
  de adapter doet het niet.
- **Paginering:** het rapport blijft vijf pagina’s, ook bij de grensproef van rapport-tekstruimte.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin herkent op p. 3 de skilltegels (waarde bij k_e, ingeprijsde groei) en op p. 4 hoe kas uitkeerbaar wordt en
hoeveel buffer er is.

## Beschermde invarianten

- Rekenkern, rekenversie, opgeslagen runs en aanbevelingen blijven ongewijzigd.
- Er komt geen financiële berekening in adapter of renderer.
- De feiten van p. 4 (omzet, EBIT, kasstroom en uitkeringen, bronnen per boekjaar) blijven.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` laat de Ahold-proef klaarstaan. Erwin opent de gemelde run-URL,
klikt op **Rapport** en ziet p. 3 en 4 met de nieuwe blokken.

## Buiten deze opdracht

- Overname- en financieringsscenario’s zoals Tesco: dat is analistinvoer, geen methode.
- Kredietfaciliteit, ‘€1.000 na 3 jaar’ en een kansdrempel waarbij het advies omslaat.
