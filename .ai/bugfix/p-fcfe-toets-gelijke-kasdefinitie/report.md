# P/FCFE-toets op gelijke en terugkerende kasdefinitie

**Status:** open
**Methode met bron:** Teller, noemer en toepassing van een waarderingsmultiple volgen dezelfde genormaliseerde kasstroomdefinitie (Aswath Damodaran, *Investment Valuation*, H. 14 en 17, *Consistency Principle in Multiples*; CFA Institute, *Equity Asset Valuation*, *Free Cash Flow & Market-Based Valuation*).
**Doel:** `p_fcfe_toets` en `FcfeVerkoop` vergelijken en schalen op dezelfde terugkerende FCFE, zodat SBC-terugtelling of aflossing op H het prijsoordeel niet vertekent. Apple (`AAPL`) is proefgeval.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); bestaande functies hergebruiken (`huidige_fcfe_multiple`, `multiplebasis`, `fcfe_toets` in `analytics/returns.py`, `horizonbrug` in `analytics/valuation.py`); `CALCULATION_VERSION` één stap omhoog; geen nieuw begrip, geen nieuw scherm.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-06)](../../../artifacts/audit-fundament/2026-12-09/verslag.md) en [Controle Apple ronde 1 (M2)](../../../artifacts/controle/AAPL-2026-12-08/verslag-ronde1.md).

## Symptoom

In de Apple-controle (`AAPL`, run `6660cf02`) leidt `p_fcfe_toets` `37,69×` af uit een referentie met SBC-terugtelling en past die multiple toe op Basis-FCFE na SBC-kosten. De gerapporteerde toets-IRR is `4,16%`. Daarnaast gebruikt `horizonbrug` (`valuation.py:183`) `jaar.cash_fcfe = cash_fcf + nieuwe_schuld - aflossing`, waardoor een eenmalige obligatie-aflossing of herfinanciering in jaar H de eindwaarde met `multiple × aflossing` vertekent.

## Oorzaak

1. **Incidentele financieringsstromen op H.** `valuation.py:183` neemt `nieuwe_schuld - aflossing` rechtstreeks op in `Horizonbrug.fcfe`. Ook bevat `cash_fcf` schuldrente op openingsschuld en kasrente (`projection.py:51-72`).
2. **Ongelijke SBC-definitie.** `huidige_fcfe_multiple` (`returns.py:379-386`) deelt door `invoer.core_fcfe_referentie`. In de Apple-run telt die SBC terug, terwijl `Cashbeloning` SBC op H als kosten laat staan.

## Gewenst gedrag

