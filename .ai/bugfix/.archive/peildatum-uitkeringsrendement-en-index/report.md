# Peildatum bij uitkeringsrendement en indexvergelijking

**Status:** open
**Methode met bron:** Aandeelhoudersrendement (`dividend/P0 + (inkoop − uitgifte)/beurswaarde`) en impliciete marktvergelijking gebruiken de laatst gepubliceerde jaaruitkeringen en actuele marktrente op of vóór de koersdatum, zonder kunstmatige blokkade door een tijdsverschil van één dag tussen snapshotdatum en laatste slotkoers (CFA Institute, *Equity Asset Valuation*, *Shareholder Yield*; `CLAUDE.md:16-17`).
**Doel:** Verhelp de onterechte datumblokkade voor bewezen uitkeringscomponenten en indexvergelijking. Apple (`AAPL`) en Ahold (`AD`) zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [codestandaard](../../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`SnapshotInvoer.zoek` in `analytics/_run_input.py`, `start` in `application/marktgegevens.py`, `_brongebonden`/`_beurswaarde` in `analytics/decision.py`, `vergelijk_index` in `analytics/returns.py`); geen nieuwe poort, geen nieuwe brondatum; geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-11)](../../../../artifacts/audit-fundament/2026-12-09/verslag.md), [Controle Apple ronde 3 (M1)](../../../../artifacts/controle/AAPL-2026-12-08/verslag-ronde3.md) en [Specreview indexvergelijking-peildatum (R1)](../../../../artifacts/spec-review/indexvergelijking-peildatum/review_1/review.md).

## Symptoom

1. **Uitkeringsrendement structureel `"niet van toepassing"`.** Bij Apple (snapshot `2026-12-08`, slotkoers `P0` op `2026-12-07`) toont het rapport `"Dividend: de bron moet uiterlijk op de koersdatum van P0 beschikbaar zijn"`, hoewel de 10-K al op `2026-11-03` is ingediend. Zowel `dividend.peildatum` als `beurswaarde.peildatum` staan op `2026-12-08 > 2026-12-07`, waardoor `decision.py:229` en `:252` weigeren.
2. **Indexvergelijking `"niet vergelijkbaar"` bij marktimport op dag T.** `application/marktgegevens.py:382` zet de marktpeildatum `P` op `now.date()` (dag `T`), terwijl `P0` vaak op handelsdag `T−1` ligt. Een `rf` gepubliceerd op dag `T` geeft `indexdatum > p0_datum` en blokkeert `vergelijk_index` (`returns.py:187-197`).

## Oorzaak

1. `_beurswaarde` (`decision.py:244-260`) eist een door de agent opgegeven `beurswaarde.peildatum` gelijk aan de koersdatum van P0, terwijl de beurswaarde niets anders is dan P0 × aandelen (`eerste_analyse_prompt.py:204`). De agent vult de snapshotdatum in.
2. `_brongebonden` (`decision.py:228-230`) eist een `peildatum` van de jaaruitkering uiterlijk op de koersdatum. Die datum vult de agent, en die kiest de snapshotdatum. EODHD `filing_date` is geen bruikbare publicatiedatum: bij Ahold is die gelijk aan het periode-einde (`artifacts/eodhd-validatie/raw/fundamentals-AD.AS.json`, 2023–2025).
3. `application/marktgegevens.py` (`start`) zet de marktpeildatum op `now.date()` in plaats van de koersdatum van P0.

## Gewenst gedrag

1. **Beurswaarde uit de run.** `uitkeringsrendement` gebruikt P0 × de gevalideerde `aandelen_uitstaand` bij P0 uit het snapshot, op de koersdatum. De prompt en berekening laten agentinvoer voor `beurswaarde` weg.
2. **Beschikbaarheid van jaaruitkeringen.** Evidence geeft de bewezen beschikbaarheidsdatum per component door via het snapshot (spec 34, Resultaat 1). `_run_input` dateert `uitkeringen.dividend`, `.inkoop` en `.uitgifte` daarmee (`SnapshotInvoer.zoek`, `run_contracts.py:152-178`). Die `peildatum` vervalt als promptvraag en agentinvoer. Zonder opgegeven boekjaar (`jjjj`/`FYjjjj`) in het snapshot of bewezen beschikbaarheid uiterlijk op de koersdatum van P0 geeft `_brongebonden` per component "niet van toepassing" met reden.
3. **Markt op de koersdatum.** `application/marktgegevens.py` (`start`) gebruikt de laatste koersdatum als `peildatum` (anders `now.date()`). Nieuwe snapshots begrenzen de bestaande marktselectie voor indexinvoer op de werkelijke koersdatum van P0, ook voor opgeslagen waarnemingen.
4. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
5. Na **Nieuwe analyse** van AAPL rekent `uitkeringsrendement` door voor tijdig bewezen componenten. Bij ontbrekende componenten blijft het totaal in **Analyse** "niet van toepassing" met reden. Na een marktimport op de dag na de laatste slotkoers toont **Analyse** een bruikbare indexvergelijking.

