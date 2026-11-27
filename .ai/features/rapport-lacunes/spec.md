# Koersbereik, controlepunten en twee oordelen in het rapport

**Doel** — Het rapport toont voor elk aandeel koersbereik, controlepunten, omzetblootstelling en deeloordelen
voor zover de benodigde gegevens of onderbouwing beschikbaar zijn.
**Vereiste kwaliteit** — Hergebruik de bestaande opslag en routes voor Evidence-koersen, de run en
[R2-onderbouwing](../.archive/r2-rapport/spec.md). Geen nieuwe rekenregel. Opmaakreferentie is
`aandeel-report-handoff/examples/Ahold/analyse.pdf`.

## Resultaat

1. **Koersbereik (F), p. 1.** Toon de laagste en hoogste slotkoers in de 12 maanden tot en met de koersdatum uit
   de Evidence-levering en bronrevisie van de vastgelegde P0, met handelsdatums en bronmarkering naar p. 5.
   Bij gelijke extrema geldt de recentste handelsdag. Ontbreken koersen of zijn P0-levering en bronrevisie voor
   een notering van dit aandeel niet eenduidig herleidbaar, toon dan `[ontbreekt: koersbereik laatste 12 maanden]`.
2. **Controlepunten (M), p. 2 ‘Wat moet je volgen?’.** Gebruik de opgeslagen run. Bij gelijkblijvende aannames
   zijn de voorwaardelijke modeldrempels KOPEN bij een slotkoers op of onder K(q) en VERKOPEN boven K(houdgrens).
   WANNEER is ‘elke slotkoers’. Toon bij een onbruikbare grens haar opgeslagen status en reden. Bij een bruikbare
   grens en een modelzone zonder label toont de rij de opgeslagen zonestatus en reden. Toon voor elke
   [R2-zoneomslag](../.archive/r2-rapport/spec.md#resultaat) de naam, de
   [aannametekst van p. 1](../../bugfix/.archive/rapport-gevoeligheden-argumenten/report.md#gewenst-gedrag) en de
   zone, met ‘bij een nieuwe analyse’. Zonder controlepunten blijft `[ontbreekt: controlepunten]` zichtbaar, ook
   bij statusregels. Bij overloop geldt het [bestaande downloadcontract](../../../ARCHITECTURE.md#rapport).
3. **Twee oordeelvelden (O).** De onderbouwing bij `aimm aanbeveling vastleggen` krijgt de optionele velden
   `omzetblootstelling` en `deeloordelen`. Voor beide gelden de bestaande regels (1–300 tekens, minstens één bron,
   onveranderlijke opslag). P. 4 toont ze met hun bronmarkeringen naar de vindplaatsen op p. 5.
   Een ontbrekend veld blijft `[ontbreekt: …]`.

## Meetbare acceptatie

- **Eenheidstests** met een normaal geval en een faalgeval per regel.
  - Koersbereik met koersen en de lacune bij ontbrekende koersen of onherleidbare P0-bron.
  - Bruikbare grenzen met een omslaande gevoeligheid, grensstatus bij onbruikbare K(q) en zonestatus bij een
    bruikbare houdprijs zonder zonelabel. Bij alleen statusregels blijft de lacune zichtbaar.
  - Onderbouwing met beide nieuwe velden en weigering van een leeg veld of een veld zonder bron.
- **[CLI-integratieproef](../../../backend/tests/test_onderbouwing_integration.py#L103).** Lees beide nieuwe velden
  en citaten na gewijzigde herextractie ongewijzigd terug. Een bron van een ander effect bij een nieuw veld geeft
  exit 1 zonder nieuwe aanbeveling of citaten.
- **Koersbereik.** Vergelijk bedragen vóór afronding en datums exact met de extrema in het venster van de P0-revisie.
  Toets in de PDF dezelfde datums, bedragen op centen en de bronmarkering naar de levering op p. 5. Toets de lacune
  als twee revisies van één levering dezelfde P0 en verschillende extrema hebben en de gebruikte revisie onherleidbaar is.
- **Ahold-PDF.** Vergelijk op p. 2 naam, aannametekst en zone van de omslag met p. 1. Toets ‘bij een nieuwe analyse’
  bij die rij en de afwezigheid van de geblokkeerde Tesco-variant in de volgtabel.
- **[HTTP-overloopproef](../../../backend/tests/test_rapport_integration.py#L284).** Een overlopende volgtabel
  geeft 409 zonder PDF, met ‘Prijs en kwaliteit’ als oorzaak.
- **Tekstruimte.** De bestaande [PDF-grensproef](../../bugfix/.archive/rapport-tekstruimte/report.md#acceptatie)
  geeft met de bestaande Ahold-gevoeligheden en zes velden van elk 300 tekens vijf pagina’s. De twee nieuwe velden
  hebben elk één eigen vindplaats. P. 4 toont hun volledige teksten. Volg beide markeringen naar het juiste
  document, de juiste passage en extractierevisie op p. 5.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin ziet op p. 1 het koersbereik naast de koersladder en op p. 2 toetsbare modeldrempels met hun gevolg.
Hij leest omzetblootstelling en deeloordelen op p. 4 en volgt hun bronmarkeringen naar p. 5.

## Beschermde invarianten

- Rekenkern, rekenversie, opgeslagen runs en bestaande aanbevelingen blijven ongewijzigd.
- De vier bestaande onderbouwingsvelden houden hun regels.
- Het rapportpad doet geen webrequest en leest alleen via modulecontracten.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` voert de koers- en PDF-proef uit en laat de Ahold-proef met
gevoeligheden en alle zes velden klaarstaan. Erwin opent de gemelde URL **Rapport R2**, klikt op **Rapport maken**
en bekijkt het rapport zoals hierboven beschreven.

## Buiten deze opdracht

Sector en sectorgenoten (geen bron in AIMM) en deeloordelen als losse tegels met een waardering.
