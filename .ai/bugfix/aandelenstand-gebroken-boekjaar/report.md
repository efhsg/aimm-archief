# Aandelenstand per boekjaar bij een gebroken boekjaar

**Status:** open; bouwen na `sec-balans-juiste-10k` (eigen balansdatum van een 10-K)
**Doel:** de eerste analyse leidt de historische K/W-band af uit de aandelenstand per boekjaar, als basis voor het
prijsoordeel. Bij een boekjaar dat niet op 31 december eindigt, ontbreekt die stand in elk boekjaar, en rekent de
analyse met aangenomen multiples. Gezien bij Apple (boekjaar tot september): vijf boekjaren "aandelen_uitstaand
ontbreekt", oordeel VERKOPEN op multiples 16 tot 28.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Alleen de exacte stand op
balansdatum, nooit een benadering. Eén mapping in de bestaande SEC-aanvulling
(`backend/src/aimm/evidence/normalization.py`). Geen nieuwe bron, geen nieuw scherm. Geldt voor elk aandeel met een
10-K.
**Vastgelegd:** 8 december 2026, na de Apple- en Fiserv-proef; herschreven op besluit van Erwin ("Herschrijven"):
exact, uit de 10-K.

## Symptoom

Het bevestigingsoverzicht van Apple toont `aandelen_uitstaand` op 30 september 2022 tot en met 2026 als "ontbrekend",
met reden "geen waarneming".

## Oorzaak

EODHD levert `outstandingShares.annual` altijd per 31 december, ook bij een ander boekjaareinde. Die sleutel koppelt
niet aan een gebroken boekjaar. De SEC-aanvulling vult daar al aan wat EODHD per boekjaar mist, maar kent
`aandelen_uitstaand` niet. Elke 10-K tagt de stand op balansdatum als `us-gaap:CommonStockSharesOutstanding`.

EODHD-kwartaalstanden zijn geen uitweg: ze geven het gewogen verwaterde aantal onder een kalenderlabel. Apple
2025-Q3 is 15.004.697.000 (nettowinst 112.010 mln gedeeld door verwaterde winst per aandeel 7,46). De stand op
2025-09-27 is 14.773.260.000, 1,6% lager.

## Gewenst gedrag

1. **SEC-stand op balansdatum.** De SEC-aanvulling neemt voor `aandelen_uitstaand` het dimensieloze feit
   `us-gaap:CommonStockSharesOutstanding` (eenheid `shares`) op de balansdatum, met eenheid `aantal` en zonder valuta.
   Geen bewezen 0.
2. **Uit de 10-K over dat boekjaar zelf**, met de eigen balansdatum uit `sec-balans-juiste-10k`, niet uit die van het
   jaar erna. Zo past de stand bij de slotkoers van toen, ook na een latere splitsing (Nvidia 10:1 in juni 2024).
3. **SEC vult alleen aan.** Heeft EODHD een stand op het boekjaareinde (boekjaar tot 31 december), dan blijft die
   staan, zoals nu. De bestaande filter in `_sec_values` doet dat al; EODHD-kwartaalstanden koppelen niet aan een
   boekjaar.
4. **Wat ontbreekt, blijft ontbrekend.** Zonder dat feit in de eigen 10-K komt er geen stand.
5. **Wat Erwin daarna ziet:** na de release toont het bevestigingsoverzicht van Apple en Nvidia per boekjaar een
   SEC-aandelenstand met het 10-K-bronpad. Een nieuwe eerste analyse van zo'n aandeel heeft een historische K/W-band
   in plaats van aangenomen multiples.

## Acceptatie

- Eén test in `backend/tests/test_sec_feiten.py`:
  - normaal geval: `CommonStockSharesOutstanding` op de balansdatum in de 10-K over dat jaar geeft
    `aandelen_uitstaand` met die waarde en eenheid `aantal`, ook als de 10-K van het jaar erna een andere
    (herrekende) waarde op die datum heeft;
  - faalgeval: zonder dat feit in de eigen 10-K komt er niets, ook geen 0.
- `sh scripts/verify-aandelenstand-gebroken-boekjaar-live.sh --acceptatie`, naar het patroon van
  `verify-sec-feiten-live.sh` (EODHD- en SEC-import), importeert Apple (AAPL.US) en Nvidia (NVDA.US). Vindplaats
  SEC companyfacts, tolerantie 0, met de 10-K in het bronpad:
  - Apple 2025-09-30: 14.773.260.000 uit 10-K 0000320193-25-000079;
  - Nvidia 2026-01-25: 24.304.000.000 uit 10-K 0001045810-26-000021;
  - Nvidia 2024 (vóór de splitsing): 2.464.000.000 uit 10-K 0001045810-24-000029.
  - Het script noemt de bevestigingspagina's die Erwin opent.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bij een boekjaar tot 31 december verandert de stand niet.
- De stand op de peildatum (ouderdomsregel van run 345) blijft zoals zij is.
- Een EODHD- of ESEF-waarde gaat voor; SEC vult alleen aan.
- Bestaande snapshots en analyses veranderen niet.

## Buiten deze opdracht

- De keuze van de 10-K voor de andere standen (eigen bugfix `sec-balans-juiste-10k`, eerst te bouwen).
- EODHD `outstandingShares` is overal het gewogen verwaterde aantal, ook bij boekjaren tot 31 december en op de
  peildatum. Voor de K/W is dat verdedigbaar, voor een stand en de EV niet. Eigen todo-item; besluit Erwin.
- Een niet-Amerikaans gebroken boekjaar zonder 10-K, of een bedrijf dat aandelen alleen per klasse tagt: blijft
  ontbrekend.
- Apple meldt rente niet apart; dat ligt aan de bron.
