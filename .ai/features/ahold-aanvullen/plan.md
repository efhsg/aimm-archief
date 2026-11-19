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

## Jaarstand en peildatumstand (R4-F1)

- Elke EODHD-bron van `aandelen_uitstaand` in een snapshot draagt de kwartaaldatum die EODHD
  noemt (`SnapshotSource.on_date`), ook de jaarstand die via de kalender aan boekjaareinde
  2025-12-28 hangt (EODHD-datum 2025-12-31).
- Op de peildatum telt een stand met alleen EODHD-bronnen uitsluitend via de aanvulregel:
  kwartaaldatum op of vóór de peildatum, hoogstens 120 dagen oud. Valt de peildatum op een
  boekjaareinde, dan geeft een latere EODHD-datum dus niet de peildatumstand.
- Regressie: `test_jaarstand_draagt_eodhd_datum_en_peildatum_niet_later`.
- De live-proef toont jaarstand en peildatumstand apart, elk met bron en kwartaaldatum, en
  maakt daarvoor ook een snapshot op 2025-12-28.

## Slotkoers uit eerdere leveringen (R4-F2)

- De slotkoers op de peildatum komt uit elke geslaagde koersimport van de notering
  (`latest_close`), niet alleen uit de nieuwste; bij gelijke handelsdag wint de nieuwste import.
- Regressie: `test_slotkoers_uit_eerdere_levering_als_nieuwste_haar_mist`.

## Kwartaalstand uit eerdere leveringen (R5-F1)

- De aandelenstand op de peildatum komt uit elke geslaagde fundamentalsimport van de notering
  (`latest_quarter_shares`), niet alleen uit de nieuwste: de recentste kwartaaldatum op of
  hoogstens 120 dagen vóór de peildatum; bij gelijke datum wint de nieuwste import.
- Regressie: `test_kwartaalstand_uit_eerdere_levering_als_nieuwste_haar_mist`.

## Keuze op een boekjaareinde (R5-F2)

- Valt de peildatum op een boekjaareinde en staat daar een actuele keuze, dan blijft de
  EODHD-bronrij in de bevestiging; de opgenomen keuze draagt de kwartaaldatum van EODHD.
- Regressie: `test_keuze_op_boekjaareinde_houdt_eodhd_kwartaaldatum`.

## Kolom Boekjaar (R5-F3)

- De kolom toont de datum van de combinatie (het boekjaareinde 28 december 2025), de
  EODHD-kwartaaldatum staat in de brondetails.

## Keuzebron na een nieuwe import (R6-F1)

- Een gekozen EODHD-aandelenstand zonder bronrij in de nieuwste levering krijgt in het snapshot
  de kwartaaldatum uit de levering die de keuze aanwijst (`delivered_shares`), als de waarde
  gelijk is. De automatische aanvulling houdt de grens van 120 dagen.
- Regressie: `test_keuze_op_boekjaareinde_houdt_eodhd_kwartaaldatum[nieuwe-import]`.

## Open blok bij een nieuwe indeling (R6-F2)

- Elke regel staat in de groep die de API nu noemt; de invoer van het open blok staat bij de
  bevestiging (`Draft`), zodat het blok met zijn invoer naar de andere tabel verhuist.
- Regressie: proef 3 in `scripts/invoerbehoud.mjs` (`sh scripts/verify-invoerbehoud.sh`).

## R7-F1: opslag loopt door als het blok verhuist

- De opslag (verzoek, bezet en fout) staat bij Bevestiging, niet in het blok. Verhuist het blok
  naar de andere tabel, dan breekt het verzoek niet af en blijft Opslaan bezet; alleen het
  verlaten van Bevestiging breekt het af. Eén opslag tegelijk.
- Regressie: proef 3 in `scripts/invoerbehoud.mjs` houdt het antwoord op de opslag vast,
  bevestigt intussen boekjaar 2025 en verwacht één opslagverzoek en de jaarstand onder Aanvullend.
