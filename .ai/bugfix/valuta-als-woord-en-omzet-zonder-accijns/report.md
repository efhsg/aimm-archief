# Valuta als woord en omzet zonder accijns

**Status:** open
**Doel:** de netto-omzet van elk aandeel is de omzet zonder accijns, en een documentcijfer telt ook als het verslag
de valuta voluit schrijft. Onjuiste omzet vertekent elke marge en elke waardering op omzet; afgewezen documentcijfers
laten bevestiging en analistinvoer leeg. Dat geldt voor elk aandeel, zonder regel per bedrijf.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Bestaande mechanismen: de ESEF-mappingtabel
`IFRS_ESEF` en de brutomargecontrole `gross_profit_checks` (`normalization.py`), de valutacontrole
`_currency_on_page` met `CURRENCY_SYMBOLS` (`figures.py`), `REPORT_NORMALIZATION_VERSION`, `FIGURE_READ_VERSION` met
`aimm cijfers bijwerken` en `CATALOG_VERSION`. Eén selectie van de netto-omzet, gebruikt door de ESEF-normalisatie én
de brutomargecontrole; geen nieuwe module of bron. Specreview 293 review_1 verwerkt.
**Vastgelegd:** 7 december 2026, uit de [breedteproef Europa](../../../project/evaluaties/breedteproef-europa.md),
bevindingen 4 en 5 (besluit Erwin: "Bugfix valuta en accijns schrijven").

## Symptoom

1. **Omzet inclusief accijns.** Bij Diageo is ESEF-omzet over het boekjaar tot 30 juni 2026 27.762 mln USD; het
   jaarverslag noemt netto-omzet 19.643 mln. AIMM toonde een conflict, en de brutomargecontrole van de filing faalt
   (27.762 − 7.962 ≠ 11.681), zodat ook omzet en brutomarge uit ESEF geblokkeerd raken. Bij Heineken telt AIMM nu
   34.257 mln EUR over 2025 als netto-omzet; de netto-omzet is 28.753 mln. Elke marge is daar ongeveer 16% te laag.
2. **Valuta als woord.** Cijfers lezen wees bij Air Liquide 83 cijfers af met "valuta 'EUR' staat niet op die
   pagina": het verslag schrijft "in millions of euros".

## Oorzaak

1. `IFRS_ESEF` mapt `netto_omzet` alleen op `ifrs-full:Revenue`. IFRS 15 laat accijns die de onderneming als
   principaal betaalt in de omzet. Zulke ondernemingen tonen de netto-omzet met een eigen extensie, zonder
   IFRS-element. Bewijs uit filings.xbrl.org (7 december 2026):
   - Diageo (`213800ZVIELEA55JMJ32`, 2026-06-30): `ifrs-full:Revenue` 27.762.000.000, `deo:ExciseDuties`
     8.119.000.000, `deo:NetSales` 19.643.000.000, `ifrs-full:CostOfSales` 7.962.000.000, `ifrs-full:GrossProfit`
     11.681.000.000 (USD).
   - Heineken (`724500K5PTPSST86UQ23`, 2025-12-31): `ifrs-full:Revenue` 34.257.000.000,
     `heia:RevenueLessExciseTaxExpense` 28.753.000.000 (EUR).
   `gross_profit_checks` rekent met dezelfde bruto omzet en faalt daarom bij Diageo.
   De catalogusdefinitie "Netto-omzet (R)" zegt niet dat accijns erbuiten valt, dus kan cijfers lezen de bruto regel
   ("Sales") kiezen.
2. `_currency_on_page` (`figures.py`) aanvaardt alleen de ISO-code of een symbool uit `CURRENCY_SYMBOLS`, geen
   valutanaam.

## Gewenst gedrag

1. **ESEF-omzet zonder accijns.** Per jaarperiode en valuta van een filing is `netto_omzet`:
   - het enige niet-dimensionale extensiebedrag waarvan de naam omzet of verkoop (`Revenue`, `Sales`) én accijns
     (`Excise`) noemt (Heineken: `RevenueLessExciseTaxExpense`); anders
   - `ifrs-full:Revenue` min het enige niet-dimensionale extensiebedrag waarvan de naam accijns noemt en geen omzet
     of verkoop (Diageo: `ExciseDuties`), maar alleen als dat verschil zelf als niet-dimensionaal bedrag in dezelfde
     filing, periode en valuta staat (Diageo: `deo:NetSales` 19.643.000.000); anders
   - `ifrs-full:Revenue`, zoals nu.
   Een kandidaat telt alleen met een waarde groter dan nul en kleiner dan `ifrs-full:Revenue`. Zijn er twee of meer
   kandidaten voor dezelfde regel, dan geldt de volgende regel. De vindplaats noemt de gebruikte feiten. De
   normalisatieversie van rapportages gaat omhoog.