## Acceptatie

- Per regel één normaal en één faalgeval in `backend/tests/test_opening_peildatum.py`, `backend/tests/test_rekenregels_v5.py` en `backend/tests/test_marktgegevens.py`:
  - Bij P0 op T−1 vervangt de bewezen datum ≤ T−1 uit de normale snapshotroute agentdatum T. Bij beschikbaarheid op T of zonder bewijs of boekjaar blijft dividend "niet van toepassing" met reden.
  - `uitkeringsrendement` gebruikt P0 × aandelen bij P0 bij een afwijkende jaarultimostand.
  - `marktgegevens.start` kiest de laatste koersdatum, anders `now.date()`. Met snapshot op T, P0 op T−1, verschillende opgeslagen `rf` op beide dagen en `erp` uiterlijk T−1 ontvangt `vergelijk_index` `rf(T−1) + erp` met peildatum T−1.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `uitkering`. Behoud de R1/R2-controles met volledige proefinvoer. Het log toont de verhoogde rekenversie, P0 × aandelen bij P0 en bruikbaar dividendrendement conform MVP A.13 voor een afgesloten boekjaar met tijdig bronbewijs via het snapshot.

## Beschermde invarianten

- Bestaande snapshots en runs blijven ongewijzigd en leesbaar; `vergelijk_index` blijft een indexrendement van na de koersdatum van P0 weigeren (`returns.py:187-197`).

## Buiten deze opdracht

- Volledig verplaatsen van `uitkeringen`-samenstelling uit de prompt naar de rekenkern (open spec `34-prompts-snoeien`).
- Een verplicht bruikbaar totaal voor Apple en Ahold.

## Reparatie

**Oorzaak.** Drie datums kwamen niet uit de run. (1) `_beurswaarde` toetste een agentbedrag
met een agentdatum (de snapshotdatum T) tegen de koersdatum van P0 (T−1). (2) `_brongebonden`
las de `peildatum` van een jaaruitkering van de agent; het snapshot droeg geen bewezen
beschikbaarheid. (3) `marktgegevens.start` zette de marktpeildatum op `now.date()`, en
`make_snapshot` selecteerde marktwaarnemingen tot en met de snapshotdatum, dus een `rf` van
dag T kwam na P0.

**Wijziging.**
- Rekenkern: `uitkeringsrendement` rekent de beurswaarde als P0 maal de aandelen bij P0
  (`ev_bij_p0.aandelen` uit het snapshot), op de koersdatum. Een agentbeurswaarde telt niet
  meer. `snapshotvariant` zet geen beurswaarde met factor f meer.
- Evidence: `SnapshotSource.available_on` is de bewezen openbaarmaking. ESEF gebruikt de
  lokale `registered_at`, SEC de `filed` van de 10-K. EODHD en documenten blijven leeg.
  `make_snapshot` vult dit veld. De JSON krijgt het veld alleen als het gevuld is, dus oude
  snapshots en hun vingerafdruk blijven gelijk. `_analysewaarde` geeft het door als
  `bronnen[].beschikbaar`.
- `_run_input.los_op` verwijdert de agentdatum bij `uitkeringen.dividend`, `.inkoop` en
  `.uitgifte`. Ze krijgen de latere van de vroegst bewezen beschikbaarheid van hun
  snapshotposten over het opgegeven boekjaar (`jjjj`/`FYjjjj`). Voor dividend zijn dat
  `betaald_dividend` en `aandelen_uitstaand` op dat jaareinde. Voor inkoop en uitgifte is dat
  `inkoop_eigen_aandelen`, de netto post uit hetzelfde kasstroomoverzicht; een eigen
  snapshotbegrip voor uitgifte bestaat niet. Zonder boekjaar of bewijs blijft de datum leeg en
  meldt `_brongebonden` per component "niet van toepassing" met reden.
