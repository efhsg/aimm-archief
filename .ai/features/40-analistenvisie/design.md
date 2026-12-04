# Design analistenvisie

Bij een verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Het scherm rekent niets uit: het toont waarden en lezingen uit de API. Canvas: artboards
[Analistenvisie](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Analistenvisie-nieuw),
[toestanden](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Analistenvisie-toestanden-nieuw) en
[telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Analistenvisie-nieuw).

## Tabblad

- **Analistenvisie** staat direct na **Technisch**; adres `#analistenvisie`.
- Bovenaan als `.lead`: ‘Wat analisten verwachten, los van je fundamentele analyse. Hun mening, niet die van AIMM.’

## Indeling

Grafieken eerst, uitleg ingeklapt. Geen groen of rood en geen badge voor een richting; elke grafiek heeft een
toegankelijke naam met alle waarden; een onbekend onderdeel toont ‘onbekend: {oorzaak}’ in de kaart.

1. **Winstverwachting per aandeel** (h2, ‘laatste 90 dagen · {valuta} · {n} analisten’), over de volle breedte: lijngrafiek over 90
   dagen (punten −90, −60, −30, −7, nu), één lijn per boekjaar, doorgetrokken voor dit en gestreept voor volgend
   boekjaar, met aan het lijneinde jaar, waarde en tussen haakjes de laagste en hoogste verwachting nu (‘2026 2,66
   (2,63–2,77)’; op 375 px op twee regels).
2. **Verwacht tegenover werkelijk** (h2, ‘winst per aandeel per kwartaal, in %’), over de volle breedte: bovenaan in
   tekst 2 ‘Boven de verwachting in {n} van {m} kwartalen · gelijk {n} · eronder {n}’ (aantallen in mono); daaronder
   per kwartaal een staande staaf rond een nullijn, omhoog bij boven en omlaag bij onder de verwachting, een streepje
   bij gelijk; een label onder elk vierde kwartaal (‘Q4 ’25’). De laatste 20 kwartalen, oudste links. Elke staaf is
   aan te wijzen en met Tab te bereiken en toont dan ‘Q{n} {jaar}, gerapporteerd {formatDate}: werkelijk {bedrag}
   tegen verwacht {bedrag} {valuta}, {pct}’. Is de verwachting nul of negatief, dan geen staaf maar ‘n.v.t.’ en in de
   tooltip alleen de bedragen.
3. **Herzieningen** (h2, ‘30 dagen · deel van alle analisten’), over de volle breedte: per boekjaar één liggende
   staaf van 100% van de analisten, verdeeld in omlaag (lichte tint van `--brand` met rand), ongewijzigd (`--muted`
   met rand) en omhoog (`--brand`), met het aantal in elk deel dat breed genoeg is; legenda erboven. Een onbekende
   verdeling toont ‘onbekend: {oorzaak}’.
4. **Bronregel** in tekst 2: ‘Bron: verwachtingen van analisten via EODHD, import {formatDate} · {notering, ticker
   in mono} · Bekijk in Bedrijfsdata’ (link naar `#bedrijfsdata`), met de badge `verouderd` vooraan als de `fundamentals`-dataset niet actueel is.
5. **Hoe te lezen** (`details`): één zin per kaart, bij Verwacht tegenover werkelijk ‘Bij de meeste beursfondsen valt de winst vaker mee dan tegen, bij
   grote Amerikaanse bedrijven in ongeveer driekwart van de kwartalen (FactSet): bedrijven sturen de verwachting vaak
   wat laag.’, en ‘Dit is de mening van analisten, niet die van AIMM.’

## Schaalregels

- **Winstverwachting:** de y-as omvat alleen de punten van beide lijnen, met 8% marge, zodat een verandering zichtbaar
  blijft; de bandbreedte staat als getal in het label. Rasterlijnen op ronde stappen.
- **Herzieningen:** elke staaf is 100% van het aantal analisten van dat boekjaar.
- **Verwacht tegenover werkelijk:** vaste schaal −25% tot +25%, zodat aandelen vergelijkbaar zijn; daarbuiten loopt
  de staaf tot de rand met een pijlpunt, en de toegankelijke naam noemt het echte getal.
- Een label bij een uiteinde lijnt uit naar binnen, zodat het niet buiten de kaart valt.
- **Contrast:** een staaf of balkdeel in een lichte tint van `--brand` (onder 3:1 tegen de achtergrond) krijgt een
  rand van 1 px in `--brand`, zodat elk grafisch element 3:1 haalt (WCAG 1.4.11).

## Toestanden

- Laden: `Loading`. Fout: `alert` binnen het tabblad met **Opnieuw proberen**.
- Geen `fundamentals`-levering: `Empty` met kop ‘Nog geen verwachtingen’, de zin ‘Importeer de bedrijfsdata om de
  verwachtingen van analisten te zien.’ en een link naar **Bedrijfsdata**.
