# Rapport zonder lacunes voor koersbereik, controlepunten en twee oordelen

**Doel** — Het rapport toont voor elk aandeel koersbereik, controlepunten, omzetblootstelling en deeloordelen in
plaats van `[ontbreekt: …]`, zoals het Ahold-rapport van de skill (`aandeel-report-handoff/examples/Ahold/analyse.pdf`).
**Vereiste kwaliteit** — Bestaande opslag en routes hergebruiken: Evidence-koersen, de opgeslagen run en de
onderbouwing van [R2](../.archive/r2-rapport/spec.md). Geen nieuwe rekenregel, geen webrequest in het rapportpad.
**Volgorde** — Na [rapport-gevoeligheden-argumenten](../../bugfix/rapport-gevoeligheden-argumenten/report.md):
de controlepunten gebruiken dezelfde aannametekst.

## Resultaat

1. **Koersbereik (F), p. 1.** Toon de laagste en hoogste slotkoers van de notering van P0 in de 12 maanden tot en met
   de koersdatum, met hun datum en een bronmarkering. Gebruik de bestaande Evidence-koersen. Zijn er geen koersen,
   toon dan `[ontbreekt: koersbereik laatste 12 maanden]`.
2. **Controlepunten (M), p. 2 ‘Wat moet je volgen?’.** De rijen komen uit de opgeslagen run:
   - slotkoers op of onder K(q) geeft KOPEN;
   - slotkoers boven K(houdgrens) geeft VERKOPEN;
   - elke gevoeligheid met een andere zone geeft een rij met haar naam, aanname en zone.

   WANNEER is ‘elke slotkoers’ bij de koersrijen en ‘bij een nieuwe analyse’ bij een gevoeligheid. Een onbruikbare
   grens toont haar status. Zonder rijen blijft de lacune staan.
3. **Twee oordeelvelden (O).** De onderbouwing bij `aimm aanbeveling vastleggen` krijgt de optionele velden
   `omzetblootstelling` en `deeloordelen`. Ze gelden en worden opgeslagen zoals de vier bestaande velden: 1–300
   tekens, minstens één bron, onveranderlijk. P. 4 toont ze met hun bronmarkeringen in plaats van de lacunes; p. 5
   noemt hun vindplaats. Een ontbrekend veld blijft `[ontbreekt: …]`.

## Meetbare acceptatie

- **Eenheidstests, per regel een normaal geval en een faalgeval:**
  - koersbereik met koersen, en zonder koersen;
  - controlepunten met bruikbare grenzen en een omslaande gevoeligheid, en met een onbruikbare K(q);
  - een onderbouwing met de twee nieuwe velden, en een weigering van een leeg veld of een veld zonder bron.
- **Koersbereik:** laag, hoog en hun datums zijn gelijk aan de minimum- en maximumslotkoers in de Evidence-koersen
  van het venster; afwijking 0.
- **Tekstruimte:** bij vier bestaande velden van 300 tekens plus twee nieuwe velden van 300 tekens geeft het rapport
  vijf pagina’s ([rapport-tekstruimte](../../bugfix/.archive/rapport-tekstruimte/report.md)).
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin ziet op p. 1 het koersbereik naast de koersladder, op p. 2 toetsbare drempels met hun gevolg, en op p. 4 de
omzetblootstelling en de deeloordelen met hun bron.

## Beschermde invarianten

- Rekenkern, rekenversie, opgeslagen runs en bestaande aanbevelingen blijven ongewijzigd.
- De vier bestaande onderbouwingsvelden houden hun regels.
- Het rapportpad doet geen webrequest en leest alleen via modulecontracten.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` legt in de acceptatieomgeving een aanbeveling vast met alle zes
velden en laat de Ahold-proef met gevoeligheden klaarstaan. Erwin opent de gemelde run-URL, klikt op **Rapport** en
ziet koersbereik, controlepunten, omzetblootstelling en deeloordelen.

## Buiten deze opdracht

Sector en sectorgenoten (geen bron in AIMM) en deeloordelen als losse tegels met een waardering.
