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

## Reparatie

**Oorzaak.** Zoals hierboven: `IFRS_ESEF` en `gross_profit_checks` lazen alleen `ifrs-full:Revenue`, zonder
naar de accijnsextensies van de filing te kijken; `_currency_on_page` kende geen valutanamen.

**Wijziging.**
- `normalization.py`: `extension_amounts` verzamelt de niet-dimensionale geldbedragen buiten de IFRS-namespace per
  periode en valuta; `net_revenue` is de ene selectie uit Gewenst gedrag 1 (accijnsvrij omzetbedrag; anders omzet min
  accijns als het verschil zelf in de filing staat; anders `ifrs-full:Revenue`; kandidaten alleen tussen nul en de
  omzet, twee of meer kandidaten vallen door). `_esef` vervangt waarde en vindplaats van het `Revenue`-feit vóór
  `tagged_financials`; `_gross_profit` rekent met dezelfde selectie. Vindplaats Heineken: het extensiefeit; Diageo:
  `ifrs-full:Revenue … - deo:ExciseDuties … = deo:NetSales …`.
- `figures.py`: `CURRENCY_NAMES` naast `CURRENCY_SYMBOLS`; `_currency_on_page` aanvaardt die namen als los woord,
  hoofdletterongevoelig (ook "d'euros"). `FIGURE_READ_VERSION` 2 → 3.
- `catalog.py`: definitie netto-omzet "Netto-omzet (R), zonder accijns die de onderneming afdraagt";
  `CATALOG_VERSION` 19 → 20. `contracts.py`: `REPORT_NORMALIZATION_VERSION` 8 → 9.
- `scripts/verify-omzet-zonder-accijns-live.sh`: de live-proef uit Acceptatie (Heineken en Diageo via ESEF, geen
  sleutel); niet gedraaid in deze stap.

**Bewijzende tests** (ontworpen om zonder de wijziging te falen; in deze stap niet gedraaid):
- `test_esef_toelichtingen.py::test_netto_omzet_is_omzet_zonder_accijns` (Heineken- en Diageo-vorm) en
  `::test_zonder_bruikbaar_accijnsfeit_blijft_de_omzet` (ASML-vorm, kandidaat groter dan de omzet);
- `test_esef_leidend.py::test_controle_rekent_met_de_omzet_zonder_accijns` (Diageo-vorm slaagt);
- `test_documentcijfers.py::test_valuta_als_woord_op_de_pagina` ("in millions of euros" aanvaardt EUR, alleen
  "dollars" weigert EUR).

In deze stap draaiden `ruff format`, `ruff check` op de gewijzigde bestanden en `mypy` (geslaagd) en `sh -n` op het
script; geen tests.

### Herstel R1

- **R1-F1** (regel: Beschermde invariant, bestaande imports blijven zoals opgeslagen tot de volgende ESEF-import).
  Oorzaak: de controle rekende ook voor een levering uit versie 8 met de netto-omzet, terwijl daar de bruto omzet is
  opgeslagen. Wijziging: `NET_REVENUE_VERSION = 9` (`contracts.py`); `_filing_evidence` geeft
  `gross_profit_checks(..., net=versie >= 9)` mee, zodat een oudere levering met haar opgeslagen omzet gecontroleerd
  blijft (Diageo dan `mislukt` en geblokkeerd).
- **R1-F2** (regel: tegenstrijdige feiten maken de levering ongeldig). Oorzaak: de vervanging gebeurde vóór
  `tagged_financials`. Wijziging: `_esef` past `net_revenue` nu toe op de waarneming `netto_omzet` ná
  `tagged_financials` (`_without_excise`).
- **R1-F3** (regel: de tolerantie volgt de precisie van de gebruikte feiten). `net_revenue` geeft ook het feit met de
  netto waarde terug; `_gross_profit` neemt diens `decimals` (Heineken-vorm: de extensie, Diageo-vorm: het feit dat
  het verschil staaft).
- **R1-F4** (regel 1, tweede punt: het verschil staat als niet-dimensionaal bedrag in de filing, ook een IFRS-feit).
  `filing_amounts` (was `extension_amounts`) verzamelt alle niet-dimensionale geldbedragen; alleen de kandidaten voor
  accijnsvrije omzet en accijns moeten een extensie zijn (`Amount.extension`).
- **R1-F5** (regel: twee of meer kandidaten laten de regel vallen). Een kandidaat is nu (namespace, lokale naam,
  waarde) in plaats van (lokale naam, waarde).
- **R1-F6** (Acceptatie: de controle en blokkade alleen bij Diageo). Het live-script toetst bij Heineken alleen
  waarde en vindplaats (`-` als begin slaat controle en blokkade over).

Tests: `test_esef_toelichtingen.py` breidt de normale en faaltest uit (IFRS-feit staaft het verschil; twee
namespaces met dezelfde lokale naam) en voegt `test_tegenstrijdige_omzetfeiten_blijven_ongeldig_naast_een_accijnsvrij_bedrag`
toe; `test_esef_leidend.py::test_controle_volgt_precisie_en_versie_van_de_netto_omzet` dekt R1-F3 (tolerantie 0,
`mislukt`) en R1-F1 (`net=False` rekent met de bruto omzet). In deze stap draaiden `ruff format`, `ruff check` en
`mypy` (geslaagd) en `sh -n` op het script; geen tests.

### Herstel R2

- **R2-F1** (regel: de tolerantie volgt de precisie van de gebruikte feiten; bij gelijke waarden telt het
  nauwkeurigste voorkomen, zoals al in `_gross_profit`). Oorzaak: `net_revenue` voegde voorkomens van één concept en
  waarde samen met het laatste voorkomen als winnaar. Wijziging: `net_revenue` sorteert de bedragen eerst op
  afrondingsafstand (`_distance`) en houdt per (concept, waarde) het nauwkeurigste voorkomen; ook het feit dat het
  verschil staaft is het nauwkeurigste.
- **R2-F2** (regel 1, tweede punt: het verschil staat zelf als bedrag in de filing). Oorzaak: een tweede voorkomen
  van het accijnsfeit gold als bewijs, omdat alleen het gekozen voorkomen was uitgesloten. Wijziging: het staafde
  feit moet een ander concept zijn dan de accijns.

Tests (`test_esef_leidend.py`): `test_controle_volgt_precisie_en_versie_van_de_netto_omzet` krijgt een afgerond
tweede voorkomen van de netto-omzet ná het exacte (tolerantie blijft 0, `mislukt`); nieuw
`test_hetzelfde_accijnsfeit_staaft_het_verschil_niet` (omzet blijft 100, `mislukt` met verschil 50). In deze stap
draaiden `ruff format`, `ruff check` en `mypy` (geslaagd); geen tests.
