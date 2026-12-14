# Testen

## Wanneer testen

Bij alleen Markdown volstaan syntax- en linkcontroles. Elk ander gewijzigd pad selecteert laag 1.
Draai aanvullende gedragstests alleen voor gewijzigd productgedrag dat nog bewijs vraagt.

## Welke controles

`sh scripts/verify-select.sh [<base>]` noemt de kleinste set; draai nooit standaard alles.
Draai ontbrekende controles na de commit tegelijk.

## Alleen de kern testen

Houd alleen essentiële tests: rekenregels en bronregels, dataverlies en snapshots, toegang
en geheimen, back-up, release en deploy. Geen tests voor presentatie, teksten, randgevallen
of triviaal gedrag. Per regel één normaal en één faalgeval. Een niet-essentiële test gaat weg.