- Markt: `marktgegevens.start` gebruikt de laatste lokale slotkoersdatum (`snapshot_close`),
  anders `now.date()`. `make_snapshot` begrenst de marktselectie op de handelsdag van P0
  (`market_day`). Ik begrens de hele selectie, niet alleen rf en erp. Zo gelden alle
  marktbegrippen op dezelfde dag als P0.
- Prompt en contract vragen geen `peildatum` per uitkering en geen `beurswaarde` meer.
  `CALCULATION_VERSION` gaat van 21 naar 22. De frontendtypen zijn opnieuw gegenereerd
  (`available_on`).
- Ketenproef: de map staat bij `eersteanalyse` en `uitkering`. De uitkeringsstap gebruikt
  proefbedragen over 2025, zonder agentdatum of beurswaarde. Ze controleert rekenversie 22,
  P0 maal de aandelen bij P0, componentdatums uiterlijk op de koersdatum en het
  dividendrendement 1,17/P0. Het log krijgt de regels `REKENVERSIE …` en
  `DIVIDENDRENDEMENT …`. Bij `nieuweanalyse` vervalt de controle op factor f; de stap
  controleert nu P0 maal de aandelen.

**Bewijs.**
- `test_opening_peildatum.py::test_jaaruitkering_krijgt_de_bewezen_beschikbaarheid_uit_het_snapshot`
  loopt via `_analysewaarde`, `los_op` en `bereken_run`. Bij een snapshot op T en P0 op T−1
  vervangt bewijs op T−1 de agentdatum T: het dividend is bruikbaar. Bij bewijs op T, zonder
  bewijs of zonder boekjaar blijft het "niet van toepassing" met reden. De beurswaarde is
  10 × 10 en niet de jaarultimostand 9.
- `test_rekenregels_v5.py`: met aandelen bij P0 rekent alles door. Zonder aandelen is de
  beurswaarde niet van toepassing, ook als de agent een beurswaarde opgeeft.
- `test_marktgegevens.py::test_marktimport_geldt_op_de_laatste_koersdatum` en
  `::test_index_op_de_koersdatum_van_p0` gebruiken rf op T en op T−1 en erp vóór T−1.
  `vergelijk_index` krijgt rf(T−1) + erp met peildatum T−1. Zonder handelsdag blijft de
  weigering van een index van na P0 staan.
- Aangepaste bestaande tests: de prompt- en rapportproef in `test_eerste_analyse.py`, de
  snapshotvariant zonder f in `test_nieuwe_analyse.py` en
  `test_nieuwe_analyse_integration.py`, en `rapport_fixture.py`. Twee variantentests in
  `test_opening_peildatum.py` faalden al vóór deze wijziging op `core_fcfe_referentie`. Ze
  geven nu de ouder door aan `los_op`. `test_analytics.py` gebruikt `REFERENTIEVERSIE − 1`
  in plaats van `CALCULATION_VERSION − 1`.
- Lokaal: ruff, mypy, lint-imports, `api-types.sh --check`, `verify-select.sh --check` en
  de 529 geselecteerde unit-tests slagen. De integratietests heb ik hier niet gedraaid,
  want er is geen testdatabase.

### Herstelronde 1 (R1-F1, R1-F2, R1-F3 en de rode integratietest)

**Rode integratietest** (`test_market_integration.py::test_wisselkoers_draagt_p0_…`).
- *Oorzaak:* de begrenzing op de koersdatum van P0 liet een begrip zonder waarneming tot
  en met P0 helemaal wegvallen. Een `rf` die alleen op dag T is gepubliceerd ontbrak dan in
  het snapshot, en de eerste analyse weigerde.
- *Wijziging:* `Evidence._market_values` kiest per begrip de waarneming tot en met de
  koersdatum van P0. Ontbreekt die, dan neemt het de waarneming tot en met de peildatum,
  zoals vóór deze fix. De analyse houdt zo haar rente, en `vergelijk_index` weigert de index
  van na P0 zoals voorheen.
