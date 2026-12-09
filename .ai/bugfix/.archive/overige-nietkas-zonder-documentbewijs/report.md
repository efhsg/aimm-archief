# Overige niet-kasposten zonder documentbewijs

**Status:** open
**Doel:** elk aandeel komt weer zonder document en zonder handwerk tot een nieuwe analyse. GOOGL en Ahold zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); permanent, generiek (EU en VS) en robuust, en
[automatisch tot analyse](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron). Alleen gestructureerde
posten die elke bron levert; geen nieuwe bron, geen opschoonregel, geen UI-wijziging. Bestaand mechanisme:
`_overige_nietkas` en `_overige_ratio` in `analytics/basislijn.py`, met de mediaan over boekjaren uit spec 57.
**Vastgelegd:** 9 december 2026, besluit Erwin na de GOOGL-melding: het residu rekent met het gerapporteerde resultaat
vóór belasting; de aparte cashrente blijft.

## Symptoom

GOOGL, **Nieuwe analyse**: "Geen nieuwe analyse: scenarios[negatief].jaren[1].overige_nietkas ontbreekt". Het
GOOGL-snapshot van 9 december 2026 bevat in geen enkel boekjaar `ontvangen_rente_in_cfo` of
`belastinggrondslag_cfo_bevestigd`.

## Oorzaak

Spec 57 (resultaat 3) laat `_overige_ratio` een boekjaar alleen gebruiken met documentbewijs voor die twee posten.
EODHD en SEC leveren ze niet; ze bestaan alleen als analistinvoer. Zonder bruikbaar boekjaar houdt de basislijn alleen
een reden over, `_vul_basislijn_in` vult het veld niet en de validatie weigert de run. Dat geldt voor elk aandeel
zonder die documentposten.

## Gewenst gedrag

1. **Residu op gerapporteerde winst.** r = (operationele_kasstroom − mutatie_werkkapitaal − aandelengebaseerde_beloning
   − afschrijvingen_amortisatie − betaalde_rente_buiten_cfo − leaserente in leasebetalingen − NI) / netto_omzet, met
   NI = resultaat_voor_belasting − belastinglast. Bij gelijke rentebedragen in CFO en NI telt rente alleen via
   `cashrentevoet`. Een boekjaar telt met alle posten en positieve omzet; zonder deling door de EBT vervalt het
   belastingfilter, ook voor verlies- en belastingbatejaren. `bedrijfsresultaat_ifrs` en `rentelasten_totaal` vallen
   uit de residuposten. Basislijn = mediaan(r) × `opening.omzet`, zoals nu. De `regel`-tekst volgt.
   `CALCULATION_VERSION` gaat omhoog: dezelfde invoer geeft een andere basislijn.
2. **Geen documentpoort.** `ontvangen_rente_in_cfo` en `belastinggrondslag_cfo_bevestigd` verdwijnen uit
   `_overige_ratio`, `leesbehoefte.py` en de catalogus (`CATALOG_VERSION` omhoog).
3. **Geen blokkade.** Zonder bruikbaar boekjaar of positieve `opening.omzet` wordt de basislijn van `overige_nietkas`
   0 met de reden. Vult die 0 het veld (de agent gaf geen eigen waarde), dan staat de reden in de herkomst en één
   voorbehoud vooraan `beslissende_lacunes`, zoals bij de terugval van de kwartaalopening; anders geen voorbehoud. De
   analyse gaat door. De docstring van `basislijn()` noemt deze uitzondering op "geen nul".
4. **Wat Erwin daarna ziet:** **Nieuwe analyse** bij GOOGL maakt een analyse; `overige_nietkas` draagt mediaan
   −1,29% van de omzet met bronjaren 2023–2025 (snapshot 9 december 2026, ±0,01 procentpunt).

## Acceptatie

