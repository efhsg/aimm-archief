# SEC-rentebaten en schuld inclusief leases bij EODHD-verschuiving

**Status:** open
**Methode met bron:** Financiële begrippen moeten exact aansluiten op de gerapporteerde definitie: niet-operationele herwaarderingen horen niet in rentebaten, en bruto financiële schuld inclusief leases omvat altijd zowel leningen als leaseverplichtingen (`.claude/rules/workflow.md:41-42`; McKinsey *Valuation*, H. 9 en 16; Aswath Damodaran, *Investment Valuation*, H. 10).
**Doel:** Amerikaanse aandelen krijgen voor `rentebaten` de echte rentebaten uit de SEC 10-K in plaats van EODHD's met overig resultaat vervuilde `interestIncome`, en `bruto_schuld_totaal` komt per SEC-boekjaar uit de 10-K zelf zodra die de volledige schuld onderbouwt (leningen plus leases), zodat een definitiewijziging bij EODHD die waarden niet meer kan verschuiven. Alphabet (`GOOGL`) en Apple (`AAPL`) zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [codestandaard](../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`_SEC_MAPPINGS` en `sec_financials` in `evidence/normalization.py`; `_confirmation` en het patroon van `with_esef_debt_total` in `evidence/completeness.py`); geen nieuwe bron of API-aanroep (SEC companyfacts worden al opgehaald); geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-13, AF-14)](../../../artifacts/audit-fundament/2026-12-09/verslag.md), [Controle Apple ronde 2](../../../artifacts/controle/AAPL-2026-12-08/verslag.md) en [Controle GOOGL (M4)](../../../artifacts/controle/GOOGL-2026-12-09/verslag.md).

## Symptoom

1. **Verkeerde rentebaten bij GOOGL (AF-13).** EODHD `interestIncome` voor GOOGL FY2025 is `$28,12 mrd`, terwijl de 10-K `$4,337 mrd` rentebaten rapporteert; het verschil is niet-operationeel overig resultaat (herwaardering van deelnemingen). Daardoor wordt `cashrentevoet` in de basislijn onbruikbaar hoog.
2. **Bruto schuld 2026 zonder leases bij AAPL (AF-14).** EODHD `shortLongTermDebtTotal` voor AAPL FY2026 is `$80,111 mrd` (`shortTermDebt` 11,903 + `longTermDebt` 68,208, **zonder** leases), terwijl FY2025 `$112,377 mrd` inclusief ca. `$10,9–13,7 mrd` leases was. `bruto_schuld_totaal` ("Bruto schuld inclusief leases") bevat in 2026 dus geen leases.

## Oorzaak

1. `_SEC_MAPPINGS` (`evidence/normalization.py:571-588`) mist `rentebaten`. `_sec_values` (`evidence/api.py:3317-3343`) filtert SEC bij een EODHD-jaarwaarde voor hetzelfde begrip. `_confirmation` (`evidence/completeness.py:777-787`) behandelt bronverschillen zonder ESEF als conflict.
2. Voor SEC-filers is EODHD `shortLongTermDebtTotal` de enige bron van `bruto_schuld_totaal`; `with_esef_debt_total` (`evidence/completeness.py:1108-1175`) toetst alleen tegen ESEF. Elke definitiewijziging bij EODHD komt zo ongezien in het begrip.

## Gewenst gedrag

1. **SEC-voorrang voor rentebaten en bruto schuld (AF-13, AF-14).** `_SEC_MAPPINGS` (`evidence/normalization.py:571-588`) krijgt `rentebaten` (`stroom`) via passende US-GAAP-rentetags, waaronder `InterestIncomeOther`. Voor `rentebaten` en `bruto_schuld_totaal` bereikt de 10-K-jaarwaarde ook bij een EODHD-jaarwaarde **Bevestiging** via de bestaande Evidence-route vanuit opgeslagen leveringen. Alleen voor deze twee begrippen telt de geldige 10-K-jaarwaarde bij een EODHD-afwijking, met de melding `"EODHD wijkt af, informatief: ...; SEC ... telt"` zoals bij ESEF. Een afwijkende documentwaarde blijft een conflict.
2. **Bruto schuld uit de 10-K (AF-14).** `_SEC_MAPPINGS` krijgt `bruto_schuld_totaal` als som (`stand`, per balansdatum, dezelfde 10-K en valuta) van:
   - leningen: `LongTermDebt`, of anders `LongTermDebtCurrent` + `LongTermDebtNoncurrent`, en kortlopende leningen (`CommercialPaper`, `ShortTermBorrowings`);
   - leases: `OperatingLeaseLiability`, of anders `OperatingLeaseLiabilityCurrent` + `OperatingLeaseLiabilityNoncurrent`; idem voor `FinanceLeaseLiability`.

   Elke verplichting telt één keer via een gepubliceerd subtotaal of aantoonbaar afzonderlijke onderdelen. De som vereist getagde leningen en volledige leasedekking. Een ontbrekend leasedeel telt alleen als nul als de opgeslagen levering afwezigheid aantoont. Vermeld dan de reden. Bij onvoldoende bewijs voor dekking of voor een som zonder dubbeltelling blijft EODHD tellen met melding. Bij een geldige som is een EODHD-afwijking boven 0,5% informatief.
3. **Normalisatieversie.** Verhoog de relevante normalisatieversie zodat opgeslagen SEC-leveringen opnieuw normaliseren.
4. **Wat Erwin daarna ziet.** In **Bevestiging** staan GOOGL-rentebaten 2025 van $4,337 mrd en AAPL-brutoschuld 2026 inclusief leases, beide met 10-K-vindplaats. **Nieuwe analyse** gebruikt het nieuwe snapshot met die waarden.

## Acceptatie

- In `backend/tests/test_sec_feiten.py` en `backend/tests/test_bruto_schuld.py`, per regel één normaal en één faalgeval:
  - `rentebaten` — SEC `InterestIncomeOther` ($4,337 mrd) is `leidend` bij afwijkend EODHD `interestIncome` ($28,12 mrd) met informatieve melding. Zonder passende SEC-tag telt EODHD.
  - `bruto_schuld_totaal` — Bij aantoonbaar overlappende tags telt elke verplichting eenmaal in de leidende 10-K-som naast afwijkend EODHD (melding). Bij een ontbrekend leasebedrag telt nul met reden als afwezigheid vaststaat. Anders blijft EODHD tellen met melding.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-sec-feiten-live.sh --acceptatie`, uitgebreid met deze map, controleert in **Bevestiging** dat bij aanwezigheid van beide bronnen de 10-K-waarden tellen en logt hun tags. Tolerantie 0,5% op GOOGL `rentebaten` FY2025 van 4,337 mrd USD ([10-K, Note 7](https://www.sec.gov/Archives/edgar/data/1652044/000165204426000018/goog-20251231.htm)) en AAPL `bruto_schuld_totaal` FY2026 van 94,479 mrd USD ([10-K, balans en Notes 9–10](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm)).

## Beschermde invarianten

- ESEF-aandelen (`with_esef_debt_total`, Ahold, ASML) veranderen niet. Bestaande snapshots en runs veranderen niet.

## Buiten deze opdracht

- Overige SEC-tags (omzet, EBIT, capex); volledige SEC-XBRL-migratie (opdracht 13).
- Kwartaalschuld uit de 10-Q: de opening op een kwartaal blijft EODHD. Kosten boven baten: de leases zijn bij AAPL en GOOGL minder dan 0,5% van de EV, en `sec_filings` leest nu alleen 10-K's.
