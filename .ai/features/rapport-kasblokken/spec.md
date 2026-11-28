# Rapport toont de waarderings- en kasuitkomsten van de run zoals de skill

**Doel** — P. 3 en 4 van het rapport tonen voor elk aandeel de k_e-waardering en de kasbrug, zoals het Ahold-rapport
van de skill (`aandeel-report-handoff/examples/Ahold/analyse.pdf`). De rekenkern berekent deze uitkomsten al
([MVP A.9 en A.11](../../../project/aimm_mvp.md#a9-rendement-herwaardering-en-veiligheidsmarge)); alleen het rapport
toont ze niet.
**Vereiste kwaliteit** — De nieuwe modelwaarden komen uit opgeslagen runvelden. [R2](../.archive/r2-rapport/spec.md) blijft gelden.

## Resultaat

1. **P. 3, vier tegels (M).** Deze tegels vervangen de huidige vier:
   - **Waarde bij k_e:** gewogen V0 met `eigenvermogenskosten`, en Basis `waardering.v0` met `opwaarts_potentieel`.
   - **Ingeprijsde groei:** `omgekeerde_toets.omzetgroei`, met het zoekinterval.
   - **Omslag-k_e:** `omslag_k_e`, tegenover `eigenvermogenskosten`.
   - **Tegenover historie:** EV/EBITDA bij P0 tegenover de historische band uit `historie`.

   Elke onbruikbare maat toont haar opgeslagen status en reden. Ontbreekt de historische band, toon dan
   `historie.ev_band.reden` als lacune en behoud een bruikbare EV/EBITDA bij P0.
2. **P. 4, kasbrug J1 (M).** Vervangt ‘EBIT-marge per boekjaar’. Toon uit `scenarios[basis].jaren[0]` beginkas,
   operationele kasstroom, investeringen, nieuwe schuld, aflossing, FCFE, `dividend`, eindkas en buffer,
   plus emissieopbrengst en inkoopcash bij een niet-nulbedrag. Gebruik volgens `methode.uitkeringsbasis`
   ‘Uitkeerbaar’ bij `capaciteit` en ‘Dividend volgens beleid’ bij `beleid`. De voetnoot noemt het Basispad
   van de run (M) en de grondslag van `dividend` als economische uitkeringscapaciteit of dividendbeleid.
3. **P. 4, kasbuffer (M).** Dit blok vervangt ‘Balans’. Het toont uit `scenarios[basis].liquiditeit` per jaar kas,
   buffer en bufferruimte (`ruimte`). Bij een tekort toont het in plaats van bufferruimte het opgeslagen `tekort`,
   met ‘Buffertekort’ of ‘Financieringstekort’ volgens `soort`. Alle jaarrijen blijven leesbaar. De tabel begint op
   p. 4 en loopt door op extra PDF-pagina’s als de volledige tabel daar niet leesbaar past.

## Meetbare acceptatie

- Vergelijk in de R2-PDF-proef elke nieuwe modelwaarde met de run op weergaveprecisie. Toets de status en reden
  bij een onbruikbare maat en de bandlacune naast een bruikbare P0-maat (Resultaat 1). Toets het J1-label en de voetnoot
  voor beide grondslagen (Resultaat 2), met nul dividend en eindkas boven de buffer in de beleidsrun.
  Bij kas −5 en buffer 30 toont p. 4 ‘Financieringstekort’ met 5, zie [MVP A.12, voorbeeld 5](../../../project/aimm_mvp.md#a12-doorgerekende-voorbeelden).
- De opgeslagen jaarbrugcontrole `jaar 1 cash` van het Basispad in de Ahold-proef slaagt binnen haar
  [A.13-tolerantie](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles).
- **Paginering:** het rapport blijft vijf pagina’s zolang de volledige kasbuffertabel leesbaar op p. 4 past.
  Als de volledige tabel daar niet leesbaar past, toont het rapport alle jaarrijen leesbaar op p. 4 en de vervolgpagina’s.
  Dit geldt ook bij de grensproef van rapport-tekstruimte.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin herkent op p. 3 de skilltegels (waarde bij k_e, ingeprijsde groei). Op p. 4 volgt hij de kasbrug tot eindkas en
ziet hij de uitkeringsgrondslag en hoeveel kas er is ten opzichte van de buffer.

## Beschermde invarianten

- Rekenkern, rekenversie, opgeslagen runs en aanbevelingen blijven ongewijzigd.
- Er komt geen financiële berekening in adapter of renderer.
- De feiten van p. 4 (omzet, EBIT, kasstroom en uitkeringen, bronnen per boekjaar) blijven.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` laat de Ahold-proef klaarstaan. Erwin opent de URL bij ‘Rapport R2’
in de uitvoer, klikt op **Rapport maken** en bekijkt de nieuwe blokken op p. 3 en 4.

## Buiten deze opdracht

- Overname- en financieringsscenario’s zoals Tesco: dat is analistinvoer, geen methode.
- Kredietfaciliteit, ‘€1.000 na 3 jaar’ en een kansdrempel waarbij het advies omslaat.
