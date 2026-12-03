# Testen

## Wanneer testen

Bij alleen Markdown volstaan syntax- en linkcontroles. Elk ander gewijzigd pad selecteert laag 1.
Draai aanvullende gedragstests alleen voor gewijzigd productgedrag dat nog bewijs vraagt.

## Welke controles

`sh scripts/verify-select.sh [<base>]` noemt de kleinste set. Herkent de selector alleen
commentaar of lege regels in een bestaand bestand, dan selecteert dat pad geen extra controle.
Draai ontbrekende controles na de commit tegelijk. In de lus draaien alleen de servercontroles tests:
laag 1, de integratiesuite en de geselecteerde verify-scripts, met hergebruik van groen bewijs; de hook
draait de live-proef. Live-proeven
gebruiken echte bronnen (EODHD op abonnement) en draaien op aanvraag of bij de afgesproken acceptatie.

## Alleen de kern testen

Houd alleen essentiële tests: rekenregels en bronregels, dataverlies en snapshots, toegang
en geheimen, back-up, release en deploy. Geen tests voor presentatie, teksten, randgevallen
of triviaal gedrag. Per regel één normaal en één faalgeval. Een niet-essentiële test gaat weg.
Draai alleen de tests die een wijziging raakt, nooit standaard alles.
