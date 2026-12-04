# Design signalen

Bij een verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Het scherm rekent niets uit: het toont waarden en lezingen uit de API. Canvas: artboards
[Signalen](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Signalen-nieuw),
[toestanden](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Signalen-toestanden-nieuw) en
[telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Signalen-nieuw).

## Tabblad

- **Signalen** staat direct na **Analyse**; adres `/aandelen/<id>#signalen`.
- Kop in tekst 2: ‘Koers- en consensussignalen, los van de analyse. Ze geven geen advies.’ Daaronder één regel:
  ‘Koersen t/m {formatDate} · consensus van {formatDate} (EODHD, verwachting van analisten) · {notering, ticker in
  mono} in {valuta} · methode {methodeversie}’. Levering-ID's staan niet in de gewone weergave.

## Vijf tegels

Een raster van vijf tegels (`repeat(auto-fit, minmax(160px, 1fr))`; op 375 px onder elkaar), in deze volgorde:
Momentum, 52-weekshoog, Trend, Beweeglijkheid, Herzieningen. Elke tegel:

1. **Naam** (tekst 2).
2. **Waarde** in mono met `formatPercent`; bedragen met `formatAmount` en de valuta uit de API.
3. **Lezing** als gewone tekst met een teken ervoor: ↑ positief / boven / omhoog, ↓ negatief / onder / omlaag,
   → gelijk. Kleur alleen samen met het teken; geen badge, want een lezing is geen status.
4. **Regel** in tekst 3, één zin; vensters en factoren komen uit de parameters van de API, nooit vast in de UI:
   - Momentum: ‘12-1: {waarde} · 6-1: {waarde}. Rendement van 12 en 6 maanden geleden tot 1 maand geleden.’
   - 52-weekshoog: ‘Hoogste koers {bedrag} op {formatDate}; afstand van de slotkoers tot die top.’
   - Trend: ‘SMA200 {bedrag}; slotkoers tegenover het gemiddelde van 200 handelsdagen.’
   - Beweeglijkheid: ‘ATR(14) {bedrag}, {pct} per dag; stopniveau bij 2 × ATR: {bedrag}.’
   - Herzieningen: ‘Winst per aandeel {jaar}: {nu} tegen {90 dagen eerder}; {n} analisten, {omhoog} omhoog en
     {omlaag} omlaag in 30 dagen.’ Twee regels, voor `0y` en `+1y`; de lezing volgt `+1y`.
5. **Onbekend**: in plaats van waarde en lezing ‘onbekend’ met de oorzaak uit de API, in tekst 2.

## Koersgrafiek

- Eén lijngrafiek over 12 maanden: aangepast slot (doorgetrokken), SMA200 (gestreept), 52-weekshoog en stopniveau
  als horizontale lijnen (gestippeld en gestreept). Een legenda erboven noemt elke lijn met haar laatste waarde; lijnen
  verschillen in streep, niet alleen in kleur.
- As in de valuta van de notering; geen lijn voor koopgrens of modelzone.
- Toegankelijke naam met de laatste slotkoers, SMA200, 52-weekshoog en stopniveau.

## Toestanden

- Laden: `Loading` met grijze regels. Fout: `alert` binnen het tabblad met **Opnieuw proberen**.
- Geen koersen: `Empty` met kop ‘Nog geen koersen’, de zin ‘Importeer de bedrijfsdata om signalen te zien.’ en een
  link naar **Bedrijfsdata**.
