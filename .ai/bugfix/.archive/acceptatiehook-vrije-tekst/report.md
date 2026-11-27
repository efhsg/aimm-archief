# Acceptatiehook weigert op een vermelding van een verify-script in vrije tekst

**Status:** opgelost in `a90093f` (27 november 2026)
**Vastgelegd:** 27 november 2026 (verzoek Erwin: KISS, geen poorten die de voortgang remmen)
**Herkomst:** loop-run 222, opdracht [rapport-gevoeligheden-argumenten](../../rapport-gevoeligheden-argumenten/report.md).

## Symptoom

Run 222 gaf PASS (score 8), maar de acceptatie stopte direct met ‘the hook .promptmanager/acceptance-start.sh
exited with 1’. In de sectie Acceptatie liep een opsomming door op een regel die begon met
`` `scripts/verify-ahold-keten-live.sh` (regel 1104) ``. De hook telde die als tweede voorbereidingsregel en
weigerde met ‘meer dan één voorbereidingsregel’.

## Oorzaak

`.promptmanager/acceptance-start.sh` leest elke regel die met een verify-codefragment begint als configuratie en
weigert bij meer dan één of bij een afwijkende vorm.

## Gewenst gedrag

- De hook zoekt in de sectie alleen het exacte commando `` `sh scripts/verify-<naam>-live.sh --acceptatie` ``. De
  eerste treffer telt; andere tekst negeert hij. Alleen dat exacte commando kan draaien.
- Zonder treffer volgt de standaardseed. Een genoemd script dat niet bestaat, blijft een weigering.

## Acceptatie

- `sh scripts/verify-acceptance-start.sh` slaagt, ook met een vermelding van een verify-script in proza naast de
  voorbereidingsregel.
- `sh scripts/check.sh` slaagt.
