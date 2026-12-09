# TTM zonder onmogelijke periodestart-eis

**Status:** open
**Methode met bron:** Trailing Twelve Months (TTM) telt vier opeenvolgende kwartaalstromen op tot de laatste kwartaalbalans en toetst de som van het laatste boekjaar aan het jaarcijfer uit dezelfde levering (CFA Institute, *Financial Statement Analysis*, Interim Reporting & TTM; Aswath Damodaran, *Investment Valuation*, H. 9, *Updating Numbers to Trailing 12 Months*).
**Doel:** TTM werkt weer op echte EODHD-leveringen voor elk aandeel met een kwartaalopening, zodat omzet, EBIT, afschrijvingen, capex, SBC en EV/EBITDA bij P0 niet stil terugvallen op het vorige boekjaar. Alphabet (`GOOGL`) en Ahold Delhaize (`AD`) zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); geen knellende bewijseis die echte leveringen blokkeert; KISS en YAGNI. Bestaande mechanismen: `_quarter_start` (`evidence/normalization.py:337-351`), `_quarter_chain`, `_ttm_quarters` en `_ttm_year_check` (`evidence/completeness.py:1543-1603`), `NORMALIZATION_VERSION`. Geen nieuw begrip, geen nieuwe bron, geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-05)](../../../artifacts/audit-fundament/2026-12-09/verslag.md).

## Symptoom

Spec 57 (`57-laatste-twaalf-maanden`) leverde TTM in synthetische tests, maar bij elke echte EODHD-levering valt TTM terug op het afgesloten boekjaar met `"TTM ontbreekt: kwartaalperioden van ... zijn niet bewezen aansluitend."`. In `artifacts/eodhd-validatie/raw/fundamentals-AD.AS.json` bevatten `Income_Statement.quarterly` en `Cash_Flow.quarterly` alleen `date` en `filing_date`, geen begindatumveld.

## Oorzaak

1. **Onmogelijke veldeis.** `_quarter_start` (`evidence/normalization.py:337-351`) zoekt uitsluitend naar `periodStart`/`periodEnd`, `period_start`/`period_end` of `startDate`/`endDate`. EODHD levert deze velden niet in `Financials.*.quarterly`, dus `period_start` is voor elke echte EODHD-kwartaalrij `None`.
2. **Blokkerende ketentoets.** `_quarter_chain` (`evidence/completeness.py:1549-1552`) eist `[r.period_start for r in quarters] == expected`, waardoor elke echte levering altijd op `None != expected` faalt.

## Gewenst gedrag

1. **Aansluitende EODHD-kwartaalsleutels.** In `_quarter_chain` (`evidence/completeness.py:1543-1552`) liggen vier oplopende sleutels t/m `end` telkens 75–110 dagen uiteen, bij TTM ook vanaf `prior`. De begindatum is optioneel. Behoud `_quarter_start` en het opgeslagen `period_start` om expliciete overlap af te wijzen.
2. **Kwartaalgrondslag en jaarsom.** Onderbouw per begrip de gebruikte kwartaalrijen als losse kwartalen met EODHD-documentatie voor die rijen of aansluiting op beschikbare primaire kwartaalcijfers. `_ttm_quarters` behoudt `350 <= (key - prior).days <= 380`. Voor `_ttm_year_check` eindigen vier aansluitende kwartaalrijen op de al gekoppelde EODHD-jaarsleutel van het laatste afgesloten boekjaar (Q4, `EODHD_KEY_DAYS = 7` bij ESEF). Hun som sluit binnen 0,5% aan op de jaarwaarde uit dezelfde levering. [Periodecontrole EODHD](../../../project/price_quality_analysis/skill/eodhd.md#normaliseren-en-aansluiten).
3. **Boekjaarterugval per begrip met reden.** Een ontbrekende rij, ongeldige keten, onbewezen kwartaalgrondslag, jaarsomafwijking boven 0,5% of onbevestigd nultotaal leidt tot terugval met voorbehoud.
4. **Wat Erwin daarna ziet.** Bij een nieuw snapshot toont **Analyse** voor omzet en EV/EBITDA bij P0 `"twaalf maanden t/m {datum}"` zonder terugvalvoorbehoud zodra per maat aan de voorwaarden is voldaan. [Spec 57, Resultaat 2 en 5](../../features/.archive/57-laatste-twaalf-maanden/spec.md#resultaat).

## Acceptatie

- In `backend/tests/test_opening_peildatum.py`, per regel één normaal en één faalgeval:
  - Vier bewezen rijen (punt 2) zonder periodevelden geven exact hun TTM-som t/m `2026-09-30`. De 52-wekenproef (`2024-12-30` t/m `2025-12-28`) bevat `2024-12-31`. De jaarsom t/m `2025-12-31` sluit aan zonder die rij.
  - Boekjaarterugval met voorbehoud bij een ontbrekend kwartaal (gat > 110 dagen), expliciete overlap of jaarsomafwijking boven 0,5%. YTD-rijen zonder periodevelden vallen ook bij een exact sluitende jaarsom terug.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `apitoon`: toont in het acceptatielog voor Ahold de TTM-uitkomst of de echte terugvalreden (niet langer `"niet bewezen aansluitend"` op ontbrekende `periodStart`).
- Bij één vooraf gevalideerde echte EODHD-levering met geldige multiple-invoer toont **Analyse** op een nieuw snapshot de verwachte TTM-einddatum voor omzet en EV/EBITDA bij P0. Gebruik GOOGL als de levering voldoet.

## Beschermde invarianten

- Bestaande snapshots en runs veranderen niet (`herhaal()` nul verschillen). Boekjaren, bevestiging, rekenvaluta en `projection.py` veranderen niet.

## Buiten deze opdracht

- TTM uit SEC 10-Q/10-K companyfacts; TTM voor belasting, rente, leases of K/W; wijzigingen aan `ev_posten` in `horizonbrug` (eigen bugfix `ev-brug-en-multiples-op-opening`).
