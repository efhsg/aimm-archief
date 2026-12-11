# TTM op de grondslag van het boekjaar

**Status:** open
**Methode met bron:** Een multiple vergelijkt alleen goed als teller, noemer en vergelijkingsreeks dezelfde definities
en dezelfde verslaggevingsgrondslag gebruiken (McKinsey *Valuation*, Koller e.a., H. 18, multiples; Damodaran,
*Investment Valuation*, H. 17, consistentie van multiples). De twaalf maanden tot de peildatum (TTM) moeten dus op de
grondslag staan van het boekjaar waarmee band, basislijn en verkoopwaarde rekenen.
**Doel:** De TTM-stromen op de peildatum staan op dezelfde grondslag als de boekjaarwaarde volgens de bronvolgorde
(besluit D2). Dat geldt voor elk aandeel. Het raakt vooral een aandeel met kwartaalcijfers op een andere grondslag
(ASML: kwartalen in US GAAP, jaarverslag in IFRS), en verder elke EODHD-kwartaalreeks die van de leidende bron afwijkt.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`ttm_values` en
`_ttm_year_check` in `evidence/completeness.py`, `year_values` zoals `opening_values` ze krijgt, `notice` op
`SnapshotValue`, de tolerantie van 0,5% uit de [werkwijze](../../../.claude/rules/workflow.md#ontwikkelcyclus));
geen nieuw begrip, geen nieuwe bron, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, uit bevinding M1 van de controle van ASML (analyse `2be2fcae`, snapshot `dc5b8083`,
11 december; [verslag](../../../artifacts/controle/ASML-2026-12-11/verslag.md), lokaal).

## Symptoom

Bij ASML is EV/EBITDA bij P0 **27,3×**: EV €443,68 mrd gedeeld door TTM-EBIT €15.217,8 mln plus TTM-afschrijvingen
€1.024,4 mln, beide uit EODHD-kwartalen in US GAAP. De band en de verkoopmultiple rekenen met IFRS-boekjaren. Voor
boekjaar 2025 telt het snapshot (bron, waarde, melding met de EODHD-jaarwaarde):

| Begrip | Telt (bron) | EODHD-jaarwaarde | Verhouding |
|---|---|---|---|
| `bedrijfsresultaat_ifrs` | 12.054,0 (ESEF) | 11.301,4 | 1,0666 |
| `afschrijvingen_amortisatie` | 1.432,8 (document) | 1.025,9 | 1,3966 |
| `capex_totaal` | 2.710,4 (ESEF) | 1.573,6 | 1,7224 |
| `aandelengebaseerde_beloning` | 215,4 (ESEF) | 202,3 | 1,0648 |
| `netto_omzet` | 32.667,0 (document) | 32.667,3 | binnen 0,5% |

Op één grondslag is EV/EBITDA bij P0 circa **25,1×** (EV / (15.217,8 × 1,0666 + 1.024,4 × 1,3966)). Houdt de
verkoopmultiple de multiple bij P0 vast, dan daalt de gewogen IRR van circa 13,5% naar 11,5%.

## Oorzaak

`_ttm_year_check` toetst de vier kwartalen alleen tegen de EODHD-jaarwaarde uit dezelfde levering. Bij ASML staan
beide in US GAAP, dus de toets slaagt. Niemand legt de kwartalen naast de jaarwaarde die volgens de bronvolgorde telt.

## Gewenst gedrag

1. **Grondslagtoets per TTM-stroom.** `ttm_values` krijgt de snapshotwaarden van het boekjaar (`year_values`). Per
   begrip in `TTM_CONCEPTS` vergelijkt het de EODHD-jaarwaarde van het toetsjaar met de waarde die voor dat boekjaar
   telt, in dezelfde valuta. Wijkt die meer dan 0,5% af, dan wordt de TTM-waarde `som van de kwartalen × (telt /
   EODHD-jaar)`. De `notice` noemt de bron die telt, beide jaarwaarden en de factor. Binnen 0,5%, of als EODHD zelf
   telt, blijft de TTM de som van de kwartalen zonder melding. De TTM-omzet een jaar eerder krijgt dezelfde factor
   als de TTM-omzet.
2. **Geen herschaling zonder grond.** Bij verschillende valuta, een jaarwaarde nul, verschillende tekens van de
   jaarwaarden of een te herschalen TTM-kwartaalsom met een teken tegengesteld aan beide jaarwaarden, ontbreekt de
   TTM van dat begrip met die reden (`Ruling` "ontbrekend"). Bij terugval rekent de multiple bij P0
   volledig op het laatste boekjaar.

*Erwin beoordeelt bij ASML in Analyse de EV/EBITDA bij P0. Met de invoer onder Symptoom is die circa 25×.
Het snapshot noemt de herschaling bij de herkomst van de aangepaste TTM-waarden.*

## Acceptatie

- `sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie` logt uit het nieuwe snapshot per
  TTM-begrip de waarde, EODHD-kwartaalsom, beide jaarwaarden en de melding. Toets waarde en melding daarmee volgens
  regel 1 (rekentolerantie 0,5%). Het log noemt EV/EBITDA bij P0 uit de eerste analyse. Die is EV / (TTM-EBIT +
  TTM-afschrijvingen) uit dezelfde runinvoer (tolerantie 0,5%).
- Pas tests in `backend/tests/test_opening_peildatum.py` aan of vul ze aan met per regel één normaal en één
  faalgeval. Boven 0,5% volgt herschaling met melding, binnen 0,5% blijft de som zonder melding. Een jaarwaarde nul,
  verschillende tekens van de jaarwaarden of een tegengesteld teken bij de te herschalen TTM-kwartaalsom geeft "ontbrekend".
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet; alleen een nieuw snapshot krijgt de herschaalde TTM.
- Een aandeel waarvan de EODHD-jaarwaarden binnen 0,5% van de leidende bron liggen, krijgt exact dezelfde TTM als nu.
- De jaarsomtoets tegen de EODHD-jaarwaarde blijft; de grondslagtoets komt erbij.

## Buiten deze opdracht

- Of de afschrijvingen uit het document (1.432,8, de kasstroompost) financieringsamortisatie bevatten.
- IFRS-tussentijdse cijfers uit halfjaar- of kwartaalberichten als TTM-bron.
- De keuze van de verkoopmultiple door de agent; die ziet alleen de gecorrigeerde multiple bij P0.