1. **Terugkerende FCFE.** De referentie en FCFE op H zijn na schuldrente, belasting en economische SBC, zonder kasrente of incidentele schuldmutaties. `horizonbrug` (`valuation.py:183`) baseert `fcfe` op `cash_fcf` zonder `sbc_addback` (`projection.py:60-64`) en met schuldrente op eindschuld tegen de rentevoet op H. Herbereken belasting over EBIT min die schuldrente. Schuldmutaties werken via eindschuld en eindkas. De verkoopprijs telt overtollige eindkas eenmaal mee.
2. **Eén basis per scenario.** Een aangeleverde of overgenomen `core_fcfe_referentie` volgt die basis en [MVP A.9](../../../project/aimm_mvp.md#a9-rendement-herwaardering-en-veiligheidsmarge). **Nieuwe analyse** neemt de referentie alleen over van een ouder met de rekenversie van deze bugfix of hoger. Met een ouder van vóór de bugfix zijn toets en P/FCFE-verkoop `onbeschikbaar` met de reden “Referentie van vóór deze rekenversie kan SBC terugtellen.” Oude referenties blijven ongecorrigeerd. `huidige_fcfe_multiple` behoudt zijn formule. Toets, `FcfeVerkoop` en P/FCFE-omslagmultiples gebruiken dezelfde `brug.fcfe` per scenario (`returns.py:511-532`, `api.py:521-529`).
3. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
4. **Wat Erwin daarna ziet.** Op **Analyse** toont de P/FCFE-toets de gebruikte `fcfe_h` van Basis en de bijbehorende toets-IRR.

## Acceptatie

- In `backend/tests/test_analytics.py`, per regel één normaal en één faalgeval:
  - Bij aflossing op H verandert `Horizonbrug.fcfe` alleen via schuldrente op eindschuld. Met EBIT 100, schuld 100 → 50, schuldrentevoet 10%, kasrente 8 (bedrag), belastingtarief 20% en overige kasstroomcorrecties nul is FCFE op H 76 (MVP A.4, tolerantie `_bijna`). De verkoopprijs telt overtollige eindkas eenmaal mee, zonder kasrente te kapitaliseren.
  - Bij materiële SBC, zonder kasrente of schuldmutaties, is FCFE op H gelijk aan `cash_fcf` bij `Cashbeloning` en `cash_fcf − sbc_addback` bij volledige SBC-terugtelling in de fysieke kasstroom. Als Basis tegen P/FCFE verkoopt, zijn toetsprijs en gekozen verkoopprijs gelijk.
  - Bij vaste invoer met H=1, koers 20, dividend 1 per aandeel en verwachte verkoopprijs 25 per aandeel is de toets-IRR volgens A.9 30% (tolerantie `_bijna`).
  - FCFE op H of `core_fcfe_referentie` ≤ 0 maakt de P/FCFE-verkoop `onbeschikbaar` met reden.
  - Nieuwe analyse op een ouder met de vorige rekenversie geeft een P/FCFE-toets `onbeschikbaar` met die reden, ook als de ouder een positieve referentie draagt; op een ouder met de nieuwe rekenversie neemt zij de referentie over.
- Werk Apple uit zodra vaste invoer, verwachte uitkomst en tolerantie beschikbaar zijn.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen live-proef. Alleen bestaande snapshotdata.

## Beschermde invarianten

- Opgeslagen runs blijven ongewijzigd en leesbaar (`herhaal()` blijft gelijk voor oude versies buiten de huidige rekenversie). `EV/EBITDA`-verkoop, `fcfe_perpetuiteit`, koopgrens en gewogen IRR bij EV/EBITDA veranderen niet.

## Buiten deze opdracht

- Capex-normalisatieverschil tussen historisch jaar en model-J1 (aanname van de analist, geen definitiefout); schrappen van `p_fcfe_toets` als geheel (besluit Erwin indien gewenst).
- Damodarans stabiele nettofinanciering (netto lenen = schuldgraad × herinvestering).
- Een nieuwe FCFE-referentie aanleveren voor een bestaand dossier.

## Reparatie

**Oorzaak.** `horizonbrug` (`valuation.py`) nam `jaar.cash_fcfe` over: de fysieke kasstroom met
SBC-terugtelling, kasrente, schuldrente op openingsschuld en `nieuwe_schuld - aflossing`. Daardoor
schaalden toets, `FcfeVerkoop` en P/FCFE-omslagmultiples een incidentele kasstroom. Daarnaast nam
Nieuwe analyse (`snapshotvariant`) een referentie van elke ouder over, ook als die SBC terugtelde.

**Wijziging.**
- `valuation.terugkerende_fcfe`: `cash_fcf − sbc_addback`, met nettowinst herberekend op
  EBIT min schuldrente op eindschuld tegen de rentevoet op H, zonder kasrente; belasting over die
  EBT, zoals `fcfe_perpetuiteit`. `horizonbrug.fcfe` gebruikt haar; schuldmutaties werken via
  eindschuld en eindkas, de overtollige eindkas telt eenmaal mee via `multiplebasis`. Toets,
  `FcfeVerkoop` en omslagmultiples lezen dezelfde `brug.fcfe`.
- `Invoer.core_fcfe_referentie` en `FcfeToets.referentie` mogen leeg zijn. `snapshotvariant` zet
  de referentie leeg met reden als de ouder een rekenversie onder 21 (`REFERENTIEVERSIE`) heeft;
  `huidige_fcfe_multiple` geeft dan `onbeschikbaar` met “Referentie van vóór deze rekenversie kan
  SBC terugtellen.” Haar formule bleef gelijk.
- `CALCULATION_VERSION` 20 → 21.

**Bewijs** (`backend/tests/test_analytics.py`):
- `test_fcfe_op_h_zonder_kasrente_en_aflossing`: EBIT 100, schuld 100 → 50 tegen 10%, kasrente 8,
  belasting 20% geeft FCFE op H 76, tegen fysiek 28,4; verkoopprijs = (multiple × 76 + eindkas
  128,4) / aandelen en gelijk aan de toetsprijs.
- `test_fcfe_op_h_zonder_sbc_terugtelling`: FCFE op H 40 bij `Cashbeloning` en bij volledige
  terugtelling (fysiek 45); toets- en gekozen verkoopprijs gelijk.
- `test_vaste_p_fcfe`: H=1, koers 20, dividend 1 en verkoop 25 per aandeel geeft IRR 30%;
  referentie 0 maakt de toets onbeschikbaar. `test_fcfe_verkoop_blokkeert_niet_positieve_fcfe`
  dekt FCFE op H ≤ 0.
- `test_nieuwe_analyse_neemt_alleen_een_referentie_van_deze_rekenversie_over`: ouder op versie
  20 met referentie 10 geeft referentie leeg en de reden; ouder op versie 21 geeft referentie 10.
- Zonder de wijziging in `horizonbrug` en `snapshotvariant` falen de drie nieuwe tests.
  `sh scripts/check.sh`: exit 0 (ruff, mypy, 294 tests). Integratietests en Apple niet gedraaid.

### Herstel R1-F1, R1-F2 en R1-F3

**R1-F1, geschonden regel:** Gewenst gedrag 2, een aangeleverde referentie volgt de basis van de
FCFE op H. De prompt van Eerste analyse vroeg alleen om waarde en reden. Zij definieert de
referentie nu als terugkerende FCFE van het laatste boekjaar na schuldrente, belasting en SBC als
kosten, zonder SBC-terugtelling, kasrente, nieuwe schuld of aflossing. Ook verbiedt zij een
gerapporteerde vrije kasstroom ongewijzigd over te nemen en vraagt zij elke normalisatiestap met
vindplaats in de reden (`eerste_analyse_prompt.py`). Een tekstregel; geen test volgens
[testing.md](../../../.claude/rules/testing.md).

**R1-F2, geschonden regel:** Gewenst gedrag 2, een lege referentie hoort alleen bij Nieuwe analyse
op een ouder van vóór deze rekenversie. `los_op` (`_run_input.py`) weigert nu een lege
`core_fcfe_referentie` met "core_fcfe_referentie vereist een waarde met een reden", tenzij de
invoer een variant is van een ouder onder rekenversie 21 of van een ouder die haar referentie al
leeg droeg. Eerste analyse (zonder ouder) en het gegenereerde-analysepad via `los_op` weigeren
dus. `REFERENTIEVERSIE` staat nu in `_run_input.py`; `snapshotvariant` leest haar daar.
Bewijs: `test_nieuwe_analyse_neemt_alleen_een_referentie_van_deze_rekenversie_over` maakt
zonder ouder een run met lege referentie en verwacht die weigering; zonder de controle faalt
de test.

**R1-F3:** `test_fcfe_verkoop_blokkeert_niet_positieve_referentie` controleert bij referentie 0
dat de gekozen P/FCFE-verkoop van Basis `onbeschikbaar` is met reden "De core-FCFE-referentie is
niet positief."

`sh scripts/check.sh`: exit 0 (ruff, mypy, 295 tests). Integratietests niet gedraaid.
