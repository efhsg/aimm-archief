# Contractverplichtingen in operationeel werkkapitaal

**Status:** open
**Methode met bron:** Operationeel werkkapitaal is operationele vlottende activa minus operationele kortlopende schulden, inclusief vooruitontvangen bedragen (contractverplichtingen / deferred revenue) en contractactiva (McKinsey *Valuation*, Koller e.a., H. 9, *Reorganizing the Financial Statements — Operating Working Capital*; Aswath Damodaran, *Investment Valuation*, H. 10).
**Doel:** De basislijn verwerkt per aandeel kortlopende contractverplichtingen uit opgeslagen ESEF- of SEC-jaargegevens in operationeel werkkapitaal en ratio (punt 3) om kunstmatige kasuitstroom bij groei te beperken.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [codestandaard](../../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`CATALOG`, `IFRS_ESEF`, `_SEC_MAPPINGS`, `LEESBEHOEFTE`, `WERKKAPITAALREGEL` in `analytics/basislijn.py`); niet-verplicht begrip zodat aandelen zonder contractposten nooit blokkeren; geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-09)](../../../../artifacts/audit-fundament/2026-12-09/verslag.md) en [Controle ASML (M3)](../../../../artifacts/controle/ASML-2026-12-08/verslag.md).

## Symptoom

De basislijn van ASML-run `667bf5e0` geeft `voorraden 11.429,3 + debiteuren 4.166,0 − crediteuren 3.521,8 = €12.073,5 mln` (`37,0%` van de omzet). Zonder de kortlopende `ContractLiabilities` van `€16.006,3 mln` geeft Basis J1 `−€4,1 mrd` kunstmatige uitstroom tegenover `+€1,0 mrd` gerealiseerd in 2025.

## Oorzaak

1. De catalogus (`evidence/catalog.py`) en normalisatie (`evidence/normalization.py`) mappen geen `contractverplichtingen`.
2. `WERKKAPITAALREGEL` (`analytics/basislijn.py:32,44-49,360-369`) telt alleen `voorraden + handelsvorderingen - schulden_aan_leveranciers` op.

## Gewenst gedrag

1. **Catalogus en normalisatie.** Voeg het niet-verplichte balansbegrip `contractverplichtingen` (`bedrag`, `niet-negatief`, `_B`) toe aan `evidence/catalog.py` (`CATALOG_VERSION` omhoog). De eerste bruikbare tag per stelsel telt:
   - ESEF: `ifrs-full:CurrentContractLiabilities`, dan `ifrs-full:ContractLiabilities` als de bewaarde levering het geconsolideerde kortlopende bedrag eenduidig aanwijst.
   - SEC: `us-gaap:ContractWithCustomerLiabilityCurrent`, dan `us-gaap:DeferredRevenueCurrent`.

   EODHD (`currentDeferredRevenue`) telt niet: bij Ahold is het veld na 2023 leeg. Verhoog `REPORT_NORMALIZATION_VERSION` en de SEC-normalisatieversie.
2. **Ontbrekend kortlopend bedrag.** Zonder bruikbaar bedrag blijft het begrip afwezig. Zoek voor de melding in de opgeslagen bron naar:
   - SEC-feiten met `ContractWithCustomerLiability` of `DeferredRevenue` in de tagnaam.
   - Numerieke ESEF-feiten met `ContractLiabilit` of `DeferredIncome` in de tagnaam, inclusief extensies en dimensies (`evidence/adapters/esef.py:130-138`). Ook een totaal zonder looptijd geeft de melding.

   Bij een signaal staat op het begrip de melding "contractverplichtingen getagd, maar niet als kortlopend totaal", die de basislijn als voorbehoud bij `werkkapitaalratio` overneemt.
