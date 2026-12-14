# Ontbrekende invoer verantwoorden

**Status:** open · 14 december 2026

**Doel** — Erwin kan per gevraagd tekort nagaan waarom de agent wel of geen waarde
kon leveren, wat AIMM ermee deed en welk deel van het oordeel daarvan afhangt.
Volg het [MVP-besluit](../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen).
Geen nieuwe rekenmethode of externe bron.

## Symptoom

In [run 550](../.archive/ontbrekende-invoer-als-aanname/report.md) waren de aanvullingen
bij alle zeven opgeslagen analyses leeg. De [acceptatieproef](http://localhost:8503/ai-chat/index?p=36&run=26779)
laat per aandeel niet zien wat gevraagd is en waarom een waarde ontbreekt.
Of de agent destijds iets had kunnen aanvullen, is onbekend.

## Oorzaak

De eerste vraag bevat `gevraagde_invoer`. De prompt laat onbewezen posten weg zonder
uitleg te vragen. In `analytics/_run_input.py` slaat `_aanvullen` posten zonder reden
of bron stil over. De detailweergave toont alleen verwerkte aanvullingen.
Daardoor kan een leeg resultaat ook een onvolledig antwoord verbergen.

## Gewenst gedrag

De bestaande analysevraag laat de agent per begrip in `gevraagde_invoer` uitleggen
wat hij op basis van het snapshot kan verantwoorden.

- Bij een schatting noemt hij de waarde, de vindplaats en hoe hij uit die gegevens
  tot de schatting komt.
- Laat hij de waarde open, dan legt hij uit welke informatie ontbreekt of waarom
  de beschikbare informatie onbruikbaar is. Hij benoemt het gevolg voor het oordeel.

De analyse bewaart de uitleg bij de uitkomst. Hergebruik de bestaande aannames en
herkomst. Ontbreekt een antwoord of is de onderbouwing onbruikbaar, meld dat en
ga verder waar mogelijk. Een ontbrekende toelichting start geen extra agentbeurt.

Het rapport en de ketenproef lezen dezelfde opgeslagen uitkomst via de analyse-API.
Ze hoeven de oorspronkelijke vraag niet opnieuw samen te stellen of zelf een reden
te bedenken.

## Beschermde invarianten

De analyse haalt geen bronnen op en wacht er ook niet op.
Feiten blijven intact. Een onbekende waarde blijft onbekend. Alleen de berekening
die de waarde nodig heeft valt uit. De bestaande P0-controle blijft gelden.

## Acceptatie

Gebruik de bestaande analyseproef met vaste invoer. Controleer dat een onderbouwde
schatting van minderheidsbelangen als aanname met bron terugkomt. Ontbreekt bewijs
voor de sectorbèta, dan blijft die open en ziet Erwin waarom de vermogenskosten
niet konden worden berekend. Een ontbrekend antwoord is herkenbaar als zodanig.

`sh scripts/verify-proefset-live.sh --acceptatie --alleen NN.AS,DGE.LSE`

Vergelijk voor de werkelijk gevraagde begrippen de opgeslagen uitleg met het
proefverslag en het rapport waar beschikbaar. Waren er geen tekorten, vermeld
dat in de proef. De vaste voorbeelden toetsen beide uitkomsten onafhankelijk
van de actuele datadekking.
