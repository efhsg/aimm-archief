# Testen

## Wanneer testen

- Draai alleen tests als de wijziging verandert wat het product doet en dat gedrag nog niet
  bewezen is. Anders volstaan syntax- en linkcontroles.
- Draai altijd de kleinste set die de wijziging dekt. Nooit meer.

## Welke controles

`sh scripts/verify-select.sh [<base>]` noemt de set; draai die na de commit, tegelijk. In de
lus draait de server `check.sh` en de integratiesuite; draai daar zelf alleen gerichte tests
en de verify-scripts uit de set. EODHD-aanvragen zijn een abonnement.

## Alleen de kern testen

Maak alleen tests voor de kern: rekenregels en bronregels, dataverlies en snapshots,
toegang en geheimen, back-up, release en deploy. Geen tests voor presentatie, teksten of
triviaal gedrag. Per regel één normaal en één faalgeval.
