# Bruto schuld uit het 10-Q en elke bronafwijking gemeld

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde balans op de peildatum (point-in-time).
Bruto schuld is leningen plus leases (AF-14). Bij verschil beslist de bronvolgorde ESEF > SEC > document > EODHD
(besluit D2); een verschil boven 0,5% is een melding.
**Doel:** Een VS-filer opent op het nieuwste gepubliceerde 10-Q, ook als dat 10-Q geen langlopende lening tagt.
Elke bron telt als kandidaat voor de opening, met of zonder EODHD-rij. Een gekozen hogere bron noemt elke lagere bron
die meer dan 0,5% afwijkt.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Hergebruik `_sec_debt_total`, `_filled`, `_by_source_order` en het
bestaande script `scripts/verify-kwartaal-uit-sec-10q-live.sh`. Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026. Vervolg op [kwartaal-uit-sec-10q](../.archive/kwartaal-uit-sec-10q/report.md)
(run 505): de acceptatieproef faalde, de reviewbevindingen R1-F6 en R1-F7 bleven open en Erwin accepteerde de release.

## Symptoom

- De proef van run 505 (`artifacts/acceptatie/verify-kwartaal-uit-sec-10q-live.log`, bronversie `bf137a9d`) eindigt met
  VERIFICATIE MISLUKT.
- Lululemon opent op 2 augustus 2026 (10-Q `0001397187-26-000127`), met 106.566.000 aandelen en TTM-omzet 11.094,0 mln
  tot Q2. De melding is "kwartaalbalans 2026-10-31 niet bruikbaar (bruto_schuld_totaal ontbreekt)".
- Het 10-Q `0001397187-26-000150` staat volledig in `sec_quarters`. Per 1 november: leases 345,3 + 1.832,2 mln,
  `ShortTermBorrowings` 0, geen langlopende-leningtag.
- Ook bij de opening op Q2 komt de bruto schuld uit EODHD (2.141,1 mln), niet uit het 10-Q.
- Review run 505, R1-F6: zonder EODHD-rij slaat de opening een documentbalans over die via de jaarbalans compleet
  wordt. De bestaande proef opent dan op 30 juni in plaats van 27 september.
- Review run 505, R1-F7: de hogere bron telt zonder melding. Voorbeelden: SEC-kas 3.559 tegenover documentkas 3.630,18,
  SEC-TTM 115 tegenover document-TTM 110, SEC-aandelen 104.013.000 tegenover EODHD 112.900.000.

## Oorzaak

- `_sec_debt_total` (`evidence/normalization.py:1121`) telt de leningen alleen als nul als het 10-Q géén lening- of
  kortlopende-schuldtag heeft. Lululemon tagt `ShortTermBorrowings` = 0. Daardoor gaat `_sec_loans` zoeken naar
  `LongTermDebt*`, vindt niets en geeft de reden "leningen niet aantoonbaar inclusief kortlopend deel". Het 10-Q levert
  dan geen bruto schuld.
- `opening_values` (`evidence/completeness.py:1323`) neemt een documenteinde alleen als kandidaat als het bericht alle
  vijf posten geeft (`_document_balance`), en een 10-Q-einde alleen via de kas.
- `_by_source_order` (`completeness.py:1459`) vergelijkt alleen met EODHD. Het document en de losse EODHD-aandelenstand
  blijven buiten de vergelijking. De TTM-keuze in `ttm_values` vergelijkt de YTD-route niet met een documentroute.

## Gewenst gedrag

1. **Leningen zonder langlopende tag (10-K en 10-Q, één regel).** Heeft het bericht geen `LongTermDebt*`-tag, dan
   zijn de leningen de getagde kortlopende schuld (`ShortTermBorrowings`, `CommercialPaper`), anders nul. Het bronpad
   meldt "geen tag voor langlopende leningen in <bericht>". Met een `LongTermDebt*`-tag blijft `_sec_loans` gelijk.
   Bij Lululemon geeft het 10-Q per 1 november bruto schuld 2.177,5 mln (leases, leningen 0).
2. **Elke bron is kandidaat.** Elk 10-Q- en documenteinde na het laatste boekjaareinde t/m de peildatum is een
   kandidaat-kwartaal, ook zonder EODHD-rij. Dezelfde aanvulling geldt als met een EODHD-rij: per post de bronvolgorde,
   dan een werkkapitaalpost uit de jaarbalans als kas en bruto schuld er zijn. Een kwartaal opent als na aanvulling
   alle vijf `OPENING_CONCEPTS` er zijn; anders volgt de bestaande melding per overgeslagen kwartaal.
3. **Elke afwijking is een melding.** Voor elke openingspost, de aandelenstand en elke TTM-stroom geldt: de hoogste
   bron telt, en elke lagere bron die meer dan 0,5% afwijkt staat in de melding, met waarde en vindplaats. Niets wordt
   overschreven of weggegooid.
4. **Wat Erwin daarna ziet:** na "Snapshot maken" en een nieuwe analyse voor Lululemon:
   - opening op 1 november 2026 uit het 10-Q, met bruto schuld 2.177,5 mln en de melding over de leningen;
   - 104,0 mln aandelen, met een melding dat EODHD afwijkt;
   - TTM-omzet en TTM-bedrijfsresultaat tot en met Q3.

## Acceptatie

- `sh scripts/verify-kwartaal-uit-sec-10q-live.sh --acceptatie`
- Het bestaande script controleert ook bruto schuld 2.177.518.000 uit `sec` op 2026-11-01 (vindplaats 10-Q
  `0001397187-26-000150`, ±0,5%). Verder ongewijzigd: opening 2026-11-01 met bron `sec`, aandelen 104.013.000,
  TTM-omzet 10.871,4 mln (±0,5%), en ASML.AS opent op 2026-09-30 uit EODHD.
- Tests per regel, door bestaande tests in `backend/tests/test_kwartaal_uit_sec_10q.py` aan te passen of aan te vullen:
  - **Regel 1:** een 10-Q met `ShortTermBorrowings` 0 en leases geeft bruto schuld = leases met de melding. Een 10-Q met
    `LongTermDebt` zonder kortlopend deel geeft de bestaande reden.
  - **Regel 2:** de proef van R1-F6 (vier documentposten, leveranciersschulden uit de jaarbalans, geen EODHD-rij) opent
    op 27 september. Zonder kas valt dat kwartaal terug met de bestaande melding.
  - **Regel 3:** SEC-kas tegenover afwijkende documentkas geeft een melding met beide waarden. Binnen 0,5% geen melding.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een 10-K of 10-Q met `LongTermDebt*`-tag geeft dezelfde bruto schuld als nu.
- Zonder SEC-kwartaalfeiten (EU, buitenlandse filers) geeft een bruikbare EODHD-balans dezelfde opening en TTM als nu.
- De tests van run 490, 500 en 505 (`test_opening_peildatum.py`, `test_kwartaalopening_document.py`,
  `test_kwartaal_uit_sec_10q.py`) slagen, op verwachte nieuwe meldingen na.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- **Leningen onder een bedrijfseigen tag** (extensie-taxonomie): eerst een controle die laat zien dat het oordeel
  ervan afhangt.
- **De aandelenstand van het voorblad (`dei`)** en **exchangeable shares van Lulu Canadian Holding**: zoals in
  kwartaal-uit-sec-10q.
