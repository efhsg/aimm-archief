# Volgmoment uit kalender en run

**Doel** — Het rapport toont voor elk aandeel wanneer Erwin opnieuw kijkt en welke drempel telt. Dit Volgmoment
komt uit de boekjaarkalender en de opgeslagen run, zonder AI en ook zonder aanbeveling.

**Vereiste kwaliteit** — Volgmoment is M, herleidbaar en bij dezelfde kalender en run gelijk. Toon per
ontbrekend deel de status met reden.

## Resultaat

1. **Volgdatum.** Trek de boekjaarkalender door met `periods_until`. Neem de vroegste publicatiegrens na de
   koersdatum: 60 dagen na een kwartaaleinde of 120 dagen na een boekjaareinde (`due_in_window`). Bij gelijke
   grens wint het kwartaal. Zonder boekjaarkalender verschijnt ‘geen boekjaarkalender’.
2. **Drempel.** Kies uit de opgeslagen `grensafstanden` de bruikbare grens met de kleinste absolute afstand,
   bij gelijke afstand beide. Toon de drempel zoals bij de [controlepunten op p. 2](../.archive/rapport-lacunes/spec.md#resultaat),
   met de opgeslagen zonestatus en reden bij een modelzone zonder label. Zonder bruikbare grens verschijnen beide
   opgeslagen grensstatussen en redenen.
3. **Rapport.** P. 1 toont ‘VOLGMOMENT · M’ met kop ‘<periode>-bericht · uiterlijk <volgdatum>’ boven de
   drempel. P. 5 toont dezelfde tekst in de rij Volgmoment met M. Dit vervangt het opgeslagen volgmoment.
4. **Aanbeveling.** Vraag en schema van de aanbevelingsopdracht laten volgmoment weg. Validatie eist het veld
   niet. `aimm aanbeveling vastleggen` aanvaardt het optioneel volgens de bestaande regels.

## Meetbare acceptatie

- **Eenheidstests.** Toets koersdatums één dag vóór en op de publicatiegrens van kwartaal en boekjaar en de status
  zonder kalender. Toets de dichtstbijzijnde grens, gelijke afstand en statussen met reden zonder bruikbare grens.
- **Opdracht- en CLI-proef.** De instructie vraagt geen volgmoment, beide schemavarianten missen het veld en
  uitvoer zonder veld wordt opgeslagen. De CLI weigert een ongeldig volgmoment. Een geldig volgmoment geeft
  exit 0 en dezelfde datum en drempel bij teruglezen.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met `volgmoment-model` bij `voorpagina`. Toets op p. 1 en
  p. 5 periode en datum tegen de proefkalender en de drempel op weergaveprecisie tegen `houdprijs` of
  `gewogen.koopgrens`, gekozen via `grensafstanden`.
- **PDF-terugvalproef.** Toets op beide pagina’s zonder aanbeveling signaal M en dezelfde waarden tegen de eigen
  proefdata. Zonder kalender staat de status naast de drempel. Bij onbruikbare grenzen staan hun opgeslagen
  statussen en redenen naast de volgdatum.
- De controles op het opgeslagen volgmoment vervallen in de ketenproeven, ook in `aanbeveling`. De controles op
  Kwaliteit, Kans en Risico blijven gelden.

## Beoordeelbare acceptatie

- Erwin wijst in de tegel op p. 1 periode, volgdatum en modeldrempel aan en legt uit wat de drempel betekent.

## Beschermde invarianten

- Opgeslagen runs, snapshots en aanbevelingen veranderen niet; geen migratie, geen catalogus- of rekenversie.
- Kwaliteit, Kans en Risico blijven O uit de aanbeveling.
- Een run zonder `grensafstanden` blijft rapporteerbaar, met ‘niet in deze versie’ bij de drempel.
- Geen webrequest in een lees- of analysepad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `voorpagina`. Erwin opent de gemelde run en kiest
**Rapport maken** voor de beoordeelbare acceptatie.

## Buiten deze opdracht

Kwaliteit, Kans en Risico deterministisch maken; publicatiedatums van de onderneming ophalen; drempels op andere
begrippen dan de slotkoers.
