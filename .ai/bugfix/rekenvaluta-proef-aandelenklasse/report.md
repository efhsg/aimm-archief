# Live-proef rekenvaluta: ongeldige aandelenklasse en een eis die verloopt

**Status:** open
**Doel:** de live-proef van de rekenvaluta draait door en bewijst met echte ESEF-filings dat de rekenvaluta uit de
jaarfiling komt, ook als er nieuwere tussentijdse filings zijn. De proef blijft geldig als het register verandert.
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

Daarnaast eist het script dat de nieuwste ESEF-filing van Novo Nordisk tussentijds is. Dat geldt nu (nieuwste filing: juni 2026),
maar niet meer zodra Novo de jaarfiling over 2026 indient; dan faalt de proef terwijl de code klopt.

## Gewenst gedrag

1. Het script stuurt `"share_class":"Klasse B"`: NOVO-B is een B-aandeel en "Klasse B" is een toegestane klasse.
2. "Nieuwste ESEF-filing tussentijds" wordt een vermelding in het log, geen eis: het script logt het periode-einde van
   de nieuwste filing en of die tussentijds is. De eisen blijven: rekenvaluta DKK met het label van het laatste
   boekjaar uit de kalender, en geen combinatie met "rekenvaluta onbekend".
3. De kop van het script beschrijft de eisen zo. Verder verandert er niets.

## Acceptatie

`sh scripts/verify-rekenvaluta-uit-jaarfiling-live.sh --acceptatie`
- Het log bevat "VERIFICATIE GESLAAGD", de twee eisen geslaagd (rekenvaluta DKK met het label van het laatste
  boekjaar, geen combinatie met "rekenvaluta onbekend") en de vermelding van de nieuwste filing, op dit moment
  tussentijds.
- **Wat Erwin daarna ziet:** in de acceptatieomgeving Novo Nordisk → Snapshots met "Rekenvaluta DKK · boekjaar 2025 ·
  ESEF". Op aimm-dev verandert niets.

## Beschermde invarianten

Backend, frontend, tests en de andere scripts blijven gelijk.
