# Bruto schuld totaal volgt haar eigen delen als het EODHD-totaal te laag is

**Doel** — Voor elk aandeel komt een EODHD-jaartotaal van `bruto_schuld_totaal` dat duidelijk lager is dan zijn
eigen delen niet in de opening en de bèta. Dan telt de som van die delen als afgeleide waarde, met formule.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes). Bestaande mechanismen: de schulddelen die
`debt_parts` al uit de fundamentals-levering leest, de afgeleide waarde van Bevestiging (status `afgeleid` met formule,
zoals de afleiding van `bruto_schuld_zonder_leases` in `with_gross_debt`) en de tolerantie tussen bronnen van 0,5%.
Geen nieuwe bron, geen nieuw begrip, geen nieuwe drempel. ASML is proefgeval. Specreview 293 review_1 verwerkt
(SR-01 tot en met SR-07).

**Aanleiding.** Erwin, 6 december 2026, na een nieuwe proef met ASML op aimm-dev (alleen gelezen, git-basis
`d1eeab4a`). Het snapshot was volledig, maar telde voor `bruto_schuld_totaal` op 31-12-2025 2.709,0 mln EUR uit EODHD.
Dezelfde EODHD-levering geeft op die balansdatum `longTermDebt` 2.709,0 en `shortLongTermDebt` 1.681,9 en geen
`capitalLeaseObligations`: samen 4.390,9. ESEF-filing 23718 bevestigt dat met `LongtermBorrowings` 2.709,0 en
`CurrentPortionOfLongtermBorrowings` 1.681,9. EODHD's totaal is verder steeds de som van die drie velden: bij ASML op
elk jaareinde 2020–2024 exact, bij Ahold 2021–2025 binnen 0,2%. De opening van ASML is daardoor 1,68 mrd te laag.
[ETG-03](../../bugfix/.archive/esef-tags-en-grote-jaarverslagen/report.md#buiten-deze-opdracht) stelde deze controle
uit tot herhaling; een ESEF-som van leningentags blijft niet beslisbaar. Een blokkade zou elke ASML-analyse laten
mislukken, omdat de marktinvoer de schuld op het laatste jaareinde leest (`marktinvoer.vind`). **Besluit Erwin,
6 december 2026:** spec schrijven.

## Resultaat

1. **Regel.** Op het einde van een boekjaar is de som de waarde van `longTermDebt` + `shortLongTermDebt` +
   `capitalLeaseObligations` uit de jaarsectie van dezelfde EODHD-levering en balansdatum; een leeg
   `capitalLeaseObligations` telt als 0. Ligt de EODHD-jaarwaarde van `bruto_schuld_totaal` (`shortLongTermDebtTotal`)
   meer dan 0,5% onder die som, dan telt de som als afgeleide waarde. De EODHD-waarde telt dan niet. Ontbreekt
   `longTermDebt` of `shortLongTermDebt`, of ligt het totaal niet zo ver onder de som, dan verandert er niets.
2. **Afgeleide waarde.** De combinatie krijgt in Bevestiging status `afgeleid` met de som als waarde, alleen als het
   EODHD-totaal in de rekenvaluta telt, zoals bij de bestaande afleiding. De melding volgt de vorm van die
   afleiding, met ruwe bedragen, bijvoorbeeld: "afgeleid: longTermDebt 2709000000.00 + shortLongTermDebt
   1681900000.00 + capitalLeaseObligations 0 = 4390900000.00 EUR; shortLongTermDebtTotal 2709000000.00 ligt meer dan
   0,5% lager (EODHD-levering {id})". Een snapshot neemt de som op zoals elke afgeleide waarde. Een keuze van Erwin
   op die combinatie gaat voor, zoals nu.
3. **Wat Erwin ziet.** De regel werkt op de opgeslagen leveringen; er is geen nieuwe import nodig. Na de release
   staat in Bevestiging bij ASML, onder "Nodig voor fundamentele analyse" en "Boekjaar 2025", bruto schuld totaal "op
   31 dec 2025" met de waarde 4.390,9 mln en de status afgeleid; open toont de melding met de formule. Een nieuw
   snapshot is volledig en telt 4.390,9 mln. Bij Ahold verandert niets.
4. **Catalogus.** De alinea "Bruto schuld" in de docstring van `catalog.py` krijgt één zin over deze regel.
   `CATALOG_VERSION` en `REPORT_NORMALIZATION_VERSION` blijven gelijk: begrip, perioden, bron en normalisatie
   veranderen niet.

## Meetbare acceptatie

- Een pure Evidence-test in `backend/tests/` met een synthetische fundamentals-levering: totaal 4.687,6 bij
  3.677,3 + 1.010,3 en leeg `capitalLeaseObligations` telt als EODHD-waarde; totaal 2.709,0 bij 2.709,0 + 1.681,9 en
  leeg `capitalLeaseObligations` geeft de afgeleide waarde 4.390,9 met status `afgeleid`.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

De melding noemt de drie delen, de som, het EODHD-totaal en de levering. Een belegger ziet daaraan zonder EODHD te
openen waar de waarde vandaan komt.

## Beschermde invarianten

- De rekenkern, de basislijn, de marktinvoer, de analyse, de bronregels voor andere begrippen en de tolerantie van
  0,5% veranderen niet.
- De afleiding van `bruto_schuld_zonder_leases`, kwartaalwaarden en de opening op de peildatum (spec 33) volgen hun
  bestaande regels.
- Bestaande snapshots, waarnemingen en keuzes blijven bewaard. Geen migratie; alleen de module Evidence.

## Buiten deze opdracht

Een blokkade of melding zonder waarde (laat de analyse mislukken); een ESEF-som van leningentags (ETG-03); dezelfde
regel op kwartaalbalansen, waar EODHD `shortLongTermDebt` bij ASML meestal leeg laat; `bruto_schuld_zonder_leases` uit
documenten.

## Acceptatietest eigenaar

`sh scripts/verify-schuldtotaal-onder-delen-live.sh --acceptatie`
Het script maakt ASML aan met ESEF-identifier `724500Y6DUVHQD6OXN27` en EODHD `ASML.AS`. Het importeert ESEF-filing
23718 (boekjaren 2023–2025) en de EODHD-fundamentals. Het controleert via Bevestiging:
- `bruto_schuld_totaal` op 31-12-2025 heeft status `afgeleid` en waarde 4.390,9 mln EUR. Vindplaats: ESEF-filing
  23718, `LongtermBorrowings` + `CurrentPortionOfLongtermBorrowings` op 2025-12-31; tolerantie 0,5%.
- `bruto_schuld_totaal` op 31-12-2024 telt de EODHD-waarde 4.687,6 mln EUR. Vindplaats: ESEF-filing 23718, dezelfde
  twee tags op 2024-12-31 (3.677,3 + 1.010,3); tolerantie 0,5%.

Daarna maakt het een snapshot en controleert dat de combinatie op 31-12-2025 beschikbaar is met 4.390,9 mln. Het log
noemt per controle de uitkomst. Erwin opent ASML → Bevestiging in de acceptatieomgeving. Onder "Nodig voor
fundamentele analyse" en "Boekjaar 2025" ziet hij bruto schuld totaal 4.390,9 mln, afgeleid; open toont de formule.