- *Bewijs:* `test_marktgegevens.py::test_index_op_de_koersdatum_van_p0` gaat nu via
  `_market_values` en heeft een derde geval met alleen rf(T): rf(T) wordt gekozen en de index
  blijft "niet vergelijkbaar".

**R1-F1** (regel: de tijdig ingediende 10-K staaft het dividend).
- *Oorzaak:* de SEC-mapping kende geen `betaald_dividend`, dus Apples dividend kwam alleen
  van EODHD en kreeg geen datum.
- *Wijziging:* `_SEC_MAPPINGS` mapt `PaymentsOfDividends` (anders
  `PaymentsOfDividendsCommonStock`) op `betaald_dividend`. `SEC_PRECEDES_EODHD` bevat het
  begrip, net als `rentebaten`: de 10-K-waarde telt en draagt via `_with_availability` haar
  indieningsdatum. Een gelijke EODHD-waarde bevestigt, een afwijkende is informatief.
  `SEC_NORMALIZATION_VERSION` gaat naar 4.
- *Bewijs:* `test_sec_feiten.py::test_betaald_dividend_uit_de_10k_staaft_of_telt_naast_eodhd`
  (gelijk: bevestigd; afwijkend: SEC leidend met melding).

**R1-F2** (regel: een component krijgt de datum van haar eigen bronpost).
- *Oorzaak:* `_uitkeringsdag` eiste naast `betaald_dividend` ook een gedateerde
  jaarultimoaandelenstand. Die komt bij Ahold van EODHD of uit een document en heeft geen
  bewezen datum, dus het dividend bleef ongedateerd.
- *Wijziging:* het dividend krijgt de vroegste bewezen beschikbaarheid van `betaald_dividend`
  over het opgegeven boekjaar. De aandelenstand is geen invoer van de component: de agent
  levert het bedrag per aandeel, en de kern rekent de beurswaarde met de aandelen bij P0.
- *Bewijs:* de bestaande parametrisatie in `test_opening_peildatum.py` heeft nu een
  ongedateerde jaarultimostand naast het bewezen dividend. Het normale geval is bruikbaar
  op T−1; op T, zonder bewijs of zonder boekjaar blijft het "niet van toepassing".

**R1-F3** (regel: elk bedrag moet afzonderlijk bewezen zijn).
- *Oorzaak:* inkoop en uitgifte kregen de datum van de netto post `inkoop_eigen_aandelen`.
- *Wijziging:* alleen het dividend heeft een staving (`_UITKERINGSPOSTEN`). Bij bruto inkoop
  en uitgifte vervalt de agentdatum en komt er geen datum terug, dus `_brongebonden` meldt
  ze als "niet van toepassing". De reden luidt nu: "het snapshot bewijst geen
  beschikbaarheid uiterlijk op de koersdatum van P0".
- *Bewijs:* dezelfde test in `test_opening_peildatum.py` geeft bruto inkoop een netto post
  met bewijs op 1 maart. Inkoop blijft in elk geval ongedateerd en "niet van toepassing".
  `test_eerste_analyse.py` verwacht nu een gedateerd dividend, ongedateerde inkoop en
  uitgifte, en een totaal "niet van toepassing".

**Conflict voor de eigenaar.** Onder R1-F3 kan geen run een bruikbaar totaal halen zolang
het snapshot alleen netto-inkoop draagt. Bruto inkoop en uitgifte als snapshotbegrip valt
volgens spec 34 buiten deze opdracht. Daardoor kan de eis "behoud de R1/R2-controles met
volledige proefinvoer" niet voor een bruikbaar totaal gelden.
- De uitkeringsstap van de ketenproef controleert nu rekenversie 22, P0 maal de aandelen bij
  P0, het gedateerde dividend 1,17/P0, inkoop en uitgifte "niet van toepassing" met reden, en
  een totaal "niet van toepassing".
- De voorpaginacontrole toont het totaal alleen als het bruikbaar is.
- De formule van het totaal blijft gedekt in `test_rekenregels_v5.py`.

