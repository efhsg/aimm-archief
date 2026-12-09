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

## Reparatie

- De keten viel uit op ontbrekende begindatums. Bij een 52-wekenjaar viel ook de jaartoets uit, omdat die de werkelijke laatste dag zocht terwijl de Q4-rij op de gekoppelde EODHD-jaarsleutel staat.
- De ketentoets controleert de afstand tussen kwartaalsleutels en toetst meegeleverde begindatums op aansluiting. De jaartoets gebruikt de vier rijen tot en met de gekoppelde EODHD-jaarsleutel. Zonder begindatum kan een actieve documentwaarneming voor hetzelfde losse kwartaal de rij staven. De bestaande waarnemingsinvoer accepteert daarvoor een afgelopen kwartaal zoals `2026-Q3` voor de vijf TTM-stromen.
- De gerichte proeven in `test_opening_peildatum.py` tonen de exacte TTM-som zonder periodevelden, ook met `2024-12-31` vóór de vier rijen van het 52-wekenboekjaar. Ze tonen terugval bij een gat, opgegeven overlap, een afwijkende jaarsom en cumulatieve omzet bij een sluitende jaarsom. De integratieproef legde het primaire kwartaalbewijs vast via de bestaande waarnemingsinvoer en las de TTM-waarden terug uit de opgeslagen analyse. `herhaal()` gaf nul verschillen.
- De echte Ahold-levering gaf als terugvalredenen ontbrekend kwartaalbewijs voor omzet en EBIT, een afwijkende jaarsom voor afschrijvingen en SBC en een onbevestigde leveranciersnul voor capex. `eersteanalyse` en `apitoon` nemen de TTM-grondslag op in de uitvoer van de ketenproef.
- Met de echte Alphabet-levering en cijfers uit vier kwartaalberichten toonde Chromium op een nieuw snapshot bij omzet en EV/EBITDA bij P0 `twaalf maanden t/m 30 sep 2026`. De omzet was USD 471,098 miljard en EV/EBITDA 17,99× bij P0 USD 278,99. `herhaal()` gaf voor beide Alphabet-runs nul verschillen. [Q1](https://s206.q4cdn.com/479360582/files/doc_news/2026/Apr/29/attachments/2026q1-alphabet-earnings-release.pdf), [Q2](https://s206.q4cdn.com/479360582/files/doc_news/2026/Jul/22/attachments/2026q2-alphabet-earnings-release.pdf), [Q3](https://s206.q4cdn.com/479360582/files/doc_news/2026/Oct/28/attachments/2026q3-alphabet-earnings-release.pdf), [Q4](https://s206.q4cdn.com/479360582/files/doc_news/2026/Feb/04/attachments/2025q4-alphabet-earnings-release.pdf).

- Een snapshot moet het gebruikte kwartaalbewijs herleidbaar bewaren. De TTM-waarde bewaarde alleen de EODHD-optelling, waardoor een kwartaalbericht dat uitsluitend als bewijs diende definitief kon worden verwijderd. Nieuwe snapshots bewaren bij die optelling de gebruikte documentwaarnemingen uit zowel de TTM-periode als de jaartoets. Een waarneming die in beide toetsen meetelt, wordt één keer bewaard.
- De bestaande integratieproef gaf vóór deze wijziging HTTP 204 bij het verwijderen van het kwartaalbericht. Met de wijziging geeft de proef HTTP 200 met het snapshot als tegenhouder en blijft het oorspronkelijke bestand via dat snapshot opvraagbaar. De opgeslagen TTM-omzet en EV/EBITDA sluiten nog aan op de verwachte waarden en `herhaal()` geeft nul verschillen.
