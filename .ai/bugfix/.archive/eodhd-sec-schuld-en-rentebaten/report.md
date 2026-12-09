# SEC-rentebaten en schuld inclusief leases bij EODHD-verschuiving

**Status:** open
**Methode met bron:** Financiële begrippen moeten exact aansluiten op de gerapporteerde definitie: niet-operationele herwaarderingen horen niet in rentebaten, en bruto financiële schuld inclusief leases omvat altijd zowel leningen als leaseverplichtingen (`.claude/rules/workflow.md:41-42`; McKinsey *Valuation*, H. 9 en 16; Aswath Damodaran, *Investment Valuation*, H. 10).
**Doel:** Amerikaanse aandelen krijgen voor `rentebaten` de echte rentebaten uit de SEC 10-K in plaats van EODHD's met overig resultaat vervuilde `interestIncome`, en `bruto_schuld_totaal` komt per SEC-boekjaar uit de 10-K zelf zodra die de volledige schuld onderbouwt (leningen plus leases), zodat een definitiewijziging bij EODHD die waarden niet meer kan verschuiven. Alphabet (`GOOGL`) en Apple (`AAPL`) zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [codestandaard](../../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`_SEC_MAPPINGS` en `sec_financials` in `evidence/normalization.py`; `_confirmation` en het patroon van `with_esef_debt_total` in `evidence/completeness.py`); geen nieuwe bron of API-aanroep (SEC companyfacts worden al opgehaald); geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-13, AF-14)](../../../../artifacts/audit-fundament/2026-12-09/verslag.md), [Controle Apple ronde 2](../../../../artifacts/controle/AAPL-2026-12-08/verslag.md) en [Controle GOOGL (M4)](../../../../artifacts/controle/GOOGL-2026-12-09/verslag.md).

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

## Reparatie

**Oorzaak.** `_SEC_MAPPINGS` kende `rentebaten` en `bruto_schuld_totaal` niet, `_sec_values`
liet een SEC-waarde vallen zodra EODHD voor hetzelfde begrip een jaarwaarde had, en
`_confirmation` maakte van elk bronverschil zonder ESEF een conflict. EODHD bleef zo de enige
bron, ook met `interestIncome` inclusief herwaardering (GOOGL) en een schuldtotaal zonder leases
(AAPL 2026).

**Wijziging.**
- `evidence/normalization.py`: `rentebaten` (`stroom`) uit `InterestIncomeOther`, anders
  `InvestmentIncomeInterest`. `bruto_schuld_totaal` uit de 10-K-balans (`_sec_debt_total`): op
  één balansdatum en in de rekenvaluta `LongTermDebt` (anders `LongTermDebtCurrent` +
  `LongTermDebtNoncurrent`), `CommercialPaper`/`ShortTermBorrowings` (beide getagd: alleen bij
  gelijke waarde één keer, anders niet aantoonbaar afzonderlijk) en per leasesoort het subtotaal
  of beide onderdelen. Een leasesoort zonder enige tag met dat voorvoegsel in de 10-K telt als
  nul, met die reden in de vindplaats. Ontbreken leningen of een deel van een getagde leasesoort,
  dan geen SEC-waarde; `sec_debt_notice` geeft dan de reden.
- `evidence/contracts.py`: `SEC_PRECEDES_EODHD` voor beide begrippen; `SEC_NORMALIZATION_VERSION` 3.
- `evidence/api.py`: `_sec_values` houdt de SEC-waarde voor deze begrippen naast EODHD; `_inputs`
  zet de reden van een ontbrekende 10-K-som als melding op de bevestiging (`with_notices`), met
  "…; EODHD telt".
- `evidence/completeness.py`: zonder ESEF telt voor deze begrippen de SEC-waarde als alleen
  EODHD afwijkt: `leidend` (of `bevestigd` bij een gelijke tweede bron) met
  `"EODHD wijkt af, informatief: …; SEC … telt"` (gedeeld met ESEF via `_informative`). Een
  afwijkende documentwaarde blijft een conflict. ESEF-paden en `with_esef_debt_total` zijn
  ongewijzigd.
- `scripts/verify-sec-feiten-live.sh --acceptatie`: controleert in Bevestiging GOOGL `rentebaten`
  2025 (4,337 mrd) en AAPL `bruto_schuld_totaal` 2026 (94,479 mrd), tolerantie 0,5%, en logt
  10-K-vindplaats, tags en melding; de links wijzen naar `#bevestiging`.

**Bewijs.**
- `tests/test_sec_feiten.py::test_rentebaten_uit_de_10k_tellen_naast_afwijkend_eodhd`:
  `InterestIncomeOther` 4,337 mrd leidend naast EODHD 28,12 mrd met melding; zonder passende tag
  telt EODHD.
