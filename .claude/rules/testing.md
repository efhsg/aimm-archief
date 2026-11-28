# Testen

## Wanneer testen

Bij alleen Markdown volstaan syntax- en linkcontroles. Elk ander gewijzigd pad selecteert laag 1.
Draai aanvullende gedragstests alleen voor gewijzigd productgedrag dat nog bewijs vraagt.

## Welke controles

`sh scripts/verify-select.sh [<base>]` noemt de kleinste set. Herkent de selector alleen
commentaar of lege regels in een bestaand bestand, dan selecteert dat pad geen extra controle.
Draai ontbrekende controles na de commit tegelijk. In de lus draait de server laag 1 en de
integratiesuite. Draai daar zelf gerichte tests en geselecteerde verify-scripts. Live-proeven
gebruiken echte bronnen (EODHD op abonnement) en draaien op aanvraag of bij de afgesproken acceptatie.
Noemt de opdracht een acceptatieproef, dan levert de bouwer een resultaat dat haar doorstaat: draai
vóór je verslag `PROMPTMANAGER_TASK_PATH=<opdrachtmap> sh .promptmanager/acceptance-start.sh <COMPOSE_PROJECT_NAME>`
zoals de lus dat doet, en meld de uitkomst. Een weggevallen bron (exit 1 met de bronregel) keurt de code niet af.

## Alleen de kern testen

Maak alleen tests voor de kern: rekenregels en bronregels, dataverlies en snapshots,
toegang en geheimen, back-up, release en deploy. Geen tests voor presentatie, teksten of
triviaal gedrag. Per regel één normaal en één faalgeval.
