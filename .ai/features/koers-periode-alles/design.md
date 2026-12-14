# Overzicht · Koers

De koerskaart volgt het [schermontwerp van Overzicht](../.archive/05-overzicht-kwaliteit-prijs/design.md)
en de [schermregels](../../../.claude/rules/ui.md).

De kaart opent op **1 jaar**. De knoppen staan van lang naar kort in één groep
**Alles · 10 · 5 · 3 · 1**. Alleen perioden uit `koersverandering` zijn zichtbaar.
Verdwijnt de gekozen periode bij wisselen van aandeel of bijwerken, dan wordt 1 weer actief.
Een schermlezer leest ‘Alles’ en bij de getallen steeds het aantal jaar.

**Alles** verschijnt alleen als de oudste getekende slotkoers vóór het begin van de
langste beschikbare jaarperiode ligt. Eén klik toont de hele lokaal opgeslagen reeks
van de notering. De lijn, de aflezing en de verandering beginnen op dezelfde datum.
Naast de verandering staat ‘sinds <begindatum>’. Bij een onbewezen splitsingsbreuk
blijft de lijn onderbroken en ontbreekt de verandering over die breuk.

Wisselen gebruikt de al geladen gegevens. De import blijft vijf jaar ophalen.