- `tests/test_bruto_schuld.py::test_bruto_schuld_uit_de_10k_telt_naast_afwijkend_eodhd`: AAPL-tags
  met overlappende subtotalen geven 94,479 mrd (elke post één keer); zonder financiële-leasetag
  nul met reden; met alleen `FinanceLeaseLiabilityCurrent` geen SEC-som en EODHD met melding.
- Waargenomen: `sh scripts/check.sh` exit 0 (`LAAG 1 GESLAAGD`); integratietests
  `test_sec_feiten_integration`, `test_bevestiging_http_integration`,
  `test_esef_leidend_integration` en `test_evidence_integration` 15 geslaagd. De overige door
  `verify-select.sh main` genoemde integratietests en de live-proef heb ik niet gedraaid.

**Bevindingen.**
- SEC companyfacts (opgehaald 9 december 2026) bevestigen de AAPL-som: 78.114 + 1.997 + 12.912 +
  1.456 = 94.479 mln USD, en GOOGL `InterestIncomeOther` 2025 = 4.337 mln USD.
- GOOGL 2025 tagt `LongTermDebt` 49.085 mln, terwijl `LongTermDebtCurrent` + `Noncurrent`
  48.543 mln is (1,1% verschil, vermoedelijk nominaal tegenover boekwaarde). Volgens de
  rapportregel telt het subtotaal `LongTermDebt`.
- Telt het 10-K-totaal en wijkt EODHD af, dan leidt `with_gross_debt` geen
  `bruto_schuld_zonder_leases` meer af (die afleiding vraagt een EODHD-totaal); dat begrip leest
  de analyse niet.

### Herstel R1-F1

**Geschonden regel.** "De som vereist getagde leningen … Bij onvoldoende bewijs voor dekking
… blijft EODHD tellen met melding." `_sec_debt_total` nam `LongTermDebt` altijd als volledig
leningentotaal. Tesla 2025 tagt daar alleen het langlopende deel (6.584 mln) en het
kortlopende deel apart als `DebtCurrent` (1.569 mln), zonder `LongTermDebtCurrent`/`Noncurrent`;
de som werd 13.150 in plaats van 14.719 mln (SEC companyfacts, opgehaald 9 december 2026).

**Wijziging.** `evidence/normalization.py`: de leningen staan in `_sec_loans`. `LongTermDebt`
telt als subtotaal alleen als `LongTermDebtCurrent` + `LongTermDebtNoncurrent` het precies
optellen, of als op die balansdatum geen kortlopend deel (`LongTermDebtCurrent` of
`DebtCurrent`) getagd is. Anders tellen beide onderdelen; ontbreken die, dan geen SEC-som en
de melding "leningen niet aantoonbaar inclusief kortlopend deel". Een getagde `DebtCurrent`
moet gelijk zijn aan het getelde kortlopende deel (`LongTermDebtCurrent` plus commercial paper
of kortlopende leningen), anders ook geen SEC-som. AAPL 2026 blijft 94.479 mln
(78.114 = 9.906 + 68.208; geen `DebtCurrent`). Gevolg voor de eerdere bevinding over GOOGL
2025: `LongTermDebt` 49.085 wijkt af van de onderdelen 48.543, dus tellen nu de onderdelen
van de balans.

**Bewijs.** `tests/test_bruto_schuld.py::test_bruto_schuld_uit_de_10k_telt_naast_afwijkend_eodhd`
kreeg het geval `kortlopend-ongedekt` (Tesla-tags): geen SEC-waarde, EODHD `leidend` met de
reden in de melding. Zonder de wijziging gaf de normalisatie 13.150 mln als SEC-som.
Waargenomen: `pytest tests/test_bruto_schuld.py tests/test_sec_feiten.py` 33 geslaagd.

**Niet in deze stap.** R1-F2 (Meta 2023/2024: de som komt uit de volgende 10-K in plaats van
de eigen 10-K) is niet blokkerend en niet aangepakt.

### Herstel R2-F1

**Geschonden regel.** "Elke verplichting telt één keer via een gepubliceerd subtotaal" met
"de som vereist getagde leningen". `_sec_loans` wees `LongTermDebt` als subtotaal af zodra
`DebtCurrent` getagd was, ook met waarde nul. Centrus 2025 tagt `LongTermDebt` 1.174,8 mln en
`DebtCurrent` 0, zonder `LongTermDebtCurrent`; er is dus geen kortlopend deel buiten het
subtotaal, en de 10-K onderbouwt 1.174,8 + operationele leases 2,5 = 1.177,3 mln (geen
financiële-leasetag). EODHD bleef ten onrechte tellen (SEC companyfacts, opgehaald 9 december
2026).

**Wijziging.** `evidence/normalization.py`, `_sec_loans`: `LongTermDebt` telt ook als subtotaal
als `LongTermDebtCurrent` en `DebtCurrent` ontbreken of nul zijn (`not (current or
DebtCurrent)`). Een kortlopend deel boven nul zonder sluitende onderdelen blijft onvoldoende
bewijs (Tesla), en de aansluiting van `DebtCurrent` op het getelde kortlopende deel blijft
gelden: `DebtCurrent` 0 naast commercial paper boven nul geeft geen SEC-som.

