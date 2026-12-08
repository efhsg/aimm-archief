# Aandelenstand per boekjaar bij een gebroken boekjaar

**Status:** open
**Doel:** de eerste analyse leidt de historische K/W-band af uit de aandelenstand per boekjaar, als basis voor het
prijsoordeel. Bij een boekjaar dat niet op 31 december eindigt, ontbreekt die stand in elk boekjaar, en rekent de
analyse met aangenomen multiples. Gezien bij Apple (boekjaar tot september): vijf boekjaren "aandelen_uitstaand
ontbreekt", oordeel VERKOPEN op multiples 16 tot 28.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Eén koppelregel in Evidence
(`backend/src/aimm/evidence/completeness.py`), met de bestaande splitsingsregel. Geen nieuwe bron, geen nieuw begrip,
geen nieuw scherm. Geldt voor elk aandeel, ook bij een boekjaar tot januari of mei (Nvidia, Walmart, Nike).
**Vastgelegd:** 8 december 2026, na de Apple- en Fiserv-proef (besluit Erwin: "Beide").

## Symptoom

Het bevestigingsoverzicht van Apple toont `aandelen_uitstaand` op 30 september 2022 tot en met 2026 als "ontbrekend",
met reden "geen waarneming". De stand op de peildatum is er wel (EODHD `outstandingShares.quarterly`).

## Oorzaak

EODHD levert `outstandingShares.annual` altijd per 31 december (`dateFormatted` 2025-12-31), ook bij een ander
boekjaareinde. Kwartaalstanden staan alleen op 31 maart, 30 juni, 30 september en 31 december. `eodhd_period_links`
koppelt een EODHD-sleutel alleen aan een kalenderperiode met hetzelfde einde, en de kalender (`derive_fiscal_years`)
kent alleen boekjaren. De jaarstand valt dus naast elk gebroken boekjaar, en een kwartaalstand koppelt nergens aan.
Bij Apple bestaat de kwartaalstand op het boekjaareinde wel (`outstandingShares.quarterly`, 2025-09-30:
15.004.697.000).

## Gewenst gedrag

1. **Kwartaalstand bij het boekjaareinde.** Heeft een boekjaar geen EODHD-jaarstand op zijn einde, dan telt de nieuwste
   EODHD-kwartaalstand van `aandelen_uitstaand` op of vóór dat einde, hooguit 92 dagen ervoor, als de stand van dat
   boekjaar. Bij een boekjaar tot 31 december verandert niets: de jaarstand gaat voor.
2. **Splitsing.** Ligt tussen die kwartaaldatum en het boekjaareinde een splitsing of bonusuitgifte, dan telt de stand
   niet; gebruik daarvoor de bestaande `blocking_split` (run 345).
3. Het bronpad blijft dat van de kwartaalrij (`outstandingShares.quarterly.N.shares`), met de kwartaaldatum, zodat de
   herkomst klopt.
4. **Wat Erwin daarna ziet:** na de release toont het bevestigingsoverzicht van Apple per boekjaar 2022–2026 een
   aandelenstand uit EODHD. Een nieuwe eerste analyse heeft een historische K/W-band in plaats van aangenomen
   multiples. De EV/EBITDA-band vraagt ook de andere EV-posten; die vallen buiten deze bugfix.

## Acceptatie

- Eén test bij de bestaande koppel- of bevestigingstests in `backend/tests/test_evidence_volledigheid.py`:
  - normaal geval: een boekjaar tot 26 januari 2026 met een kwartaalstand op 31 december 2025 geeft
    `aandelen_uitstaand` op 26 januari 2026 met de kwartaalwaarde;
  - faalgeval: alleen een kwartaalstand op 30 september 2025 (meer dan 92 dagen ervoor) geeft geen boekjaarstand.
- `sh scripts/verify-aandelenstand-gebroken-boekjaar-live.sh --acceptatie`, naar het patroon van
  `verify-aandelenstand-halfjaar-live.sh`: importeert Apple (AAPL.US) en eist in het bevestigingsoverzicht een
  EODHD-aandelenstand op elk boekjaareinde 2022–2026. Op 2025-09-30 is die 15.004.697.000 (vindplaats EODHD
  `outstandingShares.quarterly`, 2025-Q3; tolerantie 0). Het script noemt de bevestigingspagina die Erwin opent.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bij een boekjaar tot 31 december telt de stand één keer, zoals nu.
- Andere kwartaalwaarden (bedragen en stromen) koppelen niet aan een boekjaar.
- De stand op de peildatum (ouderdomsregel van run 345) blijft zoals zij is.
- Bestaande snapshots en analyses veranderen niet.

## Buiten deze opdracht

- SEC-balansposten uit de verkeerde 10-K (eigen bugfix `sec-balans-juiste-10k`).
- De aandelenstand uit `dei:EntityCommonStockSharesOutstanding` van de SEC (todo-item SEC-XBRL als tweede
  rapportagebron).
- Apple meldt rente niet apart; dat ligt aan de bron.
