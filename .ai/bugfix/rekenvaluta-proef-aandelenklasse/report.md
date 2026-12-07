# Live-proef rekenvaluta stuurt een ongeldige aandelenklasse

**Status:** open
**Doel:** de live-proef van de rekenvaluta draait door en bewijst met echte ESEF-filings dat een aandeel met
tussentijdse filings de rekenvaluta van zijn jaarfiling krijgt.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Alleen het script verandert.
**Vastgelegd:** 7 december 2026, na run 341 (besluit Erwin: "Script herstellen"). Specreview 293: review 1
verwerkt.
**Git-basis bij onderzoek:** `c28f45b7`

## Symptoom

De acceptatieproef van run 341 (`artifacts/acceptatie/verify-rekenvaluta-uit-jaarfiling-live.log`, r. 387–393)
stopte bij het aanmaken van Novo Nordisk met HTTP 422. ESEF-import, snapshot en de controle op de rekenvaluta zijn niet
bereikt. De [bugfix rekenvaluta uit de jaarfiling](../.archive/rekenvaluta-uit-jaarfiling/report.md) is daardoor
alleen met synthetische data bewezen.

## Oorzaak

`scripts/verify-rekenvaluta-uit-jaarfiling-live.sh` (r. 34) stuurt `"share_class":"B"`. De API accepteert alleen
`SHARE_CLASSES` uit `backend/src/aimm/securities/contracts.py` ("Gewoon", "Preferent", "Klasse A", "Klasse B",
"Certificaat") en weigert een andere waarde met 422. De andere live-scripts sturen "Gewoon".

## Gewenst gedrag

Het script stuurt `"share_class":"Klasse B"`: NOVO-B is een B-aandeel en "Klasse B" is een toegestane klasse. Verder
verandert er niets.

## Acceptatie

`sh scripts/verify-rekenvaluta-uit-jaarfiling-live.sh --acceptatie`
- Het log bevat "VERIFICATIE GESLAAGD" en de drie eisen geslaagd: nieuwste ESEF-filing tussentijds, rekenvaluta
  DKK met het label van het laatste boekjaar, geen combinatie met "rekenvaluta onbekend".
- **Wat Erwin daarna ziet:** in de acceptatieomgeving Novo Nordisk → Snapshots met "Rekenvaluta DKK · boekjaar 2025 ·
  ESEF". Op aimm-dev verandert niets.

## Beschermde invarianten

Backend, frontend, tests en de andere scripts blijven gelijk.