De eenvoudigste regel die het doel dient: houd het totaal "niet van toepassing" tot bruto
inkoop en uitgifte een eigen snapshotpost met beschikbaarheid hebben. Dat past bij "Buiten
deze opdracht: een verplicht bruikbaar totaal". Het alternatief is bruto bedragen dateren
met de publicatie van dezelfde jaarrapportage; dat wees R1-F3 af.

**Uitgevoerd in deze ronde:** ruff, mypy, lint-imports, `api-types.sh --check`,
`verify-select.sh --check` en 532 geselecteerde unit-tests slagen. De integratietests heb
ik hier niet gedraaid, want er is geen testdatabase.

### Herstelronde 2 (R2-F1, R2-F2)

Dit vervangt het conflict uit herstelronde 1: bruto inkoop en uitgifte zijn wel afzonderlijk
te staven, dus het totaal kan bruikbaar worden.

**R2-F2** (regel: een component telt als haar bedrag afzonderlijk en tijdig bewezen is).
- *Oorzaak:* herstelronde 1 liet bruto inkoop en uitgifte altijd ongedateerd. Maar de
  ESEF-waarde van `inkoop_eigen_aandelen` is de afzonderlijk getagde bruto aankoop
  (`ifrs-full:PaymentsToAcquireOrRedeemEntitysShares`) min de getagde uitgifte. ESEF tagt
  elk getal van de primaire overzichten, dus een niet-getagde uitgifte is bewezen nul
  (mappingcommentaar in `normalization.py`). Die rapportage bewijst dus beide bruto
  bedragen.
- *Wijziging:* `_UITKERINGSPOSTEN` noemt per component naast de post ook het deel van de
  vindplaats dat een bron moet dragen. Voor inkoop en uitgifte is dat de bruto aankooptag.
  `_uitkeringsdag` neemt alleen bronnen met dat deel mee. Een netto post zonder die tag
  (EODHD `salePurchaseOfStock`, een document) dateert inkoop en uitgifte dus niet; het
  dividend blijft gedateerd door `betaald_dividend`.
- *Bewijs:* de bestaande parametrisatie in `test_opening_peildatum.py` kreeg de vindplaats
  als parameter.
  - Een ESEF-bron met de bruto aankooptag, beschikbaar op T−1, maakt inkoop bruikbaar op
    T−1.
  - Dezelfde datum op een EODHD-netto pad laat inkoop ongedateerd en "niet van toepassing".
  - Op T is inkoop gedateerd maar te laat. Zonder bewijs of zonder boekjaar blijft inkoop
    "niet van toepassing".

**R2-F1** (regel: behoud de R1/R2-controles met volledige proefinvoer).
- *Oorzaak:* de uitkeringsstap en de voorpaginacontrole waren afgezwakt naar een
  onbruikbaar totaal.
- *Wijziging:* de controles staan weer zoals op `main`: € 75 uitgifte, een bruikbaar totaal
  met het berekende rendement en het totaal op p. 1 van het rapport. Wat blijft verschillen:
  - de periode is 2025 met grondslag gerealiseerd;
  - elke component moet bruikbaar zijn, met een datum uit het snapshot uiterlijk op de
    koersdatum;
  - de beurswaarde is P0 maal de aandelen bij P0, op de koersdatum, met rekenversie 22.

**Uitgevoerd in deze ronde:** ruff, mypy, lint-imports, `verify-select.sh --check` en 532
geselecteerde unit-tests slagen. De integratietests en de ketenproef heb ik hier niet
gedraaid, want er is geen testdatabase.

### Herstelronde 3 (R3-F1, R3-F2)

**R3-F1** (regel: de ketenproef bewijst de uitkeringsrun en mag niet eerder breken op haar
eigen proefinvoer).
- *Oorzaak:* stap 13 rekende met de proefinvoer die alleen in Negatief vanaf jaar 2
  investeringen uitstelde. Bescheiden tegenvaller, Basis en jaar 1 van Negatief bleven onder
  de kasbuffer van € 2,5 mrd. De koopgrens was daardoor geblokkeerd (buffertekort van
  € 242.756.138 in jaar 1) nog vóór de uitkeringsrun.
- *Wijziging:* `stap_uitkering` in `scripts/verify-ahold-keten-live.sh` zet in Negatief,
  Bescheiden tegenvaller en Basis in elk jaar een capexratio van 3% (proefinvoer met reden).
