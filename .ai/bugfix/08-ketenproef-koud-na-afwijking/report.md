# Ketenproef stopt bij een afwijkende momentopname in plaats van koud op te bouwen

**Status:** open
**Vastgelegd:** 2 december 2026 (looprun 283 en 284, acceptatie van spec 23 en 24)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elke acceptatie met `--acceptatie`.
**Git-basis bij onderzoek:** `a0d644c`

## Symptoom

In run 283 en 284 stopte `sh scripts/verify-ahold-keten-live.sh --acceptatie` in stap 2 met ‘teruggezette database,
bronbestanden of toetsinvoer wijken af van de koude opbouw’. Daardoor kreeg Ahold geen marktbegrippen, mislukte
Eerste analyse en kon de eigenaar geen analyse of rapport zien. In run 283 liet de Supervisor daarna met de hand koud
opbouwen; in run 284 bleef de eigenaarsproef zonder bewijs.

## Oorzaak

`scripts/verify-ahold-keten-live.sh:328-337` zet een warme momentopname terug, vergelijkt de vingerafdruk met die van
de koude opbouw en roept bij een verschil `fail` aan. De sleutel van de momentopname dekt kennelijk niet alles wat de
basis verandert, zodat een verouderde momentopname als warm geldt. De proef weigert die terecht, maar bereikt daarna
haar doel niet.

## Gewenst gedrag

Wijkt de teruggezette basis af, dan meldt de proef dat in één regel, zet ze de database leeg en bouwt ze de basis
koud op zoals zonder momentopname. Daarna bewaart ze de nieuwe momentopname onder dezelfde sleutel, zoals nu na een
koude opbouw. De vingerafdrukcontrole blijft; alleen de afloop verandert van stoppen naar koud opbouwen.

## Acceptatie

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse` met zijn afhankelijkheden; de map van
deze bugfix staat daarvoor bij die stap in de stappentabel.

- `sh -n scripts/verify-ahold-keten-live.sh` slaagt.
- Een acceptatie met een momentopname die afwijkt, eindigt met ‘Basisimport koud’ en een vervangen momentopname in
  `artifacts/acceptatie/verify-ahold-keten-live.log`, en zet Ahold klaar zoals de stap `eersteanalyse` vraagt.

## Buiten deze opdracht

De samenstelling van de sleutel, de bewaartermijn van zeven dagen en de inhoud van de basis.
