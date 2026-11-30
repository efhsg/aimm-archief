# Kasbrugtoets eist leasebetalingen ook als die binnen CFO vallen

**Status:** open
**Vastgelegd:** 29 november 2026 (beoordeling van de generieke werking van kasbrug-kruistoets)
**Herkomst:** code-inspectie op `141808d`; geen run of data.
**Git-basis bij onderzoek:** `141808d`
**Spec:** [Kasbrugtoets](../../features/.archive/kasbrug-kruistoets/spec.md), Resultaat 2 en 3

## Symptoom

Een aandeel waarvan de leasebetalingen binnen CFO vallen (`leasebetalingen_buiten_cfo` is onwaar) en dat geen
aparte leaseregel in het kasstroomoverzicht heeft, krijgt de toets ‘niet van toepassing’ met de reden
‘leasebetalingen ontbreekt’. Dat geldt bijvoorbeeld voor een US GAAP-onderneming met alleen operationele leases.
Volgens Resultaat 2 telt het bedrag dan niet mee, dus de toets had bruikbaar moeten zijn.

## Oorzaak

`gerealiseerd` in `backend/src/aimm/analytics/kasbrug.py` (regel 31) eist alle vier begrippen, `leasebetalingen`
ook, vóórdat het kijkt of leasebetalingen buiten CFO vallen. `toets` leest `leasebetalingen` al alleen als ze
buiten CFO vallen.

## Gewenst gedrag

- `leasebetalingen` is alleen vereist, en mag alleen dan niet negatief zijn, als `leasebetalingen_buiten_cfo`
  waar is.
- Vallen de leasebetalingen binnen CFO, dan is de gerealiseerde vrije kasstroom `operationele_kasstroom` −
  `capex_totaal` − `betaalde_rente_buiten_cfo`, met of zonder `leasebetalingen` in het snapshot. De rij ‘Rente en
  leases’ bevat dan alleen de rente.
- Verder blijven de toets en de huidige rekenversie (8) gelijk. Geen migratie, geen catalogus- of rekenversiewijziging.

## Acceptatie

- **Eenheidstest in `backend/tests/test_kasbrug.py`:**
  - leases binnen CFO zonder `leasebetalingen` geeft dezelfde bruikbare waarde als met;
  - leases buiten CFO zonder `leasebetalingen` geeft ‘niet van toepassing’ met ‘leasebetalingen ontbreekt’.
- `sh scripts/check.sh` slaagt. `aimm analyse herhaal` geeft 0 verschillen op de v8-run van de
  ketenproef.

Erwin hoeft niets te openen: Ahold heeft een leaseregel buiten CFO, dus zijn rapport verandert niet. De
servercontroles leveren het bewijs.
