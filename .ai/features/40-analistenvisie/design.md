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

1. **Winstverwachting per aandeel** (h2, ‘{valuta} · {n} analisten’), over de volle breedte: lijngrafiek over 90
   dagen (punten −90, −60, −30, −7, nu), één lijn per boekjaar, doorgetrokken voor dit en gestreept voor volgend
   boekjaar, met aan het lijneinde jaar, waarde en tussen haakjes de laagste en hoogste verwachting nu (‘2026 2,66
   (2,63–2,77)’; op 375 px op twee regels).
2. Twee kaarten naast elkaar, even hoog (op 375 px onder elkaar):
   - **Herzieningen** (h2, ‘30 dagen’): per boekjaar een staaf omlaag links en omhoog rechts van een nullijn, met
     het aantal aan het staafeinde en ‘↓ omlaag’ en ‘↑ omhoog’ boven de helften; omlaag in een lichte, omhoog in een
     donkere tint van `--brand`.
   - **Koersdoel** (h2, rechts ‘doel {bedrag} · koers {bedrag} {valuta}’): één staaf ‘t.o.v. koers’ rond een nullijn,
     in dezelfde vorm als Momentum en trend op Technisch, met het getal aan het staafeinde.
3. **Adviezen** (h2), alleen als de levering ze heeft, over de volle breedte: een liggende gestapelde balk sterk
   kopen · kopen · houden · verkopen · sterk verkopen in vijf tinten van `--brand` (de volgorde, geen oordeel), met
   een legenda met naam en aantal per deel.
4. **Bronregel** in tekst 2: ‘Bron: verwachtingen van analisten via EODHD, import {formatDate} · {notering, ticker
   in mono} · Bekijk in Bedrijfsdata’ (link naar `#bedrijfsdata`), met ‘geen adviezen geleverd’ als die ontbreken en
   de badge `verouderd` vooraan als de `fundamentals`-dataset niet actueel is.
5. **Hoe te lezen** (`details`): één zin per kaart en ‘Dit is de mening van analisten, niet die van AIMM.’

## Schaalregels

- **Winstverwachting:** de y-as omvat alleen de punten van beide lijnen, met 8% marge, zodat een verandering zichtbaar
  blijft; de bandbreedte staat als getal in het label. Rasterlijnen op ronde stappen.
- **Herzieningen:** de schaal loopt tot het grootste aantal herzieningen van beide boekjaren.
- **Koersdoel:** vaste schaal −50% tot +50%, zodat een groot en een klein verschil er anders uitzien en aandelen
  vergelijkbaar zijn; daarbuiten loopt de staaf met een pijlpunt tot de rand, met het echte getal.
- Een label bij een uiteinde lijnt uit naar binnen, zodat het niet buiten de kaart valt.
- **Contrast:** een staaf of balkdeel in een lichte tint van `--brand` (onder 3:1 tegen de achtergrond) krijgt een
  rand van 1 px in `--brand`, zodat elk grafisch element 3:1 haalt (WCAG 1.4.11).

## Toestanden

- Laden: `Loading`. Fout: `alert` binnen het tabblad met **Opnieuw proberen**.
- Geen `fundamentals`-levering: `Empty` met kop ‘Nog geen verwachtingen’, de zin ‘Importeer de bedrijfsdata om de
  verwachtingen van analisten te zien.’ en een link naar **Bedrijfsdata**.