- *Bewijs:* een lokale herrekening met de opgeloste invoer uit het opgeslagen log
  (`artifacts/verify-ahold-keten-live-20261209T204754Z.log`) gaf:
  - bij 3,5%: koopgrens geblokkeerd en IRR conditioneel (buffertekorten);
  - bij 3%, 2,5% en 2%: koopgrens en IRR bruikbaar, zonder redenen.
  De ketenproef zelf heb ik niet gedraaid.

**R3-F2** (regel A.13: uitgifte is pas bruikbaar met tijdig bewijs van de geleverde
aandelen en hun koers op de leveringsdatum).
- *Oorzaak:* `_UITKERINGSPOSTEN` dateerde uitgifte met dezelfde bruto aankooptag als
  inkoop. Die bron bewijst het bedrag van de inkoop, niet de geleverde aandelen en hun koers.
- *Wijziging:* uitgifte staat niet meer in `_UITKERINGSPOSTEN`. Er is geen snapshotpost die
  A.13 bewijst, dus uitgifte blijft ongedateerd en "niet van toepassing". Daarmee is ook het
  totaal "niet van toepassing". Dividend en bruto inkoop blijven gedateerd zoals in ronde 2.
  De ketenproef verwacht nu:
  - dividend en inkoop bruikbaar, met een datum uiterlijk op de koersdatum;
  - uitgifte zonder datum en "niet van toepassing";
  - het totaal "niet van toepassing".
  De voorpaginacontrole eist het totaalpercentage alleen als er een totaal is.
- *Bewijs:* `test_jaaruitkering_krijgt_de_bewezen_beschikbaarheid_uit_het_snapshot` geeft
  elk geval een uitgifte. Ook op het ESEF-pad met de bruto aankooptag op T−1 blijft die
  uitgifte zonder datum en "niet van toepassing". Vóór deze wijziging kreeg zij daar T−1.

**Conflict voor de eigenaar.** R2-F1 vraagt een bruikbaar totaal met € 75 uitgifte in de
ketenproef. R3-F2 verbiedt een uitgiftedatum zonder A.13-bewijs. Het snapshot heeft geen
post met de geleverde aandelen en hun koers. Beide regels kunnen dus niet tegelijk gelden.
- *Eenvoudigste regel (nu gebouwd):* het totaal blijft "niet van toepassing" tot uitgifte
  een eigen bewezen snapshotpost heeft; dividend en inkoop tonen wel hun rendement.
- *Alternatief:* uitgifte dateren met de jaarrapportage die de bruto aankoop tagt. Dat
  maakt het totaal weer bruikbaar, maar dan geldt R3-F2 niet.

**Uitgevoerd in deze ronde:** ruff, mypy, lint-imports, `bash -n` op de ketenproef,
`verify-select.sh --check` en 532 geselecteerde unit-tests slagen. De integratietests en
de ketenproef heb ik hier niet gedraaid.

<!-- promptmanager-loop-run-trace run=417 -->
### Runspoor looprun #417

Dit runspoor vat het opgeslagen bewijs van looprun #417 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 417
- Keten: `Bugfixlus`
- Branch: `delivery/run-417-peildatum-uitkeringsrendement-en-index` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `6d1ebf65bd74`, spec `a918cddf80f5`

#### Release

