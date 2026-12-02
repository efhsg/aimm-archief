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

## Reparatie

- Oorzaak vastgesteld: vóór het terugzetten sloot `sluit_toegang` de leverancierstoegang;
  een afwijkende vingerafdruk riep vervolgens `fail` aan, zodat de koude opbouw en het
  vervangen van de momentopname niet werden bereikt.
- Bij een afwijking meldt het script nu één regel `Basisimport koud`, verwijdert het de
  projectcontainers en hun volumes (database en bronbestanden), start het de lege database
  en herstelt het de leverancierstoegang. Daarna voert het de bestaande `basis` en opslag
  onder dezelfde sleutel uit. De vingerafdrukcontrole en het geldige warme pad blijven
  behouden. De bugfixmap is toegevoegd aan de stap `eersteanalyse`, met de bestaande
  afhankelijkheid `marktbegrippen`.
- Controle: `sh -n scripts/verify-ahold-keten-live.sh` slaagde (exit 0).
- Gerichte gedragscontrole: `python3 artifacts/ketenproef-koud-check.py` slaagde (exit 0).
  Deze voert de werkelijke shellblokken voor vingerafdruk, toegangssluiting, padkeuze en
  opslag uit met nagebootste Docker-acties en basisimport. De startversie stopte bij de
  afwijkende database met exit 1. De gewijzigde versie doorliep afwijkingen in database,
  bronbestanden en toetsinvoer met exit 0: eerst leegmaken, dan koud opbouwen met
  geëxporteerde leverancierstoegang, nieuwe toetsinvoer en een vervangen momentopname met
  kloppende vingerafdruk onder dezelfde sleutel. Ook een geldige warme momentopname en
  een ontbrekende momentopname slaagden. De stapselectie gaf uitsluitend
  `marktbegrippen eersteanalyse`. Er zijn geen live-bronnen aangeroepen.
- `sh scripts/verify-select.sh` slaagde (exit 0) en selecteerde alleen
  `sh scripts/check.sh`; die volledige controle is in deze stap niet uitgevoerd.
  `git diff --check` slaagde (exit 0).