**Bewijs.** `tests/test_bruto_schuld.py::test_bruto_schuld_uit_de_10k_telt_naast_afwijkend_eodhd`
kreeg het geval `kortlopend-nul` (Centrus-tags): de 10-K-som van 1.177,3 mln is `leidend` met
nul voor financiële leases en reden. Zonder de wijziging gaf dit geval geen SEC-waarde. De test
accepteert nu ook bedragen met decimalen in miljoenen. Waargenomen: `pytest
tests/test_bruto_schuld.py tests/test_sec_feiten.py` 34 geslaagd.

**Niet in deze stap.** R2-F2 (Ranpak: langlopende leningtags bevatten al financiële leases) en
R2-F3 (Meta 2023/2024: som uit de volgende 10-K) zijn niet blokkerend en niet aangepakt.

<!-- promptmanager-loop-run-trace run=412 -->
### Runspoor looprun #412

Dit runspoor vat het opgeslagen bewijs van looprun #412 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 412
- Keten: `Bugfixlus`
- Branch: `delivery/run-412-eodhd-sec-schuld-en-rentebaten` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `86c9b35d448a`, spec `c1f95fac103a`

#### Release

- Releasecommit: `7b556098a227`
- Mergecommit: `557923848d07`
- Gedeployde commit: `557923848d07`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #7576 (basis `127b06621b54`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`
- Opdracht `sh scripts/check.sh 127b06621b54f55674affe34c612efad02c527a4`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `86c9b35d448a`, spec `c1f95fac103a`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `86c9b35d448a`, spec `c1f95fac103a`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `ee4d89ea7409`, spec `c1f95fac103a`, bevindingen: 2
  - hoog: Bij Tesla FY2025 neemt de normalisatie 'LongTermDebt' van $6,584 mrd als volledig leningentotaal en geeft daardoor $13,150 mrd door als 'bruto\_schuld\_totaal', terwijl Note 10 ook $1,569 mrd kortlopende schuld toont en het totaal inclusief beide leasesoorten $14,719 mrd bedraagt, zodat bij onvoldoen…
  - middel: Bij Meta FY2023 en FY2024 kiest de normalisatie telkens de volgende 10-K, die voor die balansdatum geen volledige financiële-leaseschuld tagt, waardoor EODHD blijft tellen hoewel de eigen 10-K in dezelfde SEC-levering beide boekjaren de volledige som onderbouwt, respectievelijk $37,924 mrd en $49,7…
  - Tegelijk met de controles (item #7569): controles green in 95 s, review in 336 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `77a9727c44d9`, spec `c1f95fac103a`, bevindingen: 3
  - hoog: Het herstel behandelt bij Centrus Energy FY2025 'DebtCurrent=0' als bewijs voor een ontbrekend kortlopend deel, waardoor de normalisatie bij herhaling met SEC Company Facts terugvalt op EODHD terwijl de 10-K de volledige schuld inclusief leases van USD 1.177,3 mln onderbouwt. \[Centrus 10-K, balans …
  - middel: Bij Ranpak FY2025 en FY2024 bevatten de door het herstel gekozen langlopende balansposten al de langlopende financiële leases, maar de normalisatie voegt die via het leasetotaal opnieuw toe en levert met SEC Company Facts respectievelijk USD 431,8 en 433,9 mln op waar elke verplichting eenmaal meet…
  - middel: De reparatie kiest voor Meta FY2023 en FY2024 uitsluitend de volgende 10-K, waardoor bij herhaling met SEC Company Facts EODHD blijft tellen wegens ontbrekende financiële leases, terwijl de eigen 10-K’s in dezelfde levering de vereiste volledige bedragen van USD 37,924 en 49,769 mrd onderbouwen. \[S…
  - Tegelijk met de controles (item #7576): controles green in 103 s, review in 263 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `86c9b35d448a`, spec `c1f95fac103a`, bevindingen: 2
  - middel: Met de SEC-taggegevens geeft de reparatie voor Ranpak FY2025 en FY2024 respectievelijk USD 431,8 en 433,9 mln door als leidende brutoschuld doordat zij de langlopende financiële leases opnieuw bij de leningpost telt, terwijl Notes 7 en 12 onderbouwen dat elke verplichting eenmaal meetelt bij USD 43…
  - middel: Met de SEC-taggegevens valt Meta voor FY2023 en FY2024 terug op EODHD doordat de reparatie alleen de volgende 10-K controleert en daarin de financiële leases voor de doelbalansdatum ontbreken, terwijl de eigen 10-K’s in dezelfde levering bij normalisatie volledige schuldsommen van respectievelijk U…
  - Tegelijk met de controles (item #7583): controles green in 102 s, review in 140 s

#### Acceptatieproeven

- Versie `7b556098a227`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-09 18:37:16: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
