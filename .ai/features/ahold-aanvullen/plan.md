# Ahold-aanvullen — reviewdossier

## `aandelen_uitstaand` op de peildatum (R3-F1, R3-F2)

De geaccepteerde spec (resultaat 2 en acceptatiepunt 5) regelt dit nu zelf:

- De stand komt uit de opgeslagen EODHD-kwartaalstand van de notering; er geldt geen marge
  tegenover het Q4-bericht meer. Daarmee vervalt R3-F1.
- Het snapshot bewaart de kwartaaldatum die EODHD bij de stand noemt (`provider_key`), en de
  grens van 120 dagen telt vanaf die datum. De boekjaarkalender speelt voor deze datering geen
  rol meer; de afleiding via `eodhd_period_links` is verwijderd. Daarmee vervalt R3-F2.

Regressie in `backend/tests/test_snapshot_http_integration.py`
(`test_snapshot_vult_peildatum_uit_opgeslagen_notering_aan`):

- EODHD-datum 2026-09-30, kwartaal vastgelegd tot 2026-09-27: 2027-01-28 (120 dagen) telt mee,
  2027-01-29 (121 dagen) niet, 2026-09-27 (vóór de EODHD-datum) niet.
- Afwijkend boekjaareinde 2025-12-28, EODHD-datum 2025-12-31, zonder Q4-regel: 2026-04-30
  (120 dagen) telt mee met datum 2025-12-31, 2026-05-01 (121 dagen) niet.

## Slotkoers in een andere valuta (R3-F3)

De spec zegt nu: een notering in een andere valuta dan EUR valt buiten deze spec. Geen wijziging.