- Releasecommit: `7c27e66b218d`
- Mergecommit: `8ea9dfa4f68a`
- Gedeployde commit: `8ea9dfa4f68a`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #7686 (basis `67515c340026`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`
- Opdracht `sh scripts/check.sh 67515c3400260e6b25684aac6c002c7cebc924cd`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6d1ebf65bd74`, spec `a918cddf80f5`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6d1ebf65bd74`, spec `a918cddf80f5`
- Eerdere controlerondes: 3

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 4, gecontroleerde versie inhoud `3a6a542fe799`, spec `a918cddf80f5`, bevindingen: 4
  - hoog: Na Nieuwe analyse blijft Apples dividend bij P0 op 7 december 2026 onbruikbaar, doordat de SEC-normalisatie geen 'betaald\_dividend' uit de 10-K van 3 november doorgeeft en '\_with\_availability' de EODHD-dividendpost ongedateerd laat, terwijl de tijdig gepubliceerde 10-K het dividend moet kunnen stav…
  - hoog: De Ahold-ketenproef haalt de dividendtoets voor 2025 niet, doordat ESEF geen 'aandelen\_uitstaand' mapt en '\_with\_availability' zowel EODHD-standen als documentbevestigingen ongedateerd laat, waardoor '\_uitkeringsdag' bij een tijdig bewezen jaarultimoaandelenstand alsnog geen datum aan het dividend …
  - hoog: De reparatie verzwakt de datumtoets voor bruto inkoop en uitgifte doordat zij beide de publicatiedatum van de netto-inkooppost geeft, waardoor invoer over Aholds boekjaar 2025 bruikbaar kan worden op basis van de gedocumenteerde netto-inkoop van € 1.008 mln terwijl het snapshot de tijdige beschikba…
  - middel: De liveacceptatie controleert het ingestopte proefdividend van € 1,17 gedeeld door P0 en kan daardoor geen bruikbaar dividendrendement op basis van Aholds afgesloten boekjaar aantonen, waarvoor de toets het dividendbedrag en de bijbehorende aandelenstand uit het echte runsnapshot moet gebruiken.
  - Tegelijk met de controles (item #7672): controles red in 142 s, review in 262 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `dccbc3aec783`, spec `a918cddf80f5`, bevindingen: 4
  - hoog: De reparatie verzwakt de verplichte R1/R2-ketenproef met volledige proefinvoer doordat zij de controle op € 75 uitgifte, het berekende totaal en de weergave van dat totaal in het PDF-rapport vervangt door de verwachting dat het totaal onbruikbaar is of de controle mag vervallen.
  - hoog: De reparatie laat bruto-inkoop altijd ongedateerd, ook voor Aholds boekjaar 2025, waarvoor het Q4-bericht op p. 6 € 1 miljard aan aankopen afzonderlijk vermeldt en het bewaarde snapshot de ESEF-vindplaats van de bruto aankooptag bevat, terwijl de opdracht tijdig en afzonderlijk bewezen componenten …
  - hoog: De reparatie verklaart Aholds gerealiseerde dividend per aandeel over 2025 tijdig op basis van de ESEF-datum van het totale dividend van € 1,070 miljard, hoewel de gewone aannameprompt daarvoor deelt door 893 miljoen aandelen en het opgeslagen bronvoorbeeld voor die jaarultimostand alleen ongedatee…
  - laag: Opnieuw rekenen op Apples bestaande snapshot van 8 december blijft het dividend weigeren doordat Nieuwe analyse het opgeslagen snapshot hergebruikt en alleen nieuw gemaakte snapshots de SEC-indieningsdatum krijgen, dus voeg onder Buiten deze opdracht toe dat nieuwe analyses op snapshots van vóór de…
  - Tegelijk met de controles (item #7679): controles green in 98 s, review in 262 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `9907bc704ce0`, spec `a918cddf80f5`, bevindingen: 2
  - hoog: De reparatie zet de R1/R2-controles terug, maar stap 13 van het bewaarde Ahold-acceptatielog breekt vóór de uitkeringsrun af op een geblokkeerde koopgrens, en een herberekening met de huidige code bevestigt het buffertekort van €242.756.138 in jaar 1 dat de proefinvoer ongemoeid laat, waardoor de v…
  - hoog: De reparatie geeft Aholds uitgifte over 2025 de datum van de bruto-inkoop, waardoor een herberekening met de werkelijke snapshotherkomst de €75 miljoen aan geboekte aandelenbeloning inclusief belastingeffecten als bruikbare uitgifte accepteert en €933 miljoen netto-inkoop toont, terwijl uitgifte pa…
  - Tegelijk met de controles (item #7686): controles green in 96 s, review in 254 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `6d1ebf65bd74`, spec `a918cddf80f5`, bevindingen: 1
  - hoog: De reparatie laat de volledige Ahold-proefinvoer van € 75 aan uitgifte altijd ongedateerd en laat de ketenproef vervolgens slagen met een ontbrekend totaal en zonder controle van het totaalpercentage op de PDF-voorpagina, terwijl de acceptatie deze R1/R2-controles behoudt en de proefuitgifte met af…
  - Tegelijk met de controles (item #7693): controles green in 85 s, review in 141 s

#### Acceptatieproeven

- Versie `7c27e66b218d`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-09 22:22:19: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
