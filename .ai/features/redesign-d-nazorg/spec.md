# Redesign D — Nazorg koers en dividend

**Sluit:** geen acceptatie-ID; twee restpunten uit
[redesign D](../.archive/redesign-d-koers-dividend/spec.md) (run 146).
**Status:** opgesteld op 15 november 2026 en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes.
**Ontwerp:** de kaart Koers op Dossier-nieuw en Telefoon-Dossier-nieuw. Screenshots buiten Git
in `/opt/dev/aim/aimm/artifacts/redesign-ui/`; de bouwer kopieert ze bij de start naar
`artifacts/redesign-ui/` in de worktree.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Aanleiding

1. **De koerslijn gebruikt de helft van de hoogte.** `axis()` in
   `frontend/src/components/dossier-market.tsx` zoekt drie afgeronde waarden die alle
   slotkoersen omvatten en zet de lijn tussen de laagste en de hoogste waarde. Bij Ahold liggen
   de slotkoersen tussen ongeveer 24 en 42. De as wordt dan 20/40/60, en de bovenste helft van
   de grafiek blijft leeg (acceptatie van run 146).
2. **Een dividend zonder geleverde valuta heeft een eigen regel die niets oplevert.** De
   normalisatie vult bij zo'n dividend al de valuta van de notering in
   (`normalization.py`, `_dividends`). Spec D liet zo'n dividend toch zijn jaar onbekend maken.
   De bouwer leest daarvoor de ruwe levering een tweede keer (`delivered_currency`,
   `dividend_rows_currency`), en de review vond er twee randgevallen in. Op aimm-dev hebben alle
   20 dividendrijen van Ahold een valuta.

## Keuzes (goedgekeurd)

1. **De lijn vult de hoogte.** De verticale schaal loopt van de laagste tot de hoogste
   slotkoers, met een kleine marge. De drie aswaarden zijn afgeronde waarden binnen dat bereik
   en staan op hun eigen hoogte, niet op de rand. Alternatief: meer dan drie aswaarden, zodat
   de afgeronde stap kleiner wordt; dan wijkt de kaart af van het artboard. Aanbeveling:
   schaal op de data.
2. **De live proef van D komt in het bestaande live-script.** `scripts/import-dossier.mjs`
   opent in de live run van `verify-f2.6-live.sh` na de import het Overzicht. Het vergelijkt
   Koers en Dividend met de datasets `eod` en `div` en maakt screenshots. Dat sluit de open
   bevinding R3-F1 van run 146: een echte bron loopt via een live verify-script
   ([workflow](../../../.claude/rules/workflow.md#ontwikkelcyclus)). Alternatief: geen live
   proef, alleen de nagebootste API in `overview.ts`. Aanbeveling: live-script.

## Resultaat

### 1. Koerslijn

- De verticale schaal van de lijn loopt van de laagste tot de hoogste slotkoers in `closes`,
  met een marge van hoogstens 10% van dat bereik aan beide kanten. Bij één slotkoers, of als
  alle slotkoersen gelijk zijn, staat de lijn in het midden.
- Drie aswaarden: afgeronde waarden (een stap van 1, 2, 2,5 of 5 maal een macht van tien)
  binnen de schaal, elk met een rasterlijn op zijn eigen hoogte.
- Verder blijft de kaart gelijk.

### 2. Dividend zonder valuta

- `delivered_currency`, `dividend_rows_currency` en het tweede lezen van de ruwe levering in
  `market_summary` vervallen, met hun tests.
- `dividend_years` telt de dividenden zoals de normalisatie ze levert. Een dividend zonder
  bedrag maakt de som van zijn jaar en valuta `null`, zoals nu. Een aparte regel voor een
  dividend zonder valuta vervalt.
- De docstring van `dividend_years` en het verslag noemen dat de normalisatie de valuta van de
  notering invult.

### 3. Live proef (keuze 2)

- In de live run van `verify-f2.6-live.sh` opent `import-dossier.mjs` na de import het
  Overzicht van Ahold. Het controleert:
  - Koers toont de `close` en de datum van de laatste koers uit `eod`.
  - Dividend toont per kalenderjaar van de ex-datum de som van `amount` uit `div`, voor de vijf
    volledige jaren vóór het jaar van vandaag.
  - De hoogste en de laagste slotkoers liggen elk binnen 15% van de plothoogte van de boven-
    en onderrand van de lijn.
- Het script maakt screenshots van het Overzicht op 1280 en 375 px, licht en donker, onder
  `artifacts/`.
- De droge run controleert met de nepleverancier alleen dat de kaarten Koers en Dividend er
  staan.
- Het aantal EODHD-requests van de live run blijft hoogstens vijf.

## Meetbare acceptatie

1. In `frontend/tests/overview.ts` geeft een reeks slotkoersen tussen 24 en 42 een lijn waarvan
   het hoogste en het laagste punt elk binnen 15% van de plothoogte van de rand liggen. De drie
   aswaarden liggen binnen de schaal.
2. Eén slotkoers geeft een lijn zonder fout of `NaN` in de SVG.
3. `git grep -n "delivered_currency\|dividend_rows_currency" -- backend frontend` vindt niets; `market_summary` leest
   geen ruwe levering.
4. De pytest voor `dividend_years` dekt nog: een ex-datum op 31 december en op 1 januari, twee
   valuta, een dividend zonder bedrag, een splitsing die niet telt, en het lopende jaar.
5. `sh scripts/verify-f2.6-live.sh --dry-run` slaagt, met de kaarten Koers en Dividend in het
   Overzicht.
6. `sh scripts/check.sh` is groen, en de verify-scripts uit `verify-select.sh` zijn geslaagd.

## Beoordeelbare acceptatie

- De koerslijn van Ahold gebruikt de hoogte van de grafiek, zoals op Dossier-nieuw.

## Beschermde invarianten

- Geen wijziging aan de normalisatie, behalve het verwijderen van dividend_rows_currency; geen
  wijziging aan de database of de velden van market-summary. Voor een dividend zonder
  geleverde valuta geldt overal de valuta van de notering, zoals de normalisatie die invult.
- Het scherm rekent niets aan dividenden; schaal en aswaarden zijn weergave.
- Geen leveranciersaanroep buiten het importpad.
- Geen nieuwe dependency.

## Acceptatietest eigenaar

1. Draai in de werkboom van de branch, met `EODHD_API_KEY` uit de omgeving:

   ```bash
   sh scripts/verify-f2.6-live.sh
   ```

   Verwacht: exit 0 en `F2.6 LIVE GESLAAGD` met hoogstens vijf data-requests. De live run controleert Koers en
   Dividend van Ahold tegen de datasets.
2. Bekijk de screenshots van het Overzicht uit stap 1 op 1280 en 375 px, licht en donker.
   Verwacht: de koerslijn gebruikt de hoogte van de grafiek; geen horizontale overloop.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Andere wijzigingen aan de kaarten Koers en Dividend.
- Valutaconversie en correctie van dividenden voor splitsingen.