- In `backend/tests/test_basislijn.py` geeft `_cfo_snapshot` zonder de twee documentposten (CFO 27/29/9/33/35,
  NI = 20 − 5) mediaan 0,002 en bij `opening.omzet` 2000 waarde 4 over 2021–2025; zonder `resultaat_voor_belasting`
  wordt de waarde 0 met reden en voorbehoud. Bestaande verwachtingen voor `overige_nietkas` volgen de nieuwe NI.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie`. De stappentabel zet deze map bij `eersteanalyse`, die een
  Ahold-proefrun opslaat zonder `overige_nietkas` in de aannames. Het log linkt naar de run en toont daaruit
  `overige_nietkas` met mediaan 0,287% (±0,01 procentpunt), bronjaren 2020–2025 en bedrag = mediaan × `opening.omzet`.
  Erwin opent de run in **Analyse** en ziet geen voorbehoud over overige niet-kasposten.

## Beschermde invarianten

- Opgeslagen leveringen, handmatige waarnemingen (ook `ontvangen_rente_in_cfo`), snapshots en runs blijven en blijven
  leesbaar.
- `cashrentevoet`, `schuldrentevoet` en de projectieformule veranderen niet. Een eigen waarde van de agent gaat vóór
  de basislijn.

## Buiten deze opdracht

- Verschillen tussen ontvangen rente in CFO en rentebaten in de winst blijven een open punt.
- Niet-operationele boekwinsten (GOOGL 2025: koerswinsten op deelnemingen) komen in het residu van hun jaar; de
  mediaan dempt één uitschieter.
- IFRS-bedrijven die ontvangen rente onder investeringen boeken: het residu mist die rente (begrensd tot de
  rentebaten). Een tegenhanger van `betaalde_rente_buiten_cfo` pas bij een concreet geval.
- Het basislijnvoorstel `cashrentevoet` = rentebaten / kas bij een afwijkend EODHD-`rentebaten` (GOOGL 2025: 28,1 mrd
  tegen 4,3 mrd in de 10-K); de agent corrigeert het.

## Reparatie

`_overige_ratio` sloeg boekjaren over zodra het documentbewijs voor rente of belasting ontbrak.
Daardoor had `_vul_basislijn_in` geen bedrag om in te vullen en strandde de invoervalidatie op
`overige_nietkas`.

Het residu gebruikt het gerapporteerde resultaat vóór belasting minus de belastinglast. De
documentposten zijn uit de leesbehoefte en catalogus gehaald. De rekenversie is 17 en de
catalogusversie 24. Bij onvoldoende historie of openingsomzet levert de basislijn nul met reden.
Wanneer die nul een ontbrekende aanname invult, bewaart de run de reden bij het veld en krijgt
de lijst met beslissende lacunes één voorbehoud vooraan.

De regressieproef in `test_basislijn.py` liep vóór de wijziging vast op de ontbrekende mediaan
en het ontbrekende scenariojaarveld. Na de wijziging geeft de proef mediaan 0,002 over
2021–2025 en bedrag 4 bij openingsomzet 2.000. Zonder resultaat vóór belasting controleert
de proef nul met reden en voorbehoud, en behoud van expliciete aannames. De Ahold-ketenstap
maakt een proefrun vanuit aannames zonder dit veld, toetst de opgeslagen basislijn en logt de
link naar die run.

Bevestiging gebruikte de actuele catalogus ook om opgeslagen waarnemingen te tonen. Daardoor
verdwenen actieve en ingetrokken waarnemingen zodra hun begrip uit de catalogus ging. Het
overzicht bouwt voor zulke waarnemingen een rij uit hun opgeslagen periode, eenheid en
vindplaats. Ze blijven buiten de bronkeuze en nieuwe snapshots.

De regressieproef in `test_bevestiging.py` vond eerst geen rij en leest nu voor beide
vervallen begrippen zowel de actieve als de ingetrokken waarneming terug. De herhaalproef in
`test_runopslag.py` gebruikte een vaste rekenversie 16 bij een test van de uitvoervorm. De proef
gebruikt de actuele rekenversie en controleert nog steeds de curve zonder eindmultiple en de
detectie van een afwijkend ankerbedrag. Beide testbestanden slagen samen met 12 tests.

De rij voor een vervallen begrip liet opgeslagen bronkeuzes weg. Daardoor kon
Documenten een keuze als tegenhouder tonen terwijl Bevestiging het intrekblok voor die
keuze niet kon openen. Het overzicht groepeert opgeslagen keuzes bij hun begrip en
periode, ook als daar geen waarneming meer bij staat. De laatste niet-ingetrokken keuze
wordt als vervallen getoond en eerdere keuzes staan in Geschiedenis. Documenten kan zo
elke niet-ingetrokken keuze terugvinden op haar ID. Nieuwe snapshots blijven deze keuzes
overslaan.

De regressieproef in `test_bevestiging.py` liep voor beide begrippen vast op de ontbrekende
keuze of rij. De proef controleert nu de keuze-ID's en intrekstatus in de bevestigingsrespons,
met en zonder opgeslagen waarneming, en verifieert dat geen van de keuzes in een nieuw
snapshot komt. De 31 gerichte tests voor Bevestiging, bronselectie en snapshots slaagden.

De Ahold-proef maakte haar snapshot na automatische documentlezing. Dezelfde
bronbestanden leverden daardoor bij twee koude uitvoeringen een mediaan van 0,3193%
of 0,2868% op. De proef voor overige niet-kasposten maakt haar snapshot nu direct
uit EODHD en ESEF. Ook bij hergebruik komt de basis uit die bronroute, met een eigen
momentopnamesleutel. De ketenstap controleert de herkomst van het snapshot van de
opgeslagen proefrun.

Een gerichte proef met nagebootste aanroepen liet op de oude versie vijf Q4-aanroepen
en de stap voor marktbegrippen zien. De nieuwe versie maakt alleen het gestructureerde
snapshot en kiest `eersteanalyse`. De aanroepen voor de gewone keten bleven gelijk.
Een herberekening met de opgeslagen Ahold-leveringen uit EODHD en ESEF gaf mediaan
0,286817% over 2020–2025 en bedrag 263.926.272,28 bij openingsomzet 92.019.000.000.

<!-- promptmanager-loop-run-trace run=399 -->
### Runspoor looprun #399

Dit runspoor vat het opgeslagen bewijs van looprun #399 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 399
- Keten: `Bugfixlus`
- Branch: `delivery/run-399-overige-nietkas-zonder-documentbewijs` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `bf237477b54a`, spec `cbf275c80bba`

#### Release

- Releasecommit: `972df15f811b`
- Mergecommit: `24960e9a5d9c`
- Gedeployde commit: `24960e9a5d9c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #7418 (basis `61ffee4c267a`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 61ffee4c267a166fd0b0e8ab954df07195346070`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bf237477b54a`, spec `cbf275c80bba`
- Eerdere controlerondes: 3

