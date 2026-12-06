# Bruto schuld totaal: ESEF als tweede getuige naast EODHD

**Doel** — Voor elk aandeel met ESEF telt op een boekjaareinde geen EODHD-totaal van `bruto_schuld_totaal` dat ESEF
en EODHD's eigen delen samen weerleggen. Dan telt de waarde waarover die twee bronnen het eens zijn. Waar ze het niet
eens worden, telt EODHD zoals nu, met de afwijking zichtbaar.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes). Bestaande mechanismen: de opgeslagen
ESEF-levering die Evidence bij het lezen al gebruikt voor de rekencontrole (`gross_profit_checks` via
`_filing_checks`), de EODHD-schulddelen (`debt_parts` via `_debt_parts`), de koppeling van EODHD-jaarwaarden aan het
boekjaareinde (`_eodhd_links`), de regel voor herpresentatie (`_counted`), de afgeleide waarde van Bevestiging (status
`afgeleid` met melding, zoals in `with_gross_debt`) en de tolerantie tussen bronnen van 0,5%. Geen opslag, geen
migratie, geen nieuw begrip, geen blokkade. ASML is proefgeval. Specreview 293 review_1 en review_2 verwerkt.

**Aanleiding.** Erwin, 6 december 2026. Na een nieuwe proef met ASML op aimm-dev (alleen gelezen, git-basis
`d1eeab4a`) telde het snapshot voor `bruto_schuld_totaal` op 31-12-2025 2.709,0 mln EUR uit EODHD. Dezelfde levering
geeft `longTermDebt` 2.709,0 en `shortLongTermDebt` 1.681,9, en ESEF-filing 23718 `LongtermBorrowings` 2.709,0 en
`CurrentPortionOfLongtermBorrowings` 1.681,9. Een meting over 13 aandelen (de tien AEX-aandelen van de breedteproef,
ASML, Ahold en Shell; boekjaareinden 2023–2025; EODHD-fundamentals en openbare ESEF-filings) gaf met de regel
hieronder:

| Uitkomst | Jaareinden | Aandelen |
|---|---|---|
| EODHD-totaal = ESEF | 19 | ASML, Heineken, UMG, KPN, Philips, Randstad, BESI, Akzo, Shell |
| EODHD-totaal weerlegd: de delen = ESEF | 6 | ASML 2025 (−1,68 mrd), KPN 2025 (+1,57 mrd), Heineken 2024–2025, Shell 2024–2025 (tot +28,9 mrd) |
| Geen overeenstemming: EODHD telt met melding | 4 | IMCD 2023–2024, Philips 2024, BESI 2025 (1,5–2,5%) |
| Geen volledige ESEF-waarde: niets verandert | 10 | Ahold, Wolters Kluwer, ASM International, IMCD 2025 |