3. **Werkkapitaal.** Optionele post (`analytics/leesbehoefte.py`, `laatste_jaareinde`). Boekjaarregel uit Oorzaak (`basislijn.py:32,44-49,360-369`) minus het aantoonbaar afzonderlijke deel van de contractpost. Bij onbesliste overlap is de totale aftrek `max(schulden_aan_leveranciers, contractverplichtingen)` met voorbehoud bij de ratio "overlap onbekend, correctie is een ondergrens". Bij extra aftrek volgt `opening.werkkapitaal` die regel op boekjaareinde en `werkkapitaalratio × opening.omzet` bij kwartaalopening met voorbehoud "contractverplichtingen alleen per boekjaar". Expliciete aannames gaan voor.
4. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
5. **ASML-proef.** Na nieuw snapshot en **Nieuwe analyse** daalt de basislijnratio in **Analyse** bij gelijke overige snapshotinvoer met `extra aftrek / netto_omzet` (punt 3).

## Acceptatie

- In `backend/tests/test_esef_normalization.py`, `backend/tests/test_sec_feiten.py` en `backend/tests/test_basislijn.py`:
  - ESEF mapt aantoonbaar kortlopende `ContractLiabilities`. Een totaal zonder looptijd en een ongemapte `ContractLiabilit`-tag geven elk de melding en het voorbehoud. Zonder signaal ontbreken beide. SEC mapt `ContractWithCustomerLiabilityCurrent` vóór `DeferredRevenueCurrent`. Zonder bruikbaar SEC-bedrag blijft het begrip afwezig en verschijnen melding en voorbehoud alleen bij een bronsignaal.
  - Toets regeltekst, kwartaalopening (punt 3) en exacte gelijkheid zonder contractpost. ASML-runinvoer (Symptoom) bij onbesliste overlap geeft `16.006,3 mln` aftrek en `-411,0 mln` werkkapitaal (`-1,26%` bij omzet `32.667,3 mln`). Bij `TradeAndOtherCurrentPayables` 100 is de aftrek 100 met 40 aantoonbaar inbegrepen. Bij onbesliste overlap geeft contractpost 140 aftrek 140 en 100 aftrek 100 (bestaande opening), beide met voorbehoud.
