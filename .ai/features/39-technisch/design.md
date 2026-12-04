# Design technisch

Bij een verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Het scherm rekent niets uit: het toont waarden en lezingen uit de API. Canvas: artboards
[Technisch](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Technisch-nieuw),
[toestanden](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Technisch-toestanden-nieuw) en
[telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Technisch-nieuw).

## Tabbladen

- Volgorde: … Snapshots, **Fundamenteel**, **Technisch**, **Analistenvisie** (spec 40), Bedrijfsdata, Gegevens.
- **Fundamenteel** (adres `#analyse`, inhoud ongewijzigd) krijgt bovenaan als `.lead`: ‘Wat het aandeel waard is bij
  deze koers, uit je eigen scenario's.’
- **Technisch** (adres `#technisch`) krijgt bovenaan als `.lead`: ‘Wat de koers doet, los van je fundamentele analyse.
  Geen advies.’

## Indeling

Grafieken eerst, uitleg ingeklapt; elk getal staat één keer op het tabblad. Van boven naar onder:

1. **Kaart Koers, 12 maanden** (h2, rechts ‘t/m {formatDate}’): bovenaan het bestaande `.kpis`-raster met twee
   vakken, Slotkoers (met datum) en Beweeglijkheid (ATR in % per dag, met het bedrag en ‘mediaan 12 mnd {pct}’ als
   referentie van het aandeel zelf); daaronder de koersgrafiek.
2. Twee kaarten naast elkaar, even hoog (op 375 px onder elkaar):
   - **Momentum en trend** (h2, ‘in %’): staven rond een nullijn voor Momentum 12-1, Momentum 6-1 en t.o.v. SMA200,
     in `--brand`; de richting volgt uit links of rechts van nul en het teken in het getal aan het staafeinde. Een
     onbekende rij toont ‘onbekend: {oorzaak}’ in plaats van een staaf. Op 375 px staat het label boven de staaf.
   - **52-weeksbereik** (h2, valuta): een balk van laagste tot hoogste koers met de datum onder de uiteinden; een
     driehoek ‘koers {bedrag}’ erboven en een gestreepte streep ‘stop {bedrag}’ eronder.
3. **Bronregel** in tekst 2: ‘Bron: koersen van EODHD, import {formatDate} · {notering, ticker in mono} · Bekijk in
   Bedrijfsdata’ (link naar `#bedrijfsdata`); de badge `verouderd` vooraan als de `eod`-dataset niet actueel is.
   Import-ID's staan niet in de gewone weergave.
4. **Hoe berekend**, ingeklapt (`details`): de regels met vensters en factoren uit de parameters van de API, nooit
   vast in de UI, en ‘methode {methodeversie}’.

Geen groen of rood voor een richting en geen badge voor een lezing: `--ok` en `--err` zijn statuskleuren en een
lezing is geen oordeel. Elke grafiek heeft een toegankelijke naam met alle waarden.

## Schaalregels

Elke schaal volgt uit de waarden van het aandeel, nooit uit vaste getallen (proefgeval naast Ahold: BESI).

- **Momentum en trend:** vaste schaal −20% tot +20%, zodat aandelen vergelijkbaar zijn. Een waarde daarbuiten loopt
  tot de rand met een pijlpunt en het echte getal; er blijft ruimte voor dat getal naast de rand.
- **52-weeksbereik:** van het laagste tot het hoogste van 52-weekslaag, 52-weekshoog, koers en stopniveau, met 4%
  marge. Ligt het stopniveau onder het 52-weekslaag, dan staat de stop links van de balk.
- **Koersgrafiek:** de y-as omvat slotkoersen, SMA200, 52-weekshoog en stopniveau, met marge.
- Een label bij een uiteinde lijnt uit naar binnen, zodat het niet buiten de kaart valt.
- **Contrast:** de balk van het 52-weeksbereik in `--muted` krijgt een rand van 1 px in `--border-strong`; elk grafisch
  element haalt 3:1 tegen de achtergrond (WCAG 1.4.11).

## Koersgrafiek

- Eén lijngrafiek over 12 maanden: aangepast slot (doorgetrokken), SMA200 (gestreept), 52-weekshoog en stopniveau
  als horizontale lijnen (gestippeld en streep-punt), in tekst- en randkleuren, niet in statuskleuren. Een legenda
  erboven noemt elke lijn met haar naam, zonder getal (de getallen staan al in de kerncijfers en het 52-weeksbereik);
  lijnen verschillen in streep, niet alleen in kleur. Aanwijzen of focus op een dag toont datum, slotkoers, SMA200,
  52-weekshoog en stopniveau.
- As in de valuta van de notering; geen lijn voor koopgrens of modelzone.

## Toestanden

- Laden: `Loading` met grijze regels. Fout: `alert` binnen het tabblad met **Opnieuw proberen**.
- Geen koersen: `Empty` met kop ‘Nog geen koersen’, de zin ‘Importeer de bedrijfsdata om de koersmaten te zien.’ en
  een link naar **Bedrijfsdata**.