2. **De brutomargecontrole rekent met dezelfde omzet.** `gross_profit_checks` gebruikt de omzet uit punt 1. Bij
   Diageo klopt dan 19.643 − 7.962 = 11.681, en tellen omzet en brutomarge.
3. **De catalogus zegt het.** De definitie van `netto_omzet` noemt dat accijns die de onderneming afdraagt, niet in
   de netto-omzet zit, zodat cijfers lezen de netto regel kiest; de catalogusversie gaat omhoog.
4. **Valuta als woord.** Naast code en symbool aanvaardt de valutacontrole de naam van de valuta als los woord,
   hoofdletterongevoelig, uit een vaste lijst per ISO-code naast `CURRENCY_SYMBOLS`: EUR "euro", "euros"; GBP
   "pound", "pounds", "sterling"; USD "dollar", "dollars"; CHF "franc", "francs", "Franken"; DKK en NOK "krone",
   "kroner"; SEK "krona", "kronor". "d'euros" telt als "euros". De leesversie gaat omhoog, zodat de release
   documenten opnieuw leest.
5. **Wat Erwin ziet.** Bij Heineken staat in Bevestiging de netto-omzet 2025 op 28.753 mln EUR, met als vindplaats
   het accijnsvrije extensiefeit. Bij Diageo telt de netto-omzet tot 30 juni 2026 (19.643 mln USD) en de brutomarge
   zonder conflict. Een verslag met "in millions of euros" levert weer cijfers.

## Acceptatie

- Pure tests, per regel één normaal en één faalgeval:
  - omzet: de Heineken-vorm geeft het extensiebedrag, de Diageo-vorm geeft omzet min accijns; een filing zonder
    accijnsfeit (ASML-vorm) geeft `ifrs-full:Revenue`; een accijnskandidaat groter dan de omzet telt niet;
  - brutomargecontrole: de Diageo-vorm slaagt;
  - valuta: een pagina met "in millions of euros" aanvaardt EUR; een pagina met alleen "dollars" weigert EUR.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-omzet-zonder-accijns-live.sh --acceptatie` maakt Heineken en Diageo aan, importeert hun
  ESEF-filings (geen sleutel, geen modelbeurt) en toetst `netto_omzet` per boekjaar: Heineken 2025-12-31 =
  28.753.000.000 EUR en Diageo 2026-06-30 = 19.643.000.000 USD, met brutomarge Diageo 11.681.000.000 USD; vindplaats
  de feiten hierboven, tolerantie 0. Het toetst ook dat de brutomargecontrole van Diageo over 2025-07-01 t/m
  2026-06-30 geslaagd is en dat omzet en brutomarge daar niet geblokkeerd zijn. Erwin opent **Heineken → Bevestiging** in de acceptatieomgeving en ziet de
  netto-omzet 2025 van 28.753 mln met de accijnsvrije vindplaats.

## Beschermde invarianten

- Een filing zonder accijnsfeit houdt dezelfde omzet, brutomarge en controle (Ahold, ASML).
- Bestaande snapshots veranderen niet; geen migratie, geen nieuw scherm.

## Buiten deze opdracht

- Accijns onder een andere naam dan `Excise` (bijvoorbeeld "duty"), en accijns die alleen in het verslag staat en
  niet in ESEF; de omzet blijft daar `ifrs-full:Revenue`, en een documentcijfer kan conflicteren.
- De omzet uit EODHD (`totalRevenue`); bij Diageo is die al netto (19.525 mln USD over 2026).
- Een extensie die de accijns zelf is maar omzet of verkoop in de naam draagt (zoals `ExciseDutiesOnSales`), zou als
  netto-omzet tellen.
- Een filing die vóór de release is geïmporteerd, krijgt de netto-omzet bij de volgende ESEF-import.
