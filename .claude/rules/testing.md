# Testen

## Wanneer testen

Bij alleen Markdown volstaan syntax- en linkcontroles. Elk ander gewijzigd pad selecteert laag 1.
Draai gedragstests alleen voor gewijzigd gedrag dat nog bewijs vraagt.

## Welke controles

`sh scripts/verify-select.sh [<base>]` noemt de kleinste set; draai nooit standaard alles.
Draai ontbrekende controles na de commit tegelijk.
Automatische tests en acceptatieproeven gebruiken geen AI van AIMM.

## Alleen de kern testen

Houd alleen essentiële tests: rekenregels en bronregels, dataverlies en snapshots, toegang
en geheimen, back-up, release en deploy. Geen tests voor presentatie, teksten, randgevallen
of triviaal gedrag. Per regel één normaal en één faalgeval.