- **Basis J1** met automatische opening en ratio. De ASML-proef toont minder werkkapitaaluitstroom bij hetzelfde boekjaareinde en gelijke positieve omzetgroei. Extra aftrek bij vlakke omzet geeft nulmutatie op boekjaareinde en kwartaalopening.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-een-stelsel-uit-esef-live.sh --acceptatie` met deze map toetst `contractverplichtingen` 2025 voor ASML uit ESEF filing 23718: €16.006,3 mln (tolerantie 0,5%), de kortlopende post.

## Beschermde invarianten

- Aandelen zonder contractverplichtingen (zoals Ahold) houden exact hetzelfde werkkapitaal en dezelfde snapshotvolledigheid. Bestaande snapshots en runs veranderen niet.

## Buiten deze opdracht

- Contractactiva (geen geval dat erom vraagt); langlopende contractverplichtingen en overige overlopende passiva (`accrued expenses`); kwartaal-contractverplichtingen uit 10-Q.
- Open punten: dekking volledige 10-K en aanvullend bronbewijs voor overlap.

## Reparatie

**Oorzaak.** Catalogus, ESEF-tabel en `_SEC_MAPPINGS` kenden geen `contractverplichtingen`. Daardoor
telde `WERKKAPITAALREGEL` alleen voorraden, handelsvorderingen en schulden aan leveranciers.
De opgeslagen ASML-levering van filing 23718 tagt de post als
`ifrs-full:CurrentContractLiabilities` = 16.006.300.000 EUR (alleen-lezen bekeken, omdat
filings.xbrl.org niet bereikbaar was).

**Wijziging.**
- `evidence/catalog.py`: niet-verplicht balansbegrip `contractverplichtingen` (`_B`,
  niet-negatief, bron E: geen EODHD en geen documentzoektocht), `CATALOG_VERSION` 25.
- `evidence/normalization.py`: ESEF eerst `CurrentContractLiabilities`, anders
  `ContractLiabilities − NoncurrentContractLiabilities` (bestaande combinatie `verschil`). Het
  langlopende deel wijst het kortlopende bedrag eenduidig aan. Een totaal zonder looptijd telt
  niet. SEC: `ContractWithCustomerLiabilityCurrent` vóór `DeferredRevenueCurrent`.
  `esef_contract_signals` en `sec_contract_signal` zoeken het bronsignaal. ESEF kijkt naar
  numerieke feiten met `ContractLiabilit`/`DeferredIncome`, ook extensies en dimensies. SEC
  kijkt naar `ContractWithCustomerLiability`/`DeferredRevenue` in de 10-K met de balans.
  `REPORT_NORMALIZATION_VERSION` 11 en `SEC_NORMALIZATION_VERSION` 2.
- `evidence/api.py`: bij een signaal krijgt elk jaareinde een uitspraak met
  `CONTRACT_NOTICE` ("contractverplichtingen getagd, maar niet als kortlopend totaal").
  De volledigheidscontrole toont die alleen zonder getelde waarde. Het begrip is optioneel,
  dus de uitkomst volledig/onvolledig verandert niet.
- `application/use_cases.py` en `run_contracts.py`: `SnapshotInvoer.contract_melding` neemt
  de melding van het laatste boekjaareinde over.
- `analytics/leesbehoefte.py`: `contractverplichtingen` voor `laatste_jaareinde`, niet
  verplicht.
- `analytics/basislijn.py`: `extra_aftrek` geeft `max(0, contract − leveranciers)` op het
  laatste boekjaareinde. Met een contractpost wordt de ratioregel `CONTRACTREGEL`, met
  voorbehoud `OVERLAP`. Zonder contractpost en met melding is het voorbehoud de melding. Bij
  extra aftrek wordt `opening.werkkapitaal` op boekjaareinde de opening min de extra aftrek.
  Bij een kwartaalopening wordt het `werkkapitaalratio × opening.omzet`, met voorbehoud
  "contractverplichtingen alleen per boekjaar". Zonder extra aftrek blijven regel en
  rekenwijze ongewijzigd. Dat geldt ook voor de sleutelvolgorde en het Decimal-resultaat.
- `analytics/_run_input.py`: bij extra aftrek vult de basislijn het werkkapitaal van de
  automatische opening, niet de som van de drie posten. Dat geldt niet bij operationele leases.
  Een eigen waarde van de agent wint. `voorbehoud` komt mee in de herkomst.
- `CALCULATION_VERSION` 19. `frontend/src/generated/begrippen.json` is opnieuw gegenereerd met
  `sh scripts/api-types.sh` (alleen de begripsnaam).
- `scripts/verify-een-stelsel-uit-esef-live.sh` toetst ASML 2025 `contractverplichtingen`
  uit filing 23718: €16.006,3 mln, tolerantie 0,5%, automatisch en bruikbaar.

**Bewijzende tests.**
- `test_esef_normalization.py::test_contractverplichtingen_tellen_alleen_kortlopend_en_anders_signaleert_de_bron`
- `test_sec_feiten.py::test_contractverplichtingen_eerst_contracttag_en_anders_alleen_een_bronsignaal`
- In `test_basislijn.py`:
  - de ASML-runinvoer geeft −411,0 mln en −1,26%;
  - de overlapgevallen 40, 100 en 140 tegen leveranciers 100, en exacte gelijkheid zonder
    contractpost;
  - de melding als voorbehoud;
  - de kwartaalopening;
  - Basis J1 met minder uitstroom bij groei en nulmutatie bij vlakke omzet, op boekjaareinde
    én kwartaalopening.

Zonder de wijziging falen deze tests: begrip, signaalfuncties en regels ontbreken dan.
`sh scripts/check.sh` slaagde (laag 1, 514 backendtests). De integratietests die
`sh scripts/verify-select.sh main` noemt, slaagden ook (111, exit 0). De live-proef is niet gedraaid.

**Voor de eigenaar.** Geen bron in deze opdracht bewijst of de contractpost in de schulden aan
leveranciers zit. "Aanvullend bronbewijs voor overlap" staat buiten deze opdracht. Daarom geldt
overlap altijd als onbeslist. Het geval "40 aantoonbaar inbegrepen" bij leveranciers 100 geeft
dus aftrek 100, maar ook het voorbehoud "overlap onbekend". Een besliste overlap zonder
voorbehoud vraagt eerst een bronsignaal voor die overlap.

### Herstel R1-F1 en R1-F2

**R1-F1 — oorzaak.** De regel is "na nieuw snapshot telt de kortlopende post" (Gewenst gedrag 5).
Het leespad `_report_financials` las de waarnemingen onder de versie van de import. Voor een
eerder geïmporteerde filing, zoals ASML 23718, was dat versie 10, zonder
`contractverplichtingen`. Alleen een nieuwe import normaliseerde opnieuw.
**Wijziging.** `make_snapshot` roept nu `_renormalize_reports` aan, net als `renormalize` bij
fundamentals. Elke actuele ESEF-levering onder een oudere `REPORT_NORMALIZATION_VERSION` wordt
opnieuw genormaliseerd uit de opgeslagen payload, zonder request. Dat geeft een importregel
met dezelfde levering, ophaaltijd en hetzelfde bereik, zodat de selectie niet verschuift.
Een ongeldige levering blijft staan. Bestaande snapshots blijven ongewijzigd.
**Test.** `test_esef_import_integration.py::test_snapshot_normaliseert_een_oudere_levering_opnieuw_zonder_request`
importeert onder versie 10 en maakt daarna een snapshot. Dat snapshot bevat €16.006,3 mln,
zonder tweede download. Met de aanroep uitgeschakeld faalt de test (1 failed).

**R1-F2 — oorzaak.** Een automatische opening behoudt datum en vindplaatsen (spec 33). Bij
extra aftrek liet `_vul_opening_in` het werkkapitaal leeg voor de basislijn. Daardoor ontbraken
`opening.werkkapitaal` in `openingsdatum.posten`, de verwijzing met datum en de bronnen.
**Wijziging.** Op boekjaareinde vult `_vul_opening_in` nu zelf `start.werkkapitaal() − extra`.
De verwijzing is `{regel: CONTRACTREGEL, datum}` en de bronnen zijn de drie posten plus de
contractpost (`basislijn.contractpost`). Alleen bij een kwartaalopening met extra aftrek volgt
het werkkapitaal de basislijn (`werkkapitaalratio × opening.omzet`). Dan neemt de herkomst ook
`openingsdatum` over. Operationele leases en een eigen waarde van de agent blijven
ongewijzigd.
**Test.** `test_basislijn.py::test_automatische_boekjaaropening_houdt_datum_en_vindplaatsen_met_contractpost`.

**Uitvoering.** `sh scripts/check.sh` slaagde (515 tests). De integratietests uit
`sh scripts/verify-select.sh main` slaagden (112, exit 0). R1-F3 (niet blokkerend: het
SEC-signaal zoekt alleen standen) is in deze stap niet aangepast.

### Herstel R2-F1

**Oorzaak.** De regel is "een levering wordt één keer per normalisatieversie gepubliceerd en een
snapshot slaagt". `_publish_report` controleerde `delivery_published` zonder vergrendeling.
Twee gelijktijdige snapshots op dezelfde levering onder versie 10 passeerden die controle
allebei. De tweede schreef daarna dezelfde waarnemingen en liep vast op
`uq_financial_observations_position`. Dat gaf HTTP 500.
**Wijziging.** `_publish_report` neemt nu de bestaande transactievergrendeling per levering
(`lock_delivery_publication`, al gebruikt voor fundamentals) vóór de publicatiecontrole. Zo
lopen import en snapshot op dezelfde levering na elkaar. `_renormalize_reports` neemt dezelfde
vergrendeling en slaat een levering over die intussen onder de huidige versie is gepubliceerd.
Zo komt er ook geen tweede importregel.
**Test.** `test_esef_import_integration.py::test_gelijktijdige_snapshots_publiceren_de_nieuwe_versie_een_keer`
laat twee snapshots tegelijk normaliseren (barrière). Beide slagen en er is één snapshot.
Zonder de vergrendeling faalt de test met dezelfde `UniqueViolation`.

**Uitvoering.** `sh scripts/check.sh` slaagde (515 tests). De integratietests uit
`sh scripts/verify-select.sh main` slaagden (113, exit 0). R2-F2 (niet blokkerend, gelijk aan
R1-F3: het SEC-signaal zoekt alleen standen) is in deze stap niet aangepast.

<!-- promptmanager-loop-run-trace run=411 -->
### Runspoor looprun #411

Dit runspoor vat het opgeslagen bewijs van looprun #411 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 411
- Keten: `Bugfixlus`
- Branch: `delivery/run-411-werkkapitaal-contractverplichtingen` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `9e1fa9afc571`, spec `105f4690422e`

#### Release

- Releasecommit: `b5bb3b58173f`
- Mergecommit: `ae593e706f0b`
- Gedeployde commit: `ae593e706f0b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #7552 (basis `8100b8fab5b5`): `tests/test_bevestiging_http_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_sensitivity_integration.py`
- Opdracht `sh scripts/check.sh 8100b8fab5b5721e310ee21539c19b9cee15ebd2`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9e1fa9afc571`, spec `105f4690422e`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9e1fa9afc571`, spec `105f4690422e`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `19e990f73b0c`, spec `105f4690422e`, bevindingen: 3
  - hoog: Een nieuw ASML-snapshot op de opgeslagen filing 23718 moet €16.006,3 mln aan kortlopende contractverplichtingen meenemen, maar de leesroute vraagt nog versie 10 op en laat de ratio bij Nieuwe analyse daardoor rond 37,0% staan, terwijl de live-proef alleen een verse import controleert.
  - hoog: Bij automatische ASML-boekjaaropening met extra aftrek hoort het werkkapitaal zijn openingsdatum en bronverwijzingen te behouden, maar 'los\_op' geeft voor −€411,0 mln alleen een basislijnregel terug en laat 'opening.werkkapitaal' uit 'openingsdatum.posten' weg, waardoor Analyse de datum en vindplaa…
  - middel: Ibotta’s 10-K over 2025 vereist de melding en het voorbehoud omdat de opgeslagen jaarfeiten contracttags bevatten zonder bruikbaar kortlopend bedrag, maar 'sec\_contract\_signal' geeft 'False' doordat het alleen standen doorzoekt en zo onder meer 'ContractWithCustomerLiabilityRevenueRecognized' overs…
  - Tegelijk met de controles (item #7545): controles green in 113 s, review in 306 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `3e0f4b1aea34`, spec `105f4690422e`, bevindingen: 2
  - hoog: Bij twee gelijktijdige snapshotaanvragen voor de opgeslagen ASML-filing 23718 hoort publicatie van versie 11 één keer te gebeuren en moeten beide aanvragen slagen, maar door de nieuwe hernormalisatieroute kunnen beide transacties de publicatiecheck passeren, waarna de unieke sleutel op de waarnemin…
  - middel: Ibotta’s 10-K over 2025 moet zonder bruikbaar kortlopend bedrag wel de melding en het voorbehoud opleveren, maar op SEC-filing 0001628280-26-011838 levert de ongewijzigde standfilter 'False' op ondanks de jaarfeiten 'ContractWithCustomerLiabilityRevenueRecognized' en 'IncreaseDecreaseInContractWith…
  - Tegelijk met de controles (item #7552): controles green in 105 s, review in 224 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `9e1fa9afc571`, spec `105f4690422e`, bevindingen: 1
  - middel: Voor Ibotta’s boekjaar 2025 vereist het rapport een snapshotmelding en een voorbehoud bij de werkkapitaalratio, maar met de SEC-feiten van filing 0001628280-26-011838 levert '\_contract\_rulings' geen melding op doordat de ongewijzigde standfilter beide getagde jaarstromen overslaat en er geen bruikb…
  - Tegelijk met de controles (item #7559): controles green in 88 s, review in 95 s

#### Acceptatieproeven

- Versie `b5bb3b58173f`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-09 18:02:42: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