Alleen EODHD-gegevens volstaan niet: bij Philips 2021–2022 zitten de leases al in `longTermDebt`, zodat
`longTermDebt` + `shortLongTermDebt` + `capitalLeaseObligations` dubbel telt. Een blokkade laat de analyse mislukken,
omdat `marktinvoer.vind` de schuld op het laatste jaareinde leest.
[ETG-03](../../../bugfix/.archive/esef-tags-en-grote-jaarverslagen/report.md#buiten-deze-opdracht) noemde ASML al.
**Besluit Erwin, 6 december 2026:** deze regel.

## Resultaat

1. **ESEF-schuldwaarde.** Een functie in `normalization.py` leest uit een opgeslagen ESEF-levering per balansdatum en
   valuta één waarde uit niet-dimensionale `ifrs-full`-feiten:
   - leningen: `Borrowings`; anders een langlopend deel plus een kortlopend deel, die er allebei moeten zijn. Het
     langlopende deel is `NoncurrentPortionOfNoncurrentBorrowings`, anders `LongtermBorrowings`. Het kortlopende deel
     is `CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings`, anders de som van wat er is van
     `CurrentPortionOfNoncurrentBorrowings` (anders `CurrentPortionOfLongtermBorrowings`) en `ShorttermBorrowings`;
   - plus leases als die apart getagd zijn: `LeaseLiabilities`, anders `NoncurrentLeaseLiabilities` +
     `CurrentLeaseLiabilities`.

   Twee verschillende waarden voor dezelfde tag, datum en valuta in één filing geven geen waarde, zoals in
   `gross_profit_checks`. Per balansdatum telt de nieuwste geselecteerde filing met die datum, zoals bij een
   herpresentatie (`_counted`). Evidence leest de waarde alleen bij het lezen, zoals de rekencontrole.
2. **Regel per boekjaareinde uit de kalender.** De regel werkt op het resultaat van de bevestiging, vóór
   `with_gross_debt`. Hij geldt alleen als `bruto_schuld_totaal` daar telt uit EODHD-jaarwaarden alleen, in de
   rekenvaluta en zonder keuze (`_counted_value` en `_yearly_alone`, zoals in `with_gross_debt`), en als er een
   ESEF-waarde op dat boekjaareinde is in de rekenvaluta. De EODHD-jaarwaarde is die welke Bevestiging daar al koppelt
   (`_eodhd_links`); haar delen komen uit dezelfde levering en sleutel, zoals in `_debt_mismatch`. Dan:
   - EODHD-totaal binnen 0,5% van ESEF: niets verandert.
   - Anders, als `longTermDebt` + `shortLongTermDebt` + `capitalLeaseObligations` (leeg telt als 0) binnen 0,5% van
     ESEF ligt: de combinatie krijgt status `afgeleid` met de ESEF-waarde. `derived` bevat de ESEF-feiten met filing,
     tag en waarde. De melding noemt die feiten, de EODHD-delen met hun som en het weerlegde EODHD-totaal. Het
     EODHD-totaal telt niet. Ontbreekt `longTermDebt` of `shortLongTermDebt`, dan is er geen overeenstemming.
   - Anders telt het EODHD-totaal zoals nu, met de melding: "ESEF {waarde} (filing {id}) wijkt meer dan 0,5% af van
     EODHD-totaal {waarde}; EODHD telt".

   In alle andere gevallen verandert er niets.
3. **Wat Erwin ziet.** De regel werkt op de opgeslagen leveringen; er is geen nieuwe import nodig. Na de release:
   - bij ASML, in Bevestiging onder "Boekjaar 2025": bruto schuld totaal "op 31 dec 2025" met 4.390,9 mln, afgeleid,
     met de melding in de regel zelf; een nieuw snapshot telt 4.390,9 mln;
   - bij een aandeel zonder overeenstemming: dezelfde waarde als nu; open toont de melding dat ESEF afwijkt;
   - bij Ahold: niets verandert, ook geen melding.
4. **Catalogus.** De alinea "Bruto schuld" in de docstring van `catalog.py` krijgt één zin over deze regel.
   `CATALOG_VERSION` en `REPORT_NORMALIZATION_VERSION` blijven gelijk: begrip, perioden, bron en opgeslagen
   normalisatie veranderen niet. Erwin merkt hier niets van.

## Meetbare acceptatie

- Een pure Evidence-test in `backend/tests/` met een synthetische ESEF- en EODHD-levering:
  - normaal: totaal 4.687,6 bij ESEF 3.677,3 + 1.010,3 telt als EODHD-waarde, zonder melding;
  - weerlegd: totaal 2.709,0 bij delen 2.709,0 + 1.681,9 en ESEF 2.709,0 + 1.681,9 geeft `afgeleid` 4.390,9;
  - geen overeenstemming: totaal 1.725,4 bij delen 1.397,5 + 219,0 + 108,9 en ESEF 1.397,5 + 299,9 telt 1.725,4 met
    de melding.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

De melding laat zonder EODHD of ESEF te openen zien welke bronnen het eens zijn en welke waarde wijkt.

## Beschermde invarianten

- De rekenkern, de basislijn, de marktinvoer, de analyse, de bronregels voor andere begrippen en de tolerantie van
  0,5% veranderen niet.
- De afleiding van `bruto_schuld_zonder_leases`, kwartaalwaarden en de opening op de peildatum (spec 33) volgen hun
  bestaande regels.
- Bestaande snapshots, waarnemingen en keuzes blijven bewaard. Geen migratie; alleen de module Evidence.

## Buiten deze opdracht

Een blokkade of conflict bij geen overeenstemming; meer ESEF-tags (zoals obligaties bij Wolters Kluwer, of
`OtherNoncurrentFinancialLiabilities` bij Ahold) of eigen tags; kwartaalbalansen en de opening op de peildatum;
aandelen zonder ESEF; `bruto_schuld_zonder_leases` uit documenten.

## Acceptatietest eigenaar

`sh scripts/verify-schuldtotaal-onder-delen-live.sh --acceptatie`
Het script maakt ASML aan met ESEF-identifier `724500Y6DUVHQD6OXN27` en EODHD `ASML.AS`, importeert ESEF-filing 23718
(boekjaren 2023–2025) en de EODHD-fundamentals, en controleert via Bevestiging:
- 31-12-2025: waarde 4.390,9 mln EUR. Vindplaats: filing 23718, `LongtermBorrowings` +
  `CurrentPortionOfLongtermBorrowings` op 2025-12-31; tolerantie 0,5%. Het log noemt het opgehaalde EODHD-totaal. Ligt
  dat buiten 0,5% van 4.390,9, dan is de status `afgeleid` met melding; ligt het binnen 0,5%, dan telt EODHD zonder
  melding (EODHD heeft het dan hersteld; de pure test bewijst de tak `afgeleid`).
- 31-12-2024: de EODHD-waarde 4.687,6 mln EUR telt, zonder melding. Vindplaats: filing 23718, dezelfde twee tags op
  2024-12-31 (3.677,3 + 1.010,3); tolerantie 0,5%.

Daarna maakt het een snapshot en controleert dat 31-12-2025 beschikbaar is met 4.390,9 mln. Het log noemt per
controle de uitkomst. Erwin opent ASML → Bevestiging in de acceptatieomgeving en ziet onder "Boekjaar 2025" bruto
schuld totaal 4.390,9 mln: afgeleid met de melding (ESEF-tags, EODHD-delen en het weerlegde totaal), of zonder melding
als EODHD het totaal intussen heeft hersteld.