#### Hoofdbranch

- Hoofdbranch `854a39577bc2` samengevoegd vóór de review: merge `49f0618b6ad0`
- Controles op het samengevoegde resultaat (item #7403): uitkomst red
- Hoofdbranch `ce50af3a4907` samengevoegd vóór de review: merge `c711330de23b`
- Controles op het samengevoegde resultaat (item #7411): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `2f02e0d3326d`, spec `cbf275c80bba`, bevindingen: 3
  - hoog: De reparatie maakt opgeslagen waarnemingen van 'ontvangen\_rente\_in\_cfo' onleesbaar in Bevestiging, waar dezelfde actieve én ingetrokken jaarwaarneming vóór de cataloguswijziging een rij oplevert en erna wordt weggefilterd, in strijd met de beschermde leesbaarheid.
  - middel: Punt 3 vraagt om een opgeslagen analyse zonder positieve openingsomzet, wat buiten de toegestane terugval voor 'overige\_nietkas' valt omdat 'los\_op' een ontbrekende omzet weigert, nul afwijst met 'opening.omzet moet positief zijn' en ook de rekenkern een positieve omzet vereist.
  - laag: De gevraagde GOOGL-analyse met mediaan −1,29% over 2023–2025 is in deze acceptatieomgeving niet toetsbaar omdat de geselecteerde proef alleen Ahold inricht en het opgeslagen GOOGL-snapshot van 9 december 2026 met de bijbehorende ouderanalyse ontbreekt.
  - Tegelijk met de controles (item #7403): controles red in 61 s, review in 233 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `2d595913b042`, spec `cbf275c80bba`, bevindingen: 1
  - hoog: Een opgeslagen bronkeuze bij 'ontvangen\_rente\_in\_cfo' of 'belastinggrondslag\_cfo\_bevestigd' moet via Documenten intrekbaar blijven, maar de reparatie laat de keuze weg uit de bevestigingsrespons, waardoor de proef met die respons voor beide begrippen alleen op de startversie het intrekblok opent te…
  - Tegelijk met de controles (item #7411): controles green in 83 s, review in 149 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `8f21e02eded6`, spec `cbf275c80bba`, bevindingen: 1
  - hoog: De Ahold-proef neemt haar snapshot na automatische documentlezing, waardoor twee koude uitvoeringen met dezelfde bronbestanden en rekenregel bij drie respectievelijk twee geaccepteerde cijfers uit het Q4-rapport van 2024 uitkwamen op 0,3193% en 0,2868%, met in de eerste uitvoering een afgebroken pr…
  - Tegelijk met de controles (item #7418): controles green in 75 s, review in 366 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `bf237477b54a`, spec `cbf275c80bba`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7425): controles green in 8 s, review in 102 s

#### Acceptatieproeven

- Versie `972df15f811b`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-09 14:29:05: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
